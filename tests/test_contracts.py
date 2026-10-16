from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import pytest

from saveconv.core.contracts import (
    Direction,
    FieldPlanner,
    SaveAdapter,
    TargetWriter,
    protocol_names,
)
from saveconv.core.errors import RegistryError
from saveconv.core.plans.conversion_plan import (
    AppliedDecision,
    BlockedFieldGroup,
    ConversionPlan,
    DecisionRequest,
    PatchWrite,
    PlanAssumption,
    PlanIssue,
    PlanLoss,
    PlanMeta,
    PreservedTargetFeature,
    PreserveRegion,
    SidecarPlan,
    empty_plan,
)
from saveconv.core.plans.report import ConversionReport
from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_DS_DEFAULT,
    CHRONO_TRIGGER_DS_SAFE_V1,
    CHRONO_TRIGGER_SNES_DEFAULT,
    CHRONO_TRIGGER_SNES_SAFE_V1,
    CapabilityProfile,
    default_profiles,
)
from saveconv.core.policies.mismatch_policy import (
    AmbiguousBehavior,
    ConversionPolicy,
    LossyBehavior,
    PolicyMode,
    SidecarMode,
    compatible_policy,
    permissive_policy,
    strict_policy,
)
from saveconv.games.chrono_trigger.adapters.ds import PARTY_EMPTY_SENTINEL, PARTY_ID_TO_NAME
from saveconv.games.chrono_trigger.planners.party import PARTY_NAME_TO_ID
from saveconv.games.chrono_trigger.registry import (
    DirectionRegistration,
    DirectionRegistry,
    build_registry,
    get_default_registry,
)


class DummyAdapter:
    format_id = "dummy"

    def parse(self, raw_bytes: bytes) -> object:
        return {"size": len(raw_bytes)}


@dataclass
class DummyPlanner:
    field_group: str = "names"

    def build_plan(
        self,
        *,
        source: object,
        source_slot: int | None,
        target: object,
        target_slot: int | None,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
    ) -> ConversionPlan:
        del source, source_slot, target, target_slot, profile, policy
        return empty_plan(
            PlanMeta(
                game="chrono-trigger",
                source_format="snes-raw",
                target_format="ds-raw",
                target_profile="chrono_trigger.ds.default",
            )
        )


class DummyWriter:
    format_id = "dummy-target"

    def apply_plan(self, raw_bytes: bytes, plan: ConversionPlan) -> bytes:
        del plan
        return raw_bytes


class DummyDirection:
    direction_id = "dummy.direction"
    source_format = "src"
    target_format = "dst"
    default_target_profile = "profile"

    def build_plan(
        self,
        *,
        source: object,
        source_slot: int | None,
        target: object,
        target_slot: int | None,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
    ) -> ConversionPlan:
        del source, source_slot, target, target_slot, profile, policy
        return empty_plan(
            PlanMeta(
                game="chrono-trigger",
                source_format="src",
                target_format="dst",
                target_profile="profile",
            )
        )

    def execute(
        self,
        *,
        source_bytes: bytes,
        source_slot: int | None,
        target_bytes: bytes,
        target_slot: int | None,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
    ) -> tuple[bytes, ConversionReport]:
        del source_bytes, source_slot, target_slot, profile, policy
        return (
            target_bytes,
            ConversionReport(
                status="ok",
                meta=PlanMeta(
                    game="chrono-trigger",
                    source_format="src",
                    target_format="dst",
                    target_profile="profile",
                ),
                mapped_fields=(),
            ),
        )


def test_public_protocol_names_are_stable() -> None:
    assert protocol_names() == ("SaveAdapter", "FieldPlanner", "TargetWriter", "Direction")


def test_protocols_are_runtime_checkable() -> None:
    assert isinstance(DummyAdapter(), SaveAdapter)
    assert isinstance(DummyPlanner(), FieldPlanner)
    assert isinstance(DummyWriter(), TargetWriter)
    assert isinstance(DummyDirection(), Direction)


