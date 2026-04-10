"""SNES-to-DS item ID crosswalk for Chrono Trigger."""

from __future__ import annotations

from typing import Final, NamedTuple

# SNES ID ranges per category (inclusive)
WEAPON_RANGE: Final[tuple[int, int]] = (0x01, 0x55)
ARMOR_RANGE: Final[tuple[int, int]] = (0x5B, 0x7A)
HELMET_RANGE: Final[tuple[int, int]] = (0x7C, 0x93)
ACCESSORY_RANGE: Final[tuple[int, int]] = (0x95, 0xBB)
CONSUMABLE_RANGE: Final[tuple[int, int]] = (0xBD, 0xD4)
KEY_ITEM_RANGE: Final[tuple[int, int]] = (0xD5, 0xE7)

# SNES weapon dummy IDs (no DS equivalent)
WEAPON_DUMMIES: Final[frozenset[int]] = frozenset(
    {0x1B, 0x1C, 0x1D, 0x1E, 0x2A, 0x2B, 0x2C, 0x2D, 0x3A, 0x49, 0x4A}
)

# DS category prefixes
DS_WEAPON_PREFIX: Final[int] = 0x0000
DS_ARMOR_PREFIX: Final[int] = 0x1000
DS_HELMET_PREFIX: Final[int] = 0x2000
DS_ACCESSORY_PREFIX: Final[int] = 0x3000
DS_CONSUMABLE_PREFIX: Final[int] = 0x4000
DS_KEY_ITEM_PREFIX: Final[int] = 0x5000

Category = str  # "weapon", "armor", "helmet", "accessory", "consumable", "key_item"


class CrosswalkResult(NamedTuple):
    """Result of converting a SNES item ID to DS format."""

    ds_id: int
    category: Category


def categorize_snes_id(snes_id: int) -> Category | None:
    """Return the item category for a SNES item ID, or None if unrecognized."""

    if WEAPON_RANGE[0] <= snes_id <= WEAPON_RANGE[1]:
        return "weapon"
    if ARMOR_RANGE[0] <= snes_id <= ARMOR_RANGE[1]:
        return "armor"
    if HELMET_RANGE[0] <= snes_id <= HELMET_RANGE[1]:
        return "helmet"
    if ACCESSORY_RANGE[0] <= snes_id <= ACCESSORY_RANGE[1]:
        return "accessory"
    if CONSUMABLE_RANGE[0] <= snes_id <= CONSUMABLE_RANGE[1]:
        return "consumable"
    if KEY_ITEM_RANGE[0] <= snes_id <= KEY_ITEM_RANGE[1]:
        return "key_item"
    return None


def snes_to_ds_item(snes_id: int) -> CrosswalkResult | None:
    """Convert one SNES item ID to a DS category-prefixed ID.

    Returns None for empty slots (0x00), dummy items, or unrecognized IDs.
    """

    if snes_id == 0:
        return None
    category = categorize_snes_id(snes_id)
    if category is None:
        return None
    if category == "weapon":
        if snes_id in WEAPON_DUMMIES:
            return None
        return CrosswalkResult(ds_id=DS_WEAPON_PREFIX | snes_id, category=category)
    if category == "armor":
        return CrosswalkResult(
            ds_id=DS_ARMOR_PREFIX | (snes_id - ARMOR_RANGE[0] + 1), category=category
        )
    if category == "helmet":
        return CrosswalkResult(
            ds_id=DS_HELMET_PREFIX | (snes_id - HELMET_RANGE[0] + 1), category=category
        )
    if category == "accessory":
        return CrosswalkResult(
            ds_id=DS_ACCESSORY_PREFIX | (snes_id - ACCESSORY_RANGE[0] + 1), category=category
        )
    if category == "consumable":
        return CrosswalkResult(
            ds_id=DS_CONSUMABLE_PREFIX | (snes_id - CONSUMABLE_RANGE[0] + 1), category=category
        )
    # key_item
    return CrosswalkResult(
        ds_id=DS_KEY_ITEM_PREFIX | (snes_id - KEY_ITEM_RANGE[0] + 1), category=category
    )


def snes_equipment_to_ds(snes_id: int) -> int | None:
    """Convert one SNES equipment ID to DS format. Returns None for empty (0x00)."""

    if snes_id == 0:
        return None
    result = snes_to_ds_item(snes_id)
    if result is None:
        return None
    return result.ds_id
