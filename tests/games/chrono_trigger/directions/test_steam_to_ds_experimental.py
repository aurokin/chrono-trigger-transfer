"""Reverse field ownership, coupled validation and generated exact-return sidecars."""

import json
from dataclasses import replace
from pathlib import Path
from typing import cast

import jsonschema
import pytest

from games.chrono_trigger.directions.test_ds_to_steam_experimental import (
    source,
    source_slot,
    template,
)
from saveconv.core.sidecars.document import SidecarError, parse_sidecar_document
from saveconv.games.chrono_trigger.adapters import ds
from saveconv.games.chrono_trigger.adapters.steam import SteamPayloadAdapter
from saveconv.games.chrono_trigger.directions.ds_to_steam_experimental import convert_ds_to_steam
from saveconv.games.chrono_trigger.directions.steam_to_ds_experimental import convert_steam_to_ds
from saveconv.games.chrono_trigger.equipment_stats import derive
from saveconv.games.chrono_trigger.ir import CharacterCanonicalDict
from saveconv.games.chrono_trigger.steam_sidecar import capture_exact_return, restore_exact_return


def varied_source() -> bytes:
    slot = source_slot()
    slot[ds.SAVE_COUNT_OFFSET] = 69
    slot[0x20B4] = 0x49  # DS music history has no established Steam write home.
    for i, name in enumerate(ds.CHARACTER_NAMES):
        start = ds.STATUS_BLOCK_OFFSET + i * ds.STATUS_BLOCK_SIZE
        for stat in ("POWER", "STAMINA", "SPEED", "MAGIC", "HIT", "EVADE", "MAGDEF"):
            slot[start + getattr(ds, f"CHAR_BASE_{stat}_OFFSET")] = i + 4
        slot[start + ds.CHAR_EXP_OFFSET : start + ds.CHAR_EXP_OFFSET + 4] = (1234 + i).to_bytes(
            4, "little"
        )
        slot[start + ds.CHAR_TOTAL_TP_OFFSET : start + ds.CHAR_TOTAL_TP_OFFSET + 4] = (
            4321 + i
        ).to_bytes(4, "little")
        character = cast(
            CharacterCanonicalDict,
            (
                ds.DsSaveAdapter()
                .extract_ir(ds.DsSaveAdapter().parse(source(slot)), 0)
                .canonical["characters"][name]
            ),
        )
        values = {key: value for key, value in character.items() if isinstance(value, int)}
        for group in ("stats", "equipment"):
            values.update(
                (f"{group}.{key}", value)
                for key, value in character.get(group, {}).items()
                if value is not None
            )
        for field, value in derive(name, values, "ds").items():
            if field == "max_hp":
                offset, width = ds.CHAR_MAX_HP_OFFSET, 2
            else:
                offset, width = (
                    getattr(ds, "CHAR_" + field.removeprefix("stats.").upper() + "_OFFSET"),
                    1,
                )
            slot[start + offset : start + offset + width] = value.to_bytes(width, "little")
    return source(slot)


def test_reverse_all_character_fields_and_only_selected_slot() -> None:
    original = varied_source()
    _, steam = convert_ds_to_steam(original, template())
    raw = bytearray(original)
    raw[ds.ds_abs(2, 0) : ds.ds_abs(2, 0) + ds.SLOT_SIZE] = source_slot()
    raw = ds.write_ds_slot_checksum(bytes(raw), 2)
    plan, result = convert_steam_to_ds(steam, raw, 20, 2)
    adapter = ds.DsSaveAdapter()
    actual = adapter.extract_ir(adapter.parse(result), 2)
    expected = adapter.extract_ir(adapter.parse(original), 0)
    assert actual.canonical["characters"] == expected.canonical["characters"]
    for key in ("names", "party", "inventory", "techs"):
        assert actual.canonical.get(key) == expected.canonical.get(key)
    assert actual.canonical["resources"]["gold"] == 419
    assert result[: ds.ds_abs(2, 0)] == raw[: ds.ds_abs(2, 0)]
    assert result[ds.ds_abs(2, 0) + ds.SLOT_SIZE :] == raw[ds.ds_abs(2, 0) + ds.SLOT_SIZE :]
    owned = {i for w in plan.writes for i in range(w.offset, w.offset + w.length)} | set(range(4))
    before = adapter.parse(raw).slots[2].data
    after = adapter.parse(result).slots[2].data
    assert all(a == b for i, (a, b) in enumerate(zip(before, after, strict=True)) if i not in owned)
    assert after[0x21E8:0x21EC] == after[0xD4C:0xD50]