def test_capability_profiles_expose_safe_v1_defaults() -> None:
    assert CHRONO_TRIGGER_DS_SAFE_V1.can_write("names")
    assert CHRONO_TRIGGER_DS_SAFE_V1.can_write("resources")
    assert CHRONO_TRIGGER_DS_SAFE_V1.can_write("party")
    assert CHRONO_TRIGGER_DS_DEFAULT.can_write("characters")
    assert CHRONO_TRIGGER_DS_DEFAULT.can_write("inventory")
    assert CHRONO_TRIGGER_DS_DEFAULT.can_write("progress")
    assert CHRONO_TRIGGER_SNES_DEFAULT.can_write("names")
    assert CHRONO_TRIGGER_SNES_DEFAULT.can_write("progress")
    assert not CHRONO_TRIGGER_SNES_SAFE_V1.can_write("names")
    assert default_profiles()[-1].can_write("names")
    assert [profile.profile_id for profile in default_profiles()] == [
        "chrono_trigger.ds.default",
        "chrono_trigger.ds.safe_v1",
        "chrono_trigger.ds.safe_v2",
        "chrono_trigger.ds.source_inventory",
        "chrono_trigger.ds.cathedral_experimental",
        "chrono_trigger.ds.rescue_experimental",
        "chrono_trigger.ds.cat_candy_experimental",
        "chrono_trigger.ds.silver_points_experimental",
        "chrono_trigger.ds.household_experimental",
        "chrono_trigger.ds.story_history_experimental",
        "chrono_trigger.ds.story_crossing_experimental",
        "chrono_trigger.ds.campaign_experimental",
        "chrono_trigger.snes.default",
        "chrono_trigger.snes.safe_v1",
        "chrono_trigger.snes.source_inventory",
        "chrono_trigger.snes.cathedral_experimental",
        "chrono_trigger.snes.rescue_experimental",
        "chrono_trigger.snes.cat_candy_experimental",
        "chrono_trigger.snes.silver_points_experimental",
        "chrono_trigger.snes.household_experimental",
        "chrono_trigger.snes.story_history_experimental",
        "chrono_trigger.snes.story_crossing_experimental",
        "chrono_trigger.snes.campaign_experimental",
        "chrono_trigger.snes.report_v1",
    ]


def test_capability_profile_serialization_is_sorted() -> None:
    profile = CapabilityProfile(
        profile_id="example",
        game="chrono-trigger",
        target_format="ds-raw",
        write_enabled_field_groups=frozenset({"resources", "names"}),
        description="example profile",
    )

    assert profile.to_dict() == {
        "profile_id": "example",
        "game": "chrono-trigger",
        "target_format": "ds-raw",
        "write_enabled_field_groups": ["names", "resources"],
        "description": "example profile",
        "inventory_policy": "direction_default",
        "checkpoint_policy": "none",
    }


def test_policy_factories_match_expected_behaviors() -> None:
    assert compatible_policy().to_dict()["mode"] == PolicyMode.COMPATIBLE.value
    assert strict_policy().to_dict()["on_ambiguous"] == AmbiguousBehavior.FAIL.value
    assert permissive_policy().to_dict()["on_lossy"] == LossyBehavior.WARN.value


def test_policy_serialization_includes_all_schema_fields() -> None:
    policy = ConversionPolicy(
        mode=PolicyMode.COMPATIBLE,
        allow_documented_assumptions=True,
        allow_downgrades=True,
        allow_clamp=True,
        allow_truncate=False,
        preserve_target_only_features=True,
        on_ambiguous=AmbiguousBehavior.ASK,
        on_lossy=LossyBehavior.WARN,
        sidecar=SidecarMode.AUTO,
        interactive=True,
        decision_overrides={"party": "off"},
    )

    assert policy.to_dict() == {
        "mode": "compatible",
        "allow_documented_assumptions": True,
        "allow_downgrades": True,
        "allow_clamp": True,
        "allow_truncate": False,
        "preserve_target_only_features": True,
        "on_ambiguous": "ask",
        "on_lossy": "warn",
        "sidecar": "auto",
        "interactive": True,
        "decision_overrides": {"party": "off"},
    }


