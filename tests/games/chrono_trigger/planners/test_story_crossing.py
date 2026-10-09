"""Synthetic tests for the story crossing, one window labelled 3b since
docs/research/story-stage3b-plan.md: the 2300 A.D. band (the Bike Key boundary,
docs/research/story-stage2-plan.md, and Robo's join, docs/research/story-stage2b-plan.md),
the Medina-to-Zombor world saves (2c, docs/research/story-stage2c-plan.md, extended by
docs/research/story-stage2d-plan.md), the End of Time save point
(docs/research/story-stage3-plan.md), the return from it to the world map
(docs/research/story-stage2e-plan.md) and the arrive hop from 2300 A.D. to it (3b), with
local-data checks that skip when the native saves are absent. Sections keep the label of
the stage that added them."""

from __future__ import annotations

import hashlib
import json
import os
import re
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest
from story_saves import (
    FORMATS,
    ROSTER,
    SOURCE_SLOT,
    TEMPLATE_SLOT,
    Save,
    assert_rejected,
    other,
    save,
    slot_base,
    story_baseline,
    story_error,
    write_checked,
)

from saveconv.cli import main as cli_main
from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PlanLoss,
    SidecarCapture,
)
from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_DS_STORY_CROSSING_EXPERIMENTAL,
    CHRONO_TRIGGER_DS_STORY_HISTORY_EXPERIMENTAL,
    CHRONO_TRIGGER_SNES_STORY_CROSSING_EXPERIMENTAL,
    CHRONO_TRIGGER_SNES_STORY_HISTORY_EXPERIMENTAL,
    CapabilityProfile,
)
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.core.sidecars.document import SidecarStory
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirection,
    DsToSnesExecution,
    get_write_target_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesToDsDirection,
    SnesToDsExecution,
    get_target_profile,
)
from saveconv.games.chrono_trigger.inventory_layout import KEY_ITEMS_OFFSET
from saveconv.games.chrono_trigger.planners import story_history
from saveconv.games.chrono_trigger.planners.ds_to_snes import build_ds_to_snes_plan
from saveconv.games.chrono_trigger.planners.party_state import (
    MEMBERSHIP_REASON,
    UNCONFIRMED_TARGET_REASON,
    UNKNOWN_POSITIONS_REASON,
)
from saveconv.games.chrono_trigger.planners.profiled import build_profiled_plan
from saveconv.games.chrono_trigger.planners.spekkio_unit import (
    grant_failures,
    grant_write_failures,
    output_failures,
    spekkio_tech_plan,
)
from saveconv.games.chrono_trigger.planners.story_crossing import (
    AFTER_MEDINA_BAN,
    ARRIVAL_AND_GRANT_BAN,
    BANGOR_BAN,
    BIKE_KEY_AND_JOIN_BAN,
    CHEST_31_BAN,
    DECLINED_VORTEX_BAN,
    EARLY_END_OF_TIME_BAN,
    END_OF_TIME,
    ERA_BAN,
    FACTORY_BAN,
    FACTORY_DETOUR_BAN,
    FACTORY_SAVE_BAN,
    FIGHT_BAN,
    GOLD_HELM_BAN,
    INN_BAN,
    JOIN_AND_ARRIVAL_BAN,
    JOIN_LAYOUTS,
    LEAVE_BAN,
    MEDINA_DOOR_BAN,
    POWER_TAB_BAN,
    RACE_BAN,
    ROBO_BAN,
    SWAP_BAN,
    WINDOW_3B,
    WORLD_CROSSING_BAN,
    ambush_ban,
    arrive_failures,
    arrive_plan,
    arrives_at_save_point,
    crosses_grant,
    hop_failures,
    is_arrive,
    join_plan,
    key_failure,
    leave_failures,
    location_owned_events,
    report_location_owned,
    report_stage,
    return_failures,
    save_point_of,
    tata_output_failures,
    tech_owns_magic,
    window_of,
    without_arrive_loss,
    without_join_loss,
)
from saveconv.games.chrono_trigger.planners.story_history import (
    NO_SIDECAR_WARNING,
    apply_story_history,
)
from saveconv.games.chrono_trigger.planners.techs import (
    TECH_PRESERVATION_REASONS,
    TechPreservedFeature,
)
from saveconv.games.chrono_trigger.release_check import check_manifest
from saveconv.games.chrono_trigger.story_report import StoryReportPayload
from saveconv.games.chrono_trigger.story_state import (
    EVENTS_OFFSET,
    LOCATION_OFFSETS,
    ROSTER_OFFSET,
    Location,
    StoryFormat,
    StoryRecord,
    extract_story_record,
    save_point_problems,
    world_save_problems,
)
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter

_CROSSING: dict[StoryFormat, CapabilityProfile] = {
    "ds-raw": CHRONO_TRIGGER_DS_STORY_CROSSING_EXPERIMENTAL,
    "snes-raw": CHRONO_TRIGGER_SNES_STORY_CROSSING_EXPERIMENTAL,
}
_HISTORY: dict[StoryFormat, CapabilityProfile] = {
    "ds-raw": CHRONO_TRIGGER_DS_STORY_HISTORY_EXPERIMENTAL,
    "snes-raw": CHRONO_TRIGGER_SNES_STORY_HISTORY_EXPERIMENTAL,
}
_CROSSING_ID = "chrono_trigger.x.story_crossing_experimental"
_BIKE_KEY, _SEED, _KEY = 0x5006, 0x5005, 0x5007
_SNES_KEYS = {0x5005: 0xD4, 0x5006: 0xD5, 0x5007: 0xD6, 0x5008: 0xD7, 0x500C: 0xDB}
# Every window world save holds these DS-only bytes; the rest of 0x2129..0x2178 is 0.
_DS_BLOCK = {0x2138: 0x06, 0x2166: 0x07}
_ARRIVAL, _ARRIS = (27, 55), (56, 45)
_BANGOR, _DOME = (0x0D0, 7, 13, 1), (0x0D6, 50, 30, 0)
# A played 33 -> 37 crossing: Lab 16 chests, food locker, the rat and the right console.
_PLAYED = {0x00E: 0xE0, 0x01B: 0x01, 0x0A4: 0x41, 0x0EC: 0x61}
_BIKE_KEY_PLAYED = {_KEY: 1, _BIKE_KEY: 1}
# The native pre-join roster of every 2300 A.D. window save before 0x3C (J3).
_PRE_JOIN = bytes.fromhex("00 02 01 81 82 80 80 80 80")


def _window(
    fmt: StoryFormat,
    slot: int,
    events: dict[int, int] | None = None,
    *,
    counter: int = 0x33,
    at: tuple[int, int] = _ARRIVAL,
    last: tuple[int, int, int, int] = _BANGOR,
    keys: dict[int, int] | None = None,
    patch: dict[int, int] | None = None,
    map_id: int = 0x1F2,
    roster: bytes = _PRE_JOIN,
    joined: int = 0xE8,
) -> Save:
    """A 2300 A.D. world save: primary at ``at`` on ``map_id``, secondary and tertiary
    ``last``, ``keys`` (DS IDs, default one 0x5007), ``roster`` and ``joined`` and DS-only
    bytes at the window value."""

    base = save(fmt, slot, {0x000: counter, **(events or {})}, roster=roster, joined=joined)
    raw = bytearray(base.raw)
    start = slot_base(fmt, slot)

    def put(offset: int, data: bytes) -> None:
        raw[start + offset : start + offset + len(data)] = data

    primary, secondary, tertiary = LOCATION_OFFSETS[fmt]
    put(primary, map_id.to_bytes(2, "little") + bytes((*at, 0)))
    for offset in (secondary, tertiary):
        put(offset, last[0].to_bytes(2, "little") + bytes(last[1:]))
    held = {_KEY: 1} if keys is None else keys
    if fmt == "ds-raw":
        put(0x2052, (at[0] * 8).to_bytes(2, "little") + (at[1] * 8).to_bytes(2, "little"))
        put(0x2129, bytes(0x50))
        put(0x43A, bytes(2))
        for offset, value in _DS_BLOCK.items():
            put(offset, bytes((value,)))
        put(KEY_ITEMS_OFFSET, bytes(4 * 4))
        for index, (key, count) in enumerate(held.items()):
            put(KEY_ITEMS_OFFSET + 4 * index, key.to_bytes(2, "little") + bytes((count, 0)))
    else:
        put(0, bytes(1))
        put(0x100, bytes(1))
        for index, (key, count) in enumerate(held.items()):
            put(index, bytes((_SNES_KEYS[key],)))
            put(0x100 + index, bytes((count,)))
    for offset, value in (patch or {}).items():
        put(offset, bytes((value,)))
    return Save(bytes(raw), fmt, slot)


def _played(
    fmt: StoryFormat,
    events: dict[int, int] | None = None,
    *,
    counter: int = 0x37,
    keys: dict[int, int] = _BIKE_KEY_PLAYED,
    roster: bytes = _PRE_JOIN,
) -> Save:
    """The source of a 33 -> 37 crossing played on ``fmt``: a world save at the Arris exit."""

    return _window(
        fmt,
        SOURCE_SLOT,
        _PLAYED | (events or {}),
        counter=counter,
        at=_ARRIS,
        last=_DOME,
        keys=keys,
        roster=roster,
    )


def _ordinary(source: Save, template: Save, profile: CapabilityProfile) -> ConversionPlan:
    build = build_profiled_plan if template.fmt == "ds-raw" else build_ds_to_snes_plan
    return build(
        source=source.ir,
        source_slot=SOURCE_SLOT,
        target=template.ir,
        target_slot=TEMPLATE_SLOT,
        profile=profile,
        policy=compatible_policy(),
    )


def _apply(
    ordinary: ConversionPlan,
    source: Save,
    template: Save,
    baseline: SidecarStory | None,
    profile: CapabilityProfile,
) -> ConversionPlan:
    return apply_story_history(
        ordinary,
        source_slot=source.slot,
        source_format=source.fmt,
        source_ir=source.ir,
        template_slot=template.slot,
        template_format=template.fmt,
        target=template.ir,
        baseline=baseline,
        profile=profile,
    )


def _plan(
    source: Save,
    template: Save,
    baseline: SidecarStory | None = None,
    profile: CapabilityProfile | None = None,
) -> ConversionPlan:
    profile = profile or _CROSSING[template.fmt]
    return _apply(_ordinary(source, template, profile), source, template, baseline, profile)


def _return(
    fmt: StoryFormat,
    source: Save,
    *,
    ancestor: Save | None = None,
    template: Save | None = None,
    profile: CapabilityProfile | None = None,
    profile_id: str = _CROSSING_ID,
) -> tuple[ConversionPlan, Save]:
    """Return into ``fmt``: the template is the origin, the ancestor its exported hop."""

    origin = template or _window(fmt, TEMPLATE_SLOT)
    ancestor = ancestor or _window(other(fmt), SOURCE_SLOT)
    baseline = story_baseline(origin, ancestor, profile_id)
    return _plan(source, origin, baseline, profile), origin


def _story_writes(plan: ConversionPlan) -> list[tuple[str, int, object]]:
    return sorted(
        (
            (write.field, write.offset, write.value_preview)
            for write in plan.writes
            if write.planner in ("story_history", "story_crossing")
        ),
        key=lambda item: item[1],
    )


def _location_writes(
    fmt: StoryFormat,
    primary: tuple[int, int, int, int],
    last: tuple[int, int, int, int] = _DOME,
) -> list[tuple[str, int, object]]:
    writes: list[tuple[str, int, object]] = []
    for number, (offset, (map_id, x, y, facing)) in enumerate(
        zip(LOCATION_OFFSETS[fmt], (primary, last, last), strict=True)
    ):
        field = f"canonical.progress.locations[{number}]"
        writes += [
            (f"{field}.map_id", offset, map_id),
            (f"{field}.x", offset + 2, x),
            (f"{field}.y", offset + 3, y),
            (f"{field}.facing", offset + 4, facing),
        ]
    return writes


def _event_writes(fmt: StoryFormat, events: dict[int, int]) -> list[tuple[str, int, object]]:
    base = EVENTS_OFFSET[fmt]
    return [
        (f"canonical.progress.story_state.events[0x{index:03X}]", base + index, value)
        for index, value in events.items()
    ]


def _output_slot(output: bytes, fmt: StoryFormat) -> bytes:
    slots = ds.extract_slots(output) if fmt == "ds-raw" else snes.extract_slots(output)
    return slots[TEMPLATE_SLOT].data


# Writes of an accepted return.


@pytest.mark.parametrize("fmt", FORMATS)
def test_crossing_writes_exactly_counter_events_bike_key_locations_and_ds_copies(
    fmt: StoryFormat,
) -> None:
    """Test 3: a 33 -> 37 return that also turns the right console off again."""

    console = {0x0A4: 0x40}
    source = _played(other(fmt), {0x0A4: 0x21})
    plan, template = _return(
        fmt,
        source,
        ancestor=_window(other(fmt), SOURCE_SLOT, console),
        template=_window(fmt, TEMPLATE_SLOT, console),
    )

    events = {0x000: 0x37, 0x00E: 0xE0, 0x01B: 0x01, 0x0A4: 0x21, 0x0EC: 0x61}
    expected = _event_writes(fmt, events) + _location_writes(fmt, (0x1F2, *_ARRIS, 0))
    if fmt == "ds-raw":
        expected += [
            ("canonical.inventory.key_item[1].ds_id", 0xBB8, _BIKE_KEY),
            ("canonical.inventory.key_item[1].count", 0xBBA, 1),
            ("canonical.progress.ds_world.entrance_x8", 0x2052, 448),
            ("canonical.progress.ds_world.entrance_y8", 0x2054, 360),
        ]
    else:
        # The source-inventory pair at the first empty index is replaced, not added beside.
        expected += [
            ("canonical.inventory.native_items[1].snes_id", 0x001, 0xD5),
            ("canonical.inventory.native_items[1].count", 0x101, 1),
        ]
        assert [
            write.planner
            for write in plan.writes
            if write.field.startswith("canonical.inventory.native_items[1].")
        ] == ["story_crossing", "story_crossing"]
    assert _story_writes(plan) == sorted(expected, key=lambda item: item[1])
    assert {"story_history", "story_crossing"} <= set(plan.owned_field_groups)
    assert any("story crossing, stage 3b" in warning for warning in plan.warnings)
    output = extract_story_record(_output_slot(write_checked(plan, template), fmt), fmt)
    expected_events = bytearray(template.slot[EVENTS_OFFSET[fmt] : EVENTS_OFFSET[fmt] + 512])
    for index, value in events.items():
        expected_events[index] = value
    assert output.events == bytes(expected_events)
    assert output.keys == ((_BIKE_KEY, 1), (_KEY, 1))
    assert output.locations == extract_story_record(source.slot, source.fmt).locations
    assert output.roster == extract_story_record(template.slot, fmt).roster
    if fmt == "ds-raw":
        assert output.ds_world is not None
        assert (output.ds_world.entrance_x8, output.ds_world.entrance_y8) == (448, 360)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(("event", "value"), [(0x1EC, 0x01), (0x14C, 0x10)])
def test_a_crossing_leaves_excluded_events_the_leg_changed_alone(
    fmt: StoryFormat, event: int, value: int
) -> None:
    """S0 and S2: a source whose leg lost a battle (0x1EC) or touched the Proto Dome Portal
    (0x14C) neither rejects nor carries the byte."""

    plan, template = _return(fmt, _played(other(fmt), {event: value}))

    offset = EVENTS_OFFSET[fmt] + event
    assert not any(write.offset == offset for write in plan.writes)
    assert any("story crossing, stage 3b" in warning for warning in plan.warnings)
    output = _output_slot(write_checked(plan, template), fmt)
    assert output[offset] == template.slot[offset] == 0


@pytest.mark.parametrize("fmt", FORMATS)
def test_crossing_replaces_location_and_key_preservation_notes(fmt: StoryFormat) -> None:
    plan, _ = _return(fmt, _played(other(fmt)))

    fields = {feature.field for feature in plan.preserved_target_features}
    assert "canonical.inventory.key_item.other_keys" in fields
    assert not fields & {
        "canonical.inventory.key_item",
        "canonical.progress.position",
        "canonical.progress.world",
    }
    assert not any(
        issue.field in ("canonical.progress.position", "canonical.progress.world")
        for issue in plan.issues
    )
    # Only the known template-preservation notes are dropped; any other note stays.
    source, template = _played(other(fmt)), _window(fmt, TEMPLATE_SLOT)
    ordinary = _ordinary(source, template, _CROSSING[fmt])
    assert {i.field for i in ordinary.issues} >= {
        "canonical.progress.position",
        "canonical.progress.world",
    }
    other_note = PlanIssue(
        field_group="progress",
        field="canonical.progress.position",
        classification="preserve_target",
        severity="info",
        message="another position note",
    )
    noted = _apply(
        replace(ordinary, issues=(*ordinary.issues, other_note)),
        source,
        template,
        story_baseline(template, _window(other(fmt), SOURCE_SLOT), _CROSSING_ID),
        _CROSSING[fmt],
    )
    assert [i for i in noted.issues if i.field == "canonical.progress.position"] == [other_note]
    # Without a key gain the key note stays; the location still travels.
    plain, _ = _return(fmt, _window(other(fmt), SOURCE_SLOT, {0x00E: 0x20}, at=(30, 50)))
    assert "canonical.inventory.key_item" in {f.field for f in plain.preserved_target_features}
    assert ("canonical.progress.locations[0].x", LOCATION_OFFSETS[fmt][0] + 2, 30) in (
        _story_writes(plain)
    )


@pytest.mark.parametrize("fmt", FORMATS)
def test_anchor_inside_the_window_writes_no_story(fmt: StoryFormat) -> None:
    template = _window(fmt, TEMPLATE_SLOT)

    plan = _plan(_window(other(fmt), SOURCE_SLOT), template)

    assert _story_writes(plan) == []
    assert NO_SIDECAR_WARNING in plan.warnings
    write_checked(plan, template)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("crossing", [False, True])
def test_world_flag_two_anchors_without_acquiring_flag_write_ownership(
    fmt: StoryFormat, crossing: bool
) -> None:
    source_fmt = other(fmt)
    source = _window(source_fmt, SOURCE_SLOT, patch={0x2050: 2} if source_fmt == "ds-raw" else {})
    template = _window(fmt, TEMPLATE_SLOT, patch={0x2050: 2} if fmt == "ds-raw" else {})
    profile = _CROSSING[fmt] if crossing else _HISTORY[fmt]

    plan = _plan(source, template, profile=profile)

    assert _story_writes(plan) == []
    output = _output_slot(write_checked(plan, template), fmt)
    assert world_save_problems(extract_story_record(output, fmt)) == ()
    if fmt == "ds-raw":
        assert output[0x2050] == 2


@pytest.mark.parametrize("fmt", FORMATS)
def test_world_flag_two_return_keeps_the_target_flag(fmt: StoryFormat) -> None:
    source_fmt = other(fmt)
    source = _window(
        source_fmt,
        SOURCE_SLOT,
        {0x00E: 0x20},
        at=(30, 50),
        patch={0x2050: 2} if source_fmt == "ds-raw" else {},
    )
    template = _window(fmt, TEMPLATE_SLOT, patch={0x2050: 2} if fmt == "ds-raw" else {})

    plan, _ = _return(fmt, source, template=template)

    assert not any(write.offset == 0x2050 for write in plan.writes)
    output = extract_story_record(_output_slot(write_checked(plan, template), fmt), fmt)
    assert output.locations == extract_story_record(source.slot, source_fmt).locations
    assert output.events[0x00E] == 0x20
    assert world_save_problems(output) == ()
    if output.ds_world is not None:
        assert output.ds_world.modes == (5, 2, 0)


@pytest.mark.parametrize("fmt", FORMATS)
def test_world_flag_two_does_not_admit_the_summit_counter(fmt: StoryFormat) -> None:
    source_fmt = other(fmt)
    source = _window(
        source_fmt,
        SOURCE_SLOT,
        counter=0x60,
        map_id=0x1F1,
        patch={0x2050: 2} if source_fmt == "ds-raw" else {},
    )
    template = _window(
        fmt,
        TEMPLATE_SLOT,
        counter=0x60,
        map_id=0x1F1,
        patch={0x2050: 2} if fmt == "ds-raw" else {},
    )
    assert world_save_problems(extract_story_record(source.slot, source_fmt)) == ()

    assert_rejected(
        _plan(source, template),
        template,
        "outside the story-crossing windows: source counter 0x60 on map 0x1F1",
        "outside the story-crossing windows: template counter 0x60 on map 0x1F1",
    )


# Exact loss stripping (test 4).


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_valid_crossing_strips_exactly_the_bike_key_loss(fmt: StoryFormat) -> None:
    source = _played(other(fmt))
    template = _window(fmt, TEMPLATE_SLOT)
    ordinary = _ordinary(source, template, _CROSSING[fmt])
    key_id = _BIKE_KEY if source.fmt == "ds-raw" else 0xD5

    plan = _apply(
        ordinary,
        source,
        template,
        story_baseline(template, _window(other(fmt), SOURCE_SLOT), _CROSSING_ID),
        _CROSSING[fmt],
    )

    assert ordinary.losses == (
        PlanLoss(
            field=f"canonical.inventory.key_item[0x{key_id:X}]",
            class_="lossy",
            reason="key items follow preserved template story state",
            source_value=1,
            written_value=0,
            severity="warning",
        ),
    )
    assert plan.losses == ()
    assert not any(issue.severity == "error" for issue in plan.issues)


_PLAYER = "Story history requires loss-free player transfer"


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("keys", "expected"),
    [
        ({_KEY: 1, _BIKE_KEY: 1, _SEED: 1}, "key change not admitted"),
        ({_KEY: 1, _BIKE_KEY: 2}, "key change not admitted"),
    ],
)
def test_other_key_gains_keep_every_loss(
    fmt: StoryFormat, keys: dict[int, int], expected: str
) -> None:
    """A Bike Key with a Seed, or a Bike Key count of 2, strips nothing."""

    template = _window(fmt, TEMPLATE_SLOT)
    plan, _ = _return(fmt, _played(other(fmt), keys=keys), template=template)

    assert_rejected(plan, template, _PLAYER, expected)


@pytest.mark.parametrize("fmt", FORMATS)
def test_an_anchor_strips_no_bike_key_loss(fmt: StoryFormat) -> None:
    template = _window(fmt, TEMPLATE_SLOT)

    plan = _plan(_played(other(fmt)), template)

    assert_rejected(plan, template, _PLAYER, "not a first-hop pair: keys differ")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("damage", ["reason", "gold"])
def test_a_differing_or_unrelated_loss_still_rejects(fmt: StoryFormat, damage: str) -> None:
    source = _played(other(fmt))
    template = _window(fmt, TEMPLATE_SLOT)
    ordinary = _ordinary(source, template, _CROSSING[fmt])
    (bike_key_loss,) = ordinary.losses
    gold = PlanLoss(field="canonical.resources.gold", class_="lossy", reason="clamped")
    losses = (
        (replace(bike_key_loss, reason="key items differ"),)
        if damage == "reason"
        else (bike_key_loss, gold)
    )
    baseline = story_baseline(template, _window(other(fmt), SOURCE_SLOT), _CROSSING_ID)

    plan = _apply(replace(ordinary, losses=losses), source, template, baseline, _CROSSING[fmt])

    assert_rejected(plan, template, _PLAYER)


# W6 keys.


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ("template", "key change not admitted: template keys differ from the ancestor's"),
        ("lost", "key change not admitted: source keys [] are not the ancestor's [0x5007x1]"),
        ("other", "source keys [0x5007x1, 0x5008x1] are not the ancestor's [0x5007x1] plus"),
    ],
)
def test_key_changes_other_than_one_bike_key_reject(
    fmt: StoryFormat, change: str, expected: str
) -> None:
    keys = {_KEY: 1, 0x5008: 1}
    template = _window(fmt, TEMPLATE_SLOT, keys=keys if change == "template" else None)
    source = {
        "template": _window(other(fmt), SOURCE_SLOT),
        "lost": _window(other(fmt), SOURCE_SLOT, keys={}),
        "other": _window(other(fmt), SOURCE_SLOT, keys=keys),
    }[change]

    plan, _ = _return(fmt, source, template=template)

    assert_rejected(plan, template, expected)


_NO_POSITION = (
    "key change not admitted: no free key position for the Bike Key "
    "(a full or holed DS key list, or a full SNES bag)"
)


def test_a_bike_key_needs_a_free_snes_position() -> None:
    """W6: the SNES Bike Key goes to an index the source-inventory plan leaves empty."""

    template = extract_story_record(_window("snes-raw", TEMPLATE_SLOT).slot, "snes-raw")
    ancestor = extract_story_record(_window("ds-raw", SOURCE_SLOT).slot, "ds-raw")
    source = extract_story_record(_played("ds-raw").slot, "ds-raw")
    plan = _plan(_played("ds-raw"), _window("snes-raw", TEMPLATE_SLOT))
    no_inventory = replace(plan, writes=())

    assert key_failure(plan, ancestor, source, template, b"", WINDOW_3B) is None
    assert key_failure(no_inventory, ancestor, source, template, b"", WINDOW_3B) == _NO_POSITION


def test_a_bike_key_needs_a_free_entry_in_a_full_ds_key_list() -> None:
    window = _window("ds-raw", TEMPLATE_SLOT)
    template = extract_story_record(window.slot, "ds-raw")
    ancestor = extract_story_record(_window("snes-raw", SOURCE_SLOT).slot, "snes-raw")
    source = extract_story_record(_played("snes-raw").slot, "snes-raw")
    full = bytearray(window.slot)
    for index in range(45):
        full[KEY_ITEMS_OFFSET + 4 * index + 2] |= 1
    plan = ConversionPlan(meta=_plan(_played("snes-raw"), window).meta)

    assert key_failure(plan, ancestor, source, template, window.slot, WINDOW_3B) is None
    assert key_failure(plan, ancestor, source, template, bytes(full), WINDOW_3B) == _NO_POSITION


def test_a_hole_in_the_ds_key_list_rejects_the_bike_key() -> None:
    """The game's handling of a holed key list is unverified, so the crossing fails closed."""

    keys = {_KEY: 1, 0x5008: 1}
    # Move the second key from entry 1 to entry 2, leaving entry 1 empty.
    hole = {0xBB8: 0, 0xBB9: 0, 0xBBA: 0, 0xBBC: 0x08, 0xBBD: 0x50, 0xBBE: 1}
    template = _window("ds-raw", TEMPLATE_SLOT, keys=keys, patch=hole)

    plan, _ = _return(
        "ds-raw",
        _played("snes-raw", keys=keys | {_BIKE_KEY: 1}),
        ancestor=_window("snes-raw", SOURCE_SLOT, keys=keys),
        template=template,
    )

    assert_rejected(plan, template, _NO_POSITION, "Story history requires loss-free player")


# W2 window and counter regression.


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("role", ["ancestor", "source", "template"])
@pytest.mark.parametrize("counter", [0x35, 0x36, 0x42])
def test_every_save_of_a_return_must_hold_a_window_counter(
    fmt: StoryFormat, role: str, counter: int
) -> None:
    def make(save_fmt: StoryFormat, slot: int, name: str) -> Save:
        return _window(save_fmt, slot, counter=counter if role == name else 0x33)

    template = make(fmt, TEMPLATE_SLOT, "template")
    plan, _ = _return(
        fmt,
        make(other(fmt), SOURCE_SLOT, "source"),
        ancestor=make(other(fmt), SOURCE_SLOT, "ancestor"),
        template=template,
    )

    assert_rejected(
        plan,
        template,
        f"outside the story-crossing windows: {role} counter 0x{counter:02X} on map 0x1F2",
    )


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_window_return_needs_the_2300_world_map_and_no_counter_regression(
    fmt: StoryFormat,
) -> None:
    template = _window(fmt, TEMPLATE_SLOT)
    elsewhere, _ = _return(fmt, _window(other(fmt), SOURCE_SLOT, map_id=0x1F1), template=template)
    assert_rejected(
        elsewhere, template, "outside the story-crossing windows: source counter 0x33 on map 0x1F1"
    )

    ahead = _window(fmt, TEMPLATE_SLOT, counter=0x37, keys=_BIKE_KEY_PLAYED)
    fell, _ = _return(
        fmt,
        _window(other(fmt), SOURCE_SLOT, counter=0x34),
        ancestor=_window(other(fmt), SOURCE_SLOT, counter=0x37, keys=_BIKE_KEY_PLAYED),
        template=ahead,
    )
    assert_rejected(fell, ahead, "story counter fell from 0x37 to 0x34")


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_crossing_anchor_outside_the_window_rejects(fmt: StoryFormat) -> None:
    """N1: the crossing profile applies W2 to first hops too."""

    template = _window(fmt, TEMPLATE_SLOT, counter=0x21, map_id=0x1F1)

    plan = _plan(_window(other(fmt), SOURCE_SLOT, counter=0x21, map_id=0x1F1), template)

    assert_rejected(
        plan,
        template,
        "outside the story-crossing windows: source counter 0x21 on map 0x1F1",
        "outside the story-crossing windows: template counter 0x21 on map 0x1F1",
    )


# W3 DS-only bytes.


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("offset", [0x2166, 0x2140, 0x43A, 0x43B])
def test_ds_only_bytes_must_hold_the_window_value(fmt: StoryFormat, offset: int) -> None:
    """The DS source (DS -> SNES) or the DS template (SNES -> DS) is checked."""

    value = 0x0F if offset == 0x2166 else 0x01
    if fmt == "snes-raw":
        template = _window(fmt, TEMPLATE_SLOT)
        source, label = _window("ds-raw", SOURCE_SLOT, patch={offset: value}), "source"
    else:
        template = _window(fmt, TEMPLATE_SLOT, patch={offset: value})
        source, label = _window("snes-raw", SOURCE_SLOT), "template"

    plan, _ = _return(fmt, source, template=template)

    assert_rejected(
        plan,
        template,
        f"{label} DS-only script block differs from the 3b window value at 0x{offset:X}",
    )


# W10 two-way rule.


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("counter", "keys", "expected"),
    [
        (0x37, {_KEY: 1}, "source lacks the Bike Key at counter 0x37"),
        (0x34, _BIKE_KEY_PLAYED, "source holds the Bike Key at counter 0x34"),
        (0x33, {_KEY: 1, _SEED: 1}, "source holds the Seed"),
        (0x34, {_KEY: 1, _SEED: 1}, "source holds the Seed"),
        (0x37, {_KEY: 1, _SEED: 1, _BIKE_KEY: 1}, "source holds the Seed"),
        # Only the counter would move: a Bike Key count of 2 is not carried.
        (0x37, {_KEY: 1, _BIKE_KEY: 2}, "planned output lacks the Bike Key at counter 0x37"),
    ],
)
def test_partial_crossings_break_the_two_way_rule(
    fmt: StoryFormat, counter: int, keys: dict[int, int], expected: str
) -> None:
    template = _window(fmt, TEMPLATE_SLOT)

    plan, _ = _return(fmt, _played(other(fmt), counter=counter, keys=keys), template=template)

    assert_rejected(plan, template, f"Bike Key and story counter disagree: {expected}")