def test_magus_native_default_difference_is_carried_in_both_directions() -> None:
    slot = source_slot()
    start = ds.STATUS_BLOCK_OFFSET + 6 * ds.STATUS_BLOCK_SIZE
    slot[start + ds.CHAR_LEVEL_OFFSET] = 37
    slot[start + ds.CHAR_EXP_OFFSET : start + ds.CHAR_EXP_OFFSET + 4] = (97780).to_bytes(
        4, "little"
    )
    slot[start + ds.CHAR_NEXT_LEVEL_EXP_OFFSET : start + ds.CHAR_NEXT_LEVEL_EXP_OFFSET + 2] = (
        9200
    ).to_bytes(2, "little")
    original = source(slot)
    _, steam = convert_ds_to_steam(original, template())
    assert (
        SteamPayloadAdapter()
        .extract_ir(SteamPayloadAdapter().parse(steam))
        .canonical["characters"]["Magus"]
        .get("next_level_exp")
        == 9200
    )
    native_steam = bytearray(steam)
    native_steam[0x674:0x676] = (7940).to_bytes(2, "little")
    _, result = convert_steam_to_ds(bytes(native_steam), original)
    character = (
        ds.DsSaveAdapter()
        .extract_ir(ds.DsSaveAdapter().parse(result), 0)
        .canonical["characters"]["Magus"]
    )
    assert (character.get("level"), character.get("exp"), character.get("next_level_exp")) == (
        37,
        97780,
        7940,
    )
    _, returned = convert_ds_to_steam(result, steam)
    assert returned == native_steam


@pytest.mark.parametrize("source_index,target_index", [(-1, 0), (21, 0), (0, -1), (0, 3)])
def test_reverse_refuses_invalid_slot_identity(source_index: int, target_index: int) -> None:
    _, steam = convert_ds_to_steam(source(), template())
    with pytest.raises(ValueError, match="slot index"):
        convert_steam_to_ds(steam, source(), source_index, target_index)


@pytest.mark.parametrize(
    "offset,value,message",
    [
        (0x201, 0x22, "first-cycle"),
        (0x3D0, 0x10, "cycle marker"),
        (0x1E24, 0x80, "Vehicle"),
        (0x436, 255, "HP/MP"),
        (0xB0F, 2, "party"),
        (0xAA9, 8, "Tech counts"),
        (0x9A1, 0x2A, "inventory/equipment"),
    ],
)
def test_reverse_refuses_unsupported_steam_state(offset: int, value: int, message: str) -> None:
    _, converted = convert_ds_to_steam(source(), template())
    steam = bytearray(converted)
    steam[offset] = value
    with pytest.raises(ValueError, match=message):
        convert_steam_to_ds(bytes(steam), source())


@pytest.mark.parametrize(
    "offset,raw,message",
    [
        (0x228, b"\x22", "sampled campaign state"),
        (0x428, b"\x9b\x02", "Arena location"),
        (0x428, b"\x18\x00", "save kind"),
        (0x204C, b"\x01", "Vehicle transition"),
    ],
)
def test_reverse_checks_original_ds_template_before_overwriting_shared_state(
    offset: int, raw: bytes, message: str
) -> None:
    _, steam = convert_ds_to_steam(source(), template())
    target = source_slot()
    target[offset : offset + len(raw)] = raw
    with pytest.raises(ValueError, match=message):
        convert_steam_to_ds(steam, source(target))


