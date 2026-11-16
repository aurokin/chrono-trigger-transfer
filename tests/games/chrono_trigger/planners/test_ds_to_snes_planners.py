from __future__ import annotations

import pytest

from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_SNES_DEFAULT,
    CapabilityProfile,
)
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.ds_to_snes import (
    ReverseNamesPlanner,
    ReversePartyPlanner,
    ReverseProgressPlanner,
    ReverseResourcesPlanner,
    build_ds_to_snes_plan,
)
from saveconv.games.chrono_trigger.planners.reverse_inventory import ReverseInventoryPlanner


def _make_source_ir() -> ChronoTriggerIr:
    return ChronoTriggerIr(
        meta={
            "game": "chrono-trigger",
            "source": {"format": "ds-raw", "slot": 0, "region": None},
            "parser_version": "v1",
            "checksum_valid": True,
            "warnings": [],
        },
        canonical={
            "names": {
                "characters": {
                    "Crono": "Crono",
                    "Marle": "Marle",
                    "Lucca": "Lucca",
                    "Robo": "Robo",
                    "Frog": "Frog",
                    "Ayla": "Ayla",
                    "Magus": "Magus",
                },
                "epoch": "Epoch",
            },
            "resources": {
                "gold": 12345,
                "save_count": 7,
                "silver_points": 9,
                "cat_food": 1,
            },
            "party": {"active": ["Crono", "Marle", "Lucca"]},
            "characters": {
                "Crono": {},
                "Marle": {},
                "Lucca": {},
                "Robo": {},
                "Frog": {},
                "Ayla": {},
                "Magus": {},
            },
            "inventory": {
                "native_items": [],
                "canonical_items": [],
                "mapping_ready": True,
            },
            "progress": {
                "timer": {"seconds": 123},
                "world": {"map_id": 464},
                "position": {"x": 24, "y": 22},
                "story_state": None,
            },
        },
        native={
            "source": {"format_specific": {}, "offsets": {}, "raw_checksum": {}},
            "target_templates": {},
        },
        confidence={
            "canonical.names": "confirmed",
            "canonical.party.active": "confirmed",
            "canonical.progress.timer": "confirmed",
        },
        opaque={"notes": [], "unknown_regions": []},
    )


def test_reverse_names_planner_rejects_non_ir_and_blocked_states() -> None:
    planner = ReverseNamesPlanner()
    with pytest.raises(TypeError, match="ChronoTriggerIr source"):
        planner.build_plan(
            source=object(),
            source_slot=0,
            target=None,
            target_slot=1,
            profile=REPORT_TEST_PROFILE,
            policy=compatible_policy(),
        )

    blocked_by_profile = planner.build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=EMPTY_SNES_PROFILE,
        policy=compatible_policy(),
    )
    assert blocked_by_profile.blocked_field_groups[0].group == "names"

    unconfirmed = _make_source_ir()
    unconfirmed.confidence["canonical.names"] = "provisional"
    blocked_by_confidence = planner.build_plan(
        source=unconfirmed,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=REPORT_TEST_PROFILE,
        policy=compatible_policy(),
    )
    assert blocked_by_confidence.blocked_field_groups[0].group == "names"

    incomplete = _make_source_ir()
    incomplete.canonical["names"]["epoch"] = None
    blocked_incomplete = planner.build_plan(
        source=incomplete,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=REPORT_TEST_PROFILE,
        policy=compatible_policy(),
    )
    assert blocked_incomplete.blocked_field_groups[0].group == "names"


