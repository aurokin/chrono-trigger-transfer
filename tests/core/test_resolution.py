from __future__ import annotations

from dataclasses import replace
from typing import ClassVar, cast

import pytest

from saveconv.core.errors import PlanResolutionError
from saveconv.core.plans.conversion_plan import (
    BlockedFieldGroup,
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PlanLoss,
    PlanMeta,
    PreservedTargetFeature,
    PreserveRegion,
    SidecarCapture,
    SidecarPlan,
)
from saveconv.core.plans.report import build_conversion_report
from saveconv.core.plans.resolve import resolve_conversion_plan
from saveconv.core.policies.mismatch_policy import (
    LossyBehavior,
    SidecarMode,
    compatible_policy,
)
from saveconv.core.sidecars.manifest import derive_sidecar_recommendation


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

        "continuation_status": continuation_status,
    }


def _make_plan(
    *,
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


        losses=losses,
        warnings=warnings,
        preserve_regions=preserve_regions,
        issues=issues,
        preserved_target_features=preserved_target_features,
        blocked_field_groups=blocked_field_groups,
        sidecar=sidecar,
    )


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
        resolve_conversion_plan(
            lossy_plan, policy=replace(compatible_policy(), on_lossy=LossyBehavior.FAIL)
        )

    required_sidecar_policy = replace(compatible_policy(), sidecar=SidecarMode.REQUIRED)
    with pytest.raises(PlanResolutionError, match="requires sidecar support"):
        resolve_conversion_plan(lossy_plan, policy=required_sidecar_policy)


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


def test_explicit_sidecar_plan_sets_the_recommendation() -> None:
    plan = _make_plan(sidecar=SidecarPlan(recommended=True, filename_suffix=".sidecar.json"))

    assert derive_sidecar_recommendation(plan) == {
        "recommended": True,
        "filename_suffix": ".sidecar.json",
        "payload_keys": [],
    }


def test_sidecar_recommendation_follows_captures_not_unrestorable_losses() -> None:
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
    )

    assert derive_sidecar_recommendation(plan) is None
    captured = replace(
        plan,
        sidecar_captures=(
            SidecarCapture("canonical.resources.gold", 20_000_000, 0xFFFFFF, "clamped"),
        ),
    )
    assert derive_sidecar_recommendation(captured) == {
        "recommended": True,
        "filename_suffix": ".saveconv.sidecar.json",
        "payload_keys": ["entries"],
    }


def test_grouped_loss_requires_all_named_captures() -> None:
    loss = PlanLoss("records", "lossy", "record keeping", capture_fields=("map", "music"))
    policy = replace(compatible_policy(), sidecar=SidecarMode.REQUIRED)
    partial = replace(_make_plan(losses=(loss,)),
                      sidecar_captures=(SidecarCapture("map", "01", "", "r"),))
    with pytest.raises(PlanResolutionError, match="music"):
        resolve_conversion_plan(partial, policy=policy)
    full = replace(partial, sidecar_captures=(*partial.sidecar_captures,
                                           SidecarCapture("music", "02", "", "r")))
    assert resolve_conversion_plan(full, policy=policy).losses == (loss,)
    assert loss.to_dict()["capture_fields"] == ["map", "music"]


def test_build_conversion_report_uses_resolved_plan_shape() -> None:
    resolved = resolve_conversion_plan(
        _make_plan(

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
        policy=compatible_policy(),
    )

    report = build_conversion_report(
        resolved,
        byte_diff_summary={"changed_ranges": []},
        sidecar_written=False,
        template_compatibility=_template_compatibility_payload(),
        template_band_validation=_template_band_validation_payload(),
    )

    assert report.status == "warning"
    assert report.mapped_fields == ("canonical.names.epoch",)
    assert report.preserved_regions == ("slot:0x0000-0x27FF",)
    assert report.byte_diff_summary == {"changed_ranges": []}
    assert report.template_compatibility == _template_compatibility_payload()
    assert report.template_band_validation == _template_band_validation_payload()
    assert report.sidecar_recommendation is None
    assert report.outcome_summary == _outcome_summary_payload(
        preservation_posture={
            "source_absent": [],
            "unresolved_mapping": ["canonical.party.active"],
            "archive_exhausted": [],
            "blocked_on_new_evidence": [],
        },

    )
