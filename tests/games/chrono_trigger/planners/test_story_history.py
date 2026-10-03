"""Synthetic tests for the stage-1a story-history planner (docs/research/story-stage1-plan.md)."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from story_saves import (
    FORMATS,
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

from saveconv.cli import main
from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_DS_SOURCE_INVENTORY,
    CHRONO_TRIGGER_DS_STORY_HISTORY_EXPERIMENTAL,
    CHRONO_TRIGGER_SNES_SOURCE_INVENTORY,
    CHRONO_TRIGGER_SNES_STORY_HISTORY_EXPERIMENTAL,
    CapabilityProfile,
)
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.core.sidecars.document import (
    SidecarStory,
    UnreadableSidecarStory,
    sidecar_path_for,
)
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.inventory_state import inspect_inventory
from saveconv.games.chrono_trigger.planners.ds_to_snes import build_ds_to_snes_plan
from saveconv.games.chrono_trigger.planners.profiled import build_profiled_plan
from saveconv.games.chrono_trigger.planners.story_history import (
    NO_SIDECAR_WARNING,
    apply_story_history,
)
from saveconv.games.chrono_trigger.story_state import EVENTS_OFFSET, StoryFormat

_SWAPPED = bytes.fromhex("00 01 02 84 81 80 80 80 80")
# Story-record changes a played source may carry; each one leaves the stage 1a scope.
_VARIANTS: dict[str, Callable[[StoryFormat, int], Save]] = {
    "counter": lambda fmt, slot: save(fmt, slot, {0x000: 0x27}),
    "roster": lambda fmt, slot: save(fmt, slot, roster=_SWAPPED),
    "joined": lambda fmt, slot: save(fmt, slot, joined=0xEC),
    "keys": lambda fmt, slot: save(fmt, slot, key_count=2),
    "primary_map": lambda fmt, slot: save(fmt, slot, map_id=0x1F2),
    "story_event": lambda fmt, slot: save(fmt, slot, {0x0A4: 0x61}),
}


def _story_profile(fmt: StoryFormat) -> CapabilityProfile:
    return (
        CHRONO_TRIGGER_DS_STORY_HISTORY_EXPERIMENTAL
        if fmt == "ds-raw"
        else CHRONO_TRIGGER_SNES_STORY_HISTORY_EXPERIMENTAL
    )


def _plain_profile(fmt: StoryFormat) -> CapabilityProfile:
    return (
        CHRONO_TRIGGER_DS_SOURCE_INVENTORY
        if fmt == "ds-raw"
        else CHRONO_TRIGGER_SNES_SOURCE_INVENTORY
    )


def _plan(
    source: Save,
    template: Save,
    baseline: SidecarStory | UnreadableSidecarStory | None = None,
    profile: CapabilityProfile | None = None,
) -> ConversionPlan:
    fmt = template.fmt
    profile = profile or _story_profile(fmt)
    build = build_profiled_plan if fmt == "ds-raw" else build_ds_to_snes_plan
    ordinary = build(
        source=source.ir,
        source_slot=SOURCE_SLOT,
        target=template.ir,
        target_slot=TEMPLATE_SLOT,
        profile=profile,
        policy=compatible_policy(),
    )
    return apply_story_history(
        ordinary,
        source_slot=source.slot,
        source_format=source.fmt,
        source_ir=source.ir,
        template_slot=template.slot,
        template_format=fmt,
        target=template.ir,
        baseline=baseline,
        profile=profile,
    )


def _story_writes(plan: ConversionPlan) -> list[tuple[str, int, object]]:
    return [
        (write.field, write.offset, write.value_preview)
        for write in plan.writes
        if write.planner == "story_history"
    ]


# Anchor (first hop): no sidecar, no story writes.


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("source_events", "template_events"),
    [
        ({}, {}),
        ({0x004: 0x50, 0x144: 0x0C}, {0x004: 0x50, 0x144: 0x0C}),
        # Nominated fair and inn history may differ; the template keeps its own.
        ({0x054: 0x0D, 0x055: 0x84, 0x166: 0x75}, {0x054: 0x0E, 0x055: 0xB4}),
    ],
)
def test_anchor_passes_with_no_story_writes_and_the_first_hop_warning(
    fmt: StoryFormat, source_events: dict[int, int], template_events: dict[int, int]
) -> None:
    template = save(fmt, TEMPLATE_SLOT, template_events)
    plan = _plan(save(other(fmt), SOURCE_SLOT, source_events), template)

    assert _story_writes(plan) == []
    assert "story_history" not in plan.owned_field_groups
    assert NO_SIDECAR_WARNING in plan.warnings
    output = write_checked(plan, template)
    base = slot_base(fmt, TEMPLATE_SLOT) + EVENTS_OFFSET[fmt]
    assert output[base : base + 512] == template.raw[base : base + 512]


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("source_events", "template_events", "expected"),
    [
        # Source ahead: A2 only; the sidecar would have carried it.
        ({0x004: 0x10}, {}, ["differ at pickup or flag bits 0x004&10; if this save returns"]),
        ({0x1D3: 0x08}, {}, ["differ at pickup or flag bits 0x1D3&08"]),
        ({0x00F: 0x01}, {}, ["differ at pickup or flag bits 0x00F&01"]),
        # Template ahead (and the cleared-bit regression, finding 9): A1 and A2.
        (
            {},
            {0x004: 0x10},
            [
                "not a first-hop pair: template holds pickups the source lacks: 0x004&10",
                "differ at pickup or flag bits 0x004&10",
            ],
        ),
        ({0x144: 0x08}, {}, ["differ at pickup or flag bits 0x144&08"]),
        ({}, {0x144: 0x24}, ["differ at pickup or flag bits 0x144&24"]),
    ],
)
def test_anchor_rejects_any_pickup_or_admitted_flag_difference(
    fmt: StoryFormat,
    source_events: dict[int, int],
    template_events: dict[int, int],
    expected: list[str],
) -> None:
    template = save(fmt, TEMPLATE_SLOT, template_events)
    plan = _plan(save(other(fmt), SOURCE_SLOT, source_events), template)

    assert_rejected(plan, template, *expected)
    assert "supply its story sidecar" in story_error(plan)
    assert NO_SIDECAR_WARNING not in plan.warnings


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("variant", "expected"),
    [
        ("roster", "roster differs"),
        ("keys", "keys differ"),
        ("primary_map", "primary differs"),
        ("story_event", "events differ outside history entries: 0x0A4"),
    ],
)
def test_anchor_rejects_a_pair_that_is_not_story_equivalent(
    fmt: StoryFormat, variant: str, expected: str
) -> None:
    template = save(fmt, TEMPLATE_SLOT)
    source = _VARIANTS[variant](other(fmt), SOURCE_SLOT)

    assert_rejected(_plan(source, template), template, f"not a first-hop pair: {expected}")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("role", ["source", "template"])
def test_anchor_rejects_a_field_save_on_either_side(fmt: StoryFormat, role: str) -> None:
    def make(save_fmt: StoryFormat, slot: int, field: bool) -> Save:
        return save(save_fmt, slot, {0x1CF: 0x80}, map_id=0x01D) if field else save(save_fmt, slot)

    source = make(other(fmt), SOURCE_SLOT, role == "source")
    template = make(fmt, TEMPLATE_SLOT, role == "template")

    assert_rejected(
        _plan(source, template),
        template,
        f"{role} fails the world-save test: primary map 0x01D is not a world map (0x1F0..0x1FF); "
        "event 0x1CF is 0x80, not 0",
    )


# Delta (return): the sidecar ancestor of a story_history hop.


def _return(
    fmt: StoryFormat,
    played: dict[int, int],
    *,
    base_events: dict[int, int] | None = None,
    template: Save | None = None,
) -> tuple[ConversionPlan, Save]:
    """Return into ``fmt``: origin = template, ancestor = the export, source = played export."""

    origin = save(fmt, TEMPLATE_SLOT, base_events)
    ancestor = save(other(fmt), SOURCE_SLOT, base_events)
    source = save(other(fmt), SOURCE_SLOT, (base_events or {}) | played)
    template = template or origin
    return _plan(source, template, story_baseline(origin, ancestor)), template


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("base_events", "played", "expected"),
    [
        ({}, {0x004: 0x10}, [(0x004, 0x10)]),
        ({0x144: 0x04}, {0x144: 0x0C}, [(0x144, 0x0C)]),
        ({0x00E: 0x40}, {0x00E: 0xE0}, [(0x00E, 0xE0)]),
        ({0x004: 0x01}, {0x004: 0x51, 0x01B: 0x01}, [(0x004, 0x51), (0x01B, 0x01)]),
        ({0x004: 0x10}, {}, []),
    ],
)
def test_delta_writes_exactly_the_admitted_bits_set_since_the_ancestor(
    fmt: StoryFormat,
    base_events: dict[int, int],
    played: dict[int, int],
    expected: list[tuple[int, int]],
) -> None:
    plan, template = _return(fmt, played, base_events=base_events)

    events = EVENTS_OFFSET[fmt]
    assert _story_writes(plan) == [
        (f"canonical.progress.story_state.events[0x{index:03X}]", events + index, value)
        for index, value in expected
    ]
    assert "story_history" in plan.owned_field_groups
    assert NO_SIDECAR_WARNING not in plan.warnings
    assert not any(
        f.field == "canonical.progress.story_state" for f in plan.preserved_target_features
    )
    assert not any(i.field == "canonical.progress.story_state" for i in plan.issues)
    assert any(
        f.field == "canonical.progress.story_state.other_flags"
        for f in plan.preserved_target_features
    )
    output = write_checked(plan, template)
    base = slot_base(fmt, TEMPLATE_SLOT) + events
    written = dict(expected)
    for index in range(512):
        assert output[base + index] == written.get(index, template.raw[base + index])


# Excluded events with the values a source and a template may hold: 0x1EC (last battle lost,
# change S0) and 0x14C (the Proto Dome Portal touch counter, change S2).
_EXCLUDED_VALUES = [
    (0x1EC, 0x01, 0x00),
    (0x1EC, 0x00, 0x01),
    (0x14C, 0x10, 0x00),
    (0x14C, 0x03, 0x10),
]


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(("event", "source_value", "template_value"), _EXCLUDED_VALUES)
def test_an_excluded_event_neither_blocks_nor_travels(
    fmt: StoryFormat, event: int, source_value: int, template_value: int
) -> None:
    """S0 and S2: 0x1EC (last battle lost) and 0x14C (Proto Dome Portal touches) are
    excluded from the anchor join and the return delta; the template keeps its own byte."""

    origin = save(fmt, TEMPLATE_SLOT, {event: template_value})
    ancestor = save(other(fmt), SOURCE_SLOT)
    source = save(other(fmt), SOURCE_SLOT, {0x004: 0x10, event: source_value})

    anchor = _plan(save(other(fmt), SOURCE_SLOT, {event: source_value}), origin)
    plan = _plan(source, origin, story_baseline(origin, ancestor))

    assert not any(issue.severity == "error" for issue in anchor.issues)
    assert NO_SIDECAR_WARNING in anchor.warnings
    events = EVENTS_OFFSET[fmt]
    assert _story_writes(plan) == [
        ("canonical.progress.story_state.events[0x004]", events + 0x004, 0x10)
    ]
    output = write_checked(plan, origin)
    offset = slot_base(fmt, TEMPLATE_SLOT) + events + event
    assert output[offset] == origin.raw[offset] == template_value


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(("event", "value"), [(0x1EC, 0x01), (0x14C, 0x10)])
def test_an_old_sidecar_with_a_raw_excluded_event_yields_no_delta_there(
    fmt: StoryFormat, event: int, value: int
) -> None:
    """S0 and S2: sidecars written before an exclusion recorded the raw byte in the
    ancestor."""

    origin = save(fmt, TEMPLATE_SLOT)
    baseline = story_baseline(origin, save(other(fmt), SOURCE_SLOT))
    raw_events = bytearray(baseline.ancestor["events"])
    raw_events[event] = value
    old = replace(baseline, ancestor={**baseline.ancestor, "events": bytes(raw_events)})

    plan = _plan(save(other(fmt), SOURCE_SLOT, {0x004: 0x10}), origin, old)

    events = EVENTS_OFFSET[fmt]
    assert _story_writes(plan) == [
        ("canonical.progress.story_state.events[0x004]", events + 0x004, 0x10)
    ]
    write_checked(plan, origin)


@pytest.mark.parametrize("fmt", FORMATS)
def test_delta_carries_the_chest_bit_with_the_source_bag(fmt: StoryFormat) -> None:
    """The chest item arrives in the bag and the chest arrives opened: no second award."""

    origin = save(fmt, TEMPLATE_SLOT)
    ancestor = save(other(fmt), SOURCE_SLOT)
    source = save(other(fmt), SOURCE_SLOT, {0x004: 0x10}, tonics=3)

    output = write_checked(_plan(source, origin, story_baseline(origin, ancestor)), origin)

    slots = ds.extract_slots(output) if fmt == "ds-raw" else snes.extract_slots(output)
    slot = slots[TEMPLATE_SLOT].data
    bag = inspect_inventory(slot, fmt)
    # Ordinary IDs read as the common SNES ID (0xBD) on both platforms.
    assert [(item["item_id"], item["count"]) for item in bag["ordinary"]] == [(0xBD, 3)]
    assert bag["errors"] == []
    assert slot[EVENTS_OFFSET[fmt] + 0x004] == 0x10


@pytest.mark.parametrize("fmt", FORMATS)
def test_story_history_requires_complete_source_exact_inventory_writes(fmt: StoryFormat) -> None:
    template = save(fmt, TEMPLATE_SLOT)
    source = save(other(fmt), SOURCE_SLOT)
    build = build_profiled_plan if fmt == "ds-raw" else build_ds_to_snes_plan
    ordinary = build(
        source=source.ir,
        source_slot=SOURCE_SLOT,
        target=template.ir,
        target_slot=TEMPLATE_SLOT,
        profile=_story_profile(fmt),
        policy=compatible_policy(),
    )
    victim = next(write for write in ordinary.writes if write.planner == "inventory")
    partial = replace(ordinary, writes=tuple(w for w in ordinary.writes if w is not victim))

    rejected = apply_story_history(
        partial,
        source_slot=source.slot,
        source_format=source.fmt,
        source_ir=source.ir,
        template_slot=template.slot,
        template_format=fmt,
        target=template.ir,
        baseline=None,
        profile=_story_profile(fmt),
    )

    assert_rejected(rejected, template, "History transport requires complete ordinary inventory")


@pytest.mark.parametrize("fmt", FORMATS)
def test_delta_rejects_an_ancestor_with_unknown_keys(fmt: StoryFormat) -> None:
    origin = save(fmt, TEMPLATE_SLOT)
    ancestor = save(other(fmt), SOURCE_SLOT)
    baseline = story_baseline(origin, ancestor)
    broken = replace(baseline, ancestor={**baseline.ancestor, "inventory_errors": b"bad bag"})

    plan = _plan(save(other(fmt), SOURCE_SLOT), origin, broken)

    assert_rejected(plan, origin, "ancestor keys are unknown: bad bag")


@pytest.mark.parametrize("fmt", FORMATS)
def test_non_story_return_from_a_story_hop_warns_about_uncarried_pickups(
    fmt: StoryFormat,
) -> None:
    """Other profiles keep every write; only a warning names the chest left closed."""

    origin = save(fmt, TEMPLATE_SLOT)
    ancestor = save(other(fmt), SOURCE_SLOT)
    source = save(other(fmt), SOURCE_SLOT, {0x004: 0x10})
    profile = _plain_profile(fmt)
    ordinary = _plan(source, origin, profile=profile)

    def warned(baseline: SidecarStory | None, played: Save = source) -> ConversionPlan:
        return apply_story_history(
            ordinary,
            source_slot=played.slot,
            source_format=played.fmt,
            source_ir=played.ir,
            template_slot=origin.slot,
            template_format=fmt,
            target=origin.ir,
            baseline=baseline,
            profile=profile,
        )

    plan = warned(story_baseline(origin, ancestor))
    assert plan.writes == ordinary.writes
    (issue,) = (i for i in plan.issues if i.field_group == "story_history")
    assert issue.severity == "warning"
    assert "pickup or flag bits 0x004&10 stay as in the template" in issue.message
    assert "Return with the matching story profile" in issue.message
    assert (
        warned(story_baseline(origin, ancestor, "chrono_trigger.ds.source_inventory")) == ordinary
    )
    assert warned(None) == ordinary
    assert warned(story_baseline(origin, ancestor), played=ancestor) == ordinary


@pytest.mark.parametrize("fmt", FORMATS)
def test_delta_keeps_template_history_and_location_outside_the_admitted_bits(
    fmt: StoryFormat,
) -> None:
    """The source's own inn/fair bytes and the template's other bits are never copied."""

    origin = save(fmt, TEMPLATE_SLOT, {0x004: 0x02, 0x054: 0x0E})
    ancestor = save(other(fmt), SOURCE_SLOT, {0x004: 0x02, 0x054: 0x0D})
    source = save(other(fmt), SOURCE_SLOT, {0x004: 0x12, 0x054: 0x0D})

    plan = _plan(source, origin, story_baseline(origin, ancestor))

    assert _story_writes(plan) == [
        ("canonical.progress.story_state.events[0x004]", EVENTS_OFFSET[fmt] + 0x004, 0x12)
    ]


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("profile_id", "expected"),
    [
        (None, "not written by a story_history hop (profile not recorded)"),
        (
            "chrono_trigger.ds.source_inventory",
            "not written by a story_history hop (profile chrono_trigger.ds.source_inventory)",
        ),
    ],
)
def test_delta_requires_a_sidecar_from_a_story_history_hop(
    fmt: StoryFormat, profile_id: str | None, expected: str
) -> None:
    origin = save(fmt, TEMPLATE_SLOT)
    ancestor = save(other(fmt), SOURCE_SLOT)
    source = save(other(fmt), SOURCE_SLOT, {0x004: 0x10})

    plan = _plan(source, origin, story_baseline(origin, ancestor, profile_id))

    assert_rejected(plan, origin, expected)


@pytest.mark.parametrize("fmt", FORMATS)
def test_delta_rejects_an_unreadable_or_foreign_platform_ancestor(fmt: StoryFormat) -> None:
    origin = save(fmt, TEMPLATE_SLOT)
    source = save(other(fmt), SOURCE_SLOT)

    unreadable = _plan(source, origin, UnreadableSidecarStory("bad story"))
    assert_rejected(unreadable, origin, "story ancestor unreadable: bad story")
    # D1: an ancestor recorded on the template's platform cannot describe this source.
    wrong_platform = _plan(source, origin, story_baseline(source, origin))
    assert_rejected(wrong_platform, origin, "story ancestor does not match the source platform")


@pytest.mark.parametrize("fmt", FORMATS)
def test_delta_rejects_a_forked_template(fmt: StoryFormat) -> None:
    forked = save(fmt, TEMPLATE_SLOT, {0x0A4: 0x61})

    plan, template = _return(fmt, {0x004: 0x10}, template=forked)

    assert_rejected(plan, template, "template differs from the recorded origin (fork)")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("variant", "expected"),
    [
        ("counter", "outside stage 1a: counter"),
        ("roster", "outside stage 1a: roster"),
        ("joined", "outside stage 1a: joined mask"),
        ("keys", "outside stage 1a: keys"),
        ("primary_map", "outside stage 1a: primary map"),
        ("story_event", "outside stage 1a: story events 0x0A4"),
    ],
)
def test_delta_rejects_changes_outside_stage_1a(
    fmt: StoryFormat, variant: str, expected: str
) -> None:
    origin = save(fmt, TEMPLATE_SLOT)
    ancestor = save(other(fmt), SOURCE_SLOT)
    source = _VARIANTS[variant](other(fmt), SOURCE_SLOT)

    assert_rejected(_plan(source, origin, story_baseline(origin, ancestor)), origin, expected)


@pytest.mark.parametrize("fmt", FORMATS)
def test_delta_rejects_a_template_ahead_of_the_ancestor(fmt: StoryFormat) -> None:
    origin = save(fmt, TEMPLATE_SLOT, {0x004: 0x10, 0x144: 0x20})
    ancestor = save(other(fmt), SOURCE_SLOT)
    source = save(other(fmt), SOURCE_SLOT, {0x01B: 0x01})

    plan = _plan(source, origin, story_baseline(origin, ancestor))

    assert_rejected(
        plan, origin, "template and ancestor disagree at pickup or flag bits 0x004&10, 0x144&20"
    )


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    ("played", "expected"),
    [
        ({0x00F: 0x01}, "0x00F&01 is nominated only; not admitted for writing"),
        ({0x166: 0x75}, "0x166&7D is nominated only; not admitted for writing"),
        ({0x1D3: 0x08}, "0x1D3&08 is nominated only; not admitted for writing"),
        ({0x144: 0x01}, "0x144 bits 0x01 have no entry"),
    ],
)
def test_delta_rejects_unadmitted_changes(
    fmt: StoryFormat, played: dict[int, int], expected: str
) -> None:
    plan, template = _return(fmt, played | {0x004: 0x10})

    assert_rejected(plan, template, expected)


@pytest.mark.parametrize("fmt", FORMATS)
def test_cleared_admitted_bit_rejects_in_both_modes(fmt: StoryFormat) -> None:
    """Finding 9: the converter never clears a pickup or flag bit."""

    template = save(fmt, TEMPLATE_SLOT, {0x004: 0x10})
    anchor = _plan(save(other(fmt), SOURCE_SLOT), template)
    assert_rejected(anchor, template, "template holds pickups the source lacks: 0x004&10")

    delta, origin = _return(fmt, {0x004: 0x00, 0x144: 0x00}, base_events={0x004: 0x10, 0x144: 0x08})
    assert_rejected(delta, origin, "pickup or flag cleared: 0x004&10, 0x144&08")


@pytest.mark.parametrize("fmt", FORMATS)
def test_delta_rejects_a_field_save_source_and_a_ds_world_copy_mismatch(fmt: StoryFormat) -> None:
    origin = save(fmt, TEMPLATE_SLOT)
    ancestor = save(other(fmt), SOURCE_SLOT)
    field = save(other(fmt), SOURCE_SLOT, {0x1CF: 0x80})

    assert_rejected(
        _plan(field, origin, story_baseline(origin, ancestor)),
        origin,
        "source fails the world-save test: event 0x1CF is 0x80, not 0",
    )
    ds_side = "template" if fmt == "ds-raw" else "source"
    stale = save("ds-raw", TEMPLATE_SLOT if fmt == "ds-raw" else SOURCE_SLOT, entrance_x8=8)
    template, source = (stale, ancestor) if fmt == "ds-raw" else (origin, stale)
    assert_rejected(
        _plan(source, template, story_baseline(origin, ancestor)),
        template,
        f"{ds_side} fails the world-save test: DS 0x2052 is 8, not 280",
    )


@pytest.mark.parametrize("fmt", FORMATS)
def test_unknown_keys_reject(fmt: StoryFormat) -> None:
    template = save(fmt, TEMPLATE_SLOT)
    source = save(other(fmt), SOURCE_SLOT)
    broken = bytearray(source.raw)
    base = slot_base(source.fmt, SOURCE_SLOT)
    if source.fmt == "ds-raw":
        broken[base + 0xBB8 : base + 0xBBC] = bytes((7, 0x50, 1, 0))
    else:
        broken[base + 1], broken[base + 0x101] = 0xD6, 1
    duplicated = Save(bytes(broken), source.fmt, SOURCE_SLOT)

    assert_rejected(_plan(duplicated, template), template, "source keys are unknown:")


# Guards shared by both modes.


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    "group", ["checkpoint", "fair_history", "silver_points", "household", "cathedral_policy"]
)
def test_story_history_cannot_be_combined_with_other_experimental_transfer(
    fmt: StoryFormat, group: str
) -> None:
    template = save(fmt, TEMPLATE_SLOT)
    source = save(other(fmt), SOURCE_SLOT)
    story = _story_profile(fmt)
    composed = (
        replace(story, checkpoint_policy="cathedral")
        if group == "cathedral_policy"
        else replace(story, write_enabled_field_groups=story.write_enabled_field_groups | {group})
    )
    ordinary = _plan(source, template, profile=_plain_profile(fmt))

    rejected = apply_story_history(
        ordinary,
        source_slot=source.slot,
        source_format=source.fmt,
        source_ir=source.ir,
        template_slot=template.slot,
        template_format=fmt,
        target=template.ir,
        baseline=None,
        profile=composed,
    )

    assert_rejected(
        rejected,
        template,
        "story history cannot be combined with checkpoint, cat/candy, Silver Points or "
        "household transfer",
    )


def test_story_history_rejects_a_lossy_player_transfer() -> None:
    """DS play time above the SNES limit is clamped, so the history would not travel alone."""

    template = save("snes-raw", TEMPLATE_SLOT)
    source = save("ds-raw", SOURCE_SLOT)
    changed = bytearray(source.raw)
    base = slot_base("ds-raw", SOURCE_SLOT)
    for offset in (ds.TIMER_OFFSET, ds.TIMER_MIRROR_OFFSET):
        changed[base + offset : base + offset + 4] = (400_000).to_bytes(4, "little")
    slow = Save(bytes(changed), "ds-raw", SOURCE_SLOT)

    plan = _plan(slow, template)

    assert any(loss.field == "canonical.progress.timer" for loss in plan.losses)
    assert_rejected(plan, template, "Story history requires loss-free player transfer")


@pytest.mark.parametrize("fmt", FORMATS)
def test_other_profiles_leave_the_plan_unchanged(fmt: StoryFormat) -> None:
    template = save(fmt, TEMPLATE_SLOT)
    source = save(other(fmt), SOURCE_SLOT, {0x004: 0x10})
    ordinary = _plan(source, template, profile=_plain_profile(fmt))

    assert (
        apply_story_history(
            ordinary,
            source_slot=source.slot,
            source_format=source.fmt,
            source_ir=source.ir,
            template_slot=template.slot,
            template_format=fmt,
            target=template.ir,
            baseline=None,
            profile=_plain_profile(fmt),
        )
        == ordinary
    )


# CLI rules C1-C3. They live here because they need the full synthetic saves above.


def _cli_pair(tmp_path: Path) -> tuple[Path, Path]:
    snes_path = tmp_path / "origin.srm"
    snes_path.write_bytes(save("snes-raw", SOURCE_SLOT).raw)
    ds_path = tmp_path / "template.sav"
    ds_path.write_bytes(save("ds-raw", TEMPLATE_SLOT).raw)
    return snes_path, ds_path


def _cli_anchor(tmp_path: Path, *extra: str) -> tuple[int, Path, Path]:
    snes_path, ds_path = _cli_pair(tmp_path)
    out = tmp_path / "hop.sav"
    code = main(
        [
            "snes-to-ds",
            "--snes", str(snes_path), "--snes-slot", "1",
            "--ds-template", str(ds_path), "--ds-slot", "3",
            "--out", str(out),
            "--target-profile", "chrono_trigger.ds.story_history_experimental",
            *extra,
        ]
    )  # fmt: skip
    return code, snes_path, out


def _cli_return(snes_path: Path, played: Path, *extra: str) -> int:
    return main(
        [
            "ds-to-snes",
            "--ds", str(played), "--ds-slot", "3",
            "--snes-template", str(snes_path), "--snes-slot", "1",
            "--out", str(played.with_name("back.srm")),
            "--target-profile", "chrono_trigger.snes.story_history_experimental",
            *extra,
        ]
    )  # fmt: skip


def _sidecar(path: Path) -> dict[str, Any]:
    return json.loads(sidecar_path_for(path).read_text(encoding="utf-8"))


def test_cli_anchor_always_writes_a_story_sidecar_and_the_return_applies_its_delta(
    tmp_path: Path,
) -> None:
    code, snes_path, hop = _cli_anchor(tmp_path)

    assert code == 0
    sidecar = _sidecar(hop)
    assert sidecar["entries"] == []
    assert sidecar["story"]["profile_id"] == "chrono_trigger.ds.story_history_experimental"
    played = bytearray(hop.read_bytes())
    played[ds.ds_abs(2, EVENTS_OFFSET["ds-raw"] + 0x004)] = 0x10
    hop.write_bytes(ds.write_ds_slot_checksum(bytes(played), 2))

    assert _cli_return(snes_path, hop) == 0
    back = snes.extract_slots(hop.with_name("back.srm").read_bytes())[0].data
    assert back[EVENTS_OFFSET["snes-raw"] + 0x004] == 0x10
    assert _sidecar(hop.with_name("back.srm"))["story"]["profile_id"] == (
        "chrono_trigger.snes.story_history_experimental"
    )


def test_cli_refuses_sidecar_off_and_dry_runs_write_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, hop = _cli_anchor(tmp_path, "--sidecar", "off")

    assert code == 2
    assert "--sidecar off cannot be used with chrono_trigger.ds.story_history_experimental" in (
        capsys.readouterr().err
    )
    assert not hop.exists()
    code, _, hop = _cli_anchor(tmp_path, "--dry-run")
    assert code == 0
    assert not hop.exists()
    assert not sidecar_path_for(hop).exists()


@pytest.mark.parametrize("damage", ["other_slot", "version_1", "no_story"])
def test_cli_return_needs_a_bound_sidecar_with_a_story(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], damage: str
) -> None:
    _, snes_path, hop = _cli_anchor(tmp_path)
    sidecar = _sidecar(hop)
    if damage == "other_slot":
        sidecar["export"]["target_slot"] = 0
    elif damage == "version_1":
        sidecar["schema_version"] = 1
        del sidecar["story"]
    else:
        sidecar["story"] = None
    sidecar_path_for(hop).write_text(json.dumps(sidecar), encoding="utf-8")

    assert _cli_return(snes_path, hop) == 2
    error = capsys.readouterr().err
    assert "story_history needs the located sidecar to bind with a story ancestor" in error
    assert ("not source slot 3" in error) == (damage == "other_slot")
    assert not hop.with_name("back.srm").exists()


def test_auto_snes_to_ds_does_not_offer_story_history_profiles(tmp_path: Path) -> None:
    snes_path, _ = _cli_pair(tmp_path)

    with pytest.raises(SystemExit):
        main(
            [
                "auto-snes-to-ds",
                "--snes", str(snes_path), "--snes-slot", "1", "--dry-run",
                "--target-profile", "chrono_trigger.ds.story_history_experimental",
            ]
        )  # fmt: skip


def test_cli_return_rejects_a_sidecar_from_a_source_inventory_hop(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """D0 against a sidecar the CLI actually wrote; an existing one forces the rewrite."""

    snes_path, ds_path = _cli_pair(tmp_path)
    hop = tmp_path / "hop.sav"
    sidecar_path_for(hop).write_text("{}", encoding="utf-8")
    code = main(
        [
            "snes-to-ds",
            "--snes", str(snes_path), "--snes-slot", "1",
            "--ds-template", str(ds_path), "--ds-slot", "3",
            "--out", str(hop),
            "--target-profile", "chrono_trigger.ds.source_inventory",
        ]
    )  # fmt: skip
    assert code == 0
    assert _sidecar(hop)["story"]["profile_id"] == "chrono_trigger.ds.source_inventory"

    assert _cli_return(snes_path, hop) == 2
    assert (
        "story sidecar was not written by a story_history hop "
        "(profile chrono_trigger.ds.source_inventory)"
    ) in capsys.readouterr().err
    assert not hop.with_name("back.srm").exists()


def test_batch_auto_snes_to_ds_does_not_offer_story_history_profiles(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        main(
            [
                "batch-auto-snes-to-ds",
                "--manifest", str(tmp_path / "m.json"), "--dry-run",
                "--out-report", str(tmp_path / "r.json"),
                "--target-profile", "chrono_trigger.ds.story_history_experimental",
            ]
        )  # fmt: skip
