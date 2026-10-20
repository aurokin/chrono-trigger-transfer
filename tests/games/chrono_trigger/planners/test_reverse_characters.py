from __future__ import annotations

from dataclasses import replace

import pytest

from games.chrono_trigger.synthetic import initialize_save
from saveconv.core.policies.capability_profiles import CHRONO_TRIGGER_SNES_DEFAULT
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters.ds import (
    FILE_HEADER_MARKER_BYTES,
    MIN_FILE_SIZE,
    DsSaveAdapter,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.adapters.snes import write_snes_checksums
from saveconv.games.chrono_trigger.equipment_stats import derive
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.reverse_characters import (
    DS_ONLY_GEAR_REASON,
    ReverseCharactersPlanner,
)
from saveconv.games.chrono_trigger.writers.snes_slot_writer import SnesSlotWriter


def _source() -> ChronoTriggerIr:
    raw = bytearray(MIN_FILE_SIZE)
    initialize_save(raw, "ds-raw")
    raw[4 : 4 + len(FILE_HEADER_MARKER_BYTES)] = FILE_HEADER_MARKER_BYTES
    block = 0x28 + 0x45C
    raw[block + 0x08 : block + 0x0C] = bytes.fromhex("96 00 64 00")
    raw[block + 0x10 : block + 0x12] = bytes.fromhex("78 00")
    raw[block + 0x0C : block + 0x10] = bytes.fromhex("19 00 0B 00")
    raw[block + 0x19] = 8
    raw[block + 0x12 : block + 0x18] = bytes((10, 11, 12, 13, 14, 15))
    raw[block + 0x44 : block + 0x4A] = bytes((20, 21, 22, 23, 24, 25))
    raw[block + 0x32 : block + 0x3A] = bytes.fromhex("02 00 02 10 02 20 01 30")
    adapter = DsSaveAdapter()
    return adapter.extract_ir(adapter.parse(write_ds_slot_checksum(bytes(raw), 0)), 0)


def _plan(source: ChronoTriggerIr):
    return ReverseCharactersPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=replace(
            CHRONO_TRIGGER_SNES_DEFAULT,
            write_enabled_field_groups=frozenset(
                {
                    "characters",
                }
            ),
        ),
        policy=compatible_policy(),
    )


def test_reverse_character_writes_native_fields_and_preserves_unowned_bytes() -> None:
    plan = _plan(_source())
    template = write_snes_checksums(bytes([0xA5]) * 0x2000)
    output = SnesSlotWriter().apply_plan(template, plan)
    block = 0xA00 + 0x200

    assert output[block + 0x12] == 8
    assert output[block + 0x07 : block + 0x0B] == bytes.fromhex("0B 00 19 00")
    assert output[block + 0x0B : block + 0x11] == bytes((10, 11, 12, 13, 14, 15))
    assert output[block + 0x36 : block + 0x3C] == bytes((20, 21, 22, 23, 24, 25))
    assert output[block + 0x27 : block + 0x2B] == bytes.fromhex("7D 5C 02 95")
    assert output[block + 0x03 : block + 0x07] == bytes.fromhex("64 00 78 00")
    assert output[block + 0x3F : block + 0x41] == bytes.fromhex("96 00")
    assert output[block + 0x16 : block + 0x27] == template[block + 0x16 : block + 0x27]
    assert output[block + 0x41 : block + 0x50] == template[block + 0x41 : block + 0x50]
    assert output[:0xA00] == template[:0xA00]
    assert output[0x1400:0x1E00] == template[0x1400:0x1E00]


@pytest.mark.parametrize("weapon", [0x0056, 0x0101, 0x1001, None])
def test_unsupported_equipment_preserves_entire_character(weapon: int | None) -> None:
    source = _source()
    equipment = source.canonical["characters"]["Crono"].get("equipment")
    assert equipment is not None
    equipment["weapon"] = weapon
    plan = _plan(source)

    assert not any(write.field.startswith("canonical.characters.Crono.") for write in plan.writes)
    assert any(loss.field == "canonical.characters.Crono.equipment.weapon" for loss in plan.losses)
    assert any(
        feature.field == "canonical.characters.Crono" for feature in plan.preserved_target_features
    )
    template = write_snes_checksums(bytes([0xA5]) * 0x2000)
    output = SnesSlotWriter().apply_plan(template, plan)
    assert output[0xC00:0xC50] == template[0xC00:0xC50]


