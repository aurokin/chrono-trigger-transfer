"""Converted character records hold the source's state and obey the native rules (M9, T1).

Both ROMs apply identical tables and rules to character state (``data/character_rules.json``):
EXP and level-up, stat growth, techs and shared equipment data. So a converted character
behaves as it would natively when (1) every true-state field equals the source's, and (2) the
fields the game recomputes obey the target platform's formulas. Every corpus save converts
onto the earliest native template of the other platform; the default profiles admit every
save kind and share the campaign profiles' character planners. Each rule is first checked on
the native source, so a rule that native saves break cannot pass by accident.
"""

from __future__ import annotations

import json
import os
from dataclasses import replace
from pathlib import Path
from typing import Literal, cast

import pytest

from saveconv.core.errors import SaveconvError
from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.corpus import CorpusSave, load_corpus
from saveconv.games.chrono_trigger.crosswalk import EMPTY_EQUIPMENT, snes_slot_equipment_to_ds
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirection,
    get_write_target_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesToDsDirection,
    get_target_profile,
)
from saveconv.games.chrono_trigger.equipment_stats import (
    DERIVED_FIELDS,
    GEAR_ORDER,
    INPUT_FIELDS,
    STATS,
    derive,
)
from saveconv.games.chrono_trigger.inventory_state import ds_exclusive
from saveconv.games.chrono_trigger.ir import (
    CharacterCanonicalDict,
    ChronoTriggerIr,
    TechsCanonicalDict,
)
from saveconv.games.chrono_trigger.story_state import extract_story_record

type Platform = Literal["snes", "ds"]

_REPO = Path(__file__).resolve().parents[3]
_LOCAL_DATA = Path(os.environ.get("SAVECONV_LOCAL_DATA", _REPO / "local-data"))
_CORPUS = load_corpus(_REPO / "data/sample_corpus.json")
_EARLIEST = next(point for point in _CORPUS.points if point.world_pair)
_RULES = json.loads((_REPO / "data/character_rules.json").read_text(encoding="utf-8"))
_XP: list[int] = _RULES["xp_to_next_by_level"]
_ALL_SINGLES = 0x10
_TECH_FIELDS = frozenset({"total_tp", "next_tech_tp", "tech_flags"})
# Unusual native data, tolerated independently by the menu and learning readers:
# Ayla with eight techs and an empty mask; Frog with two techs and a full mask.
_UNUSUAL = frozenset({"enhasa_finalbattle_s1", "gamefaqs18311_s1"})
# True state the game reads and never recomputes; equipment compares as DS IDs.
_STATE = (
    "level",
    "exp",
    "next_level_exp",
    "total_tp",
    "next_tech_tp",
    "tech_flags",
    "base_max_hp",
    "current_hp",
    "max_mp",
    "current_mp",
    *(f"stats.base_{stat}" for stat in STATS),
    *(f"stats.baseline_{stat}" for stat in STATS if stat != "speed"),
    *(f"equipment.{slot}" for slot in GEAR_ORDER),
)
_SOURCES: list[tuple[str, CorpusSave]] = [
    *(
        (f"{point.id}:{side.platform}", side)
        for point in _CORPUS.points
        for side in (point.snes, point.ds)
    ),
    *((name, save) for name, _, save in _CORPUS.unpaired),
]


def _file(save: CorpusSave) -> bytes:
    raw = save.file(_LOCAL_DATA)
    if raw is None:
        pytest.skip(f"local data absent: {save.path}")
    return raw


def _ir(raw: bytes, platform: Platform, slot: int) -> ChronoTriggerIr:
    if platform == "snes":
        adapter = snes.SnesSaveAdapter()
        return adapter.extract_ir(adapter.parse(raw), slot)
    ds_adapter = ds.DsSaveAdapter()
    return ds_adapter.extract_ir(ds_adapter.parse(raw), slot)


def _all_slots(raw: bytes, slot: int) -> bytes:
    """The SNES writer needs every slot checksum-valid: copy ``slot`` into all three."""

    data = snes.extract_slots(raw)[slot].data
    filled = bytearray(raw)
    for index in range(snes.SLOT_COUNT):
        filled[index * snes.SLOT_SIZE : (index + 1) * snes.SLOT_SIZE] = data
    return snes.write_snes_checksums(bytes(filled))


