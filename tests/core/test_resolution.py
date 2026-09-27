from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import ClassVar, cast

import pytest

import saveconv.core.plans.report as report_module
from saveconv.core.errors import DecisionInputError, PlanResolutionError
from saveconv.core.plans.conversion_plan import (
    AppliedDecision,
    BlockedFieldGroup,
    ConversionPlan,
    DecisionRequest,
    PatchWrite,
    PlanIssue,
    PlanLoss,
    PlanMeta,
    PreservedTargetFeature,
    PreserveRegion,
    SidecarPlan,
)
from saveconv.core.plans.report import build_conversion_report
from saveconv.core.plans.resolve import resolve_conversion_plan
from saveconv.core.policies.decisions import (
    DecisionOverride,
    load_decision_bundle,
    parse_cli_decision,
)
from saveconv.core.policies.mismatch_policy import (
    SidecarMode,
    compatible_policy,
    permissive_policy,
    strict_policy,
)
from saveconv.core.policies.questions import build_question_bundle
from saveconv.core.sidecars.manifest import build_sidecar_manifest, derive_sidecar_recommendation


def _template_compatibility_payload(
    *,
    classification: str = "compatible",
    score: int = 100,
) -> dict[str, object]:
    return {
        "classification": classification,
        "score": score,
        "source_band": {
            "band_id": "early_present",
            "label": "Early Present",
            "confidence": "strong",
            "map_id": 496,
            "position": {"x": 53, "y": 29},
            "reasons": ["trusted anchor match"],
        },
        "target_band": {
            "band_id": "early_present",
            "label": "Early Present",
            "confidence": "strong",
            "map_id": 496,
            "position": {"x": 55, "y": 35},
            "reasons": ["trusted anchor match"],
        },
        "reasons": ["same trusted progression band"],
    }


def _template_selection_payload() -> dict[str, object]:
    return {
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
            "reasons": [
                "compatibility score is trusted enough for default auto-selection",
            ],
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
    }


def _template_band_validation_payload(
    *,
    classification: str = "matches_template",
    source_output_classification: str = "risky",
) -> dict[str, object]:
    return {
        "classification": classification,
        "source_output_classification": source_output_classification,
        "selected_template_band": {
            "band_id": "early_present",
            "label": "Early Present",
            "confidence": "strong",
            "map_id": 496,
            "position": {"x": 55, "y": 35},
            "reasons": ["trusted anchor match"],
        },
        "output_band": {
            "band_id": "early_present",
            "label": "Early Present",
            "confidence": "strong",
            "map_id": 496,
            "position": {"x": 55, "y": 35},
            "reasons": ["trusted anchor match"],
        },
        "reasons": [
            "output progression band remains aligned with the selected template band",
            "post-write source/output compatibility remains risky",
        ],
    }


def _outcome_summary_payload(
    *,
    transferred: list[str] | None = None,
    preserved: list[str] | None = None,
    blocked: list[str] | None = None,
    preservation_posture: dict[str, list[str]] | None = None,
    resolution_status: str = "resolved",
    continuation_status: str = "risky",
) -> dict[str, object]:
    return {
        "transferred": ["names"] if transferred is None else transferred,
        "preserved": ["party"] if preserved is None else preserved,
        "blocked": ["party"] if blocked is None else blocked,
        "preservation_posture": (
            {
                "source_absent": [],
                "unresolved_mapping": [],
                "archive_exhausted": [],
                "blocked_on_new_evidence": [],
            }
            if preservation_posture is None
            else preservation_posture
        ),
        "resolution_status": resolution_status,
        "continuation_status": continuation_status,
    }


def _make_plan(
    *,
    decision_requests: tuple[DecisionRequest, ...] = (),
    applied_decisions: tuple[AppliedDecision, ...] = (),
    losses: tuple[PlanLoss, ...] = (),
    warnings: tuple[str, ...] = (),
    preserve_regions: tuple[PreserveRegion, ...] = (),
    issues: tuple[PlanIssue, ...] = (),
    preserved_target_features: tuple[PreservedTargetFeature, ...] = (),
    blocked_field_groups: tuple[BlockedFieldGroup, ...] = (),
    sidecar: SidecarPlan | None = None,
) -> ConversionPlan:
    return ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile="chrono_trigger.ds.default",
            source_slot=0,
            target_slot=1,
        ),
        owned_field_groups=("names",),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.names.epoch",
                offset=0x10,
                length=10,
                encoding="shift_jis",
                planner="names",
                value_preview="Epoch",
            ),
        ),
        decision_requests=decision_requests,
        applied_decisions=applied_decisions,
        losses=losses,
        warnings=warnings,
        preserve_regions=preserve_regions,
        issues=issues,
        preserved_target_features=preserved_target_features,
        blocked_field_groups=blocked_field_groups,
        sidecar=sidecar,
    )


def test_parse_cli_decision_supports_plain_and_json_values() -> None:
    assert parse_cli_decision("party.toggle=skip") == DecisionOverride(
        key="party.toggle",
        resolution="skip",
    )
    assert parse_cli_decision("resources.gold=42").resolution == 42
    assert parse_cli_decision("names.enabled=true").resolution is True
    assert parse_cli_decision("resources.bundle=[1,2]").resolution == [1, 2]


def test_parse_cli_decision_rejects_invalid_syntax() -> None:
    with pytest.raises(DecisionInputError, match="KEY=VALUE"):
        parse_cli_decision("party.toggle")

    with pytest.raises(DecisionInputError, match="must not be empty"):
        parse_cli_decision("=skip")


