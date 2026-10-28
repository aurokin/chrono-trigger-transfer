"""Bounded lost-value restoration after played-return identity and cycle checks."""

from dataclasses import replace
from unicodedata import normalize

from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite, SidecarRestoration
from saveconv.core.sidecars.document import SidecarError
from saveconv.games.chrono_trigger.adapters import ds
from saveconv.games.chrono_trigger.adapters.steam import SteamPayloadAdapter
from saveconv.games.chrono_trigger.ds_names import decode_name
from saveconv.games.chrono_trigger.planners.ds_cycle import HISTORY_REGIONS
from saveconv.games.chrono_trigger.steam_cycle import ending_count, generation_field
from saveconv.games.chrono_trigger.steam_exclusive import ds_exclusive_values, steam_arena_writes
from saveconv.games.chrono_trigger.steam_layout import FORMAT_ID
from saveconv.games.chrono_trigger.steam_masks import PORT_OWNERSHIP, merge_mask
from saveconv.games.chrono_trigger.steam_story import port_return_fields
from saveconv.games.chrono_trigger.writers.steam_payload_writer import SteamPayloadWriter

GROUP = "steam_played_return_experimental"
# These history bitsets have no mapped Steam counterpart. Arena and extended
# script restoration use the separate policies below.
_HISTORY = {
    **HISTORY_REGIONS,
    "extras_unlocks": (0x20AC, 6),
    "music_history": (0x20B2, 9),
    "tech_registry": (0x20BB, 15),
    "item_registry": (0x20CA, 44),
    "extras_endings": (0x20F6, 3),
    "bestiary": (0x20F9, 48),
}


def _outcome(
    field: str, original: str, exported: str, returning: str, *, fits: bool = True
) -> SidecarRestoration:
    same = returning == exported
    return SidecarRestoration(
        field,
        "played_value_kept" if not same else "restored" if fits else "unrepresentable",
        original,
        exported,
        returning,
        "Returning name changed; played value wins"
        if not same
        else "Original name bytes restored under the unchanged exported name"
        if fits
        else "Original repeated name does not fit the target's individual UTF-8 byte length",
    )


def restore_ds_values(
    plan: ConversionPlan, original: bytes, exported: bytes, returning: bytes, output: bytes
) -> tuple[ConversionPlan, bytes]:
    """Restore captured DS names, history and Arena state after continuation checks."""
    before = SteamPayloadAdapter().parse(exported)
    after = SteamPayloadAdapter().parse(returning)
    replacements: dict[int, tuple[str, int]] = {}
    outcomes: list[SidecarRestoration] = []
    for i, field in enumerate((*ds.CHARACTER_NAMES, "epoch")):
        start = 0xC98 + i * 16
        label = (
            "canonical.names.epoch" if field == "epoch" else f"canonical.names.characters.{field}"
        )
        outcomes.append(
            _outcome(label, original[start : start + 16].hex(), before.names[i], after.names[i])
        )
        if before.names[i] == after.names[i]:
            replacements.update(
                (start + j, (label, value)) for j, value in enumerate(original[start : start + 16])
            )
    for name, (start, size) in _HISTORY.items():
        field = f"canonical.ds_history.{name}"
        replacements.update(
            (offset, (field, output[offset] | original[offset]))
            for offset in range(start, start + size)
            if output[offset] | original[offset] != output[offset]
        )
        added = any(offset in replacements for offset in range(start, start + size))
        outcomes.append(
            SidecarRestoration(
                field,
                "restored" if added else "not_written",
                original[start : start + size].hex(),
                "",
                None,
                "History OR-merged within the guarded continuing cycle; template bits retained"
                if added
                else "The destination already holds every captured history bit",
            )
        )
    replacements.update(
        (offset, ("native.ds_exclusive", value))
        for offset, value in ds_exclusive_values(original, output).items()
        if output[offset] != value
    )
    outcomes.append(
        SidecarRestoration(
            "native.ds_exclusive",
            "restored",
            "captured",
            "omitted",
            None,
            "Captured Arena state restored; training clock shifted to freeze Steam time",
        )
    )
    writes = tuple(
        write
        for write in plan.writes
        if not any(i in replacements for i in range(write.offset, write.offset + write.length))
    ) + tuple(
        PatchWrite("slot", f"{field}[0x{offset:X}]", offset, 1, "u8", GROUP, value)
        for offset, (field, value) in sorted(replacements.items())
    )
    result = bytearray(output)
    for offset, (_, value) in replacements.items():
        result[offset] = value
    result[:4] = ds.compute_slot_checksum(bytes(result)).to_bytes(4, "little")
    return replace(plan, writes=writes, sidecar_restorations=tuple(outcomes)), bytes(result)


