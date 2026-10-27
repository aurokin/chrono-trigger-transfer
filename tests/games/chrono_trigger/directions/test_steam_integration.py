"""Generated storage, masked ownership and played-return regression controls."""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from games.chrono_trigger.adapters.test_steam import ADAPTER, WRITER, generated_payload, plan
from games.chrono_trigger.directions.test_ds_to_steam_experimental import (
    source,
    source_slot,
    template,
)
from saveconv.core.sidecars.document import SidecarError
from saveconv.games.chrono_trigger.adapters import ds
from saveconv.games.chrono_trigger.adapters.steam_container import SteamCipher, SteamContainer
from saveconv.games.chrono_trigger.directions.ds_to_steam_experimental import convert_ds_to_steam
from saveconv.games.chrono_trigger.directions.steam_to_ds_experimental import convert_steam_to_ds
from saveconv.games.chrono_trigger.ds_names import encode_name
from saveconv.games.chrono_trigger.steam_common import SteamCommon, decode_common, slot_filename
from saveconv.games.chrono_trigger.steam_cycle import initial_ng_plus_candidate, require_first_cycle
from saveconv.games.chrono_trigger.steam_exclusive import ds_exclusive_values
from saveconv.games.chrono_trigger.steam_masks import EXTENDED_MASKS
from saveconv.games.chrono_trigger.steam_played_return import (
    capture_played_return,
    restore_played_return,
)
from saveconv.games.chrono_trigger.steam_serializer import STORAGE_FIELDS, storage_fields
from saveconv.games.chrono_trigger.steam_tables import (
    CHARACTER_IDS,
    DS_TO_STEAM_CHARACTERS,
    DS_TO_STEAM_ITEMS,
    DS_TO_STEAM_TECHS,
    STEAM_TO_DS_CHARACTERS,
    STEAM_TO_DS_ITEMS,
    STEAM_TO_DS_TECHS,
)
from saveconv.games.chrono_trigger.steam_vehicles import VEHICLE_FIELDS, require_supported

ROOT = Path(__file__).resolve().parents[4]


def selected(raw: bytes) -> bytes:
    return ds.DsSaveAdapter().parse(raw).slots[0].data


@pytest.mark.parametrize("epoch", ["", "Epoch", "x" * 128, "x" * 255, "時の翼あ"])
def test_serializer_map_covers_dynamic_payload_once_and_bounds_writes(epoch: str) -> None:
    raw = generated_payload(epoch)
    payload = ADAPTER.parse(raw)
    members = storage_fields(payload.delta)
    positions = [i for _, offset, width in members for i in range(offset, offset + width)]
    assert sorted(positions) == list(range(len(raw)))
    assert len(STORAGE_FIELDS) == 230
    for field in payload.fields:
        assert any(
            offset <= field.offset and field.offset + field.length <= offset + width
            for _, offset, width in members
        )
    assert WRITER.apply_plan(raw, plan()) == raw


def test_serializer_storage_map_matches_the_reviewed_evidence() -> None:
    rows = json.loads((ROOT / "data/steam_save_serializer.json").read_text())["slot_fields"]
    assert [(field.name, field.offset, field.width, field.source) for field in STORAGE_FIELDS] == [
        (row["name"], int(row["offset"], 16), row["width"], row["source"]) for row in rows
    ]


