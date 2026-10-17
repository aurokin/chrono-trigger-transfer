from __future__ import annotations

import pytest

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanMeta,
    SidecarCapture,
    SidecarValue,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    FILE_SIZE,
    GOLD_OFFSET,
    NAME_AREA_OFFSET,
    SnesSaveAdapter,
    encode_snes_name,
    write_snes_checksums,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.sidecar_restore import apply_sidecar_restoration

_FROG = "canonical.names.characters.Frog"


def _source() -> ChronoTriggerIr:
    raw = bytearray(FILE_SIZE)
    for index, name in enumerate(("Crono", "Marle", "Lucca", "Robo", "Frog", "Ayla", "Magus")):
        start = NAME_AREA_OFFSET + index * 6
        raw[start : start + 6] = encode_snes_name(name)
    raw[GOLD_OFFSET : GOLD_OFFSET + 3] = (0xFFFFFF).to_bytes(3, "little")
    adapter = SnesSaveAdapter()
    return adapter.extract_ir(adapter.parse(write_snes_checksums(bytes(raw))), 0)


def _plan(*writes: PatchWrite) -> ConversionPlan:
    return ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile="test",
            source_slot=0,
            target_slot=0,
        ),
        writes=writes,
    )


def _write(field: str, encoding: str, length: int, value: SidecarValue) -> PatchWrite:
    return PatchWrite("slot", field, 0x10, length, encoding, "test", value)


def test_restoration_replaces_only_the_bound_write_value() -> None:
    gold = _write("canonical.resources.gold", "u32le", 4, 0xFFFFFF)
    name = _write(_FROG, "ds_name", 10, "Frog")
    plan = apply_sidecar_restoration(
        _plan(gold, name),
        source=_source(),
        entries=(SidecarCapture("canonical.resources.gold", 20_000_000, 0xFFFFFF, "clamped"),),
    )

    assert plan.writes == (
        _write("canonical.resources.gold", "u32le", 4, 20_000_000),
        name,
    )
    assert plan.sidecar_restorations[0].status == "restored"


@pytest.mark.parametrize(
    ("entry", "writes", "status"),
    [
        (SidecarCapture("canonical.party.active", "x", "y", "r"), (), "unsupported_field"),
        (SidecarCapture(_FROG, "\uff26", "Frog", "r"), (), "not_written"),
        (SidecarCapture(_FROG, "\uff26", "Toad", "r"), (), "played_value_kept"),
        # Same text but a different type is not the exported value.
        (
            SidecarCapture("canonical.resources.gold", 1, str(0xFFFFFF), "r"),
            (),
            "played_value_kept",
        ),
        (
            SidecarCapture(_FROG, "\u00e9\u00e9", "Frog", "r"),
            (_write(_FROG, "ds_name", 10, "Frog"),),
            "unrepresentable",
        ),
        (
            SidecarCapture(_FROG, "ABCDEFGHIJK", "Frog", "r"),
            (_write(_FROG, "ds_name", 10, "Frog"),),
            "unrepresentable",
        ),
        (
            SidecarCapture(_FROG, "\uff26", "Frog", "r"),
            (_write(_FROG, "snes_text", 6, "Frog"),),
            "unrepresentable",
        ),
        (
            SidecarCapture(_FROG, "Kaeru", "Frog", "r"),
            (_write(_FROG, "u8", 1, 0),),
            "unrepresentable",
        ),
        (
            SidecarCapture("canonical.resources.gold", "lots", 0xFFFFFF, "r"),
            (_write("canonical.resources.gold", "u24le", 3, 0xFFFFFF),),
            "unrepresentable",
        ),
        (
            SidecarCapture("canonical.resources.gold", 0x1000000, 0xFFFFFF, "r"),
            (_write("canonical.resources.gold", "u24le", 3, 0xFFFFFF),),
            "unrepresentable",
        ),
        (
            SidecarCapture("canonical.resources.gold", 1, 0xFFFFFF, "r"),
            (_write("canonical.resources.gold", "opaque", 3, 0xFFFFFF),),
            "unrepresentable",
        ),
    ],
)
def test_restoration_keeps_planned_value_when_entry_cannot_be_restored(
    entry: SidecarCapture, writes: tuple[PatchWrite, ...], status: str
) -> None:
    plan = apply_sidecar_restoration(_plan(*writes), source=_source(), entries=(entry,))

    assert plan.writes == writes
    assert plan.sidecar_restorations[0].status == status


def test_snes_text_restoration_accepts_encodable_name() -> None:
    write = _write(_FROG, "snes_text", 6, "Frog")
    plan = apply_sidecar_restoration(
        _plan(write),
        source=_source(),
        entries=(SidecarCapture(_FROG, "A...", "Frog", "r"),),
    )

    assert plan.writes[0].value_preview == "A..."


def _entry_pair(category: str, index: int, item_id: int, count: int) -> tuple[PatchWrite, ...]:
    return (
        _write(f"canonical.inventory.{category}[{index}].ds_id", "u16le", 2, item_id),
        _write(f"canonical.inventory.{category}[{index}].count", "u8", 1, count),
    )


def _ds_only(item_id: int, count: int) -> SidecarCapture:
    return SidecarCapture(f"canonical.inventory.ds_only[0x{item_id:04X}]", count, 0, "DS-only")


def _values(plan: ConversionPlan) -> dict[str, object]:
    return {write.field: write.value_preview for write in plan.writes}


def test_a_ds_only_item_returns_to_the_first_free_entry_of_its_category() -> None:
    writes = (
        _write(_FROG, "snes_text", 6, "Frog"),
        *_entry_pair("consumable", 0, 0x4001, 7),
        *_entry_pair("consumable", 1, 0, 0),
    )

    plan = apply_sidecar_restoration(
        _plan(*writes), source=_source(), entries=(_ds_only(0x4020, 3),)
    )

    values = _values(plan)
    entry = "canonical.inventory.consumable[1]"
    assert (values[f"{entry}.ds_id"], values[f"{entry}.count"]) == (0x4020, 3)
    assert plan.sidecar_restorations[0].status == "restored"


@pytest.mark.parametrize(
    ("writes", "status", "reason"),
    [
        ((), "not_written", "does not write this inventory"),
        (_entry_pair("key_item", 0, 0x5020, 1), "not_written", "already holds"),
        (_entry_pair("key_item", 0, 0x5001, 1), "unrepresentable", "no free entry"),
    ],
)
def test_a_ds_only_item_that_cannot_return_is_reported(
    writes: tuple[PatchWrite, ...], status: str, reason: str
) -> None:
    plan = apply_sidecar_restoration(
        _plan(*writes), source=_source(), entries=(_ds_only(0x5020, 1),)
    )

    restoration = plan.sidecar_restorations[0]
    assert restoration.status == status and reason in restoration.reason
    assert plan.writes == writes
