"""Serializer-backed Steam payload fields, never a production capability profile.

Offsets describe logical plaintext, excluding the outer header/alignment/footer.
Storage is established by data/steam_save_serializer.json; unknown semantics stay opaque.
"""

from dataclasses import dataclass

from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.steam_serializer import STORAGE_FIELDS

_STORAGE = {field.name: field for field in STORAGE_FIELDS}
NAMES_OFFSET = _STORAGE["names"].offset
NORMAL_ROSTER_OFFSET = _STORAGE["roster"].offset
NORMAL_LENGTH = max(
    field.offset + (field.count - 1) * field.stride + field.width for field in STORAGE_FIELDS
)
FORMAT_ID = "steam-payload-experimental"
PROFILE_ID = "chrono_trigger.steam.payload_experimental"
OWNERSHIP = "steam_payload_experimental"
EVIDENCE = "data/steam_save_serializer.json#slot_fields"
RESOURCE_EVIDENCE = "data/steam_m38b_validation.json#resources"
PROGRESSION_EVIDENCE = "data/steam_unknowns.json#magus"

_CHARACTER_BASE = _STORAGE["character.opaque_00"].offset
CHARACTER_SCALARS = {
    key: (_STORAGE[f"character.{key}"].offset - _CHARACTER_BASE, _STORAGE[f"character.{key}"].width)
    for key in (
        "tech_flags",
        "max_hp",
        "current_hp",
        "max_mp",
        "current_mp",
        "base_max_hp",
        "level",
        "exp",
        "total_tp",
        "next_level_exp",
        "next_tech_tp",
    )
}
STAT_FIELDS = {
    field.name.removeprefix("character."): field.offset - _CHARACTER_BASE
    for field in STORAGE_FIELDS
    if field.name.startswith(("character.base_", "character.baseline_", "character.current_"))
    and field.width == 1
}
EQUIPMENT_FIELDS = {
    key: _STORAGE[f"character.equipment.{key}"].offset - _CHARACTER_BASE
    for key in ("weapon", "armor", "helmet", "accessory")
}
INVENTORY = tuple(
    (category, _STORAGE[f"inventory.{label}.id"].offset, _STORAGE[f"inventory.{label}.id"].count)
    for category, label in (
        ("weapon", "weapons"),
        ("armor", "armor"),
        ("helmet", "helmets"),
        ("accessory", "accessories"),
        ("consumable", "consumables"),
        ("key_item", "keys"),
    )
)
TECH_ARRAYS = {
    key: (_STORAGE[label].offset, _STORAGE[label].count)
    for key, label in (
        ("counts", "tech_counts"),
        ("single_masks", "single_masks"),
        ("dual_masks", "dual_masks"),
        ("triple_masks", "triple_masks"),
    )
}


@dataclass(frozen=True, slots=True)
class SteamField:
    """An exact field boundary and its evidence; no implicit write range."""

    path: str
    offset: int
    length: int
    encoding: str
    evidence: str = EVIDENCE
    confidence: str = "provisional"
    mask: int = 0xFF


def numeric_fields(roster_offset: int) -> tuple[SteamField, ...]:
    """Enumerate individually addressable candidates; opaque bytes are excluded."""
    fields: list[SteamField] = []
    for index, name in enumerate(CHARACTER_NAMES):
        start = 0x430 + index * 0x58
        prefix = f"canonical.characters.{name}"
        for key, (offset, size) in CHARACTER_SCALARS.items():
            fields.append(
                SteamField(
                    f"{prefix}.{key}",
                    start + offset,
                    size,
                    f"u{size * 8}le",
                    PROGRESSION_EVIDENCE if key == "next_level_exp" else EVIDENCE,
                    "confirmed" if key == "next_level_exp" else "provisional",
                )
            )
        for key, offset in STAT_FIELDS.items():
            fields.append(SteamField(f"{prefix}.stats.{key}", start + offset, 1, "u8le"))
        for key, offset in EQUIPMENT_FIELDS.items():
            fields.append(SteamField(f"{prefix}.equipment.{key}", start + offset, 2, "u16le"))
    for category, start, count in INVENTORY:
        for index in range(count):
            prefix = f"native.inventory.{category}.{index}"
            fields.append(SteamField(f"{prefix}.item_id", start + 3 * index, 2, "u16le"))
            fields.append(SteamField(f"{prefix}.quantity", start + 3 * index + 2, 1, "u8le"))
    for key, (start, count) in TECH_ARRAYS.items():
        fields.extend(
            SteamField(f"canonical.techs.{key}.{i}", start + i, 1, "u8le") for i in range(count)
        )
    for i, start in enumerate((0x401, 0x406, 0x40B)):
        for key, offset, size in (("map_id", 0, 2), ("x", 2, 1), ("y", 3, 1), ("facing", 4, 1)):
            fields.append(
                SteamField(f"native.locations.{i}.{key}", start + offset, size, f"u{size * 8}le")
            )
    fields.extend(SteamField(f"native.roster.{i}", roster_offset + i, 1, "u8le") for i in range(9))
    fields.extend(
        (
            SteamField("native.joined_mask", roster_offset + 9, 1, "u8le"),
            SteamField("canonical.resources.silver_points", 0x253, 1, "u8le"),
            SteamField("canonical.resources.cat_food", 0x260, 1, "u8le"),
            SteamField("canonical.techs.magic_access_mask", 0x3E1, 1, "u8le"),
            # Each resource excludes its following independent completion counter.
            SteamField(
                "canonical.resources.gold",
                roster_offset + 11,
                3,
                "u24le",
                RESOURCE_EVIDENCE,
                "confirmed",
            ),
            SteamField(
                "canonical.progress.timer.seconds",
                roster_offset + 15,
                3,
                "u24le",
                RESOURCE_EVIDENCE,
                "confirmed",
            ),
        )
    )
    return tuple(fields)
