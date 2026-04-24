from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

import saveconv.games.chrono_trigger.ds_runtime_crosswalk as runtime_crosswalk
from saveconv.core.errors import SaveconvError
from saveconv.games.chrono_trigger.adapters.ds import MIN_FILE_SIZE, SLOT_BASE, SLOT_SIZE
from saveconv.games.chrono_trigger.ds_runtime_crosswalk import (
    DsRuntimeCrosswalkError,
    build_ds_runtime_crosswalk_report,
    load_runtime_crosswalk_regions,
    read_runtime_ram_dump,
)


def _make_patterned_ds_save(slot_index: int) -> bytes:
    raw = bytearray(MIN_FILE_SIZE)
    slot = bytearray(SLOT_SIZE)
    for offset in range(SLOT_SIZE):
        slot[offset] = (offset * 17 + 23) & 0xFF
    start = SLOT_BASE + slot_index * SLOT_SIZE
    raw[start : start + SLOT_SIZE] = slot
    return bytes(raw)


def _make_matching_ram_dump(ds_save: bytes, slot_index: int) -> bytes:
    regions = load_runtime_crosswalk_regions()
    ram_size = max(region.flat_ram_offset + region.width for region in regions)
    ram = bytearray(ram_size)
    slot_start = SLOT_BASE + slot_index * SLOT_SIZE
    slot = ds_save[slot_start : slot_start + SLOT_SIZE]
    for region in regions:
        if region.source_group != "confirmed_runtime_mappings":
            continue
        start = region.flat_ram_offset
        end = start + region.width
        slot_start = region.slot_local_offset
        ram[start:end] = slot[slot_start : slot_start + region.width]
    return bytes(ram)


def test_runtime_crosswalk_predicts_save_mirrors_without_ram_dump(tmp_path: Path) -> None:
    save_path = tmp_path / "chrono-trigger.sav"
    save_path.write_bytes(_make_patterned_ds_save(slot_index=2))

    report = build_ds_runtime_crosswalk_report(save_path, slot_index=2)

    assert report["mode"] == "predict"
    assert report["status"] == "predicted"
    assert report["slot_number"] == 3
    assert report["summary"]["checked_exact_regions"] == 18
    assert report["summary"]["research_only_regions"] == 3
    money_region = next(region for region in report["regions"] if region["name"] == "money")
    assert money_region["slot_local_offset"] == "0x0d44"
    assert money_region["flat_ram_offset"] == "0x731fc"
    assert "matches" not in money_region


def test_runtime_crosswalk_validates_matching_ram_dump(tmp_path: Path) -> None:
    save_path = tmp_path / "chrono-trigger.sav"
    ds_save = _make_patterned_ds_save(slot_index=2)
    save_path.write_bytes(ds_save)
    ram_path = tmp_path / "memory.bin"
    ram_path.write_bytes(_make_matching_ram_dump(ds_save, slot_index=2))

    report = build_ds_runtime_crosswalk_report(
        save_path,
        slot_index=2,
        ram_dump_path=ram_path,
    )

    assert report["mode"] == "validate"
    assert report["status"] == "passed"
    assert report["summary"]["passed"] == 18
    assert report["summary"]["failed"] == 0
    assert all(region["matches"] for region in report["regions"])


def test_runtime_crosswalk_reports_first_mismatch(tmp_path: Path) -> None:
    save_path = tmp_path / "chrono-trigger.sav"
    ds_save = _make_patterned_ds_save(slot_index=2)
    save_path.write_bytes(ds_save)
    ram = bytearray(_make_matching_ram_dump(ds_save, slot_index=2))
    ram[0x731FC + 2] ^= 0xFF
    ram_path = tmp_path / "memory.bin"
    ram_path.write_bytes(bytes(ram))

    report = build_ds_runtime_crosswalk_report(
        save_path,
        slot_index=2,
        ram_dump_path=ram_path,
    )

    assert report["status"] == "failed"
    failed = [region for region in report["regions"] if region["matches"] is False]
    assert [region["name"] for region in failed] == [
        "money_state_prefix",
        "ng_plus_area",
        "money",
    ]
    assert failed[-1]["first_mismatch"] == {
        "relative_offset": "0x2",
        "expected": "0xbd",
        "actual": "0x42",
    }


