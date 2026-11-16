"""Progression compatibility diagnostics for destination-story conversions."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal, TypedDict, cast

from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.progression_bands import (
    PROGRESSION_BAND_MODEL,
    BandSupportLevel,
    ProgressionBandPayload,
    band_support_level,
    infer_format_family,
)
from saveconv.games.chrono_trigger.progression_bands import (
    ProgressionBand as ProgressionBand,
)
from saveconv.games.chrono_trigger.progression_bands import (
    infer_progression_band as infer_progression_band,
)

CompatibilityClassification = Literal["compatible", "risky", "incompatible", "unknown"]
_RELATED_PAIR_RULES: dict[frozenset[str], tuple[CompatibilityClassification, int, str]] = {
    frozenset(cast(list[str], rule["bands"])): (
        cast(CompatibilityClassification, rule["classification"]),
        int(cast(int, rule["score"])), cast(str, rule["reason"]),
    ) for rule in cast(list[dict[str, object]], PROGRESSION_BAND_MODEL["compatibility_pairs"])
}


class TemplateCompatibilityPayload(TypedDict):
    classification: CompatibilityClassification
    score: int
    source_band: ProgressionBandPayload
    target_band: ProgressionBandPayload
    reasons: list[str]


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


def _same_band_result(
    *,
    source_band: ProgressionBand,
    target_band: ProgressionBand,
    source_support: BandSupportLevel,
    target_support: BandSupportLevel,
) -> TemplateCompatibility:
    reasons: list[str] = []
    if source_support == "trusted" and target_support == "trusted":
        reasons.append("source and target belong to the same trusted progression band")
    else:
        reasons.append("source and target belong to the same progression band")
        reasons.append(
            "at least one side is still source-derived or otherwise weaker than "
            "a trusted template anchor"
        )
    if (
        source_support == "trusted"
        and target_support == "trusted"
        and source_band.confidence == "strong"
        and target_band.confidence == "strong"
    ):
        return TemplateCompatibility(
            classification="compatible",
            score=100,
            source_band=source_band,
            target_band=target_band,
            reasons=tuple(reasons),
        )
    if source_support == "trusted" and target_support == "trusted":
        reasons.append("at least one side has weaker progression evidence than a trusted anchor")
    return TemplateCompatibility(
        classification="risky",
        score=80,
        source_band=source_band,
        target_band=target_band,
        reasons=tuple(reasons),
    )


def _related_pair_result(
    *,
    source_band: ProgressionBand,
    target_band: ProgressionBand,
) -> TemplateCompatibility | None:
    pair = frozenset({source_band.band_id, target_band.band_id})
    related_rule = _RELATED_PAIR_RULES.get(pair)
    if related_rule is None:
        return None
    classification, score, reason = related_rule
    return TemplateCompatibility(
        classification=classification,
        score=score,
        source_band=source_band,
        target_band=target_band,
        reasons=(reason,),
    )


def score_template_compatibility(
    *,
    source: ChronoTriggerIr,
    target: ChronoTriggerIr,
) -> TemplateCompatibility:
    """Score how believable one DS template looks for one SNES source slot."""

    source_band = infer_progression_band(source)
    target_band = infer_progression_band(target)
    source_support = band_support_level(
        format_family=infer_format_family(source),
        band_id=source_band.band_id,
    )
    target_support = band_support_level(
        format_family=infer_format_family(target),
        band_id=target_band.band_id,
    )
    if source_band.band_id == "unknown" or target_band.band_id == "unknown":
        unknown_reasons: list[str] = []
        if source_band.band_id == "unknown":
            unknown_reasons.append("source progression band is still unknown")
        if target_band.band_id == "unknown":
            unknown_reasons.append("target template progression band is still unknown")
        return TemplateCompatibility(
            classification="unknown",
            score=40,
            source_band=source_band,
            target_band=target_band,
            reasons=tuple(unknown_reasons),
        )

    if "present_secondary" in {source_band.band_id, target_band.band_id}:
        reasons: list[str] = []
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
        return _same_band_result(
            source_band=source_band,
            target_band=target_band,
            source_support=source_support,
            target_support=target_support,
        )

    related_result = _related_pair_result(source_band=source_band, target_band=target_band)
    if related_result is not None:
        return related_result

    mismatch_reasons = ["source and target belong to different progression families"]
    return TemplateCompatibility(
        classification="incompatible",
        score=20,
        source_band=source_band,
        target_band=target_band,
        reasons=tuple(mismatch_reasons),
    )
