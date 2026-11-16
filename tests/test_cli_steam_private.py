"""Optional CLI/container replay using retained native and archive Steam saves."""

import os
import tempfile
from pathlib import Path

import pytest

from saveconv.cli import main

_LOCAL = Path(
    os.environ.get("SAVECONV_LOCAL_DATA", Path(__file__).resolve().parents[1] / "local-data")
)


def private_inputs(kind: str) -> tuple[Path, Path, Path, Path]:
    executable = _LOCAL / "roms/chrono-trigger/steam-pc/Chrono Trigger.exe"
    ds_path = _LOCAL / "runtime-probe/early-arc-20260928/ds-runtime/post-organ-game-saved.sav"
    steam_path = _LOCAL / (
        "runtime-probe/pending-20261025/steam-m38d/steam-source.bin"
        if kind == "native"
        else "agent-ingest/claude-findings/saves/steam/04_homecoming.bin"
    )
    if not all(path.is_file() for path in (executable, ds_path, steam_path)):
        pytest.skip("Private Steam executable and retained DS/Steam inputs unavailable")
    scratch = _LOCAL / "runtime-probe/pending-20261025/m41-cli/tests"
    scratch.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix=f"{kind}-", dir=scratch))
    slot = root / "save_01.bin"
    slot.write_bytes(steam_path.read_bytes())
    return executable, ds_path, slot, root


@pytest.mark.parametrize("kind", ["native", "archive"])
def test_private_steam_cli_exact_roundtrips(kind: str) -> None:
    executable, ds_path, slot, root = private_inputs(kind)
    original = slot.read_bytes()
    shared = ["--steam-exe", str(executable)]
    forward_dir = root / "forward"
    forward_dir.mkdir()
    forward = forward_dir / "save_01.bin"
    assert (
        main(
            [
                str(ds_path),
                str(slot),
                "--source-slot", "1", "--destination-slot", "2",
                *shared,
                "--out",
                str(forward),
            ]
        )
        == 0
    )
    returned = root / "returned.sav"
    assert (
        main(
            [
                str(forward),
                str(ds_path),
                "--source-slot", "2", "--destination-slot", "1",
                *shared,
                "--out",
                str(returned),
            ]
        )
        == 0
    )
    assert returned.read_bytes() == ds_path.read_bytes()
    reverse = root / "reverse.sav"
    assert (
        main(
            [
                str(slot),
                str(ds_path),
                "--source-slot", "2", "--destination-slot", "1",
                *shared,
                "--out",
                str(reverse),
            ]
        )
        == 0
    )
    steam_return = root / "steam-return.bin"
    assert (
        main(
            [
                str(reverse),
                str(slot),
                "--source-slot", "1", "--destination-slot", "2",
                *shared,
                "--out",
                str(steam_return),
            ]
        )
        == 0
    )
    assert steam_return.read_bytes() == original
    assert Path(f"{steam_return}.restoration.json").is_file()