def test_common_prefix_endian_boolean_default_dispatch_and_opaque_preservation() -> None:
    cipher = SteamCipher(list(range(1042)), bytes(8))
    body = bytearray(range(27))
    body[2], body[3] = 0xFF, 20
    body[17:21] = b"\x01\x23\x45\x67"
    container = SteamContainer(bytes(body), b"\xa5", bytes(range(8)))
    raw = b"\x0f\x00" + cipher.encrypt(container)
    common = decode_common(raw, cipher)
    assert common.container == container
    assert common.new_game_plus_unlocked and common.ending_gallery_mask == 0x01234567
    assert common.last_selected_slot == 20
    assert [common.default_slot(mode, 3) for mode in range(6)] == [3, 0, 0, 0, 3, 3]
    assert common.default_slot(0, 21) == common.default_slot(5, -1) == 0
    body[2], body[3] = 0, 255
    invalid_index = replace(container, payload=bytes(body))
    decoded = decode_common(b"\x0f\x00" + cipher.encrypt(invalid_index), cipher)
    assert not decoded.new_game_plus_unlocked and decoded.default_slot(1, 4) == 0
    for mode in (-1, 6):
        with pytest.raises(ValueError, match="menu mode"):
            common.default_slot(mode, 0)
    with pytest.raises(ValueError, match="version"):
        decode_common(b"\x03\x00" + raw[2:], cipher)
    short = SteamContainer(bytes(26), bytes(2), bytes(8))
    with pytest.raises(ValueError, match="27 logical"):
        decode_common(b"\x0f\x00" + cipher.encrypt(short), cipher)
    assert slot_filename(3) == "save_20.bin" and slot_filename(20) == "save_03.bin"
    assert slot_filename(0) == "save_00.bin" and slot_filename(19) == "save_19.bin"
    for index in (-1, 21):
        with pytest.raises(ValueError, match="internal slot"):
            slot_filename(index)


@pytest.mark.parametrize("index,expected", [(19, 19), (20, 0)])
def test_manual_menu_default_excludes_resume(index: int, expected: int) -> None:
    body = bytearray(27)
    body[3] = index
    common = SteamCommon(SteamContainer(bytes(body), b"", bytes(8)))
    assert common.default_slot(1, 4) == expected
    for mode in (0, 4, 5):
        assert common.default_slot(mode, index) == expected
    for mode in (2, 3):
        assert common.default_slot(mode, index) == 0


def test_full_identity_maps_match_reviewed_ids_in_both_directions() -> None:
    evidence = json.loads((ROOT / "data/steam_tables.json").read_text())
    items = {int(row["ds_id"], 16): int(row["steam_id"], 16) for row in evidence["items"]}
    techs = {row["ds_id"]: row["steam_id"] for row in evidence["techs"]["rows"]}
    assert len(items) == 347 and DS_TO_STEAM_ITEMS == STEAM_TO_DS_ITEMS == items
    assert len(techs) == 124 and DS_TO_STEAM_TECHS == STEAM_TO_DS_TECHS == techs
    assert list(CHARACTER_IDS.values()) == list(ds.CHARACTER_NAMES)
    assert DS_TO_STEAM_CHARACTERS == STEAM_TO_DS_CHARACTERS == dict(enumerate(range(7)))


@pytest.mark.parametrize(
    "category,item",
    [
        ("weapon", 0x005A),
        ("armor", 0x1021),
        ("helmet", 0x2019),
        ("accessory", 0x3028),
        ("consumable", 0x4013),
        ("key_item", 0x5019),
    ],
)
def test_reviewed_extension_item_families_roundtrip(
    category: str,
    item: int,
) -> None:
    # Category arrays use different packed strides on DS and Steam.
    from saveconv.games.chrono_trigger.inventory_layout import INVENTORY_LAYOUT
    from saveconv.games.chrono_trigger.steam_layout import INVENTORY

    ds_offset = next(offset for name, offset, _ in INVENTORY_LAYOUT if name == category)
    steam_offset = next(offset for name, offset, _ in INVENTORY if name == category)
    slot = source_slot()
    slot[ds_offset : ds_offset + 4] = item.to_bytes(2, "little") + b"\x02\0"
    _, steam = convert_ds_to_steam(source(slot), template())
    assert steam[steam_offset : steam_offset + 3] == item.to_bytes(2, "little") + b"\x02"
    _, returned = convert_steam_to_ds(steam, source())
    assert selected(returned)[ds_offset : ds_offset + 4] == slot[ds_offset : ds_offset + 4]


