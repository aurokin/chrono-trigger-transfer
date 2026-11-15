from __future__ import annotations

import pytest

from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite, PlanMeta
from saveconv.games.chrono_trigger.adapters.ds import (
    FILE_HEADER_MARKER_BYTES,
    MIN_FILE_SIZE,
    DsSaveAdapter,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.displaced_gear import (
    DISPLACED_REASON,
    keep_displaced_gear,
)
from saveconv.games.chrono_trigger.planners.ds_bag import place

_ARMOR = "canonical.characters.Crono.equipment.armor"


def _template(armor: int) -> ChronoTriggerIr:
    raw = bytearray(MIN_FILE_SIZE)
    raw[4 : 4 + len(FILE_HEADER_MARKER_BYTES)] = FILE_HEADER_MARKER_BYTES
    adapter = DsSaveAdapter()
    ir = adapter.extract_ir(adapter.parse(write_ds_slot_checksum(bytes(raw), 0)), 0)
    character = ir.canonical["characters"]["Crono"]
    character["equipment"] = {**character.get("equipment", {}), "armor": armor}
    return ir


def _write(field: str, value: int) -> PatchWrite:
    return PatchWrite("slot", field, 0x10, 2, "u16le", "test", value)


def _entry(index: int, item_id: int, count: int) -> tuple[PatchWrite, ...]:
    field = f"canonical.inventory.armor[{index}]"
    return _write(f"{field}.ds_id", item_id), _write(f"{field}.count", count)


def _plan(*writes: PatchWrite) -> ConversionPlan:
    meta = PlanMeta("chrono-trigger", "snes-raw", "ds-raw", "test", 0, 0)
    return ConversionPlan(meta=meta, writes=writes)


def _values(plan: ConversionPlan) -> dict[str, object]:
    return {write.field: write.value_preview for write in plan.writes}


def test_ds_only_gear_the_source_replaces_moves_into_the_bag() -> None:
    plan = _plan(_write(_ARMOR, 0x1005), *_entry(0, 0x1001, 1), *_entry(1, 0, 0))

    kept = keep_displaced_gear(plan, _template(0x1021))

    values = _values(kept)
    entry = "canonical.inventory.armor[1]"
    assert (values[f"{entry}.ds_id"], values[f"{entry}.count"]) == (0x1021, 1)
    assert kept.losses == ()


def test_displaced_gear_stacks_on_an_entry_holding_the_same_item() -> None:
    plan = _plan(_write(_ARMOR, 0x1005), *_entry(0, 0x1021, 2))

    kept = keep_displaced_gear(plan, _template(0x1021))

    assert _values(kept)["canonical.inventory.armor[0].count"] == 3


@pytest.mark.parametrize("armor", [0x1005, 0x1001, 0x1000])
def test_gear_left_in_place_or_shared_is_not_moved(armor: int) -> None:
    plan = _plan(_write(_ARMOR, 0x1005), _write("canonical.resources.gold", 5), *_entry(0, 0, 0))

    assert keep_displaced_gear(plan, _template(armor)) == plan


@pytest.mark.parametrize(
    "bag",
    [(), _entry(0, 0x1001, 1), _entry(0, 0x1021, 99)],
    ids=["unwritten", "full", "stack-over-99"],
)
def test_displaced_gear_without_room_is_reported(bag: tuple[PatchWrite, ...]) -> None:
    plan = _plan(_write(_ARMOR, 0x1005), *bag)

    kept = keep_displaced_gear(plan, _template(0x1021))

    assert kept.writes == plan.writes
    assert [(loss.field, loss.reason) for loss in kept.losses] == [
        ("canonical.inventory.ds_only[0x1021]", DISPLACED_REASON)
    ]


def test_place_leaves_a_held_item_alone_unless_stacking() -> None:
    writes = _entry(0, 0x1021, 1)

    assert place(writes, 0x1021, 1, stack=False) == (writes, "held")


def test_inherited_template_items_are_counted_without_a_byte_dump() -> None:
    from typing import cast

    from saveconv.games.chrono_trigger.inventory_state import InventoryState
    from saveconv.games.chrono_trigger.planners.loss_reporting import inherited_items

    plan = _plan()
    assert inherited_items(plan, _template(0x1005)) == plan
    template = _template(0x1021)
    state = cast(
        InventoryState, template.native["source"]["format_specific"]["inventory_validation"]
    )
    state["ds_only"] = [{"item_id": 0x1021, "count": 3, "index": 0}]
    summary = inherited_items(plan, template).preserved_target_features[0]
    assert summary.target_value_preview == {
        "bag_item_types": 1, "bag_pieces": 3, "equipped_pieces": 1,
    }
