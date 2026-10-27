"""Archive-derived Steam payload fields, never a production capability profile.

Offsets describe logical plaintext, excluding the outer header/alignment/footer.
Most semantic mappings remain provisional; resource controls are recorded separately.
"""

from dataclasses import dataclass

from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES

NAMES_OFFSET = 0xAD6
NORMAL_ROSTER_OFFSET = 0xB0F
NORMAL_LENGTH = 7882
FORMAT_ID = "steam-payload-experimental"
PROFILE_ID = "chrono_trigger.steam.payload_experimental"
OWNERSHIP = "steam_payload_experimental"
EVIDENCE = "data/steam_adapter_validation.json#field_map"
RESOURCE_EVIDENCE = "data/steam_m38b_validation.json#resources"
PROGRESSION_EVIDENCE = "data/steam_unknowns.json#magus"

CHARACTER_SCALARS = {
    "tech_flags": (3, 1),
    "max_hp": (4, 2),
    "current_hp": (6, 2),
    "max_mp": (8, 2),
    "current_mp": (10, 2),
    "base_max_hp": (12, 2),
    "level": (21, 1),
    "exp": (22, 4),
    "total_tp": (26, 4),
    "next_level_exp": (52, 2),
    "next_tech_tp": (54, 2),
}
STAT_FIELDS = {
    **{
        f"base_{name}": 14 + i
        for i, name in enumerate(("power", "stamina", "speed", "magic", "hit", "evade", "magdef"))
    },
    **{
        f"baseline_{name}": 56 + i
        for i, name in enumerate(("power", "stamina", "hit", "evade", "magic", "magdef"))
    },
    **{
        f"current_{name}": 62 + i
        for i, name in enumerate(
            ("power", "stamina", "speed", "magic", "hit", "evade", "magdef", "attack", "defense")
        )
    },
}
EQUIPMENT_FIELDS = {"weapon": 44, "armor": 46, "helmet": 48, "accessory": 50}
INVENTORY = (
    ("weapon", 0x698, 111),
    ("armor", 0x7E5, 50),
    ("helmet", 0x87B, 39),
    ("accessory", 0x8F0, 59),
    ("consumable", 0x9A1, 43),
    ("key_item", 0xA22, 45),
)
TECH_ARRAYS = {
    "counts": (0xAA9, 7),
    "single_masks": (0xAB0, 7),
    "dual_masks": (0xAB7, 15),
    "triple_masks": (0xAC6, 15),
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
            # Each value excludes its following independent opaque byte.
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