def test_reverse_resources_planner_handles_blocked_empty_and_lossy_values() -> None:
    planner = ReverseResourcesPlanner()
    with pytest.raises(TypeError, match="ChronoTriggerIr source"):
        planner.build_plan(
            source=object(),
            source_slot=0,
            target=None,
            target_slot=1,
            profile=REPORT_TEST_PROFILE,
            policy=compatible_policy(),
        )

    blocked_by_profile = planner.build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=EMPTY_SNES_PROFILE,
        policy=compatible_policy(),
    )
    assert blocked_by_profile.blocked_field_groups[0].group == "resources"

    empty = _make_source_ir()
    empty.canonical["resources"] = {
        "gold": None,
        "save_count": None,
        "silver_points": None,
        "cat_food": None,
    }
    blocked_empty = planner.build_plan(
        source=empty,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=REPORT_TEST_PROFILE,
        policy=compatible_policy(),
    )
    assert blocked_empty.blocked_field_groups[0].group == "resources"

    lossy = _make_source_ir()
    lossy.canonical["resources"]["gold"] = 0xFFFFFF + 5
    lossy.canonical["resources"]["save_count"] = 0xFF + 3
    plan = planner.build_plan(
        source=lossy,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=REPORT_TEST_PROFILE,
        policy=compatible_policy(),
    )
    assert [issue.field for issue in plan.issues] == [
        "canonical.resources.silver_points",
        "canonical.resources.cat_food",
    ]
    assert [issue.default_action for issue in plan.issues] == [
        "preserve_target",
        "preserve_target",
    ]
    assert all(issue.sidecar_key is None for issue in plan.issues)
    assert all("mapped in both formats" in issue.message for issue in plan.issues)
    assert [feature.field for feature in plan.preserved_target_features] == [
        "canonical.resources.silver_points",
        "canonical.resources.cat_food",
    ]
    assert [loss.field for loss in plan.losses] == [
        "canonical.resources.gold",
        "canonical.resources.save_count",
    ]


def test_reverse_party_planner_handles_blocked_cases_and_unknown_names() -> None:
    planner = ReversePartyPlanner()
    with pytest.raises(TypeError, match="ChronoTriggerIr source"):
        planner.build_plan(
            source=object(),
            source_slot=0,
            target=None,
            target_slot=1,
            profile=REPORT_TEST_PROFILE,
            policy=compatible_policy(),
        )

    blocked_by_profile = planner.build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=EMPTY_SNES_PROFILE,
        policy=compatible_policy(),
    )
    assert blocked_by_profile.blocked_field_groups[0].group == "party"

    unconfirmed = _make_source_ir()
    unconfirmed.confidence["canonical.party.active"] = "provisional"
    blocked_by_confidence = planner.build_plan(
        source=unconfirmed,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=REPORT_TEST_PROFILE,
        policy=compatible_policy(),
    )
    assert blocked_by_confidence.blocked_field_groups[0].group == "party"

    too_many = _make_source_ir()
    too_many.canonical["party"]["active"] = ["Crono", "Marle", "Lucca", "Frog"]
    blocked_too_many = planner.build_plan(
        source=too_many,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=REPORT_TEST_PROFILE,
        policy=compatible_policy(),
    )
    assert blocked_too_many.blocked_field_groups[0].group == "party"

    unknown_name = _make_source_ir()
    unknown_name.canonical["party"]["active"] = ["Crono", "Unknown"]
    blocked_unknown = planner.build_plan(
        source=unknown_name,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=REPORT_TEST_PROFILE,
        policy=compatible_policy(),
    )
    assert blocked_unknown.blocked_field_groups[0].group == "party"