@pytest.mark.parametrize("item", [0x0065, 0x4014, 0x3024, 0x5000, 0xFFFF])
def test_table_presence_does_not_admit_dummy_arena_placeholder_or_wrong_category(item: int) -> None:
    slot = source_slot()
    slot[0xB08:0xB0C] = item.to_bytes(2, "little") + b"\x01\0"
    with pytest.raises(ValueError, match="inventory"):
        convert_ds_to_steam(source(slot), template())


@pytest.mark.parametrize("delta", [0, 7])
def test_extended_masks_treasure_and_unknown_bytes_in_both_directions(delta: int) -> None:
    slot = source_slot()
    raw_target = template()
    if delta:
        names = ("CronoX", "MarleX", "LuccaX", "RoboX", "FrogX", "Ayla", "Magus", "Epoch")
        for index, name in enumerate(names):
            slot[0xC98 + 16 * index : 0xCA8 + 16 * index] = encode_name(name).ljust(16, b"\0")
        strings = b"".join(bytes([len(name)]) + name.encode() for name in (*names, *names[:2]))
        raw_target = raw_target[:0xAD6] + strings + raw_target[0xB0F:]
        assert ADAPTER.parse(raw_target).delta == delta
    target = bytearray(raw_target)
    # Every chest flag, including the 21..2B band formerly classified SNES-exclusive.
    slot[0x229:0x254] = bytes((i * 37 + 1) & 255 for i in range(43))
    for index, mask in EXTENDED_MASKS.items():
        if index in (0, 14):
            continue
        slot[0x2129 + index] = mask
        target[0x1E66 + delta + index] = (~mask) & 255
    target[0x1E66 + delta] = 0x04  # Steam-only ext0 bit.
    target[0x1E6B + delta] = 0x03  # Steam-only late flags.
    target[0x1E66 + delta + 37] = 0x55  # No established writer; retain unknown byte.
    _, steam = convert_ds_to_steam(source(slot), bytes(target))
    assert steam[0x202:0x22D] == slot[0x229:0x254]
    assert steam[0x1E66 + delta] == 4 and steam[0x1E6B + delta] == 3
    assert steam[0x1E66 + delta + 37] == 0x55
    ds_target = source_slot()
    ds_target[0x2129] = 0  # World save; transient EOT handshake remains guarded.
    ds_target[0x2137] = 1
    for index, mask in EXTENDED_MASKS.items():
        if index not in (0, 14):
            ds_target[0x2129 + index] = (~mask) & 255
    _, returned = convert_steam_to_ds(steam, source(ds_target))
    actual = selected(returned)
    assert actual[0x2129] == 0 and actual[0x2137] == 1
    for index in EXTENDED_MASKS:
        if index not in (0, 14):
            assert actual[0x2129 + index] == 255


@pytest.mark.parametrize("offset,value", [(0x212B, 1), (0x212C, 1), (0x212D, 1), (0x212E, 1)])
def test_ds_port_specific_bytes_stay_refused(offset: int, value: int) -> None:
    slot = source_slot()
    slot[offset] = value
    with pytest.raises(ValueError, match="port-specific"):
        convert_ds_to_steam(source(slot), template())


@pytest.mark.parametrize(
    "offset,value,message",
    [
        (0x1E68, 1, "port-specific"),
        (0x1E69, 1, "port-specific"),
        (0x1E6A, 1, "port-specific"),
        (0x1E6B, 8, "late port-state"),
        (0x1E71, 1, "Arena"),
        (0x1E74, 1, "Arena"),
    ],
)
def test_steam_port_and_arena_unknowns_stay_refused(offset: int, value: int, message: str) -> None:
    target = bytearray(template())
    target[offset] = value
    with pytest.raises(ValueError, match=message):
        convert_ds_to_steam(source(), bytes(target))


