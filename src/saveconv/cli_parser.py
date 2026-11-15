"""Command-line grammar, flags, and handler binding for ct-convert."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping

from saveconv import __version__
from saveconv.core.policies.capability_profiles import RETIRED_PROFILES
from saveconv.core.policies.mismatch_policy import (
    AmbiguousBehavior,
    LossyBehavior,
    PolicyMode,
    SidecarMode,
)
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    available_target_profiles as available_reverse_target_profiles,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import available_target_profiles


def _profile_id(value: str) -> str:
    """A --target-profile value; a retired id fails with its replacement named."""

    replacement = RETIRED_PROFILES.get(value)
    if replacement is not None:
        raise argparse.ArgumentTypeError(
            f"{value} was retired on 2026-10-17; use {replacement}, which carries story "
            "progress (the default)"
        )
    return value


def add_resolution_args(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    """Add shared policy and decision flags for conversion commands."""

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
        help=(
            "Restoration-sidecar behavior: auto writes one beside --out when values are "
            "lost and reads one beside the source; required also rejects losses a "
            "sidecar cannot restore; off neither reads nor writes sidecars."
        ),
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help=argparse.SUPPRESS,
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


def _auto_profile_ids() -> list[str]:
    """Forward profiles for catalog-selected templates."""

    return [profile.profile_id for profile in available_target_profiles()]


def _add_snes_version_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--snes-version",
        choices=("usa", "japan"),
        help="SNES source/destination name encoding. Unique readable name encoding is selected; "
        "SRAM bytes cannot reliably identify region.",
    )


def _add_sidecar_in_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--sidecar-in",
        help=(
            "Restoration sidecar from the conversion that produced the source save. "
            "Defaults to <source>.saveconv.sidecar.json when that file exists."
        ),
    )


def _add_steam_commands(
    add_parser: Callable[..., argparse.ArgumentParser],
    handlers: Mapping[str, Callable[[argparse.Namespace], int]],
) -> None:
    for command in ("ds-to-steam", "steam-to-ds"):
        parser = add_parser(command, help="Bounded DS/Steam conversion.")
        to_steam = command == "ds-to-steam"
        parser.add_argument("--ds" if to_steam else "--ds-template", required=True)
        parser.add_argument("--ds-slot", type=int, choices=(1, 2, 3), required=True)
        parser.add_argument(
            "--steam-template" if to_steam else "--steam",
            required=True,
            help="Existing Steam save folder or selected save_NN.bin file.",
        )
        parser.add_argument(
            "--steam-slot",
            type=int,
            choices=range(1, 21),
            required=True,
            help="Manual slot as shown in-game (1-20); Resume is excluded.",
        )
        parser.add_argument(
            "--steam-exe", required=True, help="Your own pinned build 11890051 Chrono Trigger.exe."
        )
        parser.add_argument(
            "--out", help="Fresh output path; a folder when the Steam template is one."
        )
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--json-report")
        parser.add_argument(
            "--sidecar",
            choices=("auto", "required", "off"),
            default="auto",
            help="Capture guarded return snapshots (default auto); off skips them.",
        )
        _add_sidecar_in_arg(parser)
        parser.set_defaults(handler=handlers["run_steam"])


def build_parser(
    handlers: Mapping[str, Callable[[argparse.Namespace], int]],
) -> argparse.ArgumentParser:
    """Build the top-level CLI parser."""

    parser = argparse.ArgumentParser(
        prog="ct-convert",
        description=(
            "Chrono Trigger save conversion tooling. Use snes-to-ds or ds-to-snes "
            "with your own destination template; auto-snes-to-ds also needs the "
            "curated catalog's save files, which are not distributed."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    subparsers = parser.add_subparsers(dest="command")
    _add_steam_commands(subparsers.add_parser, handlers)
    snes_to_ds = add_resolution_args(
        subparsers.add_parser(
            "snes-to-ds",
            help="Convert one SNES slot into one chosen DS template slot.",
        )
    )
    snes_to_ds.add_argument("--snes", required=True, help="Path to a raw Chrono Trigger SNES save.")
    snes_to_ds.add_argument(
        "--snes-slot",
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
        type=int,
        choices=(1, 2, 3),
        help="1-based DS target slot number.",
    )
    snes_to_ds.add_argument(
        "--target-profile",
        type=_profile_id,
        choices=[profile.profile_id for profile in available_target_profiles()],
        help=(
            "Capability profile. Defaults to chrono_trigger.ds.campaign, which continues the "
            "source playthrough: its story, location, party and key items replace the "
            "template's. Use chrono_trigger.ds.default to keep the template's story and move "
            "player state only, or chrono_trigger.ds.safe_v1 for names, gold and party order."
        ),
    )
    snes_to_ds.add_argument(
        "--out",
        help="Output path; defaults to <destination-stem>-continued.<ext>.",
    )
    snes_to_ds.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview the conversion without writing a save.",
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
    snes_to_ds.add_argument(
        "--unlock-new-game-plus",
        action="store_true",
        help="Unlock the file-level New Game+ title entry when the source proves a clear.",
    )
    snes_to_ds.add_argument(
        "--ds-version",
        choices=("usa", "europe", "japan"),
        help="DS destination; Japan permits kana names. Needed only for ambiguous kana.",
    )
    _add_snes_version_arg(snes_to_ds)
    _add_sidecar_in_arg(snes_to_ds)
    snes_to_ds.set_defaults(handler=handlers["run_snes_to_ds"])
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
        type=int,
        choices=(1, 2, 3),
        help="1-based SNES target slot number.",
    )
    ds_to_snes.add_argument(
        "--target-profile",
        type=_profile_id,
        choices=[
            profile.profile_id
            for profile in available_reverse_target_profiles()
            if profile.profile_id != "chrono_trigger.snes.report_v1"
        ],
        help=(
            "Capability profile. Defaults to chrono_trigger.snes.campaign, which continues the "
            "source playthrough. Use chrono_trigger.snes.default to keep the template's story "
            "and move player state only."
        ),
    )
    ds_to_snes.add_argument(
        "--out",
        help="Output path; defaults to <destination-stem>-continued.<ext>.",
    )
    ds_to_snes.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview the conversion without writing a save.",
    )
    ds_to_snes.add_argument(
        "--json-report",
        help="Optional path to write a machine-readable reverse conversion report JSON.",
    )
    ds_to_snes.add_argument(
        "--unlock-new-game-plus",
        action="store_true",
        help="Unlock the file-level New Game+ title entry when the source proves a clear.",
    )
    _add_snes_version_arg(ds_to_snes)
    _add_sidecar_in_arg(ds_to_snes)
    ds_to_snes.set_defaults(handler=handlers["run_ds_to_snes"])
    ds_to_snes_report = add_resolution_args(
        subparsers.add_parser(
            "ds-to-snes-report",
            help=(
                "Reverse dry-run: plan one DS slot into one SNES slot without writing output bytes."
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
        type=_profile_id,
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
    ds_to_snes_report.set_defaults(handler=handlers["run_ds_to_snes_report"])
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
    rank_ds_templates.set_defaults(handler=handlers["run_rank_ds_templates"])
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
    validate_catalog.set_defaults(handler=handlers["run_validate_ds_template_catalog"])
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
        type=_profile_id,
        choices=_auto_profile_ids(),
        help=(
            "Capability-profile override. Defaults to chrono_trigger.ds.campaign, which "
            "continues the source playthrough; chrono_trigger.ds.default keeps template story."
        ),
    )
    batch_auto.add_argument(
        "--exclude-supporting-only",
        action="store_true",
        help="Do not consider supporting-only catalog templates.",
    )
    batch_auto.set_defaults(handler=handlers["run_batch_auto_snes_to_ds"])
    summarize_batch_auto = subparsers.add_parser(
        "summarize-batch-auto-snes-to-ds",
        help="Aggregate one or more batch auto SNES-to-DS JSON reports.",
    )
    summarize_batch_auto.add_argument(
        "paths",
        nargs="+",
        help="Path(s) to batch-auto-snes-to-ds JSON reports.",
    )
    summarize_batch_auto.set_defaults(handler=handlers["run_summarize_batch_auto_snes_to_ds"])
    auto_snes_to_ds = add_resolution_args(
        subparsers.add_parser(
            "auto-snes-to-ds",
            help=(
                "Auto-pick the best curated DS template and convert one SNES "
                "slot; needs the catalog's local save files."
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
        type=_profile_id,
        choices=_auto_profile_ids(),
        help=(
            "Capability-profile override. Defaults to chrono_trigger.ds.campaign, which "
            "continues the source playthrough on the selected template. "
            "chrono_trigger.ds.default keeps the template's story; legacy safe_v1/safe_v2 "
            "ids remain available for compatibility and debugging."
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
        help="Preview the conversion without writing a save.",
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
    auto_snes_to_ds.add_argument(
        "--unlock-new-game-plus",
        action="store_true",
        help="Unlock the file-level New Game+ title entry when the source proves a clear.",
    )
    _add_snes_version_arg(auto_snes_to_ds)
    _add_sidecar_in_arg(auto_snes_to_ds)
    auto_snes_to_ds.set_defaults(handler=handlers["run_auto_snes_to_ds"])
    inspect_ds_raw = subparsers.add_parser(
        "inspect-ds-raw",
        help="Inspect one raw Chrono Trigger DS save and print a JSON summary.",
    )
    inspect_ds_raw.add_argument("path", help="Path to a raw Chrono Trigger DS .sav file.")
    inspect_ds_raw.set_defaults(handler=handlers["run_inspect_ds_raw"])
    snapshot_ds_raw = subparsers.add_parser(
        "snapshot-ds-raw",
        help="Write a JSON inspection snapshot next to one raw Chrono Trigger DS save.",
    )
    snapshot_ds_raw.add_argument("path", help="Path to a raw Chrono Trigger DS .sav file.")
    snapshot_ds_raw.add_argument(
        "--out",
        help="Optional output path for the JSON snapshot. Defaults to <input>.inspect.json.",
    )
    snapshot_ds_raw.set_defaults(handler=handlers["run_snapshot_ds_raw"])
    compare_ds_raw = subparsers.add_parser(
        "compare-ds-raw",
        help="Compare two raw Chrono Trigger DS saves and print a JSON diff summary.",
    )
    compare_ds_raw.add_argument("before", help="Path to the baseline raw Chrono Trigger DS .sav.")
    compare_ds_raw.add_argument("after", help="Path to the changed raw Chrono Trigger DS .sav.")
    compare_ds_raw.set_defaults(handler=handlers["run_compare_ds_raw"])
    validate_ds_runtime_crosswalk = subparsers.add_parser(
        "validate-ds-runtime-crosswalk",
        help=("Predict or validate observed DS save-to-runtime RAM mirror regions for one slot."),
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
        handler=handlers["run_validate_ds_runtime_crosswalk"]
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
        handler=handlers["run_summarize_ds_compare_reports"]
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
        handler=handlers["run_summarize_ds_inspection_reports"]
    )
    inspect_snes_raw = subparsers.add_parser(
        "inspect-snes-raw",
        help="Inspect one raw Chrono Trigger SNES save and print a JSON summary.",
    )
    inspect_snes_raw.add_argument("path", help="Path to a raw Chrono Trigger SNES .srm file.")
    inspect_snes_raw.set_defaults(handler=handlers["run_inspect_snes_raw"])
    snapshot_snes_raw = subparsers.add_parser(
        "snapshot-snes-raw",
        help="Write a JSON inspection snapshot next to one raw Chrono Trigger SNES save.",
    )
    snapshot_snes_raw.add_argument("path", help="Path to a raw Chrono Trigger SNES .srm file.")
    snapshot_snes_raw.add_argument(
        "--out",
        help="Optional output path for the JSON snapshot. Defaults to <input>.inspect.json.",
    )
    snapshot_snes_raw.set_defaults(handler=handlers["run_snapshot_snes_raw"])
    probe_fixture = subparsers.add_parser(
        "probe-fixture",
        help="Fingerprint one local save fixture and report which known formats parse.",
    )
    probe_fixture.add_argument("path", help="Path to one local save fixture file.")
    probe_fixture.set_defaults(handler=handlers["run_probe_fixture"])
    index_fixture = subparsers.add_parser(
        "index-fixture-corpus",
        help="Recursively index likely save fixtures under one local root path.",
    )
    index_fixture.add_argument("root", help="Root directory or file to index.")
    index_fixture.set_defaults(handler=handlers["run_index_fixture_corpus"])
    validate_fixture = subparsers.add_parser(
        "validate-fixture-manifest",
        help="Validate one fixture provenance manifest against local files.",
    )
    validate_fixture.add_argument("path", help="Path to one fixture manifest JSON file.")
    validate_fixture.set_defaults(handler=handlers["run_validate_fixture_manifest"])
    for player in (snes_to_ds, ds_to_snes):
        player.add_argument("--force", action="store_true", help="Replace existing outputs.")
        player.add_argument(
            "--print-plan", action="store_true", help="Print plan JSON on a dry run."
        )
        player.add_argument(
            "--keep-destination-story",
            action="store_true",
            help="Keep the destination's story and move player state only.",
        )
    convert = subparsers.add_parser(
        "convert", help="Detect direction and continue on another save."
    )
    convert.add_argument("source", help="The save containing your playthrough.")
    convert.add_argument("destination", help="The save to continue on.")
    convert.add_argument("--source-slot", type=int, choices=(1, 2, 3))
    convert.add_argument("--destination-slot", type=int, choices=(1, 2, 3))
    # Reuse the established flags, defaults and help without duplicating their grammar.
    for action in snes_to_ds._actions:
        if action.option_strings and action.dest not in {
            "help",
            "snes",
            "snes_slot",
            "ds_template",
            "ds_slot",
        }:
            convert._add_action(action)
    convert.set_defaults(handler=handlers["run_convert"])
    for player in (snes_to_ds, ds_to_snes):
        player._actions.sort(key=lambda action: not action.required)
        player._optionals._group_actions.sort(key=lambda action: not action.required)
    visible = ("convert", "snes-to-ds", "ds-to-snes", "ds-to-steam", "steam-to-ds")
    subparsers.metavar = "{" + ",".join(visible) + "}"
    subparsers._choices_actions[:] = sorted(
        [action for action in subparsers._choices_actions if action.dest in visible],
        key=lambda action: visible.index(action.dest),
    )
    return parser
