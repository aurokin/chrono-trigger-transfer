"""CLI entrypoint for the save conversion toolchain."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from saveconv import __version__
from saveconv.core.errors import SaveconvError
from saveconv.games.chrono_trigger.adapters.ds_analysis import (
    build_ds_raw_diff_report,
    build_ds_raw_inspection_report,
    default_snapshot_path,
    write_ds_raw_inspection_snapshot,
)


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level CLI parser."""

    parser = argparse.ArgumentParser(
        prog="ct-convert",
        description="Chrono Trigger save conversion tooling.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    subparsers = parser.add_subparsers(dest="command")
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
    return parser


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
