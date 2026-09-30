"""Guard evidence for the experimental fair household transfer.

Derived from data/household_consumer_static_evidence.json. Reading these bytes
grants no write ownership; the household planner decides whether to use them.
"""

from __future__ import annotations

from typing import Final, TypedDict

from saveconv.games.chrono_trigger.checkpoint_state import CATHEDRAL_CHECKPOINT_LAYOUTS

# Event IDs for extra cat count, prize dolls/won cat, clones, and Cat Food.
HOUSEHOLD_EVENTS: Final[tuple[int, ...]] = (0x53, 0x5D, 0x5E, 0x5F)
# Revival-quest bytes that combine with clone bit 5E&01 to choose the Clone route.
CLONE_ROUTE_EVENTS: Final[tuple[int, ...]] = (0x7C, 0x14F)


class HouseholdState(TypedDict):
    household: list[int]
    clone_route: list[int]
    joined_mask: int
    map_id: int


def build_household_state(slot_bytes: bytes, format_id: str) -> HouseholdState:
    """Read household, Clone-route, joined-character and saved-map bytes."""

    layout = CATHEDRAL_CHECKPOINT_LAYOUTS[format_id]
    return {
        "household": [slot_bytes[layout.story + event] for event in HOUSEHOLD_EVENTS],
        "clone_route": [slot_bytes[layout.story + event] for event in CLONE_ROUTE_EVENTS],
        "joined_mask": slot_bytes[layout.joined],
        "map_id": int.from_bytes(slot_bytes[layout.map_id : layout.map_id + 2], "little"),
    }
