from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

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
    CHRONO_TRIGGER_SNES_DEFAULT,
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


def test_capability_profiles_expose_campaign_and_player_state_choices() -> None:
    assert CHRONO_TRIGGER_DS_DEFAULT.can_write("characters")
    assert CHRONO_TRIGGER_DS_DEFAULT.can_write("inventory")
    assert CHRONO_TRIGGER_DS_DEFAULT.can_write("progress")
    assert CHRONO_TRIGGER_SNES_DEFAULT.can_write("names")
    assert CHRONO_TRIGGER_SNES_DEFAULT.can_write("progress")
    assert default_profiles()[-1].can_write("names")
    assert [profile.profile_id for profile in default_profiles()] == [
        "chrono_trigger.ds.default",
        "chrono_trigger.ds.campaign",
        "chrono_trigger.snes.default",
        "chrono_trigger.snes.campaign",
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
    template_band_validation = cast(dict[str, Any], payload["template_band_validation"])
    sidecar_recommendation = cast(dict[str, Any], payload["sidecar_recommendation"])
    assert template_compatibility["classification"] == "compatible"
    assert template_compatibility["score"] == 100
    assert template_compatibility["source_band"]["band_id"] == "early_present"
    assert template_compatibility["target_band"]["band_id"] == "early_present"
    assert sidecar_recommendation["recommended"] is True
    assert sidecar_recommendation["filename_suffix"] == ".saveconv.sidecar.json"
    assert sidecar_recommendation["payload_keys"] == ["losses", "issues"]
    assert template_band_validation["classification"] == "matches_template"
    assert template_band_validation["source_output_classification"] == "risky"
    assert template_band_validation["output_band"]["band_id"] == "early_present"