def test_conversion_plan_serializes_schema_shape() -> None:
    meta = PlanMeta(
        game="chrono-trigger",
        source_format="snes-raw",
        target_format="ds-raw",
        target_profile="chrono_trigger.ds.default",
        source_slot=0,
        target_slot=1,
    )
    plan = ConversionPlan(
        meta=meta,
        owned_field_groups=("names", "resources"),
        writes=(
            PatchWrite(
                space="slot",
                field="gold",
                offset=0x0D44,
                length=4,
                encoding="u32le",
                planner="resources",
                value_preview=12345,
            ),
            PatchWrite(
                space="slot",
                field="epoch_name",
                offset=0x0D08,
                length=10,
                encoding="shift_jis",
                planner="names",
                value_preview="Epoch",
            ),
            PatchWrite(
                space="slot",
                field="gold",
                offset=0x0D44,
                length=4,
                encoding="u32le",
                planner="resources",
                value_preview=12345,
            ),
        ),
        preserve_regions=(PreserveRegion(space="slot", start=0, end=0x27FF),),
        blocked_field_groups=(BlockedFieldGroup(group="inventory", reason="crosswalk pending"),),
        warnings=("inventory crosswalk pending",),
        issues=(
            PlanIssue(
                field_group="inventory",
                classification="blocked",
                severity="warning",
                message="crosswalk pending",
            ),
        ),
        assumptions=(
            PlanAssumption(
                field="names.epoch",
                class_="derived",
                reason="Shift_JIS encoding",
                chosen_value="Epoch",
                source_value="Epoch",
            ),
        ),
        losses=(PlanLoss(field="names.crono", class_="lossy", reason="truncated"),),
        decision_requests=(
            DecisionRequest(
                decision_id="inventory.policy",
                field="inventory.native_items",
                field_group="inventory",
                reason="crosswalk pending",
                options=({"id": "skip"},),
                fallback_behavior="skip",
            ),
        ),
        applied_decisions=(
            AppliedDecision(
                decision_id="inventory.policy",
                field="inventory.native_items",
                resolution="skip",
                source="policy_default",
            ),
        ),
        preserved_target_features=(
            PreservedTargetFeature(
                field="extras.lost_sanctum",
                class_="preserve_target",
                reason="DS-only state",
            ),
        ),
        sidecar=SidecarPlan(
            recommended=True, filename_suffix=".sidecar.json", payload_keys=("losses",)
        ),
    )

    payload = plan.to_dict()
    assumptions = cast(list[dict[str, Any]], payload["assumptions"])
    losses = cast(list[dict[str, Any]], payload["losses"])
    applied_decisions = cast(list[dict[str, Any]], payload["applied_decisions"])
    preserved_target_features = cast(list[dict[str, Any]], payload["preserved_target_features"])
    sidecar = cast(dict[str, Any], payload["sidecar"])
    meta = cast(dict[str, Any], payload["meta"])
    issues = cast(list[dict[str, Any]], payload["issues"])

    assert plan.mapped_fields() == ("gold", "epoch_name")
    assert meta["source_slot"] == 0
    assert issues[0]["field_group"] == "inventory"
    assert issues[0]["classification"] == "blocked"
    assert assumptions[0]["class"] == "derived"
    assert losses[0]["class"] == "lossy"
    assert applied_decisions[0]["source"] == "policy_default"
    assert preserved_target_features[0]["class"] == "preserve_target"
    assert sidecar["filename_suffix"] == ".sidecar.json"


def test_conversion_plan_schema_requires_nonempty_option_ids() -> None:
    schema = json.loads(Path("schemas/conversion-plan.schema.json").read_text(encoding="utf-8"))
    decision_request = schema["properties"]["decision_requests"]["items"]
    options = decision_request["properties"]["options"]
    option_item = options["items"]

    assert options["minItems"] == 1
    assert "id" in option_item["required"]


def test_fixture_manifest_schema_requires_hash_origin_and_usage() -> None:
    schema = json.loads(Path("schemas/fixture-manifest.schema.json").read_text(encoding="utf-8"))
    fixture = schema["properties"]["fixtures"]["items"]
    required = fixture["required"]
    origin = fixture["properties"]["origin"]
    usage = fixture["properties"]["usage"]
    slot_summary = fixture["properties"]["slot_summary"]
    experiment = fixture["properties"]["experiment"]

    assert schema["properties"]["fixtures"]["minItems"] == 1
    assert "sha256" in required
    assert "origin" in required
    assert "slot_summary" in required
    assert "usage" in required
    assert "experiment" not in required
    assert slot_summary["properties"]["occupied_slots"]["uniqueItems"] is True
    assert usage["uniqueItems"] is True
    assert experiment["type"] == "object"
    assert origin["properties"]["kind"]["enum"] == [
        "public_archive",
        "public_page",
        "local_capture",
        "generated",
        "external_repo",
    ]
    assert usage["items"]["enum"] == ["regression", "exploration"]


