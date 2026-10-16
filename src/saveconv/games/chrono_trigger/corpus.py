"""The sample corpus of native saves (``data/sample_corpus.json``) used by offline (T1) and
runtime (T2) validation; see ``plans/process.md``.

The manifest records each save's path under ``local-data/``, 1-based slot, file hash and
save kind. Raw saves are private and may be absent: reading an absent save returns ``None``,
while a present file whose hash differs from the manifest raises, so drift never passes
silently.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, TypedDict, cast

from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.story_state import StoryFormat

type SaveKind = Literal["world", "field"]


class _SaveDict(TypedDict):
    path: str
    slot: int
    sha256: str
    save_kind: SaveKind


class _PointDict(TypedDict):
    id: str
    counter: str
    provenance: str
    snes: _SaveDict
    ds: _SaveDict


class _UnpairedDict(_SaveDict):
    id: str
    counter: str
    platform: StoryFormat
    provenance: str


class _ManifestDict(TypedDict):
    points: list[_PointDict]
    unpaired: list[_UnpairedDict]


class CorpusError(ValueError):
    """A present corpus file does not match its manifest entry."""


@dataclass(frozen=True, slots=True)
class CorpusSave:
    """One native save file and the slot that holds the recorded story point."""

    platform: StoryFormat
    path: str
    slot: int
    sha256: str
    kind: SaveKind

    def file(self, local_data: Path) -> bytes | None:
        """The whole save file, or ``None`` when it is not on this machine."""

        location = local_data / Path(self.path).relative_to("local-data")
        if not location.exists():
            return None
        raw = location.read_bytes()
        if hashlib.sha256(raw).hexdigest() != self.sha256:
            raise CorpusError(f"{self.path} does not match its recorded sha256")
        return raw

    def slot_bytes(self, raw: bytes) -> bytes:
        """The recorded slot of ``raw``, as returned by :meth:`file`."""

        extract = snes.extract_slots if self.platform == "snes-raw" else ds.extract_slots
        return extract(raw)[self.slot - 1].data


@dataclass(frozen=True, slots=True)
class CorpusPoint:
    """A story point with one native save per platform from independent playthroughs."""

    id: str
    counter: int
    provenance: str
    snes: CorpusSave
    ds: CorpusSave

    @property
    def world_pair(self) -> bool:
        return self.snes.kind == "world" and self.ds.kind == "world"


@dataclass(frozen=True, slots=True)
class Corpus:
    points: tuple[CorpusPoint, ...]
    unpaired: tuple[tuple[str, int, CorpusSave], ...]


def _save(platform: StoryFormat, entry: _SaveDict) -> CorpusSave:
    return CorpusSave(platform, entry["path"], entry["slot"], entry["sha256"], entry["save_kind"])


def load_corpus(manifest: Path) -> Corpus:
    """Read a corpus manifest; points keep manifest order."""

    data = cast(_ManifestDict, json.loads(manifest.read_text(encoding="utf-8")))
    return Corpus(
        points=tuple(
            CorpusPoint(
                id=point["id"],
                counter=int(point["counter"], 16),
                provenance=point["provenance"],
                snes=_save("snes-raw", point["snes"]),
                ds=_save("ds-raw", point["ds"]),
            )
            for point in data["points"]
        ),
        unpaired=tuple(
            (entry["id"], int(entry["counter"], 16), _save(entry["platform"], entry))
            for entry in data["unpaired"]
        ),
    )
