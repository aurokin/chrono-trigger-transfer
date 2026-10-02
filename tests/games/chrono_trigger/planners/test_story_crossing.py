"""Synthetic tests for the story crossing: the 2300 A.D. window, labelled 2b (the Bike Key
boundary, docs/research/story-stage2-plan.md, and Robo's join,
docs/research/story-stage2b-plan.md), and the Medina-to-Zombor window, labelled 2d (2c,
docs/research/story-stage2c-plan.md, extended by docs/research/story-stage2d-plan.md)."""

from __future__ import annotations

import hashlib
import json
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

from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite, PlanIssue, PlanLoss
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
    get_write_target_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesToDsDirection,
    get_target_profile,
)
from saveconv.games.chrono_trigger.inventory_layout import KEY_ITEMS_OFFSET
from saveconv.games.chrono_trigger.planners.ds_to_snes import build_ds_to_snes_plan
from saveconv.games.chrono_trigger.planners.party_state import (
    MEMBERSHIP_REASON,
    UNCONFIRMED_TARGET_REASON,
    UNKNOWN_POSITIONS_REASON,
)
from saveconv.games.chrono_trigger.planners.profiled import build_profiled_plan
from saveconv.games.chrono_trigger.planners.story_crossing import (
    BANGOR_BAN,
    BIKE_KEY_AND_JOIN_BAN,
    CHEST_31_BAN,
    DECLINED_VORTEX_BAN,
    FACTORY_BAN,
    GOLD_HELM_BAN,
    INN_BAN,
    JOIN_LAYOUTS,
    MEDINA_DOOR_BAN,
    POWER_TAB_BAN,
    RACE_BAN,
    SWAP_BAN,
    WINDOW_2B,
    WINDOW_2D,
    ambush_ban,
    hop_failures,
    join_plan,
    key_failure,
    report_stage,
    return_failures,
    window_of,
    without_join_loss,
)
from saveconv.games.chrono_trigger.planners.story_history import (
    NO_SIDECAR_WARNING,
    apply_story_history,
)
from saveconv.games.chrono_trigger.story_report import StoryReportPayload
from saveconv.games.chrono_trigger.story_state import (
    EVENTS_OFFSET,
    LOCATION_OFFSETS,
    ROSTER_OFFSET,
    Location,
    StoryFormat,
    StoryRecord,
    extract_story_record,
)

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
    assert any("story crossing, stage 2b" in warning for warning in plan.warnings)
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
    assert any("story crossing, stage 2b" in warning for warning in plan.warnings)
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

    assert key_failure(plan, ancestor, source, template, b"", WINDOW_2B) is None
    assert key_failure(no_inventory, ancestor, source, template, b"", WINDOW_2B) == _NO_POSITION


def test_a_bike_key_needs_a_free_entry_in_a_full_ds_key_list() -> None:
    window = _window("ds-raw", TEMPLATE_SLOT)
    template = extract_story_record(window.slot, "ds-raw")
    ancestor = extract_story_record(_window("snes-raw", SOURCE_SLOT).slot, "snes-raw")
    source = extract_story_record(_played("snes-raw").slot, "snes-raw")
    full = bytearray(window.slot)
    for index in range(45):
        full[KEY_ITEMS_OFFSET + 4 * index + 2] |= 1
    plan = ConversionPlan(meta=_plan(_played("snes-raw"), window).meta)

    assert key_failure(plan, ancestor, source, template, window.slot, WINDOW_2B) is None
    assert key_failure(plan, ancestor, source, template, bytes(full), WINDOW_2B) == _NO_POSITION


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
        f"{label} DS-only script block differs from the 2b window value at 0x{offset:X}",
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
        ("roster", "not supported in the 2b window: roster"),
        ("event", "not supported in the 2b window: story events 0x0EC"),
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
    assert cast(StoryReportPayload, anchor.report.story)["stage"] == "2b"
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
    assert story["stage"] == "2b"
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
# Every save from Medina on (0x4E) holds the Medina bits 0x199&80, 0x19C&20 and 0x1A2&01 and
# Spekkio's grant (0x1E0 = 47, 0x0E1&02); after Heckran (0x51) also the cave entry 0x1A3&02
# and the vortex 0x1F0&01 (W11 and W13).
_MEDINA = {0x199: 0x80, 0x19C: 0x20, 0x1A2: 0x01, 0x1E0: 0x47, 0x0E1: 0x02}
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
    assert "stage 2d" in warning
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

    assert_rejected(
        plan,
        template,
        f"outside the story-crossing windows: {role} counter 0x{counter:02X} on map 0x{map_id:03X}",
    )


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
def test_a_hop_that_mixes_windows_rejects_with_exactly_the_cross_window_reason(
    fmt: StoryFormat,
) -> None:
    """Test 2, the pinned case: the source is the 2a ancestor moved to 0x51 on 0x1F0 with the
    2c DS-only value, and the template equals the ancestor; mixing windows is the only
    defect. All three saves hold the Medina, Heckran and magic state the 2d pins require,
    which no 2300 A.D. pin forbids."""

    keys = _BIKE_KEY_PLAYED
    ancestor = _window(other(fmt), SOURCE_SLOT, _HECKRAN, counter=0x37, keys=keys)
    moved = {0x2138: 0x07} if other(fmt) == "ds-raw" else {}
    source = _window(
        other(fmt), SOURCE_SLOT, _HECKRAN, counter=0x51, keys=keys, map_id=0x1F0, patch=moved
    )
    template = _window(fmt, TEMPLATE_SLOT, _HECKRAN, counter=0x37, keys=keys)

    plan, _ = _return(fmt, source, ancestor=ancestor, template=template)

    assert story_error(plan) == "crosses story-crossing windows: ancestor 2b, source 2d"
    assert_rejected(plan, template)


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
    assert_rejected(returned, template, "crosses story-crossing windows: ancestor 2d, source 2b")

    window_2a = _window(fmt, TEMPLATE_SLOT, counter=0x37, keys=_KEYS_2C)
    anchor = _plan(_window_2c(other(fmt), SOURCE_SLOT), window_2a)
    assert_rejected(anchor, window_2a, "crosses story-crossing windows: source 2d, template 2b")


