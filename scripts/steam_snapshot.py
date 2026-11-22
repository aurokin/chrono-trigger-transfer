"""Snapshot, compare and restore the Steam Chrono Trigger save folder (M40 sessions).

Every top-level ``.bin`` in the game's save folder is uploaded by Steam Cloud, so
snapshots must live outside it; ``take`` and ``restore`` refuse a snapshot root inside the
save folder. Snapshots hold real saves and an account marker: keep them out of git and
record only names, sizes and hashes as evidence.

Standard library only (Python 3.13). Run with the game closed.
Runbook: plans/windows-session.md.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

PROTON_FOLDER = (
    "steamapps/compatdata/613830/pfx/drive_c/users/steamuser/Documents/My Games/Chrono Trigger"
)


def windows_documents() -> Path:  # pragma: no cover - Windows only
    """The Documents known folder, which may be redirected to OneDrive or another disk."""
    import ctypes
    from ctypes import wintypes

    class Guid(ctypes.Structure):
        _fields_ = (
            ("a", wintypes.DWORD),
            ("b", wintypes.WORD),
            ("c", wintypes.WORD),
            ("d", ctypes.c_ubyte * 8),
        )

    tail = (ctypes.c_ubyte * 8)(0xAD, 0xB4, 0x6C, 0x85, 0x48, 0x03, 0x69, 0xC7)
    documents = Guid(0xFDD39AD0, 0x238F, 0x46AF, tail)
    found = ctypes.c_wchar_p()
    shell = ctypes.windll.shell32  # type: ignore[attr-defined]
    if shell.SHGetKnownFolderPath(ctypes.byref(documents), 0, None, ctypes.byref(found)) != 0:
        raise OSError("Windows did not report the Documents folder")
    try:
        return Path(found.value or "")
    finally:
        ctypes.windll.ole32.CoTaskMemFree(found)  # type: ignore[attr-defined]


def default_folder(steam_library: Path | None = None) -> Path:
    """Where this machine's game keeps its saves."""
    if sys.platform == "win32":  # pragma: no cover - Windows only
        return windows_documents() / "My Games" / "Chrono Trigger"
    return (steam_library or Path.home() / ".local/share/Steam") / PROTON_FOLDER


