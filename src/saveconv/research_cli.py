"""CLI entrypoint for the save conversion toolchain."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from saveconv.core.errors import SaveconvError
from saveconv.core.fixtures import (
    index_fixture_corpus,
    probe_fixture_file,
    validate_fixture_manifest,
)
from saveconv.core.paths import validate_distinct_paths as _validate_distinct_paths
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
from saveconv.games.chrono_trigger.ds_runtime_crosswalk import (
    build_ds_runtime_crosswalk_report,
)
from saveconv.research_parser import build_parser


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


def main(argv: Sequence[str] | None = None) -> int:
    """Run the maintainer's evidence tools separately from the player command."""
    from saveconv.cli import use_utf8_stdout

    use_utf8_stdout()
    parser = build_parser(globals())
    args = parser.parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
