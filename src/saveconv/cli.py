"""CLI entrypoint for the save conversion toolchain."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import sys
import tempfile
from collections.abc import Sequence
from contextlib import redirect_stderr, suppress
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path
from typing import Any, Literal, cast

from saveconv.cli_continue import build_parser as build_continue_parser
from saveconv.cli_identity import report_input_identity, selected_identity_warnings
from saveconv.cli_parser import add_resolution_args as add_resolution_args
from saveconv.cli_parser import build_parser as _build_parser
from saveconv.cli_player import (
    PLAYER_COMMANDS,
    explain_failure,
    prepare,
    print_output_kind,
    refusal_cause,
    require_fresh,
)
from saveconv.cli_sidecar import (
    SidecarInput,
    SidecarPaths,
    annotate_report,
    load_sidecar_input,
    locate_sidecars,
    sidecar_file,
)
from saveconv.cli_steam import run_steam
from saveconv.core.errors import SaveconvError
from saveconv.core.fixtures import (
    index_fixture_corpus,
    probe_fixture_file,
    validate_fixture_manifest,
)
from saveconv.core.paths import validate_distinct_paths as _validate_distinct_paths
from saveconv.core.plans.conversion_plan import AppliedDecision, ConversionPlan, error_summary
from saveconv.core.plans.report import ConversionReport, FileProvenance
from saveconv.core.policies.decisions import (
    DecisionOverride,
    load_decision_bundle,
    parse_cli_decision,
)
from saveconv.core.policies.mismatch_policy import (
    AmbiguousBehavior,
    ConversionPolicy,
    LossyBehavior,
    PolicyMode,
    SidecarMode,
    compatible_policy,
    permissive_policy,
    strict_policy,
)
from saveconv.core.sidecars.document import SidecarStory
from saveconv.games.chrono_trigger.adapters.ds_analysis import (
    build_ds_raw_diff_report,
    build_ds_raw_inspection_report,
    default_snapshot_path,
    summarize_ds_compare_reports,
    summarize_ds_inspection_reports,
    write_ds_raw_inspection_snapshot,
)
from saveconv.games.chrono_trigger.adapters.snes_analysis import (
    build_snes_raw_inspection_report,
    write_snes_raw_inspection_snapshot,
)
from saveconv.games.chrono_trigger.adapters.snes_analysis import (
    default_snapshot_path as default_snes_snapshot_path,
)
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirection,
    DsToSnesDirectionSpec,
    get_write_target_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesToDsDirection,
    SnesToDsDirectionSpec,
    get_target_profile,
)
from saveconv.games.chrono_trigger.ds_runtime_crosswalk import (
    build_ds_runtime_crosswalk_report,
)
from saveconv.games.chrono_trigger.planners.title_unlock import TITLE_GROUP
from saveconv.games.chrono_trigger.snes_japanese import SnesVersion
from saveconv.player_refusals import classify_refusal
from saveconv.player_result import build_result, input_facts, refused_result
from saveconv.player_summary import build_player_summary

_FORWARD_SPEC = SnesToDsDirectionSpec()
_REVERSE_SPEC = DsToSnesDirectionSpec()


def _base_policy_from_name(name: str) -> ConversionPolicy:
    if name == PolicyMode.STRICT.value:
        return strict_policy()
    if name == PolicyMode.PERMISSIVE.value:
        return permissive_policy()
    return compatible_policy()


def build_policy_from_args(args: argparse.Namespace) -> ConversionPolicy:
    """Build one conversion policy from parsed CLI arguments."""

    if getattr(args, "positional_surface", False):
        mode = SidecarMode.REQUIRED if args.strict else SidecarMode.AUTO
        return replace(
            compatible_policy(),
            sidecar=SidecarMode.OFF if args.no_restoration_file else mode,
            on_lossy=LossyBehavior.FAIL
            if args.strict and args.no_restoration_file
            else LossyBehavior.WARN,
        )
    policy = _base_policy_from_name(getattr(args, "policy", PolicyMode.COMPATIBLE.value))
    return replace(
        policy,
        on_ambiguous=(
            policy.on_ambiguous
            if getattr(args, "on_ambiguous", None) is None
            else AmbiguousBehavior(args.on_ambiguous)
        ),
        on_lossy=(
            policy.on_lossy
            if getattr(args, "on_lossy", None) is None
            else LossyBehavior(args.on_lossy)
        ),
        sidecar=(
            policy.sidecar if getattr(args, "sidecar", None) is None else SidecarMode(args.sidecar)
        ),
        interactive=bool(getattr(args, "interactive", False)),
    )


def load_decision_inputs_from_args(
    args: argparse.Namespace,
) -> tuple[tuple[AppliedDecision, ...], tuple[DecisionOverride, ...]]:
    """Load file-based and direct CLI decision inputs from parsed args."""

    file_decisions: tuple[AppliedDecision, ...] = ()
    decisions_file = getattr(args, "decisions_file", None)
    if decisions_file is not None:
        file_decisions = load_decision_bundle(Path(decisions_file))
    cli_decisions = tuple(
        parse_cli_decision(value) for value in getattr(args, "decision", []) or []
    )
    return file_decisions, cli_decisions


def build_parser() -> argparse.ArgumentParser:
    """Bind the CLI grammar to this module's command implementations."""

    return _build_parser(
        {
            "run_steam": run_steam,
            "run_convert": run_snes_to_ds,
            "run_snes_to_ds": run_snes_to_ds,
            "run_ds_to_snes": run_ds_to_snes,
            "run_inspect_ds_raw": run_inspect_ds_raw,
            "run_snapshot_ds_raw": run_snapshot_ds_raw,
            "run_compare_ds_raw": run_compare_ds_raw,
            "run_validate_ds_runtime_crosswalk": run_validate_ds_runtime_crosswalk,
            "run_summarize_ds_compare_reports": run_summarize_ds_compare_reports,
            "run_summarize_ds_inspection_reports": run_summarize_ds_inspection_reports,
            "run_inspect_snes_raw": run_inspect_snes_raw,
            "run_snapshot_snes_raw": run_snapshot_snes_raw,
            "run_probe_fixture": run_probe_fixture,
            "run_index_fixture_corpus": run_index_fixture_corpus,
            "run_validate_fixture_manifest": run_validate_fixture_manifest,
        }
    )


