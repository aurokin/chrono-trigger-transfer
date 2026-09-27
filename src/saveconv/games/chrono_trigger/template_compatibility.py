"""Progression-band-aware template compatibility helpers.

These helpers are intentionally conservative. They do not widen write
ownership. They summarize how believable one DS template looks as a migration
anchor for one SNES source slot using only currently corroborated signals.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal, TypedDict, TypeGuard, cast

from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.progression_bands import (
    BAND_LABELS,
    PROGRESSION_BAND_MODEL,
    BandConfidence,
    BandSupportLevel,
    PositionPayload,
    ProgressionBandPayload,
    band_support_level,
    infer_format_family,
    parse_progression_band,
)
from saveconv.games.chrono_trigger.progression_bands import ProgressionBand as ProgressionBand
from saveconv.games.chrono_trigger.progression_bands import (
    infer_progression_band as infer_progression_band,
)

TargetBandId = Literal[
    "early_present",
    "late_open_hub",
    "final_approach",
    "present_secondary",
    "unknown",
]
CompatibilityClassification = Literal["compatible", "risky", "incompatible", "unknown"]
TemplateSelectionRole = Literal["primary", "alternate", "supporting_only"]
TemplateSelectionPolicyAction = Literal["allow", "require_override", "block"]
SpawnSafetyLevel = Literal["trusted_anchor", "conditional_anchor", "supporting_only"]
PartyMatchLevel = Literal["exact", "near", "partial", "none", "unknown"]
_CHARACTER_NAMES = frozenset({"Crono", "Marle", "Lucca", "Robo", "Frog", "Ayla", "Magus"})
_CLASSIFICATIONS = frozenset({"compatible", "risky", "incompatible", "unknown"})
_TARGET_BAND_IDS = frozenset(
    {"early_present", "late_open_hub", "final_approach", "present_secondary", "unknown"}
)
_TEMPLATE_SELECTION_ROLES = frozenset({"primary", "alternate", "supporting_only"})
_SELECTION_POLICY_ACTIONS = frozenset({"allow", "require_override", "block"})
_SPAWN_SAFETY_LEVELS = frozenset({"trusted_anchor", "conditional_anchor", "supporting_only"})
_PARTY_MATCH_LEVELS = frozenset({"exact", "near", "partial", "none", "unknown"})


def _load_ds_template_catalog() -> dict[str, object]:
    data_path = Path(__file__).resolve().parents[4] / "data" / "ds_template_catalog.json"
    return cast(dict[str, object], json.loads(data_path.read_text(encoding="utf-8")))


def _load_template_selection_policy() -> dict[str, object]:
    data_path = Path(__file__).resolve().parents[4] / "data" / "template_selection_policy.json"
    return cast(dict[str, object], json.loads(data_path.read_text(encoding="utf-8")))


def _load_safe_spawn_model() -> dict[str, object]:
    data_path = Path(__file__).resolve().parents[4] / "data" / "safe_spawn_model.json"
    return cast(dict[str, object], json.loads(data_path.read_text(encoding="utf-8")))


_DS_TEMPLATE_CATALOG = _load_ds_template_catalog()
_TEMPLATE_SELECTION_POLICY = _load_template_selection_policy()
_SAFE_SPAWN_MODEL = _load_safe_spawn_model()
_SAFE_SPAWN_PROFILES = cast(
    dict[str, dict[str, object]],
    _SAFE_SPAWN_MODEL.get("profiles", {}),
)


def _load_catalog_family_metadata() -> dict[str, dict[str, object]]:
    families_payload: object = _DS_TEMPLATE_CATALOG.get("families", [])
    if not isinstance(families_payload, list):
        return {}
    parsed: dict[str, dict[str, object]] = {}
    for item_payload in cast(list[object], families_payload):
        if not isinstance(item_payload, dict):
            continue
        item = cast(dict[str, object], item_payload)
        family_id = item.get("family_id")
        if not isinstance(family_id, str):
            continue
        parsed[family_id] = item
    return parsed


_CATALOG_FAMILY_METADATA = _load_catalog_family_metadata()
_RELATED_PAIR_RULES: dict[frozenset[str], tuple[CompatibilityClassification, int, str]] = {
    frozenset(cast(list[str], rule["bands"])): (
        cast(CompatibilityClassification, rule["classification"]),
        int(cast(int, rule["score"])),
        cast(str, rule["reason"]),
    )
    for rule in cast(list[dict[str, object]], PROGRESSION_BAND_MODEL["compatibility_pairs"])
}
_SELECTION_POLICY_OVERRIDE_FLAG = cast(
    str,
    _TEMPLATE_SELECTION_POLICY.get("override_flag", "--allow-untrusted-template"),
)
_CLASSIFICATION_ACTIONS: dict[CompatibilityClassification, TemplateSelectionPolicyAction] = {
    cast(CompatibilityClassification, key): cast(TemplateSelectionPolicyAction, value)
    for key, value in cast(
        dict[str, str],
        _TEMPLATE_SELECTION_POLICY.get("classification_actions", {}),
    ).items()
    if key in _CLASSIFICATIONS and value in _SELECTION_POLICY_ACTIONS
}
_SUPPORT_LEVEL_ACTIONS: dict[str, str] = {
    key: value
    for key, value in cast(
        dict[str, str],
        _TEMPLATE_SELECTION_POLICY.get("support_level_actions", {}),
    ).items()
    if key in {"trusted", "supporting_only"}
    and value in {"inherit", "allow", "require_override", "block"}
}
_SPAWN_SAFETY_ACTIONS: dict[str, str] = {
    key: value
    for key, value in cast(
        dict[str, str],
        _TEMPLATE_SELECTION_POLICY.get("spawn_safety_actions", {}),
    ).items()
    if key in _SPAWN_SAFETY_LEVELS and value in {"inherit", "allow", "require_override", "block"}
}


class TemplateCompatibilityPayload(TypedDict):
    classification: CompatibilityClassification
    score: int
    source_band: ProgressionBandPayload
    target_band: ProgressionBandPayload
    reasons: list[str]


class TemplateCandidatePayload(TypedDict):
    template_id: str
    fixture_id: str
    family_id: str
    spawn_profile_id: str
    path: str
    slot_number: int
    band_id: TargetBandId
    active_party: list[str]
    support_level: Literal["trusted", "supporting_only"]
    selection_role: TemplateSelectionRole
    map_id: int
    position: PositionPayload
    spawn_safety: TemplateSpawnSafetyPayload
    notes: list[str]


class RankedTemplateCandidatePayload(TypedDict):
    rank: int
    candidate: TemplateCandidatePayload
    compatibility: TemplateCompatibilityPayload
    selection_policy: TemplateSelectionPolicyPayload
    party_match: TemplatePartyMatchPayload
    reasons: list[str]


class TemplateSelectionPolicyPayload(TypedDict):
    action: TemplateSelectionPolicyAction
    override_flag: str | None
    reasons: list[str]


class TemplateSpawnSafetyPayload(TypedDict):
    profile_id: str
    level: SpawnSafetyLevel
    label: str
    band_id: TargetBandId
    reasons: list[str]


class TemplatePartyMatchPayload(TypedDict):
    classification: PartyMatchLevel
    source_party: list[str]
    candidate_party: list[str]
    reason: str | None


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


@dataclass(frozen=True, slots=True)
class TemplateCandidate:
    """One curated DS template candidate for ranking and selection."""

    template_id: str
    fixture_id: str
    family_id: str
    spawn_profile_id: str
    path: str
    slot_number: int
    band_id: TargetBandId
    active_party: tuple[str, ...]
    support_level: Literal["trusted", "supporting_only"]
    selection_role: TemplateSelectionRole
    map_id: int
    position: dict[str, int]
    notes: tuple[str, ...]

    def to_dict(self) -> TemplateCandidatePayload:
        payload = cast(TemplateCandidatePayload, asdict(self))
        payload["active_party"] = list(self.active_party)
        payload["spawn_safety"] = _candidate_spawn_safety_payload(self)
        payload["notes"] = list(self.notes)
        return payload


@dataclass(frozen=True, slots=True)
class RankedTemplateCandidate:
    """One ranked DS template candidate for a given SNES source slot."""

    rank: int
    candidate: TemplateCandidate
    compatibility: TemplateCompatibility
    selection_policy: TemplateSelectionPolicyDecision
    party_match: TemplatePartyMatch
    reasons: tuple[str, ...]

    def to_dict(self) -> RankedTemplateCandidatePayload:
        return {
            "rank": self.rank,
            "candidate": self.candidate.to_dict(),
            "compatibility": self.compatibility.to_dict(),
            "selection_policy": self.selection_policy.to_dict(),
            "party_match": self.party_match.to_dict(),
            "reasons": list(self.reasons),
        }


@dataclass(frozen=True, slots=True)
class TemplateSelectionPolicyDecision:
    """Policy outcome for one ranked template candidate."""

    action: TemplateSelectionPolicyAction
    override_flag: str | None
    reasons: tuple[str, ...]

    def to_dict(self) -> TemplateSelectionPolicyPayload:
        return {
            "action": self.action,
            "override_flag": self.override_flag,
            "reasons": list(self.reasons),
        }


@dataclass(frozen=True, slots=True)
class TemplatePartyMatch:
    """Structured summary of how the candidate party shape matches the source."""

    classification: PartyMatchLevel
    source_party: tuple[str, ...]
    candidate_party: tuple[str, ...]
    reason: str | None

    def to_dict(self) -> TemplatePartyMatchPayload:
        return {
            "classification": self.classification,
            "source_party": list(self.source_party),
            "candidate_party": list(self.candidate_party),
            "reason": self.reason,
        }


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


def _catalog_target_band(candidate: TemplateCandidate) -> ProgressionBand:
    confidence: BandConfidence = "strong" if candidate.support_level == "trusted" else "weak"
    reasons = [
        "catalog template "
        f"{candidate.template_id} is assigned to the {candidate.band_id} target band",
    ]
    if candidate.support_level == "trusted":
        reasons.append("catalog marks this template as a trusted anchor")
    else:
        reasons.append("catalog marks this template as supporting-only")
    if candidate.active_party:
        reasons.append("catalog records active party " + " / ".join(candidate.active_party))
    if candidate.selection_role == "primary":
        reasons.append("catalog marks this template as the primary candidate for its band")
    return ProgressionBand(
        band_id=candidate.band_id,
        label=BAND_LABELS[candidate.band_id],
        confidence=confidence,
        map_id=candidate.map_id,
        position=candidate.position,
        reasons=tuple(reasons),
    )


def score_template_candidate(
    *,
    source: ChronoTriggerIr,
    candidate: TemplateCandidate,
) -> TemplateCompatibility:
    """Score one curated DS template candidate against one SNES source slot."""

    source_band = infer_progression_band(source)
    target_band = _catalog_target_band(candidate)
    source_support = band_support_level(
        format_family=infer_format_family(source),
        band_id=source_band.band_id,
    )
    target_support = cast(BandSupportLevel, candidate.support_level)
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


def _classification_rank(classification: CompatibilityClassification) -> int:
    return {
        "compatible": 3,
        "risky": 2,
        "unknown": 1,
        "incompatible": 0,
    }[classification]


def _selection_role_rank(selection_role: TemplateSelectionRole) -> int:
    return {
        "primary": 2,
        "alternate": 1,
        "supporting_only": 0,
    }[selection_role]


def _selection_policy_rank(action: TemplateSelectionPolicyAction) -> int:
    return {
        "allow": 0,
        "require_override": 1,
        "block": 2,
    }[action]


def _spawn_safety_rank(level: SpawnSafetyLevel) -> int:
    return {
        "trusted_anchor": 2,
        "conditional_anchor": 1,
        "supporting_only": 0,
    }[level]


def _late_open_family_cue(candidate: TemplateCandidate) -> tuple[int, str] | None:
    if candidate.band_id != "late_open_hub":
        return None
    family = _CATALOG_FAMILY_METADATA.get(candidate.family_id)
    if family is None:
        return None
    cue = family.get("late_open_hub_cue")
    if not isinstance(cue, dict):
        return None
    cue_mapping = cast(dict[str, object], cue)
    priority = cue_mapping.get("priority")
    reason = cue_mapping.get("reason")
    if type(priority) is not int or not isinstance(reason, str):
        return None
    return priority, reason


def _late_open_family_rank(candidate: TemplateCandidate) -> int:
    cue = _late_open_family_cue(candidate)
    return cue[0] if cue is not None else 0


def _extract_active_party(ir: ChronoTriggerIr) -> tuple[str, ...]:
    canonical = cast(dict[str, object], ir.canonical)
    party_candidate = canonical.get("party")
    if not isinstance(party_candidate, dict):
        return ()
    party_mapping = cast(dict[str, object], party_candidate)
    active_candidate = party_mapping.get("active")
    if not isinstance(active_candidate, list):
        return ()
    active_party = tuple(
        item
        for item in cast(list[object], active_candidate)
        if isinstance(item, str) and item in _CHARACTER_NAMES
    )
    return active_party


def extract_active_party_shape(ir: ChronoTriggerIr) -> tuple[str, ...]:
    """Return the normalized active-party shape used for template ranking."""

    return _extract_active_party(ir)


def _party_match_rank(source_party: tuple[str, ...], candidate_party: tuple[str, ...]) -> int:
    if not source_party or not candidate_party:
        return 0
    if source_party == candidate_party:
        return 4
    source_set = set(source_party)
    candidate_set = set(candidate_party)
    overlap = len(source_set & candidate_set)
    if overlap == 0:
        return 0
    if (
        overlap == min(len(source_set), len(candidate_set))
        and abs(len(source_set) - len(candidate_set)) == 1
    ):
        return 3
    if overlap >= 2:
        return 2
    return 1


def _party_match_reason(
    source_party: tuple[str, ...],
    candidate_party: tuple[str, ...],
) -> str | None:
    classification = _party_match_level(source_party, candidate_party)
    if classification in {"none", "unknown"}:
        return None
    source_text = " / ".join(source_party)
    candidate_text = " / ".join(candidate_party)
    if classification == "exact":
        return f"template active party exactly matches the source active party: {candidate_text}"
    if classification == "near":
        return (
            "template active party is one step away from the source party shape: "
            f"source {source_text}; template {candidate_text}"
        )
    if set(source_party) == set(candidate_party):
        return (
            "template active party has the same members as the source active party, "
            f"but in a different order: source {source_text}; template {candidate_text}"
        )
    return (
        "template active party partially overlaps the source active party: "
        f"source {source_text}; template {candidate_text}"
    )


def _party_match_level(
    source_party: tuple[str, ...],
    candidate_party: tuple[str, ...],
) -> PartyMatchLevel:
    if not source_party or not candidate_party:
        return "unknown"
    match_rank = _party_match_rank(source_party, candidate_party)
    if match_rank == 4:
        return "exact"
    if match_rank == 3:
        return "near"
    if match_rank in {1, 2}:
        return "partial"
    return "none"


def _party_match_payload(
    source_party: tuple[str, ...],
    candidate_party: tuple[str, ...],
) -> TemplatePartyMatch:
    return TemplatePartyMatch(
        classification=_party_match_level(source_party, candidate_party),
        source_party=source_party,
        candidate_party=candidate_party,
        reason=_party_match_reason(source_party, candidate_party),
    )


def _spawn_safety_payload(profile_id: str) -> TemplateSpawnSafetyPayload:
    profile = _SAFE_SPAWN_PROFILES.get(profile_id)
    if profile is None:
        raise ValueError(f"unknown spawn profile: {profile_id}")
    label = profile.get("label")
    level = profile.get("level")
    band_id = profile.get("band_id")
    reasons = profile.get("reasons")
    if (
        not isinstance(label, str)
        or level not in _SPAWN_SAFETY_LEVELS
        or band_id not in _TARGET_BAND_IDS
        or not isinstance(reasons, list)
        or any(not isinstance(item, str) for item in cast(list[object], reasons))
    ):
        raise ValueError(f"invalid spawn profile: {profile_id}")
    return {
        "profile_id": profile_id,
        "level": cast(SpawnSafetyLevel, level),
        "label": label,
        "band_id": cast(TargetBandId, band_id),
        "reasons": list(cast(list[str], reasons)),
    }


def _candidate_spawn_safety_payload(candidate: TemplateCandidate) -> TemplateSpawnSafetyPayload:
    payload = _spawn_safety_payload(candidate.spawn_profile_id)
    if candidate.support_level != "supporting_only":
        return payload
    if payload["level"] == "supporting_only":
        return payload
    return {
        "profile_id": payload["profile_id"],
        "level": "supporting_only",
        "label": f"Supporting-Only {payload['label']}",
        "band_id": payload["band_id"],
        "reasons": [
            *payload["reasons"],
            (
                "catalog marks this specific template as supporting-only, "
                "so spawn safety is downgraded"
            ),
        ],
    }


def _combined_selection_action(
    *,
    classification_action: TemplateSelectionPolicyAction,
    support_action: str,
    spawn_action: str,
) -> TemplateSelectionPolicyAction:
    final_action = cast(
        TemplateSelectionPolicyAction,
        classification_action if support_action == "inherit" else support_action,
    )
    if _selection_policy_rank(classification_action) > _selection_policy_rank(final_action):
        final_action = classification_action
    if spawn_action != "inherit":
        spawn_template_action = cast(TemplateSelectionPolicyAction, spawn_action)
        if _selection_policy_rank(spawn_template_action) > _selection_policy_rank(final_action):
            final_action = spawn_template_action
    return final_action


def _selection_policy_reasons(
    *,
    classification_action: TemplateSelectionPolicyAction,
    support_action: str,
    spawn_action: str,
    spawn_safety: TemplateSpawnSafetyPayload,
) -> tuple[str, ...]:
    reasons: list[str] = []
    if classification_action == "allow":
        reasons.append("compatibility score is trusted enough for default auto-selection")
    elif classification_action == "require_override":
        reasons.append(
            "compatibility result is not trusted enough for default real-write auto-selection"
        )
    else:
        reasons.append("compatibility result is blocked for auto-selection")

    if support_action == "require_override":
        reasons.append("catalog marks this template as supporting-only")
    if spawn_action == "require_override":
        if spawn_safety["level"] == "conditional_anchor":
            reasons.append("selected template is only conditionally spawn-safe")
        elif support_action != "require_override":
            reasons.append("selected template is not trusted enough as a spawn anchor")
    elif spawn_action == "block":
        reasons.append("selected template is blocked by spawn-safety policy")
    return tuple(reasons)


def _candidate_tier_key(
    candidate: TemplateCandidate,
    compatibility: TemplateCompatibility,
    *,
    source_party: tuple[str, ...],
) -> tuple[int, int, int, int, int, int]:
    spawn_safety = _candidate_spawn_safety_payload(candidate)
    return (
        -_classification_rank(compatibility.classification),
        -compatibility.score,
        -_party_match_rank(source_party, candidate.active_party),
        -_selection_role_rank(candidate.selection_role),
        -_spawn_safety_rank(spawn_safety["level"]),
        0 if candidate.support_level == "trusted" else 1,
    )


def _diversify_scored_candidates(
    scored: list[tuple[TemplateCandidate, TemplateCompatibility]],
    *,
    source_party: tuple[str, ...],
) -> list[tuple[TemplateCandidate, TemplateCompatibility]]:
    diversified: list[tuple[TemplateCandidate, TemplateCompatibility]] = []
    index = 0
    while index < len(scored):
        tier_key = _candidate_tier_key(*scored[index], source_party=source_party)
        tie_group: list[tuple[TemplateCandidate, TemplateCompatibility]] = []
        while (
            index < len(scored)
            and _candidate_tier_key(*scored[index], source_party=source_party) == tier_key
        ):
            tie_group.append(scored[index])
            index += 1
        tie_group.sort(
            key=lambda item: (
                -_late_open_family_rank(item[0]),
                item[0].template_id,
            )
        )
        seen_families: set[str] = set()
        deferred: list[tuple[TemplateCandidate, TemplateCompatibility]] = []
        for candidate, compatibility in tie_group:
            if candidate.family_id in seen_families:
                deferred.append((candidate, compatibility))
                continue
            diversified.append((candidate, compatibility))
            seen_families.add(candidate.family_id)
        diversified.extend(deferred)
    return diversified


def assess_template_selection_policy(
    ranked_candidate: RankedTemplateCandidate | None = None,
    *,
    candidate: TemplateCandidate | None = None,
    compatibility: TemplateCompatibility | None = None,
) -> TemplateSelectionPolicyDecision:
    """Return the default operator-safety policy for one ranked candidate."""

    selected_candidate = ranked_candidate.candidate if ranked_candidate is not None else candidate
    selected_compatibility = (
        ranked_candidate.compatibility if ranked_candidate is not None else compatibility
    )
    if selected_candidate is None or selected_compatibility is None:
        raise ValueError("candidate and compatibility are required")

    classification_action = _CLASSIFICATION_ACTIONS.get(
        selected_compatibility.classification,
        "require_override",
    )
    support_action = _SUPPORT_LEVEL_ACTIONS.get(
        selected_candidate.support_level,
        "require_override",
    )
    spawn_safety = _candidate_spawn_safety_payload(selected_candidate)
    spawn_action = _SPAWN_SAFETY_ACTIONS.get(
        spawn_safety["level"],
        "require_override",
    )
    final_action = _combined_selection_action(
        classification_action=classification_action,
        support_action=support_action,
        spawn_action=spawn_action,
    )
    reasons = _selection_policy_reasons(
        classification_action=classification_action,
        support_action=support_action,
        spawn_action=spawn_action,
        spawn_safety=spawn_safety,
    )

    override_flag = _SELECTION_POLICY_OVERRIDE_FLAG if final_action == "require_override" else None
    return TemplateSelectionPolicyDecision(
        action=final_action,
        override_flag=override_flag,
        reasons=reasons,
    )


def rank_template_candidates(
    *,
    source: ChronoTriggerIr,
    candidates: tuple[TemplateCandidate, ...] | None = None,
    include_supporting_only: bool = True,
) -> tuple[RankedTemplateCandidate, ...]:
    """Rank curated DS template candidates for one SNES source slot."""

    selected_candidates = (
        catalog_template_candidates(include_supporting_only=include_supporting_only)
        if candidates is None
        else candidates
    )
    source_party = _extract_active_party(source)
    scored: list[tuple[TemplateCandidate, TemplateCompatibility]] = []
    for candidate in selected_candidates:
        scored.append(
            (
                candidate,
                score_template_candidate(source=source, candidate=candidate),
            )
        )
    scored.sort(
        key=lambda item: (
            *_candidate_tier_key(item[0], item[1], source_party=source_party),
            item[0].template_id,
        )
    )
    scored = _diversify_scored_candidates(scored, source_party=source_party)
    ranked: list[RankedTemplateCandidate] = []
    for index, (candidate, compatibility) in enumerate(scored, start=1):
        selection_policy = assess_template_selection_policy(
            candidate=candidate,
            compatibility=compatibility,
        )
        party_match = _party_match_payload(source_party, candidate.active_party)
        reasons = list(compatibility.reasons)
        if candidate.selection_role == "primary":
            reasons.append("catalog prefers this candidate as the primary anchor for its band")
        elif candidate.selection_role == "alternate":
            reasons.append("catalog marks this candidate as a trusted alternate")
        else:
            reasons.append("catalog marks this candidate as supporting-only")
        if party_match.reason is not None:
            reasons.append(party_match.reason)
        late_open_cue = _late_open_family_cue(candidate)
        if late_open_cue is not None:
            reasons.append(late_open_cue[1])
        ranked.append(
            RankedTemplateCandidate(
                rank=index,
                candidate=candidate,
                compatibility=compatibility,
                selection_policy=selection_policy,
                party_match=party_match,
                reasons=tuple(reasons),
            )
        )
    return tuple(ranked)


def _parse_target_progression_band(payload: object) -> ProgressionBand | None:
    band = parse_progression_band(payload)
    if band is None or band.band_id not in _TARGET_BAND_IDS:
        return None
    return band


def _parse_template_candidate_position(payload: object) -> dict[str, int] | None:
    if isinstance(payload, dict):
        position_mapping = cast(dict[str, object], payload)
        x = position_mapping.get("x")
        y = position_mapping.get("y")
        if type(x) is not int or type(y) is not int:
            return None
        return {"x": x, "y": y}
    if isinstance(payload, list):
        position_items = cast(list[object], payload)
        if len(position_items) != 2:
            return None
        x = position_items[0]
        y = position_items[1]
        if type(x) is not int or type(y) is not int:
            return None
        return {"x": x, "y": y}
    return None


def _is_string_list(value: object) -> TypeGuard[list[str]]:
    return isinstance(value, list) and all(
        isinstance(item, str) for item in cast(list[object], value)
    )


def _is_candidate_party(value: object) -> TypeGuard[list[str]]:
    return _is_string_list(value) and all(name in _CHARACTER_NAMES for name in value)


def parse_template_candidate(payload: object) -> TemplateCandidate | None:
    """Parse a machine-readable curated DS template candidate conservatively."""

    if isinstance(payload, TemplateCandidate):
        return payload
    if not isinstance(payload, dict):
        return None
    mapping = cast(dict[str, object], payload)
    template_id = mapping.get("template_id")
    fixture_id = mapping.get("fixture_id")
    family_id = mapping.get("family_id")
    spawn_profile_id = mapping.get("spawn_profile_id")
    path = mapping.get("path")
    slot_number = mapping.get("slot_number")
    band_id = mapping.get("band_id")
    active_party = mapping.get("active_party")
    support_level = mapping.get("support_level")
    selection_role = mapping.get("selection_role")
    map_id = mapping.get("map_id")
    position = _parse_template_candidate_position(mapping.get("position"))
    notes = mapping.get("notes")
    if (
        not isinstance(template_id, str)
        or not isinstance(fixture_id, str)
        or not isinstance(family_id, str)
        or not isinstance(spawn_profile_id, str)
        or not isinstance(path, str)
        or type(slot_number) is not int
        or slot_number < 1
        or band_id not in _TARGET_BAND_IDS
        or not _is_candidate_party(active_party)
        or support_level not in {"trusted", "supporting_only"}
        or selection_role not in _TEMPLATE_SELECTION_ROLES
        or type(map_id) is not int
        or position is None
        or not _is_string_list(notes)
    ):
        return None
    try:
        spawn_safety = _spawn_safety_payload(spawn_profile_id)
    except ValueError:
        return None
    if spawn_safety["band_id"] != band_id:
        return None
    return TemplateCandidate(
        template_id=template_id,
        fixture_id=fixture_id,
        family_id=family_id,
        spawn_profile_id=spawn_profile_id,
        path=path,
        slot_number=slot_number,
        band_id=cast(TargetBandId, band_id),
        active_party=tuple(active_party),
        support_level=cast(Literal["trusted", "supporting_only"], support_level),
        selection_role=cast(TemplateSelectionRole, selection_role),
        map_id=map_id,
        position=position,
        notes=tuple(notes),
    )


def catalog_template_candidates(
    *,
    include_supporting_only: bool = True,
) -> tuple[TemplateCandidate, ...]:
    """Return curated DS template candidates from the tracked catalog."""

    catalog_payload = _DS_TEMPLATE_CATALOG.get("templates", [])
    if not isinstance(catalog_payload, list):
        raise ValueError("invalid DS template catalog: templates must be a list")
    parsed: list[TemplateCandidate] = []
    for index, payload in enumerate(cast(list[object], catalog_payload)):
        candidate = parse_template_candidate(payload)
        if candidate is None:
            raise ValueError(f"invalid DS template catalog entry at index {index}")
        if not include_supporting_only and candidate.support_level == "supporting_only":
            continue
        parsed.append(candidate)
    return tuple(parsed)


def parse_template_compatibility(payload: object) -> TemplateCompatibility | None:
    """Parse a machine-readable template-compatibility payload conservatively."""

    if isinstance(payload, TemplateCompatibility):
        return payload
    if not isinstance(payload, dict):
        return None
    mapping = cast(dict[str, object], payload)
    classification: object = mapping.get("classification")
    score: object = mapping.get("score")
    source_band = parse_progression_band(mapping.get("source_band"))
    target_band = _parse_target_progression_band(mapping.get("target_band"))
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
