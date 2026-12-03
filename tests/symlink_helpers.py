"""Create real links in tests: symlinks where the platform allows, and Windows junctions."""

import subprocess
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


def junction_or_skip(link: Path, target: Path) -> None:
    """A directory junction needs no privilege on Windows and does not exist elsewhere."""
    if sys.platform != "win32":
        pytest.skip("directory junctions are a Windows feature")
    subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True
    )
