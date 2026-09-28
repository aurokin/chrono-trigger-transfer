"""Conservative path identity checks for commands that write local files."""

from __future__ import annotations

import os
import unicodedata
from collections.abc import Sequence
from pathlib import Path

from saveconv.core.errors import SaveconvError


def _normalized_path(path: Path) -> str:
    """Conservatively reject case and Unicode aliases, including absent outputs."""

    return unicodedata.normalize("NFC", str(path.expanduser().resolve(strict=False))).casefold()


def validate_distinct_paths(paths: Sequence[tuple[str, Path]]) -> None:
    """Reject CLI path reuse that would overwrite inputs or sibling outputs."""

    seen: dict[str, str] = {}
    for label, path in paths:
        normalized = _normalized_path(path)
        previous = seen.get(normalized)
        if previous is not None:
            raise SaveconvError(f"{label} must not reuse the same path as {previous}")
        seen[normalized] = label
    for index, (left_label, left_path) in enumerate(paths):
        if not left_path.exists():
            continue
        for right_label, right_path in paths[index + 1 :]:
            if not right_path.exists():
                continue
            _raise_for_existing_alias(
                left_label=left_label,
                left_path=left_path,
                right_label=right_label,
                right_path=right_path,
            )


def _raise_for_existing_alias(
    *,
    left_label: str,
    left_path: Path,
    right_label: str,
    right_path: Path,
) -> None:
    """Reject existing paths that resolve to the same file identity."""

    try:
        if left_path.samefile(right_path):
            raise SaveconvError(f"{right_label} must not reuse the same path as {left_label}")
    except OSError:
        try:
            if os.path.samestat(left_path.stat(), right_path.stat()):
                raise SaveconvError(f"{right_label} must not reuse the same path as {left_label}")
        except OSError as exc:
            raise SaveconvError(
                f"could not verify whether {right_label} reuses the same path as {left_label}"
            ) from exc