def _selected_output_wrapper(args: argparse.Namespace) -> Literal["match_input", "raw", "dsv"]:
    if getattr(args, "out_format", None) is not None:
        return cast(Literal["raw", "dsv"], args.out_format)
    if args.output_raw:
        return "raw"
    if args.output_dsv:
        return "dsv"
    return "match_input"


def _selected_input_wrapper_hint(args: argparse.Namespace) -> Literal["ds-raw", "ds-dsv"] | None:
    if getattr(args, "template_raw", False):
        return "ds-raw"
    if getattr(args, "template_dsv", False):
        return "ds-dsv"
    return None


@dataclass(frozen=True, slots=True)
class _PendingFileWrite:
    """One staged CLI file write that can be committed atomically."""

    final_path: Path
    temp_path: Path


def _stage_file_write(path: Path, payload: bytes) -> _PendingFileWrite:
    """Write payload bytes to one temporary file beside the final path."""

    if path.is_dir():
        # Committing would rename the directory aside as a backup and put a file in its place.
        raise SaveconvError(f"output path is a directory: {path}")
    file_descriptor, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
    )
    try:
        with os.fdopen(file_descriptor, "wb") as handle:
            handle.write(payload)
    except BaseException:
        with suppress(OSError):
            Path(temp_name).unlink()
        raise
    return _PendingFileWrite(final_path=path, temp_path=Path(temp_name))


def _json_bytes(payload: dict[str, object]) -> bytes:
    """Return stable UTF-8 JSON bytes for staged report writes."""

    return (json.dumps(payload, ensure_ascii=True, indent=2) + "\n").encode("utf-8")


