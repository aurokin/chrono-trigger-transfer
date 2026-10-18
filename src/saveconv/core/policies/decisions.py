"""Decision-input helpers shared by CLI and orchestration code."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from saveconv.core.errors import DecisionInputError
from saveconv.core.json_input import JsonInputError, read_json
from saveconv.core.plans.conversion_plan import AppliedDecision, AppliedDecisionSource


@dataclass(frozen=True, slots=True)
class DecisionOverride:
    """One CLI-supplied decision override keyed by decision id or field path."""

    key: str
    resolution: object
    source: AppliedDecisionSource = "cli_override"


def parse_decision_value(raw_value: str) -> object:
    """Parse one CLI decision value, falling back to a plain string."""

    try:
        return json.loads(raw_value)
    except json.JSONDecodeError:
        return raw_value


def parse_cli_decision(text: str) -> DecisionOverride:
    """Parse ``KEY=VALUE`` CLI input into a deterministic override object."""

    if "=" not in text:
        raise DecisionInputError("decision override must use KEY=VALUE syntax")
    key, raw_value = text.split("=", 1)
    key = key.strip()
    if not key:
        raise DecisionInputError("decision override key must not be empty")
    return DecisionOverride(key=key, resolution=parse_decision_value(raw_value))


def _load_decision_payload(path: Path) -> dict[str, Any]:
    try:
        raw_payload = read_json(path)
    except JsonInputError as exc:
        raise DecisionInputError(f"invalid decisions file JSON: {path}") from exc
    if not isinstance(raw_payload, dict):
        raise DecisionInputError("decisions file must contain a top-level object")
    return cast(dict[str, Any], raw_payload)


def _parse_bundle_entry(item: object, *, seen_ids: set[str]) -> AppliedDecision:
    if not isinstance(item, dict):
        raise DecisionInputError("each decisions entry must be an object")
    entry = cast(dict[str, Any], item)
    decision_id = entry.get("decision_id")
    field = entry.get("field")
    if not isinstance(decision_id, str) or not decision_id:
        raise DecisionInputError("each decisions entry needs a non-empty decision_id")
    if not isinstance(field, str) or not field:
        raise DecisionInputError("each decisions entry needs a non-empty field")
    if "resolution" not in entry:
        raise DecisionInputError("each decisions entry needs a resolution")
    if decision_id in seen_ids:
        raise DecisionInputError(f"duplicate decision_id in decisions file: {decision_id}")
    seen_ids.add(decision_id)
    return AppliedDecision(
        decision_id=decision_id,
        field=field,
        resolution=entry["resolution"],
        source="decision_file",
    )


def load_decision_bundle(path: Path) -> tuple[AppliedDecision, ...]:
    """Load one decisions-file bundle from disk."""

    payload = _load_decision_payload(path)
    if payload.get("game") != "chrono-trigger":
        raise DecisionInputError("decisions file must target game=chrono-trigger")
    raw_decisions = payload.get("decisions")
    if not isinstance(raw_decisions, list):
        raise DecisionInputError("decisions file must contain a decisions array")
    decision_items = cast(list[object], raw_decisions)

    seen_ids: set[str] = set()
    seen_fields: set[str] = set()
    decisions: list[AppliedDecision] = []
    for item in decision_items:
        decision = _parse_bundle_entry(item, seen_ids=seen_ids)
        if decision.field in seen_fields:
            raise DecisionInputError(f"duplicate field in decisions file: {decision.field}")
        seen_fields.add(decision.field)
        decisions.append(decision)
    return tuple(decisions)
