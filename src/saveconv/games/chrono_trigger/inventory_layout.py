"""Confirmed native inventory layouts shared by adapters and strict validation."""

from typing import Final

# DS inventory category offsets and max entries (slot-local)
WEAPONS_OFFSET: Final[int] = 0x06FC
WEAPONS_MAX: Final[int] = 111
ARMORS_OFFSET: Final[int] = 0x08B8
ARMORS_MAX: Final[int] = 50
HELMETS_OFFSET: Final[int] = 0x0980
HELMETS_MAX: Final[int] = 39
ACCESSORIES_OFFSET: Final[int] = 0x0A1C
ACCESSORIES_MAX: Final[int] = 59
CONSUMABLES_OFFSET: Final[int] = 0x0B08
CONSUMABLES_MAX: Final[int] = 43
KEY_ITEMS_OFFSET: Final[int] = 0x0BB4
KEY_ITEMS_MAX: Final[int] = 45
INVENTORY_ENTRY_SIZE: Final[int] = 4
INVENTORY_LAYOUT: Final[tuple[tuple[str, int, int], ...]] = (
    ("weapon", WEAPONS_OFFSET, WEAPONS_MAX),
    ("armor", ARMORS_OFFSET, ARMORS_MAX),
    ("helmet", HELMETS_OFFSET, HELMETS_MAX),
    ("accessory", ACCESSORIES_OFFSET, ACCESSORIES_MAX),
    ("consumable", CONSUMABLES_OFFSET, CONSUMABLES_MAX),
    ("key_item", KEY_ITEMS_OFFSET, KEY_ITEMS_MAX),
)
