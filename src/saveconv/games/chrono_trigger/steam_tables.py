"""Reviewed DS/Steam ID identity; table presence is separate from admission.

Evidence: data/steam_tables.json (347 item rows, 124 tech descriptors, seven IDs).
Arena consumables retain identity but stay out of Steam inventory; DS exports
omit them with reported losses and the bound sidecar restores them on return.
"""

from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES

ITEM_CAPACITIES: dict[str, int] = dict(
    zip(
        ("weapon", "armor", "helmet", "accessory", "consumable", "key_item"),
        (111, 50, 39, 59, 43, 45),
        strict=True,
    )
)
DS_TO_STEAM_ITEMS = {
    (category << 12) | index: (category << 12) | index
    for category, count in enumerate(ITEM_CAPACITIES.values())
    for index in range(count)
}
STEAM_TO_DS_ITEMS = {value: key for key, value in DS_TO_STEAM_ITEMS.items()}
DS_TO_STEAM_TECHS = dict(zip(range(124), range(124), strict=True))
STEAM_TO_DS_TECHS = {value: key for key, value in DS_TO_STEAM_TECHS.items()}
DS_TO_STEAM_CHARACTERS = dict(zip(range(7), range(7), strict=True))
STEAM_TO_DS_CHARACTERS = {value: key for key, value in DS_TO_STEAM_CHARACTERS.items()}
CHARACTER_IDS = dict(enumerate(CHARACTER_NAMES))
# Reviewed named-row runs, including placeholders filtered separately below.
REVIEWED_ITEMS = {
    "weapon": frozenset(
        (
            *range(0x0001, 0x001B),
            *range(0x001F, 0x002A),
            *range(0x002E, 0x003A),
            *range(0x003B, 0x0049),
            *range(0x004B, 0x0056),
            *range(0x005A, 0x0065),
        )
    ),
    "armor": frozenset(range(0x1001, 0x1028)),
    "helmet": frozenset(range(0x2001, 0x201D)),
    "accessory": frozenset(range(0x3001, 0x3031)),
    "consumable": frozenset(range(0x4001, 0x4021)),
    "key_item": frozenset(range(0x5001, 0x5025)),
}
PLACEHOLDER_ITEMS = frozenset((0x0007, 0x3024, 0x5015, 0x5016, 0x5017, 0x5018))
ARENA_ITEMS = frozenset(range(0x4014, 0x4021))


def require_item(item: int, category: str, *, equipment: bool = False) -> None:
    """Admit named indexed rows only; category-empty equipment is valid."""
    empty = list(ITEM_CAPACITIES).index(category) << 12
    if equipment and item == empty:
        return
    if item not in REVIEWED_ITEMS[category] or item in ARENA_ITEMS | PLACEHOLDER_ITEMS:
        raise ValueError("Unmapped, dummy or Arena-exclusive inventory/equipment is not owned")
