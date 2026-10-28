"""DS counterparts of the enumerated internal Steam fields, without vehicle guesses."""

from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.inventory_layout import INVENTORY_LAYOUT
from saveconv.games.chrono_trigger.steam_layout import EQUIPMENT_FIELDS, STAT_FIELDS, SteamField
from saveconv.games.chrono_trigger.steam_story import LOAD_FIELDS, story_fields

_SCALARS = {
    "tech_flags": (6, 1),
    "max_hp": (8, 2),
    "current_hp": (10, 2),
    "max_mp": (12, 2),
    "current_mp": (14, 2),
    "base_max_hp": (16, 2),
    "level": (25, 1),
    "exp": (28, 4),
    "total_tp": (32, 4),
    "next_level_exp": (58, 2),
    "next_tech_tp": (60, 2),
}


TECH_ARRAYS = {
    "counts": (0xC68, 7),
    "single_masks": (0xC6F, 7),
    "dual_masks": (0xC76, 15),
    "triple_masks": (0xC85, 15),
}
LOCATION_OFFSETS = (0x428, 0x42E, 0x434)


def _characters() -> list[SteamField]:
    fields: list[SteamField] = []
    for index, name in enumerate(CHARACTER_NAMES):
        start = 0x45C + index * 96
        prefix = f"canonical.characters.{name}"
        for key, (offset, size) in _SCALARS.items():
            fields.append(SteamField(f"{prefix}.{key}", start + offset, size, _encoding(size)))
        for key, offset in STAT_FIELDS.items():
            shift = 4 if key.startswith("base_") else 6
            fields.append(SteamField(f"{prefix}.stats.{key}", start + offset + shift, 1, "u8"))
        for key, offset in EQUIPMENT_FIELDS.items():
            fields.append(SteamField(f"{prefix}.equipment.{key}", start + offset + 6, 2, "u16le"))
    return fields


def ds_fields() -> tuple[SteamField, ...]:
    """Exact writable DS fields; opaque flags, histories and repeated names are excluded."""
    fields = _characters()
    fields.extend(_inventory())
    fields.extend(_story())
    return tuple(fields)


def _inventory() -> list[SteamField]:
    fields: list[SteamField] = []
    for category, offset, count in INVENTORY_LAYOUT:
        for index in range(count):
            prefix = f"native.inventory.{category}.{index}"
            fields.append(SteamField(prefix + ".item_id", offset + index * 4, 2, "u16le"))
            fields.append(SteamField(prefix + ".quantity", offset + index * 4 + 2, 1, "u8"))
    return fields


def _story() -> list[SteamField]:
    fields: list[SteamField] = []
    for key, (offset, count) in TECH_ARRAYS.items():
        fields.extend(
            SteamField(f"canonical.techs.{key}.{i}", offset + i, 1, "u8") for i in range(count)
        )
    for i, offset in enumerate(LOCATION_OFFSETS):
        for key, shift, size in (("map_id", 0, 2), ("x", 2, 1), ("y", 3, 1), ("facing", 4, 1)):
            fields.append(
                SteamField(f"native.locations.{i}.{key}", offset + shift, size, _encoding(size))
            )
    fields.extend(SteamField(f"native.roster.{i}", 0xD38 + i, 1, "u8") for i in range(9))
    fields.extend(
        SteamField(f"canonical.names.characters.{name}", 0xC98 + i * 16, 16, "ds_name")
        for i, name in enumerate(CHARACTER_NAMES)
    )
    fields.extend(
        (
            SteamField("canonical.names.epoch", 0xD08, 16, "ds_name"),
            SteamField("native.joined_mask", 0xD41, 1, "u8"),
            SteamField("canonical.resources.gold", 0xD44, 4, "u32le"),
            SteamField("canonical.progress.timer.seconds", 0xD4C, 4, "u32le"),
            SteamField("canonical.progress.timer.seconds", 0x21E8, 4, "u32le"),
            SteamField("canonical.resources.silver_points", 0x27A, 1, "u8"),
            SteamField("canonical.resources.cat_food", 0x287, 1, "u8"),
            SteamField("canonical.techs.magic_access_mask", 0x408, 1, "u8"),
        )
    )
    for field in story_fields(0):
        if field.path.startswith("native.events."):
            offset = 0x228 + int(field.path.rpartition(".")[2])
        elif field.path.startswith("native.extended_script."):
            offset = 0x2129 + int(field.path.rpartition(".")[2])
        else:
            offset = LOAD_FIELDS[field.path.rpartition(".")[2]][0]
        fields.append(
            SteamField(field.path, offset, field.length, _encoding(field.length), mask=field.mask)
        )
    return fields


def _encoding(size: int) -> str:
    return "u8" if size == 1 else f"u{size * 8}le"
