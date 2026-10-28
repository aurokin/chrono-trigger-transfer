"""Bounded DS/Steam returns after play, separate from exact-slot recovery.

Shared state always comes from the returning save through the normal experimental
planner. Unchanged names, DS history and Arena records have bounded restoration
rules; Steam port flags require the original completion-counter tuple. Unknown
bytes, locals and unrelated exclusive progress stay template-owned. Snapshots
contain private save data and must remain ignored.
"""

from dataclasses import replace
from hashlib import sha256
from unicodedata import normalize

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    SidecarCapture,
    error_summary,
)
from saveconv.core.sidecars.document import (
    SidecarDocument,
    SidecarError,
    build_sidecar_document,
    sidecar_binding_problem,
)
from saveconv.games.chrono_trigger.adapters import ds, ds_settings
from saveconv.games.chrono_trigger.adapters.steam import SteamPayloadAdapter
from saveconv.games.chrono_trigger.directions.ds_to_steam import convert_ds_to_steam
from saveconv.games.chrono_trigger.directions.steam_to_ds import convert_steam_to_ds
from saveconv.games.chrono_trigger.ds_names import decode_name
from saveconv.games.chrono_trigger.steam_cycle import require_supported_cycle
from saveconv.games.chrono_trigger.steam_ds_layout import ds_fields
from saveconv.games.chrono_trigger.steam_layout import FORMAT_ID, INVENTORY
from saveconv.games.chrono_trigger.steam_return_values import (
    GROUP,
    restore_ds_values,
    restore_steam_values,
)
from saveconv.games.chrono_trigger.steam_sidecar import (
    capture_exact_return,
    restore_exact_return,
    validate_return_identity,
    validate_slot,
)
from saveconv.games.chrono_trigger.steam_tables import ARENA_ITEMS

_ANCESTOR = "native.steam_played_return.exported_slot_v1"
_REASON = "Exported logical slot baseline for guarded played-return restoration"


def _ds_file(slot: bytes, index: int) -> bytes:
    """Wrap one validated logical slot for the existing file-level direction API."""
    raw = bytearray(ds.MIN_FILE_SIZE)
    raw[4 : 4 + len(ds.FILE_HEADER_MARKER_BYTES)] = ds.FILE_HEADER_MARKER_BYTES
    start = ds.ds_abs(index, 0)
    raw[start : start + ds.SLOT_SIZE] = slot
    # This temporary file only feeds a logical-slot API. Give its settings the
    # native structural header so completed-slot title mapping can run; callers
    # discard this wrapper and never install its globals in a user's save.
    settings = ds.SETTINGS_RECORD_OFFSET
    raw[settings + 4 : settings + 0x24] = ds_settings.SETTINGS_MARKER
    raw[settings + 0x24 : settings + 0x28] = ds.SETTINGS_RECORD_SIZE.to_bytes(4, "little")
    raw[settings + 0x28 : settings + 0x2A] = (0xB).to_bytes(2, "little")
    return ds_settings.write_settings_checksum(bytes(raw))


def _convert(
    source: bytes, template: bytes, source_format: str, source_slot: int, target_slot: int
) -> tuple[ConversionPlan, bytes]:
    if source_format == "ds-raw":
        return convert_ds_to_steam(
            _ds_file(source, source_slot), template, source_slot, target_slot
        )
    plan, output = convert_steam_to_ds(
        source, _ds_file(template, target_slot), source_slot, target_slot
    )
    return plan, ds.DsSaveAdapter().parse(output).slots[target_slot].data


def _lineage(slot: bytes, format_id: str) -> dict[str, int]:
    fields = ds_fields() if format_id == "ds-raw" else SteamPayloadAdapter().parse(slot).fields
    paths = {
        "canonical.progress.timer": "canonical.progress.timer.seconds",
        **{
            f"canonical.characters.{name}.exp": f"canonical.characters.{name}.exp"
            for name in ds.CHARACTER_NAMES
        },
    }
    markers: dict[str, int] = {}
    for marker, path in paths.items():
        field = next(field for field in fields if field.path == path)
        markers[marker] = int.from_bytes(slot[field.offset : field.offset + field.length], "little")
    if format_id == "ds-raw":
        markers["canonical.resources.save_count"] = int.from_bytes(slot[0xD48:0xD4C], "little")
    return markers