@pytest.mark.parametrize("fmt", FORMATS)
def test_the_two_way_rule_also_binds_the_ancestor(fmt: StoryFormat) -> None:
    template = _window(fmt, TEMPLATE_SLOT, counter=0x37, keys=_BIKE_KEY_PLAYED)

    plan, _ = _return(
        fmt,
        _window(other(fmt), SOURCE_SLOT, counter=0x37, keys=_BIKE_KEY_PLAYED),
        ancestor=_window(other(fmt), SOURCE_SLOT, counter=0x37, keys=_BIKE_KEY_PLAYED | {_SEED: 1}),
        template=template,
    )

    assert_rejected(plan, template, "Bike Key and story counter disagree: ancestor holds the Seed")


@pytest.mark.parametrize("fmt", FORMATS)
def test_the_two_way_rule_also_binds_the_template(fmt: StoryFormat) -> None:
    template = _window(fmt, TEMPLATE_SLOT, counter=0x37)

    plan = _plan(_window(other(fmt), SOURCE_SLOT, counter=0x37), template)

    assert_rejected(
        plan, template, "Bike Key and story counter disagree: template lacks the Bike Key"
    )


# W5 magic access, W8 location, D3', D6 and D7.


@pytest.mark.parametrize("fmt", FORMATS)
def test_magic_access_must_agree_with_the_tech_plan(fmt: StoryFormat) -> None:
    template = _window(fmt, TEMPLATE_SLOT)
    plan, _ = _return(fmt, _played(other(fmt), {0x1E0: 0x01}), template=template)
    assert_rejected(plan, template, "magic access 0x1E0 must agree with the tech plan")

    source = _played(other(fmt))
    ordinary = _ordinary(source, template, _CROSSING[fmt])
    tech = replace(
        ordinary,
        writes=tuple(
            replace(write, value_preview=0x02)
            if write.field == "canonical.techs.magic_access_mask"
            else write
            for write in ordinary.writes
        ),
    )
    baseline = story_baseline(template, _window(other(fmt), SOURCE_SLOT), _CROSSING_ID)
    rejected = _apply(tech, source, template, baseline, _CROSSING[fmt])
    assert_rejected(rejected, template, "magic access 0x1E0 must agree with the tech plan")


@pytest.mark.parametrize("fmt", FORMATS)
def test_the_template_location_must_equal_the_ancestor(fmt: StoryFormat) -> None:
    template = _window(fmt, TEMPLATE_SLOT)

    plan, _ = _return(
        fmt,
        _played(other(fmt)),
        ancestor=_window(other(fmt), SOURCE_SLOT, at=(30, 50)),
        template=template,
    )

    assert_rejected(plan, template, "template location differs from the ancestor")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ("roster", "not supported in the 3b window: roster"),
        ("event", "not supported in the 3b window: story events 0x0EC"),
    ],
)
def test_crossing_scope_holds_the_roster_and_unadmitted_events(
    fmt: StoryFormat, change: str, expected: str
) -> None:
    template = _window(fmt, TEMPLATE_SLOT)
    source = (
        _played(other(fmt), roster=bytes.fromhex("00 01 02 81 82 80 80 80 80"))
        if change == "roster"
        else _played(other(fmt), {0x0EC: 0x71})
    )

    plan, _ = _return(fmt, source, template=template)

    assert_rejected(plan, template, expected)


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_cleared_bitfield_rejects_but_a_cleared_value_entry_travels(fmt: StoryFormat) -> None:
    """D6 covers bitfield entries only; 0x0A4&40 is a value entry (a console toggled back)."""

    rat = {0x0EC: 0x61}
    template = _window(fmt, TEMPLATE_SLOT, rat)
    cleared, _ = _return(
        fmt,
        _window(other(fmt), SOURCE_SLOT, {0x0EC: 0x21}),
        ancestor=_window(other(fmt), SOURCE_SLOT, rat),
        template=template,
    )
    assert_rejected(cleared, template, "pickup or flag cleared: 0x0EC&40")

    console = {0x0A4: 0x40}
    toggled, _ = _return(
        fmt,
        _window(other(fmt), SOURCE_SLOT),
        ancestor=_window(other(fmt), SOURCE_SLOT, console),
        template=_window(fmt, TEMPLATE_SLOT, console),
    )
    assert _event_writes(fmt, {0x0A4: 0x00})[0] in _story_writes(toggled)


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_template_that_differs_from_the_ancestor_on_a_changed_bit_rejects(
    fmt: StoryFormat,
) -> None:
    template = _window(fmt, TEMPLATE_SLOT, {0x0A4: 0x20})

    plan, _ = _return(fmt, _window(other(fmt), SOURCE_SLOT, {0x0A4: 0x20}), template=template)

    assert_rejected(plan, template, "template and ancestor disagree at 0x0A4&20")


# Profiles (test 9).


@pytest.mark.parametrize("fmt", FORMATS)
def test_the_stage_1a_profile_rejects_a_crossing(fmt: StoryFormat) -> None:
    template = _window(fmt, TEMPLATE_SLOT)

    plan, _ = _return(fmt, _played(other(fmt)), template=template, profile=_HISTORY[fmt])

    assert_rejected(
        plan, template, "outside stage 1a: counter, keys, story events 0x000, 0x0A4, 0x0EC"
    )


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("profile_id", "crossing"),
    [
        ("chrono_trigger.x.story_history_experimental", True),
        (_CROSSING_ID, False),
    ],
)
def test_either_story_profile_accepts_the_other_ones_sidecar(
    fmt: StoryFormat, profile_id: str, crossing: bool
) -> None:
    """D0: a crossing return may follow a stage-1a hop and the reverse."""

    profile = _CROSSING[fmt] if crossing else _HISTORY[fmt]
    plan, template = _return(
        fmt,
        _window(other(fmt), SOURCE_SLOT, {0x00E: 0x20}),
        profile=profile,
        profile_id=profile_id,
    )

    assert _event_writes(fmt, {0x00E: 0x20})[0] in _story_writes(plan)
    write_checked(plan, template)


# The published report schema, checked with a minimal validator for the keywords its story
# section uses (the repository has no JSON Schema dependency); an unknown keyword fails.

_REPORT_SCHEMA = cast(
    dict[str, object],
    json.loads(Path("schemas/conversion-report.schema.json").read_text(encoding="utf-8")),
)
_STORY_SCHEMA = cast(
    dict[str, object], cast(dict[str, object], _REPORT_SCHEMA["properties"])["story"]
)
_KEYWORDS = frozenset(
    (
        "type",
        "required",
        "properties",
        "additionalProperties",
        "enum",
        "const",
        "oneOf",
        "items",
        "pattern",
        "description",
    )
)
_JSON_TYPES: dict[str, Callable[[object], bool]] = {
    "object": lambda value: isinstance(value, dict),
    "array": lambda value: isinstance(value, list),
    "string": lambda value: isinstance(value, str),
    "integer": lambda value: isinstance(value, int) and not isinstance(value, bool),
    "boolean": lambda value: isinstance(value, bool),
    "null": lambda value: value is None,
}


def _object_errors(value: dict[str, object], schema: dict[str, object], path: str) -> list[str]:
    properties = cast(dict[str, dict[str, object]], schema.get("properties", {}))
    errors = [
        f"{path}: missing {key}"
        for key in cast(list[str], schema.get("required", []))
        if key not in value
    ]
    extra = schema.get("additionalProperties", True)
    for key, item in value.items():
        if key in properties:
            errors += _schema_errors(item, properties[key], f"{path}.{key}")
        elif extra is False:
            errors.append(f"{path}: unexpected {key}")
        elif isinstance(extra, dict):
            errors += _schema_errors(item, cast(dict[str, object], extra), f"{path}.{key}")
    return errors


def _scalar_error(value: object, schema: dict[str, object], path: str) -> str | None:
    """The type, const, enum and pattern checks."""

    types = schema.get("type")
    names = [types] if isinstance(types, str) else cast(list[str], types or [])
    if names and not any(_JSON_TYPES[name](value) for name in names):
        return f"{path}: {value!r} is not {names}"
    if "const" in schema and value != schema["const"]:
        return f"{path}: {value!r} is not {schema['const']!r}"
    if "enum" in schema and value not in cast(list[object], schema["enum"]):
        return f"{path}: {value!r} is not one of {schema['enum']}"
    pattern = schema.get("pattern")
    if isinstance(pattern, str) and isinstance(value, str) and not re.search(pattern, value):
        return f"{path}: {value!r} does not match {pattern}"
    return None


def _schema_errors(value: object, schema: dict[str, object], path: str) -> list[str]:
    assert set(schema) <= _KEYWORDS, f"{path}: unsupported keywords {set(schema) - _KEYWORDS}"
    if "oneOf" in schema:
        branches = cast(list[dict[str, object]], schema["oneOf"])
        matches = sum(not _schema_errors(value, branch, path) for branch in branches)
        return [] if matches == 1 else [f"{path}: matches {matches} oneOf branches"]
    scalar = _scalar_error(value, schema, path)
    if scalar is not None:
        return [scalar]
    if isinstance(value, dict):
        return _object_errors(cast(dict[str, object], value), schema, path)
    if isinstance(value, list) and "items" in schema:
        items = cast(dict[str, object], schema["items"])
        return [
            error
            for number, item in enumerate(cast(list[object], value))
            for error in _schema_errors(item, items, f"{path}[{number}]")
        ]
    return []


def _story_schema_errors(story: object) -> list[str]:
    """Validate a report's story section in its JSON form against the published schema."""

    return _schema_errors(json.loads(json.dumps(story)), _STORY_SCHEMA, "story")


def test_the_minimal_validator_rejects_what_the_schema_forbids() -> None:
    schema: dict[str, object] = {
        "type": "object",
        "required": ["stage"],
        "additionalProperties": False,
        "properties": {
            "stage": {"enum": [0, "2a"]},
            "writes": {
                "oneOf": [{"const": "none"}, {"type": "array", "items": {"type": "integer"}}]
            },
            "offset": {"type": "string", "pattern": "^0x"},
            "rest": {"type": "object", "additionalProperties": {"type": ["string", "null"]}},
        },
    }

    assert _schema_errors({"stage": "2a", "writes": [1], "rest": {"a": None}}, schema, "s") == []
    assert _schema_errors(
        {"stage": "2c", "writes": [True], "offset": "12", "rest": {"a": 1}, "other": 1},
        schema,
        "s",
    ) == [
        "s.stage: '2c' is not one of [0, '2a']",
        "s.writes: matches 0 oneOf branches",
        "s.offset: '12' does not match ^0x",
        "s.rest.a: 1 is not ['string', 'null']",
        "s: unexpected other",
    ]
    assert _schema_errors({}, schema, "s") == ["s: missing stage"]
    assert _schema_errors("none", {"const": "other"}, "s") == ["s: 'none' is not 'other'"]


# A full synthetic chain through both directions.


def test_direction_chain_reports_stage_2b_and_writes_the_bike_key_crossing() -> None:
    """Anchor SNES -> DS, play 33 -> 37 on the DS output, return DS -> SNES. A hop in the
    2300 A.D. window reports stage 2b, and both story sections validate against the published
    report schema."""

    snes_origin = _window("snes-raw", SOURCE_SLOT)
    ds_template = _window("ds-raw", TEMPLATE_SLOT)
    anchor = SnesToDsDirection().execute_conversion(
        source_bytes=snes_origin.raw,
        source_slot=SOURCE_SLOT,
        target_bytes=ds_template.raw,
        target_slot=TEMPLATE_SLOT,
        profile=get_target_profile("chrono_trigger.ds.story_crossing_experimental"),
        policy=compatible_policy(),
        output_wrapper="raw",
        input_wrapper_hint="ds-raw",
    )
    assert anchor.output_bytes is not None and anchor.export_story is not None
    assert cast(StoryReportPayload, anchor.report.story)["stage"] == "3b"
    assert _story_schema_errors(anchor.report.story) == []
    played = bytearray(anchor.output_bytes)
    played_slot = _played("ds-raw").slot
    base = slot_base("ds-raw", TEMPLATE_SLOT)
    for start, end in ((0x228, 0x428), (0x428, 0x43A), (0xBB4, 0xBC0), (0x2052, 0x2056)):
        played[base + start : base + end] = played_slot[start:end]

    back = DsToSnesDirection().execute_conversion(
        source_bytes=Save(bytes(played), "ds-raw", TEMPLATE_SLOT).raw,
        source_slot=TEMPLATE_SLOT,
        target_bytes=snes_origin.raw,
        target_slot=SOURCE_SLOT,
        profile=get_write_target_profile("chrono_trigger.snes.story_crossing_experimental"),
        policy=compatible_policy(),
        sidecar_story=anchor.export_story,
    )

    story = cast(StoryReportPayload, back.report.story)
    assert story["stage"] == "3b"
    assert _story_schema_errors(story) == []
    writes = story["writes"]
    assert isinstance(writes, list)
    assert {
        "field": "canonical.inventory.native_items[1].snes_id",
        "offset": "0x001",
        "index": None,
        "template": "0x00",
        "written": "0xD5",
    } in writes
    assert {
        "field": "canonical.progress.locations[0].map_id",
        "offset": "0x5F3",
        "index": None,
        "template": "0x01F2",
        "written": "0x01F2",
    } in writes
    assert back.output_bytes is not None
    returned = extract_story_record(
        snes.extract_slots(back.output_bytes)[SOURCE_SLOT].data, "snes-raw"
    )
    assert returned.events[0x000] == 0x37
    assert returned.keys == ((_BIKE_KEY, 1), (_KEY, 1))
    assert returned.locations[0] == Location(0x1F2, *_ARRIS, 0)


# Non-story profiles: a crossing source with a crossing sidecar must not change their output.

# Output sha256 of each conversion below, computed with master 16fb543 (before stage 2a) and
# unchanged by it. Default merging equals source-exact here: no ordinary items differ.
_PINNED_OUTPUTS: dict[StoryFormat, str] = {
    "ds-raw": "23df74ffc0058689b163cf5b123c4ff82ae99a2a33ed29541af7d01f708713c1",
    "snes-raw": "3ced00bb7734118891823aaa51a0bf5efbc24d76ad598bae07fd3b0b9991f31a",
}


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("profile_name", ["default", "source_inventory"])
def test_non_story_profiles_keep_their_pinned_output(fmt: StoryFormat, profile_name: str) -> None:
    template = _window(fmt, TEMPLATE_SLOT, roster=ROSTER)
    source = _played(other(fmt), roster=ROSTER)
    baseline = story_baseline(
        template, _window(other(fmt), SOURCE_SLOT, roster=ROSTER), _CROSSING_ID
    )
    platform = "ds" if fmt == "ds-raw" else "snes"
    profile_id = f"chrono_trigger.{platform}.{profile_name}"

    if fmt == "ds-raw":
        output = (
            SnesToDsDirection()
            .execute_conversion(
                source_bytes=source.raw,
                source_slot=SOURCE_SLOT,
                target_bytes=template.raw,
                target_slot=TEMPLATE_SLOT,
                profile=get_target_profile(profile_id),
                policy=compatible_policy(),
                output_wrapper="raw",
                input_wrapper_hint="ds-raw",
                sidecar_story=baseline,
            )
            .output_bytes
        )
    else:
        output = (
            DsToSnesDirection()
            .execute_conversion(
                source_bytes=source.raw,
                source_slot=SOURCE_SLOT,
                target_bytes=template.raw,
                target_slot=TEMPLATE_SLOT,
                profile=get_write_target_profile(profile_id),
                policy=compatible_policy(),
                sidecar_story=baseline,
            )
            .output_bytes
        )

    assert output is not None
    assert hashlib.sha256(output).hexdigest() == _PINNED_OUTPUTS[fmt]


# Stage 2c (docs/research/story-stage2c-plan.md): Heckran to Zombor across the era change.

_JERKY = 0x500C
# Bike Key, Gate Key and Pendant: the keys of every native 2c window save.
_KEYS_2C = {_BIKE_KEY: 1, _KEY: 1, 0x5008: 1}
# Per counter: world map, primary tile and the last field (secondary and tertiary).
_STOPS_2C = {
    0x4E: (0x1F0, (85, 57), (0x030, 36, 28, 2)),
    0x51: (0x1F0, (44, 50), (0x02F, 54, 14, 1)),
    0x57: (0x1F1, (31, 56), (0x087, 63, 9, 2)),
    0x5A: (0x1F1, (31, 65), (0x087, 0, 9, 3)),
}
# Every save from the End of Time on (0x4C) holds the Factory bits (0x058&05, the B1 hatch
# 0x05C&20, the password and the Power Core 0x1D0&03), Gaspar's first talk 0x0A8&40 and the
# final Proto Dome and race bits (W11 per band, stage 3b).
_PAST_FACTORY = {
    0x058: 0x05,
    0x05C: 0x20,
    0x0A8: 0x40,
    0x1D0: 0x03,
    0x148: 0x0F,
    0x150: 0x0C,
    0x154: 0x09,
}
# Every save from Medina on (0x4E) also holds the Medina bits 0x199&80, 0x19C&20 and 0x1A2&01
# and Spekkio's grant (0x1E0 = 47, 0x0E1&02); after Heckran (0x51) also the cave entry 0x1A3&02
# and the vortex 0x1F0&01 (W11 and W13).
_MEDINA = _PAST_FACTORY | {0x199: 0x80, 0x19C: 0x20, 0x1A2: 0x01, 0x1E0: 0x47, 0x0E1: 0x02}
# The cave entry and the ambushes the native routes set (0x1AE = B7).
_CAVE = {0x1A3: 0x02, 0x1AE: 0xB7}
_HECKRAN = _MEDINA | _CAVE | {0x1F0: 0x01}
# The story bits W11 pins at each counter, with the window's constant 0x19A&40 (Melchior's
# hut); 0x4E is a world save after the cave.
_BITS_2C = {
    0x4E: _MEDINA | _CAVE | {0x1F0: 0x00, 0x0A6: 0x00, 0x0A9: 0x00, 0x19A: 0x40},
    0x51: _HECKRAN | {0x0A6: 0x00, 0x0A9: 0x00, 0x19A: 0x40},
    0x57: _HECKRAN | {0x0A6: 0x01, 0x0A9: 0x1E, 0x19A: 0x41},
    0x5A: _HECKRAN | {0x0A6: 0x01, 0x0A9: 0x1E, 0x19A: 0x47},
}
_BANS = (
    "without taking the Gold Helm",
    "an inn rest",
    "opening Guardia Kitchen chest 31",
    "or use a default profile",
)


def _window_2c(
    fmt: StoryFormat,
    slot: int,
    events: dict[int, int] | None = None,
    *,
    counter: int = 0x51,
    keys: dict[int, int] | None = None,
    map_id: int | None = None,
    patch: dict[int, int] | None = None,
) -> Save:
    """A 2c world save at ``counter``: its world map and tile (those of 0x57 for a counter
    outside the window), the pinned story bits, the 2c keys and, on DS, the 2c DS-only value
    0x2138 = 07."""

    world, at, last = _STOPS_2C[counter if counter in _STOPS_2C else 0x57]
    return _window(
        fmt,
        slot,
        _BITS_2C.get(counter, _BITS_2C[0x51]) | (events or {}),
        counter=counter,
        at=at,
        last=last,
        keys=_KEYS_2C if keys is None else keys,
        patch=({0x2138: 0x07} if fmt == "ds-raw" else {}) | (patch or {}),
        map_id=world if map_id is None else map_id,
    )


def _return_2c(
    fmt: StoryFormat,
    source: Save,
    *,
    start: int = 0x51,
    events: dict[int, int] | None = None,
    profile: CapabilityProfile | None = None,
) -> tuple[ConversionPlan, Save]:
    """Return ``source`` into ``fmt`` onto the origin at ``start`` with ``events``; the
    ancestor is its hop."""

    return _return(
        fmt,
        source,
        ancestor=_window_2c(other(fmt), SOURCE_SLOT, events, counter=start),
        template=_window_2c(fmt, TEMPLATE_SLOT, events, counter=start),
        profile=profile,
    )


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(("start", "end"), [(0x51, 0x57), (0x57, 0x5A), (0x51, 0x5A)])
def test_2c_return_writes_exactly_counter_story_bits_locations_and_ds_copies(
    fmt: StoryFormat, start: int, end: int
) -> None:
    """Test 5: no key write and no stripped loss; the location moves across the era change."""

    source = _window_2c(other(fmt), SOURCE_SLOT, counter=end)
    plan, template = _return_2c(fmt, source, start=start)

    before, after = {0x000: start} | _BITS_2C[start], {0x000: end} | _BITS_2C[end]
    events = {index: value for index, value in after.items() if value != before[index]}
    world, (x, y), last = _STOPS_2C[end]
    expected = _event_writes(fmt, events) + _location_writes(fmt, (world, x, y, 0), last)
    if fmt == "ds-raw":
        expected += [
            ("canonical.progress.ds_world.entrance_x8", 0x2052, x * 8),
            ("canonical.progress.ds_world.entrance_y8", 0x2054, y * 8),
        ]
    assert _story_writes(plan) == sorted(expected, key=lambda item: item[1])
    assert plan.losses == ()
    assert {"story_history", "story_crossing"} <= set(plan.owned_field_groups)
    (warning,) = [w for w in plan.warnings if "story crossing" in w]
    assert "stage 3b" in warning
    assert all(ban in warning for ban in _BANS)
    assert "canonical.inventory.key_item" in {f.field for f in plan.preserved_target_features}
    output = extract_story_record(_output_slot(write_checked(plan, template), fmt), fmt)
    expected_events = bytearray(template.slot[EVENTS_OFFSET[fmt] : EVENTS_OFFSET[fmt] + 512])
    for index, value in events.items():
        expected_events[index] = value
    assert output.events == bytes(expected_events)
    assert output.keys == extract_story_record(template.slot, fmt).keys
    assert output.locations == extract_story_record(source.slot, source.fmt).locations
    assert output.locations[0].map_id == world


@pytest.mark.parametrize("fmt", FORMATS)
def test_an_anchor_whose_saves_differ_only_in_0x14c_passes(fmt: StoryFormat) -> None:
    """S2: the native Heckran lineage (0x14C = 00) joins the 2c gate's aligned one (10)."""

    template = _window_2c(fmt, TEMPLATE_SLOT, {0x14C: 0x10})

    plan = _plan(_window_2c(other(fmt), SOURCE_SLOT), template)

    assert _story_writes(plan) == []
    assert NO_SIDECAR_WARNING in plan.warnings
    write_checked(plan, template)


@pytest.mark.parametrize("fmt", FORMATS)
def test_anchor_inside_the_2c_window_writes_no_story(fmt: StoryFormat) -> None:
    template = _window_2c(fmt, TEMPLATE_SLOT, counter=0x57)

    plan = _plan(_window_2c(other(fmt), SOURCE_SLOT, counter=0x57), template)

    assert _story_writes(plan) == []
    assert NO_SIDECAR_WARNING in plan.warnings
    write_checked(plan, template)


# W2 in 2c: window pairs, the cross-window rule and the counter regression.


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("role", ["ancestor", "source", "template"])
@pytest.mark.parametrize(
    ("counter", "map_id"),
    [
        (0x54, 0x1F1),
        (0x4E, 0x1F2),
        (0x4D, 0x1F0),
        (0x4D, 0x1F2),
        (0x5D, 0x1F1),
        (0x51, 0x1F1),
        (0x57, 0x1F0),
    ],
)
def test_every_save_of_a_2c_return_must_form_a_window_pair(
    fmt: StoryFormat, role: str, counter: int, map_id: int
) -> None:
    def make(save_fmt: StoryFormat, slot: int, name: str) -> Save:
        if role != name:
            return _window_2c(save_fmt, slot)
        return _window_2c(save_fmt, slot, counter=counter, map_id=map_id)

    template = make(fmt, TEMPLATE_SLOT, "template")
    plan, _ = _return(
        fmt,
        make(other(fmt), SOURCE_SLOT, "source"),
        ancestor=make(other(fmt), SOURCE_SLOT, "ancestor"),
        template=template,
    )

    expected = (
        "Tata counter tail requires ancestor 0x5A, source 0x5D and template 0x5A"
        if counter == 0x5D
        else (
            f"outside the story-crossing windows: {role} counter 0x{counter:02X} "
            f"on map 0x{map_id:03X}"
        )
    )
    assert_rejected(plan, template, expected)


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_hop_outside_every_window_names_each_save(fmt: StoryFormat) -> None:
    template = _window_2c(fmt, TEMPLATE_SLOT, counter=0x54)

    plan, _ = _return(
        fmt,
        _window_2c(other(fmt), SOURCE_SLOT, counter=0x54),
        ancestor=_window_2c(other(fmt), SOURCE_SLOT, counter=0x54),
        template=template,
    )

    assert story_error(plan) == "; ".join(
        f"outside the story-crossing windows: {role} counter 0x54 on map 0x1F1"
        for role in ("ancestor", "source", "template")
    )
    assert_rejected(plan, template)


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_2c_counter_regression_rejects(fmt: StoryFormat) -> None:
    template = _window_2c(fmt, TEMPLATE_SLOT, counter=0x5A)

    plan, _ = _return(
        fmt,
        _window_2c(other(fmt), SOURCE_SLOT, counter=0x57),
        ancestor=_window_2c(other(fmt), SOURCE_SLOT, counter=0x5A),
        template=template,
    )

    assert_rejected(plan, template, "story counter fell from 0x5A to 0x57")


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_world_hop_across_the_end_of_time_rejects_with_the_world_crossing_ban(
    fmt: StoryFormat,
) -> None:
    """Test 2 after the 3b merge: a 2300 A.D. ancestor and template with a 1000 A.D. source
    are one window's records, so the hop is judged inside it; the location-kind ban names
    the crossing (stage 3b plan, AK), beside the band checks it breaks."""

    keys = _KEYS_2C
    ancestor = _window(other(fmt), SOURCE_SLOT, counter=0x37, keys=keys)
    template = _window(fmt, TEMPLATE_SLOT, counter=0x37, keys=keys)

    plan, _ = _return(
        fmt, _window_2c(other(fmt), SOURCE_SLOT), ancestor=ancestor, template=template
    )

    assert_rejected(plan, template, f"not supported in the 3b window: {WORLD_CROSSING_BAN}")
    assert "crosses story-crossing windows" not in story_error(plan)


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_2a_source_under_a_2c_ancestor_or_a_2a_template_under_a_2c_anchor_rejects(
    fmt: StoryFormat,
) -> None:
    template = _window_2c(fmt, TEMPLATE_SLOT)
    returned, _ = _return(
        fmt,
        _window(other(fmt), SOURCE_SLOT, counter=0x37, keys=_KEYS_2C),
        ancestor=_window_2c(other(fmt), SOURCE_SLOT),
        template=template,
    )
    assert_rejected(returned, template, "story counter fell from 0x51 to 0x37")

    window_2a = _window(fmt, TEMPLATE_SLOT, counter=0x37, keys=_KEYS_2C)
    anchor = _plan(_window_2c(other(fmt), SOURCE_SLOT), window_2a)
    assert_rejected(anchor, window_2a, "not a first-hop pair")


# Window scope (D3'), W3 and W6 per window.


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(("index", "value"), [(0x0A6, 0x01), (0x0A9, 0x1E), (0x19A, 0x01)])
def test_a_2a_return_may_not_change_2c_story_bits(fmt: StoryFormat, index: int, value: int) -> None:
    plan, template = _return(fmt, _played(other(fmt), {index: value}))

    assert_rejected(plan, template, f"not supported in the 3b window: story events 0x{index:03X}")


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_2c_return_may_not_change_2a_story_bits(fmt: StoryFormat) -> None:
    """For example after an Arris Dome detour that turned the right console on."""

    plan, template = _return_2c(fmt, _window_2c(other(fmt), SOURCE_SLOT, {0x0A4: 0x40}))

    assert_rejected(plan, template, "not supported in the 3b window: story events 0x0A4")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("band", ["2300", "late"])
def test_ds_only_bytes_must_hold_their_window_value(fmt: StoryFormat, band: str) -> None:
    """Test 4 (W3' in 3b): 0x2138 is 06 before the End of Time arrival and 07 from it, on the
    DS source or the DS template."""

    make: Callable[..., Save] = _window_2c if band == "late" else _window
    wrong = {0x2138: 0x06 if band == "late" else 0x07}
    if fmt == "snes-raw":
        template = make(fmt, TEMPLATE_SLOT)
        source, label = make("ds-raw", SOURCE_SLOT, patch=wrong), "source"
    else:
        template = make(fmt, TEMPLATE_SLOT, patch=wrong)
        source, label = make("snes-raw", SOURCE_SLOT), "template"

    plan, _ = _return(fmt, source, ancestor=make(other(fmt), SOURCE_SLOT), template=template)

    assert_rejected(
        plan,
        template,
        f"{label} DS-only script block differs from the 3b window value at 0x2138",
    )


_ANCESTOR_KEYS_2C = "[0x5006x1, 0x5007x1, 0x5008x1]"


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("keys", "held"),
    [
        (_KEYS_2C | {_BIKE_KEY: 2}, "[0x5006x2, 0x5007x1, 0x5008x1]"),
        (_KEYS_2C | {_JERKY: 1}, "[0x5006x1, 0x5007x1, 0x5008x1, 0x500Cx1]"),
        ({_BIKE_KEY: 1, 0x5008: 1}, "[0x5006x1, 0x5008x1]"),
    ],
)
def test_no_key_moves_in_the_2c_window(fmt: StoryFormat, keys: dict[int, int], held: str) -> None:
    """Test 6: a second Bike Key, the Jerky, or a lost Gate Key."""

    template = _window_2c(fmt, TEMPLATE_SLOT)
    plan, _ = _return_2c(fmt, _window_2c(other(fmt), SOURCE_SLOT, counter=0x57, keys=keys))

    assert_rejected(
        plan,
        template,
        f"key change not admitted: source keys {held} are not the ancestor's {_ANCESTOR_KEYS_2C}",
    )
    assert "plus one Bike Key" not in story_error(plan)


# W10 and W11 synthetic partial crossings.


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("counter", "keys", "expected"),
    [
        (0x51, _KEYS_2C | {_JERKY: 1}, "source holds the Jerky"),
        (0x57, _KEYS_2C | {_JERKY: 1}, "source holds the Jerky"),
        (0x51, {_KEY: 1, 0x5008: 1}, "source lacks the Bike Key at counter 0x51"),
        (0x57, _KEYS_2C | {_SEED: 1}, "source holds the Seed"),
    ],
)
def test_2c_saves_hold_the_bike_key_and_never_the_jerky_or_seed(
    fmt: StoryFormat, counter: int, keys: dict[int, int], expected: str
) -> None:
    template = _window_2c(fmt, TEMPLATE_SLOT)

    plan, _ = _return_2c(fmt, _window_2c(other(fmt), SOURCE_SLOT, counter=counter, keys=keys))

    assert_rejected(plan, template, f"Bike Key and story counter disagree: {expected}")


