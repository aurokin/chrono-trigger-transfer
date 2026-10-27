"""Internal, exact-export-only DS/Steam restoration using the existing sidecar format.

For changed exports use the separate steam_played_return policy.
The source slot snapshot preserves DS history/glyph bytes and Steam packed opaque
state without inventing shared semantics. Any change to the exported logical slot,
including a native resave, refuses restoration. This is deliberately stricter than
the played-value merges of the shipping DS/SNES sidecar. It is not a played-return
policy, and captures must remain private save data, outside version control.
"""

from hashlib import sha256

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanMeta,
    SidecarCapture,
)
from saveconv.core.sidecars.document import (
    SidecarDocument,
    SidecarError,
    build_sidecar_document,
)
from saveconv.games.chrono_trigger.adapters import ds
from saveconv.games.chrono_trigger.adapters.steam import SteamPayloadAdapter
from saveconv.games.chrono_trigger.planners.steam_to_ds import PROFILE as DS_PROFILE
from saveconv.games.chrono_trigger.steam_layout import FORMAT_ID
from saveconv.games.chrono_trigger.steam_story import STORY_PROFILE

_FIELD = "native.steam_exact_return.slot_v1"
_GROUP = "steam_exact_return_experimental"
_PROFILES = {"ds-raw": DS_PROFILE, FORMAT_ID: STORY_PROFILE}
_REASON = "Original slot snapshot; restore only from the byte-identical exported logical slot"


def validate_slot(data: bytes, format_id: str) -> None:
    """Validate one selected logical slot before snapshot capture or restoration."""
    if format_id == "ds-raw":
        ds.validate_slot_record(data, role="source", slot_index=0)
        if len(data) != ds.SLOT_SIZE or ds.compute_slot_checksum(data) != int.from_bytes(
            data[:4], "little"
        ):
            raise SidecarError("Invalid DS sidecar slot length or checksum")
    else:
        SteamPayloadAdapter().parse(data)


def validate_identity(meta: PlanMeta) -> None:
    """Require the two internal profiles and bounded platform slot labels."""
    if (
        meta.game != "chrono-trigger"
        or {meta.source_format, meta.target_format} != {"ds-raw", FORMAT_ID}
        or meta.target_profile != _PROFILES.get(meta.target_format)
    ):
        raise SidecarError("Sidecar requires an internal DS/Steam conversion")
    for format_id, index in (
        (meta.source_format, meta.source_slot),
        (meta.target_format, meta.target_slot),
    ):
        if index is None or not 0 <= index < (3 if format_id == "ds-raw" else 21):
            raise SidecarError("Invalid DS/Steam sidecar slot identity")


def capture_exact_return(
    plan: ConversionPlan,
    original_slot: bytes,
    exported_slot: bytes,
) -> SidecarDocument:
    """Capture one selected source slot, never a cipher schedule or executable data."""
    validate_identity(plan.meta)
    validate_slot(original_slot, plan.meta.source_format)
    validate_slot(exported_slot, plan.meta.target_format)
    return build_sidecar_document(
        plan.meta,
        (SidecarCapture(_FIELD, original_slot.hex(), sha256(exported_slot).hexdigest(), _REASON),),
        {},
    )


def validate_return_identity(
    sidecar: SidecarDocument, *, source_slot: int, target_slot: int
) -> None:
    """Bind an internal return to both original and exported slot identities."""
    export = sidecar.export
    if export.game != "chrono-trigger":
        raise SidecarError("Sidecar requires an internal DS/Steam conversion")
    original_meta = PlanMeta(
        export.game,
        export.source_format,
        export.target_format,
        export.target_profile,
        export.source_slot,
        export.target_slot,
    )
    validate_identity(original_meta)
    if source_slot != export.target_slot or target_slot != export.source_slot:
        raise SidecarError("Sidecar belongs to different DS/Steam slots")


def restore_exact_return(
    sidecar: SidecarDocument,
    returning_slot: bytes,
    template_slot: bytes,
    *,
    source_slot: int,
    target_slot: int,
) -> tuple[ConversionPlan, bytes]:
    """Restore a snapshot into one same-layout logical slot, with explicit byte writes.

    The caller installs only this selected slot and preserves the surrounding file or
    Steam container. Native play/resave cannot silently be rolled back by this API.
    """
    validate_return_identity(sidecar, source_slot=source_slot, target_slot=target_slot)
    export = sidecar.export
    if len(sidecar.entries) != 1 or sidecar.entries[0].field != _FIELD:
        raise SidecarError("Invalid experimental snapshot entries")
    entry = sidecar.entries[0]
    if not isinstance(entry.original_value, str):
        raise SidecarError("Sidecar snapshot must be hex text")
    if sha256(returning_slot).hexdigest() != entry.exported_value:
        raise SidecarError("Export changed; played/resaved Steam sidecar restoration is unverified")
    try:
        original = bytes.fromhex(entry.original_value)
    except ValueError as exc:
        raise SidecarError("Sidecar snapshot must be hex text") from exc
    validate_slot(original, export.source_format)
    validate_slot(template_slot, export.source_format)
    if len(original) != len(template_slot):
        raise SidecarError("Exact return requires the original slot layout length")
    meta = PlanMeta(
        "chrono-trigger",
        export.target_format,
        export.source_format,
        _GROUP,
        source_slot,
        target_slot,
    )
    writes = tuple(
        PatchWrite("slot", f"{_FIELD}[{i}]", i, 1, "u8", _GROUP, value)
        for i, value in enumerate(original)
        if template_slot[i] != value and (export.source_format != "ds-raw" or i >= 4)
    )
    plan = ConversionPlan(meta, owned_field_groups=(_GROUP,), writes=writes, warnings=(_REASON,))
    output = bytearray(template_slot)
    for write in writes:
        assert isinstance(write.value_preview, int)
        output[write.offset] = write.value_preview
    if export.source_format == "ds-raw":
        output[:4] = ds.compute_slot_checksum(bytes(output)).to_bytes(4, "little")
    return plan, bytes(output)