def test_blackbird_shared_latch_and_twelve_stash_ids_are_coupled() -> None:
    slot = source_slot()
    for member in range(3):
        for offset, item in ((0x2E3, 0x2001), (0x2E5, 0x1001), (0x216D, 1), (0x216F, 0x3001)):
            start = offset + member * 4
            slot[start : start + 2] = item.to_bytes(2, "little")
    slot[0x2137] = 0x8D  # Blackbird80, Arena0C and DS EOT01.
    slot[0x2134] = 0x22  # Captured through the sidecar, not copied into Steam.
    _, steam = convert_ds_to_steam(source(slot), template())
    assert steam[0x1E74] == 0x80 and steam[0x1E71] == 0
    _, returned = convert_steam_to_ds(steam, source(slot))
    assert selected(returned)[0x2137] == 0x8D
    damaged = bytearray(slot)
    damaged[0x216D:0x216F] = b"\xff\xff"
    with pytest.raises(ValueError, match="equipment"):
        convert_ds_to_steam(source(damaged), template())
    slot[0x428:0x42A] = (0x29B).to_bytes(2, "little")
    with pytest.raises(ValueError, match="Arena location"):
        convert_ds_to_steam(source(slot), template())


def test_arena_sidecar_freezes_training_and_retains_played_shared_latch_and_endings() -> None:
    original = source_slot()
    original[0x2134], original[0x2137] = 0x21, 0x0D
    original[0x21DD] = 0x32
    original[0x20F6] = 1
    original[0x21E0:0x21E4] = (3400).to_bytes(4, "little")
    original[0x21E4:0x21E8] = (4000).to_bytes(4, "little")
    raw = source(original)
    conversion, exported = convert_ds_to_steam(raw, template())
    sidecar = capture_played_return(conversion, selected(raw), exported)
    played = bytearray(exported)
    played[0xB1E:0xB21] = (4000).to_bytes(3, "little")
    target = source_slot()
    target[0x20F6] = 4
    target[0x2137] = 1
    _, restored = restore_played_return(
        sidecar, bytes(played), selected(source(target)), source_slot=0, target_slot=0
    )
    assert restored[0x2134] == 0x21 and restored[0x2137] == 0x0D
    assert restored[0x2129] == 0 and restored[0x21DD] == 0x32
    assert restored[0x20F6] == 5
    assert int.from_bytes(restored[0x21E0:0x21E4], "little") == 3943
    assert int.from_bytes(restored[0x21E4:0x21E8], "little") == 4543
    original[0x21E0:0x21E4] = (0xFFFFFFFF).to_bytes(4, "little")
    with pytest.raises(SidecarError, match="timestamp"):
        ds_exclusive_values(bytes(original), restored)


def test_steam_sidecar_restores_cycle_bound_port_flags_and_preserves_new_target_bits() -> None:
    _, base = convert_ds_to_steam(source(), template())
    original = bytearray(base)
    original[0x1E66], original[0x1E6B] = 4, 3
    conversion, exported = convert_steam_to_ds(bytes(original), source())
    sidecar = capture_played_return(conversion, bytes(original), selected(exported))
    played = bytearray(selected(exported))
    played[0xD48] += 1
    target = bytearray(base)
    target[0x1E6B] = 4
    restored_plan, restored = restore_played_return(
        sidecar,
        selected(source(played)),
        bytes(target),
        source_slot=0,
        target_slot=0,
    )
    assert restored[0x1E66] == 4 and restored[0x1E6B] == 7
    assert WRITER.apply_plan(bytes(target), restored_plan) == restored
    target[0xB1D] += 1
    with pytest.raises(SidecarError, match="matching completion counters"):
        restore_played_return(
            sidecar, selected(source(played)), bytes(target), source_slot=0, target_slot=0
        )