def _execute(source: CorpusSave, raw: bytes, profile: str) -> tuple[bytes, ConversionPlan]:
    if source.platform == "snes-raw":
        template = _EARLIEST.ds
        execution = SnesToDsDirection().execute_conversion(
            source_bytes=raw,
            source_slot=source.slot - 1,
            target_bytes=_file(template),
            target_slot=template.slot - 1,
            profile=get_target_profile(f"chrono_trigger.ds.{profile}"),
            policy=compatible_policy(),
            output_wrapper="raw",
            input_wrapper_hint="ds-raw",
        )
        assert execution.output_bytes is not None
        return execution.output_bytes, execution.plan
    template = _EARLIEST.snes
    target_profile = get_write_target_profile(f"chrono_trigger.snes.{profile}")
    if profile == "default":
        target_profile = replace(
            target_profile,
            write_enabled_field_groups=target_profile.write_enabled_field_groups - {"inventory"},
        )
    reverse = DsToSnesDirection().execute_conversion(
        source_bytes=raw,
        source_slot=source.slot - 1,
        target_bytes=_all_slots(_file(template), template.slot - 1),
        target_slot=template.slot - 1,
        profile=target_profile,
        policy=compatible_policy(),
    )
    assert reverse.output_bytes is not None
    return reverse.output_bytes, reverse.plan


def _convert(source: CorpusSave, raw: bytes) -> tuple[ChronoTriggerIr, int, bool]:
    """The converted slot under the campaign profile, or the default profile for saves the
    campaign does not admit (inventory excluded to isolate character invariants
    in malformed community bags); its joined mask; and whether the tech unit transferred."""

    try:
        output, plan = _execute(source, raw, "campaign")
    except SaveconvError:
        output, plan = _execute(source, raw, "default")
    kept = plan.preserved_target_features
    techs_kept = any(feature.field == "canonical.techs" for feature in kept)
    platform: Platform = "ds" if source.platform == "snes-raw" else "snes"
    template = _EARLIEST.ds if platform == "ds" else _EARLIEST.snes
    slot = template.slot - 1
    joined = extract_story_record(template.slot_bytes(output), template.platform).joined
    return _ir(output, platform, slot), joined, not techs_kept


def _fields(character: CharacterCanonicalDict) -> dict[str, int | None]:
    values: dict[str, int | None] = {
        field: cast(dict[str, int | None], character).get(field)
        for field in (
            "level",
            "exp",
            "next_level_exp",
            "total_tp",
            "next_tech_tp",
            "tech_flags",
            "base_max_hp",
            "max_hp",
            "current_hp",
            "max_mp",
            "current_mp",
        )
    }
    values.update({f"stats.{k}": v for k, v in character.get("stats", {}).items()})
    values.update({f"equipment.{k}": v for k, v in character.get("equipment", {}).items()})
    return values


def _known(ir: ChronoTriggerIr, name: str, platform: Platform) -> dict[str, int] | None:
    """A character's fields with gear as DS IDs, or None when a rule input is missing."""

    values = _fields(cast(CharacterCanonicalDict, ir.canonical["characters"][name]))
    if any(values.get(field) is None for field in (*_STATE, *INPUT_FIELDS, *DERIVED_FIELDS)):
        return None
    known = {field: value for field, value in values.items() if value is not None}
    if platform == "snes":
        for slot in GEAR_ORDER:
            mapped = snes_slot_equipment_to_ds(slot, known[f"equipment.{slot}"])
            assert mapped is not None
            known[f"equipment.{slot}"] = mapped
    return known


def _next_exp_limit(name: str, level: int) -> int:
    """EXP to the next level is at most the table value, or the join record's value until
    the character's first level-up (Magus joins at 37 with 9200 to go)."""

    joining = _RULES["join_records"]["characters"][name]
    if level == joining["level"]:
        return max(_XP[level], joining["next_level_exp"])
    return _XP[level]