def _stage_pending_writes(items: Sequence[tuple[Path, bytes]]) -> tuple[_PendingFileWrite, ...]:
    """Stage multiple file writes and clean up partial temp files on failure."""

    pending_writes: list[_PendingFileWrite] = []
    try:
        for path, payload in items:
            pending_writes.append(_stage_file_write(path, payload))
    except BaseException:
        _cleanup_staged_paths(pending_writes, ())
        raise
    return tuple(pending_writes)


def _file_provenance(path: Path, payload: bytes) -> FileProvenance:
    """Hash the bytes used without rereading files or resolving output symlinks.

    Staged writes replace the named artifact, including a pre-existing symlink.
    """

    return FileProvenance(path=str(path.absolute()), sha256=hashlib.sha256(payload).hexdigest())


def _print_input_identity(
    raw: bytes, fmt: str, slot: int, role: str, snes_version: SnesVersion | None = "usa"
) -> None:
    # Emit before execution: campaign admission may already refuse a lossy name.
    for warning in selected_identity_warnings(raw, fmt, slot, role, snes_version or "usa"):
        print(f"warning: {warning}", file=sys.stderr)


def _print_conversion_warnings(report: ConversionReport) -> None:
    for issue in report.issues:
        if issue.field_group == TITLE_GROUP:
            print(f"{issue.severity}: {issue.message}", file=sys.stderr)


def _print_version_assumptions(report: ConversionReport) -> None:
    for warning in report.warnings:
        if "SNES name encoding defaults to USA" in warning:
            print(f"note: {warning}", file=sys.stderr)


def _output_format(raw: bytes | None, facts: dict[str, object] | None) -> str:
    from saveconv.games.chrono_trigger.adapters.ds_dsv import classify_dsv_candidate

    if raw is None:
        return str((facts or {}).get("outputFormat", "raw"))
    return "dsv" if classify_dsv_candidate(raw) == "valid_dsv" else "raw"


def _preview_result(
    payload: dict[str, object], plan: ConversionPlan, report: ConversionReport
) -> dict[str, object]:
    errors = error_summary(plan)
    if errors is not None:
        payload.update(
            status="refused", refusal=refused_result(refusal_cause(report) or errors)["refusal"]
        )
    return payload


