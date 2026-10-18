from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest

from saveconv.games.chrono_trigger.checkpoint_state import (
    CATHEDRAL_CHECKPOINT_FINGERPRINTS,
    CATHEDRAL_CHECKPOINT_LAYOUTS,
    build_cathedral_checkpoint_state,
)


@pytest.mark.parametrize("format_id,size", [("snes-raw", 0xA00), ("ds-raw", 0x2800)])
def test_checkpoint_state_exposes_exact_location_and_roster(format_id: str, size: int) -> None:
    slot = bytearray(size)
    story, location, roster, joined = (
        (0x603, 0x5F3, 0x580, 0x5AF) if format_id == "snes-raw" else (0x228, 0x428, 0xD38, 0xD41)
    )
    slot[story] = 0x15
    slot[story + 4] = 0x58
    slot[story + 0x1E] = 8
    slot[story + 0x1D3] = 8
    slot[story + 0xF3] = 8
    slot[location : location + 4] = bytes((0xF1, 1, 25, 35))
    slot[roster : roster + 9] = bytes((0, 2, 4, 1, 128, 128, 128, 128, 128))
    slot[joined] = 0xE8
    state = build_cathedral_checkpoint_state(bytes(slot), format_id)
    assert state["story_counter"] == 0x15
    assert (state["map_id"], state["x"], state["y"]) == (0x1F1, 25, 35)
    assert state["roster"] == [0, 2, 4, 1, 128, 128, 128, 128, 128]
    assert state["joined_mask"] == 0xE8
    assert state["queen_chamber_chest_open"] is True
    assert state["queen_tower_chest_open"] is True
    assert state["guardia_forest_power_tab_collected"] is True
    assert state["hall_encounters_suppressed"] is True
    assert len(state["fingerprint_sha256"]) == 64
    assert json.loads(json.dumps(state)) == state


@pytest.mark.parametrize(
    "format_id,size,changes",
    [
        (
            "snes-raw",
            0xA00,
            [
                (0x203, 0xFF),
                (0x218, 0xFF),
                (0x227, 0xFF),
                (0x230, 0xFF),
                (0x232, 0xFF),
                (0x240, 0xFF),
                (0x420, 0xFF),
                (0x430, 0xFF),
                (0x437, 0xFF),
                (0x43E, 0xE0),
                (0x44D, 0x80),
                (0x7E3, 0x7F),
                (0x59C, 0xFF),
                (0x5B0, 0xFF),
                (0x5DF, 0xFF),
                (0x5E0, 0xFF),
                (0x5E9, 0xFF),
                (0x7F1, 0xFF),
            ],
        ),
        (
            "ds-raw",
            0x2800,
            [
                (0, 0xFF),
                (3, 0xFF),
                (0x464, 0xFF),
                (0x475, 0xFF),
                (0x478, 0xFF),
                (0x47F, 0xFF),
                (0x48E, 0xFF),
                (0x4A8, 0xFF),
                (0x6E8, 0xFF),
                (0xC68, 0xFF),
                (0xC6F, 0xFF),
                (0xC76, 0xE0),
                (0xC85, 0x80),
                (0x408, 0x7F),
                (0xC98, 0xFF),
                (0xD11, 0xFF),
                (0xD44, 0xFF),
                (0xD4F, 0xFF),
                (0x21EB, 0xFF),
                (0x416, 0xFF),
            ],
        ),
    ],
)
def test_documented_player_variation_keeps_fingerprint(
    format_id: str,
    size: int,
    changes: list[tuple[int, int]],
) -> None:
    baseline = bytes([0xA5]) * size
    expected = build_cathedral_checkpoint_state(baseline, format_id)["fingerprint_sha256"]
    for offset, mask in changes:
        changed = bytearray(baseline)
        changed[offset] ^= mask
        assert (
            build_cathedral_checkpoint_state(bytes(changed), format_id)["fingerprint_sha256"]
            == expected
        ), hex(offset)


