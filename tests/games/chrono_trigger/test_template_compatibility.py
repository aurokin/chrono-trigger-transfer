from __future__ import annotations

from typing import Any, cast

import pytest

import saveconv.games.chrono_trigger.template_compatibility as tc
from saveconv.games.chrono_trigger.ir import CanonicalDict, ChronoTriggerIr, PositionDict
from saveconv.games.chrono_trigger.template_compatibility import (
    ProgressionBand,
    TemplateCandidate,
    TemplateCompatibility,
    assess_template_selection_policy,
    catalog_template_candidates,
    infer_progression_band,
    parse_template_candidate,
    parse_template_compatibility,
    rank_template_candidates,
    score_template_candidate,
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


def test_catalog_template_candidates_includes_primary_templates_for_trusted_bands() -> None:
    candidates = catalog_template_candidates(include_supporting_only=False)
    primary_by_band = {
        candidate.band_id: candidate.template_id
        for candidate in candidates
        if candidate.selection_role == "primary"
    }

    assert primary_by_band["early_present"] == "gbatemp_jp_slot1"
    assert primary_by_band["late_open_hub"] == "dethguild_slot1"
    assert primary_by_band["final_approach"] == "gamefaqs_18485_slot1"
    assert "present_secondary" not in primary_by_band


def test_catalog_template_candidates_expose_family_ids() -> None:
    candidates = catalog_template_candidates()
    family_by_template = {candidate.template_id: candidate.family_id for candidate in candidates}

    assert family_by_template["dethguild_slot1"] == "dethguild"
    assert family_by_template["gamefaqs_18485_slot2"] == "gamefaqs_18485"


def test_catalog_template_candidates_expose_spawn_profiles() -> None:
    candidates = catalog_template_candidates()
    by_template = {candidate.template_id: candidate.to_dict() for candidate in candidates}

    assert by_template["gbatemp_jp_slot1"]["spawn_profile_id"] == "early_present_anchor"
    assert by_template["gbatemp_jp_slot1"]["spawn_safety"]["level"] == "trusted_anchor"
    assert (
        by_template["gamefaqs_18485_slot1"]["spawn_profile_id"]
        == "final_approach_stable_anchor"
    )
    assert by_template["gamefaqs_18485_slot1"]["spawn_safety"]["level"] == "conditional_anchor"
    assert (
        by_template["gamefaqs_18484_slot3"]["spawn_profile_id"]
        == "final_approach_mixed_supporting"
    )
    assert by_template["gamefaqs_18484_slot3"]["spawn_safety"]["level"] == "supporting_only"
    assert by_template["reddit_drastic_slot1"]["spawn_safety"]["level"] == "supporting_only"


def test_catalog_template_candidates_can_exclude_supporting_only_entries() -> None:
    candidates = catalog_template_candidates(include_supporting_only=False)

    assert all(candidate.support_level == "trusted" for candidate in candidates)
    assert all(candidate.band_id != "present_secondary" for candidate in candidates)


def test_catalog_template_candidates_expose_active_party_shapes() -> None:
    candidates = catalog_template_candidates()
    by_template = {candidate.template_id: candidate.active_party for candidate in candidates}

    assert by_template["gbatemp_jp_slot1"] == ("Crono",)
    assert by_template["gamefaqs_18484_slot1"] == ("Crono", "Marle")
    assert by_template["dethguild_slot3"] == ("Crono", "Frog", "Ayla")


def test_late_open_family_cue_exposes_clean_three_slot_reason() -> None:
    late_open_family_cue = cast(
        Any,
        tc._late_open_family_cue,  # pyright: ignore[reportPrivateUsage]
    )
    candidate = next(
        item
        for item in catalog_template_candidates()
        if item.template_id == "gamefaqs_18394_slot1"
    )

    cue = late_open_family_cue(candidate)

    assert cue == (2, "family is a clean three-slot late-open corroboration file")


def test_late_open_family_cue_returns_none_for_non_late_open_band() -> None:
    late_open_family_cue = cast(
        Any,
        tc._late_open_family_cue,  # pyright: ignore[reportPrivateUsage]
    )
    candidate = next(
        item
        for item in catalog_template_candidates()
        if item.template_id == "gbatemp_jp_slot1"
    )

    assert late_open_family_cue(candidate) is None


def test_load_catalog_family_metadata_returns_empty_for_non_list_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    load_catalog_family_metadata = cast(
        Any,
        tc._load_catalog_family_metadata,  # pyright: ignore[reportPrivateUsage]
    )
    monkeypatch.setattr(tc, "_DS_TEMPLATE_CATALOG", {"families": {}})

    assert load_catalog_family_metadata() == {}


def test_load_catalog_family_metadata_ignores_malformed_entries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    load_catalog_family_metadata = cast(
        Any,
        tc._load_catalog_family_metadata,  # pyright: ignore[reportPrivateUsage]
    )
    monkeypatch.setattr(
        tc,
        "_DS_TEMPLATE_CATALOG",
        cast(
            Any,
            {
                "families": [
                    "bad",
                    {"family_id": None},
                    {"family_id": "dethguild", "notes": []},
                ]
            },
        ),
    )

    assert load_catalog_family_metadata() == {"dethguild": {"family_id": "dethguild", "notes": []}}


def test_late_open_family_cue_returns_none_for_missing_family_metadata() -> None:
    late_open_family_cue = cast(
        Any,
        tc._late_open_family_cue,  # pyright: ignore[reportPrivateUsage]
    )
    candidate = TemplateCandidate(
        template_id="unknown-family",
        fixture_id="fixture",
        family_id="missing_family",
        spawn_profile_id="late_open_hub_anchor",
        path="template.sav",
        slot_number=1,
        band_id="late_open_hub",
        active_party=("Crono", "Marle", "Lucca"),
        support_level="trusted",
        selection_role="alternate",
        map_id=464,
        position={"x": 24, "y": 22},
        notes=(),
    )

    assert late_open_family_cue(candidate) is None


def test_late_open_family_cue_returns_none_when_family_has_no_late_open_cue() -> None:
    late_open_family_cue = cast(
        Any,
        tc._late_open_family_cue,  # pyright: ignore[reportPrivateUsage]
    )
    candidate = TemplateCandidate(
        template_id="no-late-cue",
        fixture_id="fixture",
        family_id="gamefaqs_18485",
        spawn_profile_id="late_open_hub_anchor",
        path="template.sav",
        slot_number=1,
        band_id="late_open_hub",
        active_party=("Crono", "Marle", "Lucca"),
        support_level="trusted",
        selection_role="alternate",
        map_id=464,
        position={"x": 24, "y": 22},
        notes=(),
    )

    assert late_open_family_cue(candidate) is None


def test_late_open_family_cue_returns_none_for_invalid_family_metadata(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    late_open_family_cue = cast(
        Any,
        tc._late_open_family_cue,  # pyright: ignore[reportPrivateUsage]
    )
    candidate = next(
        item
        for item in catalog_template_candidates()
        if item.template_id == "gamefaqs_18394_slot1"
    )
    monkeypatch.setattr(
        tc,
        "_CATALOG_FAMILY_METADATA",
        {
            **tc._CATALOG_FAMILY_METADATA,  # pyright: ignore[reportPrivateUsage]
            "gamefaqs_18394": {"late_open_hub_cue": {"priority": "bad", "reason": None}},
        },
    )

    assert late_open_family_cue(candidate) is None


def test_catalog_target_band_omits_active_party_reason_when_candidate_party_is_empty() -> None:
    catalog_target_band = cast(
        Any,
        tc._catalog_target_band,  # pyright: ignore[reportPrivateUsage]
    )
    candidate = TemplateCandidate(
        template_id="empty-party",
        fixture_id="fixture",
        family_id="fixture",
        spawn_profile_id="early_present_anchor",
        path="template.sav",
        slot_number=1,
        band_id="early_present",
        active_party=(),
        support_level="trusted",
        selection_role="alternate",
        map_id=496,
        position={"x": 55, "y": 35},
        notes=(),
    )

    band = catalog_target_band(candidate)

    assert all("active party" not in reason for reason in band.reasons)


def test_parse_template_candidate_round_trips_valid_payload() -> None:
    candidate = catalog_template_candidates()[0]

    parsed = parse_template_candidate(candidate.to_dict())

    assert parsed == candidate


def test_parse_template_candidate_returns_existing_object() -> None:
    candidate = catalog_template_candidates()[0]

    parsed = parse_template_candidate(candidate)

    assert parsed is candidate


def test_parse_template_candidate_rejects_non_mapping_payload() -> None:
    assert parse_template_candidate("bad") is None


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        ({"x": 55, "y": 35}, {"x": 55, "y": 35}),
        ({"x": "bad", "y": 35}, None),
        ([55], None),
        ([55, "bad"], None),
    ],
)
def test_parse_template_candidate_position_parses_supported_shapes(
    payload: object,
    expected: dict[str, int] | None,
) -> None:
    parse_position = cast(
        Any,
        tc._parse_template_candidate_position,  # pyright: ignore[reportPrivateUsage]
    )

    assert parse_position(payload) == expected


