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
from typing import Any, cast

from saveconv.cli_continue import build_parser as build_continue_parser
from saveconv.cli_identity import report_input_identity, selected_identity_warnings
from saveconv.cli_player import (
    ConversionRequest,
    explain_failure,
    is_steam,
    prepare,
    refusal_cause,
    require_fresh,
)
from saveconv.cli_sidecar import (
    SidecarInput,
    SidecarPaths,
    annotate_report,
    load_sidecar_input,
    sidecar_file,
)
from saveconv.cli_steam import run_steam
from saveconv.core.errors import SaveconvError
from saveconv.core.paths import validate_distinct_paths as _validate_distinct_paths
from saveconv.core.plans.conversion_plan import ConversionPlan, error_summary
from saveconv.core.plans.report import ConversionReport, FileProvenance
from saveconv.core.policies.mismatch_policy import SidecarMode
from saveconv.core.sidecars.document import SidecarStory
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirectionSpec,
    get_write_target_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesToDsDirection,
    SnesToDsDirectionSpec,
    get_target_profile,
)
from saveconv.player_actions import cli_result_text
from saveconv.player_refusals import classify_refusal
from saveconv.player_result import build_result, input_facts, refused_result
from saveconv.player_summary import build_player_summary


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

    return FileProvenance(path=str(path), sha256=hashlib.sha256(payload).hexdigest())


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
        # Same shape as a refusal without --preview: readers find the cause in one place,
        # and the text must not describe a write that would never happen.
        detail = refusal_cause(report) or errors
        refusal = cast(dict[str, object], refused_result(detail)["refusal"])
        payload.update(status="refused", refusal=refusal, actions=[], text=refusal["message"])
        cast(dict[str, object], payload["technical"])["detail"] = detail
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
    facts: dict[str, object] | None = None,
) -> int:
    dynamic_execution = cast(Any, execution)
    plan = cast(ConversionPlan, dynamic_execution.plan)
    report = cast(ConversionReport, dynamic_execution.report)
    output_bytes = cast(bytes | None, dynamic_execution.output_bytes)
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
            report_path.write_bytes(_json_bytes(payload))
        errors = error_summary(plan)
        if errors is not None:
            # The real write would refuse; say why here too, with the same exit status.
            cause = refusal_cause(report) or explain_failure(errors)
            print(
                f"error: a real write would refuse: {cause}",
                file=sys.stderr,
            )
            return 2
        print(cli_result_text(payload), file=sys.stderr)
        return 0
    if output_path is None:
        raise SaveconvError("--out is required unless --preview is used")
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
    print(cli_result_text(payload), file=sys.stderr)
    print(str(output_path))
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


def _run_conversion(request: ConversionRequest, identity_warnings: list[str]) -> int:
    """Convert one selected slot between SNES and DS."""

    direction = request.direction
    if isinstance(direction, SnesToDsDirection):
        spec, get_profile = SnesToDsDirectionSpec(), get_target_profile
        convert = partial(direction.execute_conversion, output_wrapper=request.output_wrapper)
    else:
        spec, get_profile = DsToSnesDirectionSpec(), get_write_target_profile
        convert = direction.execute_conversion

    collision_paths = [
        ("SOURCE", request.source),
        ("DESTINATION", request.destination),
        ("--out", request.output),
    ]
    if request.report is not None:
        collision_paths.append(("--report", request.report))
    _validate_distinct_paths(collision_paths + request.sidecars.collision_paths())
    source_bytes = request.source.read_bytes()
    sidecar_input = load_sidecar_input(
        request.sidecars,
        source_format=spec.source_format,
        target_format=spec.target_format,
        source_slot=request.source_slot,
        source_lineage=lambda: direction.source_lineage(source_bytes, request.source_slot),
        source_new_game_plus=lambda: direction.source_new_game_plus(
            source_bytes, request.source_slot
        ),
    )
    profile = get_profile(request.profile_id)
    template_bytes = request.destination.read_bytes()
    snes_version = request.snes_version or "usa"
    # Keep the source clues if inspecting the destination or executing the plan refuses.
    identity_warnings.extend(
        selected_identity_warnings(
            source_bytes, spec.source_format, request.source_slot, "source", snes_version
        )
    )
    identity_warnings.extend(
        selected_identity_warnings(
            template_bytes,
            spec.target_format,
            request.destination_slot,
            "destination",
            snes_version,
        )
    )
    execute = partial(
        convert,
        source_bytes=source_bytes,
        source_slot=request.source_slot,
        target_bytes=template_bytes,
        target_slot=request.destination_slot,
        profile=profile,
        policy=request.policy,
        sidecar_entries=sidecar_input.entries,
        sidecar_story=sidecar_input.story,
        sidecar_lineage=sidecar_input.lineage,
        unlock_new_game_plus=request.unlock_new_game_plus,
    )
    preview = execute(dry_run=True)
    cause = refusal_cause(preview.report)
    if not request.dry_run and error_summary(preview.plan) is not None and cause is not None:
        raise SaveconvError(cause)
    execution = preview if request.dry_run else execute(dry_run=False)
    execution = replace(
        execution,
        report=replace(
            report_input_identity(
                execution.report,
                source_bytes,
                template_bytes,
                snes_version=request.snes_version,
                detected=request.snes_version_detected,
            ),
            source_file=_file_provenance(request.source, source_bytes),
            template_file=_file_provenance(request.destination, template_bytes),
        ),
    )
    return _finalize_execution_output(
        execution,
        output_path=request.output,
        report_path=request.report,
        dry_run=request.dry_run,
        sidecar_paths=request.sidecars,
        sidecar_input=sidecar_input,
        force=request.force,
        facts=input_facts(
            source_bytes,
            template_bytes,
            execution.report,
            snes_version,
            request.ds_version,
            request.output_wrapper,
        ),
    )