def describe(folder: Path) -> dict[str, dict[str, int | str]]:
    """Name, size, modification time and SHA-256 of every file under ``folder``."""
    files: dict[str, dict[str, int | str]] = {}
    for path in sorted(folder.rglob("*")):
        if path.is_file():
            stat = path.stat()
            files[path.relative_to(folder).as_posix()] = {
                "size": stat.st_size,
                "mtime_ns": stat.st_mtime_ns,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
    return files


def _files_of(place: Path) -> tuple[Path, dict[str, dict[str, int | str]]]:
    """A snapshot (folder with manifest.json) or a live folder, as (file root, description)."""
    root = place / "files" if (place / "manifest.json").is_file() else place
    if not root.is_dir():
        raise SystemExit(f"not a folder or snapshot: {place}")
    return root, describe(root)


def _outside(root: Path, folder: Path) -> None:
    if root.resolve().is_relative_to(folder.resolve()):
        raise SystemExit(
            "the snapshot root is inside the save folder; Steam Cloud would upload it. "
            "Choose a root elsewhere."
        )


def take(folder: Path, root: Path, label: str, cache: Path | None = None) -> Path:
    """Copy the whole save folder (and optionally remotecache.vdf) into a new snapshot."""
    if not folder.is_dir():
        raise SystemExit(f"save folder not found: {folder}")
    _outside(root, folder)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    snapshot = root / f"{stamp}-{label}"
    shutil.copytree(folder, snapshot / "files", copy_function=shutil.copy2)
    manifest: dict[str, object] = {
        "label": label,
        "taken_at_utc": stamp,
        "files": describe(snapshot / "files"),
    }
    if cache is not None:
        (snapshot / "cache").mkdir()
        shutil.copy2(cache, snapshot / "cache" / "remotecache.vdf")
        manifest["cache"] = describe(snapshot / "cache")
    (snapshot / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", "utf-8")
    return snapshot


def compare(first: Path, second: Path, *, times: bool = False) -> list[str]:
    """Differences between two snapshots or folders; empty when the files are the same."""
    _, before = _files_of(first)
    _, after = _files_of(second)
    lines: list[str] = []
    for name in sorted(before.keys() | after.keys()):
        old, new = before.get(name), after.get(name)
        if old is None:
            lines.append(f"added    {name}")
        elif new is None:
            lines.append(f"removed  {name}")
        elif old["sha256"] != new["sha256"]:
            lines.append(f"changed  {name} ({old['size']} -> {new['size']} bytes)")
        elif times and old["mtime_ns"] != new["mtime_ns"]:
            lines.append(f"retimed  {name} (same bytes, different modification time)")
    return lines


def restore(snapshot: Path, folder: Path, root: Path) -> tuple[Path, list[str]]:
    """Make the save folder equal the snapshot, after snapshotting what is there now.

    Returns the safety snapshot and any files whose modification time the file system
    could not reproduce (bytes are always verified).
    """
    source, wanted = _files_of(snapshot)
    if source == snapshot:
        raise SystemExit(f"not a snapshot (no manifest.json): {snapshot}")
    safety = take(folder, root, "before-restore")
    for name in describe(folder):
        if name not in wanted:
            (folder / name).unlink()
    for name in wanted:
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / name, target)
    left = compare(snapshot, folder)
    if left:
        raise SystemExit("restore did not reproduce the snapshot:\n" + "\n".join(left))
    return safety, compare(snapshot, folder, times=True)


def install(new_file: Path, folder: Path, slot_file: str) -> str:
    """Replace one existing slot file with a converted save; return the installed hash."""
    target = folder / slot_file
    if not target.is_file():
        raise SystemExit(
            f"{slot_file} does not exist in the save folder; import only into a slot the "
            "game has already saved."
        )
    shutil.copyfile(new_file, target)
    installed = hashlib.sha256(target.read_bytes()).hexdigest()
    if installed != hashlib.sha256(new_file.read_bytes()).hexdigest():
        raise SystemExit(f"{slot_file} does not match the converted file after copying")
    return installed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--folder", type=Path, help="Save folder (default: this machine's).")
    parser.add_argument("--steam-library", type=Path, help="Linux Steam library root.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("locate", help="Print the save folder and what is in it.")
    taking = commands.add_parser("take", help="Snapshot the save folder.")
    taking.add_argument("--to", type=Path, required=True, help="Snapshot root, outside it.")
    taking.add_argument("--label", required=True)
    taking.add_argument("--cache", type=Path, help="remotecache.vdf to copy alongside.")
    comparing = commands.add_parser("compare", help="Compare two snapshots or folders.")
    comparing.add_argument("first", type=Path)
    comparing.add_argument("second", type=Path)
    comparing.add_argument("--times", action="store_true", help="Also report changed times.")
    restoring = commands.add_parser("restore", help="Make the save folder equal a snapshot.")
    restoring.add_argument("snapshot", type=Path)
    restoring.add_argument("--to", type=Path, required=True, help="Root for the safety snapshot.")
    installing = commands.add_parser("install", help="Replace one existing slot file.")
    installing.add_argument("new_file", type=Path)
    installing.add_argument("--as", dest="slot_file", required=True, help="Such as save_01.bin.")
    args = parser.parse_args(argv)
    folder: Path = args.folder or default_folder(args.steam_library)
    if args.command == "locate":
        print(folder)
        for name, fact in describe(folder).items() if folder.is_dir() else ():
            print(f"  {name}  {fact['size']} bytes  {str(fact['sha256'])[:16]}")
        return 0 if folder.is_dir() else 1
    if args.command == "take":
        print(take(folder, args.to, args.label, args.cache))
        return 0
    if args.command == "compare":
        lines = compare(args.first, args.second, times=args.times)
        print("\n".join(lines) if lines else "same files")
        return 1 if lines else 0
    if args.command == "restore":
        safety, retimed = restore(args.snapshot, folder, args.to)
        print(f"restored; the previous state is in {safety}")
        print("\n".join(retimed))
        return 0
    print(f"{args.slot_file} sha256 {install(args.new_file, folder, args.slot_file)}")
    return 0


if __name__ == "__main__":
    os.umask(0o077)
    raise SystemExit(main())