def test_empty_plan_has_no_writes() -> None:
    plan = empty_plan(
        PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile="chrono_trigger.ds.default",
        )
    )

    assert plan.mapped_fields() == ()
    assert plan.to_dict()["writes"] == []


def test_conversion_report_serializes_schema_shape() -> None:
    report = ConversionReport(
        status="warning",
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile="chrono_trigger.ds.default",
        ),
        mapped_fields=("names", "party", "resources"),
        issues=(
            PlanIssue(
                field_group="inventory",
                classification="blocked",
                severity="warning",
                message="crosswalk pending",
            ),
        ),
        assumptions=(
            PlanAssumption(field="resources.gold", class_="defaulted", reason="template"),
        ),
        losses=(PlanLoss(field="names.crono", class_="lossy", reason="truncated"),),
        unresolved_decision_requests=(
            DecisionRequest(
                decision_id="inventory.policy",
                field="inventory.native_items",
                field_group="inventory",
                reason="crosswalk pending",
                options=({"id": "skip"},),
                fallback_behavior="skip",
            ),
        ),
        applied_decisions=(
            AppliedDecision(
                decision_id="inventory.policy",
                field="inventory.native_items",
                resolution="skip",
                source="interactive",
            ),
        ),
        preserved_target_features=(
            PreservedTargetFeature(
                field="extras.arena",
                class_="preserve_target",
                reason="DS-only",
            ),
        ),
        blocked_field_groups=(BlockedFieldGroup(group="inventory", reason="crosswalk pending"),),
        warnings=("inventory crosswalk pending",),
        preserved_regions=("header", "slot0"),
        sidecar_recommendation={
            "recommended": True,
            "filename_suffix": ".saveconv.sidecar.json",
            "payload_keys": ["losses", "issues"],
        },
        sidecar_written=False,
        byte_diff_summary={"changed_ranges": []},
        template_compatibility={
            "classification": "compatible",
            "score": 100,
            "source_band": {
                "band_id": "early_present",
                "label": "Early Present",
                "confidence": "strong",
                "map_id": 496,
                "position": {"x": 53, "y": 29},
                "reasons": ["seed set match"],
            },
            "target_band": {
                "band_id": "early_present",
                "label": "Early Present",
                "confidence": "strong",
                "map_id": 496,
                "position": {"x": 55, "y": 35},
                "reasons": ["seed set match"],
            },
            "reasons": ["same trusted progression band"],
        },
        template_selection={
            "template_id": "gbatemp_jp_slot1",
            "fixture_id": "ct-ds-claude-gbatemp-jp-trimmed",
            "family_id": "gbatemp_jp",
            "spawn_profile_id": "early_present_anchor",
            "path": "local-data/agent-ingest/claude-findings/saves/gbatemp-jp-ct.trimmed.sav",
            "slot_number": 1,
            "active_party": ["Crono"],
            "selection_role": "primary",
            "support_level": "trusted",
            "rank": 1,
            "auto_selected": True,
            "selection_policy": {
                "action": "allow",
                "override_flag": None,
                "reasons": ["compatibility score is trusted enough for default auto-selection"],
            },
            "party_match": {
                "classification": "exact",
                "source_party": ["Crono"],
                "candidate_party": ["Crono"],
                "reason": "template active party exactly matches the source active party: Crono",
            },
            "spawn_safety": {
                "profile_id": "early_present_anchor",
                "level": "trusted_anchor",
                "label": "Trusted Early Present Anchor",
                "band_id": "early_present",
                "reasons": ["trusted early spawn anchor"],
            },
            "override_used": False,
        },
        template_band_validation={
            "classification": "matches_template",
            "source_output_classification": "risky",
            "selected_template_band": {
                "band_id": "early_present",
                "label": "Early Present",
                "confidence": "strong",
                "map_id": 496,
                "position": {"x": 55, "y": 35},
                "reasons": ["seed set match"],
            },
            "output_band": {
                "band_id": "early_present",
                "label": "Early Present",
                "confidence": "strong",
                "map_id": 496,
                "position": {"x": 55, "y": 35},
                "reasons": ["seed set match"],
            },
            "reasons": [
                "output progression band remains aligned with the selected template band",
                "post-write source/output compatibility remains risky",
            ],
        },
    )

    payload = report.to_dict()
    assumptions = cast(list[dict[str, Any]], payload["assumptions"])
    losses = cast(list[dict[str, Any]], payload["losses"])
    preserved_target_features = cast(list[dict[str, Any]], payload["preserved_target_features"])
    unresolved_decision_requests = cast(
        list[dict[str, Any]], payload["unresolved_decision_requests"]
    )

    assert payload["status"] == "warning"
    assert list(payload.keys())[:3] == ["status", "meta", "outcome_summary"]
    assert payload["mapped_fields"] == ["names", "party", "resources"]
    assert assumptions[0]["class"] == "defaulted"
    assert losses[0]["class"] == "lossy"
    assert preserved_target_features[0]["class"] == "preserve_target"
    assert unresolved_decision_requests[0]["decision_id"] == "inventory.policy"
    assert payload["preserved_regions"] == ["header", "slot0"]
    assert payload["outcome_summary"] == {
        "transferred": ["names", "resources", "party"],
        "preserved": ["extras"],
        "blocked": ["inventory"],
        "preservation_posture": {
            "source_absent": [],
            "unresolved_mapping": ["extras.arena"],
            "archive_exhausted": [],
            "blocked_on_new_evidence": [],
        },
        "resolution_status": "needs_decision",
        "continuation_status": "risky",
    }
    _assert_report_template_metadata(payload)