def test_parse_template_candidate_rejects_invalid_payload() -> None:
    assert (
        parse_template_candidate(
            {
                "template_id": "bad",
                "fixture_id": "fixture",
                "family_id": "fixture",
                "spawn_profile_id": "missing",
                "path": "path.sav",
                "slot_number": 0,
                "band_id": "prehistoric_arc",
                "active_party": ["Crono"],
                "support_level": "source_only",
                "selection_role": "primary",
                "map_id": 496,
                "position": [55, 35],
                "notes": [],
            }
        )
        is None
    )


def test_parse_template_candidate_rejects_unknown_spawn_profile() -> None:
    payload = catalog_template_candidates()[0].to_dict()
    payload["spawn_profile_id"] = "missing"
    payload["spawn_safety"] = {
        "profile_id": "missing",
        "level": "trusted_anchor",
        "label": "Missing",
        "band_id": "early_present",
        "reasons": [],
    }

    assert parse_template_candidate(payload) is None


def test_parse_template_candidate_rejects_spawn_profile_band_mismatch() -> None:
    payload = catalog_template_candidates()[0].to_dict()
    payload["spawn_profile_id"] = "final_approach_stable_anchor"
    payload["spawn_safety"] = {
        "profile_id": "final_approach_stable_anchor",
        "level": "conditional_anchor",
        "label": "Conditional Final-Approach Anchor",
        "band_id": "final_approach",
        "reasons": [],
    }

    assert parse_template_candidate(payload) is None


