from __future__ import annotations

from pathlib import Path
from typing import Any, cast

from saveconv.games.chrono_trigger.adapters.snes import (
    FILE_SIZE,
    GOLD_OFFSET,
    NAME_AREA_OFFSET,
    NAME_ENTRY_SIZE,
    PARTY_OFFSET,
    SAVE_COUNT_OFFSET,
    SLOT_SIZE,
    write_snes_checksums,
)
from saveconv.games.chrono_trigger.adapters.snes_analysis import (
    build_snes_raw_inspection_report,
    default_snapshot_path,
    write_snes_raw_inspection_snapshot,
)


def _make_snes_slot(
    *,
    gold: int = 0,
    save_count: int = 0,
    party: tuple[int, int, int] = (0, 1, 2),
) -> bytes:
    slot = bytearray(SLOT_SIZE)
    slot[PARTY_OFFSET : PARTY_OFFSET + 3] = bytes(party)
    slot[SAVE_COUNT_OFFSET] = save_count
    slot[GOLD_OFFSET : GOLD_OFFSET + 3] = gold.to_bytes(3, "little")
    default_names = (
        b"\xad\xae\xb5\xa0\x00\x00",
        b"\xac\xa8\xb1\xa0\x00\x00",
        b"\xab\xb4\xad\xa0\x00\x00",
        b"\xa1\xae\xab\xb3\x00\x00",
        b"\xa6\xab\xa4\xad\x00\x00",
        b"\xa0\xb8\xab\xa0\x00\x00",
        b"\xa9\xa0\xad\xb4\xb2\x00",
        b"\xb6\xa8\xad\xa6\xb2\x00",
    )
    for index, name_bytes in enumerate(default_names):
        start = NAME_AREA_OFFSET + index * NAME_ENTRY_SIZE
        slot[start : start + NAME_ENTRY_SIZE] = name_bytes
    return bytes(slot)


def _write_snes_fixture(path: Path) -> None:
    raw = bytearray(FILE_SIZE)
    raw[0:SLOT_SIZE] = _make_snes_slot(gold=654321, save_count=9)
    raw[SLOT_SIZE : SLOT_SIZE * 2] = _make_snes_slot(gold=111, save_count=2)
    raw[SLOT_SIZE * 2 : SLOT_SIZE * 3] = bytes(SLOT_SIZE)
    path.write_bytes(write_snes_checksums(bytes(raw)))


def test_build_snes_raw_inspection_report_reports_slots_and_checksums(tmp_path: Path) -> None:
    path = tmp_path / "fixture.srm"
    _write_snes_fixture(path)

    report = build_snes_raw_inspection_report(path)
    slots = cast(list[dict[str, Any]], report["slots"])
    slot0 = slots[0]
    slot2 = slots[2]

    assert report["path"] == str(path)
    assert report["file_size"] == FILE_SIZE
    assert len(cast(str, report["sha256"])) == 64
    assert report["last_save_marker"] == 0
    assert report["checksum_expected"] == report["checksum_actual"]
    assert report["occupied_slots"] == [1, 2]
    assert report["empty_slots"] == [3]
    assert report["valid_checksum_slots"] == [1, 2, 3]
    assert report["invalid_checksum_slots"] == []
    assert cast(dict[str, Any], slot0["resources"])["gold"] == 654321
    assert cast(dict[str, Any], slot0["resources"])["save_count"] == 9
    assert slot0["party_active"] == ["Crono", "Marle", "Lucca"]
    assert slot0["epoch_name"] == "WINGS"
    assert cast(dict[str, Any], slot0["progress"]) == {
        "position": {"x": 0, "y": 0},
        "timer": [0, 0, 0, 0, 0, 0, 0],
        "world_raw": 0,
    }
    assert slot2["is_empty_slot"] is True
    assert cast(dict[str, Any], slot2["resources"])["gold"] is None
    assert slot2["party_active"] == []


def test_inspection_report_summarizes_story_and_inventory_of_live_slots_only(
    tmp_path: Path,
) -> None:
    path = tmp_path / "fixture.srm"
    _write_snes_fixture(path)

    slots = cast(list[dict[str, Any]], build_snes_raw_inspection_report(path)["slots"])

    assert cast(dict[str, Any], slots[0]["story"])["active"] == ["Crono", "Marle", "Lucca"]
    assert cast(dict[str, Any], slots[0]["inventory"])["errors"] == []
    assert slots[2]["story"] is None
    assert slots[2]["inventory"] is None


def test_default_snapshot_path_uses_inspect_suffix(tmp_path: Path) -> None:
    path = tmp_path / "fixture.srm"

    assert default_snapshot_path(path) == tmp_path / "fixture.inspect.json"


def test_write_snes_raw_inspection_snapshot_writes_json(tmp_path: Path) -> None:
    path = tmp_path / "fixture.srm"
    _write_snes_fixture(path)

    written_path = write_snes_raw_inspection_snapshot(path)

    assert written_path == tmp_path / "fixture.inspect.json"
    assert written_path.exists()


def test_build_snes_raw_inspection_report_reports_invalid_checksum_slots(tmp_path: Path) -> None:
    path = tmp_path / "fixture.srm"
    _write_snes_fixture(path)
    raw = bytearray(path.read_bytes())
    raw[0] ^= 0xFF
    path.write_bytes(bytes(raw))

    report = build_snes_raw_inspection_report(path)

    assert report["valid_checksum_slots"] == [2, 3]
    assert report["invalid_checksum_slots"] == [1]
