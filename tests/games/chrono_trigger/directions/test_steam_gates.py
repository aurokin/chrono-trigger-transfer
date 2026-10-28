"""Native-qualified Steam scope, port preservation and Arena return contracts."""

import pytest

from games.chrono_trigger.directions.test_ds_to_steam_experimental import (
    source,
    source_slot,
    template,
)
from games.chrono_trigger.directions.test_steam_fix import selected, with_settings
from saveconv.core.sidecars.document import SidecarError
from saveconv.games.chrono_trigger.adapters.steam import SteamPayloadAdapter
from saveconv.games.chrono_trigger.directions.ds_to_steam_experimental import convert_ds_to_steam
from saveconv.games.chrono_trigger.directions.steam_to_ds_experimental import convert_steam_to_ds
from saveconv.games.chrono_trigger.ds_names import encode_name
from saveconv.games.chrono_trigger.steam_cycle import require_supported_cycle
from saveconv.games.chrono_trigger.steam_exclusive import arena_inventory_values
from saveconv.games.chrono_trigger.steam_played_return import (
    capture_played_return,
    restore_played_return,
)


@pytest.mark.parametrize("epoch", ["Epoch", "EpochX"])
@pytest.mark.parametrize("origin", ["ds", "steam"])
@pytest.mark.parametrize("marker,latch", [(0, 0), (0xA, 0), (0x45, 1), (0x4F, 1), (0x4F, 0)])
def test_qualified_cycle_state_roundtrips_and_survives_played_return(
    origin: str, marker: int, latch: int, epoch: str
) -> None:
    slot = source_slot()
    slot[0xD08:0xD18] = encode_name(epoch).ljust(16, b"\0")
    slot[0x423], slot[0x2129], slot[0x3F7] = marker, latch, latch << 4
    slot[0xD54:0xD56] = (int(bool(marker & 0x45))).to_bytes(2, "little")
    raw = with_settings(source(slot))
    plan, steam = convert_ds_to_steam(raw, template(epoch))
    if origin == "ds":
        original, exported, target = selected(raw), steam, selected(raw)
        played = bytearray(exported)
        played[SteamPayloadAdapter().parse(exported).roster_offset + 15] += 1
    else:
        plan, out = convert_steam_to_ds(steam, raw)
        original, exported, target = steam, selected(out), steam
        played = bytearray(exported)
        played[0xD48] += 1
        played = bytearray(selected(source(played)))
    sidecar = capture_played_return(plan, original, exported)
    _, exact = restore_played_return(sidecar, exported, target, source_slot=0, target_slot=0)
    assert exact == original
    _, returned = restore_played_return(
        sidecar, bytes(played), target, source_slot=0, target_slot=0
    )
    events, script = (
        (0x228, 0x2129)
        if origin == "ds"
        else (0x201, 0x1E66 + SteamPayloadAdapter().parse(returned).delta)
    )
    assert returned[events + 0x1FB] == marker and returned[script] & 1 == latch


@pytest.mark.parametrize("marker,active,latch,count", [(0, 1, 1, 1), (0x45, 1, 0, 1), (1, 0, 0, 1)])
def test_ds_unknown_or_inconsistent_cycle_tuple_refuses(
    marker: int, active: int, latch: int, count: int
) -> None:
    slot = source_slot()
    slot[0x423], slot[0x3F7], slot[0x2129], slot[0xD54] = marker, active << 4, latch, count
    with pytest.raises(ValueError, match="cycle marker"):
        require_supported_cycle(bytes(slot), "ds-raw")


def test_observed_fd05_is_template_owned_and_returns_through_bound_sidecar() -> None:
    _, baseline = convert_ds_to_steam(source(), template())
    original = bytearray(baseline)
    original[0x1E68] = 1
    plan, out = convert_steam_to_ds(bytes(original), source())
    assert selected(out)[0x212B] == 0
    sidecar = capture_played_return(plan, bytes(original), selected(out))
    played = bytearray(selected(out))
    played[0xD48] += 1
    _, returned = restore_played_return(
        sidecar, selected(source(played)), baseline, source_slot=0, target_slot=0
    )
    assert returned[0x1E68] == 1