def test_catalog_template_candidates_reject_invalid_spawn_profile_entries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bad_payload = catalog_template_candidates()[0].to_dict()
    bad_payload["spawn_profile_id"] = "missing"
    bad_payload["spawn_safety"] = {
        "profile_id": "missing",
        "level": "trusted_anchor",
        "label": "Missing",
        "band_id": "early_present",
        "reasons": [],
    }
    monkeypatch.setattr(tc, "_DS_TEMPLATE_CATALOG", {"templates": [bad_payload]})

    with pytest.raises(ValueError, match="invalid DS template catalog entry at index 0"):
        catalog_template_candidates()


def test_catalog_template_candidates_rejects_invalid_entries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        tc,
        "_DS_TEMPLATE_CATALOG",
        {
            "templates": [
                {"template_id": "bad"},
                catalog_template_candidates()[0].to_dict(),
            ]
        },
    )

    with pytest.raises(ValueError, match="invalid DS template catalog entry at index 0"):
        catalog_template_candidates()


def test_spawn_safety_payload_rejects_invalid_profile(monkeypatch: pytest.MonkeyPatch) -> None:
    spawn_payload = cast(Any, tc._spawn_safety_payload)  # pyright: ignore[reportPrivateUsage]
    monkeypatch.setattr(
        tc,
        "_SAFE_SPAWN_PROFILES",
        {
            "broken": {
                "label": "Broken",
                "level": "trusted_anchor",
                "band_id": "bad",
                "reasons": [],
            }
        },
    )

    with pytest.raises(ValueError, match="invalid spawn profile: broken"):
        spawn_payload("broken")


def test_catalog_template_candidates_rejects_non_list_templates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(tc, "_DS_TEMPLATE_CATALOG", {"templates": {}})

    with pytest.raises(ValueError, match="templates must be a list"):
        catalog_template_candidates()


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


def test_extract_active_party_returns_empty_for_missing_party_mapping() -> None:
    extract_active_party = cast(
        Any,
        tc._extract_active_party,  # pyright: ignore[reportPrivateUsage]
    )
    ir = _make_ir(map_id=496, position=(53, 29))
    ir = ChronoTriggerIr(
        meta=ir.meta,
        canonical=cast(CanonicalDict, {**ir.canonical, "party": cast(Any, None)}),
        native=ir.native,
        confidence=ir.confidence,
        opaque=ir.opaque,
    )

    assert extract_active_party(ir) == ()