def _finalize_execution_output(
    execution: object,
    *,
    output_path: Path | None,
    report_path: Path | None,
    dry_run: bool,
    sidecar_paths: SidecarPaths,
    sidecar_input: SidecarInput,
    force: bool = False,
    print_plan: bool = True,
    facts: dict[str, object] | None = None,
) -> int:
    dynamic_execution = cast(Any, execution)
    plan = cast(ConversionPlan, dynamic_execution.plan)
    report = cast(ConversionReport, dynamic_execution.report)
    output_bytes = cast(bytes | None, dynamic_execution.output_bytes)
    _print_conversion_warnings(report)
    require_fresh(
        [output_path if not dry_run else None, sidecar_paths.output_path, report_path], force
    )
    if dry_run:
        report = annotate_report(report, sidecar_input=sidecar_input, written=None, dry_run=True)
        summary = build_player_summary(
            report, sidecar_input, dry_run, sidecar_paths.mode is not SidecarMode.OFF
        )
        payload = build_result(
            report,
            summary,
            dry_run,
            None if output_path is None else str(output_path),
            _output_format(output_bytes, facts),
            facts,
        )
        payload = _preview_result(payload, plan, report)
        if report_path is not None:
            pending_writes = _stage_pending_writes(((report_path, _json_bytes(payload)),))
            _commit_staged_writes(pending_writes)
        if print_plan:
            print(json.dumps(plan.to_dict(), ensure_ascii=False, indent=2))
        errors = error_summary(plan)
        if errors is not None:
            # The real write would refuse; say why here too, with the same exit status.
            cause = refusal_cause(report) or explain_failure(errors)
            print(
                f"error: a real write would refuse: {cause}",
                file=sys.stderr,
            )
            return 2
        _print_version_assumptions(report)
        print(summary["text"], file=sys.stderr)
        return 0
    if output_path is None:
        raise SaveconvError("--out is required unless --dry-run is used")
    if output_bytes is None:
        raise SaveconvError("conversion did not produce output bytes")
    report = replace(report, output_file=_file_provenance(output_path, output_bytes))
    staged_items: list[tuple[Path, bytes]] = [(output_path, output_bytes)]
    export_lineage = cast(dict[str, int], dynamic_execution.export_lineage)
    export_story = cast(SidecarStory | None, dynamic_execution.export_story)
    sidecar = sidecar_file(sidecar_paths, report, export_lineage, export_story)
    if sidecar is not None:
        staged_items.append(sidecar)
    report = annotate_report(
        report,
        sidecar_input=sidecar_input,
        written=None if sidecar is None else sidecar[0],
        dry_run=False,
    )
    summary = build_player_summary(
        report, sidecar_input, dry_run, sidecar_paths.mode is not SidecarMode.OFF
    )
    payload = build_result(
        report,
        summary,
        dry_run,
        str(output_path),
        _output_format(output_bytes, facts),
        facts,
    )
    if report_path is not None:
        staged_items.append((report_path, _json_bytes(payload)))
    pending_writes = _stage_pending_writes(staged_items)
    _commit_staged_writes(pending_writes)
    print(str(output_path))
    print_output_kind(report, output_bytes, output_path)
    if sidecar is not None:
        print(f"Restoration file written: {sidecar[0]} (keep it with the output)", file=sys.stderr)
    _print_version_assumptions(report)
    print(summary["text"], file=sys.stderr)
    return 0


def _backup_existing_targets(
    pending_writes: Sequence[_PendingFileWrite],
) -> list[tuple[Path, Path | None]]:
    """Move pre-existing targets aside so staged writes can roll back cleanly."""

    backup_paths: list[tuple[Path, Path | None]] = []
    keep_backups = True
    try:
        for pending in pending_writes:
            backup_path: Path | None = None
            if pending.final_path.exists():
                file_descriptor, backup_name = tempfile.mkstemp(
                    prefix=f".{pending.final_path.name}.",
                    suffix=".bak",
                    dir=pending.final_path.parent,
                )
                os.close(file_descriptor)
                backup_path = Path(backup_name)
                backup_path.unlink()
            # Record the recovery path before a rename can be interrupted.
            backup_paths.append((pending.final_path, backup_path))
            if backup_path is not None:
                os.replace(pending.final_path, backup_path)
    except BaseException as exc:
        restore_failures = _restore_backups(backup_paths, ())
        keep_backups = bool(restore_failures)
        if restore_failures:
            preserved = ", ".join(str(path) for path in restore_failures)
            raise SaveconvError(
                f"staged write rollback failed; backup files preserved at: {preserved}"
            ) from exc
        raise
    finally:
        _cleanup_staged_paths((), backup_paths, keep_backups=keep_backups)
    return backup_paths


def _restore_backups(
    backup_paths: Sequence[tuple[Path, Path | None]],
    committed_paths: Sequence[Path],
) -> tuple[Path, ...]:
    """Restore previously backed-up targets after a failed staged commit."""

    backups_by_final = {
        final_path: backup_path
        for final_path, backup_path in backup_paths
        if backup_path is not None
    }
    restore_failures: list[Path] = []
    for final_path, backup_path in reversed(backup_paths):
        if backup_path is not None and backup_path.exists():
            try:
                os.replace(backup_path, final_path)
            except OSError:
                restore_failures.append(backup_path)
    for committed in committed_paths:
        if committed in backups_by_final:
            continue
        try:
            committed.unlink(missing_ok=True)
        except OSError:
            restore_failures.append(committed)
    return tuple(restore_failures)