# Window scope (D3'), W3 and W6 per window.


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(("index", "value"), [(0x0A6, 0x01), (0x0A9, 0x1E), (0x19A, 0x01)])
def test_a_2a_return_may_not_change_2c_story_bits(fmt: StoryFormat, index: int, value: int) -> None:
    plan, template = _return(fmt, _played(other(fmt), {index: value}))

    assert_rejected(plan, template, f"not supported in the 2b window: story events 0x{index:03X}")


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_2c_return_may_not_change_2a_story_bits(fmt: StoryFormat) -> None:
    """For example after an Arris Dome detour that turned the right console on."""

    plan, template = _return_2c(fmt, _window_2c(other(fmt), SOURCE_SLOT, {0x0A4: 0x40}))

    assert_rejected(plan, template, "not supported in the 2d window: story events 0x0A4")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("stage", ["2b", "2d"])
def test_ds_only_bytes_must_hold_their_window_value(fmt: StoryFormat, stage: str) -> None:
    """Test 4: 0x2138 is 06 in 2b and 07 in 2d, on the DS source or the DS template."""

    make: Callable[..., Save] = _window_2c if stage == "2d" else _window
    wrong = {0x2138: 0x06 if stage == "2d" else 0x07}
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
        f"{label} DS-only script block differs from the {stage} window value at 0x2138",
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
_HELM = f"not supported in the 2d window: {GOLD_HELM_BAN}"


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

    reasons = return_failures(_empty_plan(fmt), hop, template.slot, None, WINDOW_2D)

    assert _DISAGREE + "planned output 0x0A6&01 is 0x00 at counter 0x5A, not 0x01" in reasons


_L1 = "planned output counter 0x57 on map 0x1F0 is not a pair of the 2d window"


@pytest.mark.parametrize("fmt", FORMATS)
def test_l1_rejects_an_output_whose_counter_and_map_form_no_window_pair(fmt: StoryFormat) -> None:
    """Test 9: ancestor and source at 0x51 on 0x1F0, the template at 0x57. The output would
    be 0x57 on 0x1F0. Directly, L1 fires and only then; in the planner D2 and W8 join it."""

    hop, template = _hop_records(fmt, (0x51, 0x51, 0x57))
    empty = _empty_plan(fmt)
    assert _L1 in return_failures(empty, hop, template.slot, None, WINDOW_2D)
    unchanged = return_failures(empty, (*hop[:2], hop[0]), template.slot, None, WINDOW_2D)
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

    message = f"not supported in the 2d window: {expected}"
    assert_rejected(plan, template, message)
    assert story_error(plan).count(message) == 1
    assert "is nominated only" not in story_error(plan)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("crossing", "expected"),
    [
        (True, f"not supported in the 2b window: {CHEST_31_BAN}"),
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
        "not supported in the 2d window: 0x004&02 (nominated only)",
        f"not supported in the 2d window: {CHEST_31_BAN}",
    )


# The report stage names the hop's window.