def test_load_decision_bundle_reads_valid_bundle(tmp_path: Path) -> None:
    path = tmp_path / "decisions.json"
    path.write_text(
        json.dumps(
            {
                "game": "chrono-trigger",
                "decisions": [
                    {
                        "decision_id": "party.toggle",
                        "field": "canonical.party.active",
                        "resolution": "skip",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    decisions = load_decision_bundle(path)

    assert decisions == (
        AppliedDecision(
            decision_id="party.toggle",
            field="canonical.party.active",
            resolution="skip",
            source="decision_file",
        ),
    )


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ("[]", "top-level object"),
        ('{"game":"other","decisions":[]}', "game=chrono-trigger"),
        ('{"game":"chrono-trigger","decisions":{}}', "decisions array"),
        ('{"game":"chrono-trigger","decisions":["bad"]}', "must be an object"),
        (
            '{"game":"chrono-trigger","decisions":[{"field":"canonical.party.active","resolution":"skip"}]}',
            "decision_id",
        ),
        (
            '{"game":"chrono-trigger","decisions":[{"decision_id":"party.toggle","resolution":"skip"}]}',
            "non-empty field",
        ),
        (
            '{"game":"chrono-trigger","decisions":[{"decision_id":"party.toggle","field":"canonical.party.active"}]}',
            "needs a resolution",
        ),
        (
            '{"game":"chrono-trigger","decisions":[{"decision_id":"party.toggle","field":"canonical.party.active","resolution":"skip"},{"decision_id":"party.toggle","field":"canonical.party.active","resolution":"keep"}]}',
            "duplicate decision_id",
        ),
        (
            '{"game":"chrono-trigger","decisions":[{"decision_id":"party.toggle","field":"canonical.party.active","resolution":"skip"},{"decision_id":"party.keep","field":"canonical.party.active","resolution":"keep"}]}',
            "duplicate field",
        ),
    ],
)
def test_load_decision_bundle_rejects_invalid_shapes(
    tmp_path: Path,
    payload: str,
    message: str,
) -> None:
    path = tmp_path / "invalid-decisions.json"
    path.write_text(payload, encoding="utf-8")

    with pytest.raises(DecisionInputError, match=message):
        load_decision_bundle(path)


def test_load_decision_bundle_rejects_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / "invalid.json"
    path.write_text("{", encoding="utf-8")

    with pytest.raises(DecisionInputError, match="invalid decisions file JSON"):
        load_decision_bundle(path)


def test_build_question_bundle_serializes_stably() -> None:
    bundle = build_question_bundle(
        (
            DecisionRequest(
                decision_id="party.toggle",
                field="canonical.party.active",
                field_group="party",
                reason="fixture pending",
                options=({"id": "skip"}, {"id": "keep"}),
                fallback_behavior="skip",
            ),
        )
    )

    assert bundle == [
        {
            "decision_id": "party.toggle",
            "field": "canonical.party.active",
            "field_group": "party",
            "reason": "fixture pending",
            "options": [{"id": "skip"}, {"id": "keep"}],
            "fallback_behavior": "skip",
        }
    ]


def test_resolve_conversion_plan_prefers_cli_then_file_then_policy() -> None:
    plan = _make_plan(
        decision_requests=(
            DecisionRequest(
                decision_id="party.toggle",
                field="canonical.party.active",
                field_group="party",
                reason="fixture pending",
                options=({"id": "skip"},),
                fallback_behavior="skip",
            ),
        )
    )
    policy = replace(compatible_policy(), decision_overrides={"canonical.party.active": "keep"})

    resolved = resolve_conversion_plan(
        plan,
        policy=policy,
        supplied_decisions=(
            AppliedDecision(
                decision_id="party.toggle",
                field="canonical.party.active",
                resolution="skip",
                source="decision_file",
            ),
        ),
        cli_overrides=(DecisionOverride(key="party.toggle", resolution="skip"),),
    )

    assert resolved.decision_requests == ()
    assert resolved.applied_decisions[-1].resolution == "skip"
    assert resolved.applied_decisions[-1].source == "cli_override"


def test_resolve_conversion_plan_matches_file_and_policy_by_field() -> None:
    request = DecisionRequest(
        decision_id="party.toggle",
        field="canonical.party.active",
        field_group="party",
        reason="fixture pending",
        options=({"id": "skip"},),
    )
    plan = _make_plan(decision_requests=(request,))

    from_file = resolve_conversion_plan(
        plan,
        policy=compatible_policy(),
        supplied_decisions=(
            AppliedDecision(
                decision_id="other.id",
                field="canonical.party.active",
                resolution="skip",
                source="decision_file",
            ),
        ),
    )
    from_policy = resolve_conversion_plan(
        plan,
        policy=replace(
            compatible_policy(),
            decision_overrides={"canonical.party.active": "skip"},
        ),
    )

    assert from_file.applied_decisions[-1].resolution == "skip"
    assert from_policy.applied_decisions[-1].resolution == "skip"
    assert from_policy.applied_decisions[-1].source == "policy_default"


def test_resolve_conversion_plan_matches_cli_by_field_and_file_policy_by_id() -> None:
    request = DecisionRequest(
        decision_id="party.toggle",
        field="canonical.party.active",
        field_group="party",
        reason="fixture pending",
        options=({"id": "skip"},),
    )
    plan = _make_plan(decision_requests=(request,))

    from_cli = resolve_conversion_plan(
        plan,
        policy=compatible_policy(),
        cli_overrides=(DecisionOverride(key="canonical.party.active", resolution="skip"),),
    )
    from_file = resolve_conversion_plan(
        plan,
        policy=compatible_policy(),
        supplied_decisions=(
            AppliedDecision(
                decision_id="party.toggle",
                field="other.field",
                resolution="skip",
                source="decision_file",
            ),
        ),
    )
    from_policy = resolve_conversion_plan(
        plan, policy=replace(compatible_policy(), decision_overrides={"party.toggle": "skip"})
    )

    assert from_cli.applied_decisions[-1].resolution == "skip"
    assert from_file.applied_decisions[-1].resolution == "skip"
    assert from_policy.applied_decisions[-1].resolution == "skip"


def test_resolve_conversion_plan_uses_fallback_in_default_mode() -> None:
    plan = _make_plan(
        decision_requests=(
            DecisionRequest(
                decision_id="names.truncate",
                field="canonical.names.characters.Crono",
                field_group="names",
                reason="fixed-width output",
                options=({"id": "truncate"}, {"id": "fail"}),
                fallback_behavior="truncate",
            ),
        )
    )

    resolved = resolve_conversion_plan(plan, policy=permissive_policy())

    assert resolved.decision_requests == ()
    assert resolved.applied_decisions[-1].resolution == "truncate"
    assert resolved.applied_decisions[-1].source == "policy_default"


def test_resolve_conversion_plan_rejects_invalid_override_resolution() -> None:
    plan = _make_plan(
        decision_requests=(
            DecisionRequest(
                decision_id="party.toggle",
                field="canonical.party.active",
                field_group="party",
                reason="fixture pending",
                options=({"id": "skip"}, {"id": "keep"}),
            ),
        )
    )

    with pytest.raises(PlanResolutionError, match="invalid resolution"):
        resolve_conversion_plan(
            plan,
            policy=compatible_policy(),
            cli_overrides=(DecisionOverride(key="party.toggle", resolution="bogus"),),
        )


def test_resolve_conversion_plan_rejects_malformed_option_ids() -> None:
    plan = _make_plan(
        decision_requests=(
            DecisionRequest(
                decision_id="party.toggle",
                field="canonical.party.active",
                field_group="party",
                reason="fixture pending",
                options=({"label": "skip"},),
            ),
        )
    )

    with pytest.raises(PlanResolutionError, match="missing id"):
        resolve_conversion_plan(
            plan,
            policy=compatible_policy(),
            cli_overrides=(DecisionOverride(key="party.toggle", resolution="skip"),),
        )


def test_resolve_conversion_plan_rejects_malformed_option_ids_in_interactive_mode() -> None:
    plan = _make_plan(
        decision_requests=(
            DecisionRequest(
                decision_id="party.toggle",
                field="canonical.party.active",
                field_group="party",
                reason="fixture pending",
                options=({"label": "skip"},),
            ),
        )
    )

    with pytest.raises(PlanResolutionError, match="missing id"):
        resolve_conversion_plan(
            plan,
            policy=replace(compatible_policy(), interactive=True),
        )


def test_resolve_conversion_plan_rejects_empty_option_sets() -> None:
    plan = _make_plan(
        decision_requests=(
            DecisionRequest(
                decision_id="party.toggle",
                field="canonical.party.active",
                field_group="party",
                reason="fixture pending",
                options=(),
            ),
        )
    )

    with pytest.raises(PlanResolutionError, match="must not be empty"):
        resolve_conversion_plan(
            plan,
            policy=replace(compatible_policy(), interactive=True),
        )


def test_resolve_conversion_plan_accepts_structured_option_ids() -> None:
    structured_id = {"mode": "skip"}
    plan = _make_plan(
        decision_requests=(
            DecisionRequest(
                decision_id="party.toggle",
                field="canonical.party.active",
                field_group="party",
                reason="fixture pending",
                options=({"id": structured_id},),
            ),
        )
    )

    resolved = resolve_conversion_plan(
        plan,
        policy=compatible_policy(),
        cli_overrides=(DecisionOverride(key="party.toggle", resolution={"mode": "skip"}),),
    )

    assert resolved.applied_decisions[-1].resolution == structured_id


def test_resolve_conversion_plan_rejects_invalid_policy_fallback_resolution() -> None:
    plan = _make_plan(
        decision_requests=(
            DecisionRequest(
                decision_id="names.truncate",
                field="canonical.names.characters.Crono",
                field_group="names",
                reason="fixed-width output",
                options=({"id": "truncate"}, {"id": "fail"}),
                fallback_behavior="bogus",
            ),
        )
    )

    with pytest.raises(PlanResolutionError, match="invalid resolution"):
        resolve_conversion_plan(plan, policy=permissive_policy())


def test_resolve_conversion_plan_rejects_unattended_compatible_ambiguity() -> None:
    plan = _make_plan(
        decision_requests=(
            DecisionRequest(
                decision_id="party.toggle",
                field="canonical.party.active",
                reason="fixture pending",
                options=({"id": "skip"}, {"id": "keep"}),
            ),
        )
    )

    with pytest.raises(PlanResolutionError, match="unresolved decision requests"):
        resolve_conversion_plan(plan, policy=compatible_policy())


def test_resolve_conversion_plan_rejects_strict_unresolved_ambiguity() -> None:
    plan = _make_plan(
        decision_requests=(
            DecisionRequest(
                decision_id="names.truncate",
                field="canonical.names.characters.Crono",
                reason="fixed-width output",
                options=({"id": "truncate"},),
            ),
        )
    )

    with pytest.raises(PlanResolutionError, match="unresolved decision requests"):
        resolve_conversion_plan(plan, policy=strict_policy())


def test_resolve_conversion_plan_rejects_lossy_fail_and_required_sidecar() -> None:
    lossy_plan = _make_plan(
        losses=(
            PlanLoss(
                field="canonical.names.characters.Crono",
                class_="lossy",
                reason="truncated",
            ),
        )
    )

    with pytest.raises(PlanResolutionError, match="lossy conversion rejected"):
        resolve_conversion_plan(lossy_plan, policy=strict_policy())

    required_sidecar_policy = replace(compatible_policy(), sidecar=SidecarMode.REQUIRED)
    with pytest.raises(PlanResolutionError, match="requires sidecar support"):
        resolve_conversion_plan(lossy_plan, policy=required_sidecar_policy)


def test_resolve_conversion_plan_deduplicates_unresolved_warning() -> None:
    warning = "1 unresolved decision request(s) remain after policy resolution"
    plan = _make_plan(
        decision_requests=(
            DecisionRequest(
                decision_id="party.toggle",
                field="canonical.party.active",
                reason="fixture pending",
                options=({"id": "skip"},),
            ),
        ),
        warnings=(warning,),
    )

    resolved = resolve_conversion_plan(
        plan,
        policy=replace(compatible_policy(), interactive=True),
    )

    assert resolved.warnings == (warning,)


def test_resolve_conversion_plan_ignores_nonmatching_overrides() -> None:
    plan = _make_plan(
        decision_requests=(
            DecisionRequest(
                decision_id="party.toggle",
                field="canonical.party.active",
                reason="fixture pending",
                options=({"id": "skip"},),
            ),
        )
    )

    resolved = resolve_conversion_plan(
        plan,
        policy=replace(
            compatible_policy(),
            interactive=True,
            decision_overrides={"other.key": "policy-ignore"},
        ),
        supplied_decisions=(
            AppliedDecision(
                decision_id="other.id",
                field="other.field",
                resolution="file-ignore",
                source="decision_file",
            ),
        ),
        cli_overrides=(DecisionOverride(key="other.cli", resolution="cli-ignore"),),
    )

    assert resolved.decision_requests[0].decision_id == "party.toggle"
    assert resolved.applied_decisions == ()


def test_build_conversion_report_uses_resolved_plan_shape() -> None:
    resolved = resolve_conversion_plan(
        _make_plan(
            decision_requests=(
                DecisionRequest(
                    decision_id="party.toggle",
                    field="canonical.party.active",
                    field_group="party",
                    reason="fixture pending",
                    options=({"id": "skip"},),
                ),
            ),
            warnings=("planner kept party blocked",),
            preserve_regions=(PreserveRegion(space="slot", start=0, end=0x27FF),),
            preserved_target_features=(
                PreservedTargetFeature(
                    field="canonical.party.active",
                    class_="preserve_target",
                    reason="fixture pending",
                ),
            ),
            blocked_field_groups=(BlockedFieldGroup(group="party", reason="fixture pending"),),
        ),
        policy=replace(compatible_policy(), interactive=True),
    )

    report = build_conversion_report(
        resolved,
        byte_diff_summary={"changed_ranges": []},
        sidecar_written=False,
        template_compatibility=_template_compatibility_payload(),
        template_selection=_template_selection_payload(),
        template_band_validation=_template_band_validation_payload(),
    )

    assert report.status == "warning"
    assert report.mapped_fields == ("canonical.names.epoch",)
    assert report.unresolved_decision_requests[0].decision_id == "party.toggle"
    assert report.preserved_regions == ("slot:0x0000-0x27FF",)
    assert report.byte_diff_summary == {"changed_ranges": []}
    assert report.template_compatibility == _template_compatibility_payload()
    assert report.template_selection == _template_selection_payload()
    assert report.template_band_validation == _template_band_validation_payload()
    assert report.sidecar_recommendation is None
    assert report.outcome_summary == _outcome_summary_payload(
        preservation_posture={
            "source_absent": [],
            "unresolved_mapping": ["canonical.party.active"],
            "archive_exhausted": [],
            "blocked_on_new_evidence": [],
        },
        resolution_status="needs_decision",
    )


def test_build_conversion_report_derives_ok_error_and_manual_statuses() -> None:
    ok_report = build_conversion_report(_make_plan())
    error_report = build_conversion_report(
        _make_plan(
            issues=(
                PlanIssue(
                    field_group="names",
                    classification="blocked",
                    severity="error",
                    message="stop",
                ),
            )
        )
    )
    preserve_report = build_conversion_report(
        _make_plan(
            issues=(
                PlanIssue(
                    field_group="resources",
                    classification="preserve_target",
                    severity="info",
                    message="preserve target",
                ),
            ),
            blocked_field_groups=(),
        )
    )
    manual_report = build_conversion_report(_make_plan(), status="warning")

    assert ok_report.status == "ok"
    assert error_report.status == "error"
    assert preserve_report.status == "warning"
    assert manual_report.status == "warning"


def test_build_conversion_report_classifies_preservation_posture_for_ct_boundaries() -> None:
    report = build_conversion_report(
        _make_plan(
            preserved_target_features=(
                PreservedTargetFeature(
                    field="canonical.inventory.key_item[0x5001]",
                    class_="preserve_target",
                    reason="preserved target-only key_item item 0x5001",
                ),
                PreservedTargetFeature(
                    field="canonical.characters.current_mp",
                    class_="preserve_target",
                    reason="DS MP field location is unknown in the current corpus",
                ),
                PreservedTargetFeature(
                    field="canonical.characters.Crono.exp",
                    class_="preserve_target",
                    reason="DS EXP field remains provisional in the current corpus",
                ),
                PreservedTargetFeature(
                    field="canonical.progress.world",
                    class_="preserve_target",
                    reason="world/map word still carries unresolved era semantics",
                ),
                PreservedTargetFeature(
                    field="canonical.progress.position",
                    class_="preserve_target",
                    reason="position mapping not implemented",
                ),
                PreservedTargetFeature(
                    field="canonical.names",
                    class_="preserve_target",
                    reason="source names are absent; preserving target template value",
                ),
            ),
            blocked_field_groups=(),
        )
    )

    assert report.outcome_summary == _outcome_summary_payload(
        preserved=["names", "characters", "inventory", "progress"],
        blocked=[],
        preservation_posture={
            "source_absent": [
                "canonical.inventory.key_item[0x5001]",
                "canonical.names",
            ],
            "unresolved_mapping": ["canonical.progress.position"],
            "archive_exhausted": [
                "canonical.characters.Crono.exp",
                "canonical.characters.current_mp",
            ],
            "blocked_on_new_evidence": ["canonical.progress.world"],
        },
        continuation_status="unknown",
    )


def test_confirmed_fair_resources_wait_for_coupling_evidence_in_report() -> None:
    fields = ("canonical.resources.cat_food", "canonical.resources.silver_points")
    report = build_conversion_report(
        _make_plan(
            preserved_target_features=tuple(
                PreservedTargetFeature(
                    field=field,
                    class_="preserve_target",
                    reason=(
                        "mapped in both formats; coupled fair or household state is not write-owned"
                    ),
                )
                for field in fields
            ),
            blocked_field_groups=(),
        )
    )

    assert report.outcome_summary is not None
    posture = report.outcome_summary["preservation_posture"]
    assert posture["blocked_on_new_evidence"] == list(fields)
    assert posture["unresolved_mapping"] == []


def test_build_conversion_report_raises_warning_for_risky_template_compatibility() -> None:
    report = build_conversion_report(
        _make_plan(),
        template_compatibility={
            "classification": "risky",
            "score": 70,
            "source_band": {
                "band_id": "late_open_hub",
                "label": "End of Time / Late-Open Hub",
                "confidence": "strong",
                "map_id": 464,
                "position": {"x": 24, "y": 22},
                "reasons": [],
            },
            "target_band": {
                "band_id": "final_approach",
                "label": "Final Approach / Lavos Area",
                "confidence": "strong",
                "map_id": 474,
                "position": {"x": 11, "y": 60},
                "reasons": [],
            },
            "reasons": ["related progression families"],
        },
    )

    assert report.status == "warning"
    assert report.outcome_summary == _outcome_summary_payload(preserved=[], blocked=[])


def test_report_trusts_continuation_when_output_matches_trusted_template() -> None:
    report = build_conversion_report(
        _make_plan(),
        template_compatibility=_template_compatibility_payload(),
        template_selection=_template_selection_payload(),
        template_band_validation=_template_band_validation_payload(
            source_output_classification="compatible"
        ),
    )

    assert report.outcome_summary == _outcome_summary_payload(
        preserved=[],
        blocked=[],
        continuation_status="trusted",
    )


def test_build_conversion_report_keeps_manual_validated_continuation_as_risky() -> None:
    report = build_conversion_report(
        _make_plan(),
        template_compatibility=_template_compatibility_payload(),
        template_band_validation=_template_band_validation_payload(
            source_output_classification="compatible"
        ),
    )

    assert report.outcome_summary == _outcome_summary_payload(
        preserved=[],
        blocked=[],
        continuation_status="risky",
    )


def test_build_conversion_report_keeps_compatible_template_preflight_as_risky() -> None:
    report = build_conversion_report(
        _make_plan(),
        template_compatibility=_template_compatibility_payload(),
    )

    assert report.outcome_summary == _outcome_summary_payload(
        preserved=[],
        blocked=[],
        continuation_status="risky",
    )


def test_build_conversion_report_marks_override_only_template_selection_as_risky() -> None:
    payload = _template_selection_payload()
    payload["selection_policy"] = {
        "action": "require_override",
        "override_flag": "--allow-untrusted-template",
        "reasons": ["template remains untrusted without operator override"],
    }
    report = build_conversion_report(
        _make_plan(),
        template_compatibility=_template_compatibility_payload(),
        template_selection=payload,
        template_band_validation=_template_band_validation_payload(
            source_output_classification="compatible"
        ),
    )

    assert report.outcome_summary == _outcome_summary_payload(
        preserved=[],
        blocked=[],
        continuation_status="risky",
    )


def test_build_conversion_report_marks_shifted_output_as_risky_when_template_was_trusted() -> None:
    payload = _template_band_validation_payload(
        classification="shifted",
        source_output_classification="compatible",
    )
    payload["output_band"] = {
        "band_id": "final_approach",
        "label": "Final Approach / Lavos Area",
        "confidence": "strong",
        "map_id": 474,
        "position": {"x": 11, "y": 60},
        "reasons": ["output no longer matches the selected template band"],
    }
    payload["reasons"] = [
        "output progression band no longer matches the selected template band",
    ]

    report = build_conversion_report(
        _make_plan(),
        template_compatibility=_template_compatibility_payload(),
        template_selection=_template_selection_payload(),
        template_band_validation=payload,
    )

    assert report.status == "warning"
    assert report.outcome_summary == _outcome_summary_payload(
        preserved=[],
        blocked=[],
        continuation_status="risky",
    )


def test_build_conversion_report_marks_unknown_output_as_unknown_when_template_was_trusted() -> (
    None
):
    payload = _template_band_validation_payload(
        classification="unknown",
        source_output_classification="compatible",
    )
    payload["output_band"] = {
        "band_id": "unknown",
        "label": "Unknown",
        "confidence": "unknown",
        "map_id": 123,
        "position": {"x": 9, "y": 9},
        "reasons": ["output band is not a recognized DS target/output progression band"],
    }
    payload["reasons"] = ["output progression band is unknown after write"]

    report = build_conversion_report(
        _make_plan(),
        template_compatibility=_template_compatibility_payload(),
        template_selection=_template_selection_payload(),
        template_band_validation=payload,
    )

    assert report.status == "warning"
    assert report.outcome_summary == _outcome_summary_payload(
        preserved=[],
        blocked=[],
        continuation_status="unknown",
    )


def test_build_conversion_report_marks_blocked_continuation_for_incompatible_template() -> None:
    report = build_conversion_report(
        _make_plan(),
        template_compatibility=_template_compatibility_payload(classification="incompatible"),
    )

    assert report.outcome_summary == _outcome_summary_payload(
        preserved=[],
        blocked=[],
        continuation_status="blocked",
    )


def test_report_keeps_incompatible_template_blocked_after_band_validation() -> None:
    report = build_conversion_report(
        _make_plan(),
        template_compatibility=_template_compatibility_payload(classification="incompatible"),
        template_band_validation=_template_band_validation_payload(
            classification="matches_template",
            source_output_classification="risky",
        ),
    )

    assert report.outcome_summary == _outcome_summary_payload(
        preserved=[],
        blocked=[],
        continuation_status="blocked",
    )


def test_build_conversion_report_marks_blocked_continuation_for_blocked_selection_policy() -> None:
    payload = _template_selection_payload()
    payload["selection_policy"] = {
        "action": "block",
        "override_flag": None,
        "reasons": ["blocked by policy"],
    }
    report = build_conversion_report(
        _make_plan(),
        template_selection=payload,
    )

    assert report.outcome_summary == _outcome_summary_payload(
        preserved=[],
        blocked=[],
        continuation_status="blocked",
    )


def test_report_marks_unknown_continuation_for_unknown_template_compatibility() -> None:
    report = build_conversion_report(
        _make_plan(),
        template_compatibility=_template_compatibility_payload(classification="unknown"),
    )

    assert report.outcome_summary == _outcome_summary_payload(
        preserved=[],
        blocked=[],
        continuation_status="unknown",
    )


def test_build_conversion_report_raises_warning_for_shifted_template_band_validation() -> None:
    report = build_conversion_report(
        _make_plan(),
        template_band_validation=_template_band_validation_payload(
            classification="shifted",
        ),
    )

    assert report.status == "warning"


def test_build_conversion_report_drops_invalid_template_compatibility_shape() -> None:
    report = build_conversion_report(
        _make_plan(),
        template_compatibility={"classification": "unexpected"},
    )

    assert report.status == "ok"
    assert report.template_compatibility is None


def test_build_conversion_report_accepts_valid_template_compatibility_without_positions() -> None:
    payload = _template_compatibility_payload()
    source_band = cast(dict[str, object], payload["source_band"])
    target_band = cast(dict[str, object], payload["target_band"])
    source_band["position"] = None
    target_band["position"] = None

    report = build_conversion_report(_make_plan(), template_compatibility=payload)

    assert report.status == "ok"
    assert report.template_compatibility == payload


def test_build_conversion_report_accepts_valid_template_selection() -> None:
    payload = _template_selection_payload()

    report = build_conversion_report(_make_plan(), template_selection=payload)

    assert report.status == "ok"
    assert report.template_selection == payload


def test_build_conversion_report_drops_template_selection_with_mismatched_spawn_profile() -> None:
    payload = _template_selection_payload()
    spawn_safety = cast(dict[str, object], payload["spawn_safety"])
    spawn_safety["profile_id"] = "late_open_hub_anchor"

    report = build_conversion_report(_make_plan(), template_selection=payload)

    assert report.template_selection is None


def test_build_conversion_report_drops_template_selection_with_unknown_spawn_profile() -> None:
    payload = _template_selection_payload()
    payload["spawn_profile_id"] = "missing_profile"
    spawn_safety = cast(dict[str, object], payload["spawn_safety"])
    spawn_safety["profile_id"] = "missing_profile"

    report = build_conversion_report(_make_plan(), template_selection=payload)

    assert report.template_selection is None


def test_build_conversion_report_drops_template_selection_with_incompatible_spawn_level() -> None:
    payload = _template_selection_payload()
    payload["support_level"] = "supporting_only"

    report = build_conversion_report(_make_plan(), template_selection=payload)

    assert report.template_selection is None


def test_load_safe_spawn_profiles_returns_empty_for_invalid_profiles_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _bad_loads(_text: str) -> dict[str, object]:
        return {"profiles": []}

    monkeypatch.setattr(
        report_module.json,
        "loads",
        _bad_loads,
    )

    assert report_module._load_safe_spawn_profiles() == {}  # pyright: ignore[reportPrivateUsage]


def test_build_conversion_report_accepts_valid_template_band_validation() -> None:
    payload = _template_band_validation_payload()

    report = build_conversion_report(_make_plan(), template_band_validation=payload)

    assert report.status == "ok"
    assert report.template_band_validation == payload


def test_build_conversion_report_accepts_template_band_validation_object_with_to_dict() -> None:
    payload = _template_band_validation_payload()

    class _TemplateBandObject:
        def to_dict(self) -> dict[str, object]:
            return payload

    report = build_conversion_report(
        _make_plan(),
        template_band_validation=_TemplateBandObject(),
    )

    assert report.template_band_validation == payload


def test_build_conversion_report_drops_invalid_template_selection_shape() -> None:
    report = build_conversion_report(
        _make_plan(),
        template_selection={"template_id": "bad"},
    )

    assert report.status == "ok"
    assert report.template_selection is None


def test_build_conversion_report_drops_invalid_template_band_validation_shape() -> None:
    report = build_conversion_report(
        _make_plan(),
        template_band_validation={"classification": "matches_template"},
    )

    assert report.status == "ok"
    assert report.template_band_validation is None


def test_build_conversion_report_drops_template_band_validation_with_invalid_classification() -> (
    None
):
    payload = _template_band_validation_payload(classification="bad")

    report = build_conversion_report(_make_plan(), template_band_validation=payload)

    assert report.template_band_validation is None


def test_build_conversion_report_drops_template_band_validation_with_invalid_reasons() -> None:
    payload = _template_band_validation_payload()
    payload["reasons"] = [1]

    report = build_conversion_report(_make_plan(), template_band_validation=payload)

    assert report.template_band_validation is None


def test_build_conversion_report_drops_template_band_validation_with_bad_to_dict_shape() -> None:
    class _BadTemplateBandObject:
        def to_dict(self) -> list[object]:
            return []

    report = build_conversion_report(
        _make_plan(),
        template_band_validation=_BadTemplateBandObject(),
    )

    assert report.template_band_validation is None


def test_build_conversion_report_drops_template_band_validation_with_noncallable_to_dict() -> None:
    class _NonCallableTemplateBandObject:
        to_dict: ClassVar[dict[str, str]] = {"classification": "bad"}

    report = build_conversion_report(
        _make_plan(),
        template_band_validation=_NonCallableTemplateBandObject(),
    )

    assert report.template_band_validation is None


def test_build_conversion_report_drops_template_band_validation_with_invalid_target_band() -> None:
    payload = _template_band_validation_payload()
    output_band = cast(dict[str, object], payload["output_band"])
    output_band["band_id"] = "prehistoric_arc"

    report = build_conversion_report(_make_plan(), template_band_validation=payload)

    assert report.template_band_validation is None


def test_build_conversion_report_accepts_template_selection_object_with_to_dict() -> None:
    payload = _template_selection_payload()

    class _SelectionObject:
        def to_dict(self) -> dict[str, object]:
            return payload

    report = build_conversion_report(_make_plan(), template_selection=_SelectionObject())

    assert report.template_selection == payload


def test_build_conversion_report_drops_template_selection_with_bad_to_dict_shape() -> None:
    class _BadSelectionObject:
        def to_dict(self) -> list[object]:
            return []

    report = build_conversion_report(_make_plan(), template_selection=_BadSelectionObject())

    assert report.template_selection is None


def test_build_conversion_report_drops_template_selection_with_noncallable_to_dict() -> None:
    class _NonCallableSelectionObject:
        to_dict: ClassVar[dict[str, str]] = {"template_id": "bad"}

    report = build_conversion_report(
        _make_plan(),
        template_selection=_NonCallableSelectionObject(),
    )

    assert report.template_selection is None


def test_build_conversion_report_drops_template_compatibility_with_source_only_target_band() -> (
    None
):
    payload = _template_compatibility_payload()
    target_band = cast(dict[str, object], payload["target_band"])
    target_band["band_id"] = "prehistoric_arc"

    report = build_conversion_report(_make_plan(), template_compatibility=payload)

    assert report.template_compatibility is None


@pytest.mark.parametrize(
    "payload",
    [
        object(),
        type("BadCompatibility", (), {"to_dict": staticmethod(lambda: [])})(),
        {
            "classification": "compatible",
            "score": 100,
            "source_band": [],
            "target_band": _template_compatibility_payload()["target_band"],
            "reasons": [],
        },
        {
            "classification": "compatible",
            "score": 100,
            "source_band": {
                "band_id": "bad",
                "label": "Bad",
                "confidence": "strong",
                "map_id": 1,
                "position": {"x": 1, "y": 2},
                "reasons": [],
            },
            "target_band": {
                "band_id": "early_present",
                "label": "Early Present",
                "confidence": "strong",
                "map_id": 496,
                "position": {"x": 53, "y": 29},
                "reasons": [],
            },
            "reasons": [],
        },
        {
            "classification": "compatible",
            "score": 100,
            "source_band": {
                "band_id": "early_present",
                "label": 1,
                "confidence": "strong",
                "map_id": 496,
                "position": {"x": 53, "y": 29},
                "reasons": [],
            },
            "target_band": {
                "band_id": "early_present",
                "label": "Early Present",
                "confidence": "strong",
                "map_id": 496,
                "position": {"x": 53, "y": 29},
                "reasons": [],
            },
            "reasons": [],
        },
        {
            "classification": "compatible",
            "score": 100,
            "source_band": {
                "band_id": "early_present",
                "label": "Early Present",
                "confidence": "bad",
                "map_id": 496,
                "position": {"x": 53, "y": 29},
                "reasons": [],
            },
            "target_band": {
                "band_id": "early_present",
                "label": "Early Present",
                "confidence": "strong",
                "map_id": 496,
                "position": {"x": 53, "y": 29},
                "reasons": [],
            },
            "reasons": [],
        },
        {
            "classification": "compatible",
            "score": 100,
            "source_band": {
                "band_id": "early_present",
                "label": "Early Present",
                "confidence": "strong",
                "map_id": "bad",
                "position": {"x": 53, "y": 29},
                "reasons": [],
            },
            "target_band": {
                "band_id": "early_present",
                "label": "Early Present",
                "confidence": "strong",
                "map_id": 496,
                "position": {"x": 53, "y": 29},
                "reasons": [],
            },
            "reasons": [],
        },
        {
            "classification": "compatible",
            "score": 100,
            "source_band": {
                "band_id": "early_present",
                "label": "Early Present",
                "confidence": "strong",
                "map_id": 496,
                "position": [],
                "reasons": [],
            },
            "target_band": {
                "band_id": "early_present",
                "label": "Early Present",
                "confidence": "strong",
                "map_id": 496,
                "position": {"x": 53, "y": 29},
                "reasons": [],
            },
            "reasons": [],
        },
        {
            "classification": "compatible",
            "score": 100,
            "source_band": {
                "band_id": "early_present",
                "label": "Early Present",
                "confidence": "strong",
                "map_id": 496,
                "position": {"x": "bad", "y": 29},
                "reasons": [],
            },
            "target_band": {
                "band_id": "early_present",
                "label": "Early Present",
                "confidence": "strong",
                "map_id": 496,
                "position": {"x": 53, "y": 29},
                "reasons": [],
            },
            "reasons": [],
        },
        {
            "classification": "compatible",
            "score": 101,
            "source_band": _template_compatibility_payload()["source_band"],
            "target_band": _template_compatibility_payload()["target_band"],
            "reasons": [],
        },
        {
            "classification": "compatible",
            "score": 100,
            "source_band": _template_compatibility_payload()["source_band"],
            "target_band": _template_compatibility_payload()["target_band"],
            "reasons": [1],
        },
    ],
)
def test_build_conversion_report_drops_all_other_invalid_template_compatibility_shapes(
    payload: object,
) -> None:
    report = build_conversion_report(_make_plan(), template_compatibility=payload)

    assert report.status == "ok"
    assert report.template_compatibility is None


def test_build_sidecar_manifest_serializes_plan_details() -> None:
    plan = _make_plan(
        applied_decisions=(
            AppliedDecision(
                decision_id="party.toggle",
                field="canonical.party.active",
                resolution="skip",
                source="interactive",
            ),
        ),
        losses=(
            PlanLoss(
                field="canonical.names.epoch",
                class_="lossy",
                reason="truncated",
            ),
        ),
        sidecar=SidecarPlan(recommended=True, filename_suffix=".sidecar.json"),
    )

    manifest = build_sidecar_manifest(plan)

    assert manifest["game"] == "chrono-trigger"
    assert manifest["sidecar_recommendation"] == {
        "recommended": True,
        "filename_suffix": ".sidecar.json",
        "payload_keys": [],
    }
    assert manifest["losses"] == [
        {
            "field": "canonical.names.epoch",
            "class": "lossy",
            "reason": "truncated",
            "source_value": None,
            "written_value": None,
            "severity": None,
        }
    ]
    assert manifest["applied_decisions"] == [
        {
            "decision_id": "party.toggle",
            "field": "canonical.party.active",
            "resolution": "skip",
            "source": "interactive",
        }
    ]
    assert manifest["issues"] == []


def test_derive_sidecar_recommendation_infers_reverse_sidecar_shape() -> None:
    plan = _make_plan(
        losses=(
            PlanLoss(
                field="canonical.resources.cat_food",
                class_="lossy",
                reason="DS-only",
            ),
        ),
        issues=(
            PlanIssue(
                field_group="resources",
                field="canonical.resources.cat_food",
                classification="lossy",
                severity="warning",
                message="dropped",
                default_action="sidecar_when_available",
                sidecar_key="resources.cat_food",
            ),
        ),
        applied_decisions=(
            AppliedDecision(
                decision_id="reverse.losses",
                field="canonical.resources.cat_food",
                resolution="report_only",
                source="policy_default",
            ),
        ),
    )

    assert derive_sidecar_recommendation(plan) == {
        "recommended": True,
        "filename_suffix": ".saveconv.sidecar.json",
        "payload_keys": ["losses", "issues", "applied_decisions"],
    }
    manifest = build_sidecar_manifest(plan)
    assert manifest["sidecar_recommendation"] == derive_sidecar_recommendation(plan)
    assert manifest["issues"] == [
        {
            "field_group": "resources",
            "classification": "lossy",
            "severity": "warning",
            "message": "dropped",
            "field": "canonical.resources.cat_food",
            "default_action": "sidecar_when_available",
            "sidecar_key": "resources.cat_food",
        }
    ]