def _shared_projection(slot: bytes, format_id: str) -> tuple[bytes, tuple[str, ...]]:
    """Compare transportable values across further hops with restored name bytes.

    DS glyph width/padding and Steam's independent repeated names are the very
    losses this policy restores. They cannot invalidate a later export baseline;
    DS primary name meaning must still agree. Arena consumables are also losses:
    a restored export can contain them while the ordinary replay omits them.
    Compare their portable projection on capture and snapshot validation alike;
    the actual snapshots retain the counts for guarded restoration.
    """
    projected = bytearray(slot)
    names: tuple[str, ...] = ()
    if format_id == "ds-raw":
        names = tuple(
            normalize("NFKC", decode_name(slot[start : start + 16]))
            for start in range(0xC98, 0xD18, 16)
        )
        projected[0xC98:0xD18] = bytes(128)
        projected[:4] = bytes(4)
    else:
        for field in SteamPayloadAdapter().parse(slot).fields:
            if field.path.startswith("native.repeated_names."):
                projected[field.offset : field.offset + field.length] = bytes(field.length)
    _omit_arena_items(projected, format_id)
    return bytes(projected), names


def _omit_arena_items(projected: bytearray, format_id: str) -> None:
    if format_id == "ds-raw":
        start, count, stride = 0xB08, 43, 4
    else:
        _, start, count = next(row for row in INVENTORY if row[0] == "consumable")
        stride = 3
    for offset in range(start, start + count * stride, stride):
        if int.from_bytes(projected[offset : offset + 2], "little") in ARENA_ITEMS:
            projected[offset : offset + stride] = bytes(stride)


def capture_played_return(
    plan: ConversionPlan, original_slot: bytes, exported_slot: bytes
) -> SidecarDocument:
    """Capture both baselines after a successful, reproducible internal conversion.

    Old exact-only sidecars remain exact-only; missing baselines never fall back to
    a whole-slot restore after play. No file, container, key or global data is read.
    """
    exact = capture_exact_return(plan, original_slot, exported_slot)
    if plan.decision_requests or error_summary(plan) is not None:
        raise SidecarError("Cannot capture an unresolved or error-level export")
    _, reproduced = _convert(
        original_slot,
        exported_slot,
        plan.meta.source_format,
        exact.export.source_slot,
        exact.export.target_slot,
    )
    if _shared_projection(reproduced, plan.meta.target_format) != _shared_projection(
        exported_slot, plan.meta.target_format
    ):
        raise SidecarError("Export does not reproduce the source's planned shared values")
    return build_sidecar_document(
        plan.meta,
        (
            *exact.entries,
            SidecarCapture(
                _ANCESTOR, exported_slot.hex(), sha256(original_slot).hexdigest(), _REASON
            ),
        ),
        _lineage(exported_slot, plan.meta.target_format),
    )


def _snapshots(sidecar: SidecarDocument) -> tuple[bytes, bytes]:
    entries = sidecar.entries
    if (
        len(entries) != 2
        or entries[0].field != "native.steam_exact_return.slot_v1"
        or entries[1].field != _ANCESTOR
    ):
        raise SidecarError("Played return requires both experimental snapshot entries")
    try:
        if not all(isinstance(entry.original_value, str) for entry in entries):
            raise ValueError("non-text snapshot")
        original, exported = (bytes.fromhex(str(entry.original_value)) for entry in entries)
    except ValueError as exc:
        raise SidecarError("Played-return snapshots must be hex text") from exc
    if (
        sha256(exported).hexdigest() != entries[0].exported_value
        or sha256(original).hexdigest() != entries[1].exported_value
    ):
        raise SidecarError("Played-return snapshot digest mismatch")
    validate_slot(original, sidecar.export.source_format)
    validate_slot(exported, sidecar.export.target_format)
    if dict(sidecar.lineage) != _lineage(exported, sidecar.export.target_format):
        raise SidecarError("Played-return lineage does not match the exported baseline")
    _, reproduced = _convert(
        original,
        exported,
        sidecar.export.source_format,
        sidecar.export.source_slot,
        sidecar.export.target_slot,
    )
    if _shared_projection(reproduced, sidecar.export.target_format) != _shared_projection(
        exported, sidecar.export.target_format
    ):
        raise SidecarError("Snapshot export does not reproduce the original source")
    return original, exported


