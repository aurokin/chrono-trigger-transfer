"""Fresh-output transactions for Steam CLI files and flat save-folder snapshots."""

import os
import shutil
import tempfile
import unicodedata
from collections.abc import Sequence
from contextlib import suppress
from pathlib import Path

from saveconv.core.errors import SaveconvError
from saveconv.core.paths import validate_distinct_paths


def _require_outside_steam_folders(path: Path) -> None:
    """Keep artifacts out of recognizable save roots, including file-mode inputs.

    Both backups and live roots can contain meta/common; neither is an output
    destination. Their presence is a conservative guard, not live-folder detection.
    """
    # A link is replaced where it is named, so check that folder as well as its target's.
    named_in = path.parent.resolve()
    for parent in {*path.resolve().parents, named_in, *named_in.parents}:
        if all((parent / name).exists() for name in ("meta.bin", "common.bin")):
            raise SaveconvError(f"Output paths must be outside Steam save folders: {path}")


def validate_paths(
    inputs: Sequence[Path], outputs: Sequence[Path], *, force: bool = False
) -> None:
    """Reject aliases, existing outputs, and writes within input/output folders."""
    validate_distinct_paths(
        [("input", path) for path in inputs] + [("output", path) for path in outputs]
    )
    for path in outputs:
        if not force and os.path.lexists(path):
            raise SaveconvError(f"Use a fresh output path; already exists: {path}")
        _require_outside_steam_folders(path)
        for other in (*inputs, *outputs):
            if other == path:
                continue
            left, right = (
                unicodedata.normalize("NFC", str(p.resolve())).casefold() for p in (path, other)
            )
            if left.startswith(right + os.sep) or right.startswith(left + os.sep):
                raise SaveconvError(f"Output paths must be outside input and output trees: {path}")


def folder_snapshot(folder: Path) -> dict[str, bytes]:
    """Read a flat template completely; never follow links or omit nested content."""
    result: dict[str, bytes] = {}
    for path in sorted(folder.iterdir()):
        if path.is_symlink() or not path.is_file():
            raise SaveconvError(f"Steam template folder must contain regular files only: {path}")
        result[path.name] = path.read_bytes()
    for name in ("meta.bin", "common.bin"):
        if name not in result:
            raise SaveconvError(f"Steam template folder requires existing {name}")
    return result


def _rollback(paths: Sequence[Path], folder: Path | None) -> None:
    failures: list[Path] = []
    for path in reversed(paths):
        try:
            path.unlink()
        except OSError:
            failures.append(path)
    if folder is not None:
        try:
            folder.rmdir()
        except OSError:
            failures.append(folder)
    if failures:
        retained = ", ".join(str(path) for path in failures)
        raise SaveconvError(
            f"Steam output rollback failed; partial outputs retained at: {retained}"
        )


def _write_fresh(
    files: Sequence[tuple[Path, bytes]],
    *,
    folder: Path | None = None,
    members: dict[str, bytes] | None = None,
) -> None:
    """Stage all bytes before publishing; roll back only artifacts created here.

    Exclusive links prevent overwriting a file created after path validation.
    A folder is reserved with mkdir. Rollback failures identify retained paths.
    """
    staged: list[tuple[Path, Path]] = []
    committed: list[Path] = []
    created_folder = False
    succeeded = False
    try:
        items = list(files)
        if folder is not None:
            folder.mkdir()
            created_folder = True
            items.extend((folder / name, payload) for name, payload in (members or {}).items())
        for path, payload in items:
            descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
            temporary_path = Path(temporary)
            staged.append((temporary_path, path))
            with os.fdopen(descriptor, "wb") as handle:
                handle.write(payload)
        for temporary_path, path in staged:
            os.link(temporary_path, path)
            committed.append(path)
        succeeded = True
    finally:
        for temporary_path, _ in staged:
            with suppress(OSError):
                temporary_path.unlink()
        if not succeeded:
            _rollback(committed, folder if created_folder else None)


def write_fresh(
    files: Sequence[tuple[Path, bytes]],
    *,
    folder: Path | None = None,
    members: dict[str, bytes] | None = None,
    force: bool = False,
) -> None:
    """Replace authorized artifacts with rollback; reserve fresh artifacts exclusively."""
    if not force:
        _write_fresh(files, folder=folder, members=members)
        return
    paths = [path for path, _ in files] + ([] if folder is None else [folder])
    backups: list[tuple[Path, Path]] = []
    try:
        for path in paths:
            if os.path.lexists(path):
                backup = Path(tempfile.mkdtemp(prefix=f".{path.name}.backup-", dir=path.parent))
                backups.append((path, backup))
                os.replace(path, backup / "original")
        _write_fresh(files, folder=folder, members=members)
    except BaseException:
        _restore_replaced(backups)
        raise
    else:
        for _, backup in backups:
            shutil.rmtree(backup)
        backups.clear()
    finally:
        for _, backup in backups:
            # A failed restore leaves the only surviving original here.
            original = backup / "original"
            if not os.path.lexists(original):
                shutil.rmtree(backup)


def _restore_replaced(backups: Sequence[tuple[Path, Path]]) -> None:
    """Restore originals; leave failed backups at the named recovery paths."""
    failures: list[str] = []
    for path, backup in reversed(backups):
        original = backup / "original"
        if os.path.lexists(original):
            try:
                os.replace(original, path)
            except OSError:
                failures.append(str(original))
    if failures:
        raise SaveconvError("Steam replacement rollback failed; originals retained at: "
                           + ", ".join(failures))
