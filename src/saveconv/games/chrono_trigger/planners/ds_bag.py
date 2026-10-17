"""Place one DS item into the DS bag writes a plan already makes.

The inventory planners write every entry of each DS category array as a ``ds_id``/``count``
pair (``canonical.inventory.<category>[<index>]``). Post-plan steps that must put an item in
the bag (sidecar restoration, displaced template gear) change one of those pairs; they never
add a write.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final, Literal

from saveconv.core.plans.conversion_plan import PatchWrite

# DS item IDs carry their category in the top nibble.
DS_CATEGORIES: Final[tuple[str, ...]] = (
    "weapon",
    "armor",
    "helmet",
    "accessory",
    "consumable",
    "key_item",
)
_MAX_COUNT: Final[int] = 99

type Placement = Literal["placed", "stacked", "held", "full", "not_written"]


def _pairs(writes: tuple[PatchWrite, ...], category: str) -> dict[int, dict[str, PatchWrite]]:
    pairs: dict[int, dict[str, PatchWrite]] = {}
    for write in writes:
        head, _, part = write.field.rpartition(".")
        if head.startswith(f"canonical.inventory.{category}[") and part in ("ds_id", "count"):
            index = int(head[head.index("[") + 1 : -1])
            pairs.setdefault(index, {})[part] = write
    return {index: pair for index, pair in pairs.items() if len(pair) == 2}


def _stacked(pair: dict[str, PatchWrite], count: int) -> tuple[dict[str, object], Placement]:
    current = pair["count"].value_preview
    assert isinstance(current, int)
    if current + count > _MAX_COUNT:
        return {}, "full"
    return {pair["count"].field: current + count}, "stacked"


def _free(
    pairs: dict[int, dict[str, PatchWrite]], item_id: int, count: int
) -> tuple[dict[str, object], Placement]:
    for _, pair in sorted(pairs.items()):
        if pair["ds_id"].value_preview == 0 and pair["count"].value_preview == 0:
            return {pair["ds_id"].field: item_id, pair["count"].field: count}, "placed"
    return {}, "full"


def place(
    writes: tuple[PatchWrite, ...], item_id: int, count: int, *, stack: bool
) -> tuple[tuple[PatchWrite, ...], Placement]:
    """Put ``count`` of ``item_id`` in the first free entry of its category.

    An entry already holding the item is ``held`` and left alone, unless ``stack`` adds the
    count to it (``full`` past 99). ``not_written`` means the plan does not write that
    category, ``full`` that no entry is free."""

    pairs = _pairs(writes, DS_CATEGORIES[item_id >> 12])
    if not pairs:
        return writes, "not_written"
    held = [pair for pair in pairs.values() if pair["ds_id"].value_preview == item_id]
    if held and not stack:
        return writes, "held"
    values, outcome = _stacked(held[0], count) if held else _free(pairs, item_id, count)
    return tuple(
        replace(write, value_preview=values[write.field]) if write.field in values else write
        for write in writes
    ), outcome