@pytest.mark.parametrize(
    "counter", [0x27, 0x2D, 0x2E, 0x33, 0x34, 0x37, 0x3C, 0x4C, 0x4D, 0x4E, 0x5D, 0x6C]
)
def test_sampled_midgame_first_cycle_roundtrip(counter: int) -> None:
    slot = source_slot()
    slot[0x228] = counter
    _, steam = convert_ds_to_steam(source(slot), template())
    _, out = convert_steam_to_ds(steam, source())
    assert ds.DsSaveAdapter().parse(out).slots[0].data[0x228] == counter


@pytest.mark.parametrize(
    "event,mask",
    [
        (0x58, 0x20),
        (0x190, 0x10),
        (0x190, 0x20),
        (0x190, 0x40),
        (0x191, 0x01),
        (0x191, 0x02),
        (0x191, 0x04),
        (0x191, 0x08),
        (0x199, 0x02),
        (0x199, 0x08),
    ],
)
@pytest.mark.parametrize("is_set", [False, True])
def test_prison_and_console_history_uses_each_source_without_normalizing(
    event: int, mask: int, is_set: bool
) -> None:
    slot = source_slot()
    slot[0x228] = 0x2E
    ds_value = (0xA5 & ~mask) | (mask if is_set else 0)
    slot[0x228 + event] = ds_value
    original = source(slot)
    target = bytearray(template())
    target[0x201] = 0x3C
    target[0x201 + event] = ds_value ^ 0xFF
    _, steam = convert_ds_to_steam(original, bytes(target))
    assert steam[0x201 + event] == ds_value

    played = bytearray(steam)
    steam_value = (0x5A & ~mask) | (0 if is_set else mask)
    played[0x201 + event] = steam_value
    _, output = convert_steam_to_ds(bytes(played), original)
    assert ds.DsSaveAdapter().parse(output).slots[0].data[0x228 + event] == steam_value


@pytest.mark.parametrize("counter", [0x22, 0x28, 0x35, 0x4F, 0x5C, 0xD7])
def test_script_evidence_does_not_enable_unsampled_counters(counter: int) -> None:
    slot = source_slot()
    slot[0x228] = counter
    with pytest.raises(ValueError, match="sampled campaign state"):
        convert_ds_to_steam(source(slot), template())
    _, steam = convert_ds_to_steam(source(), template())
    unsupported = bytearray(steam)
    unsupported[0x201] = counter
    with pytest.raises(ValueError, match="sampled campaign state"):
        convert_steam_to_ds(bytes(unsupported), source())


def test_new_field_checkpoint_keeps_latch_and_checks_locals_in_both_directions() -> None:
    slot = source_slot()
    slot[0x228] = 0x4C
    slot[0x428:0x42A] = b"\x18\x00"
    slot[0x3F7] = 0x80
    slot[0x2129] = 0x80
    with pytest.raises(ValueError, match="locals differ"):
        convert_ds_to_steam(source(slot), template())
    target = bytearray(template())
    target[1:0x201] = slot[0x28:0x228]
    _, steam = convert_ds_to_steam(source(slot), bytes(target))
    assert steam[0x1E66] == 0x80
    mismatched = source_slot()
    mismatched[0x28] = slot[0x28] ^ 1
    with pytest.raises(ValueError, match="locals differ"):
        convert_steam_to_ds(steam, source(mismatched))
    mismatched[0x28] = slot[0x28]
    _, output = convert_steam_to_ds(steam, source(mismatched))
    assert ds.DsSaveAdapter().parse(output).slots[0].data[0x2129] == 0x80