_DISAGREE = "story bits and counter disagree: "
_HELM = f"not supported in the 3b window: {GOLD_HELM_BAN}"


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("counter", "events", "expected"),
    [
        # The Jerky never handed over; the partial chain also fails D5.
        (0x57, {0x0A9: 0x0E}, _DISAGREE + "source 0x0A9&1E is 0x0E at counter 0x57, not 0x1E"),
        (0x57, {0x0A6: 0x00}, _DISAGREE + "source 0x0A6&01 is 0x00 at counter 0x57, not 0x01"),
        (0x5A, {0x19A: 0x45}, _DISAGREE + "source 0x19A&07 is 0x05 at counter 0x5A, not 0x07"),
        (0x5A, {0x19A: 0x44}, _DISAGREE + "source 0x19A&07 is 0x04 at counter 0x5A, not 0x07"),
        (0x57, {0x19A: 0x40}, _HELM),
        (0x5A, {0x19A: 0x46}, _HELM),
        # Only the counter moved.
        (0x57, _BITS_2C[0x51], _DISAGREE + "source 0x0A6&01 is 0x00 at counter 0x57, not 0x01"),
        (0x51, {0x19A: 0x46}, _DISAGREE + "source 0x19A&07 is 0x06 at counter 0x51, not 0x00"),
    ],
)
def test_2c_partial_crossings_break_the_pinned_story_bits(
    fmt: StoryFormat, counter: int, events: dict[int, int], expected: str
) -> None:
    template = _window_2c(fmt, TEMPLATE_SLOT)

    plan, _ = _return_2c(fmt, _window_2c(other(fmt), SOURCE_SLOT, events, counter=counter))

    assert_rejected(plan, template, expected)
    # A ban reported for the source and again for the planned output is named once.
    assert story_error(plan).count(expected) == 1


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("role", ["ancestor", "template"])
def test_the_pinned_story_bits_also_bind_the_ancestor_and_template(
    fmt: StoryFormat, role: str
) -> None:
    broken = {0x0A6: 0x00}
    template = _window_2c(fmt, TEMPLATE_SLOT, broken if role == "template" else None, counter=0x57)

    plan, _ = _return(
        fmt,
        _window_2c(other(fmt), SOURCE_SLOT, counter=0x5A),
        ancestor=_window_2c(
            other(fmt), SOURCE_SLOT, broken if role == "ancestor" else None, counter=0x57
        ),
        template=template,
    )

    assert_rejected(
        plan, template, _DISAGREE + f"{role} 0x0A6&01 is 0x00 at counter 0x57, not 0x01"
    )


def _hop_records(
    fmt: StoryFormat,
    counters: tuple[int, int, int],
    template_events: dict[int, int] | None = None,
) -> tuple[tuple[StoryRecord, StoryRecord, StoryRecord], Save]:
    """(ancestor, source, template) records of a 2c return into ``fmt``, and the template."""

    ancestor, source = (_window_2c(other(fmt), SOURCE_SLOT, counter=c) for c in counters[:2])
    template = _window_2c(fmt, TEMPLATE_SLOT, template_events, counter=counters[2])
    records = (
        extract_story_record(ancestor.slot, ancestor.fmt),
        extract_story_record(source.slot, source.fmt),
        extract_story_record(template.slot, fmt),
    )
    return records, template


def _empty_plan(fmt: StoryFormat) -> ConversionPlan:
    return ConversionPlan(
        meta=_plan(_window_2c(other(fmt), SOURCE_SLOT), _window_2c(fmt, TEMPLATE_SLOT)).meta
    )


@pytest.mark.parametrize("fmt", FORMATS)
def test_the_pinned_story_bits_also_bind_the_planned_output(fmt: StoryFormat) -> None:
    """W11 on the merged events, directly: a template bit the source did not change stays."""

    hop, template = _hop_records(fmt, (0x57, 0x5A, 0x57), {0x0A6: 0x00})

    reasons = return_failures(_empty_plan(fmt), hop, template.slot, None, WINDOW_3B)

    assert _DISAGREE + "planned output 0x0A6&01 is 0x00 at counter 0x5A, not 0x01" in reasons


_L1 = "planned output counter 0x57 on map 0x1F0 is not a pair of the 3b window"


@pytest.mark.parametrize("fmt", FORMATS)
def test_l1_rejects_an_output_whose_counter_and_map_form_no_window_pair(fmt: StoryFormat) -> None:
    """Test 9: ancestor and source at 0x51 on 0x1F0, the template at 0x57. The output would
    be 0x57 on 0x1F0. Directly, L1 fires and only then; in the planner D2 and W8 join it."""

    hop, template = _hop_records(fmt, (0x51, 0x51, 0x57))
    empty = _empty_plan(fmt)
    assert _L1 in return_failures(empty, hop, template.slot, None, WINDOW_3B)
    unchanged = return_failures(empty, (*hop[:2], hop[0]), template.slot, None, WINDOW_3B)
    assert not any("is not a pair" in reason for reason in unchanged)

    origin = _window_2c(fmt, TEMPLATE_SLOT)
    baseline = story_baseline(origin, _window_2c(other(fmt), SOURCE_SLOT), _CROSSING_ID)
    plan = _plan(_window_2c(other(fmt), SOURCE_SLOT), template, baseline)

    assert_rejected(
        plan,
        template,
        _L1,
        "template differs from the recorded origin (fork)",
        "template location differs from the ancestor",
    )


# User-facing route-ban messages (test 10).


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("played", "expected"),
    [
        ({0x166: 0x75, 0x168: 0x27, 0x16A: 0x0C, 0x16C: 0x01}, INN_BAN),
        ({0x004: 0x80}, CHEST_31_BAN),
        (
            {0x00F: 0x01},
            "0x00F&01 (nominated only). Convert a world save made before this change, or use "
            "a default profile",
        ),
    ],
)
def test_2c_route_bans_name_the_ban_and_the_fallback(
    fmt: StoryFormat, played: dict[int, int], expected: str
) -> None:
    template = _window_2c(fmt, TEMPLATE_SLOT)

    plan, _ = _return_2c(fmt, _window_2c(other(fmt), SOURCE_SLOT, played, counter=0x57))

    message = f"not supported in the 3b window: {expected}"
    assert_rejected(plan, template, message)
    assert story_error(plan).count(message) == 1
    assert "is nominated only" not in story_error(plan)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("crossing", "expected"),
    [
        (True, f"not supported in the 3b window: {CHEST_31_BAN}"),
        (False, "0x004&80 is nominated only; not admitted for writing"),
    ],
)
def test_crossing_profiles_rephrase_nominated_changes_and_the_1a_profile_does_not(
    fmt: StoryFormat, crossing: bool, expected: str
) -> None:
    template = _window(fmt, TEMPLATE_SLOT)
    profile = _CROSSING[fmt] if crossing else _HISTORY[fmt]

    plan, _ = _return(
        fmt, _window(other(fmt), SOURCE_SLOT, {0x004: 0x80}), template=template, profile=profile
    )

    assert_rejected(plan, template, expected)


@pytest.mark.parametrize("fmt", FORMATS)
def test_every_nominated_entry_a_change_touches_is_named(fmt: StoryFormat) -> None:
    """0x004 = 0x82 opens chests 25 and 31: the chest-31 ban and the generic text both show."""

    template = _window_2c(fmt, TEMPLATE_SLOT)

    plan, _ = _return_2c(fmt, _window_2c(other(fmt), SOURCE_SLOT, {0x004: 0x82}, counter=0x57))

    assert_rejected(
        plan,
        template,
        "not supported in the 3b window: 0x004&02 (nominated only)",
        f"not supported in the 3b window: {CHEST_31_BAN}",
    )


# The report stage names the hop's window.


@pytest.mark.parametrize(
    ("source_counter", "template_counter"),
    [(0x4E, 0x4E), (0x57, 0x57), (0x51, 0x37), (0x37, 0x37), (0x54, 0x54)],
)
def test_crossing_reports_name_the_hop_window_and_match_the_schema(
    source_counter: int, template_counter: int
) -> None:
    """Every crossing report names the 3b window: a 2c anchor (2d, then 2e before the 3b
    merge), a 2300 A.D. anchor (2b before), a hop across the gap, which the planner rejects,
    and a hop that resolves to no window."""

    def make(fmt: StoryFormat, slot: int, counter: int) -> Save:
        if counter == 0x37:
            return _window(fmt, slot, counter=0x37, keys=_KEYS_2C)
        return _window_2c(fmt, slot, counter=counter)

    source = make("snes-raw", SOURCE_SLOT, source_counter)
    template = make("ds-raw", TEMPLATE_SLOT, template_counter)
    story = (
        SnesToDsDirection()
        .execute_conversion(
            source_bytes=source.raw,
            source_slot=SOURCE_SLOT,
            target_bytes=template.raw,
            target_slot=TEMPLATE_SLOT,
            profile=get_target_profile("chrono_trigger.ds.story_crossing_experimental"),
            policy=compatible_policy(),
            output_wrapper="raw",
            input_wrapper_hint="ds-raw",
            dry_run=True,
        )
        .report.story
    )

    assert cast(StoryReportPayload, story)["stage"] == "3b"
    assert _story_schema_errors(story) == []


@pytest.mark.parametrize("fmt", FORMATS)
def test_report_stage_reads_the_ancestor_and_ignores_an_unusable_one(fmt: StoryFormat) -> None:
    template_2c = _window_2c(fmt, TEMPLATE_SLOT, counter=0x57)
    source_2a = _window(other(fmt), SOURCE_SLOT, counter=0x37, keys=_KEYS_2C)

    def stage(profile: CapabilityProfile, template: Save, baseline: SidecarStory | None) -> object:
        return report_stage(
            profile,
            source_slot=source_2a.slot,
            source_format=source_2a.fmt,
            template_slot=template.slot,
            template_format=fmt,
            baseline=baseline,
        )

    two_c = story_baseline(template_2c, _window_2c(other(fmt), SOURCE_SLOT), _CROSSING_ID)
    two_a = story_baseline(template_2c, _window(other(fmt), SOURCE_SLOT), _CROSSING_ID)
    unusable = replace(two_c, ancestor={"events": bytes(512)})

    assert stage(_HISTORY[fmt], template_2c, two_c) == "1a"
    assert stage(_CROSSING[fmt], template_2c, None) == "3b"
    assert stage(_CROSSING[fmt], template_2c, unusable) == "3b"
    assert stage(_CROSSING[fmt], _window(fmt, TEMPLATE_SLOT), two_a) == "3b"
    assert stage(_CROSSING[fmt], _window(fmt, TEMPLATE_SLOT), two_c) == "3b"


# Stage 2b (docs/research/story-stage2b-plan.md): Robo's join at counter 0x3C.

_PROTO_DOME_EXIT, _PROTO_DOME = (114, 51), (0x0E2, 61, 47, 0)
# The recorded join layouts per 0x150&03 choice (data/story_stage2b_native_rosters.json).
_JOIN_ROSTERS = {
    0x01: bytes.fromhex("00 03 02 82 01 80 80 80 80"),
    0x02: bytes.fromhex("00 03 01 02 81 80 80 80 80"),
}
# Marle staying after a swap and a swap back: the other recorded reserve order.
_SWAPPED_BACK = bytes.fromhex("00 03 02 01 82 80 80 80 80")
_FROG_SLIP = bytes.fromhex("00 03 02 82 01 04 80 80 80")
# Proto Dome scene state, both battles and the lost race; each save adds its choice.
_JOIN_EVENTS = {0x148: 0x0F, 0x150: 0x0C, 0x154: 0x09}
_PLATFORM = {"ds-raw": "DS", "snes-raw": "SNES"}
_J1 = "joined mask and story counter disagree: "
_J2 = "party choice and story counter disagree: "
_J3 = "roster is not a recorded layout for "


def _before_join(
    fmt: StoryFormat,
    slot: int,
    events: dict[int, int] | None = None,
    *,
    roster: bytes = _PRE_JOIN,
    joined: int = 0xE8,
    patch: dict[int, int] | None = None,
) -> Save:
    """A 0x37 world save at the Arris exit with the Bike Key: a join hop's ancestor and
    template."""

    return _window(
        fmt,
        slot,
        events,
        counter=0x37,
        at=_ARRIS,
        last=_DOME,
        keys=_BIKE_KEY_PLAYED,
        roster=roster,
        joined=joined,
        patch=patch,
    )


def _joined(
    fmt: StoryFormat,
    choice: int = 0x01,
    events: dict[int, int] | None = None,
    *,
    slot: int = SOURCE_SLOT,
    counter: int = 0x3C,
    roster: bytes | None = None,
    joined: int = 0xF8,
    patch: dict[int, int] | None = None,
) -> Save:
    """A world save at the Proto Dome exit after Robo joined, ``choice`` staying behind,
    with that choice's recorded roster unless ``roster`` is given."""

    return _window(
        fmt,
        slot,
        _JOIN_EVENTS | {0x150: 0x0C | choice} | (events or {}),
        counter=counter,
        at=_PROTO_DOME_EXIT,
        last=_PROTO_DOME,
        keys=_BIKE_KEY_PLAYED,
        roster=_JOIN_ROSTERS[choice] if roster is None else roster,
        joined=joined,
        patch=patch,
    )


def _join(
    fmt: StoryFormat,
    source: Save,
    *,
    ancestor: Save | None = None,
    template: Save | None = None,
) -> tuple[ConversionPlan, Save]:
    """Return a join played on the other platform into ``fmt``; by default the ancestor and
    the template are 0x37 saves."""

    return _return(
        fmt,
        source,
        ancestor=ancestor or _before_join(other(fmt), SOURCE_SLOT),
        template=template or _before_join(fmt, TEMPLATE_SLOT),
    )


def _party_writes(fmt: StoryFormat, roster: bytes) -> list[tuple[str, int, object]]:
    roster_offset, joined_offset = (0xD38, 0xD41) if fmt == "ds-raw" else (0x580, 0x5AF)
    return [
        *(
            (f"canonical.party.roster[{index}]", roster_offset + index, value)
            for index, value in enumerate(roster)
        ),
        ("canonical.party.joined_mask", joined_offset, 0xF8),
    ]


def _membership_loss(plan: ConversionPlan) -> PlanLoss:
    (loss,) = (loss for loss in plan.losses if loss.field == "canonical.party.active")
    return loss


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("choice", [0x01, 0x02])
def test_a_join_return_writes_the_events_roster_joined_mask_and_ds_join_bytes(
    fmt: StoryFormat, choice: int
) -> None:
    """The join writes: the four event bytes, the source's recorded roster, joined F8, the
    Proto Dome exit and, on DS output only, Robo's name-entry and Extras bits."""

    source = _joined(other(fmt), choice)
    plan, template = _join(fmt, source)

    events = {0x000: 0x3C, 0x148: 0x0F, 0x150: 0x0C | choice, 0x154: 0x09}
    expected = (
        _event_writes(fmt, events)
        + _location_writes(fmt, (0x1F2, *_PROTO_DOME_EXIT, 0), _PROTO_DOME)
        + _party_writes(fmt, _JOIN_ROSTERS[choice])
    )
    if fmt == "ds-raw":
        expected += [
            ("canonical.progress.ds_world.entrance_x8", 0x2052, 912),
            ("canonical.progress.ds_world.entrance_y8", 0x2054, 408),
            ("canonical.party.ds_name_entry_mask", 0xD5A, template.slot[0xD5A] | 0x08),
            ("canonical.party.ds_extras_unlock[0]", 0x20AE, template.slot[0x20AE] | 0x08),
        ]
    assert _story_writes(plan) == sorted(expected, key=lambda item: item[1])
    assert plan.losses == ()
    assert not any(issue.field == "canonical.party.active" for issue in plan.issues)
    features = {feature.field for feature in plan.preserved_target_features}
    assert "canonical.party.other_state" in features
    assert "canonical.party.active" not in features
    (warning,) = [w for w in plan.warnings if "story crossing" in w]
    assert "stage 3b" in warning and "Robo's join" in warning
    output = extract_story_record(_output_slot(write_checked(plan, template), fmt), fmt)
    assert (output.roster, output.joined) == (_JOIN_ROSTERS[choice], 0xF8)
    assert output.events[0x000] == 0x3C


def test_a_ds_join_ors_robos_bit_into_checkpoint_style_bytes_and_registers_his_techs() -> None:
    """A template whose 0xD5A and 0x20AE miss Frog's bit (07) gets 0F; Robo's two learned
    techs enter registry byte 3 once the joined mask is F8."""

    techs = {0x433: 2, 0x43A: 0xC0}  # Robo: two techs, single mask C0
    source = _joined("snes-raw", patch=techs)
    registry = ds.TECH_REGISTRY_OFFSET + 3
    template = _before_join(
        "ds-raw", TEMPLATE_SLOT, patch={0xD5A: 0x07, 0x20AE: 0x07, registry: 0x00}
    )

    plan, _ = _join(
        "ds-raw",
        source,
        ancestor=_before_join("snes-raw", SOURCE_SLOT, patch=techs),
        template=template,
    )

    written = {write.offset: write.value_preview for write in plan.writes}
    assert (written[0xD5A], written[0x20AE], written[registry]) == (0x0F, 0x0F, 0x03)
    assert [w.offset for w in plan.writes].count(registry) == 1
    output = _output_slot(write_checked(plan, template), "ds-raw")
    assert (output[0xD5A], output[0x20AE], output[registry]) == (0x0F, 0x0F, 0x03)


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_join_carries_a_recorded_swap_variant_and_a_battle_skipped(fmt: StoryFormat) -> None:
    """The output takes the source's roster when it is a recorded layout: Marle staying after
    a swap and a swap back (01 82). 0x150 = 05 (one battle, as N2) is admitted."""

    source = _joined(other(fmt), roster=_SWAPPED_BACK, events={0x150: 0x05})
    plan, template = _join(fmt, source)

    writes = _story_writes(plan)
    assert set(_party_writes(fmt, _SWAPPED_BACK)) <= set(writes)
    assert _event_writes(fmt, {0x150: 0x05})[0] in writes
    write_checked(plan, template)


# W12, J1-J3 and W11 at 0x3C.


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("start", [0x33, 0x34])
def test_the_bike_key_and_the_join_in_one_return_reject(fmt: StoryFormat, start: int) -> None:
    template = _window(fmt, TEMPLATE_SLOT, counter=start)

    plan, _ = _return(
        fmt,
        _joined(other(fmt)),
        ancestor=_window(other(fmt), SOURCE_SLOT, counter=start),
        template=template,
    )

    assert_rejected(plan, template, f"not supported in the 3b window: {BIKE_KEY_AND_JOIN_BAN}")


_PARTIAL_JOINS: dict[str, tuple[Callable[[StoryFormat], Save], list[str]]] = {
    "F8 at 0x37": (
        lambda fmt: _before_join(fmt, SOURCE_SLOT, joined=0xF8),
        [_J1 + "source joined mask 0xF8 at counter 0x37"],
    ),
    "E8 at 0x3C": (
        lambda fmt: _joined(fmt, joined=0xE8),
        [_J1 + "source joined mask 0xE8 at counter 0x3C"],
    ),
    "no choice at 0x3C": (
        lambda fmt: _joined(fmt, events={0x150: 0x0C}),
        [_J2 + "source 0x150&03 is 0x00 at counter 0x3C"],
    ),
    "both stayed": (
        lambda fmt: _joined(fmt, events={0x150: 0x0F}),
        [_J2 + "source 0x150&03 is 0x03 at counter 0x3C"],
    ),
    "a choice at 0x37": (
        lambda fmt: _before_join(fmt, SOURCE_SLOT, {0x150: 0x01}),
        [_J2 + "source 0x150&03 is 0x01 at counter 0x37"],
    ),
    "Marle active while staying": (
        lambda fmt: _joined(fmt, 0x01, roster=_JOIN_ROSTERS[0x02]),
        [_J3 + "{} with Marle staying: source 00 03 01 02 81 80 80 80 80"],
    ),
    "Robo not active": (
        lambda fmt: _joined(fmt, roster=_PRE_JOIN),
        [_J3 + "{} with Marle staying: source 00 02 01 81 82 80 80 80 80"],
    ),
    "counter only": (
        lambda fmt: _before_join(fmt, SOURCE_SLOT, {0x000: 0x3C}),
        [
            _J1 + "source joined mask 0xE8 at counter 0x3C",
            _J3 + "{} without a Proto Dome choice: source 00 02 01 81 82 80 80 80 80",
            "story bits and counter disagree: source 0x148&0F is 0x00 at counter 0x3C, not 0x0F",
            f"not supported in the 3b window: {RACE_BAN}",
        ],
    ),
    "Frog slip": (
        lambda fmt: _joined(fmt, roster=_FROG_SLIP),
        [_J3 + "{} with Marle staying: source 00 03 02 82 01 04 80 80 80"],
    ),
}


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("case", sorted(_PARTIAL_JOINS))
def test_partial_joins_and_the_frog_slip_reject(fmt: StoryFormat, case: str) -> None:
    make, expected = _PARTIAL_JOINS[case]
    template = _before_join(fmt, TEMPLATE_SLOT)

    plan, _ = _join(fmt, make(other(fmt)), template=template)

    assert_rejected(plan, template, *(text.format(_PLATFORM[other(fmt)]) for text in expected))


@pytest.mark.parametrize("fmt", FORMATS)
def test_the_party_guards_bind_the_ancestor_the_template_and_an_anchor(fmt: StoryFormat) -> None:
    template = _before_join(fmt, TEMPLATE_SLOT)
    ancestor = _before_join(other(fmt), SOURCE_SLOT, joined=0xF8)
    plan, _ = _join(fmt, _joined(other(fmt)), ancestor=ancestor)
    assert_rejected(plan, template, _J1 + "ancestor joined mask 0xF8 at counter 0x37")

    slipped = _before_join(fmt, TEMPLATE_SLOT, roster=bytes.fromhex("00 02 01 81 82 04 80 80 80"))
    anchor = _plan(_before_join(other(fmt), SOURCE_SLOT), slipped)
    assert_rejected(
        anchor,
        slipped,
        f"{_J3}{_PLATFORM[fmt]} before the join: template 00 02 01 81 82 04 80 80 80",
    )


# J5, J6 and W11 merges.


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_template_party_that_differs_from_the_ancestor_rejects(fmt: StoryFormat) -> None:
    """J5: the template reordered its active members since the recorded hop."""

    template = _before_join(fmt, TEMPLATE_SLOT, roster=bytes.fromhex("00 01 02 81 82 80 80 80 80"))

    plan, _ = _join(fmt, _joined(other(fmt)), template=template)

    assert_rejected(plan, template, "template party differs from the ancestor")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("change", ["swap", "reorder", "none"])
def test_party_changes_at_0x3c_without_a_join(fmt: StoryFormat, change: str) -> None:
    """J6: a Proto Dome swap after the join rejects; an active reorder falls to D3'; a 3C ->
    3C return without a party change passes and writes no party byte."""

    template = _joined(fmt, slot=TEMPLATE_SLOT)
    source = {
        "swap": _joined(other(fmt), 0x02),
        "reorder": _joined(other(fmt), roster=bytes.fromhex("00 02 03 82 01 80 80 80 80")),
        "none": _joined(other(fmt), events={0x00E: 0x20}),
    }[change]

    plan, _ = _join(fmt, source, ancestor=_joined(other(fmt)), template=template)

    if change == "none":
        assert not any(w.field.startswith("canonical.party.roster") for w in plan.writes)
        assert not any(w.field == "canonical.party.joined_mask" for w in plan.writes)
        write_checked(plan, template)
        return
    assert_rejected(plan, template, "not supported in the 3b window: roster")
    assert (f"not supported in the 3b window: {SWAP_BAN}" in story_error(plan)) == (
        change == "swap"
    )


_ROUTE_BANS: dict[str, tuple[Callable[[StoryFormat], Save], int, str]] = {
    # Johnny met without racing, on a 37 -> 37 return.
    "Johnny met": (lambda fmt: _before_join(fmt, SOURCE_SLOT, {0x154: 0x01}), 0x37, RACE_BAN),
    # A race outcome never observed natively, on the join hop.
    "race won": (lambda fmt: _joined(fmt, events={0x154: 0x0B}), 0x37, RACE_BAN),
    # Entering the Factory after the join, on a 3C -> 3C return.
    "Factory": (lambda fmt: _joined(fmt, events={0x058: 0x04}), 0x3C, FACTORY_BAN),
}


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("case", sorted(_ROUTE_BANS))
def test_route_bans_name_the_race_and_the_factory(fmt: StoryFormat, case: str) -> None:
    make, start, expected = _ROUTE_BANS[case]
    joined = start == 0x3C
    template = _joined(fmt, slot=TEMPLATE_SLOT) if joined else _before_join(fmt, TEMPLATE_SLOT)
    ancestor = _joined(other(fmt)) if joined else _before_join(other(fmt), SOURCE_SLOT)

    plan, _ = _join(fmt, make(other(fmt)), ancestor=ancestor, template=template)

    message = f"not supported in the 3b window: {expected}"
    assert_rejected(plan, template, message)
    assert story_error(plan).count(message) == 1


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_race_lost_before_the_join_travels_at_0x37(fmt: StoryFormat) -> None:
    """Leg A step 3: the race on one platform, returned at 0x37 before the join."""

    plan, template = _join(fmt, _before_join(other(fmt), SOURCE_SLOT, {0x154: 0x09}))

    assert _event_writes(fmt, {0x154: 0x09})[0] in _story_writes(plan)
    assert not any(w.field.startswith("canonical.party.roster") for w in plan.writes)
    write_checked(plan, template)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("crossing", [False, True])
def test_s1_carries_chest_119_on_a_return_at_0x37(fmt: StoryFormat, crossing: bool) -> None:
    """Change S1 and control P2: chest 119 (Lab 32) opened on the other platform travels on a
    stage 1a return and on a crossing return alike."""

    template = _before_join(fmt, TEMPLATE_SLOT)
    profile = _CROSSING[fmt] if crossing else _HISTORY[fmt]

    plan, _ = _return(
        fmt,
        _before_join(other(fmt), SOURCE_SLOT, {0x00F: 0x80}),
        ancestor=_before_join(other(fmt), SOURCE_SLOT),
        template=template,
        profile=profile,
    )

    assert _event_writes(fmt, {0x00F: 0x80})[0] in _story_writes(plan)
    write_checked(plan, template)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("counter", "events", "expected"),
    [
        (0x34, {0x154: 0x09}, "source 0x154&0F is 0x09 at counter 0x34, not 0x00"),
        (0x33, {0x154: 0x09}, "source 0x154&0F is 0x09 at counter 0x33, not 0x00"),
        (0x37, {0x150: 0x04}, "source 0x150&0C is 0x04 at counter 0x37, not 0x00"),
    ],
)
def test_proto_dome_and_the_race_are_pinned_below_the_join(
    fmt: StoryFormat, counter: int, events: dict[int, int], expected: str
) -> None:
    """W11 below 0x3C: no race before the Bike Key, and no Proto Dome battle before the join."""

    keys = _BIKE_KEY_PLAYED if counter == 0x37 else None
    template = _window(fmt, TEMPLATE_SLOT, counter=counter, keys=keys)
    source = _window(other(fmt), SOURCE_SLOT, events, counter=counter, keys=keys)
    ancestor = _window(other(fmt), SOURCE_SLOT, counter=counter, keys=keys)

    plan, _ = _return(fmt, source, ancestor=ancestor, template=template)

    assert_rejected(plan, template, f"story bits and counter disagree: {expected}")


# J7 and J8.

_SOURCE_PRESERVES = {
    "unconfirmed": "source party ordering is not confirmed; preserve target/template values",
    "four": "source party contains more than three active members; preserve target/template values",
    "unmapped": "source party contains an unmapped roster name; preserve target/template values",
}


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("damage", sorted(_SOURCE_PRESERVES))
def test_a_party_plan_that_preserved_the_target_otherwise_rejects_the_join(
    fmt: StoryFormat, damage: str
) -> None:
    """J7 for party.py (SNES -> DS), whose preserve paths carry no loss; the reverse planner
    blocks instead, and the player guard rejects that."""

    source = _joined(other(fmt))
    party = source.ir.canonical["party"]
    if damage == "unconfirmed":
        source.ir.confidence["canonical.party.active"] = "provisional"
    elif damage == "four":
        party["active"] = [*party["active"], "Frog"]
    else:
        party["active"] = [*party["active"][:2], "Nobody"]

    plan, template = _join(fmt, source)

    if fmt == "ds-raw":
        assert_rejected(
            plan, template, f"party plan preserved the target: {_SOURCE_PRESERVES[damage]}"
        )
    else:
        assert_rejected(plan, template, "Story history requires a successful ordinary player-state")


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_join_onto_a_platform_without_the_recorded_layout_rejects(
    fmt: StoryFormat, monkeypatch: pytest.MonkeyPatch
) -> None:
    """J8, before gate step 0 recorded the second platform's layout for Marle staying."""

    monkeypatch.setitem(JOIN_LAYOUTS, fmt, {0x02: JOIN_LAYOUTS[fmt][0x02]})
    template = _before_join(fmt, TEMPLATE_SLOT)

    plan, _ = _join(fmt, _joined(other(fmt), 0x01), template=template)

    platform = _PLATFORM[fmt]
    assert_rejected(
        plan,
        template,
        f"no recorded {platform} roster with Marle staying; the join cannot be written yet",
        f"{_J3}{platform} with Marle staying: planned output 00 03 02 82 01 80 80 80 80",
        _PLAYER,
    )


# Exact party-loss stripping (section 5).


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_valid_join_strips_exactly_the_membership_loss(fmt: StoryFormat) -> None:
    source = _joined(other(fmt))
    template = _before_join(fmt, TEMPLATE_SLOT)
    ordinary = _ordinary(source, template, _CROSSING[fmt])
    baseline = story_baseline(template, _before_join(other(fmt), SOURCE_SLOT), _CROSSING_ID)

    plan = _apply(ordinary, source, template, baseline, _CROSSING[fmt])

    assert ordinary.losses == (
        PlanLoss(
            field="canonical.party.active",
            class_="lossy",
            reason=MEMBERSHIP_REASON,
            source_value=["Crono", "Robo", "Lucca"],
            written_value=["Crono", "Lucca", "Marle"],
        ),
    )
    assert plan.losses == ()
    # A second copy of the same loss is not stripped: exactly one loss goes.
    twice = replace(ordinary, losses=ordinary.losses * 2)
    assert_rejected(_apply(twice, source, template, baseline, _CROSSING[fmt]), template, _PLAYER)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("damage", ["positions", "values", "gold"])
def test_a_differing_or_unrelated_party_loss_still_rejects(fmt: StoryFormat, damage: str) -> None:
    """Unknown target positions, a membership loss whose values are not the records', and a
    valid join plus a gold loss."""

    source = _joined(other(fmt))
    template = _before_join(fmt, TEMPLATE_SLOT)
    ordinary = _ordinary(source, template, _CROSSING[fmt])
    loss = _membership_loss(ordinary)
    losses = {
        "positions": (replace(loss, reason=UNKNOWN_POSITIONS_REASON),),
        "values": (replace(loss, written_value=["Crono", "Marle", "Lucca"]),),
        "gold": (
            loss,
            PlanLoss(field="canonical.resources.gold", class_="lossy", reason="clamped"),
        ),
    }[damage]
    baseline = story_baseline(template, _before_join(other(fmt), SOURCE_SLOT), _CROSSING_ID)

    plan = _apply(replace(ordinary, losses=losses), source, template, baseline, _CROSSING[fmt])

    assert_rejected(plan, template, _PLAYER)


