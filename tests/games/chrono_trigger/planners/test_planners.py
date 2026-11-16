from __future__ import annotations

from dataclasses import replace
from typing import cast

import pytest

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanMeta,
    SidecarPlan,
)
from saveconv.core.plans.merge import merge_plans
from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_DS_DEFAULT,
    CapabilityProfile,
)
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters.ds import PARTY_OFFSET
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
            "canonical.party.active": "confirmed",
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


def _make_target_inventory_ir() -> ChronoTriggerIr:
    target = _make_source_ir()
    target.meta["source"]["format"] = "ds-raw"
    target.canonical["inventory"] = {
        "native_items": [
            {"category": "weapon", "ds_id": 0x0001, "count": 1},
            {"category": "consumable", "ds_id": 0x4001, "count": 3},
            {"category": "consumable", "ds_id": 0x4090, "count": 1},
        ],
        "canonical_items": [],
        "mapping_ready": True,
    }
    return target


def test_names_planner_emits_character_and_epoch_writes() -> None:
    plan = NamesPlanner().build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=MINIMAL_DS_PROFILE,
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ("names",)
    assert len(plan.writes) == 8
    assert plan.writes[0].field == "canonical.names.characters.Crono"
    assert plan.writes[-1].field == "canonical.names.epoch"


def test_names_planner_preserves_target_when_names_are_unconfirmed_or_incomplete() -> None:
    unconfirmed_source = _make_source_ir()
    unconfirmed_source.confidence["canonical.names"] = "unknown"
    incomplete_source = _make_source_ir()
    incomplete_source.canonical["names"]["characters"]["Crono"] = None

    unconfirmed_plan = NamesPlanner().build_plan(
        source=unconfirmed_source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=MINIMAL_DS_PROFILE,
        policy=compatible_policy(),
    )
    incomplete_plan = NamesPlanner().build_plan(
        source=incomplete_source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=MINIMAL_DS_PROFILE,
        policy=compatible_policy(),
    )

    assert unconfirmed_plan.writes == ()
    assert incomplete_plan.writes == ()
    assert unconfirmed_plan.preserved_target_features[0].field == "canonical.names"
    assert incomplete_plan.preserved_target_features[0].field == "canonical.names"


def test_resources_planner_emits_gold_and_save_count_writes() -> None:
    plan = ResourcesPlanner().build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=MINIMAL_DS_PROFILE,
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ("resources",)
    assert [write.field for write in plan.writes] == [
        "canonical.resources.gold",
        "canonical.resources.save_count",
    ]
    assert [feature.field for feature in plan.preserved_target_features] == [
        "canonical.resources.silver_points",
        "canonical.resources.cat_food",
    ]


def test_resources_planner_reports_preserved_unsupported_fields_without_writes() -> None:
    source = _make_source_ir()
    source.canonical["resources"]["gold"] = None
    source.canonical["resources"]["save_count"] = None

    plan = ResourcesPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=MINIMAL_DS_PROFILE,
        policy=compatible_policy(),
    )

    assert plan.writes == ()
    assert plan.preserved_target_features[0].field == "canonical.resources"
    assert [feature.field for feature in plan.preserved_target_features[1:]] == [
        "canonical.resources.silver_points",
        "canonical.resources.cat_food",
    ]