def _cleanup_staged_paths(
    pending_writes: Sequence[_PendingFileWrite],
    backup_paths: Sequence[tuple[Path, Path | None]],
    *,
    keep_backups: bool = False,
) -> None:
    """Remove leftover temporary paths from staged CLI writes."""

    for pending in pending_writes:
        with suppress(OSError):
            pending.temp_path.unlink()
    if keep_backups:
        return
    for _, backup_path in backup_paths:
        if backup_path is not None:
            with suppress(OSError):
                backup_path.unlink()


def _commit_staged_writes(pending_writes: Sequence[_PendingFileWrite]) -> None:
    """Commit staged files while restoring overwritten targets on failure."""

    backup_paths: list[tuple[Path, Path | None]] = []
    committed_paths: list[Path] = []
    keep_backups = True
    try:
        backup_paths = _backup_existing_targets(pending_writes)
        for pending in pending_writes:
            committed_paths.append(pending.final_path)
            os.replace(pending.temp_path, pending.final_path)
    except BaseException as exc:
        restore_failures = _restore_backups(backup_paths, committed_paths)
        keep_backups = bool(restore_failures)
        if restore_failures:
            preserved = ", ".join(str(path) for path in restore_failures)
            raise SaveconvError(
                f"staged write rollback failed; backup files preserved at: {preserved}"
            ) from exc
        raise
    else:
        keep_backups = False
    finally:
        _cleanup_staged_paths(
            pending_writes,
            backup_paths,
            keep_backups=keep_backups,
        )


def run_snes_to_ds(args: argparse.Namespace) -> int:
    """Convert one SNES source slot into one DS template slot."""

    snes_path = Path(args.snes)
    template_path = Path(args.ds_template)
    output_path = Path(args.out)
    report_path = Path(args.json_report) if args.json_report is not None else None
    decisions_path = (
        Path(args.decisions_file) if getattr(args, "decisions_file", None) is not None else None
    )
    direction = SnesToDsDirection(
        snes_version=getattr(args, "snes_version", None) or "usa",
        ds_version=getattr(args, "ds_version", "usa"),
    )
    policy = build_policy_from_args(args)
    try:
        sidecar_paths = locate_sidecars(
            args,
            mode=policy.sidecar,
            source_path=snes_path,
            output_path=output_path,
            dry_run=args.dry_run,
        )
        collision_paths: list[tuple[str, Path]] = [
            ("--snes", snes_path),
            ("--ds-template", template_path),
        ]
        if decisions_path is not None:
            collision_paths.append(("--decisions-file", decisions_path))
        collision_paths.append(("--out", output_path))
        if report_path is not None:
            collision_paths.append(("--json-report", report_path))
        _validate_distinct_paths(collision_paths + sidecar_paths.collision_paths())
        file_decisions, cli_decisions = load_decision_inputs_from_args(args)
        source_bytes = snes_path.read_bytes()
        sidecar_input = load_sidecar_input(
            sidecar_paths,
            source_format=_FORWARD_SPEC.source_format,
            target_format=_FORWARD_SPEC.target_format,
            source_slot=args.snes_slot - 1,
            source_lineage=lambda: direction.source_lineage(source_bytes, args.snes_slot - 1),
        )
        profile = get_target_profile(getattr(args, "target_profile", None))
        template_bytes = template_path.read_bytes()
        _print_input_identity(
            source_bytes, "snes-raw", args.snes_slot - 1, "source", args.snes_version
        )
        _print_input_identity(template_bytes, "ds-raw", args.ds_slot - 1, "destination")
        execute = partial(
            direction.execute_conversion,
            source_bytes=source_bytes,
            source_slot=args.snes_slot - 1,
            target_bytes=template_bytes,
            target_slot=args.ds_slot - 1,
            profile=profile,
            policy=policy,
            supplied_decisions=file_decisions,
            cli_overrides=cli_decisions,
            output_wrapper=_selected_output_wrapper(args),
            input_wrapper_hint=_selected_input_wrapper_hint(args),
            sidecar_entries=sidecar_input.entries,
            sidecar_story=sidecar_input.story,
            unlock_new_game_plus=getattr(args, "unlock_new_game_plus", False),
        )
        preview = execute(dry_run=True)
        cause = refusal_cause(preview.report)
        if not args.dry_run and error_summary(preview.plan) is not None and cause is not None:
            raise SaveconvError(cause)
        execution = preview if args.dry_run else execute(dry_run=False)
        execution = replace(
            execution,
            report=replace(
                report_input_identity(
                    execution.report,
                    source_bytes,
                    template_bytes,
                    snes_version=getattr(args, "snes_version", None),
                ),
                source_file=_file_provenance(snes_path, source_bytes),
                template_file=_file_provenance(template_path, template_bytes),
            ),
        )
    except (OSError, SaveconvError) as exc:
        print(f"error: {explain_failure(str(exc))}", file=sys.stderr)
        return 2
    try:
        result = _finalize_execution_output(
            execution,
            output_path=output_path,
            report_path=report_path,
            dry_run=args.dry_run,
            sidecar_paths=sidecar_paths,
            sidecar_input=sidecar_input,
            force=getattr(args, "force", False),
            print_plan=getattr(args, "print_plan", False),
            facts=input_facts(
                source_bytes,
                template_bytes,
                execution.report,
                args.snes_version or "usa",
                getattr(args, "ds_version", None),
                _selected_output_wrapper(args),
            ),
        )
        return result
    except (OSError, SaveconvError) as exc:
        print(f"error: {explain_failure(str(exc))}", file=sys.stderr)
        return 2


