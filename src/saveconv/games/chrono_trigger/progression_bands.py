"""Infer and parse coarse progression bands from documented save signals."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal, TypedDict, cast

from saveconv.games.chrono_trigger.ir import ChronoTriggerIr

BandId = Literal[
    "early_present",
    "prehistoric_arc",
    "ocean_palace_crisis",
    "late_open_hub",
    "late_endgame_open",
    "final_approach",
    "present_secondary",
    "unknown",
]

BandConfidence = Literal["strong", "moderate", "weak", "unknown"]

EvidenceConfidence = Literal["confirmed", "provisional", "unknown"]

BandSupportLevel = Literal["trusted", "source_only", "supporting_only", "unknown"]

_BAND_CONFIDENCES = frozenset({"strong", "moderate", "weak", "unknown"})

_EVIDENCE_CONFIDENCES = frozenset({"confirmed", "provisional", "unknown"})

_FORMAT_FAMILIES = frozenset({"snes", "ds"})


def _load_progression_band_model() -> dict[str, object]:
    data_path = Path(__file__).resolve().parents[4] / "data" / "progression_band_model.json"
    return cast(dict[str, object], json.loads(data_path.read_text(encoding="utf-8")))


PROGRESSION_BAND_MODEL = _load_progression_band_model()

_BAND_DEFINITIONS = cast(dict[BandId, dict[str, object]], PROGRESSION_BAND_MODEL["bands"])

BAND_LABELS: dict[BandId, str] = {
    band_id: cast(str, definition["label"]) for band_id, definition in _BAND_DEFINITIONS.items()
}

BAND_LABELS["unknown"] = "Unknown"

_BAND_IDS = frozenset(BAND_LABELS)

_BAND_ANCHOR_LABELS: dict[BandId, str] = {
    "early_present": "early-present",
    "prehistoric_arc": "prehistoric",
    "ocean_palace_crisis": "Ocean Palace",
    "late_open_hub": "End of Time",
    "late_endgame_open": "late-endgame",
    "final_approach": "Lavos-area",
    "present_secondary": "present-secondary",
    "unknown": "unknown",
}

_MAP_REASON_PREFIXES: dict[tuple[str, BandId], str] = {
    ("snes", "early_present"): "world_raw 496 matches the current early-present source band",
    ("ds", "early_present"): "map_id 496 matches the current early-present corpus band",
    ("snes", "prehistoric_arc"): "world_raw 499 matches the current prehistoric source band",
    (
        "snes",
        "ocean_palace_crisis",
    ): "world_raw matches the current Ocean Palace crisis source cluster",
    (
        "snes",
        "late_open_hub",
    ): "world_raw 464 matches the current End of Time / late-open source band",
    (
        "ds",
        "late_open_hub",
    ): "map_id 464 matches the End of Time / late-open hub corpus band",
    (
        "snes",
        "late_endgame_open",
    ): "world_raw matches the current late-endgame / open-finale source cluster",
    (
        "snes",
        "final_approach",
    ): "world_raw 474 matches the current final-approach / Lavos-area source band",
    (
        "ds",
        "final_approach",
    ): "map_id 474 matches the current final-approach / Lavos-area band",
    ("ds", "present_secondary"): "map_id 502 is a sparse supporting-only present-era band",
}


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


def infer_format_family(ir: ChronoTriggerIr) -> str | None:
    """Identify the native format from its declared ID or preserved native markers."""

    format_id = ir.meta["source"]["format"]
    if format_id.startswith("snes"):
        return "snes"
    if format_id.startswith("ds"):
        return "ds"
    format_specific = ir.native["source"].get("format_specific", {})
    if "world_raw" in format_specific:
        return "snes"
    if "slot_checksums" in format_specific or "game_counter" in format_specific:
        return "ds"
    return None


def _known_anchor(
    *,
    format_family: str,
    band_id: BandId,
) -> tuple[set[int], set[tuple[int, int]]]:
    band_definition = _BAND_DEFINITIONS.get(band_id)
    if band_definition is None:
        return set(), set()
    anchors = cast(dict[str, object], band_definition.get("anchors", {}))
    anchor_payload = cast(dict[str, object] | None, anchors.get(format_family))
    if anchor_payload is None:
        return set(), set()
    world_values = {
        int(value)
        for value in cast(list[object], anchor_payload.get("world_values", []))
        if type(value) is int
    }
    positions: set[tuple[int, int]] = set()
    for item in cast(list[list[object]], anchor_payload.get("positions", [])):
        if len(item) != 2 or type(item[0]) is not int or type(item[1]) is not int:
            continue
        positions.add((int(item[0]), int(item[1])))
    return world_values, positions


def band_support_level(*, format_family: str | None, band_id: BandId) -> BandSupportLevel:
    """Return the model's support level for one format and progression band."""

    if format_family not in _FORMAT_FAMILIES:
        return "unknown"
    band_definition = _BAND_DEFINITIONS.get(band_id)
    if band_definition is None:
        return "unknown"
    support_mapping = cast(dict[str, object], band_definition.get("support_by_format", {}))
    level = support_mapping.get(format_family, "unknown")
    if level in {"trusted", "source_only", "supporting_only", "unknown"}:
        return cast(BandSupportLevel, level)
    return "unknown"


