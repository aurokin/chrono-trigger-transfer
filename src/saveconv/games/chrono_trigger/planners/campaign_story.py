"""Campaign story transport: the source playthrough's whole story state onto any template.

The 512-byte event buffer is index-aligned on both platforms (``story_state``), and paired
native world saves from 0x03 through 0x88 differ only in route history and scene bytes
(``data/campaign_differential.json``). The source playthrough is therefore authoritative:
its events, location tuples, roster, joined mask and key items replace the template's.
Battle scratch and the Proto Dome counter (``EXCLUDED_EVENTS``) stay template-owned. On DS
output the join and era bytes the DS adds outside the buffer are derived from the written
state, and the tech registry is re-derived from the written joined mask.

World and save-point field saves are admitted (M4/M6). The template contributes bytes
nothing here owns:
DS-only history, opaque state and the other slots.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import replace
from functools import cache
from importlib.resources import files
from typing import Final, cast

from saveconv.core.plans.conversion_plan import (
    BlockedFieldGroup,
    ConversionPlan,
    PatchWrite,
    PlanAssumption,
    PlanIssue,
    PlanLoss,
    PreservedTargetFeature,
    SidecarCapture,
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.games.chrono_trigger.crosswalk import (
    EMPTY_EQUIPMENT,
    ds_to_snes_shared_item,
    snes_to_ds_item,
)
from saveconv.games.chrono_trigger.inventory_layout import (
    INVENTORY_ENTRY_SIZE,
    KEY_ITEMS_MAX,
    KEY_ITEMS_OFFSET,
)
from saveconv.games.chrono_trigger.inventory_state import inspect_inventory
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners import confiscation_stash, ds_cycle
from saveconv.games.chrono_trigger.planners.party_state import MEMBERSHIP_REASON
from saveconv.games.chrono_trigger.planners.player_state_guard import (
    CHARACTER_FIELDS,
    player_transfer_failure,
)
from saveconv.games.chrono_trigger.planners.progress import DS_CLOCK_REASON
from saveconv.games.chrono_trigger.planners.reverse_characters import DS_ONLY_GEAR_REASON
from saveconv.games.chrono_trigger.planners.source_inventory import (
    DS_ONLY_REASON,
    KEY_LOSS_REASON,
    snes_bag_writes,
)
from saveconv.games.chrono_trigger.planners.spekkio_unit import story_magic_tech_plan
from saveconv.games.chrono_trigger.planners.tech_registry import apply_tech_registry
from saveconv.games.chrono_trigger.planners.vehicles import vehicle_writes
from saveconv.games.chrono_trigger.story_state import (
    DS_ENTRANCE_OFFSET,
    DS_MODE_BYTES,
    EVENT_COUNT,
    EVENTS_OFFSET,
    EXCLUDED_EVENTS,
    JOINED_OFFSET,
    LOCATION_OFFSETS,
    ROSTER_OFFSET,
    WORLD_MAP_IDS,
    StoryFormat,
    StoryRecord,
    extract_story_record,
    world_save_problems,
)
from saveconv.games.chrono_trigger.verified_party import PARTY_ID_TO_NAME

CAMPAIGN_GROUP: Final[str] = "campaign_story"
_STORY: Final[str] = "canonical.progress.story_state"
_KEYS: Final[str] = "canonical.inventory.key_item"
_SAVE_COUNT: Final[str] = "canonical.resources.save_count"
# These player-plan preservation diagnostics cease to apply once the campaign owns
# their bytes. Include aliases used by the reverse inventory and progress planners.
_CARRIED_DIAGNOSTICS: Final[tuple[str, ...]] = (
    _STORY,
    "canonical.party",
    _KEYS,
    "canonical.inventory.key_items_and_unknown_ids",
    "canonical.progress.world",
    "canonical.progress.position",
    "canonical.progress.locations",
    "canonical.resources.silver_points",
    "canonical.resources.cat_food",
)
_DS_KEY_PREFIX: Final[int] = 0x5
STASH_DS_ONLY_REASON: Final[str] = (
    "DS-only gear in the Blackbird stash left empty on SNES; kept in the restoration sidecar"
)
# Reported, sidecar-captured losses of things the target platform cannot hold.
_PLATFORM_LIMIT_REASONS: Final[frozenset[str]] = frozenset({
    DS_ONLY_REASON, DS_ONLY_GEAR_REASON, DS_CLOCK_REASON,
})
_LENGTHS: Final[dict[str, int]] = {"u8": 1, "u16le": 2}
_COUNTER: Final[int] = 0x000

# DS-only story bytes, derived per bit from the condition under which the DS ROM sets it
# (docs/implementation/campaign-differential-validation.md, "Derived DS bytes"). Every rule
# reads state the SNES save also holds: the story counter, the joined mask, shared events and
# the primary map. The movie rules are checked against every native DS corpus entry.
#
# 0xD5A/0xD5B: the name-entry mask; 0x20AE: the Extras character unlocks the join path sets
# (bit 7 untraced, the template's; every template bit for a New Game+ source);
# 0x20AC..0x20AD: the movie log, OR-merged with story-proven movies (bits 3..9).
# (offset, report field)
_DS_JOIN_BYTES: Final[tuple[tuple[int, str], ...]] = (
    (0xD5A, "canonical.party.ds_name_entry_mask"),
    (0xD5B, "canonical.party.ds_name_entry_mask_high"),
    (0x20AE, "canonical.party.ds_extras_unlock[0]"),
    (0x20AC, "canonical.party.ds_join_extra"),
    (0x20AD, "canonical.party.ds_movie_history_high"),
)
_DS_ERA_MASK: Final[int] = 0x2138
_DS_SCRIPT_FLAGS: Final[int] = 0x2166
_PREHISTORY_WORLD: Final[int] = 0x1F3
# The rest of the DS-only script block 0x2129..0x2178 and the engine bytes 0x43A/0x43B are
# zero in every native world save through 0xA2; later saves hold DS-only content state there,
# which stays the template's. 0x2129 is a world mode byte (DS_MODE_BYTES).
_DS_SCRIPT_BLOCK: Final[range] = range(0x2129, 0x2179)
_DS_ENGINE_BYTES: Final[tuple[int, ...]] = (0x43A, 0x43B)
_SCRIPT_ZERO_THROUGH: Final[int] = 0xA2
# 0x2137 bit 7: the Blackbird latch. Only the cell script (10D) sets it and the exterior
# battle (113) clears it, before counter D2; the DS Arena script 29B reads it. Outside the
# CF..D1 window it is 0 in every native save, so a template saved in the cell must not pass
# it on. Bits 0..6 hold later DS-only content state and stay the template's.
_BLACKBIRD_LATCH: Final[tuple[int, int]] = (0x2137, 0x80)
_BLACKBIRD_WINDOW: Final[range] = range(0xCF, 0xD2)
# Event bits only DS-exclusive content uses (data/ds_only_event_bits.json, from both ROMs'
# event scripts, chest tables and DS engine stores): the chests of the DS-only dungeons
# 0x021..0x02B, the DS ending and New Game+ marker 0x1FB and the DS Black Omen and ending
# bits 0x1FA&09. No SNES script reads or writes them. They stay the template's in both
# directions, except that a proven New Game+ source initializes a first-cycle DS target's
# 0x1FB and cycle regions (ds_cycle), before bound sidecar history is restored.
# Without captured history, bits 0A are derived from the Black Omen emergence flag
# (event 0CC&02); native saves and a played D3 transition qualify it (M42).
DS_ONLY_EVENT_BITS: Final[dict[int, int]] = {
    **dict.fromkeys(range(0x021, 0x02C), 0xFF),
    0x1FA: 0x09,
    0x1FB: 0xFF,
}
# The DS New Game+ start clears the whole event buffer (ARM9 0x02029CB8) before it stores
# 1FB=45; ds_derived_bytes owns 1FB, so a bound cycle start zeroes the other DS-only bits.
_CYCLE_START_CLEARED: Final[dict[int, int]] = {
    index: mask for index, mask in DS_ONLY_EVENT_BITS.items() if index != 0x1FB
}
_MAGIC_ACCESS: Final[int] = 0x1E0

# A field save is made on a save point, whose latch 0x1CF&80 the save keeps. DS field saves
# use mode bytes 0x204A/0x2050/0x2129 = 3/2/80 (End of Time defaults 2/0/80), and
# world copies of the area's entrance. End of Time copies/modes can retain route residue;
# fresh field load overwrites them (data/ds_end_of_time_route_residue.json). Two native
# field saves also hold 0x2129 = 00. Entrance derivation:
# (saveconv/data/ds_world_entrances.json, scripts/derive_world_entrances.py).
_SAVE_POINT_LATCH: Final[int] = 0x1CF
# Bit 0x10 of the same event appears only in New Game+ saves on both platforms (most DS saves
# with the 0x1FB cycle marker and the SNES New Game+ save; no first-cycle save). Its absence
# proves nothing: gamefaqs22851_s1 holds 0x1FB=4F with this bit clear. A world save may hold
# it; the event's other bits must be clear.
_NEW_GAME_PLUS: Final[int] = 0x10
_END_OF_TIME: Final[int] = 0x1D0
_FIELD_MODES: Final[tuple[int, ...]] = (3, 2, 0x80)
_END_OF_TIME_MODES: Final[tuple[int, ...]] = (2, 0, 0x80)

# Events a campaign world save must hold at 0: the save-point and song latches. The prison
# countdown 0x197, which the stricter WORLD_SAVE_ZERO_EVENTS also pins, is route residue: it
# stays 0x01 on every later world-map save of one public SNES playthrough (22 slots, 0x33
# through 0xD5, data/sample_corpus.json), so the campaign carries it like any other event.
CAMPAIGN_ZERO_EVENTS: Final[tuple[int, ...]] = (0x1CF, 0x1ED)
# The highest story counter with corpus evidence (T1 pairs through 0xBD; public DS
# observations and T2 smoke through 0xD6, the final battle). Later sources are refused.
SUPPORTED_THROUGH: Final[int] = 0xD6

RULE: Final[str] = (
    "Campaign story transport: the events, locations, roster, joined mask and "
    "key items of the source world or save-point save replace the template's; excluded "
    "events and DS-only history stay template-owned except qualified New Game+ cycle "
    "initialization and the Black Omen event 0CC&02 -> 1FB&0A unlock derivation; DS join, era, "
    "world and tech-registry bytes are derived."
)


def apply_campaign_story(
    plan: ConversionPlan,
    *,
    source_slot: bytes,
    source_format: StoryFormat,
    source_ir: ChronoTriggerIr,
    template_slot: bytes,
    template_format: StoryFormat,
    target: ChronoTriggerIr,
    profile: CapabilityProfile,
    ds_cycle_marker: int | None = None,
    ds_new_cycle: bool = False,
) -> ConversionPlan:
    """Carry the source's story state, or block the story group with every reason.

    ``ds_new_cycle`` says that a bound sidecar's captured DS state predates a New Game+
    cycle the source began on SNES; the DS cycle regions then hold the start values.
    """

    source = extract_story_record(source_slot, source_format)
    template = extract_story_record(template_slot, template_format)
    reasons = _input_failures(source, template, profile)
    stash = confiscation_stash.Translation()
    if confiscation_stash.written(source):
        translated = confiscation_stash.translate(source, source_slot, template_format)
        if isinstance(translated, str):
            reasons.append(f"campaign source: Blackbird stash: {translated}")
        else:
            stash = translated
    if reasons:
        return rejected(plan, reasons)
    # The story the output must hold: the source's, with the stash in the target encoding.
    expected = _with_events(source, stash.events)
    # A refusal returns the incoming plan, so no tech re-plan or stripped loss survives it.
    carried, magic_failures = story_magic_tech_plan(plan, source_ir, target)
    carried = _without_replaced_losses(carried)
    # A save count clamped to the DS maximum and DS-only items left out or unequipped on SNES
    # stay reported, sidecar-captured losses; the platform cannot hold them, so they do not
    # block the story.
    guarded = replace(
        carried,
        losses=tuple(
            loss
            for loss in carried.losses
            if loss.field != _SAVE_COUNT and loss.reason not in _PLATFORM_LIMIT_REASONS
        ),
    )
    player = player_transfer_failure(
        guarded,
        "Campaign story",
        allow_captured_names=(source_format == "ds-raw" and template_format == "snes-raw")
        or source_ir.meta["source"]["region"] == "Japan",
    )
    reasons = [*magic_failures, *([] if player is None else [player])]
    reasons.extend(_new_member_failures(carried, source, template))
    if reasons:
        return rejected(plan, reasons)
    stash_writes = _stash_writes(stash)
    owned = {write.offset for write in carried.writes}
    owned.update(offset for write in stash_writes for offset in (write.offset, write.offset + 1))
    writes = [
        *_event_writes(expected, template, owned, ds_new_cycle),
        *_location_writes(source, template),
        *_party_writes(source, template_format),
        *stash_writes,
        *vehicle_writes(source_slot, source_format, template_slot, template_format, CAMPAIGN_GROUP),
    ]
    if template_format == "ds-raw":
        writes.extend(
            _ds_derived_writes(source, template_slot, stash.block, ds_cycle_marker, ds_new_cycle)
        )
    planned = _with_story(
        carried, writes, (source_slot, template_slot), template_format, source.locations[0].map_id
    )
    if template_format == "ds-raw" and ds_cycle_marker is None:
        planned = replace(planned, assumptions=(*planned.assumptions, PlanAssumption(
            field=f"{_STORY}.events[0x1FB]&0A",
            class_="derived",
            reason="DS unlock rule: event 1FB&0A = 0A when shared Black Omen event 0CC&02 is set, "
            "00 otherwise; other marker bits and DS-only quest/chest progress preserved. "
            "Qualified against every native corpus save and a played D3 emergence (M42).",
            chosen_value=0x0A if source.events[0x0CC] & 0x02 else 0,
        )))
    planned = _with_dropped_stash(planned, stash)
    planned = apply_tech_registry(planned, target=target)
    reasons = output_failures(planned, expected, template_slot, template_format)
    if reasons:
        return rejected(plan, reasons)
    return planned


def _with_events(record: StoryRecord, changes: dict[int, int]) -> StoryRecord:
    if not changes:
        return record
    events = bytearray(record.events)
    for index, value in changes.items():
        events[index] = value
    return replace(record, events=bytes(events))


def save_kind_problems(record: StoryRecord) -> tuple[str, ...]:
    """Why a record is neither a campaign world save nor a save-point field save."""

    if record.locations[0].map_id in WORLD_MAP_IDS:
        latch = record.events[_SAVE_POINT_LATCH] & ~_NEW_GAME_PLUS & 0xFF
        return world_save_problems(
            _with_events(record, {_SAVE_POINT_LATCH: latch}), CAMPAIGN_ZERO_EVENTS
        )
    if not record.events[_SAVE_POINT_LATCH] & 0x80:
        return (f"field save off a save point (0x{_SAVE_POINT_LATCH:03X}&80 is clear)",)
    return ()


def _input_failures(
    source: StoryRecord, template: StoryRecord, profile: CapabilityProfile
) -> list[str]:
    reasons: list[str] = []
    # Field init refreshes the secondary tuple (C00B86). Tertiary consumers
    # C00CB4/C03B85 follow transition writers C03AC8/C03B58/C03BB5; saved
    # tertiary residue cannot select a map. Only the primary tuple is loaded.
    if source.locations[0].map_id >= 0x1F8:
        reasons.append(
            "This save was made inside a DS-only area (Arena of the Ages, Lost Sanctum "
            "or Dimensional Vortex). Leave the area, save on the world map or at "
            "another save point, and convert that save."
        )
    reasons.extend(f"campaign source: {problem}" for problem in save_kind_problems(source))
    if source.events[_COUNTER] > SUPPORTED_THROUGH:
        reasons.append(
            f"campaign source counter 0x{source.events[_COUNTER]:02X} is past the corpus "
            f"evidence (through 0x{SUPPORTED_THROUGH:02X})"
        )
    for label, record in (("source", source), ("template", template)):
        reasons.extend(
            f"campaign {label} inventory is ambiguous: {error}" for error in record.inventory_errors
        )
    return reasons


def _without_replaced_losses(plan: ConversionPlan) -> ConversionPlan:
    """Drop the key and party-membership losses this plan replaces with its own writes."""

    replaced = (KEY_LOSS_REASON, MEMBERSHIP_REASON)
    return replace(plan, losses=tuple(loss for loss in plan.losses if loss.reason not in replaced))


def _new_member_failures(
    plan: ConversionPlan, source: StoryRecord, template: StoryRecord
) -> list[str]:
    """Every member the source makes active must travel with complete character writes."""

    fields = {write.field for write in plan.writes}
    return [
        f"campaign story needs complete character writes for new active member {name}"
        for name in sorted(set(_active_names(source)) - set(_active_names(template)))
        if not {f"canonical.characters.{name}.{field}" for field in CHARACTER_FIELDS} <= fields
    ]


def _active_names(record: StoryRecord) -> list[str]:
    return [PARTY_ID_TO_NAME[member] for member in record.roster[:3] if member in PARTY_ID_TO_NAME]


def _write(field: str, offset: int, encoding: str, value: int) -> PatchWrite:
    return PatchWrite("slot", field, offset, _LENGTHS[encoding], encoding, CAMPAIGN_GROUP, value)


def carried_mask(index: int) -> int:
    """The bits of event ``index`` the campaign carries from the source."""

    return 0xFF & ~DS_ONLY_EVENT_BITS.get(index, 0)


def _event_writes(
    source: StoryRecord, template: StoryRecord, owned: set[int], ds_new_cycle: bool
) -> list[PatchWrite]:
    """Every event whose carried bits differ, except the excluded ones and bytes another
    planner writes (the tech unit's magic access 0x1E0); ``output_failures`` checks those.
    A bound New Game+ cycle start zeroes the template's DS-only bits instead of keeping them."""

    base = EVENTS_OFFSET[template.format_id]
    cleared = _CYCLE_START_CLEARED if ds_new_cycle else {}
    writes: list[PatchWrite] = []
    for index in range(EVENT_COUNT):
        if index in EXCLUDED_EVENTS or base + index in owned:
            continue
        carried = carried_mask(index)
        kept = template.events[index] & ~carried & ~cleared.get(index, 0) & 0xFF
        value = (source.events[index] & carried) | kept
        if value != template.events[index]:
            writes.append(_write(f"{_STORY}.events[0x{index:03X}]", base + index, "u8", value))
    return writes


def _location_writes(source: StoryRecord, template: StoryRecord) -> list[PatchWrite]:
    """The three source tuples and, on DS output, the world copies and world mode bytes."""

    template_format = template.format_id
    writes: list[PatchWrite] = []
    for number, (offset, location) in enumerate(
        zip(LOCATION_OFFSETS[template_format], source.locations, strict=True)
    ):
        field = f"canonical.progress.locations[{number}]"
        writes.extend(
            (
                _write(f"{field}.map_id", offset, "u16le", location.map_id),
                _write(f"{field}.x", offset + 2, "u8", location.x),
                _write(f"{field}.y", offset + 3, "u8", location.y),
                _write(f"{field}.facing", offset + 4, "u8", location.facing),
            )
        )
    if template_format == "ds-raw" and not _same_ds_save_spot(source, template):
        writes.extend(_ds_world_writes(source))
    return writes


def _same_ds_save_spot(source: StoryRecord, template: StoryRecord) -> bool:
    """A DS template saved on the source's own tile and cycle (a return to the save the source
    came from) already holds the game's world copies and mode bytes for that spot. They are
    kept: two native field saves hold 0x2129 = 00 where the derivation writes 80, and a
    script-placed entrance copy can differ from the recorded one; both load the same."""

    here, there = source.locations[0], template.locations[0]
    if template.ds_world is None or here[:3] != there[:3]:
        return False
    new_game_plus = (source.events[_SAVE_POINT_LATCH] & _NEW_GAME_PLUS) >> 4
    return template.ds_world.modes[2] & 1 == new_game_plus


def _ds_world_writes(source: StoryRecord) -> list[PatchWrite]:
    """The DS world copies and mode bytes of the source's save kind. A world save copies its
    primary tile; a field save uses its area's entrance, or keeps the template's copies when
    the area has none (a script-only area)."""

    world = "canonical.progress.ds_world"
    primary = source.locations[0]
    if primary.map_id in WORLD_MAP_IDS:
        entrance: tuple[int, int] | None = (primary.x, primary.y)
        modes = tuple(allowed[0] for _, allowed in DS_MODE_BYTES)
    else:
        entrance = world_entrance(primary.map_id)
        modes = _END_OF_TIME_MODES if primary.map_id == _END_OF_TIME else _FIELD_MODES
    # 0x2129 bit 0 copies the New Game+ bit 0x1CF&10 in all 58 native DS corpus saves.
    new_game_plus = (source.events[_SAVE_POINT_LATCH] & _NEW_GAME_PLUS) >> 4
    modes = (*modes[:2], modes[2] | new_game_plus)
    writes = [
        _write(f"{world}.mode[0x{offset:X}]", offset, "u8", value)
        for (offset, _), value in zip(DS_MODE_BYTES, modes, strict=True)
    ]
    if entrance is not None:
        x, y = entrance
        writes.extend(
            (
                _write(f"{world}.entrance_x8", DS_ENTRANCE_OFFSET, "u16le", x * 8),
                _write(f"{world}.entrance_y8", DS_ENTRANCE_OFFSET + 2, "u16le", y * 8),
            )
        )
    return writes


@cache
def _entrances() -> dict[int, tuple[int, int]]:
    document = cast(
        dict[str, dict[str, list[int]]],
        json.loads(files("saveconv.data").joinpath("ds_world_entrances.json").read_text("utf-8")),
    )
    return {
        int(location, 16): (tile[0], tile[1])
        for table in ("derived", "recorded")
        for location, tile in document[table].items()
    }


def world_entrance(location: int) -> tuple[int, int] | None:
    """The world tile a DS field save at ``location`` records as its entrance, if known."""

    return _entrances().get(location)


def _party_writes(source: StoryRecord, template_format: StoryFormat) -> list[PatchWrite]:
    roster = ROSTER_OFFSET[template_format]
    return [
        *(
            _write(f"canonical.party.roster[{index}]", roster + index, "u8", value)
            for index, value in enumerate(source.roster)
        ),
        _write("canonical.party.joined_mask", JOINED_OFFSET[template_format], "u8", source.joined),
    ]


def reversed_joined(joined: int) -> int:
    """The joined mask (bit 7 is character ID 0) in character-ID bit order."""

    return int(f"{joined:08b}"[::-1], 2)


def ds_derived_bytes(
    source: StoryRecord, template_slot: bytes, cycle_marker: int | None = None,
    new_cycle: bool = False,
) -> dict[int, int]:
    """The DS-only join, era, script-block and engine bytes for the source's progress.

    ``new_cycle`` (bound sidecar evidence that the source's New Game+ cycle began after the
    capture) starts the cycle even on a template that already holds the cycle bits: no
    DS-only progress can have happened on SNES since that start.
    """

    counter = source.events[_COUNTER]
    marker, mask = ds_cycle.CYCLE_EVENT
    if (
        cycle_marker is not None
        and not cycle_marker & mask
        and source.events[_SAVE_POINT_LATCH] & _NEW_GAME_PLUS
    ):
        # A first-cycle capture under a New Game+ source: the cycle started on SNES after
        # the capture, so the source's latch decides (ds_history applies the same rule).
        cycle_marker = None
    values = _join_bytes(source, template_slot)
    if counter <= _SCRIPT_ZERO_THROUGH:
        values.update(dict.fromkeys((*_DS_SCRIPT_BLOCK[1:], *_DS_ENGINE_BYTES), 0))
    values[_DS_ERA_MASK] = _era_mask(source, template_slot[_DS_ERA_MASK])
    values[_DS_SCRIPT_FLAGS] = _script_flags(source, template_slot[_DS_SCRIPT_FLAGS])
    if (
        cycle_marker is None
        and source.events[_SAVE_POINT_LATCH] & _NEW_GAME_PLUS
        and (new_cycle or template_slot[EVENTS_OFFSET["ds-raw"] + marker] & mask != mask)
    ):
        # The ordinary derivation already owns the whole early-game script block;
        # its zeroes must not resurrect template scratch bits through a masked reset.
        values = ds_cycle.start_values(template_slot) | values
    latch, bit = _BLACKBIRD_LATCH
    if counter not in _BLACKBIRD_WINDOW:
        values[latch] = values.get(latch, template_slot[latch]) & ~bit
    if cycle_marker is not None:
        # Bound source evidence wins over M13's derivation from the SNES latch.
        values[EVENTS_OFFSET["ds-raw"] + marker] = cycle_marker
    else:
        # Black Omen emergence is shared (0CC&02); the DS adds gate flags
        # during that scene. Do not infer quest progress or change other bits.
        offset = EVENTS_OFFSET["ds-raw"] + marker
        current = values.get(offset, template_slot[offset])
        values[offset] = (current & ~0x0A) | (0x0A if source.events[0x0CC] & 0x02 else 0)
    return values


def _bits(*pairs: tuple[int, bool]) -> int:
    value = 0
    for bit, condition in pairs:
        value |= bit if condition else 0
    return value


def _join_bytes(source: StoryRecord, template_slot: bytes) -> dict[int, int]:
    """Names are entered as members join (Lucca's in the opening, Marle's in the scene that
    sets counter 08, Ayla's in the meeting that ends at 6F, the Epoch's with 0x0EE&80); the
    join path unlocks each member's Extras entry; movie history only gains watched bits.
    New Game+ restarts the joined mask but no DS code clears an Extras entry, so a New Game+
    source keeps the template's (ds_completion adds what the finished game proves)."""

    counter, events = source.events[_COUNTER], source.events
    members = reversed_joined(source.joined)  # bit i is character ID i
    kept_extras = 0xFF if events[_SAVE_POINT_LATCH] & _NEW_GAME_PLUS else 0x80
    marle = counter >= 0x08
    return {
        0xD5A: 0x05
        | (members & 0x58)
        | _bits(
            (0x02, marle),
            (0x20, counter >= 0x6F or bool(members & 0x20)),
            (0x80, bool(events[0x0EE] & 0x80)),
        ),
        0xD5B: 0x01 | _bits((0x02, marle)),
        0x20AE: (template_slot[0x20AE] & kept_extras) | (members & 0x7F),
        0x20AC: template_slot[0x20AC] | _movie_bits(counter),
        # First Epoch departure sets EF&10 before the movie-triggering warp.
        # CF is the first saveable post-Ocean-Palace counter (movie 9).
        0x20AD: template_slot[0x20AD]
        | _bits((0x01, bool(events[0x0EF] & 0x10)), (0x02, counter >= 0xCF)),
    }


def _movie_bits(counter: int) -> int:
    """Movies 3..7 are guaranteed after Robo's revival, Ayla's meeting, Magic Cave,
    Magus and the Dactyl flight. The DS movie setter only sets bits; ending/Extras
    movies have no shared story predicate. See data/ds_derived_byte_rules.json."""

    return _bits(
        (0x08, counter >= 0x3C),
        (0x10, counter >= 0x6F),
        (0x20, counter >= 0x87),
        (0x40, counter >= 0x8A),
        (0x80, counter >= 0x93),
    )


def _era_mask(source: StoryRecord, template: int) -> int:
    """0x2138: an era's bit is set by its arrival map (End of Time 0x1D0, 600 A.D. 0x071,
    2300 A.D. 0x0D0, Mystic Mountains 0x111, 12,000 B.C. 0x15F), each in the scene that sets
    the counter used here. At 6C the party may or may not have reached prehistory yet."""

    counter, events = source.events[_COUNTER], source.events
    value = _bits(
        (0x01, counter >= 0x48 or bool(events[0x0A8] & 0x40)),
        (0x02, counter >= 0x0C),
        (0x04, counter >= 0x33),
        (0x08, counter >= 0x6D),
        (0x10, counter >= 0x9F),
    )
    primary = source.locations[0].map_id
    if counter == 0x6C and primary == _PREHISTORY_WORLD:
        value |= 0x08
    elif counter == 0x6C and primary not in WORLD_MAP_IDS:
        value |= template & 0x08
    return value


def _script_flags(source: StoryRecord, template: int) -> int:
    """0x2166: menu reveal bits. Bits 0, 1 and 3 are set by the world minimap loader for
    worlds 0x1F1, 0x1F2 and 0x1F4; bits 2, 4 and 5 by the scenes that set 0x199&04 (or the
    Gaspar talk 0x0A8&40), 0x0AF&20 and 0x1A3&80. A save at 9F off world 0x1F4 keeps the
    template's bit 3."""

    counter, events = source.events[_COUNTER], source.events
    primary = source.locations[0].map_id
    value = _bits(
        (0x01, counter >= 0x0C or primary == 0x1F1),
        (0x02, counter >= 0x33 or primary == 0x1F2),
        (0x04, bool(events[0x199] & 0x04 or events[0x0A8] & 0x40)),
        (0x08, counter >= 0xA2 or primary == 0x1F4),
        (0x10, bool(events[0x0AF] & 0x20)),
        (0x20, bool(events[0x1A3] & 0x80)),
    )
    if counter == 0x9F and not value & 0x08:
        value |= template & 0x08
    return value


def _ds_derived_writes(
    source: StoryRecord, template_slot: bytes, stash_block: dict[int, int],
    cycle_marker: int | None, new_cycle: bool,
) -> list[PatchWrite]:
    """Derived DS bytes; the stash's script-block bytes come from ``_stash_writes``."""

    marker = None if new_cycle else cycle_marker
    values = ds_derived_bytes(source, template_slot, marker, new_cycle) | stash_block
    names: dict[int, str] = dict(_DS_JOIN_BYTES)
    return [
        _write(
            names.get(offset, _ds_derived_field(offset)),
            offset,
            "u8",
            value,
        )
        for offset, value in values.items()
        if value != template_slot[offset] and offset not in stash_block
    ]


def _ds_derived_field(offset: int) -> str:
    if offset == EVENTS_OFFSET["ds-raw"] + ds_cycle.CYCLE_EVENT[0]:
        return f"{_STORY}.events[0x1FB]"
    if offset >= 0x217C or any(
        start <= offset < start + length for start, length in ds_cycle.HISTORY_REGIONS.values()
    ):
        return f"canonical.ds_history.cycle_start[0x{offset:X}]"
    return f"canonical.progress.ds_script_block[0x{offset:X}]"


def _stash_writes(stash: confiscation_stash.Translation) -> list[PatchWrite]:
    """Every DS stash piece as one named u16 write, so sidecar restoration can return a
    DS-only piece that SNES left empty."""

    events_base = EVENTS_OFFSET["ds-raw"]
    return [
        _write(
            confiscation_stash.stash_field(party, part),
            confiscation_stash.ds_offsets(party, events_base)[part],
            "u16le",
            value,
        )
        for (party, part), value in stash.pieces.items()
    ]


def _with_dropped_stash(
    plan: ConversionPlan, stash: confiscation_stash.Translation
) -> ConversionPlan:
    """Report each DS-only stash piece SNES output leaves empty and keep it in the sidecar."""

    losses: list[PlanLoss] = []
    captures: list[SidecarCapture] = []
    for (party, part), item in stash.dropped.items():
        field = confiscation_stash.stash_field(party, part)
        empty = EMPTY_EQUIPMENT[part][0]
        losses.append(PlanLoss(field, "lossy", STASH_DS_ONLY_REASON, item, empty))
        captures.append(SidecarCapture(field, item, empty, STASH_DS_ONLY_REASON))
    return replace(
        plan,
        losses=plan.losses + tuple(losses),
        sidecar_captures=plan.sidecar_captures + tuple(captures),
    )


def _ds_key_writes(source_slot: bytes, template_slot: bytes) -> list[PatchWrite]:
    """The whole DS key list: the SNES source's keys in source bag order, then the template's
    own DS-only keys. Keep a template that already reads as that ordered list, including
    its holes and opaque flags, just as the name writer keeps equivalent glyph bytes."""

    entries: list[tuple[int, int]] = []
    for key in inspect_inventory(source_slot, "snes-raw")["keys"]:
        mapped = snes_to_ds_item(key["item_id"])
        assert mapped is not None  # inspect_inventory keeps only crosswalked keys
        entries.append((mapped.ds_id, key["count"]))
    entries.extend(
        (item["item_id"], item["count"])
        for item in inspect_inventory(template_slot, "ds-raw")["ds_only"]
        if item["item_id"] >> 12 == _DS_KEY_PREFIX
    )
    existing = [
        (int.from_bytes(template_slot[offset : offset + 2], "little"), template_slot[offset + 2])
        for offset in range(
            KEY_ITEMS_OFFSET,
            KEY_ITEMS_OFFSET + KEY_ITEMS_MAX * INVENTORY_ENTRY_SIZE,
            INVENTORY_ENTRY_SIZE,
        )
        if any(template_slot[offset : offset + 3])
    ]
    if existing == entries:
        return []
    writes: list[PatchWrite] = []
    for index in range(KEY_ITEMS_MAX):
        offset = KEY_ITEMS_OFFSET + index * INVENTORY_ENTRY_SIZE
        item_id, count = entries[index] if index < len(entries) else (0, 0)
        field = f"{_KEYS}[{index}]"
        # The fourth byte is 0 in every corpus key entry; writing it keeps a template byte
        # from attaching to a different key.
        writes.extend(
            (
                _write(f"{field}.ds_id", offset, "u16le", item_id),
                _write(f"{field}.count", offset + 2, "u8", count),
                _write(f"{field}.flags", offset + 3, "u8", 0),
            )
        )
    return writes


def _snes_bag(source_slot: bytes) -> list[PatchWrite]:
    """The whole SNES bag in the DS source's order (category, then list index), as the
    source-inventory planner writes it, so a return trip restores the player's arrangement:
    ordinary items first, then keys."""

    inventory = inspect_inventory(source_slot, "ds-raw")
    entries = [(item["item_id"], item["count"]) for item in inventory["ordinary"]]
    for key in inventory["keys"]:
        mapped = ds_to_snes_shared_item(key["item_id"])
        assert mapped is not None  # inspect_inventory keeps only crosswalked keys
        entries.append((mapped.ds_id, key["count"]))
    return list(snes_bag_writes(entries, set()))


def _with_story(
    plan: ConversionPlan,
    writes: Iterable[PatchWrite],
    slots: tuple[bytes, bytes],
    template_format: StoryFormat,
    source_map: int,
) -> ConversionPlan:
    """Replace the party and key handling of the player plan with the campaign writes."""

    source_slot, template_slot = slots

    if template_format == "ds-raw":
        inventory = _ds_key_writes(source_slot, template_slot)
        kept = [w for w in plan.writes if w.planner != "party"]
    else:
        inventory = _snes_bag(source_slot)
        kept = [w for w in plan.writes if w.planner not in ("party", "inventory")]
    return replace(
        plan,
        owned_field_groups=(*plan.owned_field_groups, CAMPAIGN_GROUP),
        writes=(*kept, *writes, *inventory),
        issues=tuple(issue for issue in plan.issues if not _carried_diagnostic(issue.field)),
        preserved_target_features=(
            *(f for f in plan.preserved_target_features if not _carried_diagnostic(f.field)),
            *(
                PreservedTargetFeature(
                    field=f"{_STORY}.events[0x{index:03X}]",
                    class_="preserve_target",
                    reason="Excluded battle scratch or Proto Dome counter stays template-owned",
                )
                for index in sorted(EXCLUDED_EVENTS)
            ),
        ),
        warnings=(*plan.warnings, *_warnings(template_format, source_map)),
    )


def _carried_diagnostic(field: str | None) -> bool:
    return field is not None and any(
        field == prefix or field.startswith((prefix + ".", prefix + "["))
        for prefix in _CARRIED_DIAGNOSTICS
    )


def _warnings(target_format: StoryFormat, source_map: int) -> tuple[str, ...]:
    if target_format != "ds-raw":
        return (RULE,)
    unknown = source_map not in WORLD_MAP_IDS and world_entrance(source_map) is None
    entrance = (
        (
            f"No recorded world entrance for field map 0x{source_map:03X}; the DS world copies "
            "stay the template's",
        )
        if unknown
        else ()
    )
    return (_ds_rule(), *entrance)


def _ds_rule() -> str:
    return (
        RULE + " DS-only bytes are checked against paired native saves through "
        f"0x{SUPPORTED_THROUGH:02X}."
    )


def output_failures(
    plan: ConversionPlan, source: StoryRecord, template_slot: bytes, template_format: StoryFormat
) -> list[str]:
    """Apply every planned write to the template and require the source's story record."""

    output = bytearray(template_slot)
    for write in plan.writes:
        if isinstance(write.value_preview, int):
            output[write.offset : write.offset + write.length] = write.value_preview.to_bytes(
                write.length, "little"
            )
    record = extract_story_record(bytes(output), template_format)
    reasons: list[str] = []
    # The tech unit keeps the template's magic-access bit 7; only bits 0-6 must match.
    differing = [
        index
        for index in range(EVENT_COUNT)
        if index not in EXCLUDED_EVENTS
        and (record.events[index] ^ source.events[index])
        & carried_mask(index)
        & (0x7F if index == _MAGIC_ACCESS else 0xFF)
    ]
    if differing:
        listed = ", ".join(f"0x{index:03X}" for index in differing)
        reasons.append(f"campaign output events differ from the source at {listed}")
    for label, actual, expected in (
        ("locations", record.locations, source.locations),
        ("roster", record.roster, source.roster),
        ("joined mask", record.joined, source.joined),
        ("key items", record.keys, source.keys),
    ):
        if actual != expected:
            reasons.append(f"campaign output {label} differ from the source")
    reasons.extend(f"campaign output: {problem}" for problem in save_kind_problems(record))
    return reasons


def rejected(plan: ConversionPlan, reasons: list[str]) -> ConversionPlan:
    """Block the story group. The campaign is the default, so the reason names the option
    that keeps the destination's story and moves player state only."""

    fallback = (
        " (to keep the destination's story and move player state only, use "
        "--keep-destination-story)"
    )
    reason = "; ".join(dict.fromkeys(reasons)) + fallback
    return replace(
        plan,
        blocked_field_groups=(
            *plan.blocked_field_groups,
            BlockedFieldGroup(group=CAMPAIGN_GROUP, reason=reason),
        ),
        issues=(
            *plan.issues,
            PlanIssue(
                field_group=CAMPAIGN_GROUP,
                field=_STORY,
                classification="blocked",
                severity="error",
                message=reason,
                default_action="blocked",
            ),
        ),
    )