def run_ds_to_snes(args: argparse.Namespace) -> int:
    """Convert one DS source slot into one SNES template slot."""

    ds_path = Path(args.ds)
    template_path = Path(args.snes_template)
    output_path = Path(args.out)
    report_path = Path(args.json_report) if args.json_report is not None else None
    decisions_path = (
        Path(args.decisions_file) if getattr(args, "decisions_file", None) is not None else None
    )
    direction = DsToSnesDirection(snes_version=args.snes_version or "usa")
    policy = build_policy_from_args(args)
    try:
        sidecar_paths = locate_sidecars(
            args,
            mode=policy.sidecar,
            source_path=ds_path,
            output_path=output_path,
            dry_run=args.dry_run,
        )
        collision_paths: list[tuple[str, Path]] = [
            ("--ds", ds_path),
            ("--snes-template", template_path),
        ]
        if decisions_path is not None:
            collision_paths.append(("--decisions-file", decisions_path))
        collision_paths.append(("--out", output_path))
        if report_path is not None:
            collision_paths.append(("--json-report", report_path))
        _validate_distinct_paths(collision_paths + sidecar_paths.collision_paths())
        file_decisions, cli_decisions = load_decision_inputs_from_args(args)
        source_bytes = ds_path.read_bytes()
        sidecar_input = load_sidecar_input(
            sidecar_paths,
            source_format=_REVERSE_SPEC.source_format,
            target_format=_REVERSE_SPEC.target_format,
            source_slot=args.ds_slot - 1,
            source_lineage=lambda: direction.source_lineage(source_bytes, args.ds_slot - 1),
        )
        profile = get_write_target_profile(getattr(args, "target_profile", None))
        template_bytes = template_path.read_bytes()
        _print_input_identity(source_bytes, "ds-raw", args.ds_slot - 1, "source")
        _print_input_identity(
            template_bytes, "snes-raw", args.snes_slot - 1, "destination", args.snes_version
        )
        execute = partial(
            direction.execute_conversion,
            source_bytes=source_bytes,
            source_slot=args.ds_slot - 1,
            target_bytes=template_bytes,
            target_slot=args.snes_slot - 1,
            profile=profile,
            policy=policy,
            supplied_decisions=file_decisions,
            cli_overrides=cli_decisions,
            sidecar_entries=sidecar_input.entries,
            sidecar_story=sidecar_input.story,
            unlock_new_game_plus=getattr(args, "unlock_new_game_plus", False),
        )
        preview = execute(dry_run=True)
        cause = refusal_cause(preview.report)
        if not args.dry_run and error_summary(preview.plan) is not None and cause is not None:
            raise SaveconvError(cause)
        execution = preview if args.dry_run else execute(dry_run=False)
        execution = replace(
            execution,
            report=replace(
                report_input_identity(
                    execution.report,
                    source_bytes,
                    template_bytes,
                    snes_version=getattr(args, "snes_version", None),
                ),
                source_file=_file_provenance(ds_path, source_bytes),
                template_file=_file_provenance(template_path, template_bytes),
            ),
        )
    except (OSError, SaveconvError) as exc:
        print(f"error: {explain_failure(str(exc))}", file=sys.stderr)
        return 2
    try:
        result = _finalize_execution_output(
            execution,
            output_path=output_path,
            report_path=report_path,
            dry_run=args.dry_run,
            sidecar_paths=sidecar_paths,
            sidecar_input=sidecar_input,
            force=getattr(args, "force", False),
            print_plan=getattr(args, "print_plan", False),
            facts=input_facts(
                source_bytes,
                template_bytes,
                execution.report,
                args.snes_version or "usa",
                getattr(args, "ds_version", None),
            ),
        )
        return result
    except (OSError, SaveconvError) as exc:
        print(f"error: {explain_failure(str(exc))}", file=sys.stderr)
        return 2