def test_extract_active_party_returns_empty_for_non_list_active_party() -> None:
    extract_active_party = cast(
        Any,
        tc._extract_active_party,  # pyright: ignore[reportPrivateUsage]
    )
    ir = _make_ir(map_id=496, position=(53, 29))
    ir.canonical["party"] = cast(Any, {"active": None})

    assert extract_active_party(ir) == ()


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


def test_score_template_candidate_marks_primary_early_template_as_compatible() -> None:
    source = _make_ir(map_id=496, position=(55, 35), format_id="snes-raw")
    candidate = next(
        item for item in catalog_template_candidates() if item.template_id == "gbatemp_jp_slot1"
    )

    result = score_template_candidate(source=source, candidate=candidate)

    assert result.classification == "risky"
    assert result.target_band.band_id == "early_present"


def test_rank_template_candidates_prefers_primary_same_band_template() -> None:
    source = _make_ir(map_id=496, position=(55, 35), format_id="ds-raw")

    ranked = rank_template_candidates(source=source, include_supporting_only=True)

    assert ranked[0].candidate.template_id == "gbatemp_jp_slot1"
    assert ranked[0].rank == 1
    assert ranked[0].compatibility.classification == "compatible"
    assert ranked[0].selection_policy.action == "allow"
    assert "primary anchor" in ranked[0].reasons[-1]
    assert ranked[0].to_dict()["rank"] == 1
    assert ranked[0].to_dict()["selection_policy"]["action"] == "allow"


def test_rank_template_candidates_prefers_trusted_alternate_over_supporting_only() -> None:
    source = _make_ir(map_id=496, position=(53, 29), format_id="ds-raw")
    candidates = tuple(
        item
        for item in catalog_template_candidates()
        if item.template_id in {"gamefaqs_18484_slot1", "reddit_drastic_slot1"}
    )

    ranked = rank_template_candidates(source=source, candidates=candidates)

    assert ranked[0].candidate.template_id == "gamefaqs_18484_slot1"
    assert ranked[1].candidate.template_id == "reddit_drastic_slot1"
    assert ranked[0].selection_policy.action == "allow"
    assert ranked[1].selection_policy.action == "require_override"


def test_rank_template_candidates_prefers_distinct_families_within_same_tier() -> None:
    source = _make_ir(map_id=464, position=(24, 22), format_id="ds-raw")
    candidates = tuple(
        item
        for item in catalog_template_candidates()
        if item.template_id
        in {"dethguild_slot2", "dethguild_slot3", "gamefaqs_18311_slot1"}
    )

    ranked = rank_template_candidates(source=source, candidates=candidates)

    assert ranked[0].candidate.template_id == "dethguild_slot2"
    assert ranked[1].candidate.template_id == "gamefaqs_18311_slot1"
    assert ranked[2].candidate.template_id == "dethguild_slot3"
    assert ranked[0].candidate.family_id != ranked[1].candidate.family_id


def test_rank_template_candidates_prefers_party_shape_match_over_primary_anchor() -> None:
    source = _make_ir(map_id=496, position=(55, 35), format_id="ds-raw")
    source.canonical["party"]["active"] = ["Crono", "Marle"]
    candidates = tuple(
        item
        for item in catalog_template_candidates()
        if item.template_id in {"gbatemp_jp_slot1", "gamefaqs_18484_slot1"}
    )

    ranked = rank_template_candidates(source=source, candidates=candidates)

    assert ranked[0].candidate.template_id == "gamefaqs_18484_slot1"
    assert ranked[0].party_match.classification == "exact"
    assert "exactly matches the source active party" in ranked[0].reasons[-1]
    assert ranked[1].candidate.template_id == "gbatemp_jp_slot1"


def test_party_match_level_treats_reordered_party_as_partial() -> None:
    party_match_level = cast(Any, tc._party_match_level)  # pyright: ignore[reportPrivateUsage]
    party_match_reason = cast(Any, tc._party_match_reason)  # pyright: ignore[reportPrivateUsage]

    assert party_match_level(
        ("Crono", "Ayla", "Robo"),
        ("Ayla", "Crono", "Robo"),
    ) == "partial"
    assert "same members as the source active party, but in a different order" in (
        party_match_reason(
            ("Crono", "Ayla", "Robo"),
            ("Ayla", "Crono", "Robo"),
        )
        or ""
    )


