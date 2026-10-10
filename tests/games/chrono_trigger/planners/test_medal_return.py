"""Synthetic Hero Medal guard tests; actual converted gameplay remains pending."""

from __future__ import annotations

from dataclasses import replace

import pytest
from story_saves import (
    FORMATS,
    SOURCE_SLOT,
    TEMPLATE_SLOT,
    Save,
    assert_rejected,
    other,
    story_baseline,
    write_checked,
)
from test_story_crossing import (  # pyright: ignore[reportPrivateUsage]
    _CROSSING,  # pyright: ignore[reportPrivateUsage]
    _ordinary,  # pyright: ignore[reportPrivateUsage]
    _tata_save,  # pyright: ignore[reportPrivateUsage]
)
from test_summit_return import _patch  # pyright: ignore[reportPrivateUsage]

from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite
from saveconv.core.sidecars.document import SidecarExport, SidecarStory, UnreadableSidecarStory
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.inventory_state import inspect_inventory
from saveconv.games.chrono_trigger.planners import medal_return
from saveconv.games.chrono_trigger.planners.story_history import apply_story_history
from saveconv.games.chrono_trigger.story_report import build_story_report
from saveconv.games.chrono_trigger.story_state import (
    EVENTS_OFFSET,
    LOCATION_OFFSETS,
    ROSTER_OFFSET,
    StoryFormat,
    StoryRecord,
)


def _items(fmt: StoryFormat, medal: int) -> dict[int, int]:
    if fmt == "ds-raw":
        return {
            0x6FC: 0x50,
            0x6FE: 1,
            0xA1C: 0x1F if medal else 0,
            0xA1D: 0x30 if medal else 0,
            0xA1E: medal,
        }
    return {10: 0x50, 0x10A: 1, 11: 0xB3 if medal else 0, 0x10B: medal}


def _locations(fmt: StoryFormat, after: bool) -> dict[int, int]:
    triples = (
        ((0x1F1, 51, 110, 0), (0x098, 41, 46, 0), (0x098, 42, 44, 4))
        if after
        else ((0x1F1, 49, 74, 1), (0x097, 8, 0, 1), (0x097, 5, 27, 4))
    )
    changes: dict[int, int] = {}
    for base, (map_id, x, y, facing) in zip(LOCATION_OFFSETS[fmt], triples, strict=True):
        changes.update(
            {base: map_id & 255, base + 1: map_id >> 8, base + 2: x, base + 3: y, base + 4: facing}
        )
    if fmt == "ds-raw":
        x, y = triples[0][1:3]
        changes.update(
            {0x2052: x * 8 & 255, 0x2053: x * 8 >> 8, 0x2054: y * 8 & 255, 0x2055: y * 8 >> 8}
        )
    return changes


def _fixture(fmt: StoryFormat) -> tuple[Save, Save, Save, SidecarStory, SidecarExport]:
    source_fmt = other(fmt)
    events = {0x002: 2, 0x074: 3, 0x0F3: 0x20, 0x1F3: 0x10}
    ancestor = _patch(
        _tata_save(source_fmt, SOURCE_SLOT, 0x60, events),
        _locations(source_fmt, False) | _items(source_fmt, 0),
    )
    template = _patch(
        _tata_save(fmt, TEMPLATE_SLOT, 0x60, events), _locations(fmt, False) | _items(fmt, 0)
    )
    source = _patch(
        ancestor,
        _locations(source_fmt, True) | _items(source_fmt, 1) | {EVENTS_OFFSET[source_fmt]: 0x66},
    )
    profile = _CROSSING[source_fmt].profile_id
    baseline = story_baseline(template, ancestor, profile)
    export = SidecarExport("chrono-trigger", fmt, source_fmt, profile, TEMPLATE_SLOT, SOURCE_SLOT)
    return source, ancestor, template, baseline, export


