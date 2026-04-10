"""Progression-band-aware template compatibility helpers.

These helpers are intentionally conservative. They do not widen write
ownership. They summarize how believable one DS template looks as a migration
anchor for one SNES source slot using only currently corroborated signals.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal, TypedDict, cast

from saveconv.games.chrono_trigger.ir import ChronoTriggerIr

BandId = Literal[
    "early_present",
    "late_open_hub",
    "final_approach",
    "present_secondary",
    "unknown",
]
BandConfidence = Literal["strong", "moderate", "weak", "unknown"]
CompatibilityClassification = Literal["compatible", "risky", "incompatible", "unknown"]
EvidenceConfidence = Literal["confirmed", "provisional", "unknown"]

_BAND_LABELS: dict[BandId, str] = {
    "early_present": "Early Present",
    "late_open_hub": "End of Time / Late-Open Hub",
    "final_approach": "Final Approach / Lavos Area",
    "present_secondary": "Present Secondary",
    "unknown": "Unknown",
}
_BAND_IDS = frozenset(_BAND_LABELS)
_BAND_CONFIDENCES = frozenset({"strong", "moderate", "weak", "unknown"})
_CLASSIFICATIONS = frozenset({"compatible", "risky", "incompatible", "unknown"})
_EVIDENCE_CONFIDENCES = frozenset({"confirmed", "provisional", "unknown"})


class PositionPayload(TypedDict):
    x: int
    y: int


class ProgressionBandPayload(TypedDict):
    band_id: BandId
    label: str
    confidence: BandConfidence
    map_id: int | None
    position: PositionPayload | None
    reasons: list[str]


class TemplateCompatibilityPayload(TypedDict):
    classification: CompatibilityClassification
    score: int
    source_band: ProgressionBandPayload
    target_band: ProgressionBandPayload
    reasons: list[str]


@dataclass(frozen=True, slots=True)
class ProgressionBand:
    """One inferred coarse progression band."""

    band_id: BandId
    label: str
    confidence: BandConfidence
    map_id: int | None
    position: dict[str, int] | None
    reasons: tuple[str, ...]

    def to_dict(self) -> ProgressionBandPayload:
        payload = cast(ProgressionBandPayload, asdict(self))
        payload["reasons"] = list(self.reasons)
        return payload


@dataclass(frozen=True, slots=True)
class TemplateCompatibility:
    """Compatibility summary between one SNES source slot and one DS template slot."""

    classification: CompatibilityClassification
    score: int
    source_band: ProgressionBand
    target_band: ProgressionBand
    reasons: tuple[str, ...]

    def to_dict(self) -> TemplateCompatibilityPayload:
        payload = cast(TemplateCompatibilityPayload, asdict(self))
        payload["source_band"] = self.source_band.to_dict()
        payload["target_band"] = self.target_band.to_dict()
        payload["reasons"] = list(self.reasons)
        return payload


def _extract_progress_mapping(ir: ChronoTriggerIr) -> dict[str, object] | None:
    canonical = cast(dict[str, object], ir.canonical)
    progress_candidate: object = canonical.get("progress")
    if not isinstance(progress_candidate, dict):
        return None
    return cast(dict[str, object], progress_candidate)


def _extract_evidence_confidence(ir: ChronoTriggerIr, field: str) -> EvidenceConfidence:
    value = ir.confidence.get(field, "unknown")
    return cast(EvidenceConfidence, value if value in _EVIDENCE_CONFIDENCES else "unknown")


def _extract_map_id(ir: ChronoTriggerIr) -> int | None:
    progress = _extract_progress_mapping(ir)
    if progress is None:
        return None
    world_candidate: object = progress.get("world")
    if not isinstance(world_candidate, dict) or not world_candidate:
        return None
    world_mapping = cast(dict[str, object], world_candidate)
    value: object = world_mapping.get("map_id")
    return value if isinstance(value, int) else None


def _extract_position(ir: ChronoTriggerIr) -> dict[str, int] | None:
    progress = _extract_progress_mapping(ir)
    if progress is None:
        return None
    position_candidate: object = progress.get("position")
    if not isinstance(position_candidate, dict) or not position_candidate:
        return None
    position_mapping = cast(dict[str, object], position_candidate)
    x: object = position_mapping.get("x")
    y: object = position_mapping.get("y")
    if type(x) is not int or type(y) is not int:
        return None
    return {"x": x, "y": y}


def _position_matches(position: dict[str, int] | None, *, expected: set[tuple[int, int]]) -> bool:
    if position is None:
        return False
    return (position["x"], position["y"]) in expected


def _anchor_band_confidence(
    *,
    world_confidence: EvidenceConfidence,
    position_confidence: EvidenceConfidence,
    position_matches_anchor: bool,
) -> BandConfidence:
    if world_confidence == "confirmed":
        if position_matches_anchor and position_confidence == "confirmed":
            return "strong"
        return "moderate"
    if world_confidence == "provisional":
        if position_matches_anchor and position_confidence == "confirmed":
            return "moderate"
        return "weak"
    return "unknown"


def _build_anchor_band(
    *,
    ir: ChronoTriggerIr,
    band_id: BandId,
    map_id: int,
    position: dict[str, int] | None,
    expected_positions: set[tuple[int, int]],
    map_reason: str,
    match_reason: str,
    mismatch_reason: str,
) -> ProgressionBand:
    world_confidence = _extract_evidence_confidence(ir, "canonical.progress.world")
    position_confidence = _extract_evidence_confidence(ir, "canonical.progress.position")
    position_matches_anchor = _position_matches(position, expected=expected_positions)
    band_confidence = _anchor_band_confidence(
        world_confidence=world_confidence,
        position_confidence=position_confidence,
        position_matches_anchor=position_matches_anchor,
    )
    reasons = [map_reason]
    if position_matches_anchor:
        reasons.append(match_reason)
    elif position is not None:
        reasons.append(mismatch_reason)
    else:
        reasons.append("position is unavailable for anchor confirmation")
    if world_confidence != "confirmed":
        reasons.append(
            "progress-world signal is not confirmed, so this band remains a weaker inference"
        )
    return ProgressionBand(
        band_id=band_id,
        label=_BAND_LABELS[band_id],
        confidence=band_confidence,
        map_id=map_id,
        position=position,
        reasons=tuple(reasons),
    )


def infer_progression_band(ir: ChronoTriggerIr) -> ProgressionBand:
    """Infer a conservative progression band from current canonical progress fields."""

    map_id = _extract_map_id(ir)
    position = _extract_position(ir)

    if map_id == 496:
        if position is not None:
            match_reason = (
                f"position ({position['x']}, {position['y']}) "
                "matches a trusted early-present anchor"
            )
            mismatch_reason = (
                f"position ({position['x']}, {position['y']}) "
                "does not match a trusted early-present anchor"
            )
        else:
            match_reason = "position is unavailable for present-era anchor confirmation"
            mismatch_reason = "position is unavailable for present-era anchor confirmation"
        return _build_anchor_band(
            ir=ir,
            band_id="early_present",
            map_id=map_id,
            position=position,
            expected_positions={(53, 29), (55, 35)},
            map_reason="map_id 496 matches the current early-present corpus band",
            match_reason=match_reason,
            mismatch_reason=mismatch_reason,
        )
    if map_id == 464:
        return _build_anchor_band(
            ir=ir,
            band_id="late_open_hub",
            map_id=map_id,
            position=position,
            expected_positions={(24, 22)},
            map_reason="map_id 464 matches the End of Time / late-open hub corpus band",
            match_reason="position matches the trusted End of Time anchor",
            mismatch_reason="position does not match the trusted End of Time anchor",
        )
    if map_id == 474:
        return _build_anchor_band(
            ir=ir,
            band_id="final_approach",
            map_id=map_id,
            position=position,
            expected_positions={(11, 60)},
            map_reason="map_id 474 matches the current final-approach / Lavos-area band",
            match_reason="position matches the trusted Lavos-area anchor",
            mismatch_reason="position does not match the trusted Lavos-area anchor",
        )
    if map_id == 502:
        world_confidence = _extract_evidence_confidence(ir, "canonical.progress.world")
        reasons = ["map_id 502 is a sparse supporting-only present-era band"]
        if position is not None:
            reasons.append("position is informative, but this band is still supporting-only")
        if world_confidence != "confirmed":
            reasons.append(
                "progress-world signal is not confirmed, so supporting-band inference stays weak"
            )
        return ProgressionBand(
            band_id="present_secondary",
            label=_BAND_LABELS["present_secondary"],
            confidence="weak" if world_confidence == "confirmed" else "unknown",
            map_id=map_id,
            position=position,
            reasons=tuple(reasons),
        )

    if map_id is not None:
        reasons = (f"map_id {map_id} is not yet mapped to a trusted progression band",)
    else:
        reasons = ("map_id is unavailable for progression-band inference",)
    return ProgressionBand(
        band_id="unknown",
        label=_BAND_LABELS["unknown"],
        confidence="unknown",
        map_id=map_id,
        position=position,
        reasons=reasons,
    )


def score_template_compatibility(
    *,
    source: ChronoTriggerIr,
    target: ChronoTriggerIr,
) -> TemplateCompatibility:
    """Score how believable one DS template looks for one SNES source slot."""

    source_band = infer_progression_band(source)
    target_band = infer_progression_band(target)
    reasons: list[str] = []

    if source_band.band_id == "unknown" or target_band.band_id == "unknown":
        if source_band.band_id == "unknown":
            reasons.append("source progression band is still unknown")
        if target_band.band_id == "unknown":
            reasons.append("target template progression band is still unknown")
        return TemplateCompatibility(
            classification="unknown",
            score=40,
            source_band=source_band,
            target_band=target_band,
            reasons=tuple(reasons),
        )

    if "present_secondary" in {source_band.band_id, target_band.band_id}:
        if source_band.band_id == target_band.band_id == "present_secondary":
            reasons.append("source and target share the same sparse supporting-only present band")
            reasons.append("that band is not yet trusted enough for a fully compatible verdict")
            return TemplateCompatibility(
                classification="risky",
                score=55,
                source_band=source_band,
                target_band=target_band,
                reasons=tuple(reasons),
            )
        reasons.append("one side falls in the sparse supporting-only present-secondary band")
        reasons.append("cross-band comparisons involving that support band stay unknown for now")
        return TemplateCompatibility(
            classification="unknown",
            score=35,
            source_band=source_band,
            target_band=target_band,
            reasons=tuple(reasons),
        )

    if source_band.band_id == target_band.band_id:
        reasons.append("source and target belong to the same trusted progression band")
        if source_band.confidence == "strong" and target_band.confidence == "strong":
            return TemplateCompatibility(
                classification="compatible",
                score=100,
                source_band=source_band,
                target_band=target_band,
                reasons=tuple(reasons),
            )
        reasons.append("at least one side has weaker progression evidence than a trusted anchor")
        return TemplateCompatibility(
            classification="risky",
            score=80,
            source_band=source_band,
            target_band=target_band,
            reasons=tuple(reasons),
        )

    related_pairs = {frozenset({"late_open_hub", "final_approach"})}
    pair = frozenset({source_band.band_id, target_band.band_id})
    if pair in related_pairs:
        reasons.append(
            "source and target are in related late-game progression families, but not the same band"
        )
        return TemplateCompatibility(
            classification="risky",
            score=70,
            source_band=source_band,
            target_band=target_band,
            reasons=tuple(reasons),
        )

    reasons.append("source and target belong to different progression families")
    return TemplateCompatibility(
        classification="incompatible",
        score=20,
        source_band=source_band,
        target_band=target_band,
        reasons=tuple(reasons),
    )


def _parse_progression_band(payload: object) -> ProgressionBand | None:
    if not isinstance(payload, dict):
        return None
    mapping = cast(dict[str, object], payload)
    band_id: object = mapping.get("band_id")
    label: object = mapping.get("label")
    confidence: object = mapping.get("confidence")
    map_id: object = mapping.get("map_id")
    position: object = mapping.get("position")
    reasons: object = mapping.get("reasons")
    if (
        band_id not in _BAND_IDS
        or not isinstance(label, str)
        or confidence not in _BAND_CONFIDENCES
    ):
        return None
    if map_id is not None and type(map_id) is not int:
        return None
    parsed_position: dict[str, int] | None
    if position is None:
        parsed_position = None
    elif isinstance(position, dict):
        position_mapping = cast(dict[str, object], position)
        x: object = position_mapping.get("x")
        y: object = position_mapping.get("y")
        if type(x) is not int or type(y) is not int:
            return None
        parsed_position = {"x": x, "y": y}
    else:
        return None
    if not isinstance(reasons, list) or any(
        not isinstance(item, str) for item in cast(list[object], reasons)
    ):
        return None
    return ProgressionBand(
        band_id=band_id,
        label=label,
        confidence=cast(BandConfidence, confidence),
        map_id=map_id,
        position=parsed_position,
        reasons=tuple(cast(list[str], reasons)),
    )


def parse_template_compatibility(payload: object) -> TemplateCompatibility | None:
    """Parse a machine-readable template-compatibility payload conservatively."""

    if isinstance(payload, TemplateCompatibility):
        return payload
    if not isinstance(payload, dict):
        return None
    mapping = cast(dict[str, object], payload)
    classification: object = mapping.get("classification")
    score: object = mapping.get("score")
    source_band = _parse_progression_band(mapping.get("source_band"))
    target_band = _parse_progression_band(mapping.get("target_band"))
    reasons: object = mapping.get("reasons")
    if classification not in _CLASSIFICATIONS or type(score) is not int:
        return None
    if score < 0 or score > 100 or source_band is None or target_band is None:
        return None
    if not isinstance(reasons, list) or any(
        not isinstance(item, str) for item in cast(list[object], reasons)
    ):
        return None
    return TemplateCompatibility(
        classification=cast(CompatibilityClassification, classification),
        score=score,
        source_band=source_band,
        target_band=target_band,
        reasons=tuple(cast(list[str], reasons)),
    )
