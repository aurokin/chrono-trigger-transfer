"""Symmetric reported Arena losses and bound returns preserve gained ordinary items."""

import pytest

from games.chrono_trigger.directions.test_ds_to_steam_experimental import source, template
from games.chrono_trigger.directions.test_steam_fix import selected
from saveconv.core.sidecars.document import SidecarError
from saveconv.games.chrono_trigger.directions.ds_to_steam_experimental import convert_ds_to_steam
from saveconv.games.chrono_trigger.directions.steam_to_ds_experimental import convert_steam_to_ds
from saveconv.games.chrono_trigger.steam_exclusive import steam_arena_writes
from saveconv.games.chrono_trigger.steam_played_return import (
    capture_played_return,
    restore_played_return,
)


def test_steam_arena_losses_restore_after_ds_play_without_overwriting_gains() -> None:
    _, baseline = convert_ds_to_steam(source(), template())
    original = bytearray(baseline)
    original[0x9A4:0x9AA] = b"\x14\x40\x09\x20\x40\x02"
    plan, exported_file = convert_steam_to_ds(bytes(original), source())
    exported = selected(exported_file)
    assert [(loss.source_value, loss.written_value) for loss in plan.losses] == [(9, 0), (2, 0)]
    assert exported[0xB0C:0xB14] == bytes(8)
    sidecar = capture_played_return(plan, bytes(original), exported)
    _, exact = restore_played_return(sidecar, exported, baseline, source_slot=0, target_slot=0)
    assert exact == original
    played = bytearray(exported)
    played[0xD48] += 1
    played[0xB0C:0xB10] = b"\x02\x40\x03\0"
    _, returned = restore_played_return(
        sidecar, selected(source(played)), baseline, source_slot=0, target_slot=0
    )
    entries = {
        int.from_bytes(returned[i : i + 2], "little"): returned[i + 2]
        for i in range(0x9A1, 0xA22, 3)
    }
    assert entries[0x4002] == 3 and entries[0x4014] == 9 and entries[0x4020] == 2
    with pytest.raises(SidecarError, match="No free"):
        steam_arena_writes(plan.writes, bytes(original), bytes([1]) * len(original))


@pytest.mark.parametrize("entry", [b"\x14\x40\0", b"\x14\x40\x64"])
def test_steam_arena_omission_does_not_hide_invalid_counts(entry: bytes) -> None:
    _, baseline = convert_ds_to_steam(source(), template())
    original = bytearray(baseline)
    original[0x9A4:0x9A7] = entry
    with pytest.raises(ValueError, match="Malformed"):
        convert_steam_to_ds(bytes(original), source())


@pytest.mark.parametrize("offset", [0x9A1, 0x698])
def test_steam_duplicate_or_wrong_category_arena_entry_refuses(offset: int) -> None:
    _, baseline = convert_ds_to_steam(source(), template())
    original = bytearray(baseline)
    original[0x9A4:0x9A7] = b"\x14\x40\x03"
    original[offset : offset + 3] = b"\x14\x40\x03"
    with pytest.raises(ValueError, match=r"Duplicate|Malformed"):
        convert_steam_to_ds(bytes(original), source())