@pytest.mark.parametrize("fmt", FORMATS)
def test_an_unconfirmed_target_party_with_a_robo_gain_still_rejects(fmt: StoryFormat) -> None:
    template = _before_join(fmt, TEMPLATE_SLOT)
    template.ir.confidence["canonical.party.active"] = "provisional"

    plan, _ = _join(fmt, _joined(other(fmt)), template=template)

    assert_rejected(plan, template, _PLAYER)
    loss = _membership_loss(plan)
    assert (loss.reason, loss.written_value) == (UNCONFIRMED_TARGET_REASON, None)


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_robo_gain_on_an_anchor_rejects(fmt: StoryFormat) -> None:
    template = _before_join(fmt, TEMPLATE_SLOT)

    plan = _plan(_joined(other(fmt)), template)

    assert_rejected(plan, template, _PLAYER, "not a first-hop pair: roster differs; joined differs")
    assert _membership_loss(plan).reason == MEMBERSHIP_REASON


def test_join_plan_refuses_a_party_write_or_missing_character_writes() -> None:
    """The join's invariants raise, even under ``python -O``: the party planner wrote nothing,
    and every newly active member has a full set of guarded character writes (R1)."""

    template = _before_join("ds-raw", TEMPLATE_SLOT)
    source = _joined("snes-raw")
    ordinary = _ordinary(source, template, _CROSSING["ds-raw"])
    joined = extract_story_record(source.slot, source.fmt)
    before = extract_story_record(template.slot, template.fmt)
    party = PatchWrite("slot", "canonical.party.active[0]", 0xD38, 1, "u8", "party", 0)
    no_robo = tuple(
        w for w in ordinary.writes if not w.field.startswith("canonical.characters.Robo")
    )

    with pytest.raises(ValueError, match="party plan that wrote nothing"):
        join_plan(
            replace(ordinary, writes=(*ordinary.writes, party)),
            joined,
            before,
            template.slot,
            template.ir,
        )
    with pytest.raises(ValueError, match="complete character writes"):
        join_plan(replace(ordinary, writes=no_robo), joined, before, template.slot, template.ir)


def test_the_strip_needs_robo_in_for_the_member_who_stayed_behind() -> None:
    """Called directly: with Lucca recorded as staying, Robo did not replace her, so the
    Marle-staying membership loss stays; without an accepted join nothing is stripped."""

    template = _before_join("ds-raw", TEMPLATE_SLOT)
    source = _joined("snes-raw")
    ordinary = _ordinary(source, template, _CROSSING["ds-raw"])
    records = [extract_story_record(s.slot, s.fmt) for s in (source, template)]
    lucca = replace(records[0], events=_joined("snes-raw", 0x02).slot[0x603 : 0x603 + 512])

    assert without_join_loss(ordinary, *records, join=True).losses == ()
    assert without_join_loss(ordinary, lucca, records[1], join=True) is ordinary
    assert without_join_loss(ordinary, *records, join=False) is ordinary


# The report of a join hop.


def test_direction_chain_reports_stage_2b_for_a_join_and_writes_the_party() -> None:
    """Anchor SNES -> DS at 0x37, play Robo's join on the DS output, return DS -> SNES: the
    report names 2b, lists the party writes and validates against the published schema."""

    snes_origin = _before_join("snes-raw", SOURCE_SLOT)
    ds_template = _before_join("ds-raw", TEMPLATE_SLOT)
    anchor = SnesToDsDirection().execute_conversion(
        source_bytes=snes_origin.raw,
        source_slot=SOURCE_SLOT,
        target_bytes=ds_template.raw,
        target_slot=TEMPLATE_SLOT,
        profile=get_target_profile("chrono_trigger.ds.story_crossing_experimental"),
        policy=compatible_policy(),
        output_wrapper="raw",
        input_wrapper_hint="ds-raw",
    )
    assert anchor.output_bytes is not None and anchor.export_story is not None
    played = bytearray(anchor.output_bytes)
    played_slot = _joined("ds-raw").slot
    base = slot_base("ds-raw", TEMPLATE_SLOT)
    for start, end in ((0x228, 0x428), (0x428, 0x43A), (0xD38, 0xD42), (0x2052, 0x2056)):
        played[base + start : base + end] = played_slot[start:end]

    back = DsToSnesDirection().execute_conversion(
        source_bytes=Save(bytes(played), "ds-raw", TEMPLATE_SLOT).raw,
        source_slot=TEMPLATE_SLOT,
        target_bytes=snes_origin.raw,
        target_slot=SOURCE_SLOT,
        profile=get_write_target_profile("chrono_trigger.snes.story_crossing_experimental"),
        policy=compatible_policy(),
        sidecar_story=anchor.export_story,
    )

    story = cast(StoryReportPayload, back.report.story)
    assert story["stage"] == "3b"
    assert _story_schema_errors(story) == []
    writes = story["writes"]
    assert isinstance(writes, list)
    assert {
        "field": "canonical.party.joined_mask",
        "offset": "0x5AF",
        "index": None,
        "template": "0xE8",
        "written": "0xF8",
    } in writes
    assert back.output_bytes is not None
    returned = extract_story_record(
        snes.extract_slots(back.output_bytes)[SOURCE_SLOT].data, "snes-raw"
    )
    assert (returned.roster, returned.joined) == (_JOIN_ROSTERS[0x01], 0xF8)
    assert returned.locations[0] == Location(0x1F2, *_PROTO_DOME_EXIT, 0)


# Stage 2d (docs/research/story-stage2d-plan.md): the window reaches down to Medina at 0x4E.

# A 0x4E world save before Heckran Cave (gate step 0, run R2): no cave entry, no ambush yet.
_PRE_CAVE = {0x1A3: 0x00, 0x1AE: 0x00}
_PLAYER_GUARD = "Story history requires loss-free player transfer, including play time"
_W5 = "magic access 0x1E0 must agree with the tech plan"
_MAGIC = "magic access and story counter disagree: "
_DOOR = f"not supported in the 3b window: {MEDINA_DOOR_BAN}"
_DECLINED = f"not supported in the 3b window: {DECLINED_VORTEX_BAN}"
_BANGOR_GATE = f"not supported in the 3b window: {BANGOR_BAN}"
_SPEKKIO = "(Crono, Marle, Lucca)"


def _w5a(source: str, template: str = f"0x47 {_SPEKKIO}") -> str:
    return (
        f"magic access differs: source {source}, template {template}; the parties met Spekkio "
        "differently or a leg revisited him. Convert with a default profile, which keeps the "
        "target's techs"
    )


def _pre_cave(fmt: StoryFormat, slot: int, events: dict[int, int] | None = None) -> Save:
    return _window_2c(fmt, slot, _PRE_CAVE | (events or {}), counter=0x4E)


def _return_pre_cave(
    fmt: StoryFormat, source: Save, profile: CapabilityProfile | None = None
) -> tuple[ConversionPlan, Save]:
    return _return_2c(fmt, source, start=0x4E, events=_PRE_CAVE, profile=profile)


def _assert_reasons(plan: ConversionPlan, template: Save, *expected: str) -> None:
    """The plan rejects with exactly the ``expected`` reasons. The rejection joins reasons
    with '; ', which some reasons also contain, so both sides are split there and compared
    as multisets."""

    assert_rejected(plan, template)
    parts = sorted(part for reason in expected for part in reason.split("; "))
    assert sorted(story_error(plan).split("; ")) == parts


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("cave", [False, True])
def test_a_0x4e_world_save_on_the_1000_ad_map_anchors_in_the_2e_window(
    fmt: StoryFormat, cave: bool
) -> None:
    """Test 2: 0x4E on 0x1F0 resolves to 2e, before and after the cave."""

    events = None if cave else _PRE_CAVE
    template = _window_2c(fmt, TEMPLATE_SLOT, events, counter=0x4E)
    source = _window_2c(other(fmt), SOURCE_SLOT, events, counter=0x4E)

    plan = _plan(source, template)

    assert window_of(extract_story_record(source.slot, source.fmt)) is WINDOW_3B
    assert _story_writes(plan) == []
    assert NO_SIDECAR_WARNING in plan.warnings
    write_checked(plan, template)


# The ancestor and template of a 2d return from 0x4E, by what the leg on the other platform
# still had to play: Heckran alone, or also the cave, or also Melchior's hut.
_STARTS_2D = {
    "Heckran": {},
    "cave": _PRE_CAVE,
    "hut": _PRE_CAVE | {0x19A: 0x00},
}


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("start", sorted(_STARTS_2D))
@pytest.mark.parametrize("end", [0x51, 0x57])
def test_2d_return_writes_exactly_the_changed_bits_and_the_location(
    fmt: StoryFormat, start: str, end: int
) -> None:
    """Tests 3 and 4: from 0x4E the counter and the vortex; from before the cave also the
    cave entry and the ambushes; the hut when the leg visited it. One hop to 0x57 also writes
    the 2c bits across the era change, and L1 holds. No other byte changes."""

    source = _window_2c(other(fmt), SOURCE_SLOT, counter=end)
    plan, template = _return_2c(fmt, source, start=0x4E, events=_STARTS_2D[start])

    before = {0x000: 0x4E} | _BITS_2C[0x4E] | _STARTS_2D[start]
    after = {0x000: end} | _BITS_2C[end]
    events = {index: value for index, value in after.items() if value != before[index]}
    world, (x, y), last = _STOPS_2C[end]
    expected = _event_writes(fmt, events) + _location_writes(fmt, (world, x, y, 0), last)
    if fmt == "ds-raw":
        expected += [
            ("canonical.progress.ds_world.entrance_x8", 0x2052, x * 8),
            ("canonical.progress.ds_world.entrance_y8", 0x2054, y * 8),
        ]
    assert _story_writes(plan) == sorted(expected, key=lambda item: item[1])
    assert {0x000, 0x1F0} <= set(events)
    assert plan.losses == ()
    (warning,) = [w for w in plan.warnings if "story crossing" in w]
    assert "stage 3b" in warning
    output = extract_story_record(_output_slot(write_checked(plan, template), fmt), fmt)
    assert output.events[0x000] == end
    assert output.locations == extract_story_record(source.slot, source.fmt).locations


@pytest.mark.parametrize("fmt", FORMATS)
def test_p1_a_partial_cave_returns_its_cave_bits(fmt: StoryFormat) -> None:
    """Control P1: the leg entered the cave and fought one ambush, then world-saved at 0x4E."""

    source = _pre_cave(other(fmt), SOURCE_SLOT, {0x1A3: 0x02, 0x1AE: 0x01})

    plan, template = _return_pre_cave(fmt, source)

    assert [write for write in _story_writes(plan) if "story_state" in write[0]] == (
        _event_writes(fmt, {0x1A3: 0x02, 0x1AE: 0x01})
    )
    write_checked(plan, template)


# W11, W13 and the route bans (test 5).

_PARTIAL_2D = {
    "vortex at 0x4E": (
        0x4E,
        {0x1F0: 0x01},
        [_DISAGREE + "source 0x1F0&01 is 0x01 at counter 0x4E, not 0x00"],
    ),
    "declined vortex": (
        0x51,
        {0x1F0: 0x00},
        [_DISAGREE + "source 0x1F0&01 is 0x00 at counter 0x51, not 0x01", _DECLINED],
    ),
    "cave skipped": (
        0x51,
        {0x1A3: 0x00},
        [_DISAGREE + "source 0x1A3&02 is 0x00 at counter 0x51, not 0x02"],
    ),
    "door": (
        0x4E,
        {0x199: 0x00},
        [_DISAGREE + "source 0x199&80 is 0x00 at counter 0x4E, not 0x80", _DOOR],
    ),
    "Imps' house": (
        0x57,
        {0x19C: 0x00},
        [_DISAGREE + "source 0x19C&20 is 0x00 at counter 0x57, not 0x20"],
    ),
    "arrival scene": (
        0x5A,
        {0x1A2: 0x00},
        [_DISAGREE + "source 0x1A2&01 is 0x00 at counter 0x5A, not 0x01"],
    ),
    "Bangor": (0x57, {0x0A6: 0x03}, [_BANGOR_GATE]),
    "no magic": (
        0x4E,
        {0x1E0: 0x00},
        [_MAGIC + "source 0x1E0&41 is 0x00 at counter 0x4E, not 0x41"],
    ),
    "no Spekkio": (
        0x5A,
        {0x0E1: 0x00},
        [_MAGIC + "source 0x0E1&02 is 0x00 at counter 0x5A, not 0x02"],
    ),
}


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("case", sorted(_PARTIAL_2D))
def test_2d_partial_crossings_break_the_pins_and_name_their_bans(
    fmt: StoryFormat, case: str
) -> None:
    counter, events, expected = _PARTIAL_2D[case]
    template = _window_2c(fmt, TEMPLATE_SLOT, counter=0x4E)

    plan, _ = _return_2c(
        fmt, _window_2c(other(fmt), SOURCE_SLOT, events, counter=counter), start=0x4E
    )

    assert_rejected(plan, template, *expected)
    # The source's disagreement is named once, and so is a ban, which also binds the output.
    assert all(story_error(plan).count(reason) == 1 for reason in expected)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("role", ["ancestor", "template"])
def test_the_2d_pins_and_magic_also_bind_the_ancestor_and_template(
    fmt: StoryFormat, role: str
) -> None:
    broken = {0x1A2: 0x00, 0x0E1: 0x00}
    template = _window_2c(fmt, TEMPLATE_SLOT, broken if role == "template" else None, counter=0x4E)

    plan, _ = _return(
        fmt,
        _window_2c(other(fmt), SOURCE_SLOT, counter=0x51),
        ancestor=_window_2c(
            other(fmt), SOURCE_SLOT, broken if role == "ancestor" else None, counter=0x4E
        ),
        template=template,
    )

    assert_rejected(
        plan,
        template,
        _DISAGREE + f"{role} 0x1A2&01 is 0x00 at counter 0x4E, not 0x01",
        _MAGIC + f"{role} 0x0E1&02 is 0x00 at counter 0x4E, not 0x02",
    )


@pytest.mark.parametrize("fmt", FORMATS)
def test_w13_binds_the_planned_output(fmt: StoryFormat) -> None:
    """A template bit the source did not change stays, and W13 judges the merged events."""

    hop, template = _hop_records(fmt, (0x51, 0x57, 0x51), {0x1E0: 0x00})

    reasons = return_failures(_empty_plan(fmt), hop, template.slot, None, WINDOW_3B)

    assert _MAGIC + "planned output 0x1E0&41 is 0x00 at counter 0x57, not 0x41" in reasons


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("crossing", [True, False])
@pytest.mark.parametrize(
    ("events", "reason", "ban"),
    [
        ({0x1AE: 0x08}, "0x1AE&08 value 0x08 was never observed natively", ambush_ban(0x08)),
        ({0x1AE: 0x40}, "0x1AE&40 value 0x40 was never observed natively", ambush_ban(0x40)),
        ({0x14A: 0x01}, "0x14A bits 0x01 have no entry", POWER_TAB_BAN),
    ],
)
def test_2d_d5_route_bans_follow_the_tables_reason(
    fmt: StoryFormat, crossing: bool, events: dict[int, int], reason: str, ban: str
) -> None:
    """An unseen ambush and the Proto Dome Power Tab: crossing profiles name the ban after
    the table's reason, the stage 1a profile only the reason."""

    template = _pre_cave(fmt, TEMPLATE_SLOT)
    profile = _CROSSING[fmt] if crossing else _HISTORY[fmt]

    plan, _ = _return_pre_cave(fmt, _pre_cave(other(fmt), SOURCE_SLOT, events), profile)

    message = f"not supported in the 3b window: {ban}"
    assert_rejected(plan, template, reason)
    assert story_error(plan).count(message) == (1 if crossing else 0)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("index", [0x0A4, 0x150])
def test_a_2d_return_may_not_change_2b_story_bits(fmt: StoryFormat, index: int) -> None:
    """Test 6: D3' holds the 3b window to its own story bits."""

    template = _window_2c(fmt, TEMPLATE_SLOT, counter=0x4E)

    plan, _ = _return_2c(
        fmt, _window_2c(other(fmt), SOURCE_SLOT, {index: 0x40}, counter=0x51), start=0x4E
    )

    assert_rejected(plan, template, f"not supported in the 3b window: story events 0x{index:03X}")


@pytest.mark.parametrize("fmt", FORMATS)
def test_w5a_names_no_member_for_crono_s_companion_bit(fmt: StoryFormat) -> None:
    """0x40 comes with Crono's grant and names no one; the 0x80 bit is not compared."""

    template = _pre_cave(fmt, TEMPLATE_SLOT, {0x1E0: 0xC7})
    plan = _plan(_pre_cave(other(fmt), SOURCE_SLOT, {0x1E0: 0x41}), template)

    assert_rejected(plan, template, _w5a("0x41 (Crono)", f"0xC7 {_SPEKKIO}"))
    unflagged = _plan(_pre_cave(other(fmt), SOURCE_SLOT), template)
    assert "magic access differs" not in story_error(unflagged)


# The controls of the gameplay gate (stage 2d plan, section 5), each with its full reason set.