def test_runtime_crosswalk_accepts_hex_text_and_binary_dumps(tmp_path: Path) -> None:
    hex_path = tmp_path / "memory.hex"
    hex_path.write_text("00 0a FF\n", encoding="ascii")
    assert read_runtime_ram_dump(hex_path) == b"\x00\x0a\xff"

    text_path = tmp_path / "memory.txt"
    text_path.write_text("not a byte dump", encoding="ascii")
    assert read_runtime_ram_dump(text_path) == b"not a byte dump"

    binary_path = tmp_path / "memory.bin"
    binary_path.write_bytes(b"\xff\xfe\x00")
    assert read_runtime_ram_dump(binary_path) == b"\xff\xfe\x00"


def test_runtime_crosswalk_rejects_empty_ram_dump(tmp_path: Path) -> None:
    ram_path = tmp_path / "empty.hex"
    ram_path.write_text(" \n", encoding="ascii")

    with pytest.raises(DsRuntimeCrosswalkError, match="RAM dump is empty"):
        read_runtime_ram_dump(ram_path)


def test_runtime_crosswalk_rejects_short_ram_dump(tmp_path: Path) -> None:
    save_path = tmp_path / "chrono-trigger.sav"
    save_path.write_bytes(_make_patterned_ds_save(slot_index=2))
    ram_path = tmp_path / "short.bin"
    ram_path.write_bytes(b"\x00")

    with pytest.raises(DsRuntimeCrosswalkError, match="RAM dump too short"):
        build_ds_runtime_crosswalk_report(
            save_path,
            slot_index=2,
            ram_dump_path=ram_path,
        )


def test_runtime_crosswalk_rejects_invalid_crosswalk_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        runtime_crosswalk,
        "_load_crosswalk_payload",
        lambda: {"confirmed_runtime_mappings": "invalid"},
    )

    with pytest.raises(SaveconvError, match="invalid crosswalk group"):
        load_runtime_crosswalk_regions()


def test_runtime_crosswalk_rejects_invalid_crosswalk_integer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payload: dict[str, Any] = {
        "confirmed_runtime_mappings": [
            {
                "name": "bad",
                "slot_local_offset": None,
                "flat_ram_offset": "0x1",
                "ds_bus_address": "0x02000001",
                "observed_width": "0x1",
                "status": "exact",
            }
        ],
        "non_exact_runtime_regions": [],
    }
    monkeypatch.setattr(
        runtime_crosswalk,
        "_load_crosswalk_payload",
        lambda: payload,
    )

    with pytest.raises(SaveconvError, match="invalid integer field"):
        load_runtime_crosswalk_regions()


def test_runtime_crosswalk_loads_integer_payload_fields(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payload: dict[str, Any] = {
        "confirmed_runtime_mappings": [
            {
                "name": "integer_region",
                "slot_local_offset": 1,
                "flat_ram_offset": 2,
                "ds_bus_address": 0x02000002,
                "observed_width": 3,
                "status": "exact",
                "encoding": "u24le",
            }
        ],
        "non_exact_runtime_regions": [
            {
                "name": "decimal_region",
                "slot_local_offset": "4",
                "flat_ram_offset": "5",
                "ds_bus_address": "33554437",
                "tested_width": "6",
                "status": "not_exact_postload",
            }
        ],
    }
    monkeypatch.setattr(
        runtime_crosswalk,
        "_load_crosswalk_payload",
        lambda: payload,
    )

    regions = load_runtime_crosswalk_regions()

    assert regions[0].slot_local_offset == 1
    assert regions[0].encoding == "u24le"
    assert regions[1].width == 6
