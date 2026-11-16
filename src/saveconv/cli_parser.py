"""Command-line grammar, flags, and handler binding for ct-convert."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping

from saveconv import __version__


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
        description=("Chrono Trigger Steam and research tooling."),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    subparsers = parser.add_subparsers(dest="command")
    _add_steam_commands(subparsers.add_parser, handlers)
    return parser