def run_inspect_ds_raw(args: argparse.Namespace) -> int:
    """Inspect one raw DS save and print a JSON report."""

    try:
        report = build_ds_raw_inspection_report(Path(args.path))
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def run_snapshot_ds_raw(args: argparse.Namespace) -> int:
    """Write one DS inspection report to disk and print the output path."""

    input_path = Path(args.path)
    output_path = Path(args.out) if args.out is not None else default_snapshot_path(input_path)
    try:
        _validate_distinct_paths((("input", input_path), ("--out", output_path)))
        written_path = write_ds_raw_inspection_snapshot(input_path, output_path=output_path)
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(str(written_path))
    return 0


def run_compare_ds_raw(args: argparse.Namespace) -> int:
    """Compare two raw DS saves and print a JSON diff report."""

    try:
        report = build_ds_raw_diff_report(Path(args.before), Path(args.after))
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def run_validate_ds_runtime_crosswalk(args: argparse.Namespace) -> int:
    """Validate observed DS save-to-runtime RAM mirror regions."""

    ram_dump_path = Path(args.ram_dump) if args.ram_dump is not None else None
    try:
        report = build_ds_runtime_crosswalk_report(
            Path(args.path),
            slot_index=args.ds_slot - 1,
            ram_dump_path=ram_dump_path,
        )
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["status"] == "failed" else 0


def run_summarize_ds_compare_reports(args: argparse.Namespace) -> int:
    """Summarize saved DS compare reports and print one JSON aggregation."""

    try:
        report = summarize_ds_compare_reports([Path(path) for path in args.paths])
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def run_summarize_ds_inspection_reports(args: argparse.Namespace) -> int:
    """Summarize saved DS inspection reports and print one JSON aggregation."""

    try:
        report = summarize_ds_inspection_reports([Path(path) for path in args.paths])
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def run_inspect_snes_raw(args: argparse.Namespace) -> int:
    """Inspect one raw SNES save and print a JSON report."""

    try:
        report = build_snes_raw_inspection_report(Path(args.path))
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def run_snapshot_snes_raw(args: argparse.Namespace) -> int:
    """Write one SNES inspection report to disk and print the output path."""

    input_path = Path(args.path)
    output_path = Path(args.out) if args.out is not None else default_snes_snapshot_path(input_path)
    try:
        _validate_distinct_paths((("input", input_path), ("--out", output_path)))
        written_path = write_snes_raw_inspection_snapshot(input_path, output_path=output_path)
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(str(written_path))
    return 0


