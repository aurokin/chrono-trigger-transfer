from __future__ import annotations

from typing import Any, cast

import pytest

from saveconv.games.chrono_trigger.ir import CanonicalDict, ChronoTriggerIr, PositionDict
from saveconv.games.chrono_trigger.template_compatibility import (
    infer_progression_band,
    parse_template_compatibility,
    score_template_compatibility,
)


def _make_ir(
    *,
    map_id: int | None,
    position: tuple[int, int] | dict[str, object] | None,
) -> ChronoTriggerIr:
    world = None if map_id is None else {"map_id": map_id}
    if position is None:
        pos = None
    elif isinstance(position, tuple):
        pos = cast(PositionDict, {"x": position[0], "y": position[1]})
    else:
        pos = cast(PositionDict, position)
    return ChronoTriggerIr(
        meta={
            "game": "chrono-trigger",
            "source": {"format": "test", "slot": 0, "region": None},
            "parser_version": "v1",
            "checksum_valid": True,
            "warnings": [],
        },
        canonical=cast(
            CanonicalDict,
            {
            "names": {
                "characters": {
                    "Crono": None,
                    "Marle": None,
                    "Lucca": None,
                    "Robo": None,
                    "Frog": None,
                    "Ayla": None,
                    "Magus": None,
                },
                "epoch": None,
            },
            "resources": {
                "gold": None,
                "save_count": None,
                "silver_points": None,
                "cat_food": None,
            },
            "party": {"active": []},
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
                "world": world,
                "position": pos,
                "story_state": None,
            },
            },
        ),
        native={
            "source": {
                "format_specific": {},
                "offsets": {},
                "raw_checksum": {"expected": 0, "actual": 0},
            },
            "target_templates": {},
        },
        confidence={
            "canonical.progress.world": "confirmed" if map_id is not None else "unknown",
            "canonical.progress.position": "confirmed" if position is not None else "unknown",
        },
        opaque={"notes": [], "unknown_regions": []},
    )


def test_infer_progression_band_recognizes_end_of_time_anchor() -> None:
    band = infer_progression_band(_make_ir(map_id=464, position=(24, 22)))

    assert band.band_id == "late_open_hub"
    assert band.confidence == "strong"


def test_infer_progression_band_marks_sparse_present_band_as_weak() -> None:
    band = infer_progression_band(_make_ir(map_id=502, position=(145, 53)))

    assert band.band_id == "present_secondary"
    assert band.confidence == "weak"


def test_infer_progression_band_marks_sparse_present_band_as_weak_without_position() -> None:
    band = infer_progression_band(_make_ir(map_id=502, position=None))

    assert band.band_id == "present_secondary"
    assert band.confidence == "weak"


def test_infer_progression_band_handles_missing_anchor_position_as_moderate() -> None:
    band = infer_progression_band(_make_ir(map_id=464, position=None))

    assert band.band_id == "late_open_hub"
    assert band.confidence == "moderate"


def test_infer_progression_band_handles_non_anchor_final_position_as_moderate() -> None:
    band = infer_progression_band(_make_ir(map_id=474, position=(12, 60)))

    assert band.band_id == "final_approach"
    assert band.confidence == "moderate"


def test_infer_progression_band_handles_missing_final_position_as_moderate() -> None:
    band = infer_progression_band(_make_ir(map_id=474, position=None))

    assert band.band_id == "final_approach"
    assert band.confidence == "moderate"


def test_infer_progression_band_reasons_do_not_claim_anchor_on_moderate_match() -> None:
    band = infer_progression_band(_make_ir(map_id=474, position=(12, 60)))

    assert band.reasons == (
        "map_id 474 matches the current final-approach / Lavos-area band",
        "position does not match the trusted Lavos-area anchor",
    )


def test_infer_progression_band_fails_soft_on_malformed_position_payload() -> None:
    band = infer_progression_band(
        _make_ir(map_id=496, position=cast(dict[str, Any], {"x": "bad", "y": 29}))
    )

    assert band.band_id == "early_present"
    assert band.confidence == "moderate"


def test_infer_progression_band_fails_soft_on_missing_position_key() -> None:
    band = infer_progression_band(
        _make_ir(map_id=496, position=cast(dict[str, Any], {"x": 53}))
    )

    assert band.band_id == "early_present"
    assert band.confidence == "moderate"


def test_infer_progression_band_fails_soft_on_malformed_progress_container() -> None:
    ir = _make_ir(map_id=496, position=(53, 29))
    ir = ChronoTriggerIr(
        meta=ir.meta,
        canonical=cast(CanonicalDict, {**ir.canonical, "progress": cast(Any, None)}),
        native=ir.native,
        confidence=ir.confidence,
        opaque=ir.opaque,
    )

    band = infer_progression_band(ir)

    assert band.band_id == "unknown"
    assert band.confidence == "unknown"


def test_infer_progression_band_reports_unknown_numeric_map() -> None:
    band = infer_progression_band(_make_ir(map_id=999, position=(1, 2)))

    assert band.band_id == "unknown"
    assert band.reasons == ("map_id 999 is not yet mapped to a trusted progression band",)


