"""Synthetic mechanism tests; these do not represent a played converted summit.

Reuse the pre-summit world fixture from the Tata tests. Change only explicit
native-family facts and ordinary player writes; actual lineage remains a runtime gate.
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest
from story_saves import (
    FORMATS,
    SOURCE_SLOT,
    TEMPLATE_SLOT,
    Save,
    assert_rejected,
    other,
    slot_base,
    story_baseline,
    write_checked,
)
from test_story_crossing import (  # pyright: ignore[reportPrivateUsage]
    _CROSSING,  # pyright: ignore[reportPrivateUsage]
    _ordinary,  # pyright: ignore[reportPrivateUsage]
    _tata_save,  # pyright: ignore[reportPrivateUsage]
)

from saveconv.cli import main
from saveconv.cli_sidecar import SidecarPaths, load_sidecar_input
from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.core.policies.mismatch_policy import SidecarMode
from saveconv.core.sidecars.document import SidecarDocument, SidecarExport, SidecarStory
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.adapters.ds_dsv import DsDsvAdapter
from saveconv.games.chrono_trigger.inventory_state import inspect_inventory
from saveconv.games.chrono_trigger.planners import summit_return
from saveconv.games.chrono_trigger.planners.story_history import apply_story_history
from saveconv.games.chrono_trigger.sidecar_lineage import lineage_markers
from saveconv.games.chrono_trigger.story_report import build_story_report
from saveconv.games.chrono_trigger.story_state import (
    EVENTS_OFFSET,
    JOINED_OFFSET,
    LOCATION_OFFSETS,
    ROSTER_OFFSET,
    StoryFormat,
    StoryRecord,
    extract_story_record,
    world_save_problems,
)


def _patch(original: Save, changes: dict[int, int]) -> Save:
    data = bytearray(original.raw)
    index = original.ir.meta["source"]["slot"]
    assert index is not None
    base = slot_base(original.fmt, index)
    for offset, value in changes.items():
        data[base + offset] = value
    return Save(bytes(data), original.fmt, index)


def _award(fmt: StoryFormat, count: int = 1) -> dict[int, int]:
    return {0x6FC: 0x50, 0x6FE: count} if fmt == "ds-raw" else {10: 0x50, 0x10A: count}


def _pre_summit(fmt: StoryFormat, slot: int, target_fmt: StoryFormat) -> Save:
    original = _tata_save(fmt, slot, 0x5D, {0x002: 2})
    x, y = (53, 73) if target_fmt == "ds-raw" else (54, 74)
    first, second, third = LOCATION_OFFSETS[fmt]
    return _patch(
        original,
        {
            first + 2: x,
            first + 3: y,
            first + 4: 1,
            second: 0x91,
            second + 2: 20,
            second + 3: 31,
            second + 4: 0,
            third: 0x91,
            third + 2: 19,
            third + 3: 30,
            third + 4: 0,
            **(
                {0x2052: x * 8 & 255, 0x2053: x * 8 >> 8, 0x2054: y * 8 & 255, 0x2055: y * 8 >> 8}
                if fmt == "ds-raw"
                else {}
            ),
        },
    )


def _fixture(fmt: StoryFormat) -> tuple[Save, Save, Save, SidecarStory, SidecarExport]:
    source_fmt = other(fmt)
    ancestor = _pre_summit(source_fmt, SOURCE_SLOT, fmt)
    template = _pre_summit(fmt, TEMPLATE_SLOT, fmt)
    source = _tata_save(
        source_fmt,
        SOURCE_SLOT,
        0x60,
        {0x002: 2, 0x074: 3, 0x0F3: 0x20, 0x1F3: 0x10},
        patch=_award(source_fmt),
    )
    primary, secondary, tertiary = LOCATION_OFFSETS[source_fmt]
    source = _patch(
        source,
        {
            primary + 2: 49,
            primary + 3: 74,
            primary + 4: 1,
            secondary: 0x97,
            secondary + 2: 8,
            secondary + 3: 0,
            secondary + 4: 1,
            tertiary: 0x97,
            tertiary + 2: 5,
            tertiary + 3: 27,
            tertiary + 4: 4,
            **(
                {
                    0x2052: 49 * 8 & 255,
                    0x2053: 49 * 8 >> 8,
                    0x2054: 74 * 8 & 255,
                    0x2055: 74 * 8 >> 8,
                    0x2050: 2,
                }
                if source_fmt == "ds-raw"
                else {}
            ),
        },
    )
    profile_id = _CROSSING[source_fmt].profile_id
    baseline = story_baseline(template, ancestor, profile_id)
    export = SidecarExport(
        "chrono-trigger", fmt, source_fmt, profile_id, TEMPLATE_SLOT, SOURCE_SLOT
    )
    return source, ancestor, template, baseline, export


def _plan(
    source: Save,
    template: Save,
    baseline: SidecarStory | None,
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
@pytest.mark.parametrize("template_mode", [0, 2])
def test_summit_exact_return_preserves_target_modes_and_transfers_player_bag(
    fmt: StoryFormat, template_mode: int
) -> None:
    source, ancestor, template, _, export = _fixture(fmt)
    if fmt == "ds-raw":
        template = _patch(template, {0x2050: template_mode})
    source = _patch(source, {EVENTS_OFFSET[source.fmt] + 0x1EE: 0x17})
    template = _patch(template, {EVENTS_OFFSET[fmt] + 0x1EE: 0xA4})
    baseline = story_baseline(template, ancestor, export.target_profile)
    plan = _plan(source, template, baseline, export)
    raw = write_checked(plan, template)
    output = Save(raw, fmt, TEMPLATE_SLOT)
    record = extract_story_record(output.slot, fmt)
    assert record.events == extract_story_record(source.slot, source.fmt).events
    assert record.locations == extract_story_record(source.slot, source.fmt).locations
    assert world_save_problems(record) == ()
    assert output.slot[EVENTS_OFFSET[fmt] + 0x1EE] == 0xA4
    if fmt == "ds-raw":
        assert output.slot[0x2050] == template_mode
        assert not any(write.offset == 0x2050 for write in plan.writes)
    assert [
        i["count"] for i in inspect_inventory(output.slot, fmt)["ordinary"] if i["item_id"] == 0x50
    ] == [1]
    event_writes = [w for w in plan.writes if w.planner == "story_history"]
    assert {w.offset - EVENTS_OFFSET[fmt] for w in event_writes} == {0, 0x74, 0xF3, 0x1F3}


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("missing", ["sidecar", "context"])
def test_summit_library_requires_sidecar_and_export_context(fmt: StoryFormat, missing: str) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    plan = _plan(
        source,
        template,
        None if missing == "sidecar" else baseline,
        None if missing == "context" else export,
    )
    assert_rejected(plan, template, "summit return requires")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    "field,value",
    [
        ("game", "other-game"),
        ("source_format", "other"),
        ("target_format", "other"),
        ("source_slot", 0),
        ("target_slot", 2),
        ("target_profile", "chrono_trigger.x.story_crossing_experimental"),
    ],
)
def test_summit_export_identity_refuses_each_mismatch(
    fmt: StoryFormat, field: str, value: str | int
) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    export = replace(export, **{field: value})
    assert_rejected(
        _plan(source, template, baseline, export), template, "export direction, slots or profile"
    )


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    "index,value",
    [
        (0, 0x5D),
        (0x74, 1),
        (0x74, 0x83),
        (0xF3, 0),
        (0xF3, 0x21),
        (0x1F3, 0),
        (0x1F3, 0x90),
        (0x007, 4),
        (0x003, 1),
        (0x1E0, 0),
    ],
)
def test_summit_does_not_expand_global_history_scope(
    fmt: StoryFormat, index: int, value: int
) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    source = _patch(source, {EVENTS_OFFSET[source.fmt] + index: value})
    assert_rejected(_plan(source, template, baseline, export), template)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("count", [0, 2])
def test_summit_bag_award_count_is_exact(fmt: StoryFormat, count: int) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    source = _patch(source, _award(source.fmt, count))
    assert_rejected(_plan(source, template, baseline, export), template, "bag Bent Sword count")


@pytest.mark.parametrize("fmt", FORMATS)
def test_summit_origin_must_be_readable_and_match_template(fmt: StoryFormat) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    bad = replace(baseline, origin=baseline.ancestor)
    assert_rejected(_plan(source, template, bad, export), template, "origin does not match")
    bad = replace(baseline, profile_id="chrono_trigger.x.story_crossing_experimental")
    assert_rejected(_plan(source, template, bad, export), template, "export direction")


@pytest.mark.parametrize("fmt", FORMATS)
def test_summit_full_template_fork_is_refused(fmt: StoryFormat) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    template = _patch(template, _award(fmt))
    assert_rejected(_plan(source, template, baseline, export), template, "fork")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("index,value", [(0x1CF, 0x80), (0x197, 1), (0x1ED, 1)])
def test_summit_world_latch_guard_is_not_bypassed(fmt: StoryFormat, index: int, value: int) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    source = _patch(source, {EVENTS_OFFSET[source.fmt] + index: value})
    assert_rejected(_plan(source, template, baseline, export), template, "valid 1F1 world save")


@pytest.mark.parametrize(
    "offset,value", [(0x2050, 1), (0x2050, 3), (0x204A, 0), (0x2052, 0), (0x2129, 0x80)]
)
def test_summit_source_ds_world_shape_remains_strict(offset: int, value: int) -> None:
    source, _, template, baseline, export = _fixture("snes-raw")
    source = _patch(source, {offset: value})
    assert_rejected(_plan(source, template, baseline, export), template, "valid 1F1 world save")


@pytest.mark.parametrize("fmt", FORMATS)
def test_summit_output_validator_catches_planner_location_corruption(
    fmt: StoryFormat, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    original = summit_return.build_plan

    def corrupt(
        plan: ConversionPlan, source: StoryRecord, target: StoryRecord, target_slot: bytes
    ) -> ConversionPlan:
        plan = original(plan, source, target, target_slot)
        writes = tuple(
            replace(w, value_preview=0) if w.offset == LOCATION_OFFSETS[fmt][1] else w
            for w in plan.writes
        )
        return replace(plan, writes=writes)

    monkeypatch.setattr(summit_return, "build_plan", corrupt)
    assert_rejected(
        _plan(source, template, baseline, export), template, "exact owned event/location write unit"
    )


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("wrong_target", [False, True])
def test_summit_parsed_sidecar_document_threads_context_through_cli(
    fmt: StoryFormat, tmp_path: Path, wrong_target: bool
) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    source_path, target_path = tmp_path / "source.save", tmp_path / "template.save"
    source_path.write_bytes(source.raw)
    if wrong_target:
        raw = bytearray(template.raw)
        base = slot_base(fmt, 1)
        raw[base : base + len(template.slot)] = template.slot
        target_path.write_bytes(Save(bytes(raw), fmt, 1).raw)
    else:
        target_path.write_bytes(template.raw)
    selected_slot = "2" if wrong_target else "3"
    sidecar_path = tmp_path / "sidecar.json"
    sidecar_path.write_text(
        json.dumps(
            SidecarDocument(
                export, (), lineage=lineage_markers(source.ir), story=baseline
            ).to_dict()
        )
    )
    context = load_sidecar_input(
        SidecarPaths(mode=SidecarMode.REQUIRED, input_path=sidecar_path, input_origin="explicit"),
        source_format=source.fmt,
        target_format=fmt,
        source_slot=SOURCE_SLOT,
        source_lineage=lambda: lineage_markers(source.ir),
    )
    assert context.export == export
    assert context.story == baseline
    out = tmp_path / "out.save"
    if fmt == "ds-raw":
        args = [
            "snes-to-ds",
            "--snes",
            str(source_path),
            "--snes-slot",
            "1",
            "--ds-template",
            str(target_path),
            "--ds-slot",
            selected_slot,
        ]
    else:
        args = [
            "ds-to-snes",
            "--ds",
            str(source_path),
            "--ds-slot",
            "1",
            "--snes-template",
            str(target_path),
            "--snes-slot",
            selected_slot,
        ]
    code = main(
        [
            *args,
            "--target-profile",
            _CROSSING[fmt].profile_id,
            "--sidecar-in",
            str(sidecar_path),
            "--out",
            str(out),
        ]
    )
    if wrong_target:
        assert code == 2
        assert not out.exists()
        return
    assert code == 0
    report_path = tmp_path / "report.json"
    assert (
        main(
            [
                *args,
                "--target-profile",
                _CROSSING[fmt].profile_id,
                "--sidecar-in",
                str(sidecar_path),
                "--dry-run",
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )
    report = json.loads(report_path.read_text())["story"]
    assert report["stage"] == "3b"
    assert report["delta"]["verdict"] == "admissible"
    assert "Separate sidecar-backed summit 5D/60/5D" in report["delta"]["verdict_rule"]
    assert len(report["delta"]["events"]) == 4
    assert all(event["admission"] == "admitted" for event in report["delta"]["events"])
    output = Save(out.read_bytes(), fmt, TEMPLATE_SLOT)
    assert extract_story_record(output.slot, fmt).events[0] == 0x60


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("member", range(7))
def test_summit_equipped_award_refuses_every_character(fmt: StoryFormat, member: int) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    weapon = (
        snes.CHARACTER_BLOCK_OFFSET + member * snes.CHARACTER_BLOCK_SIZE + 0x29
        if source.fmt == "snes-raw"
        else ds.STATUS_BLOCK_OFFSET + member * ds.STATUS_BLOCK_SIZE + ds.CHAR_WEAPON_OFFSET
    )
    source = _patch(source, {weapon: 0x50})
    assert_rejected(_plan(source, template, baseline, export), template, "none equipped")


@pytest.mark.parametrize("fmt", FORMATS)
def test_summit_ambiguous_duplicate_bag_refuses(fmt: StoryFormat) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    duplicate = {0x700: 0x50, 0x702: 1} if source.fmt == "ds-raw" else {11: 0x50, 0x10B: 1}
    source = _patch(source, duplicate)
    assert_rejected(_plan(source, template, baseline, export), template, "bag Bent Sword count")


@pytest.mark.parametrize("fmt", FORMATS)
def test_summit_ordinary_native_prep_is_not_story_ownership(fmt: StoryFormat) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    # Ordinary Potion stock can grow through shopping; no inn/shop story byte is admitted.
    potion = {0xB08: 1, 0xB09: 0x40, 0xB0A: 8} if source.fmt == "ds-raw" else {11: 0xBD, 0x10B: 8}
    source = _patch(source, potion)
    plan = _plan(source, template, baseline, export)
    output = Save(write_checked(plan, template), fmt, TEMPLATE_SLOT)
    bag = {
        item["item_id"]: item["count"] for item in inspect_inventory(output.slot, fmt)["ordinary"]
    }
    assert bag[0xBD] == 8
    assert bag[0x50] == 1


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    "field",
    [
        "canonical.progress.timer",
        "canonical.techs.counts[0]",
        "canonical.characters.Magus.current_hp",
        "canonical.resources.gold",
    ],
)
def test_summit_requires_complete_loss_free_player_plan(fmt: StoryFormat, field: str) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    ordinary = _ordinary(source, template, _CROSSING[fmt])
    assert any(w.field == field for w in ordinary.writes)
    ordinary = replace(ordinary, writes=tuple(w for w in ordinary.writes if w.field != field))
    assert_rejected(_plan(source, template, baseline, export, ordinary), template)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    "tuple_index,relative,value",
    [(0, 2, 48), (0, 4, 0), (1, 2, 9), (1, 4, 0), (2, 3, 26), (2, 4, 1)],
)
def test_summit_source_endpoint_tuple_perturbations_refuse(
    fmt: StoryFormat, tuple_index: int, relative: int, value: int
) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    source = _patch(source, {LOCATION_OFFSETS[source.fmt][tuple_index] + relative: value})
    assert_rejected(_plan(source, template, baseline, export), template, "exact recorded three")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("role", ["ancestor", "template"])
def test_summit_pre_summit_field_tuple_is_not_arbitrary(fmt: StoryFormat, role: str) -> None:
    source, ancestor, template, _, export = _fixture(fmt)
    original = ancestor if role == "ancestor" else template
    modified = _patch(original, {LOCATION_OFFSETS[original.fmt][2] + 3: 29})
    if role == "ancestor":
        ancestor = modified
    else:
        template = modified
    baseline = story_baseline(template, ancestor, export.target_profile)
    assert_rejected(
        _plan(source, template, baseline, export), template, "recorded Tata world and field"
    )


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("role", ["ancestor", "template"])
@pytest.mark.parametrize("index", [0x007, 0x074, 0x0F3, 0x1F3])
def test_summit_pre_summit_required_bytes_cannot_already_be_set(
    fmt: StoryFormat, role: str, index: int
) -> None:
    source, ancestor, template, _, export = _fixture(fmt)
    original = ancestor if role == "ancestor" else template
    modified = _patch(original, {EVENTS_OFFSET[original.fmt] + index: 1})
    if role == "ancestor":
        ancestor = modified
    else:
        template = modified
    baseline = story_baseline(template, ancestor, export.target_profile)
    assert_rejected(_plan(source, template, baseline, export), template)


@pytest.mark.parametrize("fmt", FORMATS)
def test_summit_ancestor_template_history_must_match_even_if_elsewhere_admitted(
    fmt: StoryFormat,
) -> None:
    source, ancestor, template, _, export = _fixture(fmt)
    template = _patch(template, {EVENTS_OFFSET[fmt] + 0x002: 3})
    baseline = story_baseline(template, ancestor, export.target_profile)
    assert_rejected(_plan(source, template, baseline, export), template, "story events differ")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    "mutation", ["event", "bag", "scratch", "roster", "keys", "worldcopy", "mode"]
)
def test_summit_planned_output_is_checked_across_owned_and_preserved_groups(
    fmt: StoryFormat, mutation: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    original = summit_return.build_plan

    def corrupt(
        plan: ConversionPlan, source: StoryRecord, target: StoryRecord, target_slot: bytes
    ) -> ConversionPlan:
        planned = original(plan, source, target, target_slot)
        offsets = {
            "event": EVENTS_OFFSET[fmt],
            "bag": 0x6FE if fmt == "ds-raw" else 0x103,
            "scratch": EVENTS_OFFSET[fmt] + 0x1EE,
            "roster": ROSTER_OFFSET[fmt],
            "keys": 0xBB6 if fmt == "ds-raw" else 0x100,
            "worldcopy": 0x2052 if fmt == "ds-raw" else LOCATION_OFFSETS[fmt][0] + 2,
            "mode": 0x2050 if fmt == "ds-raw" else LOCATION_OFFSETS[fmt][0] + 4,
        }
        offset = offsets[mutation]
        # Append a concrete corrupting byte, testing the output guard before writer overlap checks.
        from saveconv.core.plans.conversion_plan import PatchWrite

        write = PatchWrite("slot", "test-corruption", offset, 1, "u8", "test", 0xFE)
        return replace(planned, writes=(*planned.writes, write))

    monkeypatch.setattr(summit_return, "build_plan", corrupt)
    assert_rejected(_plan(source, template, baseline, export), template)


@pytest.mark.parametrize("fmt", FORMATS)
def test_summit_malformed_ancestor_is_refused_before_planning(fmt: StoryFormat) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    baseline = replace(baseline, ancestor={"events": bytes(512)})
    assert_rejected(_plan(source, template, baseline, export), template, "ancestor does not match")


@pytest.mark.parametrize("fmt", FORMATS)
def test_summit_readable_origin_must_match_not_only_its_claimed_hash(fmt: StoryFormat) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    regions = dict(baseline.origin)
    events = bytearray(regions["events"])
    events[2] ^= 1
    regions["events"] = bytes(events)
    baseline = replace(baseline, origin=regions)
    assert_rejected(_plan(source, template, baseline, export), template, "origin story differs")


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("member", ["joined", "roster", "keys"])
def test_summit_source_membership_and_keys_remain_unchanged(fmt: StoryFormat, member: str) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    changes = {
        "joined": {JOINED_OFFSET[source.fmt]: 0xF8},
        "roster": {ROSTER_OFFSET[source.fmt] + 3: 0x80},
        "keys": {0xBB6: 2} if source.fmt == "ds-raw" else {0x100: 2},
    }
    source = _patch(source, changes[member])
    assert_rejected(
        _plan(source, template, baseline, export), template, "roster, joined mask or key"
    )


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("invalid", ["event", "context"])
def test_summit_refusal_report_follows_guard_decision(fmt: StoryFormat, invalid: str) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    if invalid == "event":
        source = _patch(source, {EVENTS_OFFSET[source.fmt] + 0x007: 4})
    else:
        export = replace(export, source_slot=1)
    plan = _plan(source, template, baseline, export)
    assert_rejected(plan, template)
    generic = build_story_report(
        source_slot=source.slot,
        source_format=source.fmt,
        template_slot=template.slot,
        template_format=fmt,
        baseline=baseline,
        stage="3b",
    )
    report = summit_return.annotate_report(generic, plan)
    assert report["delta"]["verdict"] == "rejected"
    assert report["delta"]["reasons"] == [i.message for i in plan.issues if i.severity == "error"]
    assert "Separate sidecar-backed summit 5D/60/5D" in report["delta"]["verdict_rule"]


@pytest.mark.parametrize("fmt", FORMATS)
def test_summit_report_annotation_leaves_tata_report_unchanged(fmt: StoryFormat) -> None:
    ancestor = _tata_save(other(fmt), SOURCE_SLOT, 0x5A)
    source = _tata_save(other(fmt), SOURCE_SLOT, 0x5D)
    template = _tata_save(fmt, TEMPLATE_SLOT, 0x5A)
    baseline = story_baseline(template, ancestor, _CROSSING[other(fmt)].profile_id)
    plan = _plan(source, template, baseline, None)
    assert not any(i.severity == "error" for i in plan.issues)
    report = build_story_report(
        source_slot=source.slot,
        source_format=source.fmt,
        template_slot=template.slot,
        template_format=fmt,
        baseline=baseline,
        stage="3b",
    )
    assert summit_return.annotate_report(report, plan) is report
    assert "Separate" not in report["delta"]["verdict_rule"]


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("kind", ["missing", "unknown-value", "bool", "space"])
def test_summit_complete_location_write_unit_is_required_even_for_unchanged_facing(
    fmt: StoryFormat, kind: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    original = summit_return.build_plan
    field = "canonical.progress.locations[0].facing"

    def corrupt(
        plan: ConversionPlan, source: StoryRecord, target: StoryRecord, target_slot: bytes
    ) -> ConversionPlan:
        planned = original(plan, source, target, target_slot)
        if kind == "missing":
            return replace(planned, writes=tuple(w for w in planned.writes if w.field != field))
        changes = {
            "unknown-value": {"value_preview": None},
            "bool": {"value_preview": True},
            "space": {"space": "other"},
        }[kind]
        return replace(
            planned,
            writes=tuple(replace(w, **changes) if w.field == field else w for w in planned.writes),
        )

    monkeypatch.setattr(summit_return, "build_plan", corrupt)
    assert_rejected(
        _plan(source, template, baseline, export), template, "exact owned event/location"
    )


@pytest.mark.parametrize("extracted_raw", [False, True])
def test_summit_dsv_export_returns_with_original_sidecar(
    tmp_path: Path, extracted_raw: bool
) -> None:
    source, _, template, baseline, export = _fixture("snes-raw")
    export = replace(export, target_format="ds-dsv")
    wrapper = DsDsvAdapter()
    wrapped = wrapper.wrap(source.raw)
    source_path = tmp_path / ("played.sav" if extracted_raw else "played.dsv")
    source_path.write_bytes(wrapper.parse(wrapped).raw_bytes if extracted_raw else wrapped)
    template_path = tmp_path / "original.srm"
    template_path.write_bytes(template.raw)
    sidecar_path = tmp_path / "original.dsv.saveconv.sidecar.json"
    sidecar_path.write_text(
        json.dumps(
            SidecarDocument(
                export, (), lineage=lineage_markers(source.ir), story=baseline
            ).to_dict()
        )
    )
    output_path, report_path = tmp_path / "return.srm", tmp_path / "report.json"
    code = main(
        [
            "ds-to-snes",
            "--ds",
            str(source_path),
            "--ds-slot",
            "1",
            "--snes-template",
            str(template_path),
            "--snes-slot",
            "3",
            "--target-profile",
            _CROSSING["snes-raw"].profile_id,
            "--sidecar-in",
            str(sidecar_path),
            "--out",
            str(output_path),
            "--json-report",
            str(report_path),
        ]
    )
    assert code == 0
    output = Save(output_path.read_bytes(), "snes-raw", TEMPLATE_SLOT)
    assert extract_story_record(output.slot, "snes-raw").events[0] == 0x60
    assert {
        item["item_id"]: item["count"]
        for item in inspect_inventory(output.slot, "snes-raw")["ordinary"]
    } == {
        item["item_id"]: item["count"]
        for item in inspect_inventory(source.slot, "ds-raw")["ordinary"]
    }
    report = json.loads(report_path.read_text())["story"]
    assert report["delta"]["verdict"] == "admissible"
    assert "Separate sidecar-backed summit" in report["delta"]["verdict_rule"]


@pytest.mark.parametrize("fmt", FORMATS)
def test_summit_library_accepts_ds_wrapper_export_identity(fmt: StoryFormat) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    field = "source_format" if fmt == "ds-raw" else "target_format"
    export = replace(export, **{field: "ds-dsv"})
    plan = _plan(source, template, baseline, export)
    output = Save(write_checked(plan, template), fmt, TEMPLATE_SLOT)
    assert extract_story_record(output.slot, fmt).events[0] == 0x60


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("unsupported_format", ["ds", "ds-unknown", "snes-dsv"])
def test_summit_wrapper_normalization_refuses_unsupported_formats(
    fmt: StoryFormat, unsupported_format: str
) -> None:
    source, _, template, baseline, export = _fixture(fmt)
    field = "source_format" if fmt == "ds-raw" else "target_format"
    export = replace(export, **{field: unsupported_format})
    assert_rejected(
        _plan(source, template, baseline, export), template, "export direction, slots or profile"
    )
