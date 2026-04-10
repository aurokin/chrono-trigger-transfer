from __future__ import annotations

from typing import Any, cast

import pytest

import saveconv.games.chrono_trigger.template_compatibility as tc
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
    format_id: str = "ds-raw",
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
            "source": {"format": format_id, "slot": 0, "region": None},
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
                "format_specific": {"world_raw": map_id} if format_id.startswith("snes") else {},
                "offsets": {},
                "raw_checksum": {"expected": 0, "actual": 0},
            },
            "target_templates": {},
        },
        confidence={
            "canonical.progress.world": (
                "provisional"
                if map_id is not None and format_id.startswith("snes")
                else ("confirmed" if map_id is not None else "unknown")
            ),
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


def test_infer_progression_band_uses_world_raw_fallback_for_unknown_source_format() -> None:
    ir = _make_ir(map_id=496, position=(55, 35), format_id="test")
    ir.native["source"]["format_specific"] = {"world_raw": 499}
    ir.canonical["progress"]["world"] = {"map_id": 499}
    ir.confidence["canonical.progress.world"] = "provisional"

    band = infer_progression_band(ir)

    assert band.band_id == "prehistoric_arc"


def test_infer_progression_band_uses_ds_hint_fallback_for_unknown_source_format() -> None:
    ir = _make_ir(map_id=496, position=(55, 35), format_id="test")
    ir.native["source"]["format_specific"] = {"game_counter": 1}

    band = infer_progression_band(ir)

    assert band.band_id == "early_present"


def test_infer_progression_band_returns_unknown_without_native_hints() -> None:
    ir = _make_ir(map_id=496, position=(55, 35), format_id="test")
    ir.native["source"]["format_specific"] = {}

    band = infer_progression_band(ir)

    assert band.band_id == "unknown"


def test_known_anchor_returns_empty_for_missing_band() -> None:
    known_anchor = cast(Any, tc._known_anchor)  # pyright: ignore[reportPrivateUsage]

    assert known_anchor(format_family="ds", band_id="missing_band") == (set(), set())


def test_known_anchor_ignores_malformed_position_entries(monkeypatch: pytest.MonkeyPatch) -> None:
    known_anchor = cast(Any, tc._known_anchor)  # pyright: ignore[reportPrivateUsage]
    band_definitions = cast(
        dict[str, Any],
        tc._BAND_DEFINITIONS,  # pyright: ignore[reportPrivateUsage]
    )
    mutated = {
        "snes": {"world_values": [496], "positions": [[55, 35]]},
        "ds": {"world_values": [496], "positions": [[53, 29], ["bad", 29], [55]]},
    }
    monkeypatch.setitem(cast(dict[str, Any], band_definitions["early_present"]), "anchors", mutated)

    world_values, positions = known_anchor(format_family="ds", band_id="early_present")

    assert world_values == {496}
    assert positions == {(53, 29)}


def test_support_level_returns_unknown_for_unrecognized_format_family() -> None:
    support_level = cast(
        Any,
        tc._support_level,  # pyright: ignore[reportPrivateUsage]
    )

    assert support_level(format_family="other", band_id="early_present") == "unknown"


def test_support_level_returns_unknown_for_invalid_data_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    support_level = cast(
        Any,
        tc._support_level,  # pyright: ignore[reportPrivateUsage]
    )
    band_definitions = cast(
        dict[str, Any],
        tc._BAND_DEFINITIONS,  # pyright: ignore[reportPrivateUsage]
    )
    monkeypatch.setitem(
        cast(dict[str, Any], band_definitions["early_present"]),
        "support_by_format",
        {"ds": "bad"},
    )

    assert support_level(format_family="ds", band_id="early_present") == "unknown"


def test_anchor_band_confidence_marks_supporting_only_confirmed_world_as_weak() -> None:
    anchor_band_confidence = cast(
        Any,
        tc._anchor_band_confidence,  # pyright: ignore[reportPrivateUsage]
    )

    assert (
        anchor_band_confidence(
            world_confidence="confirmed",
            position_confidence="unknown",
            position_matches_anchor=False,
            support_level="supporting_only",
        )
        == "weak"
    )


def test_anchor_band_confidence_marks_supporting_only_unconfirmed_world_as_unknown() -> None:
    anchor_band_confidence = cast(
        Any,
        tc._anchor_band_confidence,  # pyright: ignore[reportPrivateUsage]
    )

    assert (
        anchor_band_confidence(
            world_confidence="unknown",
            position_confidence="unknown",
            position_matches_anchor=False,
            support_level="supporting_only",
        )
        == "unknown"
    )


def test_anchor_band_confidence_marks_source_only_unknown_world_as_unknown() -> None:
    anchor_band_confidence = cast(
        Any,
        tc._anchor_band_confidence,  # pyright: ignore[reportPrivateUsage]
    )

    assert (
        anchor_band_confidence(
            world_confidence="unknown",
            position_confidence="confirmed",
            position_matches_anchor=True,
            support_level="source_only",
        )
        == "unknown"
    )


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

    assert band.reasons[0] == "map_id 474 matches the current final-approach / Lavos-area band"
    assert band.reasons[1] == "position (12, 60) does not match a known Lavos-area anchor"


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


def test_infer_progression_band_recognizes_snes_prehistoric_source_band() -> None:
    band = infer_progression_band(
        _make_ir(map_id=499, position=(68, 90), format_id="snes-raw")
    )

    assert band.band_id == "prehistoric_arc"
    assert band.confidence == "weak"


def test_infer_progression_band_recognizes_snes_ocean_palace_source_band() -> None:
    band = infer_progression_band(
        _make_ir(map_id=404, position=(10, 23), format_id="snes-raw")
    )

    assert band.band_id == "ocean_palace_crisis"
    assert band.confidence == "weak"


def test_infer_progression_band_recognizes_snes_late_open_hub_source_band() -> None:
    band = infer_progression_band(
        _make_ir(map_id=464, position=(24, 22), format_id="snes-raw")
    )

    assert band.band_id == "late_open_hub"
    assert band.confidence == "weak"


def test_infer_progression_band_recognizes_snes_late_endgame_open_source_band() -> None:
    band = infer_progression_band(
        _make_ir(map_id=325, position=(2, 23), format_id="snes-raw")
    )

    assert band.band_id == "late_endgame_open"
    assert band.confidence == "weak"


def test_infer_progression_band_recognizes_snes_final_approach_source_band() -> None:
    band = infer_progression_band(
        _make_ir(map_id=474, position=(11, 60), format_id="snes-raw")
    )

    assert band.band_id == "final_approach"
    assert band.confidence == "weak"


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
    source = _make_ir(map_id=496, position=(55, 35), format_id="snes-raw")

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


def test_score_template_compatibility_marks_ocean_palace_to_late_hub_as_unknown() -> None:
    result = score_template_compatibility(
        source=_make_ir(map_id=404, position=(10, 23), format_id="snes-raw"),
        target=_make_ir(map_id=464, position=(24, 22)),
    )

    assert result.classification == "unknown"
    assert result.score == 45


def test_score_template_compatibility_marks_late_endgame_open_to_final_as_unknown() -> None:
    result = score_template_compatibility(
        source=_make_ir(map_id=325, position=(2, 23), format_id="snes-raw"),
        target=_make_ir(map_id=474, position=(11, 60)),
    )

    assert result.classification == "unknown"
    assert result.score == 40


def test_score_template_compatibility_same_source_only_band_is_risky_not_trusted() -> None:
    result = score_template_compatibility(
        source=_make_ir(map_id=499, position=(68, 90), format_id="snes-raw"),
        target=_make_ir(map_id=499, position=(68, 104), format_id="snes-raw"),
    )

    assert result.classification == "risky"
    assert "same trusted progression band" not in result.reasons
    assert "same progression band" in result.reasons[0]


def test_score_template_compatibility_marks_prehistoric_source_as_incompatible_with_early_ds(
) -> None:
    result = score_template_compatibility(
        source=_make_ir(map_id=499, position=(68, 90), format_id="snes-raw"),
        target=_make_ir(map_id=496, position=(55, 35)),
    )

    assert result.classification == "incompatible"
    assert result.score == 20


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
                "band_id": "prehistoric_arc",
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
