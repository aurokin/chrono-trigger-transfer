from __future__ import annotations

import pytest

from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite, PlanMeta
from saveconv.core.plans.merge import merge_plans
from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_DS_SAFE_V1,
    CHRONO_TRIGGER_SNES_SAFE_V1,
    CapabilityProfile,
)
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.characters import CharactersPlanner
from saveconv.games.chrono_trigger.planners.common import exact_write_plan, preserve_target_plan
from saveconv.games.chrono_trigger.planners.inventory import InventoryPlanner
from saveconv.games.chrono_trigger.planners.names import NamesPlanner
from saveconv.games.chrono_trigger.planners.party import PartyPlanner
from saveconv.games.chrono_trigger.planners.profiled import build_profiled_plan
from saveconv.games.chrono_trigger.planners.progress import ProgressPlanner
from saveconv.games.chrono_trigger.planners.resources import ResourcesPlanner


def _make_source_ir() -> ChronoTriggerIr:
    return ChronoTriggerIr(
        meta={
            "game": "chrono-trigger",
            "source": {"format": "snes-raw", "slot": 0, "region": None},
            "parser_version": "v1",
            "checksum_valid": True,
            "warnings": [],
        },
        canonical={
            "names": {
                "characters": {
                    "Crono": "CRONO",
                    "Marle": "MARLE",
                    "Lucca": "LUCCA",
                    "Robo": "ROBO",
                    "Frog": "FROG",
                    "Ayla": "AYLA",
                    "Magus": "MAGUS",
                },
                "epoch": "Epoch",
            },
            "resources": {
                "gold": 12345,
                "save_count": 7,
                "silver_points": 15,
                "cat_food": 0,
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
                "mapping_ready": False,
            },
            "progress": {
                "timer": None,
                "world": None,
                "position": None,
                "story_state": None,
            },
        },
        native={
            "source": {
                "format_specific": {},
                "offsets": {},
                "raw_checksum": {"expected": 0, "actual": 0},
            },
            "target_templates": {},
        },
        confidence={
            "canonical.names": "confirmed",
            "canonical.party.active": "provisional",
        },
        opaque={"notes": [], "unknown_regions": []},
    )


def _profile_with(*field_groups: str) -> CapabilityProfile:
    return CapabilityProfile(
        profile_id="chrono_trigger.ds.test_profile",
        game="chrono-trigger",
        target_format="ds-raw",
        write_enabled_field_groups=frozenset(field_groups),
        description="test profile",
    )


def test_names_planner_emits_character_and_epoch_writes() -> None:
    plan = NamesPlanner().build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ("names",)
    assert len(plan.writes) == 8
    assert plan.writes[0].field == "canonical.names.characters.Crono"
    assert plan.writes[-1].field == "canonical.names.epoch"


def test_resources_planner_emits_gold_and_save_count_writes() -> None:
    plan = ResourcesPlanner().build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ("resources",)
    assert [write.field for write in plan.writes] == [
        "canonical.resources.gold",
        "canonical.resources.save_count",
    ]


def test_resources_planner_preserves_target_when_confirmed_fields_are_absent() -> None:
    source = _make_source_ir()
    source.canonical["resources"]["gold"] = None
    source.canonical["resources"]["save_count"] = None

    plan = ResourcesPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ()
    assert plan.writes == ()
    assert plan.preserved_target_features[0].field == "canonical.resources"
    assert plan.issues[0].classification == "preserve_target"


def test_party_planner_stays_blocked_even_when_profile_allows_it() -> None:
    plan = PartyPlanner().build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=_profile_with("party"),
        policy=compatible_policy(),
    )

    assert plan.blocked_field_groups[0].group == "party"
    assert "CT-009" in plan.blocked_field_groups[0].reason


def test_unverified_field_group_planners_block_cleanly() -> None:
    source = _make_source_ir()
    policy = compatible_policy()

    characters_plan = CharactersPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=policy,
    )
    inventory_plan = InventoryPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=policy,
    )
    progress_plan = ProgressPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=policy,
    )

    assert characters_plan.blocked_field_groups[0].group == "characters"
    assert inventory_plan.blocked_field_groups[0].group == "inventory"
    assert progress_plan.blocked_field_groups[0].group == "progress"