@pytest.mark.parametrize("active", [False, True])
def test_epoch_fields_transfer_with_independent_field_and_counter_guards(active: bool) -> None:
    slot = source_slot()
    values = {name: 0 for name in VEHICLE_FIELDS}
    values.update(
        {
            "epoch.flags": 0xA3,
            "epoch.x": 1248,
            "epoch.y": 160,
            "epoch.location": 0x1F6,
            "dactyl.flags": 0x80,
            "dactyl.x": 600,
            "dactyl.y": 472,
        }
    )
    if active:
        values.update({"state": 2, "previous_state": 2, "selector": 2})
    for name, (offset, _, size) in VEHICLE_FIELDS.items():
        slot[offset : offset + size] = values[name].to_bytes(size, "little")
    _, steam = convert_ds_to_steam(source(slot), template())
    for name, (_, offset, size) in VEHICLE_FIELDS.items():
        assert int.from_bytes(steam[offset : offset + size], "little") == values[name]
    _, returned = convert_steam_to_ds(steam, source())
    actual = selected(returned)
    for name, (offset, _, size) in VEHICLE_FIELDS.items():
        assert int.from_bytes(actual[offset : offset + size], "little") == values[name]
    slot[0x228] = 0xCF
    with pytest.raises(ValueError, match="sampled"):
        convert_ds_to_steam(source(slot), template())


@pytest.mark.parametrize(
    "changes,map_id",
    [
        ({"state": 3}, 0x1F0),
        ({"previous_state": 4}, 0x1F0),
        ({"selector": 3}, 0x1F0),
        ({"epoch.flags": 0x90}, 0x1F0),
        ({"dactyl.flags": 0x40}, 0x1F0),
        ({"unused.flags": 0x80}, 0x1F0),
        ({"unused.x": 1}, 0x1F0),
        ({"unused.y": 1}, 0x1F0),
        ({"state": 2}, 0x1F0),
        ({"epoch.flags": 0x80, "state": 2}, 0x1F0),
        ({"epoch.flags": 0x20}, 0x1F0),
        ({"epoch.flags": 0x80, "epoch.location": 0x300}, 0x1F0),
        ({"epoch.flags": 0x80, "epoch.location": 0x1F0}, 0x200),
    ],
)
def test_vehicle_transition_unused_and_location_refusals(
    changes: dict[str, int], map_id: int
) -> None:
    values = {name: 0 for name in VEHICLE_FIELDS}
    with pytest.raises(ValueError, match="Vehicle"):
        require_supported(values | changes, map_id)


@pytest.mark.parametrize(
    "offset,value",
    [
        (0x3D0, 0),
        (0x3FC, 0x4F),
        (0x1E66, 3),
        (0x1E6B, 1),
        (0xB1D, 0),
        (0xB1D, 100),
        (0xB21, 0),
        (0xB21, 100),
    ],
)
def test_prepared_ng_plus_rule_never_bypasses_the_refusal(offset: int, value: int) -> None:
    raw = bytearray(template())
    raw[0x3D0], raw[0x3FC], raw[0x1E66], raw[0xB1D], raw[0xB21] = 0x10, 0x45, 1, 1, 2
    assert initial_ng_plus_candidate(bytes(raw), 0xB0F)
    with pytest.raises(ValueError, match="first-cycle"):
        require_first_cycle(bytes(raw), ADAPTER.format_id)
    raw[offset] = value
    assert not initial_ng_plus_candidate(bytes(raw), 0xB0F)


def test_base_stat_domain_and_duplicate_inventory_refusals() -> None:
    slot = source_slot()
    slot[0x46E] = 100
    with pytest.raises(ValueError, match="base stats"):
        convert_ds_to_steam(source(slot), template())
    slot = source_slot()
    slot[0xB0C:0xB10] = slot[0xB08:0xB0C]
    with pytest.raises(ValueError, match="Ambiguous"):
        convert_ds_to_steam(source(slot), template())