def use_utf8_stdout() -> None:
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
        for name in ("out", "source", "destination", "ds", "ds_template", "sidecar_in")
        if (value := getattr(args, name, None)) is not None
    ]
    _validate_distinct_paths(
        [("input", item) for item in dict.fromkeys(inputs)] + [("report", path)]
    )
    if is_steam(Path(args.source)) or is_steam(Path(args.destination)):
        from saveconv.cli_steam_io import validate_paths

        validate_paths(inputs, [path])
    require_fresh([path], False)
    _commit_staged_writes(_stage_pending_writes(((path, _json_bytes(refused_result(detail))),)))


def _run_player_command(args: argparse.Namespace) -> int:
    """Keep a refusal's root cause ahead of optional default/version announcements."""
    messages = io.StringIO()
    identity_warnings: list[str] = []
    refusal_detail: str | None = None
    with redirect_stderr(messages):
        try:
            request = prepare(args)
            result = (
                run_steam(args) if request is None else _run_conversion(request, identity_warnings)
            )
        except (OSError, SaveconvError) as exc:
            refusal_detail = str(exc)
            print(f"error: {explain_failure(str(exc))}", file=sys.stderr)
            result = 2
    lines = messages.getvalue().splitlines(keepends=True)
    if result:
        detail = "".join(
            line.removeprefix("error: ") for line in lines if line.startswith("error:")
        )
        if detail and not (args.json_report is not None and Path(args.json_report).exists()):
            # Preserve the original cause; report-path collisions must never mask it.
            with suppress(SaveconvError, OSError):
                _write_refusal_report(
                    args,
                    (detail.strip() if refusal_detail is None else refusal_detail)
                    + "\n"
                    + "\n".join(identity_warnings),
                )
        lines = [line for line in lines if line.startswith("error:")]
    else:
        lines.sort(key=_announcement_order)
    print("".join(lines), end="", file=sys.stderr)
    return result


def _announcement_order(line: str) -> int:
    for rank, prefixes in enumerate(
        (
            ("Continuing your",),
            (
                "Source slot",
                "Destination slot",
                "Steam source",
                "Steam destination",
                "SNES names",
                "DS destination",
                "Note: USA SNES",
            ),
            ("Wrote ", "Would write ", "Restoration file written:"),
        )
    ):
        if line.startswith(prefixes):
            return rank
    return 4 if line.startswith("Load slot") else 3


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return an exit code."""

    use_utf8_stdout()
    arguments = list(argv) if argv is not None else sys.argv[1:]
    parser = build_continue_parser()
    if not arguments:
        parser.print_help(sys.stderr)
        return 2
    args = parser.parse_args(arguments)
    return _run_player_command(args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