def test_arena_consumables_freeze_in_sidecar_and_restore_without_losing_played_items() -> None:
    slot = source_slot()
    slot[0xB0C:0xB14] = b"\x14\x40\x09\0\x20\x40\x02\0"
    raw = source(slot)
    plan, exported = convert_ds_to_steam(raw, template())
    assert len(plan.losses) == 2
    assert exported[0x9A4:0x9AA] == bytes(6)
    sidecar = capture_played_return(plan, selected(raw), exported)
    played = bytearray(exported)
    played[0xB1E] += 1
    # Gain an ordinary item in a slot formerly occupied by an Arena item.
    played[0x9A4:0x9A7] = b"\x02\x40\x03"
    _, returned = restore_played_return(
        sidecar, bytes(played), selected(source()), source_slot=0, target_slot=0
    )
    entries = {
        int.from_bytes(returned[i : i + 2], "little"): returned[i + 2]
        for i in range(0xB08, 0xBB4, 4)
    }
    assert entries[0x4002] == 3 and entries[0x4014] == 9 and entries[0x4020] == 2
    with pytest.raises(SidecarError, match="No free"):
        arena_inventory_values(bytes(slot), bytes([1]) * len(slot))
    with pytest.raises(ValueError, match="Arena-exclusive"):
        damaged = bytearray(exported)
        damaged[0x9A1:0x9A4] = b"\x14\x40\x01"
        convert_steam_to_ds(bytes(damaged), source())


def test_arena_items_in_equipment_category_stay_refused() -> None:
    slot = source_slot()
    slot[0x6FC:0x700] = b"\x14\x40\x01\0"
    with pytest.raises(ValueError, match="inventory/equipment"):
        convert_ds_to_steam(source(slot), template())


@pytest.mark.parametrize("map_id,field", [(0x194, False), (0x19D, True)])
def test_c3_admission_requires_the_qualified_field_map(map_id: int, field: bool) -> None:
    slot = source_slot()
    slot[0x228], slot[0x3F7] = 0xC3, 0x80 if field else 0
    slot[0x428:0x42A] = map_id.to_bytes(2, "little")
    with pytest.raises(ValueError, match=r"sampled|save kind"):
        convert_ds_to_steam(source(slot), template())


def test_completed_d6_field_requires_the_qualified_title_source_map() -> None:
    slot = source_slot()
    slot[0x228], slot[0x423], slot[0xD54] = 0xD6, 0x45, 1
    slot[0x3F7] = 0x80
    slot[0x428:0x42A] = b"\xDB\x01"
    with pytest.raises(ValueError, match="sampled"):
        convert_ds_to_steam(source(slot), template())


def test_c3_loader_scratch_stays_local_during_played_return() -> None:
    slot = source_slot()
    slot[0x228], slot[0x3F7] = 0xC3, 0x80
    slot[0x428:0x42D] = b"\x94\x01\x0a\x17\0"
    target = bytearray(template())
    target[0x201], target[0x3D0] = 0xC3, 0x80
    target[0x401:0x406] = b"\x94\x01\x09\x17\0"
    target[1:0x201] = slot[0x28:0x228]
    target[13:15] = (0x9F).to_bytes(2, "little")
    raw = source(slot)
    plan, exported = convert_ds_to_steam(raw, bytes(target))
    assert exported[13:15] == target[13:15]
    assert not any(write.field == "native.locals.6" for write in plan.writes)
    sidecar = capture_played_return(plan, selected(raw), exported)
    played = bytearray(exported)
    played[0xB1E] += 1
    _, returned = restore_played_return(
        sidecar, bytes(played), selected(raw), source_slot=0, target_slot=0
    )
    assert returned[0x34:0x36] == slot[0x34:0x36] == bytes(2)


def test_coherent_new_cycle_cannot_restore_previous_cycle_history() -> None:
    plan, exported = convert_ds_to_steam(source(), template())
    sidecar = capture_played_return(plan, selected(source()), exported)
    played = bytearray(exported)
    played[0x3D0], played[0x3FC], played[0x1E66], played[0xB21] = 0x10, 0x45, 1, 1
    with pytest.raises(SidecarError, match="new-cycle"):
        restore_played_return(
            sidecar, bytes(played), selected(source()), source_slot=0, target_slot=0
        )


@pytest.mark.parametrize("active", [False, True])
def test_completed_d6_title_source_does_not_admit_ongoing_late_ng_play(active: bool) -> None:
    slot = source_slot()
    slot[0x228], slot[0x423], slot[0xD54] = 0xD6, 0x45, 1
    slot[0x3F7], slot[0x2129] = 0x80 | (int(active) << 4), int(active)
    slot[0x428:0x42D] = b"\xda\x01\x0b\x3c\0"
    target = bytearray(template())
    target[1:0x201] = slot[0x28:0x228]
    target[0x401:0x406] = b"\xda\x01\x0b\x3b\0"
    target[0x3D0] = 0x80
    if active:
        with pytest.raises(ValueError, match="sampled"):
            convert_ds_to_steam(source(slot), bytes(target))
    else:
        _, exported = convert_ds_to_steam(source(slot), bytes(target))
        assert exported[0xB21] == 1 and exported[0x3FC] == 0x45
