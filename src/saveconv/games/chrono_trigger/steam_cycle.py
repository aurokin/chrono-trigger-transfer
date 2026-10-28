"""Bounded cycle continuation qualified under the lead's Steam gate criteria.

Native initializers still start a new cycle. Conversion carries existing markers
and independent completion counts; it never synthesizes a reset from those counts.
See data/steam_gates.json and the native title/start/save/reload cases in steam_val.json.
"""

from dataclasses import replace

from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite
from saveconv.games.chrono_trigger.adapters import ds, ds_settings
from saveconv.games.chrono_trigger.planners.title_unlock import TITLE_GROUP, completion_proofs
from saveconv.games.chrono_trigger.steam_common import SteamCommon
from saveconv.games.chrono_trigger.steam_layout import SteamField


def require_supported_cycle(data: bytes, format_id: str, delta: int = 0) -> None:
    """Admit native first-cycle, completed and ongoing NG+ marker combinations.

    1FB's 0A bits are ordinary late quest state, not proof of NG+. Completion
    uses the 45 mask and a bounded ending count; the active-cycle latch has a
    separate counterpart on each platform. Unknown or inconsistent tuples refuse.
    """
    ds_source = format_id == "ds-raw"
    events, script = (0x228, 0x2129) if ds_source else (0x201, 0x1E66 + delta)
    marker = data[events + 0x1FB]
    active = bool(data[events + 0x1CF] & 0x10)
    latch = bool(data[script] & 1)
    roster = 0 if ds_source else 0xB0F + delta
    count = ending_count(data, format_id, roster)
    if (
        marker not in (0, 0x0A, 0x45, 0x4F)
        or active != latch
        or ((active or marker & 0x45) and (marker & 0x45 != 0x45 or not count))
    ):
        raise ValueError("Unqualified Steam cycle marker/count combination")


# Steam clear-save generation has no DS slot counterpart. In particular DS D48
# is ordinary-save lineage, never this counter. Exact/played sidecars retain the
# original Steam payload; unbound exports preserve the destination generation.
CYCLE_OWNERSHIP = "steam_cycle_experimental"
ENDING_PATH = "native.ending_completion_count"


def ending_count(data: bytes, format_id: str, roster: int = 0) -> int:
    """Read the independently incremented ending count under its native cap."""
    value = (
        int.from_bytes(data[0xD54:0xD56], "little") if format_id == "ds-raw" else data[roster + 18]
    )
    if not 0 <= value <= 99:
        raise ValueError("Ending completion count outside the native 0..99 domain")
    return value


def ending_field(format_id: str, roster: int = 0) -> SteamField:
    ds_target = format_id == "ds-raw"
    return SteamField(
        ENDING_PATH,
        0xD54 if ds_target else roster + 18,
        2 if ds_target else 1,
        "u16le" if ds_target else "u8le",
        "data/steam_fix.json",
    )


def ending_write(count: int, format_id: str, roster: int = 0) -> PatchWrite:
    field = ending_field(format_id, roster)
    return PatchWrite(
        "slot",
        field.path,
        field.offset,
        field.length,
        field.encoding,
        CYCLE_OWNERSHIP,
        count,
    )


def apply_ds_title(
    plan: ConversionPlan, source: bytes, template: bytes, *, common: SteamCommon | None = None
) -> ConversionPlan:
    """Prepare the monotonic DS file latch from slot or decoded common proof.

    The caller validates the admitted cycle tuple before returning any result.
    This mapping does not initialize a new cycle.
    """
    proof = source[0x3D0] & 0x10 or source[0x3FC] & 0x45 == 0x45
    if not (proof or (common is not None and common.new_game_plus_unlocked)):
        return plan
    ds_settings.validate_settings_record(template)
    write = PatchWrite(
        "file",
        TITLE_GROUP,
        ds_settings.TITLE_GATE_OFFSET,
        1,
        "u8",
        TITLE_GROUP,
        1,
    )
    return replace(
        plan,
        owned_field_groups=(*plan.owned_field_groups, TITLE_GROUP),
        writes=(*plan.writes, write),
    )


def map_ds_title(source: bytes, template: SteamCommon, source_slot: int = 0) -> SteamCommon:
    """Preview one common.bin latch update; all other global bytes stay exact.

    This pure mapping does not install files or admit a conversion. No count is
    inferred from the file-level unlock, and an unlocked destination stays so.
    """
    ds.validate_slot_index(source_slot)
    parsed = ds.DsSaveAdapter().parse(source)
    slot = parsed.slots[source_slot].data
    ds.validate_slot_record(slot, role="source", slot_index=source_slot)
    if parsed.checksum_status.expected[source_slot] != parsed.checksum_status.actual[source_slot]:
        raise ValueError("Invalid selected DS source checksum")
    if not completion_proofs(source, slot, "ds-raw") or template.new_game_plus_unlocked:
        return template
    body = bytearray(template.container.payload)
    body[2] = 1
    return replace(template, container=replace(template.container, payload=bytes(body)))


def generation_field(roster: int) -> SteamField:
    """Sidecar-only Steam clear-save generation, never inferred from DS lineage."""
    return SteamField(
        "native.clear_save_generation_count",
        roster + 14,
        1,
        "u8le",
        "data/steam_fix.json",
    )
