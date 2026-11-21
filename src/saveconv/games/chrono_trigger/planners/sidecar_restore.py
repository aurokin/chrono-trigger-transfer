"""Return-trip restoration of sidecar values into already planned writes.

Scalar restoration only replaces the value of a write that
the returning plan already owns, and only when the returning save still holds
the exact value that was exported. A differing value means the player changed
the field on the other platform, so the played value wins.

Bag-order restoration only permutes planned item/count pairs; returning
membership and counts always win, even when the DS bag changed after export.

When the returning save began New Game+ after the export, each entry follows what the
game's own New Game+ start does: the play clock, gold and Blackbird stash are reset and
DS-only quest items removed, so those captures are left out; worn gear moves to the bag,
so captured DS-only gear returns there instead of to the character.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import cast

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanLoss,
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
from saveconv.games.chrono_trigger.crosswalk import EMPTY_EQUIPMENT
from saveconv.games.chrono_trigger.ds_names import encode_name
from saveconv.games.chrono_trigger.equipment_stats import DERIVED_FIELDS, INPUT_FIELDS, derive
from saveconv.games.chrono_trigger.ir import CharacterCanonicalDict, ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.confiscation_stash import FLAG_EVENT, live, returned
from saveconv.games.chrono_trigger.planners.ds_bag import Placement, place, place_preserved_key
from saveconv.games.chrono_trigger.planners.ds_cycle import REMOVED_AT_START
from saveconv.games.chrono_trigger.planners.snes_bag import (
    FULL_ORDER_FIELD,
    ORDER_FIELDS,
    restore_order,
)
from saveconv.games.chrono_trigger.sidecar_lineage import NEW_CYCLE_REASON
from saveconv.games.chrono_trigger.story_state import EVENTS_OFFSET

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
        if "\x00" in value:
            return False
        if write.encoding in {"snes_text", "snes_jp_text"}:
            try:
                encode_snes_name(
                    value,
                    length=write.length,
                    version=("japan" if write.encoding == "snes_jp_text" else "usa"),
                )
            except SnesAdapterError:
                return False
            return True
        if write.encoding in {"ds_name", "shift_jis"}:
            try:
                encoded = (
                    encode_name(value) if write.encoding == "ds_name" else value.encode("shift_jis")
                )
                return len(encoded) <= write.length
            except UnicodeEncodeError:
                return False
        return False
    limit = _INTEGER_LIMITS.get(write.encoding)
    return limit is not None and 0 <= value <= limit


_DS_ONLY_PREFIX = "canonical.inventory.ds_only["
_DS_ONLY_OUTCOMES: dict[Placement, tuple[SidecarRestorationStatus, str]] = {
    "placed": ("restored", "DS-only item returned to the first free entry of its category"),
    "stacked": ("restored", "DS-only item returned to the first free entry of its category"),
    "replaced": ("restored", "DS-only item count replaced with the captured source count"),
    "held": ("not_written", "the destination already holds this DS-only item"),
    "full": ("unrepresentable", "no free entry in the item's DS category"),
    "not_written": ("not_written", "the returning plan does not write this inventory"),
}


def _restore_ds_only(
    plan: ConversionPlan, entry: SidecarCapture, key_template: bytes | None
) -> tuple[tuple[PatchWrite, ...], SidecarRestorationStatus, str]:
    """Put a DS-only item left out on SNES back into the first empty entry of its category.

    The SNES save can never hold the item, so the binding is always intact. The return plan
    owns the category. Campaign keys can also fill a hole in a preserved equivalent list."""

    item_id = int(entry.field[len(_DS_ONLY_PREFIX) : -1], 16)
    writes, placement = place(plan.writes, item_id, cast(int, entry.original_value), stack=False)
    if placement in ("not_written", "full") and item_id >> 12 == 5 and key_template is not None:
        writes, placement = place_preserved_key(
            plan.writes, key_template, item_id, cast(int, entry.original_value)
        )
    status, reason = _DS_ONLY_OUTCOMES[placement]
    return writes, status, reason


_GEAR_SLOTS = ("weapon", "armor", "helmet", "accessory")


def _gear_field(field: str) -> tuple[str, str] | None:
    """The character and slot of a ``canonical.characters.<name>.equipment.<slot>`` field."""

    parts = field.split(".")
    if len(parts) != 5 or parts[:2] != ["canonical", "characters"] or parts[3] != "equipment":
        return None
    name, slot = parts[2], parts[4]
    return (name, slot) if name in CHARACTER_NAMES and slot in _GEAR_SLOTS else None


def _restore_gear(
    plan: ConversionPlan, source: ChronoTriggerIr, entry: SidecarCapture, name: str, slot: str
) -> tuple[tuple[PatchWrite, ...], SidecarRestorationStatus, object, str]:
    """Re-equip DS-only gear unequipped on SNES, if the slot is still empty there, and
    recompute the character's menu-derived stats as the DS equip routine does."""

    character = cast(CharacterCanonicalDict, source.canonical["characters"][name])
    returning = character.get("equipment", {}).get(slot)
    if returning != entry.exported_value:
        writes, placement = place(plan.writes, cast(int, entry.original_value), 1, stack=True)
        if placement in ("placed", "stacked"):
            return writes, "restored", returning, (
                "the slot was re-equipped; played gear kept and captured DS-only "
                "piece returned to bag"
            )
        return plan.writes, "unrepresentable", returning, (
            "the slot was re-equipped; no DS bag capacity for the captured DS-only piece"
        )
    prefix = f"canonical.characters.{name}."
    values = {
        field: write.value_preview
        for write in plan.writes
        if (field := write.field.removeprefix(prefix)) != write.field
    }
    needed = (*INPUT_FIELDS, *DERIVED_FIELDS, "current_hp")
    if not all(isinstance(values.get(field), int) for field in needed):
        return plan.writes, "not_written", returning, (
            "the returning plan does not write this character's gear and stats"
        )
    inputs = {field: cast(int, values[field]) for field in needed}
    inputs[f"equipment.{slot}"] = cast(int, entry.original_value)
    derived: dict[str, int] = derive(name, inputs, "ds")
    derived["current_hp"] = min(inputs["current_hp"], derived["max_hp"])
    derived[f"equipment.{slot}"] = inputs[f"equipment.{slot}"]
    writes = tuple(
        replace(write, value_preview=derived[field])
        if (field := write.field.removeprefix(prefix)) in derived and field != write.field
        else write
        for write in plan.writes
    )
    return writes, "restored", returning, "DS-only gear re-equipped; derived stats recomputed"


