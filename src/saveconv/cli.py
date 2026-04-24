"""CLI entrypoint for the save conversion toolchain."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from collections.abc import Sequence
from contextlib import suppress
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Literal, cast

from saveconv import __version__
from saveconv.core.errors import SaveconvError
from saveconv.core.fixtures import (
    index_fixture_corpus,
    probe_fixture_file,
    validate_fixture_manifest,
)
from saveconv.core.plans.conversion_plan import AppliedDecision, ConversionPlan
from saveconv.core.plans.report import ConversionReport, TemplateSelectionPayload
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
from saveconv.games.chrono_trigger.batch_auto import (
    build_batch_auto_snes_to_ds_report,
    summarize_batch_auto_snes_to_ds_reports,
)
from saveconv.games.chrono_trigger.catalog_validation import validate_ds_template_catalog
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirection,
    get_write_target_profile,
)
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    available_target_profiles as available_reverse_target_profiles,
)
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    get_target_profile as get_reverse_target_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesToDsDirection,
    SnesToDsExecution,
    available_target_profiles,
    get_target_profile,
)
from saveconv.games.chrono_trigger.ds_runtime_crosswalk import (
    build_ds_runtime_crosswalk_report,
)
from saveconv.games.chrono_trigger.template_compatibility import (
    RankedTemplateCandidate,
    assess_template_selection_policy,
)


def add_resolution_args(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    """Add shared policy and decision flags for future conversion commands."""

    parser.add_argument(
        "--policy",
        choices=[mode.value for mode in PolicyMode],
        help="Base mismatch-policy profile.",
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--on-ambiguous",
        choices=[behavior.value for behavior in AmbiguousBehavior],
        help="Override how unresolved ambiguity is handled.",
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--on-lossy",
        choices=[behavior.value for behavior in LossyBehavior],
        help="Override how lossy mappings are handled.",
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--sidecar",
        choices=[mode.value for mode in SidecarMode],
        help="Override sidecar behavior for lossy runs.",
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Leave unresolved prompts available for future interactive resolution.",
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--decision",
        action="append",
        metavar="KEY=VALUE",
        help="Apply one per-run decision override by decision id or field path.",
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--decisions-file",
        help="Load decision overrides from a JSON bundle file.",
        default=argparse.SUPPRESS,
    )
    return parser


def _base_policy_from_name(name: str) -> ConversionPolicy:
    if name == PolicyMode.STRICT.value:
        return strict_policy()
    if name == PolicyMode.PERMISSIVE.value:
        return permissive_policy()
    return compatible_policy()


def build_policy_from_args(args: argparse.Namespace) -> ConversionPolicy:
    """Build one conversion policy from parsed CLI arguments."""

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
            policy.sidecar
            if getattr(args, "sidecar", None) is None
            else SidecarMode(args.sidecar)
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
    """Build the top-level CLI parser."""

    parser = argparse.ArgumentParser(
        prog="ct-convert",
        description=(
            "Chrono Trigger save conversion tooling. Use auto-snes-to-ds for the "
            "standard migration workflow; use snes-to-ds when you need to supply "
            "a template manually."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    subparsers = parser.add_subparsers(dest="command")
    snes_to_ds = add_resolution_args(
        subparsers.add_parser(
            "snes-to-ds",
            help="Manual workflow: convert one SNES slot into one chosen DS template slot.",
        )
    )
    snes_to_ds.add_argument("--snes", required=True, help="Path to a raw Chrono Trigger SNES save.")
    snes_to_ds.add_argument(
        "--snes-slot",
        required=True,
        type=int,
        choices=(1, 2, 3),
        help="1-based SNES source slot number.",
    )
    snes_to_ds.add_argument(
        "--ds-template",
        required=True,
        help="Path to a raw DS .sav or DeSmuME .dsv template save.",
    )
    snes_to_ds.add_argument(
        "--ds-slot",
        required=True,
        type=int,
        choices=(1, 2, 3),
        help="1-based DS target slot number.",
    )
    snes_to_ds.add_argument(
        "--target-profile",
        choices=[profile.profile_id for profile in available_target_profiles()],
        help=(
            "Maintenance/debug capability-profile override. Defaults to "
            "chrono_trigger.ds.safe_v1 on the manual path so hand-picked templates "
            "stay conservative by default. Use chrono_trigger.ds.default or "
            "safe_v2 explicitly when you need the broader migration write surface."
        ),
    )
    snes_to_ds.add_argument(
        "--out",
        help="Output path for the converted DS save. Required unless --dry-run is used.",
    )
    snes_to_ds.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the resolved conversion plan JSON instead of writing an output save.",
    )
    snes_to_ds.add_argument(
        "--json-report",
        help="Optional path to write a machine-readable conversion report JSON.",
    )
    wrapper_group = snes_to_ds.add_mutually_exclusive_group()
    wrapper_group.add_argument(
        "--output-raw",
        action="store_true",
        help="Force raw .sav output even when the template input is wrapped.",
    )
    wrapper_group.add_argument(
        "--output-dsv",
        action="store_true",
        help="Force DeSmuME .dsv output even when the template input is raw.",
    )
    input_wrapper_group = snes_to_ds.add_mutually_exclusive_group()
    input_wrapper_group.add_argument(
        "--template-raw",
        action="store_true",
        help="Treat --ds-template as a raw DS save if wrapper detection is ambiguous.",
    )
    input_wrapper_group.add_argument(
        "--template-dsv",
        action="store_true",
        help="Treat --ds-template as a DeSmuME .dsv wrapper if detection is ambiguous.",
    )
    snes_to_ds.set_defaults(handler=run_snes_to_ds)
    ds_to_snes = add_resolution_args(
        subparsers.add_parser(
            "ds-to-snes",
            help="Convert one DS slot into one chosen SNES template slot.",
        )
    )
    ds_to_snes.add_argument(
        "--ds",
        required=True,
        help="Path to a raw Chrono Trigger DS save.",
    )
    ds_to_snes.add_argument(
        "--ds-slot",
        required=True,
        type=int,
        choices=(1, 2, 3),
        help="1-based DS source slot number.",
    )
    ds_to_snes.add_argument(
        "--snes-template",
        required=True,
        help="Path to a raw Chrono Trigger SNES template save.",
    )
    ds_to_snes.add_argument(
        "--snes-slot",
        required=True,
        type=int,
        choices=(1, 2, 3),
        help="1-based SNES target slot number.",
    )
    ds_to_snes.add_argument(
        "--target-profile",
        choices=[
            profile.profile_id
            for profile in available_reverse_target_profiles()
            if profile.profile_id != "chrono_trigger.snes.report_v1"
        ],
        help=(
            "Reverse write capability-profile override. Defaults to "
            "chrono_trigger.snes.default."
        ),
    )
    ds_to_snes.add_argument(
        "--out",
        help="Output path for the converted SNES save. Required unless --dry-run is used.",
    )
    ds_to_snes.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the resolved reverse conversion plan JSON instead of writing output bytes.",
    )
    ds_to_snes.add_argument(
        "--json-report",
        help="Optional path to write a machine-readable reverse conversion report JSON.",
    )
    ds_to_snes.set_defaults(handler=run_ds_to_snes)
    ds_to_snes_report = add_resolution_args(
        subparsers.add_parser(
            "ds-to-snes-report",
            help=(
                "Reverse dry-run: plan one DS slot into one SNES slot "
                "without writing output bytes."
            ),
        )
    )
    ds_to_snes_report.add_argument(
        "--ds",
        required=True,
        help="Path to a raw Chrono Trigger DS save.",
    )
    ds_to_snes_report.add_argument(
        "--ds-slot",
        required=True,
        type=int,
        choices=(1, 2, 3),
        help="1-based DS source slot number.",
    )
    ds_to_snes_report.add_argument(
        "--target-profile",
        choices=[profile.profile_id for profile in available_reverse_target_profiles()],
        help=(
            "Reverse dry-run capability-profile override. Defaults to "
            "chrono_trigger.snes.report_v1."
        ),
    )
    ds_to_snes_report.add_argument(
        "--json-report",
        help="Optional path to write a machine-readable reverse dry-run report JSON.",
    )
    ds_to_snes_report.set_defaults(handler=run_ds_to_snes_report)
    rank_ds_templates = subparsers.add_parser(
        "rank-ds-templates",
        help="Rank curated DS templates for one SNES source slot.",
    )
    rank_ds_templates.add_argument(
        "--snes",
        required=True,
        help="Path to a raw Chrono Trigger SNES save.",
    )
    rank_ds_templates.add_argument(
        "--snes-slot",
        required=True,
        type=int,
        choices=(1, 2, 3),
        help="1-based SNES source slot number.",
    )
    rank_ds_templates.add_argument(
        "--top",
        type=int,
        help="Optional maximum number of ranked templates to print.",
    )
    rank_ds_templates.add_argument(
        "--exclude-supporting-only",
        action="store_true",
        help="Exclude supporting-only catalog templates from the ranking output.",
    )
    rank_ds_templates.set_defaults(handler=run_rank_ds_templates)
    validate_catalog = subparsers.add_parser(
        "validate-ds-template-catalog",
        help="Validate curated DS template catalog entries against local save bytes.",
    )
    validate_catalog.add_argument(
        "--root",
        default=".",
        help="Root used to resolve relative catalog paths. Defaults to the current directory.",
    )
    validate_catalog.add_argument(
        "--exclude-supporting-only",
        action="store_true",
        help="Skip supporting-only catalog templates during validation.",
    )
    validate_catalog.set_defaults(handler=run_validate_ds_template_catalog)
    batch_auto = add_resolution_args(
        subparsers.add_parser(
            "batch-auto-snes-to-ds",
            help="Dry-run auto SNES-to-DS migration across a SNES fixture manifest.",
        )
    )
    batch_auto.add_argument(
        "--manifest",
        required=True,
        help="Path to a validated fixture manifest containing SNES raw fixtures.",
    )
    batch_auto.add_argument(
        "--dry-run",
        action="store_true",
        help="Required. Batch mode currently emits dry-run planning reports only.",
    )
    batch_auto.add_argument(
        "--out-report",
        required=True,
        help="Path to write the aggregate batch JSON report.",
    )
    batch_auto.add_argument(
        "--template-root",
        default=".",
        help="Root used to resolve relative curated DS template paths.",
    )
    batch_auto.add_argument(
        "--target-profile",
        choices=[profile.profile_id for profile in available_target_profiles()],
        help=(
            "Capability-profile override. Defaults to chrono_trigger.ds.default, "
            "matching the standard auto migration surface."
        ),
    )
    batch_auto.add_argument(
        "--exclude-supporting-only",
        action="store_true",
        help="Do not consider supporting-only catalog templates.",
    )
    batch_auto.set_defaults(handler=run_batch_auto_snes_to_ds)
    summarize_batch_auto = subparsers.add_parser(
        "summarize-batch-auto-snes-to-ds",
        help="Aggregate one or more batch auto SNES-to-DS JSON reports.",
    )
    summarize_batch_auto.add_argument(
        "paths",
        nargs="+",
        help="Path(s) to batch-auto-snes-to-ds JSON reports.",
    )
    summarize_batch_auto.set_defaults(handler=run_summarize_batch_auto_snes_to_ds)
    auto_snes_to_ds = add_resolution_args(
        subparsers.add_parser(
            "auto-snes-to-ds",
            help=(
                "Primary workflow: auto-pick the best curated DS template and "
                "convert one SNES slot."
            ),
        )
    )
    auto_snes_to_ds.add_argument(
        "--snes",
        required=True,
        help="Path to a raw Chrono Trigger SNES save.",
    )
    auto_snes_to_ds.add_argument(
        "--snes-slot",
        required=True,
        type=int,
        choices=(1, 2, 3),
        help="1-based SNES source slot number.",
    )
    auto_snes_to_ds.add_argument(
        "--target-profile",
        choices=[profile.profile_id for profile in available_target_profiles()],
        help=(
            "Maintenance/debug capability-profile override. Defaults to "
            "chrono_trigger.ds.default, which uses the standard migration write "
            "surface behind auto template-selection policy gates. Legacy "
            "safe_v1/safe_v2 ids remain available for compatibility and debugging."
        ),
    )
    auto_snes_to_ds.add_argument(
        "--exclude-supporting-only",
        action="store_true",
        help="Do not auto-pick supporting-only catalog templates.",
    )
    auto_snes_to_ds.add_argument(
        "--allow-untrusted-template",
        action="store_true",
        help=(
            "Allow real writes when the best curated template is risky, unknown, "
            "or supporting-only. Incompatible templates remain blocked."
        ),
    )
    auto_snes_to_ds.add_argument(
        "--out",
        help="Output path for the converted DS save. Required unless --dry-run is used.",
    )
    auto_snes_to_ds.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the resolved conversion plan JSON instead of writing an output save.",
    )
    auto_snes_to_ds.add_argument(
        "--json-report",
        help="Optional path to write a machine-readable conversion report JSON.",
    )
    auto_output_group = auto_snes_to_ds.add_mutually_exclusive_group()
    auto_output_group.add_argument(
        "--output-raw",
        action="store_true",
        help="Force raw .sav output. This is also the default for auto-selected templates.",
    )
    auto_output_group.add_argument(
        "--output-dsv",
        action="store_true",
        help="Wrap the selected raw template output as DeSmuME .dsv.",
    )
    auto_snes_to_ds.set_defaults(handler=run_auto_snes_to_ds)
    inspect_ds_raw = subparsers.add_parser(
        "inspect-ds-raw",
        help="Inspect one raw Chrono Trigger DS save and print a JSON summary.",
    )
    inspect_ds_raw.add_argument("path", help="Path to a raw Chrono Trigger DS .sav file.")
    inspect_ds_raw.set_defaults(handler=run_inspect_ds_raw)
    snapshot_ds_raw = subparsers.add_parser(
        "snapshot-ds-raw",
        help="Write a JSON inspection snapshot next to one raw Chrono Trigger DS save.",
    )
    snapshot_ds_raw.add_argument("path", help="Path to a raw Chrono Trigger DS .sav file.")
    snapshot_ds_raw.add_argument(
        "--out",
        help="Optional output path for the JSON snapshot. Defaults to <input>.inspect.json.",
    )
    snapshot_ds_raw.set_defaults(handler=run_snapshot_ds_raw)
    compare_ds_raw = subparsers.add_parser(
        "compare-ds-raw",
        help="Compare two raw Chrono Trigger DS saves and print a JSON diff summary.",
    )
    compare_ds_raw.add_argument("before", help="Path to the baseline raw Chrono Trigger DS .sav.")
    compare_ds_raw.add_argument("after", help="Path to the changed raw Chrono Trigger DS .sav.")
    compare_ds_raw.set_defaults(handler=run_compare_ds_raw)
    validate_ds_runtime_crosswalk = subparsers.add_parser(
        "validate-ds-runtime-crosswalk",
        help=(
            "Predict or validate observed DS save-to-runtime RAM mirror regions "
            "for one slot."
        ),
    )
    validate_ds_runtime_crosswalk.add_argument(
        "path",
        help="Path to a raw Chrono Trigger DS .sav file.",
    )
    validate_ds_runtime_crosswalk.add_argument(
        "--ds-slot",
        type=int,
        choices=(1, 2, 3),
        default=3,
        help="1-based DS save slot to validate. Defaults to 3.",
    )
    validate_ds_runtime_crosswalk.add_argument(
        "--ram-dump",
        help=(
            "Optional runtime RAM dump to compare against. Supports binary dumps "
            "or whitespace-separated byte-hex dumps."
        ),
    )
    validate_ds_runtime_crosswalk.set_defaults(
        handler=run_validate_ds_runtime_crosswalk
    )
    summarize_ds_compare_reports_parser = subparsers.add_parser(
        "summarize-ds-compare-reports",
        help="Aggregate saved compare-ds-raw JSON reports into one corpus summary.",
    )
    summarize_ds_compare_reports_parser.add_argument(
        "paths",
        nargs="+",
        help="Path(s) to saved compare-ds-raw JSON reports.",
    )
    summarize_ds_compare_reports_parser.set_defaults(
        handler=run_summarize_ds_compare_reports
    )
    summarize_ds_inspection_reports_parser = subparsers.add_parser(
        "summarize-ds-inspection-reports",
        help=(
            "Aggregate saved inspect-ds-raw or snapshot-ds-raw JSON reports "
            "into one corpus summary."
        ),
    )
    summarize_ds_inspection_reports_parser.add_argument(
        "paths",
        nargs="+",
        help="Path(s) to saved DS inspection JSON reports.",
    )
    summarize_ds_inspection_reports_parser.set_defaults(
        handler=run_summarize_ds_inspection_reports
    )
    inspect_snes_raw = subparsers.add_parser(
        "inspect-snes-raw",
        help="Inspect one raw Chrono Trigger SNES save and print a JSON summary.",
    )
    inspect_snes_raw.add_argument("path", help="Path to a raw Chrono Trigger SNES .srm file.")
    inspect_snes_raw.set_defaults(handler=run_inspect_snes_raw)
    snapshot_snes_raw = subparsers.add_parser(
        "snapshot-snes-raw",
        help="Write a JSON inspection snapshot next to one raw Chrono Trigger SNES save.",
    )
    snapshot_snes_raw.add_argument("path", help="Path to a raw Chrono Trigger SNES .srm file.")
    snapshot_snes_raw.add_argument(
        "--out",
        help="Optional output path for the JSON snapshot. Defaults to <input>.inspect.json.",
    )
    snapshot_snes_raw.set_defaults(handler=run_snapshot_snes_raw)
    probe_fixture = subparsers.add_parser(
        "probe-fixture",
        help="Fingerprint one local save fixture and report which known formats parse.",
    )
    probe_fixture.add_argument("path", help="Path to one local save fixture file.")
    probe_fixture.set_defaults(handler=run_probe_fixture)
    index_fixture = subparsers.add_parser(
        "index-fixture-corpus",
        help="Recursively index likely save fixtures under one local root path.",
    )
    index_fixture.add_argument("root", help="Root directory or file to index.")
    index_fixture.set_defaults(handler=run_index_fixture_corpus)
    validate_fixture = subparsers.add_parser(
        "validate-fixture-manifest",
        help="Validate one fixture provenance manifest against local files.",
    )
    validate_fixture.add_argument("path", help="Path to one fixture manifest JSON file.")
    validate_fixture.set_defaults(handler=run_validate_fixture_manifest)
    return parser


def _selected_output_wrapper(args: argparse.Namespace) -> Literal["match_input", "raw", "dsv"]:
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


def _normalized_path(path: Path) -> Path:
    """Return one normalized path for collision detection."""

    return path.expanduser().resolve(strict=False)


def _validate_distinct_paths(paths: Sequence[tuple[str, Path]]) -> None:
    """Reject CLI path reuse that would overwrite inputs or sibling outputs."""

    seen: dict[Path, str] = {}
    for label, path in paths:
        normalized = _normalized_path(path)
        previous = seen.get(normalized)
        if previous is not None:
            raise SaveconvError(f"{label} must not reuse the same path as {previous}")
        seen[normalized] = label
    for index, (left_label, left_path) in enumerate(paths):
        if not left_path.exists():
            continue
        for right_label, right_path in paths[index + 1 :]:
            if not right_path.exists():
                continue
            _raise_for_existing_alias(
                left_label=left_label,
                left_path=left_path,
                right_label=right_label,
                right_path=right_path,
            )


def _raise_for_existing_alias(
    *,
    left_label: str,
    left_path: Path,
    right_label: str,
    right_path: Path,
) -> None:
    """Reject existing paths that resolve to the same file identity."""

    try:
        if left_path.samefile(right_path):
            raise SaveconvError(
                f"{right_label} must not reuse the same path as {left_label}"
            )
    except OSError:
        try:
            if os.path.samestat(left_path.stat(), right_path.stat()):
                raise SaveconvError(
                    f"{right_label} must not reuse the same path as {left_label}"
                )
        except OSError as exc:
            raise SaveconvError(
                f"could not verify whether {right_label} reuses the same path as {left_label}"
            ) from exc


def _stage_file_write(path: Path, payload: bytes) -> _PendingFileWrite:
    """Write payload bytes to one temporary file beside the final path."""

    file_descriptor, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
    )
    try:
        with os.fdopen(file_descriptor, "wb") as handle:
            handle.write(payload)
    except Exception:
        with suppress(OSError):
            Path(temp_name).unlink()
        raise
    return _PendingFileWrite(final_path=path, temp_path=Path(temp_name))


def _json_bytes(payload: dict[str, object]) -> bytes:
    """Return stable UTF-8 JSON bytes for staged report writes."""

    return (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _stage_pending_writes(items: Sequence[tuple[Path, bytes]]) -> tuple[_PendingFileWrite, ...]:
    """Stage multiple file writes and clean up partial temp files on failure."""

    pending_writes: list[_PendingFileWrite] = []
    try:
        for path, payload in items:
            pending_writes.append(_stage_file_write(path, payload))
    except OSError:
        _cleanup_staged_paths(pending_writes, ())
        raise
    return tuple(pending_writes)


def _finalize_execution_output(
    execution: object,
    *,
    output_path: Path | None,
    report_path: Path | None,
    dry_run: bool,
) -> int:
    dynamic_execution = cast(Any, execution)
    plan = cast(ConversionPlan, dynamic_execution.plan)
    report = cast(ConversionReport, dynamic_execution.report)
    output_bytes = cast(bytes | None, dynamic_execution.output_bytes)
    if dry_run:
        if report_path is not None:
            pending_writes = _stage_pending_writes(
                ((report_path, _json_bytes(report.to_dict())),)
            )
            _commit_staged_writes(pending_writes)
        print(json.dumps(plan.to_dict(), ensure_ascii=False, indent=2))
        return 0
    if output_path is None:
        raise SaveconvError("--out is required unless --dry-run is used")
    if output_bytes is None:
        raise SaveconvError("conversion did not produce output bytes")
    staged_items: list[tuple[Path, bytes]] = [(output_path, output_bytes)]
    if report_path is not None:
        staged_items.append((report_path, _json_bytes(report.to_dict())))
    pending_writes = _stage_pending_writes(staged_items)
    _commit_staged_writes(pending_writes)
    print(str(output_path))
    return 0


def _backup_existing_targets(
    pending_writes: Sequence[_PendingFileWrite],
) -> list[tuple[Path, Path | None]]:
    """Move pre-existing targets aside so staged writes can roll back cleanly."""

    backup_paths: list[tuple[Path, Path | None]] = []
    try:
        for pending in pending_writes:
            backup_path: Path | None = None
            try:
                if pending.final_path.exists():
                    file_descriptor, backup_name = tempfile.mkstemp(
                        prefix=f".{pending.final_path.name}.",
                        suffix=".bak",
                        dir=pending.final_path.parent,
                    )
                    os.close(file_descriptor)
                    backup_path = Path(backup_name)
                    os.replace(pending.final_path, backup_path)
            except OSError:
                if backup_path is not None:
                    with suppress(OSError):
                        backup_path.unlink()
                raise
            backup_paths.append((pending.final_path, backup_path))
    except OSError as exc:
        restore_failures = _restore_backups(backup_paths, ())
        _cleanup_staged_paths((), backup_paths, keep_backups=bool(restore_failures))
        if restore_failures:
            preserved = ", ".join(str(path) for path in restore_failures)
            raise SaveconvError(
                f"staged write rollback failed; backup files preserved at: {preserved}"
            ) from exc
        raise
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
            committed.unlink()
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
    restore_failures: tuple[Path, ...] = ()
    try:
        backup_paths = _backup_existing_targets(pending_writes)
        for pending in pending_writes:
            os.replace(pending.temp_path, pending.final_path)
            committed_paths.append(pending.final_path)
    except OSError as exc:
        restore_failures = _restore_backups(backup_paths, committed_paths)
        if restore_failures:
            preserved = ", ".join(str(path) for path in restore_failures)
            raise SaveconvError(
                f"staged write rollback failed; backup files preserved at: {preserved}"
            ) from exc
        raise
    finally:
        _cleanup_staged_paths(
            pending_writes,
            backup_paths,
            keep_backups=bool(restore_failures),
        )


def run_snes_to_ds(args: argparse.Namespace) -> int:
    """Convert one SNES source slot into one DS template slot."""

    if not args.dry_run and args.out is None:
        print("error: --out is required unless --dry-run is used", file=sys.stderr)
        return 2
    snes_path = Path(args.snes)
    template_path = Path(args.ds_template)
    output_path = Path(args.out) if args.out is not None else None
    report_path = Path(args.json_report) if args.json_report is not None else None
    decisions_path = (
        Path(args.decisions_file) if getattr(args, "decisions_file", None) is not None else None
    )
    direction = SnesToDsDirection()
    policy = build_policy_from_args(args)
    try:
        collision_paths: list[tuple[str, Path]] = [
            ("--snes", snes_path),
            ("--ds-template", template_path),
        ]
        if decisions_path is not None:
            collision_paths.append(("--decisions-file", decisions_path))
        if output_path is not None:
            collision_paths.append(("--out", output_path))
        if report_path is not None:
            collision_paths.append(("--json-report", report_path))
        _validate_distinct_paths(collision_paths)
        file_decisions, cli_decisions = load_decision_inputs_from_args(args)
        execution = direction.execute_conversion(
            source_bytes=snes_path.read_bytes(),
            source_slot=args.snes_slot - 1,
            target_bytes=template_path.read_bytes(),
            target_slot=args.ds_slot - 1,
            profile=get_target_profile(getattr(args, "target_profile", None)),
            policy=policy,
            supplied_decisions=file_decisions,
            cli_overrides=cli_decisions,
            output_wrapper=_selected_output_wrapper(args),
            dry_run=args.dry_run,
            input_wrapper_hint=_selected_input_wrapper_hint(args),
        )
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    try:
        result = _finalize_execution_output(
            execution,
            output_path=output_path,
            report_path=report_path,
            dry_run=args.dry_run,
        )
        summary = _report_outcome_summary(execution)
        if result == 0 and summary is not None:
            print(summary, file=sys.stderr)
        return result
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def run_ds_to_snes(args: argparse.Namespace) -> int:
    """Convert one DS source slot into one SNES template slot."""

    if not args.dry_run and args.out is None:
        print("error: --out is required unless --dry-run is used", file=sys.stderr)
        return 2
    ds_path = Path(args.ds)
    template_path = Path(args.snes_template)
    output_path = Path(args.out) if args.out is not None else None
    report_path = Path(args.json_report) if args.json_report is not None else None
    decisions_path = (
        Path(args.decisions_file) if getattr(args, "decisions_file", None) is not None else None
    )
    direction = DsToSnesDirection()
    policy = build_policy_from_args(args)
    try:
        collision_paths: list[tuple[str, Path]] = [
            ("--ds", ds_path),
            ("--snes-template", template_path),
        ]
        if decisions_path is not None:
            collision_paths.append(("--decisions-file", decisions_path))
        if output_path is not None:
            collision_paths.append(("--out", output_path))
        if report_path is not None:
            collision_paths.append(("--json-report", report_path))
        _validate_distinct_paths(collision_paths)
        file_decisions, cli_decisions = load_decision_inputs_from_args(args)
        execution = direction.execute_conversion(
            source_bytes=ds_path.read_bytes(),
            source_slot=args.ds_slot - 1,
            target_bytes=template_path.read_bytes(),
            target_slot=args.snes_slot - 1,
            profile=get_write_target_profile(getattr(args, "target_profile", None)),
            policy=policy,
            supplied_decisions=file_decisions,
            cli_overrides=cli_decisions,
            dry_run=args.dry_run,
        )
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    try:
        result = _finalize_execution_output(
            execution,
            output_path=output_path,
            report_path=report_path,
            dry_run=args.dry_run,
        )
        summary = _report_outcome_summary(execution)
        if result == 0 and summary is not None:
            print(summary, file=sys.stderr)
        return result
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def run_rank_ds_templates(args: argparse.Namespace) -> int:
    """Rank curated DS templates for one SNES source slot and print JSON."""

    if args.top is not None and args.top < 1:
        print("error: --top must be >= 1", file=sys.stderr)
        return 2
    snes_path = Path(args.snes)
    direction = SnesToDsDirection()
    try:
        ranking = direction.rank_templates(
            source_bytes=snes_path.read_bytes(),
            source_slot=args.snes_slot - 1,
            include_supporting_only=not args.exclude_supporting_only,
            top=args.top,
        )
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    payload = {
        "source": {
            "path": str(snes_path),
            "slot_number": args.snes_slot,
        },
        "source_party": list(ranking.source_party),
        "source_band": ranking.source_band.to_dict(),
        "ranked_templates": [
            item.to_dict()
            | {
                "selection_summary": (
                    "trusted"
                    if item.selection_policy.action == "allow"
                    else "override-only"
                    if item.selection_policy.action == "require_override"
                    else "blocked"
                ),
                "recommended_command": (
                    "auto-snes-to-ds"
                    if item.selection_policy.action == "allow"
                    else f"auto-snes-to-ds {item.selection_policy.override_flag}"
                    if item.selection_policy.override_flag is not None
                    else "rank-ds-templates"
                ),
            }
            for item in ranking.ranked_candidates
        ],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def run_validate_ds_template_catalog(args: argparse.Namespace) -> int:
    """Validate curated DS template catalog entries against local bytes."""

    try:
        report = validate_ds_template_catalog(
            root=Path(args.root),
            include_supporting_only=not args.exclude_supporting_only,
        )
    except (OSError, ValueError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    return 0 if report.status == "ok" else 1


def run_batch_auto_snes_to_ds(args: argparse.Namespace) -> int:
    """Dry-run auto SNES-to-DS migration across a fixture manifest."""

    if not args.dry_run:
        print("error: --dry-run is required for batch-auto-snes-to-ds", file=sys.stderr)
        return 2
    report_path = Path(args.out_report)
    try:
        _validate_distinct_paths(
            [
                ("--manifest", Path(args.manifest)),
                ("--out-report", report_path),
            ]
        )
        report = build_batch_auto_snes_to_ds_report(
            manifest_path=Path(args.manifest),
            profile=get_target_profile(
                getattr(args, "target_profile", None),
                default_profile_id="chrono_trigger.ds.default",
            ),
            policy=build_policy_from_args(args),
            include_supporting_only=not args.exclude_supporting_only,
            template_root=Path(args.template_root),
        )
        report_path.write_text(
            json.dumps(report.to_dict(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except (OSError, ValueError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(str(report_path))
    return 0 if report.status == "ok" else 1


def run_summarize_batch_auto_snes_to_ds(args: argparse.Namespace) -> int:
    """Aggregate one or more batch auto SNES-to-DS JSON reports."""

    try:
        summary = summarize_batch_auto_snes_to_ds_reports(
            [Path(path) for path in args.paths]
        )
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def _selected_template_selection_payload(
    ranked_candidate: RankedTemplateCandidate,
    *,
    override_used: bool,
) -> TemplateSelectionPayload:
    candidate_payload = ranked_candidate.candidate.to_dict()
    return {
        "template_id": ranked_candidate.candidate.template_id,
        "fixture_id": ranked_candidate.candidate.fixture_id,
        "family_id": ranked_candidate.candidate.family_id,
        "spawn_profile_id": ranked_candidate.candidate.spawn_profile_id,
        "path": ranked_candidate.candidate.path,
        "slot_number": ranked_candidate.candidate.slot_number,
        "active_party": list(ranked_candidate.candidate.active_party),
        "selection_role": ranked_candidate.candidate.selection_role,
        "support_level": ranked_candidate.candidate.support_level,
        "rank": ranked_candidate.rank,
        "auto_selected": True,
        "selection_policy": ranked_candidate.selection_policy.to_dict(),
        "party_match": ranked_candidate.party_match.to_dict(),
        "spawn_safety": candidate_payload["spawn_safety"],
        "override_used": override_used,
    }


def _auto_template_summary(execution: SnesToDsExecution) -> str | None:
    template_selection = execution.report.template_selection
    template_compatibility = execution.report.template_compatibility
    if template_selection is None or template_compatibility is None:
        return None
    party_match = template_selection["party_match"]["classification"]
    spawn_level = template_selection["spawn_safety"]["level"]
    policy = template_selection["selection_policy"]["action"]
    summary = (
        "selected template: "
        f"{template_selection['template_id']} "
        f"[family {template_selection['family_id']}; "
        f"compatibility {template_compatibility['classification']}; "
        f"party {party_match}; spawn {spawn_level}; policy {policy}"
    )
    if template_selection["override_used"]:
        summary += "; override used"
    summary += "]"
    return summary


def _format_group_list(groups: object) -> str:
    if not isinstance(groups, list) or not groups:
        return "none"
    items = [item for item in cast(list[object], groups) if isinstance(item, str)]
    return ", ".join(items) if items else "none"


def _format_preservation_posture_counts(posture: object) -> str | None:
    if not isinstance(posture, dict):
        return None
    posture_dict = cast(dict[str, object], posture)
    ordered_keys = (
        ("source_absent", "source-absent"),
        ("unresolved_mapping", "unresolved"),
        ("archive_exhausted", "archive-exhausted"),
        ("blocked_on_new_evidence", "needs-evidence"),
    )
    parts: list[str] = []
    for raw_key, label in ordered_keys:
        value = posture_dict.get(raw_key)
        if not isinstance(value, list):
            return None
        count = sum(1 for item in cast(list[object], value) if isinstance(item, str))
        if count:
            parts.append(f"{label} {count}")
    return None if not parts else ", ".join(parts)


def _report_outcome_summary(execution: object) -> str | None:
    report = cast(ConversionReport | None, getattr(execution, "report", None))
    if report is None:
        return None
    outcome_summary_payload = report.to_dict().get("outcome_summary")
    if not isinstance(outcome_summary_payload, dict):
        return None
    outcome_summary = cast(dict[str, object], outcome_summary_payload)
    transferred = _format_group_list(outcome_summary.get("transferred"))
    preserved = _format_group_list(outcome_summary.get("preserved"))
    blocked = _format_group_list(outcome_summary.get("blocked"))
    preservation_posture = _format_preservation_posture_counts(
        outcome_summary.get("preservation_posture")
    )
    resolution_status = outcome_summary.get("resolution_status")
    continuation_status = outcome_summary.get("continuation_status")
    if not isinstance(resolution_status, str) or not isinstance(continuation_status, str):
        return None
    summary = (
        "outcome: "
        f"transferred {transferred}; "
        f"preserved {preserved}; "
        f"blocked {blocked}; "
        f"resolution {resolution_status}; "
        f"continuation {continuation_status}"
    )
    if preservation_posture is not None:
        summary += f"; preservation {preservation_posture}"
    return summary


def _prepare_auto_snes_to_ds_execution(
    args: argparse.Namespace,
) -> tuple[SnesToDsExecution, Path | None, Path | None]:
    snes_path = Path(args.snes)
    output_path = Path(args.out) if args.out is not None else None
    report_path = Path(args.json_report) if args.json_report is not None else None
    decisions_path = (
        Path(args.decisions_file) if getattr(args, "decisions_file", None) is not None else None
    )
    direction = SnesToDsDirection()
    policy = build_policy_from_args(args)
    collision_paths: list[tuple[str, Path]] = [("--snes", snes_path)]
    if decisions_path is not None:
        collision_paths.append(("--decisions-file", decisions_path))
    if output_path is not None:
        collision_paths.append(("--out", output_path))
    if report_path is not None:
        collision_paths.append(("--json-report", report_path))
    _validate_distinct_paths(collision_paths)
    file_decisions, cli_decisions = load_decision_inputs_from_args(args)
    source_bytes = snes_path.read_bytes()
    ranking = direction.rank_templates(
        source_bytes=source_bytes,
        source_slot=args.snes_slot - 1,
        include_supporting_only=not args.exclude_supporting_only,
    )
    if not ranking.ranked_candidates:
        raise SaveconvError("no curated DS templates are available for auto-selection")
    selected = ranking.ranked_candidates[0]
    selection_policy = assess_template_selection_policy(selected)
    if selection_policy.action == "block":
        raise SaveconvError(
            "best curated DS template is blocked by the current selection policy: "
            f"{selected.candidate.template_id} "
            f"(family {selected.candidate.family_id}, "
            f"compatibility {selected.compatibility.classification}); "
            "run rank-ds-templates to inspect candidates"
        )
    override_requested = bool(args.allow_untrusted_template)
    override_used = (
        selection_policy.action == "require_override"
        and not args.dry_run
        and override_requested
    )
    if (
        selection_policy.action == "require_override"
        and not args.dry_run
        and not override_requested
    ):
        override_flag = selection_policy.override_flag or "--allow-untrusted-template"
        raise SaveconvError(
            "best curated DS template requires an explicit override for real writes: "
            f"{selected.candidate.template_id} "
            f"(family {selected.candidate.family_id}, "
            f"compatibility {selected.compatibility.classification}); "
            f"rerun with {override_flag} or run rank-ds-templates to inspect candidates"
        )
    template_path = Path(selected.candidate.path)
    collision_paths.append(("--auto-template", template_path))
    _validate_distinct_paths(collision_paths)
    execution = direction.execute_conversion(
        source_bytes=source_bytes,
        source_slot=args.snes_slot - 1,
        target_bytes=template_path.read_bytes(),
        target_slot=selected.candidate.slot_number - 1,
        profile=get_target_profile(
            getattr(args, "target_profile", None),
            default_profile_id="chrono_trigger.ds.default",
        ),
        policy=policy,
        supplied_decisions=file_decisions,
        cli_overrides=cli_decisions,
        output_wrapper="dsv" if args.output_dsv else "raw",
        dry_run=args.dry_run,
        input_wrapper_hint="ds-raw",
        template_selection=_selected_template_selection_payload(
            selected,
            override_used=override_used,
        ),
    )
    return execution, output_path, report_path


def run_auto_snes_to_ds(args: argparse.Namespace) -> int:
    """Auto-pick the best curated DS template and run SNES->DS conversion."""

    if not args.dry_run and args.out is None:
        print("error: --out is required unless --dry-run is used", file=sys.stderr)
        return 2
    try:
        execution, output_path, report_path = _prepare_auto_snes_to_ds_execution(args)
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    try:
        result = _finalize_execution_output(
            execution,
            output_path=output_path,
            report_path=report_path,
            dry_run=args.dry_run,
        )
        template_summary = _auto_template_summary(execution)
        outcome_summary = _report_outcome_summary(execution)
        if result == 0 and template_summary is not None:
            print(template_summary, file=sys.stderr)
        if result == 0 and outcome_summary is not None:
            print(outcome_summary, file=sys.stderr)
        return result
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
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


def run_ds_to_snes_report(args: argparse.Namespace) -> int:
    """Build one DS->SNES reverse dry-run plan/report without writing SNES bytes."""

    input_path = Path(args.ds)
    report_path = Path(args.json_report) if args.json_report is not None else None
    try:
        if report_path is not None:
            _validate_distinct_paths((("input", input_path), ("--json-report", report_path)))
        profile = get_reverse_target_profile(getattr(args, "target_profile", None))
        policy = build_policy_from_args(args)
        file_decisions, cli_decisions = load_decision_inputs_from_args(args)
        execution = DsToSnesDirection().build_report_from_bytes(
            source_bytes=input_path.read_bytes(),
            source_slot=args.ds_slot - 1,
            profile=profile,
            policy=policy,
            supplied_decisions=file_decisions,
            cli_overrides=cli_decisions,
        )
        if report_path is not None:
            pending_writes = _stage_pending_writes(
                ((report_path, _json_bytes(execution.report.to_dict())),)
            )
            _commit_staged_writes(pending_writes)
    except (OSError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(execution.plan.to_dict(), ensure_ascii=False, indent=2))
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
    output_path = (
        Path(args.out) if args.out is not None else default_snes_snapshot_path(input_path)
    )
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


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return an exit code."""

    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help(sys.stderr)
        return 2
    return handler(args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
