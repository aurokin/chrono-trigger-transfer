"""The detected, positional player command."""

from __future__ import annotations

import argparse

from saveconv import __version__


def build_parser() -> argparse.ArgumentParser:
    """Describe player choices without exposing planner controls."""
    parser = argparse.ArgumentParser(
        prog="ct-convert", description="Continue Chrono Trigger on another platform."
    )
    parser.add_argument("source", metavar="SOURCE", help="Save containing your playthrough.")
    parser.add_argument("destination", metavar="DESTINATION", help="Existing save to continue on.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--source-slot", type=int, choices=range(1, 21))
    parser.add_argument("--destination-slot", type=int, choices=range(1, 21))
    parser.add_argument("--out", help="Defaults to <destination-stem>-continued.<ext>.")
    parser.add_argument("--force", action="store_true", help="Replace existing output artifacts.")
    parser.add_argument(
        "--preview", dest="dry_run", action="store_true", help="Preview without writing files."
    )
    parser.add_argument(
        "--report", dest="json_report", help="Write the conversion summary as JSON."
    )
    restoration = parser.add_mutually_exclusive_group()
    restoration.add_argument(
        "--restoration-file", dest="sidecar_in", help="Restoration file for the source save."
    )
    restoration.add_argument(
        "--no-restoration-file",
        action="store_true",
        help="Neither read nor write restoration files.",
    )
    parser.add_argument("--keep-destination-story", action="store_true")
    parser.add_argument("--unlock-new-game-plus", action="store_true")
    parser.add_argument("--steam-exe", help="Your own pinned build 11890051 Chrono Trigger.exe.")
    parser.add_argument("--snes-version", choices=("usa", "japan"))
    parser.add_argument("--ds-version", choices=("usa", "europe", "japan"))
    parser.add_argument(
        "--strict", action="store_true", help="Refuse losses a restoration file cannot bring back."
    )
    parser.add_argument(
        "--out-format", choices=("raw", "dsv"), help="Override the DS destination wrapper."
    )
    parser.set_defaults(command="convert", positional_surface=True)
    return parser
