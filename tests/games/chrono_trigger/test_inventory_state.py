from __future__ import annotations

import pytest

from saveconv.games.chrono_trigger.inventory_state import (
    inspect_inventory,
)


def _snes_slot(entries: list[tuple[int, int, int]]) -> bytes:
    slot = bytearray(0xA00)
    for index, item_id, count in entries:
        slot[index] = item_id
        slot[0x100 + index] = count
    slot[0x900] = 0xA5
    return bytes(slot)


def _ds_slot(entries: list[tuple[int, int, int, int]]) -> bytes:
    slot = bytearray(0x2800)
    for offset, item_id, count, opaque in entries:
        slot[offset : offset + 4] = item_id.to_bytes(2, "little") + bytes((count, opaque))
    slot[0x2000] = 0xA5
    return bytes(slot)


def test_native_inventory_validation_retains_key_locations_and_normalizes_ordinary_ids() -> None:
    snes = inspect_inventory(_snes_slot([(1, 0xBD, 12), (3, 0xD6, 1)]), "snes-raw")
    ds = inspect_inventory(_ds_slot([(0xB08, 0x4001, 12, 0), (0xBBC, 0x5007, 1, 0xA5)]), "ds-raw")
    assert snes["errors"] == ds["errors"] == []
    assert snes["ordinary"] == [{"item_id": 0xBD, "count": 12, "index": 1}]
    assert ds["ordinary"] == [{"item_id": 0xBD, "count": 12, "index": 0}]
    assert snes["keys"] == [{"item_id": 0xD6, "count": 1, "index": 3}]
    assert ds["keys"] == [{"item_id": 0x5007, "count": 1, "index": 2}]


@pytest.mark.parametrize(
    "entries,reason",
    [
        ([(0, 0, 1)], "nonzero ID"),
        ([(0, 0xBD, 0)], "count 1..99"),
        ([(0, 0xBD, 100)], "count 1..99"),
        ([(0, 0xFF, 1)], "unsupported"),
        ([(0, 0x1B, 1)], "unsupported"),
        ([(0, 0xBD, 2), (7, 0xBD, 3)], "duplicate"),
        ([(0, 0xD6, 1), (7, 0xD6, 1)], "duplicate"),
    ],
)
def test_invalid_snes_inventory_is_rejected_without_normalizing_away_evidence(
    entries: list[tuple[int, int, int]], reason: str
) -> None:
    slot = _snes_slot(entries)
    state = inspect_inventory(slot, "snes-raw")
    assert any(reason in error for error in state["errors"])


@pytest.mark.parametrize(
    "entries,reason",
    [
        ([(0xB08, 0, 1, 0)], "nonzero ID"),
        ([(0xB08, 0x4001, 0, 0)], "count 1..99"),
        ([(0xB08, 0x4001, 100, 0)], "count 1..99"),
        ([(0xB08, 0xFFFF, 1, 0)], "unsupported"),
        ([(0x6FC, 0x1B, 1, 0)], "unsupported"),
        ([(0xB08, 0x1001, 1, 0)], "wrong category"),
        ([(0xB08, 0x4001, 1, 1)], "nonzero DS inventory byte"),
        ([(0xB08, 0, 0, 1)], "nonzero DS inventory byte"),
        ([(0xB08, 0x4001, 2, 0), (0xB0C, 0x4001, 3, 0)], "duplicate"),
        ([(0xBB4, 0x5007, 1, 0), (0xBB8, 0x5007, 1, 0)], "duplicate"),
    ],
)
def test_invalid_ds_inventory_is_rejected_without_normalizing_away_evidence(
    entries: list[tuple[int, int, int, int]], reason: str
) -> None:
    slot = _ds_slot(entries)
    state = inspect_inventory(slot, "ds-raw")
    assert any(reason in error for error in state["errors"])


def test_ds_only_items_are_classified_apart_from_errors() -> None:
    # A DS-only consumable past the 19 shared ones and a weapon past SNES weapon 0x55.
    slot = _ds_slot([(0xB08, 0x4020, 2, 0), (0x6FC, 0x0061, 1, 0)])

    state = inspect_inventory(slot, "ds-raw")

    assert state["errors"] == []
    assert [(item["item_id"], item["count"]) for item in state["ds_only"]] == [
        (0x0061, 1),
        (0x4020, 2),
    ]


def test_duplicate_ds_only_items_are_errors() -> None:
    state = inspect_inventory(_ds_slot([(0xB08, 0x4020, 1, 0), (0xB0C, 0x4020, 1, 0)]), "ds-raw")

    assert any("duplicate" in error for error in state["errors"])
