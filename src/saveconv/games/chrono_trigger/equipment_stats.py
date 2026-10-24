"""Equipment-derived character stats, as both games compute them for the menu.

Current stats, attack, defense and max HP follow from base stats, level and the four
equipped items. The SNES recomputes them for every character whenever the menu opens
(routine C2916E); the DS recomputes on equip and level-up (0x0202B5E8). The converter needs
the same values whenever it changes a loadout itself (DS-only gear unequipped for SNES, and
re-equipped on the way back) and where the platforms' caps differ (``retarget``). Item
contributions live in ``saveconv/data/equipment_stats.json``.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from functools import cache
from importlib.resources import files
from typing import Final, Literal, TypedDict

from saveconv.core.errors import SaveconvError

STATS: Final[tuple[str, ...]] = ("power", "stamina", "speed", "magic", "hit", "evade", "magdef")
GEAR_ORDER: Final[tuple[str, ...]] = ("weapon", "armor", "helmet", "accessory")
# Menu-derived canonical character fields, relative to canonical.characters.<name>.
DERIVED_FIELDS: Final[tuple[str, ...]] = (
    *(f"stats.current_{stat}" for stat in STATS),
    "stats.current_attack",
    "stats.current_defense",
    "max_hp",
)
INPUT_FIELDS: Final[tuple[str, ...]] = (
    *(f"stats.base_{stat}" for stat in STATS),
    "level",
    "base_max_hp",
    *(f"equipment.{slot}" for slot in GEAR_ORDER),
)


class _Item(TypedDict, total=False):
    attack: int
    defense: int
    bonus: dict[str, int]


class _Table(TypedDict):
    stat_caps: dict[str, int]
    ayla_attack_by_level: list[int]
    max_hp_bonus_shift: dict[str, int]
    third_eye: str
    items: dict[str, _Item]


@cache
def _table() -> _Table:
    text = files("saveconv.data").joinpath("equipment_stats.json").read_text("utf-8")
    return json.loads(text)


def _attack(name: str, weapon_attack: int, level: int, current: Mapping[str, int]) -> int:
    if name == "Ayla":
        # Ayla's fists scale with level; the weapon's table attack is ignored.
        value = (_table()["ayla_attack_by_level"][level] + 16 * current["power"]) // 9
    elif name in ("Marle", "Lucca"):
        value = 2 * (weapon_attack + current["hit"]) // 3
    else:
        value = (5 * weapon_attack + 12 * current["power"]) // 9
    return min(255, value)


def validate_level(name: str, level: int) -> None:
    """Reject damaged native progression before any level-indexed stat calculation."""

    if not 1 <= level <= 99:
        raise SaveconvError(f"{name} level must be in the native range 1..99; got {level}")


def derive(
    name: str,
    values: Mapping[str, int],
    platform: Literal["snes", "ds"],
) -> dict[str, int]:
    """The menu-derived fields of one character from its ``INPUT_FIELDS``; gear as DS IDs.

    The platforms cap differently: SNES caps every stat after adding all bonuses and leaves a
    Third Eye evade uncapped; DS caps per item, only the stats an item raises, and caps the
    doubled evade at 99. At ordinary values both give the same numbers."""

    validate_level(name, values["level"])
    table = _table()
    caps = table["stat_caps"]
    gear = {slot: f"0x{values[f'equipment.{slot}']:04X}" for slot in GEAR_ORDER}
    items = {slot: table["items"].get(key, _Item()) for slot, key in gear.items()}
    current = {stat: values[f"stats.base_{stat}"] for stat in STATS}
    for item in items.values():
        for stat, amount in item.get("bonus", {}).items():
            raised = (current[stat] + amount) & 0xFF
            current[stat] = min(caps[stat], raised) if platform == "ds" else raised
    if platform == "snes":
        current = {stat: min(caps[stat], value) for stat, value in current.items()}
    if gear["accessory"] == table["third_eye"]:
        doubled = (current["evade"] * 2) & 0xFF
        current["evade"] = min(99, doubled) if platform == "ds" else doubled
    base_max_hp = values["base_max_hp"]
    shift = table["max_hp_bonus_shift"].get(gear["accessory"])
    armor_defense = items["armor"].get("defense", 0) + items["helmet"].get("defense", 0)
    return {
        **{f"stats.current_{stat}": value for stat, value in current.items()},
        "stats.current_attack": _attack(
            name, items["weapon"].get("attack", 0), values["level"], current
        ),
        "stats.current_defense": min(255, current["stamina"] + armor_defense),
        "max_hp": min(999, base_max_hp + (base_max_hp >> shift if shift else 0)),
    }


def retarget(
    name: str,
    values: Mapping[str, int],
    source: Literal["snes", "ds"],
    target: Literal["snes", "ds"],
) -> dict[str, int]:
    """The derived fields ``target`` computes differently from ``source`` (only at the stat
    caps and a Third Eye evade), for a character whose stored derived fields equal
    ``source``'s own derivation; gear as DS IDs. A character the source menu would not
    reproduce keeps its stored values (empty result)."""

    stored = {field: values[field] for field in DERIVED_FIELDS}
    if derive(name, values, source) != stored:
        return {}
    return {
        field: value for field, value in derive(name, values, target).items()
        if value != stored[field]
    }