def test_reverse_progress_planner_handles_blocked_missing_and_lossy_timer() -> None:
    planner = ReverseProgressPlanner()
    with pytest.raises(TypeError, match="ChronoTriggerIr source"):
        planner.build_plan(
            source=object(),
            source_slot=0,
            target=None,
            target_slot=1,
            profile=REPORT_TEST_PROFILE,
            policy=compatible_policy(),
        )

    blocked_by_profile = planner.build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=EMPTY_SNES_PROFILE,
        policy=compatible_policy(),
    )
    assert blocked_by_profile.blocked_field_groups[0].group == "progress"

    unconfirmed = _make_source_ir()
    unconfirmed.confidence["canonical.progress.timer"] = "unknown"
    blocked_by_confidence = planner.build_plan(
        source=unconfirmed,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=REPORT_TEST_PROFILE,
        policy=compatible_policy(),
    )
    assert blocked_by_confidence.blocked_field_groups[0].group == "progress"

    missing_timer = _make_source_ir()
    missing_timer.canonical["progress"]["timer"] = None
    blocked_missing = planner.build_plan(
        source=missing_timer,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=REPORT_TEST_PROFILE,
        policy=compatible_policy(),
    )
    assert blocked_missing.blocked_field_groups[0].group == "progress"

    lossy = _make_source_ir()
    lossy.canonical["progress"]["timer"] = {"seconds": 100 * 3600}
    plan = planner.build_plan(
        source=lossy,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=REPORT_TEST_PROFILE,
        policy=compatible_policy(),
    )
    assert plan.writes[0].field == "canonical.progress.timer"
    assert plan.writes[0].encoding == "snes_timer"
    assert plan.writes[0].value_preview == 359999
    assert plan.writes[0].length == 7
    assert [loss.field for loss in plan.losses] == ["canonical.progress.timer"]
    assert [issue.field for issue in plan.issues] == [
        "canonical.progress.world",
        "canonical.progress.position",
    ]
    assert [issue.default_action for issue in plan.issues] == ["blocked", "blocked"]
    assert plan.assumptions[0].field == "canonical.progress.timer"

    story_only = _make_source_ir()
    story_only.canonical["progress"]["world"] = None
    story_only.canonical["progress"]["position"] = None
    story_only.canonical["progress"]["story_state"] = {"chapter": "late_open_hub"}
    story_plan = planner.build_plan(
        source=story_only,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=REPORT_TEST_PROFILE,
        policy=compatible_policy(),
    )
    assert [issue.field for issue in story_plan.issues] == ["canonical.progress.story_state"]
    assert story_plan.issues[0].default_action == "blocked"
    assert story_plan.issues[0].sidecar_key == "progress.story_state"


def test_build_ds_to_snes_plan_marks_warning_and_blocked_groups() -> None:
    plan = build_ds_to_snes_plan(
        source=_make_source_ir(),
        source_slot=0,
        profile=REPORT_TEST_PROFILE,
        policy=compatible_policy(),
    )

    assert {item.group for item in plan.blocked_field_groups} == {"characters", "inventory"}
    assert [issue.field for issue in plan.issues if issue.field_group == "characters"] == [None]
    assert [issue.field for issue in plan.issues if issue.field_group == "inventory"] == [None]


def _inventory_plan(source: object, target: object) -> ConversionPlan:
    return ReverseInventoryPlanner().build_plan(
        source=source,
        source_slot=0,
        target=target,
        target_slot=1,
        profile=CHRONO_TRIGGER_SNES_DEFAULT,
        policy=compatible_policy(),
    )


