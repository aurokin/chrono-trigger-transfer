"""Grammar for importable maintainer evidence tools."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping


def build_parser(
    handlers: Mapping[str, Callable[[argparse.Namespace], int]],
) -> argparse.ArgumentParser:
    """Keep evidence commands out of ct-convert."""
    parser = argparse.ArgumentParser(prog="python -m saveconv.research_cli")
    subparsers = parser.add_subparsers(dest="command", required=True)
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
    return parser