def test_infer_progression_band_downgrades_unknown_world_confidence() -> None:
    ir = _make_ir(map_id=464, position=(24, 22))
    ir.confidence["canonical.progress.world"] = "unknown"

    band = infer_progression_band(ir)

    assert band.band_id == "late_open_hub"
    assert band.confidence == "unknown"


def test_infer_progression_band_marks_sparse_support_with_unconfirmed_world_as_unknown() -> None:
    ir = _make_ir(map_id=502, position=(145, 53))
    ir.confidence["canonical.progress.world"] = "provisional"

    band = infer_progression_band(ir)

    assert band.band_id == "present_secondary"
    assert band.confidence == "unknown"
    assert "supporting-band inference stays weak" in band.reasons[-1]


def test_infer_progression_band_marks_provisional_non_anchor_match_as_weak() -> None:
    ir = _make_ir(map_id=496, position=None)
    ir.confidence["canonical.progress.world"] = "provisional"

    band = infer_progression_band(ir)

    assert band.band_id == "early_present"
    assert band.confidence == "weak"


def test_score_template_compatibility_marks_same_band_as_compatible() -> None:
    result = score_template_compatibility(
        source=_make_ir(map_id=496, position=(53, 29)),
        target=_make_ir(map_id=496, position=(55, 35)),
    )

    assert result.classification == "compatible"
    assert result.score == 100


def test_score_template_compatibility_marks_weaker_same_band_as_risky() -> None:
    result = score_template_compatibility(
        source=_make_ir(map_id=496, position=(53, 29)),
        target=_make_ir(map_id=496, position=None),
    )

    assert result.classification == "risky"
    assert result.score == 80


def test_score_template_compatibility_marks_provisional_source_same_band_as_risky() -> None:
    source = _make_ir(map_id=496, position=(53, 29))
    source.confidence["canonical.progress.world"] = "provisional"

    result = score_template_compatibility(
        source=source,
        target=_make_ir(map_id=496, position=(55, 35)),
    )

    assert result.classification == "risky"
    assert result.score == 80


def test_score_template_compatibility_marks_related_late_bands_as_risky() -> None:
    result = score_template_compatibility(
        source=_make_ir(map_id=464, position=(24, 22)),
        target=_make_ir(map_id=474, position=(11, 60)),
    )

    assert result.classification == "risky"
    assert result.score == 70


def test_score_template_compatibility_marks_final_anchor_pair_as_compatible() -> None:
    result = score_template_compatibility(
        source=_make_ir(map_id=474, position=(11, 60)),
        target=_make_ir(map_id=474, position=(11, 60)),
    )

    assert result.classification == "compatible"
    assert result.score == 100


def test_score_template_compatibility_marks_sparse_support_band_as_risky() -> None:
    result = score_template_compatibility(
        source=_make_ir(map_id=502, position=(145, 53)),
        target=_make_ir(map_id=502, position=(133, 33)),
    )

    assert result.classification == "risky"
    assert result.score == 55


def test_score_template_compatibility_marks_sparse_support_cross_band_as_unknown() -> None:
    result = score_template_compatibility(
        source=_make_ir(map_id=502, position=(145, 53)),
        target=_make_ir(map_id=496, position=(55, 35)),
    )

    assert result.classification == "unknown"
    assert result.score == 35


def test_score_template_compatibility_marks_cross_family_bands_as_incompatible() -> None:
    result = score_template_compatibility(
        source=_make_ir(map_id=496, position=(53, 29)),
        target=_make_ir(map_id=474, position=(11, 60)),
    )

    assert result.classification == "incompatible"
    assert result.score == 20


def test_score_template_compatibility_marks_unknown_when_source_band_missing() -> None:
    result = score_template_compatibility(
        source=_make_ir(map_id=None, position=None),
        target=_make_ir(map_id=464, position=(24, 22)),
    )

    assert result.classification == "unknown"
    assert result.score == 40


def test_score_template_compatibility_marks_unknown_when_target_band_missing() -> None:
    result = score_template_compatibility(
        source=_make_ir(map_id=464, position=(24, 22)),
        target=_make_ir(map_id=None, position=None),
    )

    assert result.classification == "unknown"
    assert result.score == 40


def test_parse_template_compatibility_round_trips_valid_payload() -> None:
    payload = score_template_compatibility(
        source=_make_ir(map_id=474, position=(11, 60)),
        target=_make_ir(map_id=474, position=(11, 60)),
    ).to_dict()

    parsed = parse_template_compatibility(payload)

    assert parsed is not None
    assert parsed.to_dict() == payload


def test_parse_template_compatibility_returns_existing_object() -> None:
    compatibility = score_template_compatibility(
        source=_make_ir(map_id=474, position=(11, 60)),
        target=_make_ir(map_id=474, position=(11, 60)),
    )

    parsed = parse_template_compatibility(compatibility)

    assert parsed is compatibility


@pytest.mark.parametrize(
    "payload",
    [
        [],
        {"classification": "compatible"},
        {
            "classification": "compatible",
            "score": -1,
            "source_band": {},
            "target_band": {},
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
                "position": None,
                "reasons": [1],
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
                "position": None,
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
            "reasons": [1],
        },
    ],
)
def test_parse_template_compatibility_rejects_invalid_payloads(payload: object) -> None:
    assert parse_template_compatibility(payload) is None
