"""World admission is independent of field-local ownership and vehicle guards."""

import pytest

from games.chrono_trigger.directions.test_ds_to_steam_experimental import (
    source,
    source_slot,
    template,
)
from games.chrono_trigger.directions.test_steam_fix import selected
from saveconv.games.chrono_trigger.directions.ds_to_steam_experimental import convert_ds_to_steam
from saveconv.games.chrono_trigger.directions.steam_to_ds_experimental import convert_steam_to_ds
from saveconv.games.chrono_trigger.steam_played_return import (
    capture_played_return,
    restore_played_return,
)
from saveconv.games.chrono_trigger.steam_vehicles import VEHICLE_FIELDS


@pytest.mark.parametrize(
    "counter",
    [
        0x5D,
        0x5E,
        0x6C,
        0x6D,
        0x78,
        0x88,
        0x89,
        0x98,
        0x9F,
        0xA0,
        0xAB,
        0xB4,
        0xBB,
        0xC2,
        0xC4,
        0xC6,
        0xCE,
        0xD0,
        0xD1,
        0xD2,
        0xD3,
        0xD4,
        0xD5,
        0xD6,
    ],
)
def test_qualified_world_continuation_and_bound_returns_in_both_directions(counter: int) -> None:
    slot = source_slot()
    slot[0x228] = counter
    # A world save never exports its stale local bank.
    slot[0x28:0x228] = bytes([0xA5]) * 512
    raw = source(slot)
    forward, steam = convert_ds_to_steam(raw, template())
    assert steam[0x201] == counter and steam[1:0x201] == template()[1:0x201]
    backward, output = convert_steam_to_ds(steam, source())
    assert selected(output)[0x228] == counter
    assert selected(output)[0x28:0x228] == selected(source())[0x28:0x228]
    for plan, original, exported in (
        (forward, selected(raw), steam),
        (backward, steam, selected(output)),
    ):
        sidecar = capture_played_return(plan, original, exported)
        _, restored = restore_played_return(
            sidecar, exported, original, source_slot=0, target_slot=0
        )
        assert restored == original


@pytest.mark.parametrize(
    "counter,map_id",
    [
        (0x5E, 0x18),
        (0x89, 0xAE),
        (0x98, 0x130),
        (0xAB, 0x117),
        (0xB4, 0x188),
        (0xC6, 0x19D),
        (0xD6, 0x1DA),
    ],
)
def test_mid_field_does_not_inherit_world_counter_admission(counter: int, map_id: int) -> None:
    slot = source_slot()
    slot[0x228], slot[0x3F7] = counter, 0x80
    slot[0x428:0x42A] = map_id.to_bytes(2, "little")
    with pytest.raises(ValueError, match="sampled campaign"):
        convert_ds_to_steam(source(slot), template())


def test_world_map_with_field_latch_is_not_a_qualified_late_template() -> None:
    slot = source_slot()
    slot[0x228] = 0x78
    _, steam = convert_ds_to_steam(source(slot), template())
    malformed = bytearray(steam)
    malformed[0x3D0] = 0x80
    with pytest.raises(ValueError, match="sampled campaign"):
        convert_ds_to_steam(source(), bytes(malformed))


def test_mid_world_keeps_unsupported_vehicle_transitions_refused() -> None:
    slot = source_slot()
    slot[0x228], slot[0x204C] = 0x78, 4
    with pytest.raises(ValueError, match="Vehicle transition"):
        convert_ds_to_steam(source(slot), template())


@pytest.mark.parametrize("counter", [0xC3, 0xCF, 0xD7])
def test_unqualified_world_sources_and_steam_templates_refuse(counter: int) -> None:
    slot = source_slot()
    slot[0x228] = counter
    _, valid_steam = convert_ds_to_steam(source(), template())
    steam = bytearray(valid_steam)
    steam[0x201] = counter
    for ds_save, steam_save in ((source(slot), template()), (source(), bytes(steam))):
        with pytest.raises(ValueError, match="sampled campaign"):
            convert_ds_to_steam(ds_save, steam_save)
    with pytest.raises(ValueError, match="sampled campaign"):
        convert_steam_to_ds(bytes(steam), source())


def test_qualified_late_world_carries_bounded_winged_epoch_state() -> None:
    slot = source_slot()
    slot[0x228] = 0xD6
    slot[0x204C], slot[0x204D], slot[0x205E] = 2, 2, 2
    slot[0x2060:0x2064] = b"\x90\x01\x10\x01"
    slot[0x2064] = 0xE3
    slot[0x2072:0x2074] = b"\xf1\x01"
    _, steam = convert_ds_to_steam(source(slot), template())
    _, result = convert_steam_to_ds(steam, source())
    returned = selected(result)
    for ds_offset, steam_offset, size in VEHICLE_FIELDS.values():
        expected = slot[ds_offset : ds_offset + size]
        assert steam[steam_offset : steam_offset + size] == expected
        assert returned[ds_offset : ds_offset + size] == expected