def _position_matches(position: dict[str, int] | None, *, expected: set[tuple[int, int]]) -> bool:
    if position is None:
        return False
    return (position["x"], position["y"]) in expected


def _anchor_band_confidence(
    *,
    world_confidence: EvidenceConfidence,
    position_confidence: EvidenceConfidence,
    position_matches_anchor: bool,
    support_level: BandSupportLevel,
) -> BandConfidence:
    if support_level == "source_only":
        if (
            world_confidence == "provisional"
            and position_matches_anchor
            and position_confidence == "confirmed"
        ):
            return "weak"
        if world_confidence in {"confirmed", "provisional"}:
            return "weak"
        return "unknown"
    if support_level == "supporting_only":
        return "weak" if world_confidence == "confirmed" else "unknown"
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
    support_level = band_support_level(format_family=infer_format_family(ir), band_id=band_id)
    position_matches_anchor = _position_matches(position, expected=expected_positions)
    band_confidence = _anchor_band_confidence(
        world_confidence=world_confidence,
        position_confidence=position_confidence,
        position_matches_anchor=position_matches_anchor,
        support_level=support_level,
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
        label=BAND_LABELS[band_id],
        confidence=band_confidence,
        map_id=map_id,
        position=position,
        reasons=tuple(reasons),
    )


def infer_progression_band(ir: ChronoTriggerIr) -> ProgressionBand:
    """Infer a conservative progression band from current canonical progress fields."""

    format_family = infer_format_family(ir)
    map_id = _extract_map_id(ir)
    position = _extract_position(ir)

    if format_family in _FORMAT_FAMILIES and map_id is not None:
        for band_id in _BAND_DEFINITIONS:
            world_values, expected_positions = _known_anchor(
                format_family=format_family,
                band_id=band_id,
            )
            if map_id not in world_values:
                continue
            world_confidence = _extract_evidence_confidence(ir, "canonical.progress.world")
            map_reason = _MAP_REASON_PREFIXES[(format_family, band_id)]
            if (
                band_support_level(format_family=format_family, band_id=band_id)
                == "supporting_only"
            ):
                reasons = [map_reason]
                if position is not None:
                    reasons.append(
                        "position is informative, but this band is still supporting-only"
                    )
                if world_confidence != "confirmed":
                    reasons.append(
                        "progress-world signal is not confirmed, so supporting-band inference "
                        "stays weak"
                    )
                return ProgressionBand(
                    band_id=band_id,
                    label=BAND_LABELS[band_id],
                    confidence="weak" if world_confidence == "confirmed" else "unknown",
                    map_id=map_id,
                    position=position,
                    reasons=tuple(reasons),
                )
            anchor_label = _BAND_ANCHOR_LABELS[band_id]
            if position is not None:
                match_reason = (
                    f"position ({position['x']}, {position['y']}) "
                    f"matches a known {anchor_label} anchor"
                )
                mismatch_reason = (
                    f"position ({position['x']}, {position['y']}) "
                    f"does not match a known {anchor_label} anchor"
                )
            else:
                match_reason = f"position is unavailable for {anchor_label} anchor confirmation"
                mismatch_reason = match_reason
            return _build_anchor_band(
                ir=ir,
                band_id=band_id,
                map_id=map_id,
                position=position,
                expected_positions=expected_positions,
                map_reason=map_reason,
                match_reason=match_reason,
                mismatch_reason=mismatch_reason,
            )

    if map_id is not None:
        field_name = "world_raw" if format_family == "snes" else "map_id"
        reasons = (f"{field_name} {map_id} is not yet mapped to a trusted progression band",)
    else:
        field_name = "world_raw" if format_family == "snes" else "map_id"
        reasons = (f"{field_name} is unavailable for progression-band inference",)
    return ProgressionBand(
        band_id="unknown",
        label=BAND_LABELS["unknown"],
        confidence="unknown",
        map_id=map_id,
        position=position,
        reasons=reasons,
    )


def parse_progression_band(payload: object) -> ProgressionBand | None:
    """Validate a serialized progression-band payload without inferring missing values."""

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
