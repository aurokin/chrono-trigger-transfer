from __future__ import annotations

from typing import cast

import pytest

from games.chrono_trigger.synthetic import initialize_save
from saveconv.core.policies.capability_profiles import CHRONO_TRIGGER_DS_DEFAULT
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters.snes import SnesSaveAdapter, write_snes_checksums
from saveconv.games.chrono_trigger.ir import CharacterCanonicalDict, ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.characters import CharactersPlanner


def _source() -> ChronoTriggerIr:
    raw = bytearray(0x2000)
    initialize_save(raw, "snes-raw")
    raw[0x212] = 8
    raw[0x213:0x216] = bytes.fromhex("56 34 12")
    raw[0x22B:0x22D] = bytes.fromhex("32 01")
    raw[0x20B] = 12
    raw[0x227:0x22B] = bytes.fromhex("7D 5C 02 95")
    adapter = SnesSaveAdapter()
    return adapter.extract_ir(adapter.parse(write_snes_checksums(bytes(raw))), 0)


def _plan(source: ChronoTriggerIr):
    return CharactersPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_DEFAULT,
        policy=compatible_policy(),
    )


@pytest.mark.parametrize("field", ["current_hp", "stats.base_power"])
def test_forward_honors_specific_unconfirmed_field(field: str) -> None:
    source = _source()
    source.confidence[f"canonical.characters.Crono.{field}"] = "unknown"

    plan = _plan(source)
    fields = {write.field for write in plan.writes}

    assert f"canonical.characters.Crono.{field}" not in fields
    assert "canonical.characters.Crono.equipment.weapon" in fields
    assert any(
        feature.field == f"canonical.characters.Crono.{field}"
        for feature in plan.preserved_target_features
    )


@pytest.mark.parametrize("weapon", [None, 0x1B, 0x7D, 0xBD])
def test_invalid_loadout_preserves_stats_and_reports_shared_equipment(weapon: int | None) -> None:
    source = _source()
    equipment = source.canonical["characters"]["Crono"].get("equipment")
    assert equipment is not None
    equipment["weapon"] = weapon

    plan = _plan(source)

    assert not any(write.field.startswith("canonical.characters.Crono.") for write in plan.writes)
    losses = {loss.field: loss.source_value for loss in plan.losses}
    assert losses["canonical.characters.Crono.equipment.armor"] == 0x5C
    assert losses["canonical.characters.Crono.level"] == 8


def test_unconfirmed_loadout_preserves_entire_character() -> None:
    source = _source()
    source.confidence["canonical.characters.Crono.equipment.armor"] = "provisional"
    assert not any(
        write.field.startswith("canonical.characters.Crono.") for write in _plan(source).writes
    )


def test_confirmed_empty_equipment_is_transferred_as_zero() -> None:
    source = _source()
    equipment = source.canonical["characters"]["Crono"].get("equipment")
    assert equipment is not None
    equipment["accessory"] = 0
    writes = {write.field: write for write in _plan(source).writes}
    assert writes["canonical.characters.Crono.equipment.accessory"].value_preview == 0
    assert writes["canonical.characters.Crono.exp"].value_preview == 0x123456


def test_absent_experience_preserves_entire_characters() -> None:
    source = _source()
    for value in source.canonical["characters"].values():
        character = cast(CharacterCanonicalDict, value)
        character.pop("exp", None)
        character.pop("next_level_exp", None)
    fields = {write.field for write in _plan(source).writes}
    assert not any(field.endswith((".exp", ".next_level_exp")) for field in fields)
    assert fields == set()


@pytest.mark.parametrize("reverse", [False, True])
def test_unsafe_loadout_preserves_coupled_global_tech_state(reverse: bool) -> None:
    from saveconv.core.policies.capability_profiles import CHRONO_TRIGGER_SNES_DEFAULT
    from saveconv.games.chrono_trigger.adapters.ds import (
        FILE_HEADER_MARKER_BYTES,
        MIN_FILE_SIZE,
        DsSaveAdapter,
        write_ds_slot_checksum,
    )
    from saveconv.games.chrono_trigger.planners.reverse_characters import ReverseCharactersPlanner

    raw = bytearray(MIN_FILE_SIZE)
    initialize_save(raw, "ds-raw")
    raw[4 : 4 + len(FILE_HEADER_MARKER_BYTES)] = FILE_HEADER_MARKER_BYTES
    adapter = DsSaveAdapter()
    ds = adapter.extract_ir(adapter.parse(write_ds_slot_checksum(bytes(raw), 0)), 0)
    snes = _source()
    source, target = (ds, snes) if reverse else (snes, ds)
    equipment = source.canonical["characters"]["Crono"].get("equipment")
    assert equipment is not None
    equipment["weapon"] = 0x2002 if reverse else 0x7D
    planner = ReverseCharactersPlanner() if reverse else CharactersPlanner()
    plan = planner.build_plan(
        source=source,
        source_slot=0,
        target=target,
        target_slot=0,
        profile=CHRONO_TRIGGER_SNES_DEFAULT if reverse else CHRONO_TRIGGER_DS_DEFAULT,
        policy=compatible_policy(),
    )

    assert not any(write.field.startswith("canonical.techs.") for write in plan.writes)
    assert not any(write.field.endswith((".total_tp", ".next_tech_tp")) for write in plan.writes)
    assert any(
        issue.field == "canonical.techs" and "loadout cannot transfer" in issue.message
        for issue in plan.issues
    )


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("field", ["level", "exp", "next_level_exp"])
@pytest.mark.parametrize("missing", [False, True])
def test_incomplete_progression_preserves_whole_character(
    reverse: bool,
    field: str,
    missing: bool,
) -> None:
    from saveconv.core.policies.capability_profiles import CHRONO_TRIGGER_SNES_DEFAULT
    from saveconv.games.chrono_trigger.adapters.ds import (
        FILE_HEADER_MARKER_BYTES,
        MIN_FILE_SIZE,
        DsSaveAdapter,
        write_ds_slot_checksum,
    )
    from saveconv.games.chrono_trigger.planners.reverse_characters import ReverseCharactersPlanner

    source = _source()
    if reverse:
        raw = bytearray(MIN_FILE_SIZE)
        initialize_save(raw, "ds-raw")
        raw[4 : 4 + len(FILE_HEADER_MARKER_BYTES)] = FILE_HEADER_MARKER_BYTES
        adapter = DsSaveAdapter()
        source = adapter.extract_ir(adapter.parse(write_ds_slot_checksum(bytes(raw), 0)), 0)
    if missing:
        del cast(dict[str, object], source.canonical["characters"]["Crono"])[field]
    else:
        source.confidence[f"canonical.characters.Crono.{field}"] = "provisional"
    planner = ReverseCharactersPlanner() if reverse else CharactersPlanner()

    plan = planner.build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=0,
        profile=CHRONO_TRIGGER_SNES_DEFAULT if reverse else CHRONO_TRIGGER_DS_DEFAULT,
        policy=compatible_policy(),
    )

    assert not any(write.field.startswith("canonical.characters.Crono.") for write in plan.writes)
    assert any(write.field == "canonical.characters.Marle.level" for write in plan.writes)
    assert any(loss.field == "canonical.characters.Crono.stats.base_power" for loss in plan.losses)
    assert any(
        issue.field == "canonical.characters.Crono" and "growth stats coherent" in issue.message
        for issue in plan.issues
    )