def _plan(
    source: Save,
    template: Save,
    baseline: SidecarStory | UnreadableSidecarStory | None,
    export: SidecarExport | None,
    ordinary: ConversionPlan | None = None,
) -> ConversionPlan:
    profile = _CROSSING[template.fmt]
    return apply_story_history(
        ordinary or _ordinary(source, template, profile),
        source_slot=source.slot,
        source_format=source.fmt,
        source_ir=source.ir,
        template_slot=template.slot,
        template_format=template.fmt,
        target=template.ir,
        baseline=baseline,
        profile=profile,
        sidecar_export=export,
    )


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("mode", [0, 2])
def test_medal_return_transfers_exact_bag_and_coupled_locations_preserving_unowned_bytes(
    fmt: StoryFormat, mode: int
) -> None:
    source, ancestor, template, _, export = _fixture(fmt)
    if fmt == "ds-raw":
        template = _patch(template, {0x2050: mode})
    source = _patch(source, {EVENTS_OFFSET[source.fmt] + 0x1EE: 0x17})
    template = _patch(template, {EVENTS_OFFSET[fmt] + 0x1EE: 0xA4})
    baseline = story_baseline(template, ancestor, export.target_profile)
    plan = _plan(source, template, baseline, export)
    output = Save(write_checked(plan, template), fmt, TEMPLATE_SLOT)
    event_writes = [w for w in plan.writes if w.planner == "story_history"]
    assert [(w.offset, w.value_preview) for w in event_writes] == [(EVENTS_OFFSET[fmt], 0x66)]
    assert output.slot[EVENTS_OFFSET[fmt] + 0x1EE] == 0xA4
    assert {i["item_id"]: i["count"] for i in inspect_inventory(output.slot, fmt)["ordinary"]} == {
        i["item_id"]: i["count"] for i in inspect_inventory(source.slot, source.fmt)["ordinary"]
    }
    allowed = {byte for w in plan.writes for byte in range(w.offset, w.offset + w.length)}
    if fmt == "ds-raw":
        allowed.update(range(4))
        assert output.slot[0x2050] == mode
    assert all(
        a == b
        for i, (a, b) in enumerate(zip(template.slot, output.slot, strict=True))
        if i not in allowed
    )


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    "field", ["canonical.progress.timer", "canonical.characters.Magus.current_hp"]
)
def test_medal_refuses_incomplete_player_transfer(fmt: StoryFormat, field: str) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    ordinary = _ordinary(source, template, _CROSSING[fmt])
    assert any(write.field == field for write in ordinary.writes)
    ordinary = replace(ordinary, writes=tuple(w for w in ordinary.writes if w.field != field))
    assert_rejected(_plan(source, template, baseline, export, ordinary), template)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("missing", ["sidecar", "context", "unreadable"])
def test_medal_context_is_required(fmt: StoryFormat, missing: str) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    if missing == "sidecar":
        baseline = None
    if missing == "unreadable":
        baseline = UnreadableSidecarStory("bad payload")
    assert_rejected(
        _plan(source, template, baseline, None if missing == "context" else export),
        template,
        "requires",
    )


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    "field,value",
    [
        ("game", "other-game"),
        ("source_format", "other"),
        ("target_format", "other"),
        ("source_slot", 1),
        ("target_slot", 1),
        ("target_profile", "other-profile"),
    ],
)
def test_medal_export_identity_refuses_mismatch(
    fmt: StoryFormat, field: str, value: str | int
) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    assert_rejected(
        _plan(source, template, baseline, replace(export, **{field: value})),
        template,
        "export direction, slots or profile",
    )


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("index", [0x003, 0x007, 0x074, 0x0F3, 0x1F3, 0x1CF, 0x1E0])
def test_medal_additional_history_or_world_delta_refuses(fmt: StoryFormat, index: int) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    source = _patch(
        source,
        {EVENTS_OFFSET[source.fmt] + index: source.slot[EVENTS_OFFSET[source.fmt] + index] ^ 1},
    )
    assert_rejected(_plan(source, template, baseline, export), template)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("role", ["source", "ancestor", "template"])
@pytest.mark.parametrize("which", range(3))
def test_medal_exact_locations_in_every_role(fmt: StoryFormat, role: str, which: int) -> None:
    source, ancestor, template, _, export = _fixture(fmt)
    original = {"source": source, "ancestor": ancestor, "template": template}[role]
    changed = _patch(
        original,
        {
            LOCATION_OFFSETS[original.fmt][which] + 2: original.slot[
                LOCATION_OFFSETS[original.fmt][which] + 2
            ]
            + 1
        },
    )
    if role == "source":
        source = changed
    elif role == "ancestor":
        ancestor = changed
    else:
        template = changed
    baseline = story_baseline(template, ancestor, export.target_profile)
    assert_rejected(_plan(source, template, baseline, export), template, "recorded three")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("medal", [0, 2])
def test_medal_count_must_be_one(fmt: StoryFormat, medal: int) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    source = _patch(source, _items(source.fmt, medal))
    assert_rejected(_plan(source, template, baseline, export), template, "bag Medal")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("character", range(7))