def test_rank_template_candidates_prefers_ordered_party_match_over_reordered_match() -> None:
    source = _make_ir(map_id=464, position=(24, 22), format_id="ds-raw")
    source.canonical["party"]["active"] = ["Crono", "Frog", "Ayla"]
    candidates = tuple(
        item
        for item in catalog_template_candidates()
        if item.template_id in {"dethguild_slot3", "gamefaqs_22851_slot1"}
    )

    ranked = rank_template_candidates(source=source, candidates=candidates)

    assert ranked[0].candidate.template_id == "dethguild_slot3"
    assert ranked[0].party_match.classification == "exact"
    assert ranked[1].candidate.template_id == "gamefaqs_22851_slot1"
    assert ranked[1].party_match.classification == "partial"
    assert ranked[1].party_match.reason is not None
    assert "same members as the source active party, but in a different order" in (
        ranked[1].party_match.reason
    )


def test_rank_template_candidates_reports_unknown_party_match_when_source_party_missing() -> None:
    source = _make_ir(map_id=496, position=(55, 35), format_id="ds-raw")
    candidates = tuple(
        item
        for item in catalog_template_candidates()
        if item.template_id in {"gbatemp_jp_slot1", "gamefaqs_18484_slot1"}
    )

    ranked = rank_template_candidates(source=source, candidates=candidates)

    assert ranked[0].party_match.classification == "unknown"
    assert ranked[0].party_match.reason is None
    assert ranked[0].to_dict()["party_match"]["classification"] == "unknown"


def test_rank_template_candidates_prefers_stable_final_anchor_over_mixed_outlier() -> None:
    source = _make_ir(map_id=474, position=(11, 60), format_id="ds-raw")
    candidates = tuple(
        item
        for item in catalog_template_candidates()
        if item.template_id in {"gamefaqs_18485_slot2", "gamefaqs_18484_slot3"}
    )

    ranked = rank_template_candidates(source=source, candidates=candidates)

    assert ranked[0].candidate.template_id == "gamefaqs_18485_slot2"
    assert ranked[0].candidate.spawn_profile_id == "final_approach_stable_anchor"
    assert ranked[1].candidate.template_id == "gamefaqs_18484_slot3"
    assert ranked[1].candidate.support_level == "supporting_only"


def test_rank_template_candidates_prefers_clean_late_open_family_over_mixed_band_family() -> None:
    source = _make_ir(map_id=464, position=(24, 22), format_id="ds-raw")
    source.canonical["party"]["active"] = ["Crono", "Marle", "Lucca"]
    candidates = tuple(
        item
        for item in catalog_template_candidates()
        if item.template_id in {"gamefaqs_18394_slot1", "gamefaqs_18490_slot3"}
    )

    ranked = rank_template_candidates(source=source, candidates=candidates)

    assert ranked[0].candidate.template_id == "gamefaqs_18394_slot1"
    assert "clean three-slot late-open corroboration file" in ranked[0].reasons[-1]
    assert ranked[1].candidate.template_id == "gamefaqs_18490_slot3"


def test_assess_template_selection_policy_requires_override_for_risky_trusted_template(
) -> None:
    source = _make_ir(map_id=496, position=(55, 35), format_id="snes-raw")
    candidate = next(
        item for item in catalog_template_candidates() if item.template_id == "gbatemp_jp_slot1"
    )
    compatibility = score_template_candidate(source=source, candidate=candidate)

    decision = assess_template_selection_policy(
        candidate=candidate,
        compatibility=compatibility,
    )

    assert decision.action == "require_override"
    assert decision.override_flag == "--allow-untrusted-template"


def test_assess_template_selection_policy_requires_override_for_supporting_only_template(
) -> None:
    source = _make_ir(map_id=502, position=(145, 53), format_id="ds-raw")
    candidate = next(
        item
        for item in catalog_template_candidates()
        if item.template_id == "gamefaqs_22851_slot2"
    )
    compatibility = score_template_candidate(source=source, candidate=candidate)

    decision = assess_template_selection_policy(
        candidate=candidate,
        compatibility=compatibility,
    )

    assert decision.action == "require_override"
    assert "supporting-only" in decision.reasons[-1]


