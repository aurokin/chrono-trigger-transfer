"""Place one DS item into the DS bag writes a plan already makes.

The inventory planners write every entry of each DS category array as a ``ds_id``/``count``
pair (``canonical.inventory.<category>[<index>]``). Post-plan steps that must put an item in
the bag (sidecar restoration, displaced template gear) change one of those pairs; they never
add a write, except that campaign restoration can explicitly fill a preserved key entry.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final, Literal

from saveconv.core.plans.conversion_plan import PatchWrite
from saveconv.games.chrono_trigger.inventory_layout import (
    INVENTORY_ENTRY_SIZE,
    KEY_ITEMS_MAX,
    KEY_ITEMS_OFFSET,
)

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

type Placement = Literal["placed", "stacked", "replaced", "held", "full", "not_written"]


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

    An entry already holding the captured count is ``held``. Otherwise its count is
    replaced (capped at 99), unless ``stack`` adds the count to it (``full`` past 99).
    ``not_written`` means the plan does not write that category, ``full`` that no entry is free."""

    pairs = _pairs(writes, DS_CATEGORIES[item_id >> 12])
    if not pairs:
        return writes, "not_written"
    held = [pair for pair in pairs.values() if pair["ds_id"].value_preview == item_id]
    if held and not stack:
        count = min(count, _MAX_COUNT)
        if held[0]["count"].value_preview == count:
            return writes, "held"
        values, outcome = {held[0]["count"].field: count}, "replaced"
    else:
        values, outcome = _stacked(held[0], count) if held else _free(pairs, item_id, count)
    return tuple(
        replace(write, value_preview=values[write.field]) if write.field in values else write
        for write in writes
    ), outcome


def place_preserved_key(
    writes: tuple[PatchWrite, ...], template_slot: bytes, item_id: int, count: int
) -> tuple[tuple[PatchWrite, ...], Placement]:
    """Plan only changed ID/count bytes in an otherwise equivalent campaign key list.

    Seed entries from the template and overlay earlier restorations so successive captured
    keys cannot claim the same hole. Opaque flags and every other entry remain untouched.
    """

    existing = {write.field: write for write in writes}
    pairs: list[PatchWrite] = []
    for index in range(KEY_ITEMS_MAX):
        offset = KEY_ITEMS_OFFSET + index * INVENTORY_ENTRY_SIZE
        for part, delta, length, encoding in (("ds_id", 0, 2, "u16le"), ("count", 2, 1, "u8")):
            field = f"canonical.inventory.key_item[{index}].{part}"
            value = int.from_bytes(
                template_slot[offset + delta : offset + delta + length], "little"
            )
            pairs.append(existing.get(field, PatchWrite(
                "slot", field, offset + delta, length, encoding, "campaign_story", value
            )))
    restored, status = place(tuple(pairs), item_id, count, stack=False)
    changes = {after.field: after for before, after in zip(pairs, restored, strict=True)
               if before != after}
    return (
        *(changes.pop(write.field, write) for write in writes),
        *changes.values(),
    ), status


def without_template_exclusives(
    writes: tuple[PatchWrite, ...], template_slot: bytes | None
) -> tuple[PatchWrite, ...]:
    """A bound returning lineage owns its DS-only bag, including an empty captured set.

    Remove template-only entries before adding captures. Campaign key lists may otherwise
    be preserved, so explicitly clear only their DS-only ID/count bytes.
    """
    from saveconv.games.chrono_trigger.inventory_state import ds_exclusive

    values: dict[str, int] = {}
    for category in DS_CATEGORIES:
        for pair in _pairs(writes, category).values():
            item = pair["ds_id"].value_preview
            if isinstance(item, int) and ds_exclusive(item, category):
                values.update({write.field: 0 for write in pair.values()})
    cleared = tuple(replace(w, value_preview=values.get(w.field, w.value_preview)) for w in writes)
    if template_slot is None or _pairs(writes, "key_item"):
        return cleared
    extra: list[PatchWrite] = []
    for index in range(KEY_ITEMS_MAX):
        offset = KEY_ITEMS_OFFSET + index * INVENTORY_ENTRY_SIZE
        item = int.from_bytes(template_slot[offset : offset + 2], "little")
        if ds_exclusive(item, "key_item"):
            for part, delta, length, encoding in (("ds_id", 0, 2, "u16le"), ("count", 2, 1, "u8")):
                extra.append(PatchWrite(
                    "slot", f"canonical.inventory.key_item[{index}].{part}",
                    offset + delta, length, encoding, "campaign_story", 0,
                ))
    return (*cleared, *extra)