@pytest.mark.parametrize("origin", ["ds", "steam"])
def test_sidecar_exact_return_restores_unrepresented_bytes(origin: str) -> None:
    original = varied_source()
    forward, steam = convert_ds_to_steam(original, template(), 0, 5)
    if origin == "ds":
        plan = forward
        original_slot = ds.DsSaveAdapter().parse(original).slots[0].data
        exported_slot = steam
        target = ds.DsSaveAdapter().parse(source()).slots[0].data
    else:
        # Resource upper bytes and independent repeated names have no DS home.
        original_slot = bytearray(steam)
        original_slot[0xB1D] = 17
        repeated = next(
            f
            for f in SteamPayloadAdapter().parse(steam).fields
            if f.path == "native.repeated_names.Crono"
        )
        original_slot[repeated.offset : repeated.offset + 5] = b"Other"
        original_slot = bytes(original_slot)
        plan, exported = convert_steam_to_ds(original_slot, source(), 5, 0)
        exported_slot = ds.DsSaveAdapter().parse(exported).slots[0].data
        target = template()
    sidecar = capture_exact_return(plan, original_slot, exported_slot)
    document = sidecar.to_dict()
    schema = Path(__file__).resolve().parents[4] / "schemas/conversion-sidecar.schema.json"
    jsonschema.validate(document, json.loads(schema.read_text()))
    loaded = parse_sidecar_document(json.loads(json.dumps(document)))
    restore, result = restore_exact_return(
        loaded,
        exported_slot,
        target,
        source_slot=plan.meta.target_slot or 0,
        target_slot=plan.meta.source_slot or 0,
    )
    assert result == original_slot
    assert all(w.planner == "steam_exact_return_experimental" for w in restore.writes)
    changed = bytearray(exported_slot)
    changed[-1] ^= 1
    with pytest.raises(SidecarError, match="played/resaved"):
        restore_exact_return(
            loaded,
            bytes(changed),
            target,
            source_slot=plan.meta.target_slot or 0,
            target_slot=plan.meta.source_slot or 0,
        )


def test_sidecar_binding_and_malformed_snapshots() -> None:
    plan, steam = convert_ds_to_steam(source(), template())
    original = ds.DsSaveAdapter().parse(source()).slots[0].data
    sidecar = capture_exact_return(plan, original, steam)
    for source_index, target_index in ((1, 0), (0, 1)):
        with pytest.raises(SidecarError, match="different"):
            restore_exact_return(
                sidecar, steam, original, source_slot=source_index, target_slot=target_index
            )
    for entries, message in (
        ((), "entries"),
        ((replace(sidecar.entries[0], field="unknown"),), "entries"),
        ((replace(sidecar.entries[0], original_value=1),), "hex text"),
        ((replace(sidecar.entries[0], original_value="zz"),), "hex text"),
        ((replace(sidecar.entries[0], original_value=bytes(ds.SLOT_SIZE).hex()),), "empty/unused"),
    ):
        with pytest.raises((SidecarError, ds.DsAdapterError), match=message):
            restore_exact_return(
                replace(sidecar, entries=entries), steam, original, source_slot=0, target_slot=0
            )
    with pytest.raises(SidecarError, match="conversion"):
        restore_exact_return(
            replace(sidecar, export=replace(sidecar.export, game="other")),
            steam,
            original,
            source_slot=0,
            target_slot=0,
        )
    for meta in (
        replace(plan.meta, target_profile="unknown"),
        replace(plan.meta, source_slot=None),
        replace(plan.meta, source_slot=3),
        replace(plan.meta, target_slot=21),
        replace(plan.meta, game="other"),
    ):
        with pytest.raises(SidecarError):
            capture_exact_return(replace(plan, meta=meta), original, steam)
    broken = bytearray(original)
    broken[0xD48] ^= 1
    with pytest.raises(SidecarError, match="checksum"):
        capture_exact_return(plan, bytes(broken), steam)
    with pytest.raises(SidecarError, match="length or checksum"):
        capture_exact_return(plan, original + b"\0", steam)


def test_steam_exact_return_refuses_different_dynamic_name_layout() -> None:
    _, steam = convert_ds_to_steam(source(), template())
    plan, out = convert_steam_to_ds(steam, source())
    exported = ds.DsSaveAdapter().parse(out).slots[0].data
    sidecar = capture_exact_return(plan, steam, exported)
    with pytest.raises(SidecarError, match="layout length"):
        restore_exact_return(sidecar, exported, template("Renamed"), source_slot=0, target_slot=0)


@pytest.mark.parametrize("name", ["", "Renamed", "時の翼あ", "Bad\x00x"])
def test_reverse_refuses_unproved_steam_names(name: str) -> None:
    from games.chrono_trigger.adapters.test_steam import generated_payload

    with pytest.raises(ValueError, match=r"printable ASCII|embedded NUL"):
        convert_steam_to_ds(generated_payload(name), source())
