"""Raw inventory evidence for source-exact ordinary bag transport.

Default decoding remains permissive. Strict profiles consult this evidence before
normalization can discard half-empty entries, duplicates, or unknown IDs.
"""

from __future__ import annotations

from typing import TypedDict

from saveconv.games.chrono_trigger.crosswalk import (
    ACCESSORY_SHARED_COUNT,
    ARMOR_SHARED_COUNT,
    CONSUMABLE_SHARED_COUNT,
    HELMET_SHARED_COUNT,
    KEY_ITEM_SHARED_COUNT,
    WEAPON_RANGE,
    categorize_snes_id,
    ds_to_snes_shared_item,
    snes_to_ds_item,
)
from saveconv.games.chrono_trigger.inventory_layout import INVENTORY_LAYOUT


class InventoryItem(TypedDict):
    item_id: int
    count: int
    index: int


class InventoryState(TypedDict):
    errors: list[str]
    ordinary: list[InventoryItem]
    keys: list[InventoryItem]
    # Valid DS entries whose item exists only on DS (native DS IDs, any category).
    ds_only: list[InventoryItem]


def inspect_inventory(slot: bytes, format_id: str) -> InventoryState:
    """Retain native key IDs/indices; ordinary IDs use the common SNES crosswalk."""

    state: InventoryState = {"errors": [], "ordinary": [], "keys": [], "ds_only": []}
    if format_id == "snes-raw":
        for index in range(256):
            item_id, count = slot[index], slot[0x100 + index]
            category = categorize_snes_id(item_id)
            _inspect_entry(state, item_id, count, index, category, format_id)
    else:
        for category, base, capacity in INVENTORY_LAYOUT:
            for index in range(capacity):
                offset = base + index * 4
                item_id = int.from_bytes(slot[offset : offset + 2], "little")
                _inspect_entry(state, item_id, slot[offset + 2], index, category, format_id)
                if category != "key_item" and slot[offset + 3]:
                    state["errors"].append(
                        f"unsupported nonzero DS inventory byte at slot 0x{offset + 3:X}"
                    )
    return state


def _inspect_entry(
    state: InventoryState,
    item_id: int,
    count: int,
    index: int,
    category: str | None,
    format_id: str,
) -> None:
    if item_id == count == 0:
        return
    label = f"{format_id} inventory {category or 'unknown'}[{index}] ID 0x{item_id:X}"
    if item_id == 0 or not 1 <= count <= 99:
        state["errors"].append(f"{label}: requires a nonzero ID and count 1..99")
        return
    shared = (
        snes_to_ds_item(item_id) if format_id == "snes-raw" else ds_to_snes_shared_item(item_id)
    )
    if shared is None and format_id == "ds-raw" and ds_exclusive(item_id, category):
        if any(entry["item_id"] == item_id for entry in state["ds_only"]):
            state["errors"].append(f"{label}: duplicate item ID")
            return
        state["ds_only"].append({"item_id": item_id, "count": count, "index": index})
        return
    if shared is None or shared.category != category:
        state["errors"].append(f"{label}: unsupported item or wrong category")
        return
    group = state["keys"] if category == "key_item" else state["ordinary"]
    common_id = item_id if format_id == "snes-raw" or category == "key_item" else shared.ds_id
    if any(entry["item_id"] == common_id for entry in group):
        state["errors"].append(f"{label}: duplicate item ID")
        return
    group.append({"item_id": common_id, "count": count, "index": index})


# DS inventory IDs carry their category in the top nibble (crosswalk DS_*_PREFIX) and an
# index in the low byte; indices past the shared range are items the SNES version lacks.
_DS_SHARED_LAST: dict[str, tuple[int, int]] = {
    "weapon": (0x0, WEAPON_RANGE[1]),
    "armor": (0x1, ARMOR_SHARED_COUNT),
    "helmet": (0x2, HELMET_SHARED_COUNT),
    "accessory": (0x3, ACCESSORY_SHARED_COUNT),
    "consumable": (0x4, CONSUMABLE_SHARED_COUNT),
    "key_item": (0x5, KEY_ITEM_SHARED_COUNT),
}


def ds_exclusive(item_id: int, category: str | None) -> bool:
    """Whether a DS item ID lies past the SNES-shared range of its own category. IDs inside
    the range without an SNES equivalent (dummy slots) are not counted as DS-exclusive."""

    if category not in _DS_SHARED_LAST or item_id & 0x0F00:
        return False
    prefix, last = _DS_SHARED_LAST[category]
    return item_id >> 12 == prefix and (item_id & 0xFF) > last


def mask_ordinary_inventory(
    masked: bytearray,
    format_id: str,
    state: InventoryState,
) -> None:
    """Normalize only validated inventory, retaining exact ordered key state.

    Native SNES sorting moves keys across ordinary items. Pack the ordered key
    projection into the same fixed-width ID/count arrays for hashing only.
    DS arrays have separate keys; retain their bytes and every opaque fourth byte.
    """

    if state["errors"] or state["ds_only"]:
        return
    if format_id == "snes-raw":
        masked[:0x200] = bytes(0x200)
        for index, key in enumerate(state["keys"]):
            masked[index] = key["item_id"]
            masked[0x100 + index] = key["count"]
    else:
        for category, base, capacity in INVENTORY_LAYOUT:
            if category == "key_item":
                continue
            for index in range(capacity):
                offset = base + index * 4
                masked[offset : offset + 3] = bytes(3)