def _tech_violations(
    name: str, index: int, known: dict[str, int], techs: TechsCanonicalDict
) -> list[str]:
    count, mask = techs["counts"][index], techs["single_masks"][index]
    found: list[str] = []
    if mask != (0xFF00 >> count) & 0xFF:
        found.append(f"{name} tech mask {mask:02X} is not the top {count} bits")
    if known["tech_flags"] & _ALL_SINGLES and count != 8:
        found.append(f"{name} all-singles flag set with {count} techs")
    if count < 8:
        singles = _RULES["single_techs"][name]
        gated = singles["magic_gated"][count] and not techs["magic_access_mask"] >> index & 1
        remaining = known["next_tech_tp"]
        if gated and remaining != 0:
            found.append(f"{name} next TP {remaining} while magic-gated")
        if not gated and not 0 < remaining <= singles["tp_per_tech"][count]:
            found.append(f"{name} next TP {remaining} outside 1..{singles['tp_per_tech'][count]}")
    return found


def _violations(ir: ChronoTriggerIr, platform: Platform, joined: int) -> list[str]:
    """Rule breaks in every joined character record that holds the rules' inputs."""

    techs = ir.canonical.get("techs")
    assert techs is not None
    found: list[str] = []
    checked = 0
    for index, name in enumerate(CHARACTER_NAMES):
        known = _known(ir, name, platform)
        # An unjoined character's record is the join template until the party gains them;
        # the joined mask holds character 0 in bit 7.
        if known is None or not joined >> (7 - index) & 1:
            continue
        derived = derive(name, known, platform)
        found.extend(
            f"{name} {field} {known[field]} != {value}"
            for field, value in derived.items()
            if known[field] != value
        )
        if known["current_hp"] > known["max_hp"]:
            found.append(f"{name} HP {known['current_hp']} > {known['max_hp']}")
        if known["current_mp"] > known["max_mp"]:
            found.append(f"{name} MP {known['current_mp']} > {known['max_mp']}")
        level, remaining = known["level"], known["next_level_exp"]
        limit = _next_exp_limit(name, level)
        if (level < 99 and not 0 < remaining <= limit) or (level == 99 and remaining):
            found.append(f"{name} next EXP {remaining} at level {level}")
        found.extend(_tech_violations(name, index, known, techs))
        checked += 1
    assert checked, "no character record held the rules' inputs"
    return found


def _state(ir: ChronoTriggerIr, platform: Platform, *, techs: bool) -> dict[str, object]:
    """True state by character; with ``techs``, also the tech unit and the TP fields."""

    tech_block = ir.canonical.get("techs")
    assert tech_block is not None
    state: dict[str, object] = {}
    if techs:
        state |= {
            "counts": tech_block["counts"],
            "single_masks": tech_block["single_masks"],
            "magic_access": tech_block["magic_access_mask"] & 0x7F,
        }
    fields = [field for field in _STATE if techs or field not in _TECH_FIELDS]
    for name in CHARACTER_NAMES:
        known = _known(ir, name, platform)
        if known is None:
            continue
        # SNES cannot hold DS-only gear: the converter unequips it (restored on return).
        for slot in GEAR_ORDER:
            if ds_exclusive(known[f"equipment.{slot}"], slot):
                known[f"equipment.{slot}"] = EMPTY_EQUIPMENT[slot][1]
        state[name] = {field: known[field] for field in fields}
    return state


@pytest.mark.parametrize(("name", "source"), _SOURCES, ids=[name for name, _ in _SOURCES])
def test_converted_characters_hold_the_source_state_and_obey_the_native_rules(
    name: str, source: CorpusSave
) -> None:
    raw = _file(source)
    platform: Platform = "snes" if source.platform == "snes-raw" else "ds"
    native = _ir(raw, platform, source.slot - 1)
    native_joined = extract_story_record(source.slot_bytes(raw), source.platform).joined
    target: Platform = "ds" if platform == "snes" else "snes"

    converted, joined, techs = _convert(source, raw)

    if name not in _UNUSUAL:
        assert _violations(native, platform, native_joined) == []
        assert _violations(converted, target, joined) == []
    assert _state(converted, target, techs=techs) == _state(native, platform, techs=techs)