_STASH_PREFIX = "canonical.progress.blackbird_stash["


def _restore_stash(
    plan: ConversionPlan,
    entry: SidecarCapture,
    template: bytes | None,
    exported_flags: int | None,
) -> tuple[tuple[PatchWrite, ...], SidecarRestorationStatus, object, str]:
    """Return a DS-only Blackbird stash piece that SNES left empty, while the returning
    plan still writes that piece as empty.

    The stash keeps its pieces after the restore, so the piece always goes back there. If
    the gear was still confiscated at export (``exported_flags``, event 0x0BA of the bound
    sidecar's source) and has been given back on SNES since, the restore equipped an empty
    slot instead, so the piece also goes to the first free bag entry of its category (who
    holds that party slot afterwards is unknown, and weapons are character-specific). A
    restore that happened before export already left the piece in the source's bag or
    gear, which return separately."""

    part = entry.field.rpartition(".")[2]
    targets = [write for write in plan.writes if write.field == entry.field]
    if not targets:
        return plan.writes, "not_written", None, "the returning plan does not write the stash"
    returning = targets[0].value_preview
    if returning != EMPTY_EQUIPMENT[part][1]:
        return plan.writes, "played_value_kept", returning, (
            "the stash piece changed on the other platform; the played value wins"
        )
    writes = tuple(
        replace(write, value_preview=entry.original_value) if write.field == entry.field else write
        for write in plan.writes
    )
    given_back_on_snes = (
        exported_flags is not None and live(exported_flags) and _stash_returned(writes, template)
    )
    if not given_back_on_snes:
        return writes, "restored", returning, "DS-only stash piece returned to the Blackbird stash"
    writes, placement = place(writes, cast(int, entry.original_value), 1, stack=True)
    if placement not in ("placed", "stacked"):
        return plan.writes, "unrepresentable", returning, (
            "the gear was given back on SNES and the DS bag has no free entry for the piece"
        )
    return writes, "restored", returning, (
        "the gear was given back on SNES; the DS-only stash piece returned to the stash and "
        "the first free bag entry of its category"
    )


def _stash_returned(writes: tuple[PatchWrite, ...], template: bytes | None) -> bool:
    """Whether the output's event 0x0BA says the Blackbird restore has happened."""

    offset = EVENTS_OFFSET["ds-raw"] + FLAG_EVENT
    write = next((w for w in writes if w.offset == offset and w.length == 1), None)
    flags = write.value_preview if write is not None else None
    if flags is None and template is not None:
        flags = template[offset]
    return isinstance(flags, int) and returned(flags)


_RESET_SCALARS: dict[str, str] = {
    "canonical.progress.timer": "New Game+ restarts the play clock",
    "canonical.resources.gold": "New Game+ resets gold",
}


def _to_bag(
    plan: ConversionPlan, item: int, reason: str
) -> tuple[tuple[PatchWrite, ...], SidecarRestorationStatus, str]:
    writes, placement = place(plan.writes, item, 1, stack=True)
    if placement in ("placed", "stacked"):
        return writes, "restored", reason
    return plan.writes, "unrepresentable", "no DS bag capacity for the captured DS-only piece"