def run_probe_fixture(args: argparse.Namespace) -> int:
    """Probe one local fixture file and print a fingerprint report."""

    try:
        report = probe_fixture_file(Path(args.path)).to_dict()
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def run_index_fixture_corpus(args: argparse.Namespace) -> int:
    """Index likely save fixtures under one local root path and print JSON."""

    try:
        report = index_fixture_corpus(Path(args.root))
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def run_validate_fixture_manifest(args: argparse.Namespace) -> int:
    """Validate one fixture manifest and print a JSON summary."""

    try:
        report = validate_fixture_manifest(Path(args.path))
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _use_utf8_stdout() -> None:
    """Emit JSON reports as UTF-8 even when stdout is a pipe in a legacy code page.

    Windows encodes redirected stdout with the ANSI code page, which cannot represent
    Japanese or full-width save names and would crash ``print`` mid-report.
    """

    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if reconfigure is not None:
        # Keep the stream's error handler; reconfigure would otherwise reset it to strict.
        reconfigure(encoding="utf-8", errors=sys.stdout.errors)


def _write_refusal_report(args: argparse.Namespace, detail: str) -> None:
    """Publish pre-plan refusals without replacing any input or an existing report."""
    if args.json_report is None or classify_refusal(detail)["kind"] == "conversion":
        return
    path = Path(args.json_report)
    inputs = [
        Path(value)
        for name in (
            "out",
            "source",
            "destination",
            "snes",
            "ds",
            "ds_template",
            "snes_template",
            "sidecar_in",
        )
        if (value := getattr(args, name, None)) is not None
    ]
    _validate_distinct_paths(
        [("input", item) for item in dict.fromkeys(inputs)] + [("report", path)]
    )
    require_fresh([path], False)
    _commit_staged_writes(_stage_pending_writes(((path, _json_bytes(refused_result(detail))),)))


def _run_player_command(args: argparse.Namespace) -> int:
    """Keep a refusal's root cause ahead of optional default/version announcements."""
    messages = io.StringIO()
    with redirect_stderr(messages):
        try:
            prepare(args)
            handler = run_snes_to_ds if args.command == "snes-to-ds" else run_ds_to_snes
            result = handler(args)
        except (OSError, SaveconvError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            result = 2
    lines = messages.getvalue().splitlines(keepends=True)
    if result:
        detail = "".join(
            line.removeprefix("error: ") for line in lines if line.startswith("error:")
        )
        if detail and not (args.json_report is not None and Path(args.json_report).exists()):
            # Preserve the original cause; report-path collisions must never mask it.
            with suppress(SaveconvError, OSError):
                _write_refusal_report(args, detail.strip())
        lines.sort(key=lambda line: not line.startswith("error:"))
    print("".join(lines), end="", file=sys.stderr)
    return result


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return an exit code."""

    _use_utf8_stdout()
    arguments = list(argv) if argv is not None else sys.argv[1:]
    legacy = bool(
        arguments
        and arguments[0]
        in {
            "convert",
            "snes-to-ds",
            "ds-to-snes",
            "ds-to-steam",
            "steam-to-ds",
            "inspect-ds-raw",
            "snapshot-ds-raw",
            "compare-ds-raw",
            "validate-ds-runtime-crosswalk",
            "summarize-ds-compare-reports",
            "summarize-ds-inspection-reports",
            "inspect-snes-raw",
            "snapshot-snes-raw",
            "probe-fixture",
            "index-fixture-corpus",
            "validate-fixture-manifest",
        }
    )
    parser = build_parser() if legacy else build_continue_parser()
    if not arguments:
        parser.print_help(sys.stderr)
        return 2
    args = parser.parse_args(arguments)
    if getattr(args, "positional_surface", False) and args.dry_run:
        args.json_report = None
    if args.command in PLAYER_COMMANDS:
        return _run_player_command(args)
    return args.handler(args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