def test_resources_planner_skips_absent_unsupported_fields() -> None:
    source = _make_source_ir()
    source.canonical["resources"]["cat_food"] = None

    plan = ResourcesPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=MINIMAL_DS_PROFILE,
        policy=compatible_policy(),
    )

    assert [feature.field for feature in plan.preserved_target_features] == [
        "canonical.resources.silver_points",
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
        profile=MINIMAL_DS_PROFILE,
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ()
    assert plan.writes == ()
    assert plan.preserved_target_features[0].field == "canonical.resources"
    assert plan.issues[0].classification == "preserve_target"


def test_party_planner_emits_verified_party_writes() -> None:
    target = _make_source_ir()
    target.meta["source"]["format"] = "ds-raw"
    plan = PartyPlanner().build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=target,
        target_slot=1,
        profile=_profile_with("party"),
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ("party",)
    assert [write.field for write in plan.writes] == [
        "canonical.party.active[0]",
        "canonical.party.active[1]",
        "canonical.party.active[2]",
    ]
    assert [write.offset for write in plan.writes] == [
        PARTY_OFFSET,
        PARTY_OFFSET + 1,
        PARTY_OFFSET + 2,
    ]
    assert [write.encoding for write in plan.writes] == ["u8", "u8", "u8"]
    assert [write.value_preview for write in plan.writes] == [0, 1, 2]


def test_party_planner_emits_verified_party_writes_for_full_roster_trio() -> None:
    source = _make_source_ir()
    source.canonical["party"]["active"] = ["Robo", "Ayla", "Magus"]

    target = _make_source_ir()
    target.meta["source"]["format"] = "ds-raw"
    target.canonical["party"]["active"] = ["Magus", "Ayla", "Robo"]
    plan = PartyPlanner().build_plan(
        source=source,
        source_slot=0,
        target=target,
        target_slot=1,
        profile=_profile_with("party"),
        policy=compatible_policy(),
    )

    assert [write.value_preview for write in plan.writes] == [3, 5, 6]


def test_party_planner_preserves_target_when_party_is_unconfirmed() -> None:
    source = _make_source_ir()
    source.confidence["canonical.party.active"] = "provisional"

    plan = PartyPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=_profile_with("party"),
        policy=compatible_policy(),
    )

    assert plan.writes == ()
    assert plan.preserved_target_features[0].field == "canonical.party.active"


def test_unverified_field_group_planners_block_cleanly() -> None:
    source = _make_source_ir()
    policy = compatible_policy()

    characters_plan = CharactersPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=MINIMAL_DS_PROFILE,
        policy=policy,
    )
    inventory_plan = InventoryPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=MINIMAL_DS_PROFILE,
        policy=policy,
    )
    progress_plan = ProgressPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=MINIMAL_DS_PROFILE,
        policy=policy,
    )

    assert characters_plan.blocked_field_groups[0].group == "characters"
    assert inventory_plan.blocked_field_groups[0].group == "inventory"
    assert progress_plan.blocked_field_groups[0].group == "progress"


def test_characters_planner_blocks_when_character_fields_are_unconfirmed() -> None:
    plan = CharactersPlanner().build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=_profile_with("characters"),
        policy=compatible_policy(),
    )

    assert plan.blocked_field_groups[0].group == "characters"
    assert "not confirmed" in plan.blocked_field_groups[0].reason


def test_characters_planner_emits_verified_stat_and_equipment_writes() -> None:
    source = _make_source_ir()
    source.confidence["canonical.characters.stats"] = "confirmed"
    source.confidence["canonical.characters.equipment"] = "confirmed"
    for field in (
        "level",
        "exp",
        "next_level_exp",
        "current_hp",
        "max_hp",
        "base_max_hp",
        "current_mp",
        "max_mp",
    ):
        source.confidence[f"canonical.characters.{field}"] = "confirmed"
    source.canonical["characters"]["Crono"] = {
        "level": 12,
        "exp": 34567,
        "next_level_exp": 123,
        "current_hp": 222,
        "max_hp": 250,
        "base_max_hp": 200,
        "current_mp": 18,
        "max_mp": 24,
        "stats": {
            "base_power": 10,
            "base_stamina": 11,
            "base_speed": 12,
            "base_magic": 13,
            "base_hit": 14,
            "base_evade": None,
            "current_power": 16,
            "current_stamina": 17,
            "current_speed": 18,
            "current_magic": 19,
            "current_hit": 20,
            "current_evade": None,
        },
        "equipment": {
            "weapon": 0x01,
            "helmet": 0,
            "armor": 0x5B,
            "accessory": 0x95,
        },
    }
    source.canonical["characters"]["Magus"] = {
        "equipment": {"weapon": 0x1B, "helmet": 0, "armor": 0, "accessory": 0}
    }

    plan = CharactersPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=_profile_with("characters"),
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ("characters",)
    assert any(write.field == "canonical.characters.Crono.level" for write in plan.writes)
    assert any(write.field == "canonical.characters.Crono.base_max_hp" for write in plan.writes)
    assert any(
        write.field == "canonical.characters.Crono.equipment.weapon"
        and write.value_preview == 0x0001
        for write in plan.writes
    )
    assert any(
        write.field == "canonical.characters.Crono.equipment.armor"
        and write.value_preview == 0x1001
        for write in plan.writes
    )
    assert any(
        write.field == "canonical.characters.Crono.equipment.accessory"
        and write.value_preview == 0x3001
        for write in plan.writes
    )
    writes_by_field = {write.field: write for write in plan.writes}
    level_write = writes_by_field["canonical.characters.Crono.level"]
    assert (level_write.offset, level_write.length, level_write.encoding) == (0x475, 1, "u8")
    expected_resources = {
        "current_hp": (0x466, 222),
        "max_hp": (0x464, 250),
        "current_mp": (0x46A, 18),
        "max_mp": (0x468, 24),
    }
    for field, (offset, value) in expected_resources.items():
        write = writes_by_field[f"canonical.characters.Crono.{field}"]
        assert (write.offset, write.length, write.encoding, write.value_preview) == (
            offset,
            2,
            "u16le",
            value,
        )
    assert writes_by_field["canonical.characters.Crono.stats.base_hit"].offset == 0x472
    assert writes_by_field["canonical.characters.Crono.stats.current_hit"].offset == 0x4A4
    assert writes_by_field["canonical.characters.Crono.exp"].value_preview == 34567
    assert writes_by_field["canonical.characters.Crono.next_level_exp"].value_preview == 123
    assert any(loss.field == "canonical.characters.Magus.equipment.weapon" for loss in plan.losses)
    assert any(
        issue.field == "canonical.characters.Magus" and issue.classification == "blocked"
        for issue in plan.issues
    )


