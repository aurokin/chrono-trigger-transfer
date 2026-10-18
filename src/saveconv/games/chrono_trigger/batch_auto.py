"""Batch dry-run reporting for SNES-to-DS auto migration."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

from saveconv.core.errors import SaveconvError
from saveconv.core.fixtures import validate_fixture_manifest
from saveconv.core.json_input import JsonInputError, read_json
from saveconv.core.plans.report import TemplateSelectionPayload
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.directions.snes_to_ds import SnesToDsDirection
from saveconv.games.chrono_trigger.template_compatibility import (
    RankedTemplateCandidate,
    assess_template_selection_policy,
    catalog_template_candidates,
)

BatchEntryStatus = Literal["ok", "error"]


@dataclass(frozen=True, slots=True)
class BatchAutoEntry:
    """Batch dry-run outcome for one SNES fixture slot."""

    fixture_id: str
    source_path: str
    source_slot: int
    status: BatchEntryStatus
    source_band: dict[str, object] | None
    selected_template: dict[str, object] | None
    template_compatibility: dict[str, object] | None
    outcome_summary: dict[str, object] | None
    issues: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "fixture_id": self.fixture_id,
            "source_path": self.source_path,
            "source_slot": self.source_slot,
            "status": self.status,
            "source_band": self.source_band,
            "selected_template": self.selected_template,
            "template_compatibility": self.template_compatibility,
            "outcome_summary": self.outcome_summary,
            "issues": list(self.issues),
        }


@dataclass(frozen=True, slots=True)
class BatchAutoReport:
    """Aggregate batch dry-run report for SNES-to-DS auto migration."""

    status: BatchEntryStatus
    manifest_path: str
    dry_run: bool
    totals: dict[str, int]
    entries: tuple[BatchAutoEntry, ...]
    # Includes validated fixtures that have no SNES planning entries.
    input_paths: tuple[Path, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "status": self.status,
            "manifest_path": self.manifest_path,
            "dry_run": self.dry_run,
            "totals": self.totals,
            "entries": [entry.to_dict() for entry in self.entries],
        }


def _load_batch_report(path: Path) -> dict[str, object]:
    try:
        payload = read_json(path)
    except JsonInputError as exc:
        raise SaveconvError(f"{path} is not valid JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise SaveconvError(f"{path} must contain a top-level JSON object")
    return cast(dict[str, object], payload)


def _counter_payload(counter: Counter[str]) -> dict[str, int]:
    return dict(sorted(counter.items()))


def _entry_items(report: dict[str, object]) -> list[dict[str, object]]:
    entries = report.get("entries")
    if not isinstance(entries, list):
        raise SaveconvError("batch report entries must be a list")
    out: list[dict[str, object]] = []
    for index, entry in enumerate(cast(list[object], entries)):
        if not isinstance(entry, dict):
            raise SaveconvError(f"batch report entries[{index}] must be an object")
        out.append(cast(dict[str, object], entry))
    return out


def _string_value(mapping: dict[str, object], key: str, *, default: str = "unknown") -> str:
    value = mapping.get(key)
    return value if isinstance(value, str) and value else default


def _nested_mapping(mapping: dict[str, object], key: str) -> dict[str, object]:
    value = mapping.get(key)
    return cast(dict[str, object], value) if isinstance(value, dict) else {}


def _source_band_id(entry: dict[str, object]) -> str:
    return _string_value(_nested_mapping(entry, "source_band"), "band_id")


def _continuation_status(entry: dict[str, object]) -> str:
    outcome_summary = _nested_mapping(entry, "outcome_summary")
    return _string_value(outcome_summary, "continuation_status")


def _template_id(entry: dict[str, object]) -> str:
    selected_template = _nested_mapping(entry, "selected_template")
    return _string_value(selected_template, "template_id")


def _template_family(entry: dict[str, object]) -> str:
    selected_template = _nested_mapping(entry, "selected_template")
    return _string_value(selected_template, "family_id")


def _compatibility_class(entry: dict[str, object]) -> str:
    compatibility = _nested_mapping(entry, "template_compatibility")
    return _string_value(compatibility, "classification")


def _blocked_groups(entry: dict[str, object]) -> list[str]:
    outcome_summary = _nested_mapping(entry, "outcome_summary")
    blocked = outcome_summary.get("blocked")
    if not isinstance(blocked, list):
        return []
    return [item for item in cast(list[object], blocked) if isinstance(item, str)]


def _append_risk_entry(
    risks: list[dict[str, object]],
    *,
    entry: dict[str, object],
    reason: str,
) -> None:
    risks.append(
        {
            "fixture_id": _string_value(entry, "fixture_id"),
            "source_slot": entry.get("source_slot"),
            "source_band": _source_band_id(entry),
            "selected_template": _template_id(entry),
            "template_family": _template_family(entry),
            "compatibility": _compatibility_class(entry),
            "continuation_status": _continuation_status(entry),
            "reason": reason,
        }
    )


def summarize_batch_auto_snes_to_ds_reports(paths: list[Path]) -> dict[str, object]:
    """Aggregate one or more batch auto SNES-to-DS reports."""

    reports = [_load_batch_report(path) for path in paths]
    entries = [entry for report in reports for entry in _entry_items(report)]
    status_counts: Counter[str] = Counter()
    source_band_counts: Counter[str] = Counter()
    selected_template_counts: Counter[str] = Counter()
    template_family_counts: Counter[str] = Counter()
    compatibility_counts: Counter[str] = Counter()
    continuation_counts: Counter[str] = Counter()
    blocked_group_counts: Counter[str] = Counter()
    risk_entries: list[dict[str, object]] = []
    for entry in entries:
        status = _string_value(entry, "status")
        status_counts[status] += 1
        if status != "ok":
            _append_risk_entry(risk_entries, entry=entry, reason="entry_error")
            continue
        source_band_counts[_source_band_id(entry)] += 1
        selected_template_counts[_template_id(entry)] += 1
        template_family_counts[_template_family(entry)] += 1
        compatibility = _compatibility_class(entry)
        continuation = _continuation_status(entry)
        compatibility_counts[compatibility] += 1
        continuation_counts[continuation] += 1
        for group in _blocked_groups(entry):
            blocked_group_counts[group] += 1
        if compatibility != "compatible":
            _append_risk_entry(risk_entries, entry=entry, reason="non_compatible_template")
        elif continuation != "trusted":
            _append_risk_entry(risk_entries, entry=entry, reason="non_trusted_continuation")
    return {
        "status": "ok" if not risk_entries else "warning",
        "report_count": len(reports),
        "entry_count": len(entries),
        "counts": {
            "entry_status": _counter_payload(status_counts),
            "source_band": _counter_payload(source_band_counts),
            "selected_template": _counter_payload(selected_template_counts),
            "template_family": _counter_payload(template_family_counts),
            "compatibility": _counter_payload(compatibility_counts),
            "continuation_status": _counter_payload(continuation_counts),
            "blocked_groups": _counter_payload(blocked_group_counts),
        },
        "risk_entries": risk_entries,
    }


def _template_selection_payload(
    ranked_candidate: RankedTemplateCandidate,
) -> dict[str, object]:
    candidate = ranked_candidate.candidate
    selection_policy = assess_template_selection_policy(ranked_candidate)
    return {
        "template_id": candidate.template_id,
        "fixture_id": candidate.fixture_id,
        "family_id": candidate.family_id,
        "spawn_profile_id": candidate.spawn_profile_id,
        "path": candidate.path,
        "slot_number": candidate.slot_number,
        "active_party": list(candidate.active_party),
        "selection_role": candidate.selection_role,
        "support_level": candidate.support_level,
        "rank": ranked_candidate.rank,
        "auto_selected": True,
        "selection_policy": selection_policy.to_dict(),
        "party_match": ranked_candidate.party_match.to_dict(),
        "spawn_safety": candidate.to_dict()["spawn_safety"],
        "override_used": False,
    }


def _summarize_selected_template(ranked_candidate: RankedTemplateCandidate) -> dict[str, object]:
    candidate = ranked_candidate.candidate
    candidate_payload = candidate.to_dict()
    return {
        "template_id": candidate.template_id,
        "fixture_id": candidate.fixture_id,
        "family_id": candidate.family_id,
        "path": candidate.path,
        "slot_number": candidate.slot_number,
        "support_level": candidate.support_level,
        "selection_role": candidate.selection_role,
        "selection_policy": ranked_candidate.selection_policy.to_dict(),
        "party_match": ranked_candidate.party_match.to_dict(),
        "spawn_safety": candidate_payload["spawn_safety"],
    }


def _outcome_summary(report_payload: dict[str, object]) -> dict[str, object] | None:
    value = report_payload.get("outcome_summary")
    return cast(dict[str, object], value) if isinstance(value, dict) else None


def _entry_from_error(
    *,
    fixture: dict[str, object],
    slot_number: int,
    issue: str,
) -> BatchAutoEntry:
    return BatchAutoEntry(
        fixture_id=cast(str, fixture["fixture_id"]),
        source_path=cast(str, fixture["path"]),
        source_slot=slot_number,
        status="error",
        source_band=None,
        selected_template=None,
        template_compatibility=None,
        outcome_summary=None,
        issues=(issue,),
    )


def _run_one_slot(
    *,
    direction: SnesToDsDirection,
    fixture: dict[str, object],
    slot_number: int,
    profile: CapabilityProfile,
    policy: ConversionPolicy,
    include_supporting_only: bool,
    template_root: Path,
) -> BatchAutoEntry:
    try:
        source_path = Path(cast(str, fixture["path"]))
        source_bytes = source_path.read_bytes()
        ranking = direction.rank_templates(
            source_bytes=source_bytes,
            source_slot=slot_number - 1,
            include_supporting_only=include_supporting_only,
        )
        if not ranking.ranked_candidates:
            raise SaveconvError("no curated DS templates are available for auto-selection")
        selected = ranking.ranked_candidates[0]
        template_path = template_root / selected.candidate.path
        execution = direction.execute_conversion(
            source_bytes=source_bytes,
            source_slot=slot_number - 1,
            target_bytes=template_path.read_bytes(),
            target_slot=selected.candidate.slot_number - 1,
            profile=profile,
            policy=policy,
            dry_run=True,
            input_wrapper_hint="ds-raw",
            template_selection=cast(
                TemplateSelectionPayload,
                _template_selection_payload(selected),
            ),
        )
        report_payload = execution.report.to_dict()
        return BatchAutoEntry(
            fixture_id=cast(str, fixture["fixture_id"]),
            source_path=str(source_path),
            source_slot=slot_number,
            status="ok",
            source_band=cast(dict[str, object], ranking.source_band.to_dict()),
            selected_template=_summarize_selected_template(selected),
            template_compatibility=cast(
                dict[str, object] | None,
                report_payload.get("template_compatibility"),
            ),
            outcome_summary=_outcome_summary(report_payload),
            issues=(),
        )
    except (OSError, SaveconvError) as exc:
        return _entry_from_error(fixture=fixture, slot_number=slot_number, issue=str(exc))


def build_batch_auto_snes_to_ds_report(
    *,
    manifest_path: Path,
    profile: CapabilityProfile,
    policy: ConversionPolicy,
    include_supporting_only: bool = True,
    template_root: Path = Path("."),
) -> BatchAutoReport:
    """Run dry-run auto SNES-to-DS planning for each SNES occupied manifest slot."""

    manifest = validate_fixture_manifest(manifest_path)
    direction = SnesToDsDirection()
    entries: list[BatchAutoEntry] = []
    for fixture in cast(list[dict[str, object]], manifest["fixtures"]):
        if fixture["format"] != "snes-raw":
            continue
        slot_summary = cast(dict[str, object], fixture["slot_summary"])
        for slot_number in cast(list[int], slot_summary["occupied_slots"]):
            entries.append(
                _run_one_slot(
                    direction=direction,
                    fixture=fixture,
                    slot_number=slot_number,
                    profile=profile,
                    policy=policy,
                    include_supporting_only=include_supporting_only,
                    template_root=template_root,
                )
            )
    ok_count = sum(1 for entry in entries if entry.status == "ok")
    error_count = len(entries) - ok_count
    return BatchAutoReport(
        status="ok" if error_count == 0 else "error",
        manifest_path=str(manifest_path),
        dry_run=True,
        totals={
            "fixtures": len(cast(list[object], manifest["fixtures"])),
            "snes_slots": len(entries),
            "ok": ok_count,
            "errors": error_count,
        },
        entries=tuple(entries),
        input_paths=tuple(
            Path(cast(str, fixture["path"]))
            for fixture in cast(list[dict[str, object]], manifest["fixtures"])
        )
        + tuple(
            template_root / candidate.path
            for candidate in catalog_template_candidates(
                include_supporting_only=include_supporting_only
            )
        ),
    )