def test_medal_native_equipment_id_is_checked_for_all_characters(
    fmt: StoryFormat, character: int
) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    if source.fmt == "ds-raw":
        offset = (
            ds.STATUS_BLOCK_OFFSET + character * ds.STATUS_BLOCK_SIZE + ds.CHAR_ACCESSORY_OFFSET
        )
        changes = {offset: 0x1F, offset + 1: 0x30}
    else:
        offset = snes.CHARACTER_BLOCK_OFFSET + character * snes.CHARACTER_BLOCK_SIZE + 0x2A
        changes = {offset: 0xB3}
    assert_rejected(
        _plan(_patch(source, changes), template, baseline, export), template, "none equipped"
    )


@pytest.mark.parametrize("fmt", FORMATS)
def test_medal_template_fork_refuses_even_unrelated_bytes(fmt: StoryFormat) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    offset = 0x58F if fmt == "snes-raw" else 0x209F
    template = _patch(template, {offset: template.slot[offset] ^ 1})
    assert_rejected(_plan(source, template, baseline, export), template, "fork")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    "mutation", ["unreadable_origin", "different_origin", "membership", "ancestor_counter"]
)
def test_medal_lineage_and_membership_refusals(fmt: StoryFormat, mutation: str) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    if mutation == "unreadable_origin":
        baseline = replace(baseline, origin={"events": bytes(512)})
    elif mutation == "different_origin":
        regions = dict(baseline.origin)
        events = bytearray(regions["events"])
        events[2] ^= 1
        regions["events"] = bytes(events)
        baseline = replace(baseline, origin=regions)
    elif mutation == "membership":
        source = _patch(source, {ROSTER_OFFSET[source.fmt] + 3: 0x80})
    else:
        regions = dict(baseline.ancestor)
        events = bytearray(regions["events"])
        events[0] = 0x61
        regions["events"] = bytes(events)
        baseline = replace(baseline, ancestor=regions)
    assert_rejected(_plan(source, template, baseline, export), template)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    "corruption",
    [
        "missing",
        "duplicate",
        "overlap",
        "extra",
        "preserved-event",
        "bag",
        "scratch",
        "roster",
        "mode",
    ],
)
def test_medal_resolved_output_refuses_corrupt_or_incomplete_plan(
    fmt: StoryFormat, corruption: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    original = medal_return.build_plan

    def corrupt(
        plan: ConversionPlan, source: StoryRecord, target: StoryRecord, target_slot: bytes
    ) -> ConversionPlan:
        plan = original(plan, source, target, target_slot)
        if corruption == "missing":
            return replace(
                plan, writes=tuple(w for w in plan.writes if w.planner != "story_history")
            )
        if corruption == "duplicate":
            return replace(
                plan,
                writes=(*plan.writes, next(w for w in plan.writes if w.planner == "story_history")),
            )
        offset = {
            "overlap": EVENTS_OFFSET[fmt],
            "extra": EVENTS_OFFSET[fmt] + 1,
            "preserved-event": EVENTS_OFFSET[fmt] + 1,
            "bag": 0xA1E if fmt == "ds-raw" else 0x10B,
            "scratch": EVENTS_OFFSET[fmt] + 0x1EE,
            "roster": ROSTER_OFFSET[fmt],
            "mode": 0x2050 if fmt == "ds-raw" else LOCATION_OFFSETS[fmt][0] + 4,
        }[corruption]
        write = PatchWrite(
            "slot",
            "corruption",
            offset,
            1,
            "u8",
            "story_history" if corruption == "extra" else "test",
            0x66 if corruption == "overlap" else 0xFE,
        )
        return replace(plan, writes=(*plan.writes, write))

    monkeypatch.setattr(medal_return, "build_plan", corrupt)
    assert_rejected(_plan(source, template, baseline, export), template)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("rejected", [False, True])
def test_medal_report_tracks_actual_plan_decision(fmt: StoryFormat, rejected: bool) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    if rejected:
        source = _patch(source, _items(source.fmt, 2))
    plan = _plan(source, template, baseline, export)
    report = build_story_report(
        source_slot=source.slot,
        source_format=source.fmt,
        template_slot=template.slot,
        template_format=fmt,
        baseline=baseline,
        stage="3b",
    )
    annotated = medal_return.annotate_report(report, plan)
    assert annotated["delta"]["verdict"] == ("rejected" if rejected else "admissible")
    assert "Hero Medal 60/66/60" in annotated["delta"]["verdict_rule"]
    if not rejected:
        reason = annotated["delta"]["reason"]
        assert reason is not None and "pending" in reason