def test_per_field_confidence_overrides_confirmed_stat_group() -> None:
    source = _source()
    source.confidence["canonical.characters.Crono.current_hp"] = "provisional"
    source.confidence["canonical.characters.stats.base_power"] = "unknown"
    plan = _plan(source)
    fields = {write.field for write in plan.writes}

    assert "canonical.characters.Crono.current_hp" not in fields
    assert "canonical.characters.Crono.stats.base_power" not in fields
    assert "canonical.characters.Crono.stats.base_stamina" in fields
    assert "canonical.characters.Crono.max_mp" in fields


def test_confirmed_combat_caches_follow_shared_equipment() -> None:
    source = _source()
    stats = source.canonical["characters"]["Crono"].get("stats")
    assert stats is not None
    stats.update(
        {
            "base_magdef": 12,
            "current_magdef": 33,
            "current_attack": 44,
            "current_defense": 55,
        }
    )
    template = write_snes_checksums(bytes([0xA5]) * 0x2000)

    output = SnesSlotWriter().apply_plan(template, _plan(source))

    assert output[0xC3C:0xC3F] == bytes((33, 44, 55))
    assert output[0xC11] == 12


def test_experience_and_baseline_stats_use_native_snes_offsets() -> None:
    source = _source()
    character = source.canonical["characters"]["Crono"]
    character["exp"] = 0x123456
    character["next_level_exp"] = 0x132
    stats = character.get("stats")
    assert stats is not None
    stats.update(
        {
            "baseline_power": 11,
            "baseline_stamina": 22,
            "baseline_hit": 33,
            "baseline_evade": 44,
            "baseline_magic": 55,
            "baseline_magdef": 66,
        }
    )
    template = write_snes_checksums(bytes([0xA5]) * 0x2000)

    output = SnesSlotWriter().apply_plan(template, _plan(source))

    assert output[0xC13:0xC16] == bytes.fromhex("56 34 12")
    assert output[0xC2B:0xC2D] == bytes.fromhex("32 01")
    assert output[0xC2F:0xC36] == bytes((11, 22, 0xA5, 33, 44, 55, 66))


@pytest.mark.parametrize("exp", [-1, 10_000_000])
def test_out_of_range_experience_preserves_entire_character(exp: int) -> None:
    source = _source()
    source.canonical["characters"]["Crono"]["exp"] = exp
    plan = _plan(source)

    assert not any(write.field.startswith("canonical.characters.Crono.") for write in plan.writes)
    assert any(loss.field == "canonical.characters.Crono.exp" for loss in plan.losses)


def test_unconfirmed_experience_preserves_template_experience_fields() -> None:
    source = _source()
    source.confidence["canonical.characters.exp"] = "provisional"
    source.confidence["canonical.characters.next_level_exp"] = "unknown"
    fields = {write.field for write in _plan(source).writes}

    assert "canonical.characters.Crono.exp" not in fields
    assert "canonical.characters.Crono.next_level_exp" not in fields
    assert not any(field.startswith("canonical.characters.Crono.") for field in fields)


def test_unconfirmed_equipment_blocks_character_even_when_stats_are_confirmed() -> None:
    source = _source()
    source.confidence["canonical.characters.Crono.equipment"] = "provisional"
    plan = _plan(source)

    assert not any(write.field.startswith("canonical.characters.Crono.") for write in plan.writes)
    assert any(
        issue.field == "canonical.characters.Crono" and issue.classification == "blocked"
        for issue in plan.issues
    )


