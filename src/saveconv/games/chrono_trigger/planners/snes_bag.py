"""Keep the flat SNES bag's order across the DS category lists.

The capture is an ordered sequence of ordinary and key SNES item IDs, encoded
as hex to fit the sidecar's text value type. It contains no counts or empty
entries. Restoration only permutes ID/count pairs the return plan already owns.
The older ordinary-only capture keeps its original restoration semantics.
"""

from __future__ import annotations

from dataclasses import replace
from typing import cast

from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite, SidecarCapture
from saveconv.games.chrono_trigger.crosswalk import ds_to_snes_shared_item, snes_to_ds_item
from saveconv.games.chrono_trigger.inventory_state import InventoryState
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr

ORDER_FIELD = "canonical.inventory.snes_bag_order"
FULL_ORDER_FIELD = "canonical.inventory.snes_full_bag_order"
ORDER_FIELDS = frozenset((ORDER_FIELD, FULL_ORDER_FIELD))
_PREFIX = "canonical.inventory.native_items["


def capture_order(source: ChronoTriggerIr) -> tuple[SidecarCapture, ...]:
    """Capture all nonempty IDs in a validated SNES bag's physical slot order."""

    if source.meta["source"]["format"] != "snes-raw" or not source.meta["checksum_valid"]:
        return ()
    evidence = source.native["source"]["format_specific"].get("inventory_validation")
    if not isinstance(evidence, dict):
        return ()
    state = cast(InventoryState, evidence)
    if state["errors"]:
        return ()
    items = sorted((*state["ordinary"], *state["keys"]), key=lambda item: item["index"])
    order = bytes(item["item_id"] for item in items).hex()
    return (
        SidecarCapture(
            FULL_ORDER_FIELD,
            order,
            "",
            "DS category lists cannot represent the flat SNES bag order",
        ),
    )


def restore_order(
    plan: ConversionPlan, source: ChronoTriggerIr, order: str, *, include_keys: bool = False
) -> tuple[tuple[PatchWrite, ...], bool]:
    """Put surviving captured IDs first, then new IDs in returning DS order.

    Counts, membership and flags come entirely from planned writes. Opaque IDs,
    holes and every write outside selected ID/count pairs keep their positions.
    Only the full capture selects keys; older captures select ordinary items.
    """

    if plan.meta.target_format != "snes-raw":
        return plan.writes, False
    by_field = {write.field: write for write in plan.writes}
    ids = [
        write
        for write in plan.writes
        if write.field.startswith(_PREFIX) and write.field.endswith(".snes_id")
    ]
    if not ids or any(
        write.field.removesuffix("snes_id") + "count" not in by_field for write in ids
    ):
        return plan.writes, False
    selected = [write for write in ids if _included(cast(int, write.value_preview), include_keys)]
    pairs = [
        (
            cast(int, write.value_preview),
            by_field[write.field.removesuffix("snes_id") + "count"].value_preview,
        )
        for write in selected
    ]
    # The default reverse planner sorts IDs; read the DS projection explicitly so
    # newly acquired items still follow the returning DS category/list order.
    state = cast(InventoryState, source.native["source"]["format_specific"]["inventory_validation"])
    priority = dict.fromkeys(
        (
            *bytes.fromhex(order),
            *(item["item_id"] for item in state["ordinary"]),
            *(
                mapped.ds_id
                for item in state["keys"]
                if (mapped := ds_to_snes_shared_item(item["item_id"])) is not None
            ),
            *(item_id for item_id, _ in pairs),
        )
    )
    ranks = {item_id: index for index, item_id in enumerate(priority)}
    pairs.sort(key=lambda pair: ranks[pair[0]])
    values: dict[str, object] = {}
    for write, (item_id, count) in zip(selected, pairs, strict=True):
        values[write.field] = item_id
        values[write.field.removesuffix("snes_id") + "count"] = count
    return tuple(
        replace(write, value_preview=values[write.field]) if write.field in values else write
        for write in plan.writes
    ), True


def _included(item_id: int, include_keys: bool) -> bool:
    item = snes_to_ds_item(item_id)
    return item is not None and (include_keys or item.category != "key_item")