def _n1(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """A field save at the Heckran Cave save point, returned with the anchor's sidecar."""

    source_fmt = other(fmt)
    field = {0x204A: 3, 0x2050: 2, 0x2129: 0x80, 0x2052: 0xA8, 0x2053: 0x02, 0x2054: 0xC0}
    source = _window(
        source_fmt,
        SOURCE_SLOT,
        _BITS_2C[0x4E] | {0x1AE: 0x16, 0x1CF: 0x80},
        counter=0x4E,
        at=(22, 37),
        last=_STOPS_2C[0x4E][2],
        keys=_KEYS_2C,
        patch={0x2138: 0x07, **field, 0x2055: 0x01} if source_fmt == "ds-raw" else None,
        map_id=0x031,
    )
    plan, template = _return_pre_cave(fmt, source)
    world = ["primary map 0x031 is not a world map (0x1F0..0x1FF)", "event 0x1CF is 0x80, not 0"]
    if source_fmt == "ds-raw":
        world += [
            "DS 0x2052 is 680, not 176",
            "DS 0x2054 is 448, not 296",
            "DS 0x204A is 3, not 5",
            "DS 0x2129 is 128, not 0 or 1",
        ]
    return (
        plan,
        template,
        [
            "source fails the world-save test: " + "; ".join(world),
            "outside the story-crossing windows: source counter 0x4E on map 0x031",
            "not supported in the 3b window: story events 0x1CF",
            "0x1CF&80 is a scene byte and is never written",
            "planned output counter 0x4E on map 0x031 is not a pair of the 3b window",
        ],
    )


def _n2(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """An ambush no native save holds."""

    plan, template = _return_pre_cave(fmt, _pre_cave(other(fmt), SOURCE_SLOT, {0x1AE: 0x08}))
    return (
        plan,
        template,
        [
            "not supported in the 3b window: story events 0x1AE",
            "0x1AE&08 value 0x08 was never observed natively",
            f"not supported in the 3b window: {ambush_ban(0x08)}",
        ],
    )


def _n3(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """A 0x4E save on the 2300 A.D. map as an anchor onto a post-cave save; with S2 their
    portal counts (02 and 10) no longer matter."""

    template = _window_2c(fmt, TEMPLATE_SLOT, {0x14C: 0x10}, counter=0x4E)
    source = _window_2c(other(fmt), SOURCE_SLOT, {0x14C: 0x02}, counter=0x4E, map_id=0x1F2)
    return (
        _plan(source, template),
        template,
        [
            "outside the story-crossing windows: source counter 0x4E on map 0x1F2",
            "not a first-hop pair: primary differs",
        ],
    )


def _n4(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """A 0x4D world save on the 2300 A.D. map (after Spekkio, before Medina) as an anchor."""

    template = _pre_cave(fmt, TEMPLATE_SLOT)
    before_medina = _BITS_2C[0x4E] | _PRE_CAVE | {0x199: 0x00, 0x19C: 0x00, 0x1A2: 0x00}
    source = _window_2c(other(fmt), SOURCE_SLOT, before_medina, counter=0x4D, map_id=0x1F2)
    return (
        _plan(source, template),
        template,
        [
            "outside the story-crossing windows: source counter 0x4D on map 0x1F2",
            "not a first-hop pair: primary differs; events differ outside history entries: "
            "0x000, 0x199, 0x19C, 0x1A2",
        ],
    )


def _n5(fmt: StoryFormat, roster: bool) -> tuple[ConversionPlan, Save, list[str]]:
    """A Spekkio revisit with Robo in the party: his grant 0x1E0&08 and 0x1E2&01."""

    source_fmt = other(fmt)
    base = ROSTER_OFFSET[source_fmt]
    swap = {base + 2: 0x03, base + 5: 0x01} if roster else None
    source = _window_2c(
        source_fmt, SOURCE_SLOT, _PRE_CAVE | {0x1E0: 0x4F, 0x1E2: 0x01}, counter=0x4E, patch=swap
    )
    plan, template = _return_pre_cave(fmt, source)
    # Since 2e merged the End of Time, 0x1E0&7F is a window story mask: D3' names only 0x1E2.
    scope = "roster, story events 0x1E2" if roster else "story events 0x1E2"
    return (
        plan,
        template,
        [
            _PLAYER_GUARD,
            f"not supported in the 3b window: {scope}",
            # Since table version 8 (3a) 0x1E0&7F is a value entry, and Robo's bit a route ban.
            "0x1E0&7F value 0x4F was never observed natively",
            f"not supported in the 3b window: {ROBO_BAN}",
            "0x1E2 bits 0x01 have no entry",
            _W5,
            _w5a("0x4F (Crono, Marle, Lucca, Robo)"),
        ],
    )


def _n6(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """The vortex bit at 0x4E."""

    plan, template = _return_pre_cave(fmt, _pre_cave(other(fmt), SOURCE_SLOT, {0x1F0: 0x01}))
    return (
        plan,
        template,
        [
            _DISAGREE + "source 0x1F0&01 is 0x01 at counter 0x4E, not 0x00",
            _DISAGREE + "planned output 0x1F0&01 is 0x01 at counter 0x4E, not 0x00",
        ],
    )


def _n7(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """A 0x4E save without magic."""

    plan, template = _return_pre_cave(fmt, _pre_cave(other(fmt), SOURCE_SLOT, {0x1E0: 0x00}))
    return (
        plan,
        template,
        [
            _PLAYER_GUARD,
            _MAGIC + "source 0x1E0&41 is 0x00 at counter 0x4E, not 0x41",
            # 0x00 is an observed value of the 0x1E0&7F entry (table version 8), so D5 passes
            # it. Since 2e the window spans the grant: 0x1E0&7F is a story mask (no D3'), and
            # the planned output reads the tech plan's write, the template's 0x47 (no W13).
            _W5,
            _w5a("0x00 (none)"),
        ],
    )


def _n9(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Leg A's return (the hut, the cave and Heckran) with the stage 1a profile."""

    template = _window_2c(fmt, TEMPLATE_SLOT, _STARTS_2D["hut"], counter=0x4E)
    plan, _ = _return_2c(
        fmt,
        _window_2c(other(fmt), SOURCE_SLOT, counter=0x51),
        start=0x4E,
        events=_STARTS_2D["hut"],
        profile=_HISTORY[fmt],
    )
    return (
        plan,
        template,
        ["outside stage 1a: counter, story events 0x000, 0x19A, 0x1A3, 0x1AE, 0x1F0"],
    )


def _n10(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Leg A's return onto its origin after one more save there (an opaque byte moved)."""

    origin = _pre_cave(fmt, TEMPLATE_SLOT)
    forked = _window_2c(fmt, TEMPLATE_SLOT, _PRE_CAVE, counter=0x4E, patch={0x5E0: 0x01})
    baseline = story_baseline(origin, _pre_cave(other(fmt), SOURCE_SLOT), _CROSSING_ID)
    source = _window_2c(other(fmt), SOURCE_SLOT, counter=0x51)
    return (
        _plan(source, forked, baseline),
        forked,
        ["template differs from the recorded origin (fork)"],
    )


def _n11(fmt: StoryFormat, door: bool) -> tuple[ConversionPlan, Save, list[str]]:
    """The Bangor Dome detour (0x0A6&02), with Medina reached by the pillar or by a door."""

    entry = {0x199: 0x00} if door else {}
    source = _pre_cave(other(fmt), SOURCE_SLOT, {0x0A6: 0x02, **entry})
    plan, template = _return_pre_cave(fmt, source)
    if not door:
        return (
            plan,
            template,
            [
                "not supported in the 3b window: story events 0x0A6",
                "0x0A6 bits 0x02 have no entry",
                _BANGOR_GATE,
            ],
        )
    return (
        plan,
        template,
        [
            _DISAGREE + "source 0x199&80 is 0x00 at counter 0x4E, not 0x80",
            _DOOR,
            # Since table version 9, 0x199&80 is an admitted 2e bitfield: clearing it is D6.
            "not supported in the 3b window: story events 0x0A6",
            "0x0A6 bits 0x02 have no entry",
            "pickup or flag cleared: 0x199&80",
            _BANGOR_GATE,
            _DISAGREE + "planned output 0x199&80 is 0x00 at counter 0x4E, not 0x80",
        ],
    )


def _n12(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """A declined vortex: Heckran beaten, the party walked out."""

    source = _window_2c(other(fmt), SOURCE_SLOT, {0x1F0: 0x00}, counter=0x51)
    plan, template = _return_pre_cave(fmt, source)
    return (
        plan,
        template,
        [
            _DISAGREE + "source 0x1F0&01 is 0x00 at counter 0x51, not 0x01",
            _DISAGREE + "planned output 0x1F0&01 is 0x00 at counter 0x51, not 0x01",
            _DECLINED,
        ],
    )


def _n13(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Lineages that met Spekkio with different parties, as an anchor."""

    template = _pre_cave(fmt, TEMPLATE_SLOT)
    source = _pre_cave(other(fmt), SOURCE_SLOT, {0x1E0: 0x4D})
    return (
        _plan(source, template),
        template,
        [
            _PLAYER_GUARD,
            "not a first-hop pair: events differ outside history entries: 0x1E0",
            _w5a("0x4D (Crono, Lucca, Robo)"),
        ],
    )


def _n14(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Melchior's hut skipped on the source only, as an anchor. The hut is a story entry of
    the 2d window, now 2e (review finding F1), so the join refuses it (A1), not the pickup check."""

    template = _pre_cave(fmt, TEMPLATE_SLOT)
    return (
        _plan(_pre_cave(other(fmt), SOURCE_SLOT, {0x19A: 0x00}), template),
        template,
        ["not a first-hop pair: events differ outside history entries: 0x19A"],
    )


_CONTROLS_2D: dict[str, Callable[[StoryFormat], tuple[ConversionPlan, Save, list[str]]]] = {
    "N1": _n1,
    "N2": _n2,
    "N3": _n3,
    "N4": _n4,
    "N5": lambda fmt: _n5(fmt, roster=True),
    "N5 without a roster change": lambda fmt: _n5(fmt, roster=False),
    "N6": _n6,
    "N7": _n7,
    "N9": _n9,
    "N10": _n10,
    "N11": lambda fmt: _n11(fmt, door=False),
    "N11 with a door entry": lambda fmt: _n11(fmt, door=True),
    "N12": _n12,
    "N13": _n13,
    "N14": _n14,
}


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("control", sorted(_CONTROLS_2D))
def test_2d_controls_reject_with_their_full_reason_set(fmt: StoryFormat, control: str) -> None:
    plan, template, expected = _CONTROLS_2D[control](fmt)

    _assert_reasons(plan, template, *expected)


def test_n8_a_2b_ancestor_with_a_2d_source_passes_the_record_guards() -> None:
    """Control N8 (unit test only): a source played into the 2d window returned against a 2b
    ancestor and its 2b origin. Before the 3b merge the hop guards named the cross-window
    reason; now all three records are saves of the one window and pass them, and the return
    is rejected by the world-crossing ban
    (``test_a_world_hop_across_the_end_of_time_rejects_with_the_world_crossing_ban``)."""

    ancestor = _window("ds-raw", SOURCE_SLOT)
    source = _window_2c("ds-raw", SOURCE_SLOT, counter=0x4E)
    template = _window("snes-raw", TEMPLATE_SLOT)

    reasons = hop_failures(
        (
            ("ancestor", extract_story_record(ancestor.slot, "ds-raw"), None),
            ("source", extract_story_record(source.slot, "ds-raw"), source.slot),
            ("template", extract_story_record(template.slot, "snes-raw"), template.slot),
        )
    )

    assert reasons == []


# Review finding F1: the hut and ambush entries belong to the 2d (now 2e) window, not to stage 1a.


@pytest.mark.parametrize("fmt", FORMATS)
def test_stage_1a_still_rejects_an_ambush_fought_on_its_leg(fmt: StoryFormat) -> None:
    """A stage 1a return at 0x4E whose leg fought the entrance ambush 0x1AE&01 rejects as
    before version 7, and writes nothing."""

    template = _pre_cave(fmt, TEMPLATE_SLOT)

    plan, _ = _return_pre_cave(
        fmt, _pre_cave(other(fmt), SOURCE_SLOT, {0x1AE: 0x01}), _HISTORY[fmt]
    )

    _assert_reasons(plan, template, "outside stage 1a: story events 0x1AE")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("crossing", [False, True])
@pytest.mark.parametrize("events", [{0x1AE: 0x08}, {0x1AE: 0x01}, {0x19A: 0x00}])
def test_a_first_hop_differing_in_hut_or_ambush_bits_rejects(
    fmt: StoryFormat, crossing: bool, events: dict[int, int]
) -> None:
    """A nominated ambush (0x1AE&08), an admitted one or the hut, differing between the
    saves of a first hop, rejects for both story profiles: no join treats them as history."""

    template = _pre_cave(fmt, TEMPLATE_SLOT)
    profile = _CROSSING[fmt] if crossing else _HISTORY[fmt]
    source = _pre_cave(other(fmt), SOURCE_SLOT, events)

    plan = _apply(_ordinary(source, template, profile), source, template, None, profile)

    (index,) = events
    _assert_reasons(
        plan,
        template,
        f"not a first-hop pair: events differ outside history entries: 0x{index:03X}",
    )


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_first_hop_differing_in_the_power_tab_and_portal_count_names_only_the_tab(
    fmt: StoryFormat,
) -> None:
    """Review finding F2: 0x14C (template-owned since S2) never blocks, but the Power Tab
    award 0x14A&01 has no entry and does."""

    template = _pre_cave(fmt, TEMPLATE_SLOT, {0x14A: 0x01, 0x14C: 0x10})

    plan = _plan(_pre_cave(other(fmt), SOURCE_SLOT, {0x14C: 0x03}), template)

    _assert_reasons(
        plan, template, "not a first-hop pair: events differ outside history entries: 0x14A"
    )


# Stage 3a (docs/research/story-stage3-plan.md): Spekkio's grant at the End of Time save point.

_EOT = 0x1D0
_EOT_TILE = (24, 22)
# The secondary is Spekkio's room on both platforms at 0x4C and 0x4D.
_SPEKKIO_ROOM = (0x1D1, 5, 15, 0)
# Gaspar's first talk, Proto Dome cleared and the save-point latch: every 3a save (W14, G3').
_EOT_EVENTS = _PAST_FACTORY | {0x1CF: 0x80}
_EOT_KEYS = {_BIKE_KEY: 1, _KEY: 1}
# DS mode bytes on the save point (0x2129 holds bit 7 at field saves) and the window value.
_EOT_DS = {0x204A: 2, 0x2050: 0, 0x2129: 0x80, 0x2138: 0x07}
# Before the grant, as in s10: Crono and Lucca hold two single techs, Marle one.
_BEFORE_TECHS = {0: (2, 0xC0), 1: (1, 0x80), 2: (2, 0xC0)}
_GRANT_TP = {0: 0xA0, 1: 0x96, 2: 0xA0}
# Crono, Marle and Lucca: the active party of ROSTER, granted 0x47.
_CREW = (0, 1, 2)
_UNIT = "Spekkio's grant must move as one unit: "
_KEEPS = _UNIT + "the tech plan keeps the template's magic access"
_G2 = _UNIT + "techs or TP differ from the origin beyond the grant: "
_W14_OUTPUT = _MAGIC + "planned output 0x1E0&41 is 0x00 at counter 0x4D, not 0x41"
_UNSUPPORTED_3B = "not supported in the 3b window: "


def _g1(held: str) -> str:
    return (
        f"{_UNIT}source magic access {held} is not the grant to the active party "
        "{Crono, Marle, Lucca}"
    )


def _member_offsets(fmt: StoryFormat, member: int) -> tuple[int, int, int, int]:
    """Slot offsets of one member's tech count, single mask, next-tech TP and total TP."""

    if fmt == "ds-raw":
        base = ds.STATUS_BLOCK_OFFSET + member * ds.STATUS_BLOCK_SIZE
        return (
            ds.TECH_COUNTS_OFFSET + member,
            ds.TECH_SINGLE_MASKS_OFFSET + member,
            base + ds.CHAR_NEXT_TECH_TP_OFFSET,
            base + ds.CHAR_TOTAL_TP_OFFSET,
        )
    base = snes.CHARACTER_BLOCK_OFFSET + member * snes.CHARACTER_BLOCK_SIZE
    return (
        snes.TECH_COUNTS_OFFSET + member,
        snes.TECH_SINGLE_MASKS_OFFSET + member,
        base + snes.CHAR_NEXT_TECH_TP_OFFSET,
        base + snes.CHAR_TOTAL_TP_OFFSET,
    )


def _tech_patch(fmt: StoryFormat, granted: tuple[int, ...]) -> dict[int, int]:
    """Counts, single masks and next-tech TP (low byte) of Crono, Marle and Lucca, with the
    grant's for each ``granted`` member."""

    patch: dict[int, int] = {}
    for member, (count, mask) in _BEFORE_TECHS.items():
        count_at, mask_at, tp_at, _ = _member_offsets(fmt, member)
        taught = member in granted
        patch[count_at] = 3 if taught else count
        patch[mask_at] = mask | 0xE0 if taught else mask
        patch[tp_at] = _GRANT_TP[member] if taught else 0
    return patch


def _eot(
    fmt: StoryFormat,
    slot: int,
    counter: int,
    events: dict[int, int] | None = None,
    *,
    granted: tuple[int, ...] = (),
    at: tuple[int, int] = _EOT_TILE,
    facing: int = 0,
    map_id: int = _EOT,
    patch: dict[int, int] | None = None,
) -> Save:
    """A save on the End of Time save point at ``counter``; the ``granted`` members hold
    Spekkio's grant (their techs, 0x1E0 and 0x0E1&02). DS saves hold the save point's mode
    bytes and the 3b window value 0x2138 = 07."""

    grant = {0x0E1: 0x02, 0x1E0: 0x40 | sum(1 << m for m in granted)} if granted else {}
    field = dict(_EOT_DS) if fmt == "ds-raw" else {}
    return _window(
        fmt,
        slot,
        _EOT_EVENTS | grant | (events or {}),
        counter=counter,
        at=at,
        last=_SPEKKIO_ROOM,
        keys=_EOT_KEYS,
        map_id=map_id,
        patch={
            **field,
            **_tech_patch(fmt, granted),
            LOCATION_OFFSETS[fmt][0] + 4: facing,
            **(patch or {}),
        },
    )


def _before(fmt: StoryFormat, slot: int, events: dict[int, int] | None = None) -> Save:
    """A 0x4C save before Spekkio's grant."""

    return _eot(fmt, slot, 0x4C, events)


def _after(
    fmt: StoryFormat,
    slot: int,
    events: dict[int, int] | None = None,
    *,
    at: tuple[int, int] = _EOT_TILE,
    patch: dict[int, int] | None = None,
) -> Save:
    """A 0x4D save after the grant to Crono, Marle and Lucca."""

    return _eot(fmt, slot, 0x4D, events, granted=_CREW, at=at, patch=patch)


def _return_3a(
    fmt: StoryFormat,
    source: Save,
    *,
    ancestor: Save | None = None,
    template: Save | None = None,
    profile: CapabilityProfile | None = None,
) -> tuple[ConversionPlan, Save]:
    """Return ``source`` into ``fmt`` onto a 0x4C origin whose hop is a 0x4C ancestor."""

    return _return(
        fmt,
        source,
        ancestor=ancestor or _before(other(fmt), SOURCE_SLOT),
        template=template or _before(fmt, TEMPLATE_SLOT),
        profile=profile,
    )


def _tech_writes(plan: ConversionPlan) -> dict[str, object]:
    return {w.field: w.value_preview for w in plan.writes if w.field.startswith("canonical.techs")}


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("counter", [0x4C, 0x4D])
def test_3a_saves_resolve_to_the_field_window_and_anchor_without_a_write(
    fmt: StoryFormat, counter: int
) -> None:
    """Tests 1 and 2: both 3a counters on the save point resolve to 2e (3a before the merge)
    and pass the save-point test; an anchor between them writes no story byte, whatever their
    facing."""

    granted = _CREW if counter == 0x4D else ()
    source = _eot(other(fmt), SOURCE_SLOT, counter, granted=granted, facing=1)
    template = _eot(fmt, TEMPLATE_SLOT, counter, granted=granted, facing=2)
    record = extract_story_record(source.slot, source.fmt)

    plan = _plan(source, template)

    assert window_of(record) is WINDOW_3B
    assert save_point_problems(record, END_OF_TIME) == ()
    assert _story_writes(plan) == []
    assert NO_SIDECAR_WARNING in plan.warnings
    write_checked(plan, template)


_SAVE_POINT_FAILURES: dict[str, tuple[dict[int, int], tuple[int, int], str]] = {
    "off the tile": ({}, (24, 23), "primary 0x1D0 (24,23) is not the End of Time save point "),
    "latch clear": ({0x1CF: 0x00}, _EOT_TILE, "event 0x1CF is 0x00, not 0x80"),
    "song latch": ({0x1ED: 0x01}, _EOT_TILE, "event 0x1ED is 0x01, not 0x00"),
    "prison countdown": ({0x197: 0x03}, _EOT_TILE, "event 0x197 is 0x03, not 0x00"),
}


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("case", sorted(_SAVE_POINT_FAILURES))
def test_the_save_point_test_names_each_failure(fmt: StoryFormat, case: str) -> None:
    events, at, problem = _SAVE_POINT_FAILURES[case]
    record = extract_story_record(_before(fmt, SOURCE_SLOT, events).slot, fmt)
    if at != _EOT_TILE:
        record = replace(record, locations=(Location(_EOT, *at, 0), *record.locations[1:]))

    (failure,) = save_point_problems(record, END_OF_TIME)

    assert failure.startswith(problem)


@pytest.mark.parametrize(
    ("offset", "value", "problem"),
    [(0x2050, 2, "DS 0x2050 is 2, not 0"), (0x2129, 0x01, "DS 0x2129 is 1, not 0 or 128")],
)
def test_the_save_point_test_holds_the_ds_mode_bytes(offset: int, value: int, problem: str) -> None:
    record = extract_story_record(_eot("ds-raw", 0, 0x4C, patch={offset: value}).slot, "ds-raw")

    assert save_point_problems(record, END_OF_TIME) == (problem,)
    clear = extract_story_record(_eot("ds-raw", 0, 0x4C, patch={0x2129: 0x00}).slot, "ds-raw")
    assert save_point_problems(clear, END_OF_TIME) == ()


@pytest.mark.parametrize("fmt", FORMATS)
def test_a1_prime_compares_the_primary_without_the_facing_but_with_the_tile(
    fmt: StoryFormat,
) -> None:
    """Test 2: a 3a anchor whose primaries differ only in facing passes (above); one a tile
    off rejects, by the join and by the save-point test."""

    template = _before(fmt, TEMPLATE_SLOT)
    source = _eot(other(fmt), SOURCE_SLOT, 0x4C, at=(24, 23))

    _assert_reasons(
        _plan(source, template),
        template,
        "source fails the save-point test: primary 0x1D0 (24,23) is not the End of Time save "
        "point 0x1D0 (24,22)",
        "not a first-hop pair: primary differs",
    )


@pytest.mark.parametrize("fmt", FORMATS)
def test_3a_return_writes_the_counter_spekkio_flag_and_the_tech_unit(fmt: StoryFormat) -> None:
    """Test 3: a 4C -> 4D return writes the counter and 0x0E1 as events and the tech unit
    through the tech plan under O1: no location, DS world copy or 0x1E0 event write, no loss,
    and the output equals the native 4D save in events, tuples and techs. A template facing
    another way than the ancestor is template-owned (A1')."""

    template = _eot(fmt, TEMPLATE_SLOT, 0x4C, facing=1)
    plan, _ = _return_3a(fmt, _after(other(fmt), SOURCE_SLOT), template=template)

    assert _story_writes(plan) == _event_writes(fmt, {0x000: 0x4D, 0x0E1: 0x02})
    techs = _tech_writes(plan)
    assert techs["canonical.techs.magic_access_mask"] == 0x47
    assert [techs[f"canonical.techs.counts[{m}]"] for m in range(3)] == [3, 3, 3]
    assert [techs[f"canonical.techs.single_masks[{m}]"] for m in range(3)] == [0xE0] * 3
    tp = {w.field: w.value_preview for w in plan.writes if w.field.endswith("next_tech_tp")}
    assert [tp[f"canonical.characters.{n}.next_tech_tp"] for n in ("Crono", "Marle", "Lucca")] == [
        0xA0,
        0x96,
        0xA0,
    ]
    registry = [w for w in plan.writes if w.field.startswith("canonical.techs.ds_tech_registry")]
    assert bool(registry) == (fmt == "ds-raw")
    assert plan.losses == ()
    assert not any(f.field == "canonical.techs" for f in plan.preserved_target_features)
    (warning,) = [w for w in plan.warnings if "story crossing" in w]
    assert "stage 3b" in warning and "0x20B6" in warning
    output_slot = _output_slot(write_checked(plan, template), fmt)
    output = extract_story_record(output_slot, fmt)
    native = _eot(fmt, TEMPLATE_SLOT, 0x4D, granted=_CREW, facing=1)
    assert output.events == extract_story_record(native.slot, fmt).events
    assert output.locations == extract_story_record(template.slot, fmt).locations
    for member in range(3):
        count_at, mask_at, tp_at, _ = _member_offsets(fmt, member)
        assert [output_slot[at] for at in (count_at, mask_at, tp_at)] == [
            native.slot[at] for at in (count_at, mask_at, tp_at)
        ]


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("counter", [0x4C, 0x4D])
def test_3a_returns_that_stay_on_one_side_of_the_grant_need_no_override(
    fmt: StoryFormat, counter: int
) -> None:
    """Continuation (K1, K2): a return between two saves at one counter has an empty story
    delta and writes the techs as the ordinary plan does."""

    granted = _CREW if counter == 0x4D else ()
    plan, template = _return_3a(
        fmt,
        _eot(other(fmt), SOURCE_SLOT, counter, granted=granted),
        ancestor=_eot(other(fmt), SOURCE_SLOT, counter, granted=granted),
        template=_eot(fmt, TEMPLATE_SLOT, counter, granted=granted),
    )

    assert _story_writes(plan) == []
    assert _tech_writes(plan)["canonical.techs.magic_access_mask"] == (0x47 if granted else 0)
    write_checked(plan, template)


@pytest.mark.parametrize("fmt", FORMATS)
def test_default_profiles_keep_the_magic_access_preservation(fmt: StoryFormat) -> None:
    """Not a control: Leg A's source with a default profile keeps the template's techs and
    story (de1e3d1), and the preserved unit carries the typed code."""

    source, template = _after(other(fmt), SOURCE_SLOT), _before(fmt, TEMPLATE_SLOT)
    profile = get_target_profile("chrono_trigger.ds.default")
    if fmt == "snes-raw":
        profile = get_write_target_profile("chrono_trigger.snes.default")

    plan = _plan(source, template, None, profile)

    (feature,) = [f for f in plan.preserved_target_features if f.field == "canonical.techs"]
    assert isinstance(feature, TechPreservedFeature) and feature.code == "magic_access"
    assert _tech_writes(plan) == {}
    assert _story_writes(plan) == []


def _magic_plan(fmt: StoryFormat) -> tuple[ConversionPlan, Save, Save]:
    """The ordinary crossing plan of Leg A's pair: the tech unit kept for magic access."""

    source, template = _after(other(fmt), SOURCE_SLOT), _before(fmt, TEMPLATE_SLOT)
    return _ordinary(source, template, _CROSSING[fmt]), source, template


@pytest.mark.parametrize("fmt", FORMATS)
def test_o1_applies_only_to_the_magic_access_code(fmt: StoryFormat) -> None:
    """Test 4: a plan kept for another code, or not kept at all, comes back unchanged."""

    plan, source, template = _magic_plan(fmt)
    record = extract_story_record(source.slot, source.fmt)
    loadout = replace(
        plan,
        preserved_target_features=tuple(
            replace(f, code="loadout") if isinstance(f, TechPreservedFeature) else f
            for f in plan.preserved_target_features
        ),
    )
    unkept = replace(
        plan,
        preserved_target_features=tuple(
            f for f in plan.preserved_target_features if not isinstance(f, TechPreservedFeature)
        ),
    )

    for kept in (loadout, unkept):
        assert spekkio_tech_plan(kept, record, source.ir, template.ir) == (kept, False, [])
    replanned, applied, failures = spekkio_tech_plan(plan, record, source.ir, template.ir)
    assert (applied, failures) == (True, [])
    reason = TECH_PRESERVATION_REASONS["magic_access"]
    assert not any(loss.reason == reason for loss in replanned.losses)
    assert not any(issue.message == reason for issue in replanned.issues)


@pytest.mark.parametrize("fmt", FORMATS)
def test_o1_rejects_when_the_re_plan_still_keeps_the_techs(fmt: StoryFormat) -> None:
    """Test 4: with the magic-access check off, the TP check runs; unconfirmed TP keeps the
    unit, so the hop rejects instead of writing part of it."""

    source = _after(other(fmt), SOURCE_SLOT)
    source.ir.confidence["canonical.characters.Crono.next_tech_tp"] = "unknown"

    plan, template = _return_3a(fmt, source)

    assert_rejected(
        plan,
        template,
        _UNIT
        + "the tech plan still keeps the target's techs: "
        + TECH_PRESERVATION_REASONS["tp_unconfirmed"],
        _w5a(f"0x47 {_SPEKKIO}", "0x00 (none)"),
    )


# Test 4: one byte outside the grant delta, per member and field, rejects through G2.
_DELTA_CHANGES: dict[str, tuple[int, int, str]] = {
    "Crono count": (0, 0, "Crono"),
    "Marle single mask": (1, 1, "Marle"),
    "Lucca next-tech TP": (2, 2, "Lucca"),
    "Crono total TP": (0, 3, "Crono"),
    "Robo count": (3, 0, "Robo"),
    "Robo next-tech TP": (3, 2, "Robo"),
    "Frog total TP": (4, 3, "Frog"),
}


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("case", sorted(_DELTA_CHANGES))
def test_g2_names_each_change_beyond_the_grant(fmt: StoryFormat, case: str) -> None:
    member, field, name = _DELTA_CHANGES[case]
    source_fmt = other(fmt)
    offset = _member_offsets(source_fmt, member)[field]
    played = _after(source_fmt, SOURCE_SLOT)

    plan, template = _return_3a(
        fmt, _after(source_fmt, SOURCE_SLOT, patch={offset: played.slot[offset] + 1})
    )

    assert_rejected(plan, template, _G2 + name)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("group", ["dual", "triple"])
def test_g2_holds_the_dual_and_triple_techs(fmt: StoryFormat, group: str) -> None:
    source_fmt = other(fmt)
    adapter = ds if source_fmt == "ds-raw" else snes
    offset = adapter.TECH_DUAL_MASKS_OFFSET if group == "dual" else adapter.TECH_TRIPLE_MASKS_OFFSET

    plan, template = _return_3a(fmt, _after(source_fmt, SOURCE_SLOT, patch={offset: 0x25}))

    assert_rejected(plan, template, _G2 + "dual or triple techs")


@pytest.mark.parametrize("fmt", FORMATS)
def test_g0_and_g2_fail_closed(fmt: StoryFormat) -> None:
    """W5' directly: a template or ancestor holding magic access already, and an origin
    whose techs are not decoded."""

    ancestor, source, template = (
        extract_story_record(save.slot, save.fmt)
        for save in (
            _before(other(fmt), SOURCE_SLOT, {0x1E0: 0x41}),
            _after(other(fmt), SOURCE_SLOT),
            _before(fmt, TEMPLATE_SLOT, {0x1E0: 0x47}),
        )
    )
    played, origin = _after(other(fmt), SOURCE_SLOT), _before(fmt, TEMPLATE_SLOT)

    assert grant_failures((ancestor, source, template), played.ir, origin.ir)[:2] == [
        _UNIT + "the ancestor already holds magic access 0x41",
        _UNIT + "the template already holds magic access 0x47",
    ]
    del origin.ir.canonical["techs"]
    assert grant_failures((ancestor, source, template), played.ir, origin.ir)[-1] == (
        _UNIT + "the source or origin tech state is not decoded"
    )


@pytest.mark.parametrize(
    ("active", "named"),
    [("00 03 02", "{Crono, Lucca, Robo}"), ("01 02 04", "{Marle, Lucca, Frog}")],
)
def test_g1_admits_no_grant_with_robo_active_or_crono_away(active: str, named: str) -> None:
    """The grant to a party with Robo, or without Crono, was never played: G1 rejects it
    whatever 0x1E0 holds."""

    before, played = _before("ds-raw", SOURCE_SLOT), _after("ds-raw", SOURCE_SLOT)
    ancestor, template = (extract_story_record(save.slot, save.fmt) for save in (before, before))
    source = replace(
        extract_story_record(played.slot, played.fmt),
        roster=bytes.fromhex(f"{active} 81 82 80 80 80 80"),
    )

    assert grant_failures((ancestor, source, template), played.ir, before.ir) == [
        f"{_UNIT}source magic access {{Crono, Marle, Lucca}} is not the grant to the active "
        f"party {named}"
    ]


def _planned(fields: dict[str, int]) -> list[PatchWrite]:
    return [
        PatchWrite("slot", field, 0, 1, "u8", "characters", value)
        for field, value in fields.items()
    ]


def test_m3_checks_each_granted_members_planned_count_and_next_tech_tp() -> None:
    """Test 5: a forced next-tech TP or count write other than the grant's rejects."""

    writes = _planned(
        {
            "canonical.characters.Marle.next_tech_tp": 0xA0,
            "canonical.techs.counts[1]": 2,
            "canonical.characters.Crono.next_tech_tp": 0xA0,
            "canonical.techs.counts[0]": 3,
        }
    )

    assert grant_write_failures(writes, [0, 1, 2]) == [
        _UNIT + "planned next-tech TP for Marle is 160, not 150",
        _UNIT + "planned tech count for Marle is 2, not 3",
        _UNIT + "planned next-tech TP for Lucca is None, not 160",
        _UNIT + "planned tech count for Lucca is None, not 3",
    ]


@pytest.mark.parametrize("fmt", FORMATS)
def test_m1_binds_the_planned_counts_to_the_planned_magic_access(fmt: StoryFormat) -> None:
    """M1 on the planned output: counts come from the tech writes, else the template."""

    records = tuple(
        extract_story_record(save.slot, save.fmt)
        for save in (
            _before(other(fmt), SOURCE_SLOT),
            _after(other(fmt), SOURCE_SLOT),
            _before(fmt, TEMPLATE_SLOT),
        )
    )
    hop = cast(tuple[StoryRecord, StoryRecord, StoryRecord], records)
    template = _before(fmt, TEMPLATE_SLOT)
    plan = replace(
        _empty_plan(fmt),
        writes=tuple(
            _planned({"canonical.techs.magic_access_mask": 0x47, "canonical.techs.counts[0]": 3})
        ),
    )

    assert output_failures(plan, hop, template.slot) == [
        "magic access 0x1E0 does not match the tech counts: planned output 0x1E0 is 0x47 for "
        "Marle, Lucca"
    ]


def test_the_spekkio_unit_is_keyed_on_the_boundary() -> None:
    """O1, W5' and the tech plan's ownership of 0x1E0 belong to a hop across 0x4D in a window
    that spans it (3b, as 2e before it); a hop that stays on one side of the grant is no
    crossing."""

    before, after = (
        extract_story_record(save.slot, save.fmt)
        for save in (_before("ds-raw", SOURCE_SLOT), _after("ds-raw", SOURCE_SLOT))
    )
    assert [tech_owns_magic(w) for w in (WINDOW_3B, None)] == [True, False]
    assert crosses_grant((before, after, before), WINDOW_3B)
    assert not crosses_grant((after, after, after), WINDOW_3B)
    assert not crosses_grant((before, after, before), None)


# The controls of the gameplay gate (stage 3 plan, section 4), each with its full reason set.


def _n1_3a(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """A field save at another save point (Heckran Cave, 0x4E on 0x031) with the 3a sidecar."""

    source_fmt = other(fmt)
    heckran = {0x204A: 3, 0x2050: 2} if source_fmt == "ds-raw" else {}
    source = _eot(
        source_fmt,
        SOURCE_SLOT,
        0x4E,
        _MEDINA | {0x1A3: 0x02, 0x1AE: 0x16, 0x19A: 0x40},
        granted=_CREW,
        at=(22, 37),
        map_id=0x031,
        patch=heckran,
    )
    plan, template = _return_3a(fmt, source)
    world = ["primary map 0x031 is not a world map (0x1F0..0x1FF)", "event 0x1CF is 0x80, not 0"]
    if source_fmt == "ds-raw":
        world += ["DS 0x204A is 3, not 5", "DS 0x2129 is 128, not 0 or 1"]
    return (
        plan,
        template,
        [
            _PLAYER_GUARD,
            "source fails the world-save test: " + "; ".join(world),
            "outside the story-crossing windows: source counter 0x4E on map 0x031",
            _w5a(f"0x47 {_SPEKKIO}", "0x00 (none)"),
            # Since 2e every bit the leg set is a window story bit, the source is off the save
            # point, so L1 reads its map, and W13 pins Crono's grant at 0x4E, which the kept
            # tech unit does not hold.
            _W5,
            "planned output counter 0x4E on map 0x031 is not a pair of the 3b window",
            _MAGIC + "planned output 0x1E0&41 is 0x00 at counter 0x4E, not 0x41",
        ],
    )


def _n2_3a(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Leg A's source standing on (24,23)."""

    plan, template = _return_3a(fmt, _after(other(fmt), SOURCE_SLOT, at=(24, 23)))
    return (
        plan,
        template,
        [
            "source fails the save-point test: primary 0x1D0 (24,23) is not the End of Time "
            "save point 0x1D0 (24,22)"
        ],
    )


def _n3_3a(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Robo's bit at the grant ({Crono, Lucca, Robo}, 0x4D) with 0x0E2&01, Marle's techs
    moved as in the prototype; the roster is unchanged."""

    source_fmt = other(fmt)
    count_at, mask_at, tp_at, _ = _member_offsets(source_fmt, 1)
    source = _after(
        source_fmt,
        SOURCE_SLOT,
        {0x1E0: 0x4D, 0x0E2: 0x01},
        patch={count_at: 2, mask_at: 0xC0, tp_at: 0},
    )
    plan, template = _return_3a(fmt, source)
    return (
        plan,
        template,
        [
            _PLAYER_GUARD,
            _w5a("0x4D (Crono, Lucca, Robo)", "0x00 (none)"),
            _UNSUPPORTED_3B + "story events 0x0E2",
            _UNSUPPORTED_3B + ROBO_BAN,
            "0x1E0&7F value 0x4D was never observed natively",
            _KEEPS,
            _W14_OUTPUT,
            _g1("{Crono, Lucca, Robo}"),
            _G2 + "Marle",
        ],
    )


def _n4_3a(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """A won Spekkio fight: 0x0E1 = 06."""

    plan, template = _return_3a(fmt, _after(other(fmt), SOURCE_SLOT, {0x0E1: 0x06}))
    return (
        plan,
        template,
        [
            _UNSUPPORTED_3B + "story events 0x0E1",
            "0x0E1 bits 0x04 have no entry",
            _UNSUPPORTED_3B + FIGHT_BAN,
        ],
    )


def _n5_3a(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Magic without the counter: the grant's techs and 0x1E0 at 0x4C."""

    source = _eot(other(fmt), SOURCE_SLOT, 0x4C, {0x0E1: 0x00}, granted=_CREW)
    plan, template = _return_3a(fmt, source)
    return (
        plan,
        template,
        [
            _PLAYER_GUARD,
            _MAGIC + "source 0x1E0&7F is 0x47 at counter 0x4C, not 0x00",
            _w5a(f"0x47 {_SPEKKIO}", "0x00 (none)"),
            _W5,
        ],
    )


def _n6_3a(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """The counter without magic, as the magic-access probe's P3."""

    source = _eot(other(fmt), SOURCE_SLOT, 0x4D, {0x0E1: 0x02})
    plan, template = _return_3a(fmt, source)
    return (
        plan,
        template,
        [
            _MAGIC + "source 0x1E0&41 is 0x00 at counter 0x4D, not 0x41",
            _W14_OUTPUT,
            _g1("none"),
        ],
    )


def _n7_3a(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Marle's bit missing ({Crono, Lucca}, 0x45) with her count 3."""

    plan, template = _return_3a(fmt, _after(other(fmt), SOURCE_SLOT, {0x1E0: 0x45}))
    return (
        plan,
        template,
        [
            _PLAYER_GUARD,
            _w5a("0x45 (Crono, Lucca)", "0x00 (none)"),
            "0x1E0&7F value 0x45 was never observed natively",
            _KEEPS,
            _W14_OUTPUT,
            _g1("{Crono, Lucca}"),
            _G2 + "Marle",
        ],
    )


def _n8_3a(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """A cross-lineage anchor: a 0x4D save onto a 0x4C template."""

    template = _before(fmt, TEMPLATE_SLOT)
    return (
        _plan(_after(other(fmt), SOURCE_SLOT), template),
        template,
        [
            _PLAYER_GUARD,
            _w5a(f"0x47 {_SPEKKIO}", "0x00 (none)"),
            "not a first-hop pair: events differ outside history entries: 0x000, 0x0E1, 0x1E0",
        ],
    )


def _n9_3a(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Leg A's return with the stage 1a profile, which keeps the world-save test."""

    plan, template = _return_3a(fmt, _after(other(fmt), SOURCE_SLOT), profile=_HISTORY[fmt])
    world = ["primary map 0x1D0 is not a world map (0x1F0..0x1FF)", "event 0x1CF is 0x80, not 0"]
    ds_world = [*world, "DS 0x204A is 2, not 5", "DS 0x2129 is 128, not 0 or 1"]
    source_world, template_world = (ds_world, world) if fmt == "snes-raw" else (world, ds_world)
    return (
        plan,
        template,
        [
            _PLAYER_GUARD,
            "source fails the world-save test: " + "; ".join(source_world),
            "template fails the world-save test: " + "; ".join(template_world),
            "outside stage 1a: counter, story events 0x000, 0x0E1, 0x1E0",
        ],
    )


def _n10_3a(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Leg A's return onto its origin after one more save there (an opaque byte moved)."""

    origin = _before(fmt, TEMPLATE_SLOT)
    forked = _eot(fmt, TEMPLATE_SLOT, 0x4C, patch={0x5E0: 0x01})
    baseline = story_baseline(origin, _before(other(fmt), SOURCE_SLOT), _CROSSING_ID)
    return (
        _plan(_after(other(fmt), SOURCE_SLOT), forked, baseline),
        forked,
        ["template differs from the recorded origin (fork)"],
    )


def _n11_3a(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Play past the grant: the leg reached Medina and world-saved at 0x4E, onto a 0x4C origin.
    Since 2e the hop is in one window, and the leave ban LK is its only reason."""

    source_fmt = other(fmt)
    world = {0x204A: 5, 0x2050: 0, 0x2129: 0x00} if source_fmt == "ds-raw" else {}
    source = _eot(
        source_fmt,
        SOURCE_SLOT,
        0x4E,
        {0x199: 0x80, 0x19C: 0x20, 0x1A2: 0x01, 0x1CF: 0x00},
        granted=_CREW,
        at=(85, 57),
        map_id=0x1F0,
        patch=world,
    )
    plan, template = _return_3a(fmt, source)
    return plan, template, [_UNSUPPORTED_3B + LEAVE_BAN]


def _n13_3a(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """A DS template without the End of Time bit (0x2138 = 06) as an anchor target."""

    template = _eot("ds-raw", TEMPLATE_SLOT, 0x4C, patch={0x2138: 0x06})
    return (
        _plan(_before("snes-raw", SOURCE_SLOT), template),
        template,
        ["template DS-only script block differs from the 3b window value at 0x2138"],
    )


def _n14_3a(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """A Robo talk after the grant: a 4D -> 4D return with 0x0E2&01."""

    plan, template = _return_3a(
        fmt,
        _after(other(fmt), SOURCE_SLOT, {0x0E2: 0x01}),
        ancestor=_after(other(fmt), SOURCE_SLOT),
        template=_after(fmt, TEMPLATE_SLOT),
    )
    return (
        plan,
        template,
        [_UNSUPPORTED_3B + "story events 0x0E2", _UNSUPPORTED_3B + ROBO_BAN],
    )


def _n15_3a(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """A DS template whose 0x2050 is not the save point's."""

    template = _eot("ds-raw", TEMPLATE_SLOT, 0x4C, patch={0x2050: 2})
    return (
        _plan(_before("snes-raw", SOURCE_SLOT), template),
        template,
        ["template fails the save-point test: DS 0x2050 is 2, not 0"],
    )


def _n16_3a(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """A battle after the anchor: Leg A's source with Crono's total TP +10."""

    total_at = _member_offsets(other(fmt), 0)[3]
    plan, template = _return_3a(fmt, _after(other(fmt), SOURCE_SLOT, patch={total_at: 10}))
    return (
        plan,
        template,
        [
            _PLAYER_GUARD,
            _w5a(f"0x47 {_SPEKKIO}", "0x00 (none)"),
            _KEEPS,
            _W14_OUTPUT,
            _G2 + "Crono",
        ],
    )


_CONTROLS_3A: dict[str, Callable[[StoryFormat], tuple[ConversionPlan, Save, list[str]]]] = {
    "N1": _n1_3a,
    "N2": _n2_3a,
    "N3": _n3_3a,
    "N4": _n4_3a,
    "N5": _n5_3a,
    "N6": _n6_3a,
    "N7": _n7_3a,
    "N8": _n8_3a,
    "N9": _n9_3a,
    "N10": _n10_3a,
    "N11": _n11_3a,
    "N13": _n13_3a,
    "N14": _n14_3a,
    "N15": _n15_3a,
    "N16": _n16_3a,
}


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("control", sorted(_CONTROLS_3A))
def test_3a_controls_reject_with_their_full_reason_set(fmt: StoryFormat, control: str) -> None:
    plan, template, expected = _CONTROLS_3A[control](fmt)

    _assert_reasons(plan, template, *expected)


def _chain_3a() -> tuple[SnesToDsExecution, DsToSnesExecution, Save]:
    """Anchor SNES -> DS at 0x4C (the saves facing different ways), play the grant on the DS
    output, return DS -> SNES with a bound sidecar entry for Crono's name: the anchor, the
    return and the SNES origin."""

    snes_origin = _before("snes-raw", SOURCE_SLOT)
    anchor = SnesToDsDirection().execute_conversion(
        source_bytes=snes_origin.raw,
        source_slot=SOURCE_SLOT,
        target_bytes=_eot("ds-raw", TEMPLATE_SLOT, 0x4C, facing=2).raw,
        target_slot=TEMPLATE_SLOT,
        profile=get_target_profile("chrono_trigger.ds.story_crossing_experimental"),
        policy=compatible_policy(),
        output_wrapper="raw",
        input_wrapper_hint="ds-raw",
    )
    assert anchor.output_bytes is not None and anchor.export_story is not None
    played = bytearray(anchor.output_bytes)
    base = slot_base("ds-raw", TEMPLATE_SLOT)
    for offset, value in (
        _tech_patch("ds-raw", _CREW) | {0x228: 0x4D, 0x228 + 0x0E1: 0x02, 0x228 + 0x1E0: 0x47}
    ).items():
        played[base + offset] = value

    back = DsToSnesDirection().execute_conversion(
        source_bytes=Save(bytes(played), "ds-raw", TEMPLATE_SLOT).raw,
        source_slot=TEMPLATE_SLOT,
        target_bytes=snes_origin.raw,
        target_slot=SOURCE_SLOT,
        profile=get_write_target_profile("chrono_trigger.snes.story_crossing_experimental"),
        policy=compatible_policy(),
        sidecar_story=anchor.export_story,
        sidecar_entries=(
            SidecarCapture("canonical.names.characters.Crono", "Crono", "Hero", "test"),
        ),
    )
    return anchor, back, snes_origin


def test_direction_chain_reports_stage_2e_for_the_grant_and_the_save_point_test() -> None:
    """Both reports name stage 2e (3a before the merge), apply the save-point test to the
    field saves, judge the join as the planner does (A1') and validate against the published
    schema; the return moves the grant and writes no location."""

    anchor, back, snes_origin = _chain_3a()

    for report in (anchor.report.story, back.report.story):
        story = cast(StoryReportPayload, report)
        assert story["stage"] == "3b"
        assert story["world_save"]["source"]["passed"] and story["world_save"]["template"]["passed"]
        assert _story_schema_errors(story) == []
    assert cast(StoryReportPayload, anchor.report.story)["join"]["verdict"] == "story_equivalent"
    story = cast(StoryReportPayload, back.report.story)
    assert story["delta"]["verdict"] == "admissible"
    writes = story["writes"]
    assert isinstance(writes, list)
    assert [write["index"] for write in writes] == ["0x000", "0x0E1"]
    assert back.output_bytes is not None
    returned = snes.extract_slots(back.output_bytes)[SOURCE_SLOT].data
    record = extract_story_record(returned, "snes-raw")
    assert (record.events[0x000], record.events[0x1E0]) == (0x4D, 0x47)
    assert record.locations == extract_story_record(snes_origin.slot, "snes-raw").locations
    assert returned[snes.TECH_COUNTS_OFFSET : snes.TECH_COUNTS_OFFSET + 3] == bytes((3, 3, 3))


def test_a_3a_return_restores_sidecar_entries_beside_the_re_emitted_techs() -> None:
    """Sidecar restoration runs after the story planner: it restores the name and leaves the
    override's tech writes as they are."""

    _, back, _ = _chain_3a()

    assert [item.status for item in back.plan.sidecar_restorations] == ["restored"]
    techs = _tech_writes(back.plan)
    assert techs["canonical.techs.magic_access_mask"] == 0x47
    assert [techs[f"canonical.techs.counts[{m}]"] for m in range(3)] == [3, 3, 3]
    assert back.output_bytes is not None
    reader = snes.SnesSaveAdapter()
    output_ir = reader.extract_ir(reader.parse(back.output_bytes), SOURCE_SLOT)
    assert output_ir.canonical["names"]["characters"]["Crono"] == "Crono"
    written = output_ir.canonical.get("techs")
    assert written is not None and written["magic_access_mask"] == 0x47


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("control", ["N2", "N4", "N10"])
def test_a_rejected_3a_return_reports_no_override_write(fmt: StoryFormat, control: str) -> None:
    """The grant checks pass but another check rejects: the rejected plan is the ordinary
    one, with the template's techs kept for magic access and no tech-unit write."""

    plan, _, _ = _CONTROLS_3A[control](fmt)

    assert _tech_writes(plan) == {}
    (feature,) = [f for f in plan.preserved_target_features if f.field == "canonical.techs"]
    assert isinstance(feature, TechPreservedFeature) and feature.code == "magic_access"


# Local data (docs/research/story-stage3-plan.md, section 4 and the DS probe result): skipped
# when the native saves are absent.

_REPO = Path(__file__).resolve().parents[4]
_LOCAL_DATA = Path(os.environ.get("SAVECONV_LOCAL_DATA", _REPO / "local-data"))
_PROBE = "runtime-probe/story-stage3-probe-20261002"
_CAMPAIGN = "runtime-probe/campaign-denadoro-20260930"
_EOT_NATIVE = {
    "s10": f"{_CAMPAIGN}/snes-agent/s10/frozen/end-of-time-magic.srm",
    "s12": f"{_CAMPAIGN}/snes-agent/s12/frozen/end-of-time-spekkio.srm",
    "d13": f"{_CAMPAIGN}/ds-agent/d13/frozen/eot-magic.sav",
    "B7p2": "runtime-probe/story-crossing-2b-20261002/snes-B7p2/frozen/eot-exchange.srm",
    "D-4C'": f"{_PROBE}/ds-P0a/frozen/d4c-prime.sav",
    "D-4D'": f"{_PROBE}/ds-P0b/frozen/d4d-prime.sav",
}


def _local(name: str) -> bytes:
    path = _LOCAL_DATA / _EOT_NATIVE[name]
    if not path.exists():
        pytest.skip(f"local data absent: {path}")
    return path.read_bytes()


def _first_slot(raw: bytes) -> tuple[bytes, StoryFormat]:
    if len(raw) == snes.FILE_SIZE:
        return snes.extract_slots(raw)[0].data, "snes-raw"
    return ds.extract_slots(raw)[0].data, "ds-raw"


@pytest.mark.parametrize("name", sorted(_EOT_NATIVE))
def test_native_end_of_time_saves_pass_the_save_point_test(name: str) -> None:
    slot, fmt = _first_slot(_local(name))
    record = extract_story_record(slot, fmt)

    assert window_of(record) is WINDOW_3B
    assert save_point_problems(record, END_OF_TIME) == ()
    assert hop_failures((("save", record, slot),)) == []


def test_n0_the_native_unaligned_pair_rejects_as_an_anchor() -> None:
    """Control N0: s12 onto d13 differs in route bits no player can undo at the End of Time."""

    source, target = _local("s12"), _local("d13")
    execution = SnesToDsDirection().execute_conversion(
        source_bytes=source,
        source_slot=0,
        target_bytes=target,
        target_slot=0,
        profile=get_target_profile("chrono_trigger.ds.story_crossing_experimental"),
        policy=compatible_policy(),
        output_wrapper="raw",
        input_wrapper_hint="ds-raw",
        dry_run=True,
    )

    assert sorted(story_error(execution.plan).split("; ")) == sorted(
        [
            "not a first-hop pair: events differ outside history entries: 0x058, 0x0A4",
            "template holds pickups the source lacks: 0x011&01, 0x011&02, 0x011&04, 0x013&08, "
            "0x013&10",
            "source and template differ at pickup or flag bits 0x011&07, 0x013&18",
            "if this save returns from the other platform, supply its story sidecar",
        ]
    )


# Bookkeeping a re-save alone changes (checksum, save count, play time and its mirror) and
# the DS music-request history 0x20B6, which the probe saw set by the grant and a 3a output
# keeps from the template.
_PROBE_UNWRITTEN = frozenset((0x0000, 0x0001, 0x0D48, 0x0D4C, 0x21E8, 0x20B6))


def test_the_3a_writes_on_d4c_prime_reproduce_d4d_prime() -> None:
    """The DS probe P0: anchor D-4C' onto B7p2 (its route bits aligned with D-4C', the plan's
    synthetic SNES leg), write the grant D-4D' recorded into the SNES output, and return it
    onto D-4C'. D-4C' with the return's 3a writes (story events, tech unit and DS registry)
    equals D-4D' outside bookkeeping and 0x20B6."""

    d4c, d4d = _local("D-4C'"), _local("D-4D'")
    template = bytearray(_local("B7p2"))
    c_slot, d_slot = ds.extract_slots(d4c)[0].data, ds.extract_slots(d4d)[0].data
    for index in (0x010, 0x011, 0x013, 0x058):
        template[0x603 + index] = c_slot[0x228 + index]
    template_raw = snes.write_snes_checksums(bytes(template))
    anchor = DsToSnesDirection().execute_conversion(
        source_bytes=d4c,
        source_slot=0,
        target_bytes=template_raw,
        target_slot=0,
        profile=get_write_target_profile("chrono_trigger.snes.story_crossing_experimental"),
        policy=compatible_policy(),
    )
    assert anchor.output_bytes is not None and anchor.export_story is not None
    played = bytearray(anchor.output_bytes)
    for index in (0x000, 0x0E1, 0x1E0):
        played[0x603 + index] = d_slot[0x228 + index]
    for member in range(7):
        s_count, s_mask, s_tp, _ = _member_offsets("snes-raw", member)
        d_count, d_mask, d_tp, _ = _member_offsets("ds-raw", member)
        played[s_count], played[s_mask] = d_slot[d_count], d_slot[d_mask]
        played[s_tp : s_tp + 2] = d_slot[d_tp : d_tp + 2]

    back = SnesToDsDirection().execute_conversion(
        source_bytes=snes.write_snes_checksums(bytes(played)),
        source_slot=0,
        target_bytes=d4c,
        target_slot=0,
        profile=get_target_profile("chrono_trigger.ds.story_crossing_experimental"),
        policy=compatible_policy(),
        output_wrapper="raw",
        input_wrapper_hint="ds-raw",
        sidecar_story=anchor.export_story,
    )

    unit = tuple(
        write
        for write in back.plan.writes
        if write.planner in ("story_history", "story_crossing")
        or write.field.startswith("canonical.techs")
        or write.field.endswith(("total_tp", "next_tech_tp"))
    )
    assert {write.field for write in unit if write.planner == "story_history"} == {
        "canonical.progress.story_state.events[0x000]",
        "canonical.progress.story_state.events[0x0E1]",
    }
    written = ds.extract_slots(DsSlotWriter().apply_plan(d4c, replace(back.plan, writes=unit)))
    assert _differing(written[0].data, d_slot) <= _PROBE_UNWRITTEN
    # The whole output adds only the ordinary bag's order, which the round trip through the
    # SNES bag re-sorts; its entries are D-4D''s.
    assert back.output_bytes is not None
    output = ds.extract_slots(back.output_bytes)[0].data
    differing = _differing(output, d_slot)
    assert 0x20B6 in differing
    assert differing - _PROBE_UNWRITTEN <= set(_DS_BAG)
    assert _bag(output, "ds-raw") == _bag(d_slot, "ds-raw")


_DS_BAG = range(0x6FC, 0xC68)
_SNES_BAG = range(0x000, 0x200)
_SNES_NAMES = range(snes.NAME_AREA_OFFSET, snes.NAME_AREA_OFFSET + 8 * snes.NAME_ENTRY_SIZE)
# What a re-save alone changes on SNES: save count, saved RNG 0x5AD and play time.
_SNES_BOOKKEEPING = frozenset(
    (snes.SAVE_COUNT_OFFSET, 0x5AD, *range(snes.TIME_OFFSET, snes.TIME_OFFSET + snes.TIME_SIZE))
)


def _differing(left: bytes, right: bytes) -> set[int]:
    return {offset for offset, (a, b) in enumerate(zip(left, right, strict=True)) if a != b}


def _bag(slot: bytes, fmt: StoryFormat) -> list[bytes]:
    """The ordinary bag as a sorted list of entries: DS 4-byte entries, SNES (ID, count)."""

    if fmt == "ds-raw":
        return sorted(
            slot[at : at + 4]
            for at in range(_DS_BAG.start, _DS_BAG.stop, 4)
            if any(slot[at : at + 3])
        )
    return sorted(
        bytes((slot[index], slot[0x100 + index])) for index in range(0x100) if slot[index]
    )


def _snes_all_slots(raw: bytes, events: dict[int, int]) -> bytes:
    """``raw`` with ``events`` set in slot 1 and slot 1 copied to all three slots."""

    out = bytearray(raw)
    for index, value in events.items():
        out[0x603 + index] = value
    for copy in (1, 2):
        out[copy * snes.SLOT_SIZE : (copy + 1) * snes.SLOT_SIZE] = out[: snes.SLOT_SIZE]
    return snes.write_snes_checksums(bytes(out))


def _copy_grant(
    target: bytearray, target_fmt: StoryFormat, grant: bytes, grant_fmt: StoryFormat
) -> None:
    """Copy the Spekkio unit (counter, 0x0E1, 0x1E0, counts, single masks, next-tech TP) of
    the slot ``grant`` into the slot bytes ``target``."""

    for index in (0x000, 0x0E1, 0x1E0):
        target[EVENTS_OFFSET[target_fmt] + index] = grant[EVENTS_OFFSET[grant_fmt] + index]
    for member in range(7):
        t_count, t_mask, t_tp, _ = _member_offsets(target_fmt, member)
        g_count, g_mask, g_tp, _ = _member_offsets(grant_fmt, member)
        target[t_count], target[t_mask] = grant[g_count], grant[g_mask]
        target[t_tp : t_tp + 2] = grant[g_tp : g_tp + 2]


def test_a_3a_return_reproduces_the_native_snes_grant_s10_to_s12() -> None:
    """The SNES side on the campaign's native same-lineage grant s10 -> s12 (one save point,
    one tile). As in the prototype, s10 and s12 take d13's route bits, and the DS leg is d13
    with s10's unit; the DS play writes s12's grant. The return onto s10 equals s12 outside
    SNES bookkeeping, the bag's order and the names' padding, which the ordinary round trip
    re-encodes; the counter, Spekkio's flag, magic access and every tech byte are s12's."""

    d13 = ds.extract_slots(_local("d13"))[0].data
    route = {index: d13[0x228 + index] for index in (0x011, 0x013, 0x058, 0x0A4)}
    template, native = (_snes_all_slots(_local(name), route) for name in ("s10", "s12"))
    s10, s12 = (snes.extract_slots(raw)[0].data for raw in (template, native))
    ds_template = bytearray(_local("d13"))
    slot_bytes = bytearray(d13)
    _copy_grant(slot_bytes, "ds-raw", s10, "snes-raw")
    ds_template[ds.ds_abs(0, 0) : ds.ds_abs(0, 0) + ds.SLOT_SIZE] = slot_bytes
    anchor = SnesToDsDirection().execute_conversion(
        source_bytes=template,
        source_slot=0,
        target_bytes=ds.write_ds_slot_checksum(bytes(ds_template), 0),
        target_slot=0,
        profile=get_target_profile("chrono_trigger.ds.story_crossing_experimental"),
        policy=compatible_policy(),
        output_wrapper="raw",
        input_wrapper_hint="ds-raw",
    )
    assert anchor.output_bytes is not None and anchor.export_story is not None
    played = bytearray(anchor.output_bytes)
    slot_bytes = bytearray(ds.extract_slots(anchor.output_bytes)[0].data)
    _copy_grant(slot_bytes, "ds-raw", s12, "snes-raw")
    played[ds.ds_abs(0, 0) : ds.ds_abs(0, 0) + ds.SLOT_SIZE] = slot_bytes

    back = DsToSnesDirection().execute_conversion(
        source_bytes=ds.write_ds_slot_checksum(bytes(played), 0),
        source_slot=0,
        target_bytes=template,
        target_slot=0,
        profile=get_write_target_profile("chrono_trigger.snes.story_crossing_experimental"),
        policy=compatible_policy(),
        sidecar_story=anchor.export_story,
    )

    assert back.output_bytes is not None
    output = snes.extract_slots(back.output_bytes)[0].data
    differing = _differing(output, s12) - _SNES_BOOKKEEPING
    assert differing <= {*_SNES_BAG, *_SNES_NAMES}
    assert _bag(output, "snes-raw") == _bag(s12, "snes-raw")
    reader = snes.SnesSaveAdapter()
    names = [
        reader.extract_ir(reader.parse(raw), 0).canonical["names"]
        for raw in (back.output_bytes, native)
    ]
    assert names[0] == names[1]


# Stage 2e (docs/research/story-stage2e-plan.md): the End of Time save point and the Medina
# world saves in one window, with the new hop from the save point to the world map.

_MEDINA_TILE = (85, 57)
# The secondary and tertiary of a Medina world save: the Medina Portal map.
_PORTAL = (0x024, 11, 12, 0)
_ARRIVAL_BITS = {0x199: 0x80, 0x19C: 0x20, 0x1A2: 0x01}
_LATCH_FIELD = "canonical.progress.story_state.events[0x1CF]"
_L2 = "planned output fails the world-save test: "


def _medina(
    fmt: StoryFormat,
    slot: int,
    events: dict[int, int] | None = None,
    *,
    counter: int = 0x4E,
    at: tuple[int, int] = _MEDINA_TILE,
    map_id: int = 0x1F0,
    patch: dict[int, int] | None = None,
) -> Save:
    """A world save of the End of Time lineage after the leg left for Medina: the 0x4D save's
    state with the counter, the Medina arrival bits and a clear latch, on the 1000 A.D. map
    with a world save's DS mode bytes and copies and the window value 0x2138 = 07."""

    world = {0x2138: 0x07} if fmt == "ds-raw" else {}
    return _window(
        fmt,
        slot,
        _EOT_EVENTS | {0x0E1: 0x02, 0x1E0: 0x47, 0x1CF: 0x00} | _ARRIVAL_BITS | (events or {}),
        counter=counter,
        at=at,
        last=_PORTAL,
        keys=_EOT_KEYS,
        map_id=map_id,
        patch={**world, **_tech_patch(fmt, _CREW), **(patch or {})},
    )


def _return_2e(
    fmt: StoryFormat,
    source: Save,
    *,
    ancestor: Save | None = None,
    template: Save | None = None,
    profile: CapabilityProfile | None = None,
) -> tuple[ConversionPlan, Save]:
    """Return ``source`` into ``fmt`` onto a 0x4D End of Time origin whose hop is a 0x4D
    End of Time ancestor."""

    return _return(
        fmt,
        source,
        ancestor=ancestor or _after(other(fmt), SOURCE_SLOT),
        template=template or _after(fmt, TEMPLATE_SLOT),
        profile=profile,
    )


def _copy_writes(x: int, y: int) -> list[tuple[str, int, object]]:
    return [
        ("canonical.progress.ds_world.entrance_x8", 0x2052, x * 8),
        ("canonical.progress.ds_world.entrance_y8", 0x2054, y * 8),
    ]


def _leave_writes(fmt: StoryFormat) -> list[tuple[str, int, object]]:
    """The field -> world writes besides the location: the latch and the DS world modes."""

    writes: list[tuple[str, int, object]] = [(_LATCH_FIELD, EVENTS_OFFSET[fmt] + 0x1CF, 0)]
    if fmt == "ds-raw":
        writes += [
            ("canonical.progress.ds_world.mode[0x204A]", 0x204A, 5),
            ("canonical.progress.ds_world.mode[0x2050]", 0x2050, 0),
            ("canonical.progress.ds_world.mode[0x2129]", 0x2129, 0),
        ]
    return writes


def _records(*saves: Save) -> tuple[StoryRecord, ...]:
    return tuple(extract_story_record(save.slot, save.fmt) for save in saves)


@pytest.mark.parametrize("fmt", FORMATS)
def test_2e_record_kinds_follow_the_primary_map(fmt: StoryFormat) -> None:
    """Test 1: 4C and 4D records on 0x1D0 stand on the End of Time save point; 2e world
    records and 2b records stand on none; an End of Time save at 0x4E forms no pair, so it
    takes the world-save test."""

    saves = {
        "4C": _before(fmt, SOURCE_SLOT),
        "4D": _after(fmt, SOURCE_SLOT),
        "4E": _medina(fmt, SOURCE_SLOT),
        "51": _window_2c(fmt, SOURCE_SLOT),
        "2b": _window(fmt, SOURCE_SLOT),
        "End of Time at 4E": _eot(fmt, SOURCE_SLOT, 0x4E, _ARRIVAL_BITS, granted=_CREW),
    }
    records = dict(zip(saves, _records(*saves.values()), strict=True))

    assert {name: window_of(record) for name, record in records.items()} == {
        "4C": WINDOW_3B,
        "4D": WINDOW_3B,
        "4E": WINDOW_3B,
        "51": WINDOW_3B,
        "2b": WINDOW_3B,
        "End of Time at 4E": None,
    }
    assert [name for name, record in records.items() if save_point_of(record)] == ["4C", "4D"]
    assert save_point_of(records["4D"]) is END_OF_TIME


_LEGS_2E: dict[int, tuple[dict[int, int], tuple[int, int]]] = {
    0x4E: ({}, _MEDINA_TILE),
    # Leg G: Medina, the cave and Heckran in one hop.
    0x51: (_CAVE | {0x1F0: 0x01}, (44, 50)),
}


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("end", sorted(_LEGS_2E))
def test_2e_field_to_world_return_writes_the_events_latch_location_and_ds_modes(
    fmt: StoryFormat, end: int
) -> None:
    """Test 2 (prototype PA and PB): a 4D -> 4E (or 51) return writes exactly the changed
    story bits, the source's tuples, the latch 0x1CF = 00 and, on DS, the world copies and
    the mode bytes 5/0/00; nothing else in the slot changes, and the output passes the
    world-save test."""

    played, (x, y) = _LEGS_2E[end]
    source = _medina(other(fmt), SOURCE_SLOT, played, counter=end, at=(x, y))

    plan, template = _return_2e(fmt, source)

    events = {0x000: end, **_ARRIVAL_BITS, **played}
    expected = [
        *_event_writes(fmt, events),
        *_location_writes(fmt, (0x1F0, x, y, 0), _PORTAL),
        *_leave_writes(fmt),
        *(_copy_writes(x, y) if fmt == "ds-raw" else []),
    ]
    assert _story_writes(plan) == sorted(expected, key=lambda item: item[1])
    assert plan.losses == ()
    (warning,) = [w for w in plan.warnings if "story crossing" in w]
    assert "stage 3b" in warning and "0x1CF" in warning
    output = extract_story_record(_output_slot(write_checked(plan, template), fmt), fmt)
    assert world_save_problems(output) == ()
    assert output.locations == extract_story_record(source.slot, source.fmt).locations
    expected_events = bytearray(template.slot[EVENTS_OFFSET[fmt] : EVENTS_OFFSET[fmt] + 512])
    for index, value in {**events, 0x1CF: 0x00}.items():
        expected_events[index] = value
    assert output.events == bytes(expected_events)


@pytest.mark.parametrize("fmt", FORMATS)
def test_2e_a_return_between_medina_saves_writes_no_event_latch_or_mode(fmt: StoryFormat) -> None:
    """Prototype KA and KB: the field -> world output returned onto its source is a world ->
    world hop with an empty story delta; only the tuples (and DS copies) are rewritten,
    unchanged."""

    plan, template = _return_2e(
        fmt,
        _medina(other(fmt), SOURCE_SLOT),
        ancestor=_medina(other(fmt), SOURCE_SLOT),
        template=_medina(fmt, TEMPLATE_SLOT),
    )

    expected = _location_writes(fmt, (0x1F0, *_MEDINA_TILE, 0), _PORTAL)
    expected += _copy_writes(*_MEDINA_TILE) if fmt == "ds-raw" else []
    assert _story_writes(plan) == sorted(expected, key=lambda item: item[1])
    write_checked(plan, template)


_LATER_BITS: dict[str, tuple[int, int]] = {
    "Truce Canyon pillar": (0x0A6, 0x01),
    "Jerky chain": (0x0A9, 0x1E),
    "Gold Helm": (0x19A, 0x01),
    "Zenan Bridge battles": (0x19A, 0x06),
    "Melchior's hut": (0x19A, 0x40),
    "Heckran Cave entered": (0x1A3, 0x02),
    "cave ambush": (0x1AE, 0x01),
    "vortex": (0x1F0, 0x01),
}


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("start", [0x4C, 0x4D])
@pytest.mark.parametrize("bit", sorted(_LATER_BITS))
def test_an_end_of_time_return_may_not_carry_a_later_story_bit(
    fmt: StoryFormat, start: int, bit: str
) -> None:
    """Review fix: on the save point every bit the window carries from Medina on is pinned
    clear, so a 4C/4D -> 4D return whose source holds one rejects (W11 on the source and the
    planned output), as the 3a window refused it before the merge."""

    index, value = _LATER_BITS[bit]
    ancestor = _eot(other(fmt), SOURCE_SLOT, start, granted=_CREW if start == 0x4D else ())
    template = _eot(fmt, TEMPLATE_SLOT, start, granted=_CREW if start == 0x4D else ())

    plan, _ = _return_2e(
        fmt, _after(other(fmt), SOURCE_SLOT, {index: value}), ancestor=ancestor, template=template
    )

    mask = next(pin.mask for pin in WINDOW_3B.pinned[0x4D] if pin.event == index)
    shown = f"0x{index:03X}&{mask:02X} is 0x{value:02X} at counter 0x4D, not 0x00"
    _assert_reasons(
        plan, template, _DISAGREE + "source " + shown, _DISAGREE + "planned output " + shown
    )


def test_every_story_bit_of_the_world_saves_is_pinned_clear_on_the_save_point() -> None:
    """Every story mask of the End of Time to Zombor band except the counter and the grant
    (pinned per counter by W14) has a clear pin at 0x4C and 0x4D, so no later bit can ride a
    save-point return."""

    for counter in (0x4C, 0x4D):
        pinned = {pin.event: pin.mask for pin in WINDOW_3B.pinned[counter] if pin.values == (0x00,)}
        for index, mask in WINDOW_3B.story_masks.high.items():
            if index not in (0x000, 0x0E1, 0x1E0):
                assert pinned.get(index, 0) & mask == mask, hex(index)


def test_only_the_field_to_world_latch_change_is_location_owned() -> None:
    """The delta skips 0x1CF only on the field -> world shape and only for 80 -> 00."""

    field, world = _records(_after("ds-raw", SOURCE_SLOT), _medina("ds-raw", SOURCE_SLOT))
    events = bytearray(field.events)
    events[0x1CF] = 0x00
    unlatched = replace(field, events=bytes(events))

    assert location_owned_events(field, world) == frozenset({0x1CF})
    assert location_owned_events(world, world) == frozenset()
    assert location_owned_events(field, field) == frozenset()
    assert location_owned_events(unlatched, world) == frozenset()


def test_w3_exempts_0x2129_on_save_point_records_only() -> None:
    """W3 pins 0x2129 = 00 on 2e world records; a save-point record holds 80 there, which
    its save-point test judges."""

    field = _after("ds-raw", SOURCE_SLOT)
    world = _medina("ds-raw", SOURCE_SLOT, patch={0x2129: 0x80})
    (field_record, world_record) = _records(field, world)

    assert hop_failures((("source", field_record, field.slot),)) == []
    assert hop_failures((("source", world_record, world.slot),)) == [
        "source DS-only script block differs from the 3b window value at 0x2129"
    ]


def _accepted_2e(fmt: StoryFormat) -> tuple[ConversionPlan, tuple[StoryRecord, ...], Save]:
    """The plan, (ancestor, source, template) records and template of a 4D -> 4E return."""

    ancestor, source = _after(other(fmt), SOURCE_SLOT), _medina(other(fmt), SOURCE_SLOT)
    plan, template = _return_2e(fmt, source, ancestor=ancestor)
    return plan, _records(ancestor, source, template), template


def _rewritten(plan: ConversionPlan, field: str, value: int | str | None) -> ConversionPlan:
    """``plan`` with the write to ``field`` dropped (``None``) or given ``value``."""

    writes = (
        write if write.field != field else replace(write, value_preview=value)
        for write in plan.writes
        if write.field != field or value is not None
    )
    return replace(plan, writes=tuple(writes))


@pytest.mark.parametrize("fmt", FORMATS)
def test_l2_checks_the_planned_writes_with_the_world_save_test(fmt: StoryFormat) -> None:
    """Test 4: L2 passes the plan's writes; without the latch write, or with a wrong DS mode
    or copy write, the planned output fails the world-save test. A story write without an
    integer value is a programming error."""

    plan, records, template = _accepted_2e(fmt)
    hop = cast(tuple[StoryRecord, StoryRecord, StoryRecord], records)

    assert leave_failures(plan, hop, template.slot) == []
    assert leave_failures(_rewritten(plan, _LATCH_FIELD, None), hop, template.slot) == [
        _L2 + "event 0x1CF is 0x80, not 0"
    ]
    if fmt == "ds-raw":
        mode = _rewritten(plan, "canonical.progress.ds_world.mode[0x204A]", 2)
        copy = _rewritten(plan, "canonical.progress.ds_world.entrance_x8", 0)
        assert leave_failures(mode, hop, template.slot) == [_L2 + "DS 0x204A is 2, not 5"]
        assert leave_failures(copy, hop, template.slot) == [_L2 + "DS 0x2052 is 0, not 680"]
    tile = _rewritten(plan, "canonical.progress.locations[1].x", 12)
    assert leave_failures(tile, hop, template.slot) == [
        "planned output location differs from the source's"
    ]
    with pytest.raises(ValueError, match=r"events\[0x1CF\] has no integer value"):
        leave_failures(_rewritten(plan, _LATCH_FIELD, "00"), hop, template.slot)


@pytest.mark.parametrize("fmt", FORMATS)
def test_l2_rejects_a_return_whose_crossing_plan_misses_the_latch(
    fmt: StoryFormat, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Control X9 (prototype L2-neg): with the latch write removed from the crossing plan,
    the planner rejects with L2 alone, in both directions."""

    crossing_plan = story_history.crossing_plan

    def without_latch(
        plan: ConversionPlan,
        source: StoryRecord,
        template: StoryRecord,
        key_entry: int | None,
        template_slot: bytes,
    ) -> ConversionPlan:
        crossed = crossing_plan(plan, source, template, key_entry, template_slot)
        return _rewritten(crossed, _LATCH_FIELD, None)

    monkeypatch.setattr(story_history, "crossing_plan", without_latch)

    plan, template = _return_2e(fmt, _medina(other(fmt), SOURCE_SLOT))

    _assert_reasons(plan, template, _L2 + "event 0x1CF is 0x80, not 0")


# The controls of the 2e gate (stage 2e plan, section 5), each with its full reason set.


def _x1(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Spekkio's grant and leaving the End of Time in one hop: a 4C ancestor and template
    with a Medina source (the played X1 is N11-src onto B7p2 with the A1 sidecar)."""

    plan, template = _return_2e(
        fmt,
        _medina(other(fmt), SOURCE_SLOT),
        ancestor=_before(other(fmt), SOURCE_SLOT),
        template=_before(fmt, TEMPLATE_SLOT),
    )
    return plan, template, [_UNSUPPORTED_3B + LEAVE_BAN]


def _x2(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """An End of Time save-point save after Medina (0x4E), with the 4D sidecar."""

    source_fmt = other(fmt)
    source = _eot(source_fmt, SOURCE_SLOT, 0x4E, _ARRIVAL_BITS, granted=_CREW)
    plan, template = _return_2e(fmt, source)
    world = ["primary map 0x1D0 is not a world map (0x1F0..0x1FF)", "event 0x1CF is 0x80, not 0"]
    if source_fmt == "ds-raw":
        world += ["DS 0x204A is 2, not 5", "DS 0x2129 is 128, not 0 or 1"]
    return (
        plan,
        template,
        [
            "source fails the world-save test: " + "; ".join(world),
            "outside the story-crossing windows: source counter 0x4E on map 0x1D0",
            "planned output counter 0x4E on map 0x1D0 is not a pair of the 3b window",
            _UNSUPPORTED_3B + AFTER_MEDINA_BAN,
        ],
    )


def _x3(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Medina entered without the pillar: the source lacks 0x199&80."""

    plan, template = _return_2e(fmt, _medina(other(fmt), SOURCE_SLOT, {0x199: 0x00}))
    return (
        plan,
        template,
        [
            _DISAGREE + "source 0x199&80 is 0x00 at counter 0x4E, not 0x80",
            _DOOR,
            _DISAGREE + "planned output 0x199&80 is 0x00 at counter 0x4E, not 0x80",
        ],
    )


def _x4(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """A DS End of Time template with 0x2050 = 2 (not the save point's), returned onto."""

    origin = _after("ds-raw", TEMPLATE_SLOT)
    template = _after("ds-raw", TEMPLATE_SLOT, patch={0x2050: 2})
    baseline = story_baseline(origin, _after("snes-raw", SOURCE_SLOT), _CROSSING_ID)
    return (
        _plan(_medina("snes-raw", SOURCE_SLOT), template, baseline),
        template,
        [
            "template fails the save-point test: DS 0x2050 is 2, not 0",
            "template differs from the recorded origin (fork)",
        ],
    )


def _x5(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """The field -> world return with the stage 1a profile, which keeps the world-save test
    and owns no location."""

    plan, template = _return_2e(fmt, _medina(other(fmt), SOURCE_SLOT), profile=_HISTORY[fmt])
    world = ["primary map 0x1D0 is not a world map (0x1F0..0x1FF)", "event 0x1CF is 0x80, not 0"]
    if fmt == "ds-raw":
        world += ["DS 0x204A is 2, not 5", "DS 0x2129 is 128, not 0 or 1"]
    return (
        plan,
        template,
        [
            "template fails the world-save test: " + "; ".join(world),
            "outside stage 1a: counter, primary map, story events 0x000, 0x199, 0x19C, 0x1A2, "
            "0x1CF",
            "0x1CF&80 is a scene byte and is never written",
        ],
    )


def _x6(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """A world save at 0x4D (the pillar not yet taken): no 2e pair, so the latch is a scene
    change."""

    source = _medina(other(fmt), SOURCE_SLOT, dict.fromkeys(_ARRIVAL_BITS, 0x00), counter=0x4D)
    plan, template = _return_2e(fmt, source)
    return (
        plan,
        template,
        [
            "outside the story-crossing windows: source counter 0x4D on map 0x1F0",
            _UNSUPPORTED_3B + "story events 0x1CF",
            "0x1CF&80 is a scene byte and is never written",
            "planned output counter 0x4D on map 0x1F0 is not a pair of the 3b window",
        ],
    )


def _x7(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """1000 A.D. reached through the Bangor Dome gate on the leg."""

    plan, template = _return_2e(fmt, _medina(other(fmt), SOURCE_SLOT, {0x0A6: 0x02}))
    return (
        plan,
        template,
        [_BANGOR_GATE, _UNSUPPORTED_3B + "story events 0x0A6", "0x0A6 bits 0x02 have no entry"],
    )


def _x8(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """The return onto its origin after one more save there (an opaque byte moved)."""

    origin = _after(fmt, TEMPLATE_SLOT)
    forked = _after(fmt, TEMPLATE_SLOT, patch={0x5E0: 0x01})
    baseline = story_baseline(origin, _after(other(fmt), SOURCE_SLOT), _CROSSING_ID)
    return (
        _plan(_medina(other(fmt), SOURCE_SLOT), forked, baseline),
        forked,
        ["template differs from the recorded origin (fork)"],
    )


def _x10(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Leaving the End of Time and reaching 600 A.D. (0x57) in one hop."""

    played = _CAVE | {0x1F0: 0x01, 0x0A6: 0x01, 0x0A9: 0x1E, 0x19A: 0x01}
    source = _medina(other(fmt), SOURCE_SLOT, played, counter=0x57, at=(31, 56), map_id=0x1F1)
    plan, template = _return_2e(fmt, source)
    return plan, template, [_UNSUPPORTED_3B + ERA_BAN]


def _x11(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Test 5 (prototype W-frog): a world -> world return whose source gained Frog's grant.
    With the tech plan the only writer of 0x1E0 in 2e, D3' no longer names it, but the hop
    still rejects."""

    source = _window_2c(other(fmt), SOURCE_SLOT, {0x1E0: 0x57}, counter=0x51)
    plan, template = _return_pre_cave(fmt, source)
    return (
        plan,
        template,
        [
            _PLAYER_GUARD,
            _w5a("0x57 (Crono, Marle, Lucca, Frog)"),
            "0x1E0&7F value 0x57 was never observed natively",
            _W5,
        ],
    )


_CONTROLS_2E: dict[str, Callable[[StoryFormat], tuple[ConversionPlan, Save, list[str]]]] = {
    "X1": _x1,
    "X2": _x2,
    "X3": _x3,
    "X4": _x4,
    "X5": _x5,
    "X6": _x6,
    "X7": _x7,
    "X8": _x8,
    "X10": _x10,
    "X11": _x11,
}


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("control", sorted(_CONTROLS_2E))
def test_2e_controls_reject_with_their_full_reason_set(fmt: StoryFormat, control: str) -> None:
    plan, template, expected = _CONTROLS_2E[control](fmt)

    _assert_reasons(plan, template, *expected)


def test_direction_chain_reports_stage_2e_and_a_location_owning_band_check() -> None:
    """Both reports name stage 2e and validate against the schema. The SNES -> DS field ->
    world return lists the latch and mode writes, and its band check compares the source with
    the output, not with the End of Time template it replaced: the continuation is no longer
    blocked (the stage 2e plan's report finding)."""

    ds_origin, snes_template = _after("ds-raw", SOURCE_SLOT), _after("snes-raw", TEMPLATE_SLOT)
    anchor = DsToSnesDirection().execute_conversion(
        source_bytes=ds_origin.raw,
        source_slot=SOURCE_SLOT,
        target_bytes=snes_template.raw,
        target_slot=TEMPLATE_SLOT,
        profile=get_write_target_profile("chrono_trigger.snes.story_crossing_experimental"),
        policy=compatible_policy(),
    )
    assert anchor.output_bytes is not None and anchor.export_story is not None
    played = bytearray(anchor.output_bytes)
    medina = _medina("snes-raw", TEMPLATE_SLOT)
    base = slot_base("snes-raw", TEMPLATE_SLOT)
    for offset in (*range(0x603, 0x603 + 512), *range(0x5F3, 0x602)):
        played[base + offset] = medina.slot[offset]

    back = SnesToDsDirection().execute_conversion(
        source_bytes=Save(bytes(played), "snes-raw", TEMPLATE_SLOT).raw,
        source_slot=TEMPLATE_SLOT,
        target_bytes=ds_origin.raw,
        target_slot=SOURCE_SLOT,
        profile=get_target_profile("chrono_trigger.ds.story_crossing_experimental"),
        policy=compatible_policy(),
        output_wrapper="raw",
        input_wrapper_hint="ds-raw",
        sidecar_story=anchor.export_story,
    )

    for report in (anchor.report.story, back.report.story):
        story = cast(StoryReportPayload, report)
        assert story["stage"] == "3b"
        assert _story_schema_errors(story) == []
    writes = cast(StoryReportPayload, back.report.story)["writes"]
    assert isinstance(writes, list)
    leave = {field for field, _, _ in _leave_writes("ds-raw")}
    assert leave <= {write["field"] for write in writes}
    report = back.report.to_dict()
    compatibility = cast(dict[str, object], report["template_compatibility"])
    assert compatibility["classification"] != "incompatible"
    reasons = cast(list[str], compatibility["reasons"])
    assert any("replacing the template band" in reason for reason in reasons)
    outcome = cast(dict[str, object], report["outcome_summary"])
    assert outcome["continuation_status"] == "risky"
    # The report's general-rule delta leaves the latch to the location writer, as the planner.
    delta = cast(StoryReportPayload, back.report.story)["delta"]
    assert delta["verdict"] == "admissible"
    assert "0x1CF" not in {change["index"] for change in delta["events"]}


@pytest.mark.parametrize("fmt", FORMATS)
def test_report_location_owned_follows_the_planner_and_ignores_an_unusable_ancestor(
    fmt: StoryFormat,
) -> None:
    source_fmt = other(fmt)
    source = _medina(source_fmt, SOURCE_SLOT)
    baseline = story_baseline(_after(fmt, TEMPLATE_SLOT), _after(source_fmt, SOURCE_SLOT))

    def owned(profile: CapabilityProfile, story: SidecarStory | None) -> frozenset[int]:
        return report_location_owned(
            profile, source_slot=source.slot, source_format=source_fmt, baseline=story
        )

    assert owned(_CROSSING[fmt], baseline) == frozenset({0x1CF})
    assert owned(_HISTORY[fmt], baseline) == frozenset()
    assert owned(_CROSSING[fmt], None) == frozenset()
    assert owned(_CROSSING[fmt], replace(baseline, ancestor={"events": bytes(512)})) == frozenset()


# Local data (stage 2e plan, section 3, test 9): skipped when the payloads are absent.

_STORY_CROSSING_MANIFESTS = sorted(
    path.name for path in (_REPO / "data").glob("story_crossing*_transport_cases.json")
)


@pytest.mark.parametrize("name", _STORY_CROSSING_MANIFESTS)
def test_recorded_story_crossing_cases_keep_their_outputs(name: str) -> None:
    """Every recorded 2a/2b, 2c, 2d and 3a transport case still writes its recorded output."""

    summary = check_manifest(_REPO / "data" / name, "transport", _LOCAL_DATA)
    if summary["status"] == "unavailable":
        pytest.skip(f"local data absent for {name}")

    assert summary["status"] == "pass", summary


_A3 = "runtime-probe/story-crossing-3a-20261003"
_PLAN_2E = "runtime-probe/story-stage2e-plan-20261003"
# The prototype's field -> world returns (data/story_stage2e_admission_evidence.json): PA, the
# played N11-src with the K1 sidecar onto a3-imm, and PB, whose output step 0 boots (S0-0).
_PROTOTYPE_2E: dict[str, tuple[str, str, str, str, str]] = {
    "PA": (
        "ds-to-snes",
        f"{_A3}/inputs/N11-src.sav",
        f"{_A3}/snes-A4a/frozen/a3-imm.srm",
        f"{_A3}/conversions/K1/K1-return.sav.saveconv.sidecar.json",
        "fbde176d7c2e69af6577ff8f27a3f5071c48afadf518add97837a734f3d6f6ae",
    ),
    "PB": (
        "snes-to-ds",
        f"{_PLAN_2E}/proto/syn/PB-src.srm",
        f"{_A3}/ds-B4a/frozen/b3-imm.sav",
        f"{_A3}/conversions/K3/K3-return.srm.saveconv.sidecar.json",
        "83d4befcc207edc558c68f87983958b7c3002a3f3f3ace39cb593e1b137de1f5",
    ),
}
_B2 = "runtime-probe/story-crossing-2b-20261002"
# The 3b prototype's arrive returns (data/story_stage3b_admission_evidence.json): QA, the played
# D-4C onto the A6 origin; QB, the played B7p2 onto the B6b origin, whose output step 0 booted
# on DS (data/story_stage3b_s0.json); PC, B7p2 with Factory chests 121-123 (S3).
_PROTOTYPE_3B: dict[str, tuple[str, str, str, str, str]] = {
    "QA": (
        "ds-to-snes",
        f"{_A3}/ds-R1d/frozen/d4c.sav",
        f"{_B2}/conversions/A6/source.srm",
        f"{_B2}/conversions/A6/A6-return.sav.saveconv.sidecar.json",
        "fbcd006ffdbfdcae3028ecdebf7a64e037d889da74ce30cbd5e918ebdf8448f1",
    ),
    "QB": (
        "snes-to-ds",
        f"{_B2}/snes-B7p2/frozen/eot-exchange.srm",
        f"{_B2}/conversions/B6b/source.sav",
        f"{_B2}/conversions/B6b/B6b-return.srm.saveconv.sidecar.json",
        "b7a8ec4f3871f22e593e10ffb0b40f36f541bba06db003dd8e9facc5300da0c2",
    ),
    "PC": (
        "snes-to-ds",
        "runtime-probe/story-stage3b-plan-20261003/proto/syn/PC-chests121-123.srm",
        f"{_B2}/conversions/B6b/source.sav",
        f"{_B2}/conversions/B6b/B6b-return.srm.saveconv.sidecar.json",
        "8a6b2d220fa6fd6d891d5eb82aa5c35b1c511c2db9155229a575106a737084ab",
    ),
}
_PROTOTYPE_RETURNS = {**_PROTOTYPE_2E, **_PROTOTYPE_3B}


@pytest.mark.parametrize("name", sorted(_PROTOTYPE_RETURNS))
def test_the_2e_and_3b_returns_reproduce_the_prototype_outputs(name: str, tmp_path: Path) -> None:
    direction, source, template, sidecar, expected = _PROTOTYPE_RETURNS[name]
    paths = [_LOCAL_DATA / path for path in (source, template, sidecar)]
    if not all(path.exists() for path in paths):
        pytest.skip(f"local data absent for {name}")
    snes_first = direction == "snes-to-ds"
    out = tmp_path / ("out.sav" if snes_first else "out.srm")
    flags = ("--snes", "--ds-template") if snes_first else ("--ds", "--snes-template")
    slots = ("--snes-slot", "--ds-slot") if snes_first else ("--ds-slot", "--snes-slot")
    profile = "ds" if snes_first else "snes"

    code = cli_main(
        [
            direction,
            flags[0],
            str(paths[0]),
            slots[0],
            "1",
            flags[1],
            str(paths[1]),
            slots[1],
            "1",
            "--target-profile",
            f"chrono_trigger.{profile}.story_crossing_experimental",
            "--sidecar-in",
            str(paths[2]),
            "--out",
            str(out),
        ]
    )

    assert code == 0
    assert hashlib.sha256(out.read_bytes()).hexdigest() == expected


# Stage 3b (docs/research/story-stage3b-plan.md): one window with story masks per band, and the
# arrive hop from a 2300 A.D. world save at 0x3C to the End of Time save point at 0x4C.

# Every native 0x4C save: Crono, Marle and Lucca active, then the reserve 82 81 03 (J9).
_EOT_ROSTER = bytes.fromhex("00 01 02 82 81 03 80 80 80")
# The world copies of every native DS End of Time save: the R-Series drop (54,24), times 8.
_EOT_COPIES = {0x2052: 0xB0, 0x2053: 0x01, 0x2054: 0xC0, 0x2055: 0x00}
_L2_ARRIVE = "planned output fails the save-point test: "
_ARRIVE_EVENTS = {0x000: 0x4C, 0x058: 0x05, 0x05C: 0x20, 0x0A8: 0x40, 0x150: 0x0C, 0x1D0: 0x03}


def _arrived(
    fmt: StoryFormat,
    events: dict[int, int] | None = None,
    *,
    slot: int = SOURCE_SLOT,
    counter: int = 0x4C,
    at: tuple[int, int] = _EOT_TILE,
    map_id: int = _EOT,
    roster: bytes = _EOT_ROSTER,
    patch: dict[int, int] | None = None,
) -> Save:
    """The source of an arrive hop played on ``fmt``: a save on the End of Time save point at
    0x4C after the Factory, with the recorded End of Time roster, joined F8, the 0x3C keys and,
    on DS, the save point's mode bytes, the R-Series drop's world copies and 0x2138 = 07."""

    field = {**_EOT_DS, **_EOT_COPIES} if fmt == "ds-raw" else {}
    return _window(
        fmt,
        slot,
        _EOT_EVENTS | (events or {}),
        counter=counter,
        at=at,
        last=_SPEKKIO_ROOM,
        keys=_BIKE_KEY_PLAYED,
        map_id=map_id,
        roster=roster,
        joined=0xF8,
        patch={**field, **(patch or {})},
    )


def _arrive(
    fmt: StoryFormat,
    source: Save | None = None,
    *,
    choice: int = 0x02,
    ancestor: Save | None = None,
    template: Save | None = None,
    profile: CapabilityProfile | None = None,
) -> tuple[ConversionPlan, Save]:
    """Return an End of Time save made on the other platform into ``fmt`` onto a 0x3C origin
    whose ``choice`` stayed behind in Proto Dome, with a 0x3C ancestor."""

    return _return(
        fmt,
        source or _arrived(other(fmt)),
        ancestor=ancestor or _joined(other(fmt), choice),
        template=template or _joined(fmt, choice, slot=TEMPLATE_SLOT),
        profile=profile,
    )


def _arrive_writes(fmt: StoryFormat, events: dict[int, int]) -> list[tuple[str, int, object]]:
    """The declared writes of an arrive return: ``events``, the latch, the source's tuples
    and roster and, on DS output, the recorded world copies, the save point's mode bytes and
    0x2138 = 07."""

    roster_offset = 0xD38 if fmt == "ds-raw" else 0x580
    writes = [
        *_event_writes(fmt, events),
        (_LATCH_FIELD, EVENTS_OFFSET[fmt] + 0x1CF, 0x80),
        *_location_writes(fmt, (_EOT, *_EOT_TILE, 0), _SPEKKIO_ROOM),
        *(
            (f"canonical.party.roster[{index}]", roster_offset + index, value)
            for index, value in enumerate(_EOT_ROSTER)
        ),
    ]
    if fmt == "ds-raw":
        writes += [
            *_copy_writes(54, 24),
            ("canonical.progress.ds_world.mode[0x204A]", 0x204A, 2),
            ("canonical.progress.ds_world.mode[0x2050]", 0x2050, 0),
            ("canonical.progress.ds_world.mode[0x2129]", 0x2129, 0x80),
            ("canonical.progress.ds_script_block[0x2138]", 0x2138, 0x07),
        ]
    return sorted(writes, key=lambda item: item[1])


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("choice", [0x01, 0x02])
def test_3b_arrive_writes_exactly_the_events_latch_location_roster_and_ds_field_bytes(
    fmt: StoryFormat, choice: int
) -> None:
    """Test 1 (QA, QB): the six event bytes, the latch, the source's tuples and roster and, on
    DS, the copies, modes and 0x2138; a whole-slot diff against the template shows nothing
    else, and the output passes the save-point test with the End of Time roster."""

    plan, template = _arrive(fmt, choice=choice)

    assert _story_writes(plan) == _arrive_writes(fmt, _ARRIVE_EVENTS)
    assert plan.losses == ()
    assert not any(issue.field == "canonical.party.active" for issue in plan.issues)
    features = {feature.field for feature in plan.preserved_target_features}
    assert "canonical.party.other_state" in features
    assert "canonical.party.active" not in features
    (warning,) = [w for w in plan.warnings if "story crossing" in w]
    assert "stage 3b" in warning and "End of Time roster" in warning
    output = extract_story_record(_output_slot(write_checked(plan, template), fmt), fmt)
    assert save_point_problems(output, END_OF_TIME) == ()
    assert (output.roster, output.joined, output.events[0x1CF]) == (_EOT_ROSTER, 0xF8, 0x80)


@pytest.mark.parametrize("fmt", FORMATS)
def test_3b_arrive_carries_the_factory_chests_s3(fmt: StoryFormat) -> None:
    """PC: chests 121-123 opened on the Factory route travel with the arrive hop (S3)."""

    plan, template = _arrive(fmt, _arrived(other(fmt), {0x010: 0x0E}))

    assert _story_writes(plan) == _arrive_writes(fmt, {**_ARRIVE_EVENTS, 0x010: 0x0E})
    write_checked(plan, template)


def _nominated(event: int, mask: int) -> str:
    return (
        f"{_UNSUPPORTED_3B}0x{event:03X}&{mask:02X} (nominated only). Convert a world save made "
        "before this change, or use a default profile"
    )


@pytest.mark.parametrize("fmt", FORMATS)
def test_s3_admits_the_factory_chests_on_the_arrive_hop_only(fmt: StoryFormat) -> None:
    """S3 is scoped to the arrive hop: the table keeps the Factory chests nominated, so stage
    1a, the 2300 A.D. band (where chest 121 or 147 is no native state before the Factory), the
    End of Time save point and the 2e hop refuse them; chests 124, 126 and 127, which no save
    holds, are refused on the arrive hop too."""

    history, template = _return(
        fmt, _window(other(fmt), SOURCE_SLOT, {0x010: 0x02}), profile=_HISTORY[fmt]
    )
    assert_rejected(history, template, "0x010&02 is nominated only; not admitted for writing")
    for event, mask in ((0x010, 0x02), (0x013, 0x08)):
        plan, template = _return(fmt, _played(other(fmt), {event: mask}))
        assert_rejected(plan, template, _nominated(event, mask))
    plan, template = _return_3a(fmt, _before(other(fmt), SOURCE_SLOT, {0x010: 0x10}))
    assert_rejected(plan, template, _nominated(0x010, 0x10))
    plan, template = _return_2e(fmt, _medina(other(fmt), SOURCE_SLOT, {0x010: 0x40}))
    assert_rejected(plan, template, _nominated(0x010, 0x40))
    plan, template = _arrive(fmt, _arrived(other(fmt), {0x010: 0x12}))
    _assert_reasons(
        plan, template, _UNSUPPORTED_3B + "story events 0x010", _nominated(0x010, 0x10)
    )


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_factory_chest_cleared_on_the_arrive_hop_rejects(fmt: StoryFormat) -> None:
    """D6 holds the arrive hop's chests set-only, like the table's admitted bitfields."""

    plan, template = _arrive(
        fmt,
        _arrived(other(fmt)),
        ancestor=_joined(other(fmt), 0x02, {0x010: 0x02}),
        template=_joined(fmt, 0x02, {0x010: 0x02}, slot=TEMPLATE_SLOT),
    )

    _assert_reasons(plan, template, "pickup or flag cleared: 0x010&02")


def test_3b_story_masks_are_kept_per_band() -> None:
    """D3' per band: a hop that ends in 2300 A.D. takes the 2300 A.D. masks, one that starts at
    the End of Time the later band's, and only a hop across the gap their union with the
    Factory and arrival bits, so a later hop cannot carry an Arris Dome toggle (Y19)."""

    masks = WINDOW_3B.story_masks
    union = masks.of_hop(0x3C, 0x4C)

    assert masks.of_hop(0x33, 0x3C) == masks.low
    assert masks.of_hop(0x4C, 0x5A) == masks.high
    assert 0x0A4 not in masks.of_hop(0x4E, 0x51)
    assert 0x058 not in masks.of_hop(0x37, 0x3C)
    assert {index: union[index] for index in (0x000, 0x058, 0x0A4, 0x0A8, 0x199, 0x1D0)} == {
        0x000: 0xFF,
        0x058: 0x05,
        0x0A4: 0x61,
        0x0A8: 0x40,
        0x199: 0x80,
        0x1D0: 0x03,
    }


def test_3b_pins_magic_access_off_at_every_counter_before_the_grant() -> None:
    """W13' in 3b: magic access is pinned off below 0x4D at every counter, pair or not, so a
    2300 A.D. record holding it names the disagreement (2b relied on W5 alone)."""

    record = extract_story_record(_played("ds-raw", {0x1E0: 0x47}).slot, "ds-raw")

    assert hop_failures((("source", record, None),)) == [
        _MAGIC + "source 0x1E0&7F is 0x47 at counter 0x37, not 0x00"
    ]
    assert WINDOW_3B.magic[0x35] == WINDOW_3B.magic[0x4C]


def test_3b_record_kinds_and_the_arrive_shape() -> None:
    """The arrive shape: a world ancestor and a source on the save point of the same window;
    only then is the latch's 00 -> 80 change owned by the location writer."""

    world, field = _records(_joined("ds-raw", 0x02), _arrived("ds-raw"))

    assert arrives_at_save_point(world, field)
    assert not arrives_at_save_point(field, field)
    assert not arrives_at_save_point(world, world)
    assert location_owned_events(world, field) == frozenset({0x1CF})
    assert is_arrive((world, field, world))
    assert not is_arrive((world, field, field))


# Exact party-loss stripping on the arrive hop (check X).


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_valid_arrive_strips_exactly_the_membership_loss(fmt: StoryFormat) -> None:
    source = _arrived(other(fmt))
    template = _joined(fmt, 0x02, slot=TEMPLATE_SLOT)
    ordinary = _ordinary(source, template, _CROSSING[fmt])
    baseline = story_baseline(template, _joined(other(fmt), 0x02), _CROSSING_ID)

    plan = _apply(ordinary, source, template, baseline, _CROSSING[fmt])

    assert ordinary.losses == (
        PlanLoss(
            field="canonical.party.active",
            class_="lossy",
            reason=MEMBERSHIP_REASON,
            source_value=["Crono", "Marle", "Lucca"],
            written_value=["Crono", "Robo", "Marle"],
        ),
    )
    assert plan.losses == ()
    twice = replace(ordinary, losses=ordinary.losses * 2)
    assert_rejected(_apply(twice, source, template, baseline, _CROSSING[fmt]), template, _PLAYER)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("damage", ["positions", "values", "gold"])
def test_a_differing_or_unrelated_loss_rejects_an_arrive(fmt: StoryFormat, damage: str) -> None:
    """Unknown target positions, a membership loss whose values are not the records', and a
    valid arrive plus a gold loss."""

    source = _arrived(other(fmt))
    template = _joined(fmt, 0x02, slot=TEMPLATE_SLOT)
    ordinary = _ordinary(source, template, _CROSSING[fmt])
    loss = _membership_loss(ordinary)
    losses = {
        "positions": (replace(loss, reason=UNKNOWN_POSITIONS_REASON),),
        "values": (replace(loss, written_value=["Crono", "Marle", "Lucca"]),),
        "gold": (
            loss,
            PlanLoss(field="canonical.resources.gold", class_="lossy", reason="clamped"),
        ),
    }[damage]
    baseline = story_baseline(template, _joined(other(fmt), 0x02), _CROSSING_ID)

    plan = _apply(replace(ordinary, losses=losses), source, template, baseline, _CROSSING[fmt])

    assert_rejected(plan, template, _PLAYER)


@pytest.mark.parametrize("fmt", FORMATS)
def test_an_unconfirmed_target_party_rejects_an_arrive(fmt: StoryFormat) -> None:
    template = _joined(fmt, 0x02, slot=TEMPLATE_SLOT)
    template.ir.confidence["canonical.party.active"] = "provisional"

    plan, _ = _arrive(fmt, template=template)

    assert_rejected(plan, template, _PLAYER)
    assert _membership_loss(plan).reason == UNCONFIRMED_TARGET_REASON


@pytest.mark.parametrize("damage", sorted(_SOURCE_PRESERVES))
def test_a_party_plan_that_preserved_the_target_otherwise_rejects_an_arrive(damage: str) -> None:
    """J7' for party.py (SNES -> DS), whose preserve paths carry no loss."""

    source = _arrived("snes-raw")
    party = source.ir.canonical["party"]
    if damage == "unconfirmed":
        source.ir.confidence["canonical.party.active"] = "provisional"
    elif damage == "four":
        party["active"] = [*party["active"], "Frog"]
    else:
        party["active"] = [*party["active"][:2], "Nobody"]

    plan, template = _arrive("ds-raw", source)

    assert_rejected(plan, template, f"party plan preserved the target: {_SOURCE_PRESERVES[damage]}")


def test_the_arrive_strip_needs_the_member_who_stayed_behind_in_for_robo() -> None:
    """Called directly: the loss goes only on an accepted arrive whose source has the
    template's members with the one who stayed behind (the template's choice) in for Robo."""

    template = _joined("ds-raw", 0x02, slot=TEMPLATE_SLOT)
    source = _arrived("snes-raw")
    ordinary = _ordinary(source, template, _CROSSING["ds-raw"])
    arrived, joined = _records(source, template)
    events = slice(EVENTS_OFFSET["ds-raw"], EVENTS_OFFSET["ds-raw"] + 512)
    marle = replace(joined, events=_joined("ds-raw", 0x01).slot[events])
    unchosen = replace(joined, events=_before_join("ds-raw", TEMPLATE_SLOT).slot[events])

    assert without_arrive_loss(ordinary, arrived, joined, arrive=True).losses == ()
    assert without_arrive_loss(ordinary, arrived, marle, arrive=True) is ordinary
    assert without_arrive_loss(ordinary, arrived, unchosen, arrive=True) is ordinary
    assert without_arrive_loss(ordinary, arrived, joined, arrive=False) is ordinary


def test_arrive_plan_refuses_a_party_write_or_missing_character_writes() -> None:
    """R1': the arrive's invariants raise, even under ``python -O``."""

    template = _joined("ds-raw", 0x02, slot=TEMPLATE_SLOT)
    source = _arrived("snes-raw")
    ordinary = _ordinary(source, template, _CROSSING["ds-raw"])
    arrived, joined = _records(source, template)
    party = PatchWrite("slot", "canonical.party.active[0]", 0xD38, 1, "u8", "party", 0)
    no_lucca = tuple(
        w for w in ordinary.writes if not w.field.startswith("canonical.characters.Lucca")
    )

    with pytest.raises(ValueError, match="End of Time roster needs a party plan that wrote"):
        arrive_plan(replace(ordinary, writes=(*ordinary.writes, party)), arrived, joined)
    with pytest.raises(ValueError, match="complete character writes"):
        arrive_plan(replace(ordinary, writes=no_lucca), arrived, joined)


# L2' on the arrive hop.


def _accepted_arrive(fmt: StoryFormat) -> tuple[ConversionPlan, tuple[StoryRecord, ...], Save]:
    """The plan, (ancestor, source, template) records and template of a 3C -> 4C return."""

    ancestor, source = _joined(other(fmt), 0x02), _arrived(other(fmt))
    plan, template = _arrive(fmt, source, ancestor=ancestor)
    return plan, _records(ancestor, source, template), template


@pytest.mark.parametrize("fmt", FORMATS)
def test_l2_prime_checks_the_planned_writes_with_the_save_point_test(fmt: StoryFormat) -> None:
    """Test 4: L2' passes the plan's writes; without the latch, the roster, a tile, the copies
    or 0x2138 write, the planned output fails."""

    plan, records, template = _accepted_arrive(fmt)
    hop = cast(tuple[StoryRecord, StoryRecord, StoryRecord], records)

    assert arrive_failures(plan, hop, template.slot) == []
    assert arrive_failures(_rewritten(plan, _LATCH_FIELD, None), hop, template.slot) == [
        _L2_ARRIVE + "event 0x1CF is 0x00, not 0x80"
    ]
    tile = _rewritten(plan, "canonical.progress.locations[1].x", 12)
    assert arrive_failures(tile, hop, template.slot) == [
        "planned output location differs from the source's"
    ]
    roster = _rewritten(plan, "canonical.party.roster[5]", 0x80)
    assert arrive_failures(roster, hop, template.slot) == [
        "planned output roster differs from the source's"
    ]
    assert arrive_failures(plan, (hop[0], hop[1], hop[1]), template.slot) == []
    if fmt == "ds-raw":
        copies = _rewritten(plan, "canonical.progress.ds_world.entrance_x8", 192)
        script = _rewritten(plan, "canonical.progress.ds_script_block[0x2138]", 0x06)
        assert arrive_failures(copies, hop, template.slot) == [
            "planned output DS world copies are not the End of Time's recorded entry (432, 192)"
        ]
        assert arrive_failures(script, hop, template.slot) == [
            "planned output DS 0x2138 is 0x06, not 0x07"
        ]


@pytest.mark.parametrize("fmt", FORMATS)
def test_l2_prime_rejects_an_arrive_whose_crossing_plan_misses_the_latch(
    fmt: StoryFormat, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Prototype L2'-neg: with the latch write removed from the crossing plan, the planner
    rejects with L2' alone, in both directions."""

    crossing_plan = story_history.crossing_plan

    def without_latch(
        plan: ConversionPlan,
        source: StoryRecord,
        template: StoryRecord,
        key_entry: int | None,
        template_slot: bytes,
    ) -> ConversionPlan:
        crossed = crossing_plan(plan, source, template, key_entry, template_slot)
        return _rewritten(crossed, _LATCH_FIELD, None)

    monkeypatch.setattr(story_history, "crossing_plan", without_latch)

    plan, template = _arrive(fmt)

    _assert_reasons(plan, template, _L2_ARRIVE + "event 0x1CF is 0x00, not 0x80")


# The controls of the 3b gate (stage 3b plan, sections 4 and 5), each with its full reason set.


_FACTORY_ENTERED = _UNSUPPORTED_3B + FACTORY_BAN
_DETOUR = _UNSUPPORTED_3B + FACTORY_DETOUR_BAN


def _field_problems(source_fmt: StoryFormat, map_id: int, ds: list[str]) -> str:
    """The world-save test of a field source on ``map_id``, with its DS problems."""

    problems = [
        f"primary map 0x{map_id:03X} is not a world map (0x1F0..0x1FF)",
        "event 0x1CF is 0x80, not 0",
    ]
    return "source fails the world-save test: " + "; ".join(
        problems + (ds if source_fmt == "ds-raw" else [])
    )


def _y1(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y1: a 2300 A.D. world save after entering the Factory (0x058&04)."""

    plan, template = _arrive(fmt, _joined(other(fmt), 0x02, {0x058: 0x04}))
    return plan, template, [_FACTORY_ENTERED, _UNSUPPORTED_3B + "story events 0x058"]


def _y2(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y2: a save on the Factory B1 save point (0x0E5 (32,22), counter 0x3C)."""

    source_fmt = other(fmt)
    b1 = {0x204A: 3, 0x2050: 2, 0x2129: 0x80, 0x2052: 0x98, 0x2053: 0x03, 0x2054: 0x20}
    source = _window(
        source_fmt,
        SOURCE_SLOT,
        _JOIN_EVENTS | {0x150: 0x0E, 0x058: 0x04, 0x1CF: 0x80},
        counter=0x3C,
        at=(32, 22),
        map_id=0x0E5,
        last=_PROTO_DOME,
        keys=_BIKE_KEY_PLAYED,
        roster=_JOIN_ROSTERS[0x02],
        joined=0xF8,
        patch=(b1 | {0x2055: 0x01}) if source_fmt == "ds-raw" else {},
    )
    plan, template = _arrive(fmt, source)
    ds_problems = [
        "DS 0x2052 is 920, not 256",
        "DS 0x2054 is 288, not 176",
        "DS 0x204A is 3, not 5",
        "DS 0x2129 is 128, not 0 or 1",
    ]
    return (
        plan,
        template,
        [
            _field_problems(source_fmt, 0x0E5, ds_problems),
            "outside the story-crossing windows: source counter 0x3C on map 0x0E5",
            _UNSUPPORTED_3B + "story events 0x058, 0x1CF",
            "0x1CF&80 is a scene byte and is never written",
            "planned output counter 0x3C on map 0x0E5 is not a pair of the 3b window",
            _FACTORY_ENTERED,
            _UNSUPPORTED_3B + FACTORY_SAVE_BAN,
        ],
    )


def _y3(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y3: an End of Time save before Spekkio's first talk (counter 0x49); no window pair, so
    the arrive strip does not apply and the roster change stays a scope failure."""

    source_fmt = other(fmt)
    plan, template = _arrive(fmt, _arrived(source_fmt, counter=0x49))
    ds_problems = [
        "DS 0x2052 is 432, not 192",
        "DS 0x2054 is 192, not 176",
        "DS 0x204A is 2, not 5",
        "DS 0x2129 is 128, not 0 or 1",
    ]
    return (
        plan,
        template,
        [
            _PLAYER_GUARD,
            _field_problems(source_fmt, 0x1D0, ds_problems),
            "outside the story-crossing windows: source counter 0x49 on map 0x1D0",
            _UNSUPPORTED_3B + "roster, story events 0x1CF",
            "0x000&FF value 0x49 was never observed natively",
            "0x1CF&80 is a scene byte and is never written",
            "planned output counter 0x49 on map 0x1D0 is not a pair of the 3b window",
            _UNSUPPORTED_3B + EARLY_END_OF_TIME_BAN,
        ],
    )


def _y4(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y4: a source after Spekkio's grant (0x4D) onto the 0x3C origin. The synthetic grant is
    exact, so the unit moves (O1) and the ban alone rejects."""

    source_fmt = other(fmt)
    source = _arrived(
        source_fmt, {0x0E1: 0x02, 0x1E0: 0x47}, counter=0x4D, patch=_tech_patch(source_fmt, _CREW)
    )
    plan, template = _arrive(fmt, source)
    return plan, template, [_UNSUPPORTED_3B + ARRIVAL_AND_GRANT_BAN]


def _y5(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y5: Robo active at the End of Time (00 01 03 82 81 02), recorded natively nowhere."""

    roster = "00 01 03 82 81 02 80 80 80"
    plan, template = _arrive(fmt, _arrived(other(fmt), roster=bytes.fromhex(roster)))
    layout = "roster is not a recorded End of Time layout for "
    return (
        plan,
        template,
        [
            f"{layout}{_PLATFORM[other(fmt)]}: source {roster.upper()}",
            f"{layout}{_PLATFORM[fmt]}: planned output {roster.upper()}",
        ],
    )


def _y6(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y6: an End of Time source onto a 0x37 origin (Robo's join and the arrival in one)."""

    plan, template = _arrive(
        fmt,
        ancestor=_before_join(other(fmt), SOURCE_SLOT),
        template=_before_join(fmt, TEMPLATE_SLOT),
    )
    return (
        plan,
        template,
        [
            _UNSUPPORTED_3B + "joined mask",
            _UNSUPPORTED_3B + JOIN_AND_ARRIVAL_BAN,
            _J1 + "planned output joined mask 0xE8 at counter 0x4C",
        ],
    )


def _y7(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y7: a 1000 A.D. world save at 0x4E onto the 0x3C origin. The synthetic grant is exact,
    so the unit moves (O1); the roster and the world crossing reject."""

    plan, template = _arrive(fmt, _medina(other(fmt), SOURCE_SLOT))
    return (
        plan,
        template,
        [
            _PLAYER_GUARD,
            _UNSUPPORTED_3B + "roster, joined mask",
            _UNSUPPORTED_3B + WORLD_CROSSING_BAN,
        ],
    )


def _y8(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y8: an End of Time source without Gaspar's first talk (0x0A8&40)."""

    plan, template = _arrive(fmt, _arrived(other(fmt), {0x0A8: 0x00}))
    shown = "0x0A8&40 is 0x00 at counter 0x4C, not 0x40"
    return plan, template, [_DISAGREE + "source " + shown, _DISAGREE + "planned output " + shown]


def _y10(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y10: chest 132 (Sewer Access, 0x011&10), not a Factory chest."""

    plan, template = _arrive(fmt, _arrived(other(fmt), {0x011: 0x10}))
    return (
        plan,
        template,
        [
            _UNSUPPORTED_3B + "story events 0x011",
            _UNSUPPORTED_3B + "0x011&10 (nominated only). Convert a world save made before this "
            "change, or use a default profile",
        ],
    )


def _y11a(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y11: a crane code (0x058&40)."""

    plan, template = _arrive(fmt, _arrived(other(fmt), {0x058: 0x45}))
    return (
        plan,
        template,
        [_UNSUPPORTED_3B + "story events 0x058", "0x058 bits 0x40 have no entry", _DETOUR],
    )


def _y11b(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y11: the Crane Room console (0x058&20)."""

    plan, template = _arrive(fmt, _arrived(other(fmt), {0x058: 0x25}))
    return plan, template, [_UNSUPPORTED_3B + "story events 0x058", _DETOUR]


def _y12(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y12: the arrive hop with the stage 1a profile."""

    plan, template = _arrive(fmt, profile=_HISTORY[fmt])
    ds_problems = [
        "DS 0x2052 is 432, not 192",
        "DS 0x2054 is 192, not 176",
        "DS 0x204A is 2, not 5",
        "DS 0x2129 is 128, not 0 or 1",
    ]
    return (
        plan,
        template,
        [
            _PLAYER_GUARD,
            _field_problems(other(fmt), 0x1D0, ds_problems),
            "outside stage 1a: counter, roster, primary map, story events 0x000, 0x058, 0x05C, "
            "0x0A8, 0x150, 0x1CF, 0x1D0",
            "0x1CF&80 is a scene byte and is never written",
        ],
    )


def _y13(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y13: a fork of the 0x3C origin (a byte changed since the origin was recorded)."""

    origin = _joined(fmt, 0x02, slot=TEMPLATE_SLOT)
    song = {0x20B6: 0x01} if fmt == "ds-raw" else {0x5AE: 0x3E}
    template = _joined(fmt, 0x02, slot=TEMPLATE_SLOT, patch=song)
    baseline = story_baseline(origin, _joined(other(fmt), 0x02), _CROSSING_ID)
    plan = _plan(_arrived(other(fmt)), template, baseline)
    return plan, template, ["template differs from the recorded origin (fork)"]


def _y14(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y14: an End of Time save as the template with the 0x3C sidecar."""

    origin = _joined(fmt, 0x02, slot=TEMPLATE_SLOT)
    template = _arrived(fmt, slot=TEMPLATE_SLOT)
    baseline = story_baseline(origin, _joined(other(fmt), 0x02), _CROSSING_ID)
    plan = _plan(_arrived(other(fmt)), template, baseline)
    return (
        plan,
        template,
        [
            "template differs from the recorded origin (fork)",
            "template and ancestor disagree at 0x000&70, 0x058&05, 0x05C&20, 0x0A8&40, "
            "0x150&02, 0x1D0&03",
            "template location differs from the ancestor",
        ],
    )


def _y15(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y15: the DS save holds the other band's 0x2138: 07 on the 0x3C template, or 06 on the
    End of Time source."""

    if fmt == "ds-raw":
        plan, template = _arrive(
            fmt, template=_joined(fmt, 0x02, slot=TEMPLATE_SLOT, patch={0x2138: 0x07})
        )
        label = "template"
    else:
        plan, template = _arrive(fmt, _arrived("ds-raw", patch={0x2138: 0x06}))
        label = "source"
    return (
        plan,
        template,
        [f"{label} DS-only script block differs from the 3b window value at 0x2138"],
    )


def _y16(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y16: the Proto Dome Power Tab (0x14A&01)."""

    plan, template = _arrive(fmt, _arrived(other(fmt), {0x14A: 0x01}))
    return (
        plan,
        template,
        [
            _UNSUPPORTED_3B + "story events 0x14A",
            "0x14A bits 0x01 have no entry",
            _UNSUPPORTED_3B + POWER_TAB_BAN,
        ],
    )


def _y17(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y17: an End of Time source that kept the Proto Dome choice (0x150&03 = 01)."""

    plan, template = _arrive(fmt, _arrived(other(fmt), {0x150: 0x0D}))
    shown = "0x150&0F is 0x0D at counter 0x4C, not 0x0C"
    return plan, template, [_DISAGREE + "source " + shown, _DISAGREE + "planned output " + shown]


def _y18(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y18: a Factory map-init toggle (0x058&08) on the End of Time source."""

    plan, template = _arrive(fmt, _arrived(other(fmt), {0x058: 0x0D}))
    shown = "0x058&18 is 0x08 at counter 0x4C, not 0x00"
    return (
        plan,
        template,
        [
            _DISAGREE + "source " + shown,
            _UNSUPPORTED_3B + "story events 0x058",
            "0x058&18 is a scene byte and is never written",
            _DISAGREE + "planned output " + shown,
        ],
    )


def _y19(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y19: a later-band return (0x51 -> 0x57) that toggled the Arris Dome console 0x0A4&20
    (41 -> 61) on a 2300 A.D. revisit; the plain union of the masks would carry it."""

    source = _window_2c(other(fmt), SOURCE_SLOT, {0x0A4: 0x61}, counter=0x57)
    plan, template = _return_2c(fmt, source, events={0x0A4: 0x41})
    return plan, template, [_UNSUPPORTED_3B + "story events 0x0A4"]


def _y20(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y20: a template whose Proto Dome choice (Marle, 0x150 = 0D) differs from the ancestor's
    (Lucca); it rejects before any strip."""

    template = _joined(fmt, 0x02, {0x150: 0x0D}, slot=TEMPLATE_SLOT)
    plan, _ = _arrive(fmt, template=template)
    return (
        plan,
        template,
        [
            _PLAYER_GUARD,
            f"{_J3}{_PLATFORM[fmt]} with Marle staying: template 00 03 01 02 81 80 80 80 80",
            "template and ancestor disagree at 0x150&02",
            _DISAGREE + "planned output 0x150&0F is 0x0D at counter 0x4C, not 0x0C",
        ],
    )


def _y20b(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """Y20b: as Y20, with the template roster also the Marle-stays layout (J5 instead of J3)."""

    template = _joined(fmt, 0x01, slot=TEMPLATE_SLOT)
    plan, _ = _arrive(fmt, template=template)
    return (
        plan,
        template,
        [
            _PLAYER_GUARD,
            "template and ancestor disagree at 0x150&02",
            _DISAGREE + "planned output 0x150&0F is 0x0D at counter 0x4C, not 0x0C",
            "template party differs from the ancestor",
        ],
    )


_CONTROLS_3B: dict[str, Callable[[StoryFormat], tuple[ConversionPlan, Save, list[str]]]] = {
    "Y1": _y1,
    "Y2": _y2,
    "Y3": _y3,
    "Y4": _y4,
    "Y5": _y5,
    "Y6": _y6,
    "Y7": _y7,
    "Y8": _y8,
    "Y10": _y10,
    "Y11a": _y11a,
    "Y11b": _y11b,
    "Y12": _y12,
    "Y13": _y13,
    "Y14": _y14,
    "Y15": _y15,
    "Y16": _y16,
    "Y17": _y17,
    "Y18": _y18,
    "Y19": _y19,
    "Y20": _y20,
    "Y20b": _y20b,
}


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("control", sorted(_CONTROLS_3B))
def test_3b_controls_reject_with_their_full_reason_set(fmt: StoryFormat, control: str) -> None:
    plan, template, expected = _CONTROLS_3B[control](fmt)

    _assert_reasons(plan, template, *expected)


def test_y21_a_ds_source_with_walk_out_copies_rejects_with_l2_prime() -> None:
    """Y21: a DS End of Time source whose world copies show a walk-out from the Proto Dome
    Portal (912,408) before the gate; the constant copies would be wrong on SNES output."""

    walked = {0x2052: 0x90, 0x2053: 0x03, 0x2054: 0x98, 0x2055: 0x01}
    plan, template = _arrive("snes-raw", _arrived("ds-raw", patch=walked))

    _assert_reasons(
        plan,
        template,
        "source DS world copies are not the End of Time's recorded entry (432, 192): the party "
        "left Proto Dome for the world map after 0x45 (a gate round trip before 0x4C)",
    )


# Native Tata boundary: a counter-only tail of stage 3b, without Denadoro pickups/gauntlet.

_TATA_LAST = (0x091, 8, 6, 2)
_TATA_TILE = (32, 43)


def _tata_save(
    fmt: StoryFormat,
    slot: int,
    counter: int,
    events: dict[int, int] | None = None,
    *,
    map_id: int = 0x1F1,
    patch: dict[int, int] | None = None,
    keys: dict[int, int] | None = None,
) -> Save:
    """A synthetic world save with the existing 5A pins and unchanged granted techs."""

    at, last = (_TATA_TILE, _TATA_LAST) if counter == 0x5D else (_STOPS_2C[0x5A][1:])
    return _window(
        fmt,
        slot,
        _BITS_2C[0x5A] | (events or {}),
        counter=counter,
        at=at,
        last=last,
        keys=_KEYS_2C if keys is None else keys,
        map_id=map_id,
        patch=({0x2138: 0x07} if fmt == "ds-raw" else {}) | _tech_patch(fmt, _CREW) | (patch or {}),
    )


def _tata_return(
    fmt: StoryFormat,
    source: Save | None = None,
    *,
    ancestor: Save | None = None,
    template: Save | None = None,
) -> tuple[ConversionPlan, Save]:
    return _return(
        fmt,
        source or _tata_save(other(fmt), SOURCE_SLOT, 0x5D),
        ancestor=ancestor or _tata_save(other(fmt), SOURCE_SLOT, 0x5A),
        template=template or _tata_save(fmt, TEMPLATE_SLOT, 0x5A),
    )


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("battle_scratch", [False, True])
@pytest.mark.parametrize("retained_history", [False, True])
def test_tata_tail_writes_only_counter_player_and_location_unit(
    fmt: StoryFormat, battle_scratch: bool, retained_history: bool
) -> None:
    scratch = {0x1EC: 1, 0x1EE: 0xC1, 0x14C: 0x10} if battle_scratch else {}
    retained = {0x002: 0x02, 0x00F: 0x80, 0x144: 0x04} if retained_history else {}
    source_fmt = other(fmt)
    timer_at = snes.TIME_OFFSET + 1 if source_fmt == "snes-raw" else ds.TIMER_OFFSET
    source = _tata_save(source_fmt, SOURCE_SLOT, 0x5D, retained | scratch, patch={timer_at: 12})
    plan, template = _tata_return(
        fmt, source,
        ancestor=_tata_save(source_fmt, SOURCE_SLOT, 0x5A, retained),
        template=_tata_save(fmt, TEMPLATE_SLOT, 0x5A, retained),
    )

    expected = _event_writes(fmt, {0x000: 0x5D}) + _location_writes(
        fmt, (0x1F1, *_TATA_TILE, 0), _TATA_LAST
    )
    if fmt == "ds-raw":
        expected += _copy_writes(*_TATA_TILE)
    assert _story_writes(plan) == sorted(expected, key=lambda item: item[1])
    ordinary = _ordinary(source, template, _CROSSING[fmt])
    assert [w for w in plan.writes if w.planner not in ("story_history", "story_crossing")] == list(
        ordinary.writes
    )
    assert plan.losses == ()
    assert any("story crossing, stage 3b" in warning for warning in plan.warnings)
    raw = write_checked(plan, template)
    output_slot = _output_slot(raw, fmt)
    assert (
        Save(raw, fmt, TEMPLATE_SLOT).ir.canonical["progress"]["timer"]
        == source.ir.canonical["progress"]["timer"]
    )
    output = extract_story_record(output_slot, fmt)
    source_record, template_record = _records(source, template)
    assert output.events == source_record.events
    assert output.locations == source_record.locations
    assert (output.keys, output.roster, output.joined) == (
        template_record.keys,
        template_record.roster,
        template_record.joined,
    )
    assert output.events[0x007] == output.events[0x074] == 0
    assert world_save_problems(output) == ()
    for index in scratch:
        assert output_slot[EVENTS_OFFSET[fmt] + index] == template.slot[EVENTS_OFFSET[fmt] + index]


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("source_counter", "template_counter"), [(0x5A, 0x5D), (0x5D, 0x5A), (0x5D, 0x5D)]
)
def test_tata_tail_requires_a_sidecar_even_for_an_unchanged_5d_anchor(
    fmt: StoryFormat, source_counter: int, template_counter: int
) -> None:
    template = _tata_save(fmt, TEMPLATE_SLOT, template_counter)
    plan = _plan(_tata_save(other(fmt), SOURCE_SLOT, source_counter), template)
    assert_rejected(plan, template)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    "counters",
    [
        (0x57, 0x5D, 0x57),
        (0x51, 0x5D, 0x51),
        (0x5D, 0x5D, 0x5D),
        (0x5D, 0x5A, 0x5D),
        (0x5A, 0x5D, 0x5D),
        (0x5A, 0x5B, 0x5A),
        (0x5A, 0x5C, 0x5A),
        (0x5A, 0x5E, 0x5A),
    ],
)
def test_tata_tail_rejects_earlier_skipped_reverse_unchanged_and_ahead_shapes(
    fmt: StoryFormat, counters: tuple[int, int, int]
) -> None:
    def make(save_fmt: StoryFormat, slot: int, counter: int) -> Save:
        if counter in (0x51, 0x57):
            return _window_2c(save_fmt, slot, counter=counter, patch=_tech_patch(save_fmt, _CREW))
        return _tata_save(save_fmt, slot, counter)

    ancestor, source = (make(other(fmt), SOURCE_SLOT, c) for c in counters[:2])
    template = make(fmt, TEMPLATE_SLOT, counters[2])
    plan, _ = _tata_return(fmt, source, ancestor=ancestor, template=template)
    assert_rejected(plan, template)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("role", ["ancestor", "source", "template"])
@pytest.mark.parametrize("map_id", [0x091, 0x1F0, 0x1F2])
def test_tata_tail_rejects_field_or_wrong_era_in_every_role(
    fmt: StoryFormat, role: str, map_id: int
) -> None:
    roles: tuple[tuple[str, StoryFormat, int, int], ...] = (
        ("ancestor", other(fmt), SOURCE_SLOT, 0x5A),
        ("source", other(fmt), SOURCE_SLOT, 0x5D),
        ("template", fmt, TEMPLATE_SLOT, 0x5A),
    )
    saves = {
        name: _tata_save(save_fmt, slot, counter, map_id=map_id if name == role else 0x1F1)
        for name, save_fmt, slot, counter in roles
    }
    plan, template = _tata_return(
        fmt, saves["source"], ancestor=saves["ancestor"], template=saves["template"]
    )
    assert_rejected(plan, template, f"{role} counter")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("role", ["ancestor", "source", "template"])
@pytest.mark.parametrize("event", [0x007, 0x074])
@pytest.mark.parametrize("value", [0x01, 0x04, 0x80])
def test_tata_tail_holds_entire_chest_and_gauntlet_bytes_zero_in_every_role(
    fmt: StoryFormat, role: str, event: int, value: int
) -> None:
    roles: tuple[tuple[str, StoryFormat, int, int], ...] = (
        ("ancestor", other(fmt), SOURCE_SLOT, 0x5A),
        ("source", other(fmt), SOURCE_SLOT, 0x5D),
        ("template", fmt, TEMPLATE_SLOT, 0x5A),
    )
    saves = {
        name: _tata_save(save_fmt, slot, counter, {event: value} if name == role else None)
        for name, save_fmt, slot, counter in roles
    }
    plan, template = _tata_return(
        fmt, saves["source"], ancestor=saves["ancestor"], template=saves["template"]
    )
    assert_rejected(plan, template, f"0x{event:03X}")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("event", [0x007, 0x074])
def test_tata_tail_rejects_nonzero_chest_or_gauntlet_shared_by_all_roles(
    fmt: StoryFormat, event: int
) -> None:
    events = {event: 0x80}
    plan, template = _tata_return(
        fmt,
        _tata_save(other(fmt), SOURCE_SLOT, 0x5D, events),
        ancestor=_tata_save(other(fmt), SOURCE_SLOT, 0x5A, events),
        template=_tata_save(fmt, TEMPLATE_SLOT, 0x5A, events),
    )
    assert_rejected(plan, template, f"0x{event:03X}")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("event", "value"), [(0x002, 0x02), (0x00F, 0x80), (0x144, 0x04), (0x0A4, 0x20)]
)
def test_tata_tail_rejects_extra_pickup_history_and_story_delta_even_if_admitted(
    fmt: StoryFormat, event: int, value: int
) -> None:
    source = _tata_save(other(fmt), SOURCE_SLOT, 0x5D, {event: value})
    plan, template = _tata_return(fmt, source)
    assert_rejected(plan, template, f"0x{event:03X}")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("damage", ["keys", "roster", "magic", "pin", "ds_bytes"])
def test_tata_tail_retains_existing_key_roster_magic_pin_and_ds_byte_guards(
    fmt: StoryFormat, damage: str
) -> None:
    source_fmt = other(fmt)
    events = {"magic": {0x1E0: 0x4F}, "pin": {0x0A6: 0x00}}.get(damage)
    patch = {ROSTER_OFFSET[source_fmt] + 2: 0x03} if damage == "roster" else {}
    source = _tata_save(
        source_fmt,
        SOURCE_SLOT,
        0x5D,
        events,
        patch=patch,
        keys={_BIKE_KEY: 1, _KEY: 1} if damage == "keys" else None,
    )
    template = _tata_save(fmt, TEMPLATE_SLOT, 0x5A)
    expected = {
        "keys": "key change not admitted",
        "roster": "roster",
        "magic": "magic access",
        "pin": "0x0A6",
        "ds_bytes": "DS-only script block",
    }[damage]
    if damage == "ds_bytes":
        if source_fmt == "ds-raw":
            source = _tata_save(source_fmt, SOURCE_SLOT, 0x5D, patch={0x2138: 0x06})
        else:
            template = _tata_save(fmt, TEMPLATE_SLOT, 0x5A, patch={0x2138: 0x06})
    plan, _ = _tata_return(fmt, source, template=template)
    assert_rejected(plan, template, expected)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("damage", ["timer", "character", "loss"])
def test_tata_tail_requires_complete_loss_free_player_writes(fmt: StoryFormat, damage: str) -> None:
    source = _tata_save(other(fmt), SOURCE_SLOT, 0x5D)
    template = _tata_save(fmt, TEMPLATE_SLOT, 0x5A)
    ordinary = _ordinary(source, template, _CROSSING[fmt])
    field = (
        "canonical.progress.timer" if damage == "timer" else "canonical.characters.Crono.current_hp"
    )
    broken = replace(ordinary, writes=tuple(w for w in ordinary.writes if w.field != field))
    if damage == "loss":
        broken = replace(
            ordinary,
            losses=(PlanLoss(field="canonical.resources.gold", class_="lossy", reason="clamped"),),
        )
    baseline = story_baseline(template, _tata_save(other(fmt), SOURCE_SLOT, 0x5A), _CROSSING_ID)
    plan = _apply(broken, source, template, baseline, _CROSSING[fmt])
    expected = "History transport requires complete character" if damage == "character" else _PLAYER
    assert_rejected(plan, template, expected)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("canonical.progress.story_state.events[0x000]", None),
        ("canonical.progress.story_state.events[0x000]", 0x5A),
        ("canonical.progress.locations[0].map_id", 0x091),
        ("canonical.progress.locations[1].x", 0),
        ("canonical.progress.locations[2].facing", 1),
    ],
)
def test_tata_output_guard_reads_written_counter_world_and_all_location_tuples(
    fmt: StoryFormat, field: str, value: int | None
) -> None:
    ancestor = _tata_save(other(fmt), SOURCE_SLOT, 0x5A)
    source = _tata_save(other(fmt), SOURCE_SLOT, 0x5D)
    plan, template = _tata_return(fmt, source, ancestor=ancestor)
    hop = cast(tuple[StoryRecord, StoryRecord, StoryRecord], _records(ancestor, source, template))
    assert tata_output_failures(plan, hop, template.slot) == []
    reasons = tata_output_failures(_rewritten(plan, field, value), hop, template.slot)
    assert reasons
    assert all("planned" in reason for reason in reasons)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("event", "value"), [(0x007, 0x80), (0x074, 0x80), (0x1CF, 0x80), (0x0A6, 0)]
)
def test_tata_output_guard_checks_written_chest_gauntlet_latch_and_story_pins(
    fmt: StoryFormat, event: int, value: int
) -> None:
    ancestor = _tata_save(other(fmt), SOURCE_SLOT, 0x5A)
    source = _tata_save(other(fmt), SOURCE_SLOT, 0x5D)
    plan, template = _tata_return(fmt, source, ancestor=ancestor)
    hop = cast(tuple[StoryRecord, StoryRecord, StoryRecord], _records(ancestor, source, template))
    (counter,) = [w for w in plan.writes if w.planner == "story_history"]
    corrupt = replace(
        counter,
        field=f"canonical.progress.story_state.events[0x{event:03X}]",
        offset=EVENTS_OFFSET[fmt] + event,
        value_preview=value,
    )
    reasons = tata_output_failures(
        replace(plan, writes=(*plan.writes, corrupt)), hop, template.slot
    )
    assert any(f"0x{event:03X}" in reason for reason in reasons)


def test_tata_output_guard_checks_the_actual_ds_world_copy() -> None:
    ancestor = _tata_save("snes-raw", SOURCE_SLOT, 0x5A)
    source = _tata_save("snes-raw", SOURCE_SLOT, 0x5D)
    plan, template = _tata_return("ds-raw", source, ancestor=ancestor)
    hop = cast(tuple[StoryRecord, StoryRecord, StoryRecord], _records(ancestor, source, template))
    reasons = tata_output_failures(
        _rewritten(plan, "canonical.progress.ds_world.entrance_x8", 0), hop, template.slot
    )
    assert any("DS 0x2052 is 0" in reason for reason in reasons)
    with pytest.raises(ValueError, match="has no integer value"):
        tata_output_failures(
            _rewritten(plan, "canonical.progress.story_state.events[0x000]", "5D"),
            hop,
            template.slot,
        )


@pytest.mark.parametrize("fmt", FORMATS)
def test_tata_return_rejects_a_crossing_plan_missing_a_location_write(
    fmt: StoryFormat, monkeypatch: pytest.MonkeyPatch
) -> None:
    crossing_plan = story_history.crossing_plan

    def incomplete(
        plan: ConversionPlan,
        source: StoryRecord,
        template: StoryRecord,
        key_entry: int | None,
        template_slot: bytes,
    ) -> ConversionPlan:
        crossed = crossing_plan(plan, source, template, key_entry, template_slot)
        return _rewritten(crossed, "canonical.progress.locations[1].map_id", None)

    monkeypatch.setattr(story_history, "crossing_plan", incomplete)
    plan, template = _tata_return(fmt)
    assert_rejected(plan, template, "planned Tata output location differs from the source's")