def test_assess_template_selection_policy_requires_override_for_conditional_anchor(
) -> None:
    source = _make_ir(map_id=474, position=(11, 60), format_id="ds-raw")
    candidate = next(
        item
        for item in catalog_template_candidates()
        if item.template_id == "gamefaqs_18485_slot1"
    )
    compatibility = score_template_candidate(source=source, candidate=candidate)

    decision = assess_template_selection_policy(
        candidate=candidate,
        compatibility=compatibility,
    )

    assert compatibility.classification == "compatible"
    assert decision.action == "require_override"
    assert "conditionally spawn-safe" in decision.reasons[-1]


def test_assess_template_selection_policy_blocks_incompatible_template() -> None:
    source = _make_ir(map_id=499, position=(68, 90), format_id="snes-raw")
    candidate = next(
        item for item in catalog_template_candidates() if item.template_id == "gbatemp_jp_slot1"
    )
    compatibility = score_template_candidate(source=source, candidate=candidate)

    decision = assess_template_selection_policy(
        candidate=candidate,
        compatibility=compatibility,
    )

    assert compatibility.classification == "incompatible"
    assert decision.action == "block"
    assert decision.override_flag is None


def test_assess_template_selection_policy_supporting_only_requires_override_even_if_compatible(
) -> None:
    candidate = TemplateCandidate(
        template_id="supporting-template",
        fixture_id="fixture",
        family_id="supporting-template",
        spawn_profile_id="present_secondary_supporting",
        path="template.sav",
        slot_number=1,
        band_id="present_secondary",
        active_party=("Frog", "Marle", "Lucca"),
        support_level="supporting_only",
        selection_role="supporting_only",
        map_id=502,
        position={"x": 145, "y": 53},
        notes=(),
    )
    compatibility = TemplateCompatibility(
        classification="compatible",
        score=100,
        source_band=ProgressionBand(
            band_id="present_secondary",
            label="Present Secondary",
            confidence="strong",
            map_id=502,
            position={"x": 145, "y": 53},
            reasons=(),
        ),
        target_band=ProgressionBand(
            band_id="present_secondary",
            label="Present Secondary",
            confidence="strong",
            map_id=502,
            position={"x": 145, "y": 53},
            reasons=(),
        ),
        reasons=(),
    )

    decision = assess_template_selection_policy(
        candidate=candidate,
        compatibility=compatibility,
    )

    assert decision.action == "require_override"
    assert decision.override_flag == "--allow-untrusted-template"


def test_assess_template_selection_policy_supporting_only_incompatible_stays_blocked(
) -> None:
    candidate = TemplateCandidate(
        template_id="supporting-template",
        fixture_id="fixture",
        family_id="supporting-template",
        spawn_profile_id="present_secondary_supporting",
        path="template.sav",
        slot_number=1,
        band_id="present_secondary",
        active_party=("Frog", "Marle", "Lucca"),
        support_level="supporting_only",
        selection_role="supporting_only",
        map_id=502,
        position={"x": 145, "y": 53},
        notes=(),
    )
    compatibility = TemplateCompatibility(
        classification="incompatible",
        score=0,
        source_band=ProgressionBand(
            band_id="prehistoric_arc",
            label="Prehistoric Arc",
            confidence="strong",
            map_id=499,
            position={"x": 68, "y": 90},
            reasons=(),
        ),
        target_band=ProgressionBand(
            band_id="present_secondary",
            label="Present Secondary",
            confidence="strong",
            map_id=502,
            position={"x": 145, "y": 53},
            reasons=(),
        ),
        reasons=(),
    )

    decision = assess_template_selection_policy(
        candidate=candidate,
        compatibility=compatibility,
    )

    assert decision.action == "block"
    assert decision.override_flag is None