def test_inventory_planner_blocks_when_mapping_is_not_ready_even_if_enabled() -> None:
    plan = InventoryPlanner().build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=_profile_with("inventory"),
        policy=compatible_policy(),
    )

    assert plan.blocked_field_groups[0].group == "inventory"
    assert "source inventory mapping is not ready" in plan.blocked_field_groups[0].reason


def test_inventory_planner_blocks_when_target_mapping_is_not_ready() -> None:
    source = _make_source_ir()
    source.canonical["inventory"]["mapping_ready"] = True
    target = _make_target_inventory_ir()
    target.canonical["inventory"]["mapping_ready"] = False

    plan = InventoryPlanner().build_plan(
        source=source,
        source_slot=0,
        target=target,
        target_slot=1,
        profile=_profile_with("inventory"),
        policy=compatible_policy(),
    )

    assert plan.blocked_field_groups[0].group == "inventory"
    assert "decoded target template inventory" in plan.blocked_field_groups[0].reason
    assert plan.losses == ()
    assert plan.preserved_target_features == ()


def test_inventory_planner_blocks_when_target_inventory_decode_is_malformed() -> None:
    source = _make_source_ir()
    source.canonical["inventory"]["mapping_ready"] = True
    source.canonical["inventory"]["native_items"] = cast(
        list[object], [{"snes_id": 0xBD, "count": 1}]
    )
    target = _make_target_inventory_ir()
    target.canonical["inventory"]["native_items"] = [object()]

    plan = InventoryPlanner().build_plan(
        source=source,
        source_slot=0,
        target=target,
        target_slot=1,
        profile=_profile_with("inventory"),
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ()
    assert plan.writes == ()
    assert plan.blocked_field_groups[0].group == "inventory"
    assert "target DS inventory decode is malformed" in plan.blocked_field_groups[0].reason


def test_inventory_planner_blocks_when_target_inventory_entry_types_are_malformed() -> None:
    source = _make_source_ir()
    source.canonical["inventory"]["mapping_ready"] = True
    source.canonical["inventory"]["native_items"] = cast(
        list[object], [{"snes_id": 0xBD, "count": 1}]
    )
    target = _make_target_inventory_ir()
    target.canonical["inventory"]["native_items"] = [
        {"category": 7, "ds_id": 0x0001, "count": 1},
    ]

    plan = InventoryPlanner().build_plan(
        source=source,
        source_slot=0,
        target=target,
        target_slot=1,
        profile=_profile_with("inventory"),
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ()
    assert plan.writes == ()
    assert "target DS inventory decode is malformed" in plan.blocked_field_groups[0].reason


def test_inventory_planner_blocks_when_target_inventory_entry_values_are_invalid() -> None:
    source = _make_source_ir()
    source.canonical["inventory"]["mapping_ready"] = True
    source.canonical["inventory"]["native_items"] = cast(
        list[object], [{"snes_id": 0xBD, "count": 1}]
    )
    target = _make_target_inventory_ir()
    target.canonical["inventory"]["native_items"] = [
        {"category": "weapon", "ds_id": 0, "count": 1},
    ]

    plan = InventoryPlanner().build_plan(
        source=source,
        source_slot=0,
        target=target,
        target_slot=1,
        profile=_profile_with("inventory"),
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ()
    assert plan.writes == ()
    assert "target DS inventory decode is malformed" in plan.blocked_field_groups[0].reason


def test_inventory_planner_emits_preserved_and_zero_fill_writes_for_empty_source_inventory() -> (
    None
):
    source = _make_source_ir()
    source.canonical["inventory"]["mapping_ready"] = True

    plan = InventoryPlanner().build_plan(
        source=source,
        source_slot=0,
        target=_make_target_inventory_ir(),
        target_slot=1,
        profile=_profile_with("inventory"),
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ("inventory",)
    assert plan.blocked_field_groups == ()
    assert any(
        feature.field == "canonical.inventory.weapon[0x0001]"
        for feature in plan.preserved_target_features
    )
    assert any(
        write.field == "canonical.inventory.weapon[0].ds_id" and write.value_preview == 0x0001
        for write in plan.writes
    )
    assert any(
        write.field == "canonical.inventory.consumable[0].ds_id" and write.value_preview == 0x4001
        for write in plan.writes
    )
    assert not any(".key_item[" in write.field for write in plan.writes)


@pytest.mark.parametrize(
    ("source_count", "target_counts", "expected_loss_count"),
    [(1, [], 0), (5, [1, 2], 3), (3, [1, 2], None)],
)
def test_inventory_planner_preserves_template_keys_with_story_state(
    source_count: int, target_counts: list[int], expected_loss_count: int | None
) -> None:
    source = _make_source_ir()
    source.canonical["inventory"]["mapping_ready"] = True
    source.canonical["inventory"]["native_items"] = [
        {"snes_id": 0xD0, "count": source_count},
        {"snes_id": 0xBD, "count": 7},
    ]
    target = _make_target_inventory_ir()
    target.canonical["inventory"]["native_items"].extend(
        {"category": "key_item", "ds_id": 0x5001, "count": count} for count in target_counts
    )
    target.canonical["inventory"]["native_items"].append(
        {"category": "key_item", "ds_id": 0x5002, "count": 120}
    )

    plan = InventoryPlanner().build_plan(
        source=source,
        source_slot=0,
        target=target,
        target_slot=1,
        profile=_profile_with("inventory"),
        policy=compatible_policy(),
    )

    # No key-array writes means source-only keys cannot be inserted and existing
    # keys cannot be reordered, merged, clamped, or zero-filled.
    assert not any(".key_item[" in write.field for write in plan.writes)
    assert any(
        feature.field == "canonical.inventory.key_item"
        for feature in plan.preserved_target_features
    )
    assert any(
        write.field == "canonical.inventory.consumable[0].count" and write.value_preview == 7
        for write in plan.writes
    )
    key_losses = [loss for loss in plan.losses if ".key_item[" in loss.field]
    if expected_loss_count is None:
        assert key_losses == []
    else:
        assert len(key_losses) == 1
        assert key_losses[0].source_value == {"ds_id": 0x5001, "count": source_count}
        assert key_losses[0].written_value == expected_loss_count
        assert "template story state" in key_losses[0].reason


def test_inventory_planner_preserves_duplicate_shared_target_ids() -> None:
    source = _make_source_ir()
    source.canonical["inventory"] = {
        "native_items": cast(list[object], [{"snes_id": 0xBD, "count": 4}]),
        "canonical_items": [],
        "mapping_ready": True,
    }
    target = _make_target_inventory_ir()
    target.canonical["inventory"]["native_items"] = [
        {"category": "consumable", "ds_id": 0x4001, "count": 2},
        {"category": "consumable", "ds_id": 0x4001, "count": 3},
    ]

    plan = InventoryPlanner().build_plan(
        source=source,
        source_slot=0,
        target=target,
        target_slot=1,
        profile=_profile_with("inventory"),
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ("inventory",)
    assert any(
        issue.field == "canonical.inventory.consumable[0x4001]"
        and issue.classification == "preserve_target"
        and issue.severity == "warning"
        for issue in plan.issues
    )
    assert any(
        feature.field == "canonical.inventory.consumable[0x4001]"
        for feature in plan.preserved_target_features
    )
    assert not any(loss.field == "canonical.inventory.consumable[0x4001]" for loss in plan.losses)
    assert any(
        write.field == "canonical.inventory.consumable[0].count" and write.value_preview == 2
        for write in plan.writes
    )
    assert any(
        write.field == "canonical.inventory.consumable[1].count" and write.value_preview == 3
        for write in plan.writes
    )


def test_inventory_planner_emits_inventory_writes_and_losses() -> None:
    source = _make_source_ir()
    target = _make_target_inventory_ir()
    target.canonical["inventory"]["native_items"] = [
        {"category": "weapon", "ds_id": 0x0001, "count": 1},
        {"category": "consumable", "ds_id": 0x4001, "count": 3},
        *[{"category": "consumable", "ds_id": 0x4100 + index, "count": 1} for index in range(41)],
    ]
    source.canonical["inventory"] = {
        "native_items": cast(
            list[object],
            [
                {"snes_id": 0xBD, "count": 120},
                {"snes_id": 0x1B, "count": 1},
                {"snes_id": 0xBE, "count": 44},
                {"snes_id": 0xBF, "count": 1},
                {"snes_id": 0x02, "count": 1},
            ],
        ),
        "canonical_items": [],
        "mapping_ready": True,
    }
    source.canonical["characters"]["Crono"] = {
        "equipment": {"weapon": 0x02, "helmet": 0, "armor": None, "accessory": 0}
    }

    plan = InventoryPlanner().build_plan(
        source=source,
        source_slot=0,
        target=target,
        target_slot=1,
        profile=_profile_with("inventory"),
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ("inventory",)
    assert plan.blocked_field_groups == ()
    assert any("0x1B" in loss.reason for loss in plan.losses)
    assert any("target category array is full" in loss.reason for loss in plan.losses)
    assert any(
        feature.field == "canonical.inventory.weapon[0x0001]"
        for feature in plan.preserved_target_features
    )
    assert any(
        write.field == "canonical.inventory.consumable[0].count" and write.value_preview == 99
        for write in plan.writes
    )
    assert any("maximum 99" in loss.reason for loss in plan.losses)


def test_inventory_planner_preserves_spares_of_equipped_items() -> None:
    source = _make_source_ir()
    source.canonical["inventory"] = {
        "native_items": cast(
            list[object],
            [
                {"snes_id": 0x01, "count": 3},
                {"snes_id": 0xBD, "count": 2},
            ],
        ),
        "canonical_items": [],
        "mapping_ready": True,
    }
    source.canonical["characters"]["Crono"] = {
        "equipment": {"weapon": 0x01, "helmet": 0, "armor": None, "accessory": 0}
    }
    source.canonical["characters"]["Marle"] = {
        "equipment": {"weapon": 0x01, "helmet": 0, "armor": None, "accessory": 0}
    }

    plan = InventoryPlanner().build_plan(
        source=source,
        source_slot=0,
        target=_make_target_inventory_ir(),
        target_slot=1,
        profile=_profile_with("inventory"),
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ("inventory",)
    assert not any("0x0001" in loss.reason for loss in plan.losses)
    assert any(
        write.field == "canonical.inventory.weapon[0].count" and write.value_preview == 3
        for write in plan.writes
    )


def test_progress_planner_emits_timer_and_preserves_world() -> None:
    source = _make_source_ir()
    source.canonical["progress"] = {
        "timer": {"seconds": 1234},
        "world": {"map_id": 0x4567},
        "position": None,
        "story_state": None,
    }

    plan = ProgressPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=_profile_with("progress"),
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ("progress",)
    assert [write.field for write in plan.writes] == [
        "canonical.progress.timer",
        "canonical.progress.timer_mirror",
    ]
    assert any(
        feature.field == "canonical.progress.world" for feature in plan.preserved_target_features
    )
    assert any(
        feature.field == "canonical.progress.story_state"
        for feature in plan.preserved_target_features
    )


def test_progress_planner_preserves_target_when_progress_fields_are_absent() -> None:
    plan = ProgressPlanner().build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=_profile_with("progress"),
        policy=compatible_policy(),
    )

    assert plan.writes == ()
    assert [feature.field for feature in plan.preserved_target_features] == [
        "canonical.progress.timer",
        "canonical.progress.world",
        "canonical.progress.story_state",
    ]


def test_progress_planner_preserves_target_for_unmapped_position() -> None:
    source = _make_source_ir()
    source.canonical["progress"] = {
        "timer": None,
        "world": None,
        "position": {"x": 0x56, "y": 0x78},
        "story_state": None,
    }

    plan = ProgressPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=_profile_with("progress"),
        policy=compatible_policy(),
    )

    assert any(
        feature.field == "canonical.progress.position" for feature in plan.preserved_target_features
    )
    assert any(
        issue.field == "canonical.progress.position" and issue.classification == "preserve_target"
        for issue in plan.issues
    )


def test_planners_block_when_profile_disallows_field_group() -> None:
    names_plan = NamesPlanner().build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=EMPTY_SNES_PROFILE,
        policy=compatible_policy(),
    )
    resources_plan = ResourcesPlanner().build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=EMPTY_SNES_PROFILE,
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
            profile=MINIMAL_DS_PROFILE,
            policy=compatible_policy(),
        )


def test_merge_plans_rejects_mismatched_meta() -> None:
    first = NamesPlanner().build_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=MINIMAL_DS_PROFILE,
        policy=compatible_policy(),
    )
    mismatched_meta = PlanMeta(
        game="chrono-trigger",
        source_format="ds-raw",
        target_format="ds-raw",
        target_profile="chrono_trigger.ds.default",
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
        target_profile="chrono_trigger.ds.default",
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


def test_merge_plans_preserves_matching_sidecar_and_rejects_conflicts() -> None:
    meta = PlanMeta(
        game="chrono-trigger",
        source_format="snes-raw",
        target_format="ds-raw",
        target_profile="chrono_trigger.ds.default",
        source_slot=0,
        target_slot=1,
    )
    shared_sidecar = SidecarPlan(recommended=True, filename_suffix=".sidecar.json")
    first = ConversionPlan(meta=meta, sidecar=shared_sidecar)
    second = ConversionPlan(meta=meta, sidecar=shared_sidecar)
    conflict = ConversionPlan(
        meta=meta,
        sidecar=SidecarPlan(recommended=True, filename_suffix=".other.json"),
    )

    assert merge_plans(meta, first, second).sidecar == shared_sidecar
    with pytest.raises(ValueError, match="conflicting sidecar"):
        merge_plans(meta, first, conflict)


def test_helper_plans_preserve_expected_metadata() -> None:
    meta = PlanMeta(
        game="chrono-trigger",
        source_format="snes-raw",
        target_format="ds-raw",
        target_profile="chrono_trigger.ds.default",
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
    target = _make_source_ir()
    target.meta["source"]["format"] = "ds-raw"
    plan = build_profiled_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=target,
        target_slot=1,
        profile=MINIMAL_DS_PROFILE,
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ("names", "resources", "party")
    assert [blocked.group for blocked in plan.blocked_field_groups] == [
        "characters",
        "inventory",
        "progress",
    ]
    assert any(write.field == "canonical.names.epoch" for write in plan.writes)
    assert any(write.field == "canonical.resources.gold" for write in plan.writes)


def test_build_profiled_plan_handles_snes_profile_without_meta_conflicts() -> None:
    plan = build_profiled_plan(
        source=_make_source_ir(),
        source_slot=0,
        target=None,
        target_slot=1,
        profile=EMPTY_SNES_PROFILE,
        policy=compatible_policy(),
    )

    assert plan.meta.target_format == "snes-raw"
    assert plan.meta.target_profile == EMPTY_SNES_PROFILE.profile_id
    assert plan.owned_field_groups == ()


def test_party_planner_preserves_target_when_source_has_too_many_members() -> None:
    source = _make_source_ir()
    source.canonical["party"]["active"] = ["Crono", "Marle", "Lucca", "Frog"]

    plan = PartyPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=MINIMAL_DS_PROFILE,
        policy=compatible_policy(),
    )

    assert plan.writes == ()
    assert plan.preserved_target_features[0].field == "canonical.party.active"


def test_party_planner_preserves_target_for_unmapped_roster_name() -> None:
    source = _make_source_ir()
    source.canonical["party"]["active"] = ["Crono", "Nizbel"]

    plan = PartyPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=MINIMAL_DS_PROFILE,
        policy=compatible_policy(),
    )

    assert plan.writes == ()
    assert plan.preserved_target_features[0].field == "canonical.party.active"


def _make_v2_source_ir() -> ChronoTriggerIr:
    """Source IR with character stats, equipment, inventory, and progress."""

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
                "silver_points": None,
                "cat_food": None,
            },
            "party": {"active": ["Crono", "Marle", "Lucca"]},
            "characters": {
                "Crono": {
                    "level": 36,
                    "exp": 6882,
                    "next_level_exp": 123,
                    "current_hp": 262,
                    "max_hp": 262,
                    "current_mp": 30,
                    "stats": {
                        "base_power": 25,
                        "base_stamina": 31,
                        "base_speed": 12,
                        "base_magic": 10,
                        "base_hit": 24,
                        "base_evade": 15,
                        "base_magdef": 8,
                        "current_power": 27,
                        "current_stamina": 31,
                        "current_speed": 12,
                        "current_magic": 10,
                        "current_hit": 24,
                        "current_evade": 49,
                    },
                    "equipment": {
                        "weapon": 0x0F,
                        "helmet": 0x7C,
                        "armor": 0x5B,
                        "accessory": 0x95,
                    },
                },
                "Marle": {"level": 38, "exp": 6524, "current_hp": 214, "max_hp": 214},
                "Lucca": {"level": 38, "exp": 6117, "current_hp": 235, "max_hp": 235},
                "Robo": {"level": 32, "exp": 5392, "current_hp": 295, "max_hp": 295},
                "Frog": {"level": 35, "exp": 5627, "current_hp": 244, "max_hp": 244},
                "Ayla": {"level": 38, "exp": 11520, "current_hp": 335, "max_hp": 335},
                "Magus": {"level": 84, "exp": 97780, "current_hp": 650, "max_hp": 650},
            },
            "inventory": {
                "native_items": [
                    {"snes_id": 0xBD, "count": 10},
                    {"snes_id": 0xBE, "count": 5},
                    {"snes_id": 0x01, "count": 1},
                    {"snes_id": 0xD5, "count": 1},
                ],
                "canonical_items": [],
                "mapping_ready": True,
            },
            "progress": {
                "timer": {"seconds": 23904},
                "world": {"map_id": 200},
                "position": {"x": 0x56, "y": 0x78},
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
            "canonical.party.active": "confirmed",
            "canonical.characters.level": "confirmed",
            "canonical.characters.exp": "confirmed",
            "canonical.characters.next_level_exp": "confirmed",
            "canonical.characters.stats": "confirmed",
            "canonical.characters.equipment": "confirmed",
            "canonical.inventory": "confirmed",
            "canonical.progress.timer": "derived",
            "canonical.progress.world": "confirmed",
        },
        opaque={"notes": [], "unknown_regions": []},
    )


