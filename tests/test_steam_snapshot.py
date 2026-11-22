"""The save-folder snapshot tool used in M40 sessions, on synthetic folders."""

import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "steam_snapshot", Path(__file__).parents[1] / "scripts/steam_snapshot.py"
)
assert spec and spec.loader
snapshots = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snapshots)


def game_folder(root: Path) -> Path:
    folder = root / "My Games" / "Chrono Trigger"
    folder.mkdir(parents=True)
    for name, content in {"save_00.bin": b"one", "save_01.bin": b"two", "meta.bin": b"m"}.items():
        (folder / name).write_bytes(content)
    return folder


def test_restore_reproduces_the_snapshot_and_keeps_what_it_replaced(tmp_path: Path) -> None:
    folder = game_folder(tmp_path)
    original = snapshots.take(folder, tmp_path / "snaps", "original")
    (folder / "save_01.bin").write_bytes(b"imported")
    (folder / "meta.bin").unlink()
    (folder / "backup.bin").write_bytes(b"stray")
    assert snapshots.compare(original, folder) == [
        "added    backup.bin",
        "removed  meta.bin",
        "changed  save_01.bin (3 -> 8 bytes)",
    ]

    safety, retimed = snapshots.restore(original, folder, tmp_path / "snaps")

    assert snapshots.compare(original, folder, times=True) == [] == retimed
    assert (safety / "files" / "backup.bin").read_bytes() == b"stray"
    assert (safety / "files" / "save_01.bin").read_bytes() == b"imported"


def test_a_snapshot_root_inside_the_synced_folder_is_refused(tmp_path: Path) -> None:
    folder = game_folder(tmp_path)
    with pytest.raises(SystemExit, match="Steam Cloud would upload it"):
        snapshots.take(folder, folder / "backups", "wrong-place")
    assert sorted(path.name for path in folder.iterdir()) == [
        "meta.bin", "save_00.bin", "save_01.bin"
    ]


def test_install_replaces_only_a_slot_the_game_already_saved(tmp_path: Path) -> None:
    folder = game_folder(tmp_path)
    converted = tmp_path / "converted.bin"
    converted.write_bytes(b"converted save")
    before = snapshots.describe(folder)

    snapshots.install(converted, folder, "save_01.bin")

    after = snapshots.describe(folder)
    assert (folder / "save_01.bin").read_bytes() == b"converted save"
    assert {n: f for n, f in after.items() if n != "save_01.bin"} == {
        n: f for n, f in before.items() if n != "save_01.bin"
    }
    with pytest.raises(SystemExit, match="already saved"):
        snapshots.install(converted, folder, "save_02.bin")
    assert not (folder / "save_02.bin").exists()