def test_assess_template_selection_policy_honors_spawn_safety_block(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    candidate = next(
        item for item in catalog_template_candidates() if item.template_id == "gbatemp_jp_slot1"
    )
    compatibility = TemplateCompatibility(
        classification="compatible",
        score=100,
        source_band=ProgressionBand(
            band_id="early_present",
            label="Early Present",
            confidence="strong",
            map_id=496,
            position={"x": 53, "y": 29},
            reasons=(),
        ),
        target_band=ProgressionBand(
            band_id="early_present",
            label="Early Present",
            confidence="strong",
            map_id=496,
            position={"x": 55, "y": 35},
            reasons=(),
        ),
        reasons=(),
    )
    monkeypatch.setattr(
        tc,
        "_SPAWN_SAFETY_ACTIONS",
        {
            "trusted_anchor": "block",
            "conditional_anchor": "require_override",
            "supporting_only": "require_override",
        },
    )

    decision = assess_template_selection_policy(
        candidate=candidate,
        compatibility=compatibility,
    )

    assert decision.action == "block"
    assert "spawn-safety policy" in decision.reasons[-1]


def test_assess_template_selection_policy_requires_override_for_spawn_anchor_risk(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    candidate = next(
        item for item in catalog_template_candidates() if item.template_id == "gbatemp_jp_slot1"
    )
    compatibility = TemplateCompatibility(
        classification="compatible",
        score=100,
        source_band=ProgressionBand(
            band_id="early_present",
            label="Early Present",
            confidence="strong",
            map_id=496,
            position={"x": 53, "y": 29},
            reasons=(),
        ),
        target_band=ProgressionBand(
            band_id="early_present",
            label="Early Present",
            confidence="strong",
            map_id=496,
            position={"x": 55, "y": 35},
            reasons=(),
        ),
        reasons=(),
    )
    monkeypatch.setattr(
        tc,
        "_SPAWN_SAFETY_ACTIONS",
        {
            "trusted_anchor": "require_override",
            "conditional_anchor": "require_override",
            "supporting_only": "require_override",
        },
    )

    decision = assess_template_selection_policy(
        candidate=candidate,
        compatibility=compatibility,
    )

    assert decision.action == "require_override"
    assert "spawn anchor" in decision.reasons[-1]


def test_assess_template_selection_policy_requires_candidate_and_compatibility() -> None:
    with pytest.raises(ValueError, match="candidate and compatibility are required"):
        assess_template_selection_policy()


def test_rank_template_candidates_can_exclude_supporting_only_candidates() -> None:
    source = _make_ir(map_id=496, position=(55, 35), format_id="ds-raw")

    ranked = rank_template_candidates(source=source, include_supporting_only=False)

    assert all(item.candidate.support_level == "trusted" for item in ranked)


def test_rank_template_candidates_sorts_unknown_above_incompatible() -> None:
    source = _make_ir(map_id=404, position=(10, 23), format_id="snes-raw")
    candidates = tuple(
        item
        for item in catalog_template_candidates()
        if item.template_id in {"dethguild_slot1", "gbatemp_jp_slot1"}
    )

    ranked = rank_template_candidates(source=source, candidates=candidates)

    assert ranked[0].candidate.template_id == "dethguild_slot1"
    assert ranked[0].compatibility.classification == "unknown"
    assert ranked[1].compatibility.classification == "incompatible"


def test_score_template_candidate_marks_unknown_when_source_band_missing() -> None:
    source = _make_ir(map_id=None, position=None, format_id="snes-raw")
    candidate = next(
        item for item in catalog_template_candidates() if item.template_id == "dethguild_slot1"
    )

    result = score_template_candidate(source=source, candidate=candidate)

    assert result.classification == "unknown"
    assert result.reasons == ("source progression band is still unknown",)


def test_score_template_candidate_marks_same_supporting_band_as_risky() -> None:
    source = _make_ir(map_id=502, position=(145, 53), format_id="ds-raw")
    candidate = next(
        item
        for item in catalog_template_candidates()
        if item.template_id == "gamefaqs_22851_slot2"
    )

    result = score_template_candidate(source=source, candidate=candidate)

    assert result.classification == "risky"
    assert result.score == 55


def test_score_template_candidate_marks_unknown_when_target_band_missing() -> None:
    source = _make_ir(map_id=496, position=(55, 35), format_id="snes-raw")
    candidate = TemplateCandidate(
        template_id="unknown_target",
        fixture_id="fixture",
        family_id="unknown-target",
        spawn_profile_id="present_secondary_supporting",
        path="template.sav",
        slot_number=1,
        band_id="unknown",
        active_party=("Frog", "Marle", "Lucca"),
        support_level="supporting_only",
        selection_role="supporting_only",
        map_id=999,
        position={"x": 1, "y": 2},
        notes=(),
    )

    result = score_template_candidate(source=source, candidate=candidate)

    assert result.classification == "unknown"
    assert result.reasons == ("target template progression band is still unknown",)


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
