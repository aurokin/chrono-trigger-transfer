"""CLI entrypoint for the save conversion toolchain."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from saveconv import __version__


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
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return an exit code."""

    parser = build_parser()
    parser.parse_args(list(argv) if argv is not None else None)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