def _assert_report_template_metadata(payload: dict[str, Any]) -> None:
    template_compatibility = cast(dict[str, Any], payload["template_compatibility"])
    template_selection = cast(dict[str, Any], payload["template_selection"])
    template_band_validation = cast(dict[str, Any], payload["template_band_validation"])
    sidecar_recommendation = cast(dict[str, Any], payload["sidecar_recommendation"])
    assert template_compatibility["classification"] == "compatible"
    assert template_compatibility["score"] == 100
    assert template_compatibility["source_band"]["band_id"] == "early_present"
    assert template_compatibility["target_band"]["band_id"] == "early_present"
    assert template_selection["template_id"] == "gbatemp_jp_slot1"
    assert template_selection["family_id"] == "gbatemp_jp"
    assert template_selection["slot_number"] == 1
    assert template_selection["active_party"] == ["Crono"]
    assert template_selection["auto_selected"] is True
    assert template_selection["selection_policy"]["action"] == "allow"
    assert template_selection["party_match"]["classification"] == "exact"
    assert template_selection["spawn_safety"]["level"] == "trusted_anchor"
    assert template_selection["override_used"] is False
    assert sidecar_recommendation["recommended"] is True
    assert sidecar_recommendation["filename_suffix"] == ".saveconv.sidecar.json"
    assert sidecar_recommendation["payload_keys"] == ["losses", "issues"]
    assert template_band_validation["classification"] == "matches_template"
    assert template_band_validation["source_output_classification"] == "risky"
    assert template_band_validation["output_band"]["band_id"] == "early_present"


def test_verified_party_ids_data_matches_ds_adapter_mapping() -> None:
    payload = json.loads(
        Path("src/saveconv/data/verified_party_ids.json").read_text(encoding="utf-8")
    )

    assert payload["field"] == "canonical.party.active"
    assert payload["confidence"] == "confirmed"
    assert payload["empty_sentinel"] == PARTY_EMPTY_SENTINEL
    assert payload["verified_party_ids"] == {
        str(key): value for key, value in PARTY_ID_TO_NAME.items()
    } | {str(PARTY_EMPTY_SENTINEL): None}


def test_verified_party_ids_data_matches_planner_mapping() -> None:
    payload = json.loads(
        Path("src/saveconv/data/verified_party_ids.json").read_text(encoding="utf-8")
    )

    verified_names = {
        value: int(key)
        for key, value in payload["verified_party_ids"].items()
        if value is not None and int(key) != payload["empty_sentinel"]
    }

    assert verified_names == PARTY_NAME_TO_ID


def test_progression_band_model_contains_expected_source_side_bands() -> None:
    payload = json.loads(
        Path("src/saveconv/data/progression_band_model.json").read_text(encoding="utf-8")
    )

    bands = cast(dict[str, Any], payload["bands"])
    assert set(bands) == {
        "early_present",
        "prehistoric_arc",
        "ocean_palace_crisis",
        "late_open_hub",
        "late_endgame_open",
        "final_approach",
        "present_secondary",
    }
    assert bands["prehistoric_arc"]["anchors"]["snes"]["world_values"] == [499]


