"""Converted character records obey the rules native records obey (M9, tier T1).

Every corpus save converts onto the earliest native template of the other platform. The
default profiles admit every save kind and share the campaign profiles' character planners.
Each character record in the output must satisfy the same rules as the native records of
that platform: the menu-derived stats equal the game's formula for the equipped gear, and
current HP and MP stay within their maximums. Each rule is first checked on the native
source, so a rule that native saves break cannot pass by accident.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal, cast

import pytest

from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.corpus import CorpusSave, load_corpus
from saveconv.games.chrono_trigger.crosswalk import snes_slot_equipment_to_ds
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
    derive,
)
from saveconv.games.chrono_trigger.ir import CharacterCanonicalDict, ChronoTriggerIr

type Platform = Literal["snes", "ds"]

_REPO = Path(__file__).resolve().parents[3]
_LOCAL_DATA = Path(os.environ.get("SAVECONV_LOCAL_DATA", _REPO / "local-data"))
_CORPUS = load_corpus(_REPO / "data/sample_corpus.json")
_EARLIEST = next(point for point in _CORPUS.points if point.world_pair)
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


def _convert(source: CorpusSave, raw: bytes) -> ChronoTriggerIr:
    if source.platform == "snes-raw":
        template = _EARLIEST.ds
        execution = SnesToDsDirection().execute_conversion(
            source_bytes=raw,
            source_slot=source.slot - 1,
            target_bytes=_file(template),
            target_slot=template.slot - 1,
            profile=get_target_profile("chrono_trigger.ds.default"),
            policy=compatible_policy(),
            output_wrapper="raw",
            input_wrapper_hint="ds-raw",
        )
    else:
        template = _EARLIEST.snes
        execution = DsToSnesDirection().execute_conversion(
            source_bytes=raw,
            source_slot=source.slot - 1,
            target_bytes=_all_slots(_file(template), template.slot - 1),
            target_slot=template.slot - 1,
            profile=get_write_target_profile("chrono_trigger.snes.default"),
            policy=compatible_policy(),
        )
    assert [i.message for i in execution.plan.issues if i.severity == "error"] == []
    assert execution.output_bytes is not None
    platform: Platform = "ds" if source.platform == "snes-raw" else "snes"
    return _ir(execution.output_bytes, platform, template.slot - 1)


def _fields(character: CharacterCanonicalDict) -> dict[str, int | None]:
    values: dict[str, int | None] = {
        "level": character.get("level"),
        "base_max_hp": character.get("base_max_hp"),
        "max_hp": character.get("max_hp"),
        "current_hp": character.get("current_hp"),
        "max_mp": character.get("max_mp"),
        "current_mp": character.get("current_mp"),
    }
    values.update({f"stats.{k}": v for k, v in character.get("stats", {}).items()})
    values.update({f"equipment.{k}": v for k, v in character.get("equipment", {}).items()})
    return values


def _violations(ir: ChronoTriggerIr, platform: Platform) -> list[str]:
    """Rule breaks in every character record that holds the rules' inputs."""

    found: list[str] = []
    checked = 0
    for name in CHARACTER_NAMES:
        values = _fields(cast(CharacterCanonicalDict, ir.canonical["characters"][name]))
        needed = (*INPUT_FIELDS, *DERIVED_FIELDS, "current_hp", "max_mp", "current_mp")
        if any(values.get(field) is None for field in needed):
            continue
        known = {field: value for field, value in values.items() if value is not None}
        if platform == "snes":
            for slot in GEAR_ORDER:
                mapped = snes_slot_equipment_to_ds(slot, known[f"equipment.{slot}"])
                assert mapped is not None
                known[f"equipment.{slot}"] = mapped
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
        checked += 1
    assert checked, "no character record held the rules' inputs"
    return found


@pytest.mark.parametrize(("name", "source"), _SOURCES, ids=[name for name, _ in _SOURCES])
def test_converted_characters_obey_the_native_rules(name: str, source: CorpusSave) -> None:
    raw = _file(source)
    platform: Platform = "snes" if source.platform == "snes-raw" else "ds"

    native = _ir(raw, platform, source.slot - 1)
    assert _violations(native, platform) == []
    target: Platform = "ds" if platform == "snes" else "snes"
    converted = _convert(source, raw)
    assert _violations(converted, target) == []
    # The rules hold because the source's characters were written, not the template's kept.
    assert _carried(converted) == _carried(native)


def _carried(ir: ChronoTriggerIr) -> dict[str, dict[str, int | None]]:
    progression = ("level", "base_max_hp", *(f for f in INPUT_FIELDS if f.startswith("stats.")))
    return {
        name: {field: _fields(character)[field] for field in progression}
        for name in CHARACTER_NAMES
        if (character := cast(CharacterCanonicalDict, ir.canonical["characters"][name]))
    }
