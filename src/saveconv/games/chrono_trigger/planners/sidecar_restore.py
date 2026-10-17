"""Return-trip restoration of sidecar values into already planned writes.

Restoration never adds a write. It may only replace the value of a write that
the returning plan already owns, and only when the returning save still holds
the exact value that was exported. A differing value means the player changed
the field on the other platform, so the played value wins.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import cast

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    SidecarCapture,
    SidecarRestoration,
    SidecarRestorationStatus,
    SidecarValue,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    CHARACTER_NAMES,
    TIMER_MAX_SECONDS,
    SnesAdapterError,
    encode_snes_name,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr

_IrGetter = Callable[[ChronoTriggerIr], object]


def _character_name(name: str) -> _IrGetter:
    return lambda ir: cast(dict[str, str | None], ir.canonical["names"]["characters"])[name]


def _timer_seconds(ir: ChronoTriggerIr) -> object:
    timer = ir.canonical["progress"]["timer"]
    return None if timer is None else timer.get("seconds")


# Restorable field -> (returning-save value, plan write fields that carry it).
_RESTORABLE: dict[str, tuple[_IrGetter, tuple[str, ...]]] = {
    **{
        f"canonical.names.characters.{name}": (
            _character_name(name),
            (f"canonical.names.characters.{name}",),
        )
        for name in CHARACTER_NAMES
    },
    "canonical.names.epoch": (
        lambda ir: ir.canonical["names"]["epoch"],
        ("canonical.names.epoch",),
    ),
    "canonical.resources.gold": (
        lambda ir: ir.canonical["resources"]["gold"],
        ("canonical.resources.gold",),
    ),
    "canonical.resources.save_count": (
        lambda ir: ir.canonical["resources"]["save_count"],
        ("canonical.resources.save_count",),
    ),
    "canonical.progress.timer": (
        _timer_seconds,
        ("canonical.progress.timer", "canonical.progress.timer_mirror"),
    ),
}

_INTEGER_LIMITS = {
    "u8": 0xFF,
    "u16le": 0xFFFF,
    "u24le": 0xFFFFFF,
    "u32le": 0xFFFFFFFF,
    "snes_timer": TIMER_MAX_SECONDS,
}


def _fits(write: PatchWrite, value: SidecarValue) -> bool:
    """Return whether the target encoding of ``write`` can hold ``value``."""

    if isinstance(value, str):
        if write.encoding == "snes_text":
            try:
                encode_snes_name(value, length=write.length)
            except SnesAdapterError:
                return False
            return True
        if write.encoding in {"ds_name", "shift_jis"}:
            try:
                return len(value.encode("shift_jis")) <= write.length
            except UnicodeEncodeError:
                return False
        return False
    limit = _INTEGER_LIMITS.get(write.encoding)
    return limit is not None and 0 <= value <= limit


_DS_ONLY_PREFIX = "canonical.inventory.ds_only["
_DS_CATEGORIES = ("weapon", "armor", "helmet", "accessory", "consumable", "key_item")


def _restore_ds_only(
    plan: ConversionPlan, entry: SidecarCapture
) -> tuple[tuple[PatchWrite, ...], SidecarRestorationStatus, str]:
    """Put a DS-only item left out on SNES back into the first empty entry of its category.

    The SNES save can never hold the item, so the binding is always intact. The return plan
    already writes every entry of the category; restoration only changes an empty pair."""

    item_id = int(entry.field[len(_DS_ONLY_PREFIX) : -1], 16)
    category = _DS_CATEGORIES[item_id >> 12]
    entries: dict[int, dict[str, PatchWrite]] = {}
    for write in plan.writes:
        head, _, part = write.field.rpartition(".")
        if head.startswith(f"canonical.inventory.{category}[") and part in ("ds_id", "count"):
            index = int(head[head.index("[") + 1 : -1])
            entries.setdefault(index, {})[part] = write
    if not entries:
        return plan.writes, "not_written", "the returning plan does not write this inventory"
    held = [pair["ds_id"].value_preview for pair in entries.values() if "ds_id" in pair]
    if item_id in held:
        return plan.writes, "not_written", "the destination already holds this DS-only item"
    free = [
        index
        for index, pair in sorted(entries.items())
        if len(pair) == 2 and pair["ds_id"].value_preview == 0 and pair["count"].value_preview == 0
    ]
    if not free:
        return plan.writes, "unrepresentable", "no free entry in the item's DS category"
    pair = entries[free[0]]
    values = {pair["ds_id"].field: item_id, pair["count"].field: entry.original_value}
    writes = tuple(
        replace(write, value_preview=values[write.field]) if write.field in values else write
        for write in plan.writes
    )
    return writes, "restored", "DS-only item returned to the first free entry of its category"


def _restore_entry(
    plan: ConversionPlan,
    source: ChronoTriggerIr,
    entry: SidecarCapture,
) -> tuple[tuple[PatchWrite, ...], SidecarRestoration]:
    def outcome(
        status: SidecarRestorationStatus, returning: object, reason: str
    ) -> SidecarRestoration:
        return SidecarRestoration(
            field=entry.field,
            status=status,
            original_value=entry.original_value,
            exported_value=entry.exported_value,
            returning_value=returning,
            reason=reason,
        )

    if entry.field.startswith(_DS_ONLY_PREFIX):
        writes, status, reason = _restore_ds_only(plan, entry)
        return writes, outcome(status, 0, reason)
    restorable = _RESTORABLE.get(entry.field)
    if restorable is None:
        return plan.writes, outcome("unsupported_field", None, "field is not restorable")
    getter, write_fields = restorable
    returning = getter(source)
    if returning != entry.exported_value or type(returning) is not type(entry.exported_value):
        return plan.writes, outcome(
            "played_value_kept",
            returning,
            "returning save no longer holds the exported value; the played value wins",
        )
    targets = [write for write in plan.writes if write.field in write_fields]
    if not targets:
        return plan.writes, outcome(
            "not_written",
            returning,
            "the returning plan does not write this field; target bytes stay unchanged",
        )
    if not all(_fits(write, entry.original_value) for write in targets):
        return plan.writes, outcome(
            "unrepresentable",
            returning,
            "the original value does not fit the target encoding",
        )
    writes = tuple(
        replace(write, value_preview=entry.original_value)
        if write.field in write_fields
        else write
        for write in plan.writes
    )
    return writes, outcome(
        "restored",
        returning,
        "returning save still holds the exported value; original value restored",
    )


def apply_sidecar_restoration(
    plan: ConversionPlan,
    *,
    source: ChronoTriggerIr,
    entries: tuple[SidecarCapture, ...],
) -> ConversionPlan:
    """Offer bound sidecar entries to a return-trip plan and record each outcome.

    Callers must first confirm that the sidecar belongs to this return trip
    (game, platforms, exported slot and lineage); this function only decides per
    field. A restored field now carries its original value, so this hop's
    capture and derivation assumption for it no longer describe the export and
    are dropped; the next sidecar then reflects what was actually written.
    """

    restorations: list[SidecarRestoration] = []
    for entry in entries:
        writes, restoration = _restore_entry(plan, source, entry)
        plan = replace(plan, writes=writes)
        restorations.append(restoration)
    restored = {item.field for item in restorations if item.status == "restored"}
    return replace(
        plan,
        sidecar_restorations=plan.sidecar_restorations + tuple(restorations),
        sidecar_captures=tuple(
            item for item in plan.sidecar_captures if item.field not in restored
        ),
        assumptions=tuple(item for item in plan.assumptions if item.field not in restored),
    )
