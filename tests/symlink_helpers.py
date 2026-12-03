"""Create real symlinks in tests when Windows grants the required privilege."""

import sys
from pathlib import Path

import pytest


def symlink_or_skip(link: Path, target: Path, *, target_is_directory: bool = False) -> None:
    try:
        link.symlink_to(target, target_is_directory=target_is_directory)
    except OSError as exc:
        if sys.platform == "win32" and exc.winerror == 1314:
            pytest.skip("Windows account lacks permission to create symlinks (WinError 1314)")
        raise