def _continuation(sidecar: SidecarDocument, exported: bytes, returning: bytes) -> None:
    format_id = sidecar.export.target_format
    problem = sidecar_binding_problem(
        sidecar,
        game="chrono-trigger",
        source_format=format_id,
        target_format=sidecar.export.source_format,
        source_slot=sidecar.export.target_slot,
        source_lineage=_lineage(returning, format_id),
    )
    if problem:
        raise SidecarError(problem)
    event_offset = 0x228 if format_id == "ds-raw" else 0x201
    script = (
        0x2129 if format_id == "ds-raw" else 0x1E66 + SteamPayloadAdapter().parse(returning).delta
    )
    exported_script = (
        0x2129 if format_id == "ds-raw" else 0x1E66 + SteamPayloadAdapter().parse(exported).delta
    )
    if (
        returning[event_offset + 0x1FB] & 0x45 != exported[event_offset + 0x1FB] & 0x45
        or returning[script] & 1 != exported[exported_script] & 1
    ):
        raise SidecarError("Played return cannot cross a new-cycle transition")
    if returning[event_offset] < exported[event_offset]:
        raise SidecarError("Story counter regressed from the exported baseline")
    if format_id == FORMAT_ID:
        adapter = SteamPayloadAdapter()
        before, after = adapter.parse(exported), adapter.parse(returning)
        for shift in (14, 18):
            if exported[before.roster_offset + shift] != returning[after.roster_offset + shift]:
                raise SidecarError(
                    "Steam completion counters/upper bytes changed; cycle transition unqualified"
                )


def restore_played_return(
    sidecar: SidecarDocument,
    returning_slot: bytes,
    template_slot: bytes,
    *,
    source_slot: int,
    target_slot: int,
) -> tuple[ConversionPlan, bytes]:
    """Return one logical slot and all explicit writes, preserving played shared state.

    Identity binds both slots and profiles; timer, every EXP and DS save count must
    not regress. All ordinary cycle/story/vehicle/coherence gates still apply.
    This establishes plausible descent, never cryptographic proof of save identity.
    """
    validate_return_identity(sidecar, source_slot=source_slot, target_slot=target_slot)
    original, exported = _snapshots(sidecar)
    validate_slot(returning_slot, sidecar.export.target_format)
    validate_slot(template_slot, sidecar.export.source_format)
    if returning_slot == exported:
        return restore_exact_return(
            replace(sidecar, entries=sidecar.entries[:1]),
            returning_slot,
            template_slot,
            source_slot=source_slot,
            target_slot=target_slot,
        )
    for slot, format_id in (
        (original, sidecar.export.source_format),
        (exported, sidecar.export.target_format),
        (returning_slot, sidecar.export.target_format),
        (template_slot, sidecar.export.source_format),
    ):
        delta = SteamPayloadAdapter().parse(slot).delta if format_id == FORMAT_ID else 0
        require_supported_cycle(slot, format_id, delta)
    _continuation(sidecar, exported, returning_slot)
    plan, output = _convert(
        returning_slot, template_slot, sidecar.export.target_format, source_slot, target_slot
    )
    if sidecar.export.source_format == "ds-raw":
        plan, output = restore_ds_values(plan, original, exported, returning_slot, output)
    else:
        plan, output = restore_steam_values(plan, original, exported, returning_slot, template_slot)
    return replace(
        plan,
        owned_field_groups=(*plan.owned_field_groups, GROUP),
        warnings=(
            *plan.warnings,
            "Played return restores names/history, Arena and port flags; opaque bytes stay local",
        ),
    ), output