def test_planners_block_when_profile_disallows_field_group() -> None:
    names_plan = NamesPlanner().build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=CHRONO_TRIGGER_SNES_SAFE_V1,
        policy=compatible_policy(),
    )
    resources_plan = ResourcesPlanner().build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=CHRONO_TRIGGER_SNES_SAFE_V1,
        policy=compatible_policy(),
    )

    assert names_plan.blocked_field_groups[0].group == "names"
    assert "target profile does not allow names writes" in names_plan.warnings
    assert resources_plan.blocked_field_groups[0].group == "resources"
    assert "target profile does not allow resources writes" in resources_plan.warnings


@pytest.mark.parametrize(
    ("planner", "message"),
    [
        (NamesPlanner(), "names planner expects ChronoTriggerIr source"),
        (ResourcesPlanner(), "resources planner expects ChronoTriggerIr source"),
        (PartyPlanner(), "party planner expects ChronoTriggerIr source"),
        (CharactersPlanner(), "characters planner expects ChronoTriggerIr source"),
        (InventoryPlanner(), "inventory planner expects ChronoTriggerIr source"),
        (ProgressPlanner(), "progress planner expects ChronoTriggerIr source"),
    ],
)
def test_planners_reject_non_ir_sources(planner: object, message: str) -> None:
    with pytest.raises(TypeError, match=message):
        planner.build_plan(  # type: ignore[attr-defined]
            source=object(),
            source_slot=0,
            target=None,
            target_slot=1,
            profile=CHRONO_TRIGGER_DS_SAFE_V1,
            policy=compatible_policy(),
        )


def test_merge_plans_rejects_mismatched_meta() -> None:
    first = NamesPlanner().build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )
    mismatched_meta = PlanMeta(
        game="chrono-trigger",
        source_format="ds-raw",
        target_format="ds-raw",
        target_profile="chrono_trigger.ds.safe_v1",
        source_slot=0,
        target_slot=1,
    )
    second = ConversionPlan(meta=mismatched_meta)

    with pytest.raises(ValueError, match="different meta"):
        merge_plans(first.meta, first, second)


def test_merge_plans_deduplicates_owned_field_groups_in_first_seen_order() -> None:
    meta = PlanMeta(
        game="chrono-trigger",
        source_format="snes-raw",
        target_format="ds-raw",
        target_profile="chrono_trigger.ds.safe_v1",
        source_slot=0,
        target_slot=1,
    )
    first = exact_write_plan(
        meta,
        field_group="names",
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.names.characters.Crono",
                offset=0,
                length=10,
                encoding="shift_jis",
                planner="names",
                value_preview="CRONO",
            ),
        ),
    )
    second = exact_write_plan(
        meta,
        field_group="names",
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.names.epoch",
                offset=10,
                length=10,
                encoding="shift_jis",
                planner="names",
                value_preview="Epoch",
            ),
        ),
    )

    merged = merge_plans(meta, first, second)

    assert merged.owned_field_groups == ("names",)
    assert [write.field for write in merged.writes] == [
        "canonical.names.characters.Crono",
        "canonical.names.epoch",
    ]


def test_helper_plans_preserve_expected_metadata() -> None:
    meta = PlanMeta(
        game="chrono-trigger",
        source_format="snes-raw",
        target_format="ds-raw",
        target_profile="chrono_trigger.ds.safe_v1",
        source_slot=0,
        target_slot=1,
    )

    exact_plan = exact_write_plan(
        meta,
        field_group="names",
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.names.epoch",
                offset=0,
                length=10,
                encoding="shift_jis",
                planner="names",
                value_preview="Epoch",
            ),
        ),
    )
    preserve_plan = preserve_target_plan(
        meta,
        field_group="resources",
        field="canonical.resources",
        reason="source resources are absent; preserve target/template values",
    )

    assert exact_plan.owned_field_groups == ("names",)
    assert exact_plan.writes[0].field == "canonical.names.epoch"
    assert preserve_plan.issues[0].default_action == "preserve_target"
    assert preserve_plan.preserved_target_features[0].class_ == "preserve_target"


def test_build_profiled_plan_merges_owned_and_blocked_groups() -> None:
    plan = build_profiled_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ("names", "resources")
    assert [blocked.group for blocked in plan.blocked_field_groups] == [
        "party",
        "characters",
        "inventory",
        "progress",
    ]
    assert any(write.field == "canonical.names.epoch" for write in plan.writes)
    assert any(write.field == "canonical.resources.gold" for write in plan.writes)