def _port_latch(write: PatchWrite, captured: int) -> int:
    assert isinstance(write.value_preview, int)
    return write.value_preview | captured


def restore_steam_values(
    plan: ConversionPlan, original: bytes, exported: bytes, returning: bytes, template: bytes
) -> tuple[ConversionPlan, bytes]:
    """Restore Steam-only names, counts and port bits after continuation checks."""
    plan = replace(
        plan,
        writes=steam_arena_writes(
            plan.writes, original, SteamPayloadWriter().apply_plan(template, plan)
        ),
    )
    original_payload = SteamPayloadAdapter().parse(original)
    target = SteamPayloadAdapter().parse(template)
    fields = {field.path: field for field in target.fields}
    values: dict[str, str] = {}
    outcomes: list[SidecarRestoration] = []
    for i, name in enumerate(("Crono", "Marle")):
        start = 0xC98 + i * 16
        exported_name = normalize("NFKC", decode_name(exported[start : start + 16]))
        returning_name = normalize("NFKC", decode_name(returning[start : start + 16]))
        field = f"native.repeated_names.{name}"
        text = original_payload.names[8 + i]
        fits = len(text.encode("utf-8")) == fields[field].length
        outcome = _outcome(field, text, exported_name, returning_name, fits=fits)
        outcomes.append(outcome)
        if outcome.status == "restored":
            values[field] = text
    writes = tuple(
        replace(write, value_preview=values[write.field]) if write.field in values else write
        for write in plan.writes
    )
    if ending_count(returning, "ds-raw") != ending_count(
        original, FORMAT_ID, original_payload.roster_offset
    ):
        raise SidecarError("Steam clear-save generation requires an unchanged ending count")
    generation = generation_field(target.roster_offset)
    port_writes: list[PatchWrite] = [
        PatchWrite(
            "slot",
            generation.path,
            generation.offset,
            generation.length,
            generation.encoding,
            GROUP,
            original[original_payload.roster_offset + 14],
        )
    ]
    for field in port_return_fields(target.delta):
        index = int(field.path.rpartition("_")[2])
        captured = original[0x1E66 + original_payload.delta + index] & field.mask
        if captured:
            original_counts = tuple(original[original_payload.roster_offset + i] for i in (14, 18))
            target_counts = tuple(template[target.roster_offset + i] for i in (14, 18))
            if original_counts != target_counts:
                raise SidecarError("Steam port restoration requires matching completion counters")
        value = merge_mask(captured, template[field.offset], field.mask)
        # Preserve any new Steam-only bits already in this destination cycle.
        value |= template[field.offset] & field.mask
        if index == 0:
            writes = tuple(
                replace(write, value_preview=_port_latch(write, captured))
                if write.offset == field.offset
                else write
                for write in writes
            )
            continue
        port_writes.append(
            PatchWrite(
                "slot",
                field.path,
                field.offset,
                field.length,
                field.encoding,
                PORT_OWNERSHIP,
                value,
            )
        )
    result_plan = replace(
        plan,
        writes=(*writes, *port_writes),
        owned_field_groups=(*plan.owned_field_groups, PORT_OWNERSHIP),
        sidecar_restorations=tuple(outcomes),
    )
    return result_plan, SteamPayloadWriter().apply_plan(template, result_plan)
