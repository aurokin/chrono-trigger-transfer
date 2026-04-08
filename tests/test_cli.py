from __future__ import annotations

import pytest

from saveconv import __version__
from saveconv.cli import build_parser, main


def test_version_constant_is_semverish() -> None:
    assert __version__ == "0.1.0"


def test_cli_version_flag_prints_version(capsys: pytest.CaptureFixture[str]) -> None:
    parser = build_parser()

    with pytest.raises(SystemExit) as excinfo:
        parser.parse_args(["--version"])

    assert excinfo.value.code == 0
    assert f"ct-convert {__version__}" in capsys.readouterr().out


def test_main_returns_success_for_empty_args() -> None:
    assert main([]) == 0
