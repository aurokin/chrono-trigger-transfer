"""Sample corpus manifest loading and private-file checks."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.corpus import CorpusError, load_corpus

_REPO = Path(__file__).resolve().parents[3]


def _entry(path: str, raw: bytes, kind: str = "world") -> dict[str, object]:
    return {"path": path, "slot": 2, "sha256": hashlib.sha256(raw).hexdigest(), "save_kind": kind}


def _manifest(tmp_path: Path, snes_raw: bytes, ds_raw: bytes) -> Path:
    manifest = tmp_path / "corpus.json"
    manifest.write_text(
        json.dumps(
            {
                "points": [
                    {
                        "id": "point",
                        "counter": "0x5A",
                        "provenance": "synthetic",
                        "snes": _entry("local-data/s.srm", snes_raw),
                        "ds": _entry("local-data/d.sav", ds_raw, "field"),
                    }
                ],
                "unpaired": [
                    {
                        "id": "late",
                        "counter": "0x7B",
                        "platform": "snes-raw",
                        "provenance": "synthetic",
                        **_entry("local-data/late.srm", snes_raw),
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    return manifest


def test_corpus_reads_present_files_and_their_recorded_slot(tmp_path: Path) -> None:
    snes_raw = bytes(range(256)) * (snes.FILE_SIZE // 256)
    ds_raw = bytes(ds.MIN_FILE_SIZE)
    (tmp_path / "s.srm").write_bytes(snes_raw)
    (tmp_path / "d.sav").write_bytes(ds_raw)

    corpus = load_corpus(_manifest(tmp_path, snes_raw, ds_raw))
    point = corpus.points[0]

    assert (point.id, point.counter, point.world_pair) == ("point", 0x5A, False)
    assert corpus.unpaired[0][:2] == ("late", 0x7B)
    assert point.snes.file(tmp_path) == snes_raw
    assert point.snes.slot_bytes(snes_raw) == snes.extract_slots(snes_raw)[1].data
    assert point.ds.slot_bytes(ds_raw) == ds.extract_slots(ds_raw)[1].data


def test_corpus_skips_absent_files_and_rejects_drifted_ones(tmp_path: Path) -> None:
    snes_raw, ds_raw = bytes(snes.FILE_SIZE), bytes(ds.MIN_FILE_SIZE)
    corpus = load_corpus(_manifest(tmp_path, snes_raw, ds_raw))
    (tmp_path / "s.srm").write_bytes(b"changed")

    assert corpus.points[0].ds.file(tmp_path) is None
    with pytest.raises(CorpusError, match=r"local-data/s\.srm"):
        corpus.points[0].snes.file(tmp_path)


def test_shipped_corpus_manifest_has_unique_ids_and_enough_world_pairs() -> None:
    corpus = load_corpus(_REPO / "data/sample_corpus.json")

    assert len({point.id for point in corpus.points}) == len(corpus.points)
    assert sum(point.world_pair for point in corpus.points) >= 12
