"""SNES-to-DS item ID crosswalk for Chrono Trigger."""

from __future__ import annotations

from typing import Final, NamedTuple

# SNES ID ranges per DS category (inclusive). The DS legacy-ID converter
# routes D0..D4 barter items into the key array: data/inventory_transport_evidence.json.
WEAPON_RANGE: Final[tuple[int, int]] = (0x01, 0x55)
ARMOR_RANGE: Final[tuple[int, int]] = (0x5B, 0x7A)
HELMET_RANGE: Final[tuple[int, int]] = (0x7C, 0x93)
ACCESSORY_RANGE: Final[tuple[int, int]] = (0x95, 0xBB)
CONSUMABLE_RANGE: Final[tuple[int, int]] = (0xBD, 0xCF)
KEY_ITEM_RANGE: Final[tuple[int, int]] = (0xD0, 0xE7)

# SNES weapon dummy IDs (no DS equivalent)
WEAPON_DUMMIES: Final[frozenset[int]] = frozenset(
    {0x1B, 0x1C, 0x1D, 0x1E, 0x2A, 0x2B, 0x2C, 0x2D, 0x3A, 0x49, 0x4A}
)

# Empty equipment per category: the SNES placeholder and the DS category prefix with index 0.
# Both ROMs' party op 0x0A writes these when it unequips (the Blackbird confiscation), and
# the DS equip path and legacy-ID converter treat them as "nothing equipped".
EMPTY_EQUIPMENT: Final[dict[str, tuple[int, int]]] = {
    "weapon": (0x00, 0x0000),
    "armor": (0x5A, 0x1000),
    "helmet": (0x7B, 0x2000),
    "accessory": (0x94, 0x3000),
}

# DS category prefixes
DS_WEAPON_PREFIX: Final[int] = 0x0000
DS_ARMOR_PREFIX: Final[int] = 0x1000
DS_HELMET_PREFIX: Final[int] = 0x2000
DS_ACCESSORY_PREFIX: Final[int] = 0x3000
DS_CONSUMABLE_PREFIX: Final[int] = 0x4000
DS_KEY_ITEM_PREFIX: Final[int] = 0x5000

ARMOR_SHARED_COUNT: Final[int] = ARMOR_RANGE[1] - ARMOR_RANGE[0] + 1
HELMET_SHARED_COUNT: Final[int] = HELMET_RANGE[1] - HELMET_RANGE[0] + 1
ACCESSORY_SHARED_COUNT: Final[int] = ACCESSORY_RANGE[1] - ACCESSORY_RANGE[0] + 1
CONSUMABLE_SHARED_COUNT: Final[int] = CONSUMABLE_RANGE[1] - CONSUMABLE_RANGE[0] + 1
KEY_ITEM_SHARED_COUNT: Final[int] = KEY_ITEM_RANGE[1] - KEY_ITEM_RANGE[0] + 1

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


def snes_slot_equipment_to_ds(slot: Category, snes_id: int) -> int | None:
    """One SNES equipment value of ``slot`` as DS, including the empty placeholder; None when
    the item has no same-category DS equivalent."""

    empty_snes, empty_ds = EMPTY_EQUIPMENT[slot]
    if snes_id == empty_snes:
        return empty_ds
    mapped = snes_to_ds_item(snes_id)
    return mapped.ds_id if mapped is not None and mapped.category == slot else None


def ds_slot_equipment_to_snes(slot: Category, ds_id: int) -> int | None:
    """One DS equipment value of ``slot`` as SNES, including the empty value; None when the
    item has no same-category SNES equivalent."""

    empty_snes, empty_ds = EMPTY_EQUIPMENT[slot]
    if ds_id == empty_ds:
        return empty_snes
    mapped = ds_to_snes_shared_item(ds_id)
    return mapped.ds_id if mapped is not None and mapped.category == slot else None


def _shared_prefixed_ds_to_snes(
    ds_id: int,
    *,
    prefix: int,
    shared_count: int,
    start_snes_id: int,
    category: Category,
) -> CrosswalkResult | None:
    """Map one prefixed DS ID back to a shared SNES ID for one category."""

    low = ds_id & 0x00FF
    if (ds_id & 0xF000) != prefix or low == 0 or low > shared_count:
        return None
    return CrosswalkResult(ds_id=start_snes_id + low - 1, category=category)


def ds_to_snes_shared_item(ds_id: int) -> CrosswalkResult | None:
    """Return the shared SNES equivalent for one DS item ID.

    Returns None when the DS item has no SNES equivalent, falls into a DS-exclusive
    range, or is not a recognized category-prefixed DS inventory ID.
    """

    if not 0 < ds_id <= 0xFFFF or ds_id & 0x0F00:
        return None

    if (ds_id & 0xF000) == DS_WEAPON_PREFIX:
        low = ds_id & 0x00FF
        if low in WEAPON_DUMMIES:
            return None
        if categorize_snes_id(low) == "weapon":
            return CrosswalkResult(ds_id=low, category="weapon")
        return None

    return (
        _shared_prefixed_ds_to_snes(
            ds_id,
            prefix=DS_ARMOR_PREFIX,
            shared_count=ARMOR_SHARED_COUNT,
            start_snes_id=ARMOR_RANGE[0],
            category="armor",
        )
        or _shared_prefixed_ds_to_snes(
            ds_id,
            prefix=DS_HELMET_PREFIX,
            shared_count=HELMET_SHARED_COUNT,
            start_snes_id=HELMET_RANGE[0],
            category="helmet",
        )
        or _shared_prefixed_ds_to_snes(
            ds_id,
            prefix=DS_ACCESSORY_PREFIX,
            shared_count=ACCESSORY_SHARED_COUNT,
            start_snes_id=ACCESSORY_RANGE[0],
            category="accessory",
        )
        or _shared_prefixed_ds_to_snes(
            ds_id,
            prefix=DS_CONSUMABLE_PREFIX,
            shared_count=CONSUMABLE_SHARED_COUNT,
            start_snes_id=CONSUMABLE_RANGE[0],
            category="consumable",
        )
        or _shared_prefixed_ds_to_snes(
            ds_id,
            prefix=DS_KEY_ITEM_PREFIX,
            shared_count=KEY_ITEM_SHARED_COUNT,
            start_snes_id=KEY_ITEM_RANGE[0],
            category="key_item",
        )
    )