def test_template_selection_policy_data_matches_expected_defaults() -> None:
    payload = json.loads(
        Path("src/saveconv/data/template_selection_policy.json").read_text(encoding="utf-8")
    )

    assert payload["version"] == 1
    assert payload["override_flag"] == "--allow-untrusted-template"
    assert payload["classification_actions"] == {
        "compatible": "allow",
        "risky": "require_override",
        "unknown": "require_override",
        "incompatible": "block",
    }
    assert payload["support_level_actions"] == {
        "trusted": "inherit",
        "supporting_only": "require_override",
    }
    assert payload["spawn_safety_actions"] == {
        "trusted_anchor": "inherit",
        "conditional_anchor": "require_override",
        "supporting_only": "require_override",
    }


def test_safe_spawn_model_contains_expected_profiles() -> None:
    payload = json.loads(
        Path("src/saveconv/data/safe_spawn_model.json").read_text(encoding="utf-8")
    )

    profiles = cast(dict[str, Any], payload["profiles"])
    assert set(profiles) == {
        "early_present_anchor",
        "late_open_hub_anchor",
        "final_approach_stable_anchor",
        "final_approach_mixed_supporting",
        "present_secondary_supporting",
    }
    assert profiles["final_approach_stable_anchor"]["level"] == "conditional_anchor"
    assert profiles["final_approach_mixed_supporting"]["level"] == "supporting_only"


def test_portability_matrix_marks_progression_and_spawn_as_high_value() -> None:
    payload = json.loads(Path("data/portability_matrix.json").read_text(encoding="utf-8"))

    field_groups = cast(dict[str, dict[str, Any]], payload["field_groups"])
    assert field_groups["coarse_progression_band"]["user_value"] == "very_high"
    assert field_groups["safe_spawn_model"]["user_value"] == "very_high"
    assert field_groups["safe_spawn_model"]["current_state"] == "selection_policy_integrated"
    assert field_groups["story_event_flags"]["current_state"] == "blocked"
    assert field_groups["inventory"]["current_state"] == "owned_default_template_aware"


def test_ds_template_catalog_parses_end_to_end() -> None:
    from saveconv.games.chrono_trigger.template_compatibility import catalog_template_candidates

    candidates = catalog_template_candidates()

    assert candidates
    assert all(candidate.spawn_profile_id for candidate in candidates)


def test_ds_template_catalog_contains_family_metadata_for_late_open_cues() -> None:
    payload = json.loads(
        Path("src/saveconv/data/ds_template_catalog.json").read_text(encoding="utf-8")
    )

    families = {item["family_id"]: item for item in payload["families"]}

    assert families["dethguild"]["late_open_hub_cue"]["label"] == "broad_slotset"
    assert families["gamefaqs_18394"]["late_open_hub_cue"]["priority"] == 2
    assert "late_open_hub_cue" not in families["gamefaqs_18485"]


def test_direction_registry_contains_both_scaffolded_directions() -> None:
    registry = build_registry()

    assert registry.list_ids() == (
        "chrono_trigger.ds_to_snes",
        "chrono_trigger.snes_to_ds",
    )
    assert registry.get("chrono_trigger.snes_to_ds").default_target_profile == (
        "chrono_trigger.ds.safe_v1"
    )
    assert get_default_registry().get("chrono_trigger.ds_to_snes").target_format == "snes-raw"


def test_default_registry_is_cached() -> None:
    assert get_default_registry() is get_default_registry()


def test_default_registry_is_read_only() -> None:
    registry = get_default_registry()

    with pytest.raises(RegistryError, match="read-only"):
        registry.register(
            DirectionRegistration(
                direction_id="chrono_trigger.extra_direction",
                source_format="extra-src",
                target_format="extra-dst",
                default_target_profile="extra-profile",
            )
        )


def test_direction_registry_rejects_duplicates_and_unknown_lookups() -> None:
    registry = DirectionRegistry()
    entry = DirectionRegistration(
        direction_id="chrono_trigger.snes_to_ds",
        source_format="snes-raw",
        target_format="ds-raw",
        default_target_profile="chrono_trigger.ds.default",
    )
    registry.register(entry)

    with pytest.raises(RegistryError, match="already registered"):
        registry.register(entry)

    with pytest.raises(RegistryError, match="unknown direction"):
        registry.get("missing")