@pytest.mark.parametrize("source_index,target_index", [(-1, 0), (21, 0), (0, -1), (0, 3)])
def test_direct_reverse_planner_rejects_invalid_slot_identity(
    source_index: int,
    target_index: int,
) -> None:
    from saveconv.games.chrono_trigger.planners.steam_to_ds import plan_steam_to_ds

    with pytest.raises(ValueError, match="slot index"):
        plan_steam_to_ds(
            ADAPTER.parse(template()), source_index, target_index, template=bytes(source_slot())
        )


def test_port_return_writer_requires_explicit_ownership_and_never_owns_completion_counters() -> (
    None
):
    from saveconv.core.plans.conversion_plan import PatchWrite
    from saveconv.games.chrono_trigger.steam_masks import PORT_OWNERSHIP

    raw = bytearray(template())
    raw[0x1E66] = 0x82
    write = PatchWrite("slot", "native.steam_port.extended_0", 0x1E66, 1, "u8le", "test", 4)
    with pytest.raises(ValueError, match="ownership"):
        WRITER.apply_plan(bytes(raw), plan(write))
    conversion = plan(write)
    conversion = replace(
        conversion, owned_field_groups=(*conversion.owned_field_groups, PORT_OWNERSHIP)
    )
    after = WRITER.apply_plan(bytes(raw), conversion)
    assert after[0x1E66] == 0x86
    assert after[:0x1E66] == raw[:0x1E66] and after[0x1E67:] == raw[0x1E67:]
    for field, offset in (
        ("native.clear_save_generation_count", 0xB1D),
        ("native.ending_completion_count", 0xB21),
    ):
        with pytest.raises(ValueError, match="ownership"):
            WRITER.apply_plan(bytes(raw), plan(replace(write, field=field, offset=offset)))


@pytest.mark.parametrize("power", [20, 95])
@pytest.mark.parametrize("accessory,max_hp,evade", [(0x300C, 875, 60), (0x3014, 700, 99)])
def test_extension_gear_earring_and_third_eye_effective_fields_are_coherent(
    power: int,
    accessory: int,
    max_hp: int,
    evade: int,
) -> None:
    slot = source_slot()
    start = ds.STATUS_BLOCK_OFFSET
    base = {
        "POWER": power,
        "STAMINA": 30,
        "SPEED": 12,
        "MAGIC": 10,
        "HIT": 20,
        "EVADE": 60,
        "MAGDEF": 20,
    }
    current = base | {
        "POWER": min(99, power + 15),
        "EVADE": evade,
        "ATTACK": (800 + 12 * min(99, power + 15)) // 9,
        "DEFENSE": 149,
    }
    for stat, value in base.items():
        slot[start + getattr(ds, f"CHAR_BASE_{stat}_OFFSET")] = value
    for stat, value in current.items():
        slot[start + getattr(ds, f"CHAR_CURRENT_{stat}_OFFSET")] = value
    for field, value in (
        ("BASE_MAX_HP", 700),
        ("MAX_HP", max_hp),
        ("HP", 700),
        ("WEAPON", 0x005A),
        ("ARMOR", 0x1021),
        ("HELMET", 0x2019),
        ("ACCESSORY", accessory),
    ):
        offset = start + getattr(ds, f"CHAR_{field}_OFFSET")
        slot[offset : offset + 2] = value.to_bytes(2, "little")
    _, steam = convert_ds_to_steam(source(slot), template())
    character = ADAPTER.extract_ir(ADAPTER.parse(steam)).canonical["characters"]["Crono"]
    assert character.get("max_hp") == max_hp
    assert character.get("stats", {}).get("current_evade") == evade
    assert character.get("stats", {}).get("current_power") == min(99, power + 15)
    assert character.get("stats", {}).get("current_attack") == current["ATTACK"]
    assert character.get("stats", {}).get("current_defense") == 149
    _, returned = convert_steam_to_ds(steam, source())
    assert selected(returned)[start : start + 96] == selected(source(slot))[start : start + 96]