def test_v2_profiled_plan_owns_all_field_groups() -> None:
    plan = build_profiled_plan(
        source=_make_v2_source_ir(),
        source_slot=0,
        target=_make_target_inventory_ir(),
        target_slot=1,
        profile=replace(CHRONO_TRIGGER_DS_DEFAULT, inventory_policy="direction_default"),
        policy=compatible_policy(),
    )

    assert set(plan.owned_field_groups) == {
        "names",
        "resources",
        "party",
        "characters",
        "inventory",
        "progress",
    }
    assert plan.blocked_field_groups == ()


@pytest.mark.parametrize(
    "field, value, encoding",
    [
        ("stats.base_power", 25, "u8"),
        ("equipment.weapon", 0x0F, "u16le"),
        ("equipment.helmet", 0x2001, "u16le"),
        ("equipment.armor", 0x1001, "u16le"),
        ("exp", 6882, "u32le"),
    ],
)
def test_v2_characters_planner_emits_stat_writes(field: str, value: int, encoding: str) -> None:
    source = _make_v2_source_ir()
    plan = CharactersPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=replace(CHRONO_TRIGGER_DS_DEFAULT, inventory_policy="direction_default"),
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ("characters",)
    writes = [
        write for write in plan.writes if write.field == f"canonical.characters.Crono.{field}"
    ]
    assert len(writes) == 1
    assert writes[0].value_preview == value
    assert writes[0].encoding == encoding


