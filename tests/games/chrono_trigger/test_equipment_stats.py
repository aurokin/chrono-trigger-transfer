"""Equipment-derived stats: the formula against native saves and its edge cases."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal, cast

import pytest

from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.corpus import CorpusSave, load_corpus
from saveconv.games.chrono_trigger.crosswalk import snes_slot_equipment_to_ds
from saveconv.games.chrono_trigger.equipment_stats import (
    DERIVED_FIELDS,
    GEAR_ORDER,
    INPUT_FIELDS,
    STATS,
    derive,
    retarget,
)
from saveconv.games.chrono_trigger.ir import CharacterCanonicalDict, ChronoTriggerIr

_REPO = Path(__file__).resolve().parents[3]
_LOCAL_DATA = Path(os.environ.get("SAVECONV_LOCAL_DATA", _REPO / "local-data"))
_CORPUS = load_corpus(_REPO / "data/sample_corpus.json")
_SAVES = [
    *(save for point in _CORPUS.points for save in (point.snes, point.ds)),
    *(item[2] for item in _CORPUS.unpaired),
]


def _ir(save: CorpusSave) -> ChronoTriggerIr:
    raw = save.file(_LOCAL_DATA)
    if raw is None:
        pytest.skip(f"local data absent: {save.path}")
    if save.platform == "snes-raw":
        adapter = snes.SnesSaveAdapter()
        return adapter.extract_ir(adapter.parse(raw), save.slot - 1)
    ds_adapter = ds.DsSaveAdapter()
    return ds_adapter.extract_ir(ds_adapter.parse(raw), save.slot - 1)


def _flat(character: CharacterCanonicalDict) -> dict[str, int | None]:
    values: dict[str, int | None] = {
        "level": character.get("level"),
        "base_max_hp": character.get("base_max_hp"),
        "max_hp": character.get("max_hp"),
    }
    values.update({f"stats.{k}": v for k, v in character.get("stats", {}).items()})
    values.update({f"equipment.{k}": v for k, v in character.get("equipment", {}).items()})
    return values


@pytest.mark.parametrize("save", _SAVES, ids=lambda save: f"{save.platform}:{save.path}")
def test_derived_stats_match_every_native_save(save: CorpusSave) -> None:
    ir = _ir(save)
    platform: Literal["snes", "ds"] = "snes" if save.platform == "snes-raw" else "ds"
    checked = 0
    for name in CHARACTER_NAMES:
        character = cast(CharacterCanonicalDict, ir.canonical["characters"][name])
        values = _flat(character)
        if not character or any(values.get(field) is None for field in INPUT_FIELDS):
            continue
        inputs = {field: value for field, value in values.items() if value is not None}
        if platform == "snes":
            for slot in GEAR_ORDER:
                mapped = snes_slot_equipment_to_ds(slot, inputs[f"equipment.{slot}"])
                assert mapped is not None
                inputs[f"equipment.{slot}"] = mapped
        assert derive(name, inputs, platform) == {field: values[field] for field in DERIVED_FIELDS}
        checked += 1
    assert checked


def _inputs(**overrides: int) -> dict[str, int]:
    values = {f"stats.base_{stat}": 10 for stat in STATS}
    values.update(
        {
            "stats.base_speed": 12,
            "level": 30,
            "base_max_hp": 500,
            "equipment.weapon": 0x0000,
            "equipment.armor": 0x1000,
            "equipment.helmet": 0x2000,
            "equipment.accessory": 0x3000,
        }
    )
    values.update({key.replace("__", "."): value for key, value in overrides.items()})
    return values


def test_attack_follows_each_characters_formula() -> None:
    sword = _inputs(equipment__weapon=0x0002)  # Iron Blade, attack 7

    assert derive("Crono", sword, "ds")["stats.current_attack"] == (5 * 7 + 12 * 10) // 9
    assert derive("Marle", sword, "ds")["stats.current_attack"] == 2 * (7 + 10) // 3
    # Ayla's attack ignores the weapon and scales with level (table value 192 at level 31).
    ayla = derive("Ayla", _inputs(level=31, equipment__weapon=0x0002), "snes")
    assert ayla["stats.current_attack"] == (192 + 16 * 10) // 9


def test_earrings_raise_max_hp_and_a_ds_only_armor_adds_its_bonus() -> None:
    silver = derive("Crono", _inputs(equipment__accessory=0x300C), "snes")
    gold = derive("Crono", _inputs(base_max_hp=900, equipment__accessory=0x300D), "snes")
    armor = derive("Crono", _inputs(equipment__armor=0x1021), "ds")  # defense 83, power +10

    assert (silver["max_hp"], gold["max_hp"]) == (625, 999)
    assert armor["stats.current_power"] == 20
    assert armor["stats.current_defense"] == 10 + 83


def test_platforms_cap_differently_only_past_ordinary_values() -> None:
    third_eye = _inputs(stats__base_evade=60, stats__base_magic=120, equipment__accessory=0x3014)

    snes_values = derive("Crono", third_eye, "snes")
    ds_values = derive("Crono", third_eye, "ds")

    # SNES caps every stat and leaves the doubled evade uncapped; DS caps only raised stats.
    assert (snes_values["stats.current_evade"], snes_values["stats.current_magic"]) == (120, 99)
    assert (ds_values["stats.current_evade"], ds_values["stats.current_magic"]) == (99, 120)


def test_retarget_moves_a_third_eye_evade_across_the_platform_caps() -> None:
    """Hardening review P2: a SNES Third Eye evade of 102 is 99 on DS, and back."""

    inputs = _inputs(stats__base_evade=51, equipment__accessory=0x3014)
    snes_values = inputs | derive("Crono", inputs, "snes")
    ds_values = inputs | derive("Crono", inputs, "ds")

    assert retarget("Crono", snes_values, "snes", "ds") == {"stats.current_evade": 99}
    assert retarget("Crono", ds_values, "ds", "snes") == {"stats.current_evade": 102}


def test_retarget_keeps_ordinary_and_unreproducible_values() -> None:
    inputs = _inputs()
    ordinary = inputs | derive("Crono", inputs, "snes")
    # Stored values the source menu would not produce (for example mid-battle) stay as stored.
    odd = ordinary | {"stats.current_evade": 77}

    assert retarget("Crono", ordinary, "snes", "ds") == {}
    assert retarget("Crono", odd, "snes", "ds") == {}