def test_reverse_inventory_replaces_shared_bag_preserves_keys_and_reports_losses() -> None:
    source = _make_source_ir()
    target = _make_source_ir()
    source.canonical["inventory"]["native_items"] = [
        {"category": "weapon", "ds_id": 0x0002, "count": 3},
        {"category": "consumable", "ds_id": 0x4001, "count": 70},
        {"category": "consumable", "ds_id": 0x4001, "count": 40},
        {"category": "weapon", "ds_id": 0x0060, "count": 2},
        {"category": "key_item", "ds_id": 0x5001, "count": 1},
        {"category": "key_item", "ds_id": 0x5007, "count": 1},
        {"category": "weapon", "ds_id": 0x00FF, "count": 1},
    ]
    target.canonical["inventory"]["native_items"] = [
        {"snes_id": 0x03, "count": 8},
        {"snes_id": 0xD6, "count": 1},
        {"snes_id": 0xF0, "count": 5},
    ]
    plan = _inventory_plan(source, target)
    values = {write.offset: write.value_preview for write in plan.writes}
    assert plan.owned_field_groups == ("inventory",)
    assert len(plan.writes) == 512
    assert [values[i] for i in range(5)] == [0x02, 0xBD, 0xD6, 0xF0, 0]
    assert [values[0x100 + i] for i in range(5)] == [3, 99, 1, 5, 0]
    assert values[0xFF] == values[0x1FF] == 0
    assert len(plan.losses) == 4
    # A DS-only weapon is reported and captured for the return trip.
    assert (plan.losses[0].field, plan.losses[0].source_value) == (
        "canonical.inventory.ds_only[0x0060]",
        2,
    )
    assert [(c.field, c.original_value) for c in plan.sidecar_captures] == [
        ("canonical.inventory.ds_only[0x0060]", 2)
    ]
    assert plan.losses[1].written_value == 0
    # An unknown ID has no confirmed restoration mapping, unlike the DS-only weapon.
    assert "no confirmed SNES equivalent" in plan.losses[2].reason
    assert plan.losses[3].source_value == 110
    assert plan.losses[3].written_value == 99
    assert len(plan.issues) == 4
    assert plan.preserved_target_features


@pytest.mark.parametrize(
    "bad_item",
    [
        "bad",
        {"ds_id": "bad", "count": 1},
        {"ds_id": 0x0001, "count": "bad"},
        {"category": "weapon", "ds_id": 0x0001, "count": 0},
        {"category": "weapon", "ds_id": 0x0101, "count": 1},
        {"category": "weapon", "ds_id": 0x1001, "count": 1},
        {"category": "unknown", "ds_id": 0x0001, "count": 1},
    ],
)
def test_reverse_inventory_rejects_malformed_source(bad_item: object) -> None:
    source = _make_source_ir()
    source.canonical["inventory"]["native_items"] = [bad_item]
    plan = _inventory_plan(source, _make_source_ir())
    assert plan.writes == ()
    assert "malformed inventory" in plan.blocked_field_groups[0].reason


def test_reverse_inventory_requires_decoded_source_and_template() -> None:
    source = _make_source_ir()
    with pytest.raises(TypeError, match="ChronoTriggerIr source"):
        _inventory_plan(object(), source)
    assert _inventory_plan(source, None).blocked_field_groups
    target = _make_source_ir()
    target.canonical["inventory"]["mapping_ready"] = False
    assert _inventory_plan(source, target).blocked_field_groups
    source.canonical["inventory"]["mapping_ready"] = False
    assert "source inventory" in _inventory_plan(source, target).blocked_field_groups[0].reason


def test_reverse_inventory_rejects_malformed_target_and_capacity_overflow() -> None:
    source = _make_source_ir()
    target = _make_source_ir()
    target.canonical["inventory"]["native_items"] = [{"snes_id": 0x100, "count": 1}]
    assert "malformed" in _inventory_plan(source, target).blocked_field_groups[0].reason
    target.canonical["inventory"]["native_items"] = [{"snes_id": 0xD6, "count": 1}] * 256
    source.canonical["inventory"]["native_items"] = [
        {"category": "weapon", "ds_id": 0x0002, "count": 1},
    ]
    plan = _inventory_plan(source, target)
    assert not plan.writes
    assert "capacity" in plan.blocked_field_groups[0].reason


EMPTY_SNES_PROFILE = CapabilityProfile(
    profile_id="test.empty.snes", game="chrono-trigger", target_format="snes-raw",
    write_enabled_field_groups=frozenset(), description="Empty test ownership",
)


REPORT_TEST_PROFILE = CapabilityProfile(
    profile_id="test.report.snes", game="chrono-trigger", target_format="snes-raw",
    write_enabled_field_groups=frozenset({"names", "resources", "party", "progress"}),
    description="Restricted planner test ownership",
)