def test_reverse_character_planner_respects_disabled_profile() -> None:
    plan = ReverseCharactersPlanner().build_plan(
        source=_source(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=replace(CHRONO_TRIGGER_SNES_DEFAULT, write_enabled_field_groups=frozenset()),
        policy=compatible_policy(),
    )

    assert plan.writes == ()
    assert plan.blocked_field_groups[0].group == "characters"


def test_absent_character_and_missing_stat_confidence_preserve_template_fields() -> None:
    source = _source()
    source.canonical["characters"]["Crono"] = {}
    source.confidence.pop("canonical.characters.stats")
    source.canonical["characters"]["Marle"].pop("level", None)
    plan = _plan(source)

    assert not any(write.field.startswith("canonical.characters.Crono.") for write in plan.writes)
    assert not any(".stats." in write.field for write in plan.writes)
    assert not any(write.field == "canonical.characters.Marle.level" for write in plan.writes)
    assert not any(write.field.startswith("canonical.characters.Marle.") for write in plan.writes)
    assert any(write.field == "canonical.characters.Lucca.max_mp" for write in plan.writes)


def test_reverse_character_planner_rejects_non_ir_source() -> None:
    with pytest.raises(TypeError, match="expects ChronoTriggerIr source"):
        ReverseCharactersPlanner().build_plan(
            source=None,
            source_slot=0,
            target=None,
            target_slot=1,
            profile=CHRONO_TRIGGER_SNES_DEFAULT,
            policy=compatible_policy(),
        )


def test_blocked_character_reports_all_suppressed_source_values() -> None:
    source = _source()
    character = source.canonical["characters"]["Crono"]
    equipment = character.get("equipment")
    assert equipment is not None
    equipment["accessory"] = 0x3031  # unused DS ID

    losses = {loss.field: loss.source_value for loss in _plan(source).losses}

    assert losses["canonical.characters.Crono.equipment.weapon"] == 2
    assert losses["canonical.characters.Crono.level"] == 8
    assert losses["canonical.characters.Crono.stats.current_attack"] == 0
    assert losses["canonical.characters.Crono.current_hp"] == 100


def _with_ds_only_armor() -> ChronoTriggerIr:
    source = _source()
    character = source.canonical["characters"]["Crono"]
    equipment = character.get("equipment")
    assert equipment is not None
    equipment["armor"] = 0x1021  # DS-only: defense 83, power +10
    character["current_hp"] = 130
    return source


def test_ds_only_gear_is_unequipped_with_stats_recomputed_and_captured() -> None:
    source = _with_ds_only_armor()
    character = source.canonical["characters"]["Crono"]
    prefix = "canonical.characters.Crono."

    plan = _plan(source)

    values = {w.field.removeprefix(prefix): w.value_preview for w in plan.writes}
    inputs = {
        "level": 8,
        "base_max_hp": 120,
        **{f"stats.{k}": v for k, v in character.get("stats", {}).items() if v is not None},
        **{f"equipment.{k}": v for k, v in character.get("equipment", {}).items() if v},
        "equipment.armor": 0x1000,
    }
    expected = derive("Crono", inputs, "snes")
    assert values["equipment.armor"] == 0x5A
    assert {field: values[field] for field in expected} == expected
    assert values["current_hp"] == expected["max_hp"] == 120
    loss = next(loss for loss in plan.losses if loss.field == f"{prefix}equipment.armor")
    assert loss.reason == DS_ONLY_GEAR_REASON
    assert loss.severity == "warning"
    assert [(c.field, c.original_value, c.exported_value) for c in plan.sidecar_captures] == [
        (f"{prefix}equipment.armor", 0x1021, 0x5A)
    ]


def test_ds_only_gear_preserves_the_character_when_stats_cannot_be_recomputed() -> None:
    source = _with_ds_only_armor()
    source.confidence["canonical.characters.Crono.stats.base_power"] = "unknown"

    plan = _plan(source)

    assert not any(write.field.startswith("canonical.characters.Crono.") for write in plan.writes)
    assert plan.sidecar_captures == ()
    assert any(
        feature.field == "canonical.characters.Crono" for feature in plan.preserved_target_features
    )