@pytest.mark.parametrize(
    "format_id,size,changes",
    [
        (
            "snes-raw",
            0xA00,
            [
                (0, 1),
                (0x100, 1),
                (0x202, 1),
                (0x219, 1),
                (0x226, 1),
                (0x231, 1),
                (0x241, 1),
                (0x43E, 1),
                (0x44D, 1),
                (0x7E3, 0x80),
                (0x580, 1),
                (0x588, 1),
                (0x5AF, 1),
                (0x5F3, 1),
                (0x5F5, 1),
                (0x5F6, 1),
                (0x5F7, 1),
                (0x603, 1),
                (0x607, 1),
                (0x702, 0x10),
                (0x9FF, 1),
            ],
        ),
        (
            "ds-raw",
            0x2800,
            [
                (4, 1),
                (0x45C, 1),
                (0x476, 1),
                (0x480, 1),
                (0x4A9, 1),
                (0x6FC, 1),
                (0x6FF, 1),
                (0xBB4, 1),
                (0xC76, 1),
                (0xC85, 1),
                (0x408, 0x80),
                (0xCA2, 1),
                (0xD12, 1),
                (0xD38, 1),
                (0xD40, 1),
                (0xD41, 1),
                (0x428, 1),
                (0x42A, 1),
                (0x42B, 1),
                (0x42C, 1),
                (0x228, 1),
                (0x22C, 1),
                (0x327, 0x10),
                (0x204A, 1),
                (0x204B, 1),
                (0x27FF, 1),
            ],
        ),
    ],
)
def test_story_inventory_and_opaque_changes_reject_same_fingerprint(
    format_id: str,
    size: int,
    changes: list[tuple[int, int]],
) -> None:
    baseline = bytes(size)
    expected = build_cathedral_checkpoint_state(baseline, format_id)["fingerprint_sha256"]
    for offset, mask in changes:
        changed = bytearray(baseline)
        changed[offset] ^= mask
        assert (
            build_cathedral_checkpoint_state(bytes(changed), format_id)["fingerprint_sha256"]
            != expected
        ), hex(offset)


@pytest.mark.parametrize("format_id", ["snes-raw", "ds-raw"])
@pytest.mark.parametrize("difference", [-1, 1])
def test_checkpoint_fingerprint_rejects_wrong_slot_length(format_id: str, difference: int) -> None:
    with pytest.raises(ValueError, match="expected"):
        build_cathedral_checkpoint_state(
            bytes(CATHEDRAL_CHECKPOINT_LAYOUTS[format_id].size + difference), format_id
        )


def test_checkpoint_fingerprint_rejects_unknown_format() -> None:
    with pytest.raises(ValueError, match="unsupported"):
        build_cathedral_checkpoint_state(bytes(0x2800), "ds-dsv")


def test_curated_model_agrees_with_runtime_constants_and_masks() -> None:
    path = Path(__file__).resolve().parents[3] / "data" / "cathedral_checkpoint_model.json"
    model = cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))
    formats = cast(dict[str, dict[str, object]], model["formats"])
    for format_id, layout in CATHEDRAL_CHECKPOINT_LAYOUTS.items():
        entry = formats[format_id]
        assert entry["slot_size"] == layout.size
        assert entry["character_base"] == layout.character_base
        assert entry["character_stride"] == layout.character_stride
        assert entry["character_count"] == 7
        assert entry["character_ranges"] == [list(r) for r in layout.character_ranges]
        assert entry["variable_ranges"] == [list(r) for r in layout.variable_ranges]
        assert entry["masked_ranges"] == [list(r) for r in layout.masked_ranges]
        references = cast(dict[str, dict[str, object]], entry["references"])
        assert references.keys() == CATHEDRAL_CHECKPOINT_FINGERPRINTS[format_id].keys()
        for role in references:
            assert (
                references[role]["fingerprint_sha256"]
                == (CATHEDRAL_CHECKPOINT_FINGERPRINTS[format_id][role])
            )
