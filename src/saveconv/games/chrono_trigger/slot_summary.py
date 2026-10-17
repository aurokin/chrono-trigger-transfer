"""Story and inventory summaries for the read-only inspect commands.

Reports what the campaign profile would read from a slot: the story counter, where the
save was made, who has joined and whether the campaign admits the slot as a source, plus
the bag. Reading grants no write ownership.
"""

from __future__ import annotations

from typing import Final

from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.inventory_state import InventoryItem, inspect_inventory
from saveconv.games.chrono_trigger.planners.campaign_story import (
    SUPPORTED_THROUGH,
    save_kind_problems,
)
from saveconv.games.chrono_trigger.story_state import (
    WORLD_MAP_IDS,
    StoryFormat,
    extract_story_record,
)
from saveconv.games.chrono_trigger.verified_party import PARTY_ID_TO_NAME

_COUNTER: Final[int] = 0x000
_SAVE_POINT_LATCH: Final[int] = 0x1CF
_NEW_GAME_PLUS: Final[int] = 0x10


def story_summary(slot: bytes, format_id: StoryFormat) -> dict[str, object]:
    """The slot's story position and whether the campaign profile admits it as a source."""

    record = extract_story_record(slot, format_id)
    counter = record.events[_COUNTER]
    problems = [*save_kind_problems(record), *record.inventory_errors]
    if counter > SUPPORTED_THROUGH:
        problems.append(f"story counter is past 0x{SUPPORTED_THROUGH:02X}")
    map_id = record.locations[0].map_id
    return {
        "counter": f"0x{counter:02X}",
        "map_id": f"0x{map_id:03X}",
        "save_kind": "world" if map_id in WORLD_MAP_IDS else "field",
        "new_game_plus": bool(record.events[_SAVE_POINT_LATCH] & _NEW_GAME_PLUS),
        # The joined mask holds character 0 in bit 7.
        "joined": [
            name
            for index, name in enumerate(CHARACTER_NAMES)
            if record.joined >> (7 - index) & 1
        ],
        "active": _names(record.roster[:3]),
        "reserve": _names(record.roster[3:]),
        "campaign_source": not problems,
        "campaign_problems": problems,
    }


def inventory_summary(slot: bytes, format_id: StoryFormat) -> dict[str, object]:
    """The bag: shared items in SNES item IDs on both platforms (so two inspections compare
    directly), key items and DS-only items in the platform's own IDs, and entry errors."""

    state = inspect_inventory(slot, format_id)
    return {
        "items": _entries(state["ordinary"]),
        "key_items": _entries(state["keys"]),
        "ds_only": _entries(state["ds_only"]),
        "errors": state["errors"],
    }


def _names(members: bytes) -> list[str]:
    """Party members by name; empty and placeholder roster bytes are left out."""

    return [PARTY_ID_TO_NAME[member] for member in members if member in PARTY_ID_TO_NAME]


def _entries(items: list[InventoryItem]) -> list[dict[str, object]]:
    return [{"id": f"0x{item['item_id']:X}", "count": item["count"]} for item in items]