def _new_cycle_entry(
    plan: ConversionPlan, entry: SidecarCapture, exported_stash_flags: int | None
) -> tuple[tuple[PatchWrite, ...], SidecarRestorationStatus, str] | None:
    """The outcome of an entry the returning save's later New Game+ start changed, or
    ``None`` when the entry restores as in the same cycle."""

    if entry.field in _RESET_SCALARS:
        return plan.writes, "not_written", f"{NEW_CYCLE_REASON}; {_RESET_SCALARS[entry.field]}"
    if entry.field.startswith(_DS_ONLY_PREFIX):
        if int(entry.field[len(_DS_ONLY_PREFIX) : -1], 16) in REMOVED_AT_START:
            return plan.writes, "not_written", (
                f"{NEW_CYCLE_REASON}; the DS New Game+ start removes this item"
            )
        return None
    if _gear_field(entry.field):
        return _to_bag(plan, cast(int, entry.original_value), (
            "New Game+ started after the export and moves worn gear to the bag; "
            "the DS-only piece returned to the bag"
        ))
    if entry.field.startswith(_STASH_PREFIX):
        if exported_stash_flags is not None and live(exported_stash_flags):
            return _to_bag(plan, cast(int, entry.original_value), (
                "the confiscated gear was given back before New Game+ started; "
                "the DS-only piece returned to the bag"
            ))
        return plan.writes, "not_written", f"{NEW_CYCLE_REASON}; New Game+ clears the stash"
    return None


def _restore_entry(
    plan: ConversionPlan,
    source: ChronoTriggerIr,
    entry: SidecarCapture,
    key_template: bytes | None,
    exported_stash_flags: int | None,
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

    if entry.field in ORDER_FIELDS:
        writes, written = restore_order(
            plan, source, cast(str, entry.original_value),
            include_keys=entry.field == FULL_ORDER_FIELD,
        )
        return writes, outcome(
            "restored" if written else "not_written", None,
            "SNES bag order restored for surviving items; returning counts and membership kept"
            if written else "the returning plan does not write the SNES bag",
        )
    if entry.field.startswith(_DS_ONLY_PREFIX):
        writes, status, reason = _restore_ds_only(plan, entry, key_template)
        return writes, outcome(status, 0, reason)
    if entry.field.startswith(_STASH_PREFIX):
        writes, status, returning, reason = _restore_stash(
            plan, entry, key_template, exported_stash_flags
        )
        return writes, outcome(status, returning, reason)
    if gear := _gear_field(entry.field):
        writes, status, returning, reason = _restore_gear(plan, source, entry, *gear)
        return writes, outcome(status, returning, reason)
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
    key_template: bytes | None = None,
    exported_stash_flags: int | None = None,
    new_cycle: bool = False,
) -> ConversionPlan:
    """Offer bound sidecar entries to a return-trip plan and record each outcome.

    Callers must first confirm that the sidecar belongs to this return trip
    (game, platforms, exported slot and lineage); this function only decides per
    field. A restored field now carries its original value, so this hop's
    capture and derivation assumption for it no longer describe the export and
    are dropped; the next sidecar then reflects what was actually written.
    ``exported_stash_flags`` is event 0x0BA of the sidecar's source record, when the
    sidecar has one; without it no Blackbird stash piece is added to the bag.
    ``new_cycle`` says that the returning save began New Game+ after the export.
    """

    # Only campaign ownership permits adding writes to a preserved equivalent key list.
    if "campaign_story" not in plan.owned_field_groups:
        key_template = None
    restorations: list[SidecarRestoration] = []
    # A full capture takes precedence if a document also carries the older projection.
    ordered = sorted(entries, key=lambda item: (
        not item.field.startswith(_DS_ONLY_PREFIX), item.field == FULL_ORDER_FIELD
    ))
    for entry in ordered:
        changed = _new_cycle_entry(plan, entry, exported_stash_flags) if new_cycle else None
        if changed is not None:
            writes, status, reason = changed
            restoration = SidecarRestoration(
                entry.field, status, entry.original_value, entry.exported_value, None, reason
            )
        else:
            writes, restoration = _restore_entry(
                plan, source, entry, key_template, exported_stash_flags
            )
        plan = replace(plan, writes=writes)
        restorations.append(restoration)
    restored = {item.field for item in restorations if item.status == "restored"}
    return replace(
        plan,
        sidecar_restorations=plan.sidecar_restorations + tuple(restorations),
        losses=plan.losses + tuple(
            PlanLoss(item.field, "lossy", item.reason, item.original_value)
            for item in restorations if item.status == "unrepresentable"
        ),
        sidecar_captures=tuple(
            item for item in plan.sidecar_captures if item.field not in restored
        ),
        assumptions=tuple(item for item in plan.assumptions if item.field not in restored),
    )
