"""Same-length experimental writes to one logical Steam slot, never file I/O.

No integrity bytes are invented. Caller retains the container's header, alignment
and footer through SteamCipher. Native acceptance is limited to recorded cases.
"""

from dataclasses import replace

from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite, error_summary
from saveconv.games.chrono_trigger import steam_field
from saveconv.games.chrono_trigger.adapters.steam import SteamPayload, SteamPayloadAdapter
from saveconv.games.chrono_trigger.steam_cycle import (
    CYCLE_OWNERSHIP,
    ending_field,
    generation_field,
)
from saveconv.games.chrono_trigger.steam_layout import (
    FORMAT_ID,
    OWNERSHIP,
    PROFILE_ID,
    SteamField,
)
from saveconv.games.chrono_trigger.steam_masks import PORT_OWNERSHIP, merge_mask
from saveconv.games.chrono_trigger.steam_story import (
    STORY_OWNERSHIP,
    STORY_PROFILE,
    port_return_fields,
    story_fields,
)


def _encode(write: PatchWrite, field: SteamField) -> bytes:
    value = write.value_preview
    if field.encoding == "utf8":
        if not isinstance(value, str):
            raise ValueError("Steam name write requires text")
        if "\0" in value:
            raise ValueError("Steam name write cannot contain embedded NUL")
        encoded = value.encode("utf-8")
    else:
        if type(value) is not int or not 0 <= value < (1 << (8 * field.length)):
            raise ValueError("Steam numeric write requires an in-range integer")
        encoded = value.to_bytes(field.length, "little")
    if len(encoded) != field.length:
        raise ValueError("Steam experimental edits must preserve each field's byte length")
    return encoded


def _validate_plan(plan: ConversionPlan) -> None:
    if (
        plan.meta.game != "chrono-trigger"
        or plan.meta.target_format != FORMAT_ID
        or plan.meta.target_profile not in (PROFILE_ID, STORY_PROFILE)
    ):
        raise ValueError("Steam writer requires the experimental payload target/profile")
    if plan.meta.target_slot is None or not 0 <= plan.meta.target_slot < 21:
        raise ValueError("Steam writer requires a target slot in 0..20")
    if plan.decision_requests or error_summary(plan) is not None:
        raise ValueError("Cannot apply unresolved or error-level Steam plan")
    if plan.writes and OWNERSHIP not in plan.owned_field_groups:
        raise ValueError("Steam edits require explicit experimental ownership")


def _validate_story_ownership(plan: ConversionPlan) -> None:
    if plan.meta.target_profile == STORY_PROFILE and STORY_OWNERSHIP not in plan.owned_field_groups:
        raise ValueError("Steam story edits require explicit early-story ownership")


def _owned_fields(payload: SteamPayload, plan: ConversionPlan) -> dict[str, SteamField]:
    fields = {item.path: item for item in payload.fields}
    if plan.meta.target_profile == STORY_PROFILE:
        fields.update((item.path, item) for item in story_fields(payload.delta))
    if CYCLE_OWNERSHIP in plan.owned_field_groups:
        field = ending_field(FORMAT_ID, payload.roster_offset)
        fields[field.path] = field
        generation = generation_field(payload.roster_offset)
        fields[generation.path] = generation
    if steam_field.OWNERSHIP in plan.owned_field_groups:
        fields.update(
            (item.path, item)
            for item in steam_field.local_fields(FORMAT_ID, steam_field.WRITABLE_WORDS)
        )
    if PORT_OWNERSHIP in plan.owned_field_groups:
        fields.update((item.path, item) for item in port_return_fields(payload.delta))
        key = "native.extended_script.0"
        if key in fields:
            fields[key] = replace(fields[key], mask=fields[key].mask | 0x04)
    return fields


class SteamPayloadWriter:
    """Apply only exact, enumerated candidate fields to the supplied slot bytes.

    This low-level research writer checks byte ownership, not cross-field game
    semantics. The experimental CLI reaches it through the gated direction planner.
    The separate story ownership marker grants the reviewed story boundaries.
    """

    format_id = FORMAT_ID

    def apply_plan(self, raw_bytes: bytes, plan: ConversionPlan) -> bytes:
        _validate_plan(plan)
        _validate_story_ownership(plan)
        adapter = SteamPayloadAdapter()
        payload = adapter.parse(raw_bytes)
        fields = _owned_fields(payload, plan)
        out = bytearray(raw_bytes)
        touched: set[int] = set()
        for write in plan.writes:
            field = fields.get(write.field)
            if field is None or write.space != "slot":
                raise ValueError("Steam write is outside enumerated slot field ownership")
            if (write.offset, write.length, write.encoding) != (
                field.offset,
                field.length,
                field.encoding,
            ):
                raise ValueError("Steam write must match the exact field boundary and encoding")
            positions = set(range(field.offset, field.offset + field.length))
            if positions & touched:
                raise ValueError("Overlapping Steam writes")
            if any(
                region.space == "slot" and positions.intersection(range(region.start, region.end))
                for region in plan.preserve_regions
            ):
                raise ValueError("Steam write overlaps an explicit preserve region")
            encoded = _encode(write, field)
            if field.length == 1:
                encoded = bytes([merge_mask(encoded[0], raw_bytes[field.offset], field.mask)])
            out[field.offset : field.offset + field.length] = encoded
            touched.update(positions)
        return bytes(out)