@pytest.mark.parametrize(
    ("source_counter", "template_counter", "stage"),
    [(0x4E, 0x4E, "2d"), (0x57, 0x57, "2d"), (0x51, 0x37, "2d"), (0x37, 0x37, "2b")],
)
def test_crossing_reports_name_the_hop_window_and_match_the_schema(
    source_counter: int, template_counter: int, stage: str
) -> None:
    """A 2c anchor reports 2d, a 2300 A.D. anchor 2b; a hop that mixes windows, which the
    planner rejects, reports 2d."""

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

    assert cast(StoryReportPayload, story)["stage"] == stage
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
    assert stage(_CROSSING[fmt], template_2c, None) == "2d"
    assert stage(_CROSSING[fmt], template_2c, unusable) == "2d"
    assert stage(_CROSSING[fmt], _window(fmt, TEMPLATE_SLOT), two_a) == "2b"
    assert stage(_CROSSING[fmt], _window(fmt, TEMPLATE_SLOT), two_c) == "2d"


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
    assert "stage 2b" in warning and "Robo's join" in warning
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

    assert_rejected(plan, template, f"not supported in the 2b window: {BIKE_KEY_AND_JOIN_BAN}")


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
            f"not supported in the 2b window: {RACE_BAN}",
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
    assert_rejected(plan, template, "not supported in the 2b window: roster")
    assert (f"not supported in the 2b window: {SWAP_BAN}" in story_error(plan)) == (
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

    message = f"not supported in the 2b window: {expected}"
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
    assert story["stage"] == "2b"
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
_DOOR = f"not supported in the 2d window: {MEDINA_DOOR_BAN}"
_DECLINED = f"not supported in the 2d window: {DECLINED_VORTEX_BAN}"
_BANGOR_GATE = f"not supported in the 2d window: {BANGOR_BAN}"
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
def test_a_0x4e_world_save_on_the_1000_ad_map_anchors_in_the_2d_window(
    fmt: StoryFormat, cave: bool
) -> None:
    """Test 2: 0x4E on 0x1F0 resolves to 2d, before and after the cave."""

    events = None if cave else _PRE_CAVE
    template = _window_2c(fmt, TEMPLATE_SLOT, events, counter=0x4E)
    source = _window_2c(other(fmt), SOURCE_SLOT, events, counter=0x4E)

    plan = _plan(source, template)

    assert window_of(extract_story_record(source.slot, source.fmt)) is WINDOW_2D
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
    assert "stage 2d" in warning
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

    reasons = return_failures(_empty_plan(fmt), hop, template.slot, None, WINDOW_2D)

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

    message = f"not supported in the 2d window: {ban}"
    assert_rejected(plan, template, reason)
    assert story_error(plan).count(message) == (1 if crossing else 0)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("index", [0x0A4, 0x150])
def test_a_2d_return_may_not_change_2b_story_bits(fmt: StoryFormat, index: int) -> None:
    """Test 6: D3' holds the 2d window to its own story bits."""

    template = _window_2c(fmt, TEMPLATE_SLOT, counter=0x4E)

    plan, _ = _return_2c(
        fmt, _window_2c(other(fmt), SOURCE_SLOT, {index: 0x40}, counter=0x51), start=0x4E
    )

    assert_rejected(plan, template, f"not supported in the 2d window: story events 0x{index:03X}")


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
            "DS 0x2050 is 2, not 0",
            "DS 0x2129 is 128, not 0 or 1",
        ]
    return (
        plan,
        template,
        [
            "source fails the world-save test: " + "; ".join(world),
            "outside the story-crossing windows: source counter 0x4E on map 0x031",
            "not supported in the 2d window: story events 0x1CF",
            "0x1CF&80 is a scene byte and is never written",
            "planned output counter 0x4E on map 0x031 is not a pair of the 2d window",
        ],
    )


def _n2(fmt: StoryFormat) -> tuple[ConversionPlan, Save, list[str]]:
    """An ambush no native save holds."""

    plan, template = _return_pre_cave(fmt, _pre_cave(other(fmt), SOURCE_SLOT, {0x1AE: 0x08}))
    return (
        plan,
        template,
        [
            "not supported in the 2d window: story events 0x1AE",
            "0x1AE&08 value 0x08 was never observed natively",
            f"not supported in the 2d window: {ambush_ban(0x08)}",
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
    scope = "roster, story events 0x1E0, 0x1E2" if roster else "story events 0x1E0, 0x1E2"
    return (
        plan,
        template,
        [
            _PLAYER_GUARD,
            f"not supported in the 2d window: {scope}",
            "0x1E0 bits 0x08 have no entry",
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
            "not supported in the 2d window: story events 0x1E0",
            "0x1E0 bits 0x47 have no entry",
            _W5,
            _w5a("0x00 (none)"),
            _MAGIC + "planned output 0x1E0&41 is 0x00 at counter 0x4E, not 0x41",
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
                "not supported in the 2d window: story events 0x0A6",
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
            "not supported in the 2d window: story events 0x0A6, 0x199",
            "0x0A6 bits 0x02 have no entry",
            "0x199 bits 0x80 have no entry",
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
    the 2d window (review finding F1), so the join refuses it (A1), not the pickup check."""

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


def test_n8_a_2b_ancestor_with_a_2d_source_crosses_windows() -> None:
    """Control N8 (unit test only): a source played into the 2d window returned against a 2b
    ancestor and its 2b origin; the hop guards name the cross-window reason alone."""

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

    assert reasons == ["crosses story-crossing windows: ancestor 2b, source 2d"]


# Review finding F1: the hut and ambush entries belong to the 2d window, not to stage 1a.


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