def test_v2_inventory_planner_still_blocks_without_target_template() -> None:
    source = _make_v2_source_ir()
    plan = InventoryPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=replace(CHRONO_TRIGGER_DS_DEFAULT, inventory_policy="direction_default"),
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ()
    assert plan.writes == ()
    assert plan.blocked_field_groups[0].group == "inventory"
    assert "decoded target template inventory" in plan.blocked_field_groups[0].reason


def test_v2_inventory_planner_emits_owned_inventory_writes_with_target_template() -> None:
    source = _make_v2_source_ir()
    target = _make_target_inventory_ir()

    plan = InventoryPlanner().build_plan(
        source=source,
        source_slot=0,
        target=target,
        target_slot=1,
        profile=replace(CHRONO_TRIGGER_DS_DEFAULT, inventory_policy="direction_default"),
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ("inventory",)
    assert plan.blocked_field_groups == ()
    assert any(write.field == "canonical.inventory.consumable[0].count" for write in plan.writes)


def test_v2_progress_planner_emits_timer_and_preserves_world_state() -> None:
    source = _make_v2_source_ir()
    plan = ProgressPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=replace(CHRONO_TRIGGER_DS_DEFAULT, inventory_policy="direction_default"),
        policy=compatible_policy(),
    )

    assert plan.owned_field_groups == ("progress",)
    timer_writes = [w for w in plan.writes if "timer" in w.field and "mirror" not in w.field]
    assert len(timer_writes) == 1
    assert timer_writes[0].value_preview == 23904
    assert timer_writes[0].encoding == "u32le"

    mirror_writes = [w for w in plan.writes if "timer_mirror" in w.field]
    assert len(mirror_writes) == 1
    assert mirror_writes[0].value_preview == 23904

    assert not any("map_id" in w.field for w in plan.writes)
    assert any(
        feature.field == "canonical.progress.world" for feature in plan.preserved_target_features
    )
    assert any(
        issue.field == "canonical.progress.world" and issue.classification == "preserve_target"
        for issue in plan.issues
    )


# Restricted ownership isolates writer and planner behavior from campaign admission.
MINIMAL_DS_PROFILE = CapabilityProfile(
    profile_id="test.minimal.ds", game="chrono-trigger", target_format="ds-raw",
    write_enabled_field_groups=frozenset({"names", "resources", "party"}),
    description="Restricted test ownership",
)


EMPTY_SNES_PROFILE = CapabilityProfile(
    profile_id="test.empty.snes", game="chrono-trigger", target_format="snes-raw",
    write_enabled_field_groups=frozenset(), description="Empty test ownership",
)


def test_progress_clamps_to_ds_native_clock_with_restorable_loss() -> None:
    source = _make_source_ir()
    source.canonical["progress"]["timer"] = {"seconds": 359999}
    plan = ProgressPlanner().build_plan(
        source=source, source_slot=0, target=None, target_slot=1,
        profile=_profile_with("progress"), policy=compatible_policy(),
    )
    assert [write.value_preview for write in plan.writes] == [359940, 359940]
    assert plan.losses[0].source_value == 359999
    assert plan.losses[0].written_value == 359940
    assert plan.sidecar_captures[0].original_value == 359999
    assert plan.sidecar_captures[0].exported_value == 359940
