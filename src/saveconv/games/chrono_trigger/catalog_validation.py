"""Validation helpers for the curated Chrono Trigger DS template catalog."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

from saveconv.core.errors import SaveconvError
from saveconv.games.chrono_trigger.adapters.ds import DsSaveAdapter
from saveconv.games.chrono_trigger.template_compatibility import (
    ProgressionBand,
    TemplateCandidate,
    catalog_template_candidates,
    infer_progression_band,
)

CatalogTemplateStatus = Literal["ok", "error"]


@dataclass(frozen=True, slots=True)
class CatalogTemplateValidation:
    """Validation outcome for one curated DS template catalog entry."""

    template_id: str
    fixture_id: str
    family_id: str
    path: str
    resolved_path: str
    slot_number: int
    status: CatalogTemplateStatus
    checks: dict[str, bool]
    actual: dict[str, object]
    issues: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-serializable validation payload."""

        return {
            "template_id": self.template_id,
            "fixture_id": self.fixture_id,
            "family_id": self.family_id,
            "path": self.path,
            "resolved_path": self.resolved_path,
            "slot_number": self.slot_number,
            "status": self.status,
            "checks": self.checks,
            "actual": self.actual,
            "issues": list(self.issues),
        }


@dataclass(frozen=True, slots=True)
class CatalogValidationReport:
    """Aggregate validation report for the curated DS template catalog."""

    status: CatalogTemplateStatus
    root: str
    totals: dict[str, int]
    templates: tuple[CatalogTemplateValidation, ...]

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-serializable catalog validation report."""

        return {
            "status": self.status,
            "root": self.root,
            "totals": self.totals,
            "templates": [item.to_dict() for item in self.templates],
        }


def _resolve_template_path(root: Path, candidate: TemplateCandidate) -> Path:
    path = Path(candidate.path)
    if path.is_absolute():
        return path
    return root / path


def _position_payload(position: dict[str, int] | None) -> dict[str, int] | None:
    if position is None:
        return None
    return {"x": position["x"], "y": position["y"]}


def _extract_actual_party(ir_party_payload: object) -> tuple[str, ...]:
    if not isinstance(ir_party_payload, dict):
        return ()
    active = cast(dict[str, object], ir_party_payload).get("active")
    if not isinstance(active, list):
        return ()
    return tuple(item for item in cast(list[object], active) if isinstance(item, str))


def _validate_loaded_template(
    *,
    adapter: DsSaveAdapter,
    candidate: TemplateCandidate,
    resolved_path: Path,
) -> CatalogTemplateValidation:
    checks: dict[str, bool] = {
        "file_exists": True,
        "slot_index_valid": False,
        "checksum_valid": False,
        "active_party_matches_catalog": False,
        "map_id_matches_catalog": False,
        "position_matches_catalog": False,
        "band_matches_catalog": False,
    }
    issues: list[str] = []
    actual: dict[str, object] = {}
    try:
        save_file = adapter.parse(resolved_path.read_bytes())
        slot_index = candidate.slot_number - 1
        checks["slot_index_valid"] = 0 <= slot_index < len(save_file.slots)
        if not checks["slot_index_valid"]:
            issues.append(
                f"catalog slot_number {candidate.slot_number} is outside the DS slot range"
            )
            return _validation_result(candidate, resolved_path, checks, actual, issues)
        checks["checksum_valid"] = (
            save_file.checksum_status.expected[slot_index]
            == save_file.checksum_status.actual[slot_index]
        )
        if not checks["checksum_valid"]:
            issues.append("catalog slot checksum is invalid")
        ir = adapter.extract_ir(save_file, slot_index)
        canonical = cast(dict[str, object], ir.canonical)
        actual_party = _extract_actual_party(canonical.get("party"))
        actual["active_party"] = list(actual_party)
        checks["active_party_matches_catalog"] = actual_party == candidate.active_party
        if not checks["active_party_matches_catalog"]:
            issues.append(
                "decoded active party does not match catalog: "
                f"actual {list(actual_party)}, expected {list(candidate.active_party)}"
            )
        progress = cast(dict[str, object], canonical.get("progress", {}))
        world = progress.get("world")
        map_id = (
            cast(dict[str, object], world).get("map_id")
            if isinstance(world, dict)
            else None
        )
        actual["map_id"] = map_id
        checks["map_id_matches_catalog"] = map_id == candidate.map_id
        if not checks["map_id_matches_catalog"]:
            issues.append(
                f"decoded map_id does not match catalog: actual {map_id}, "
                f"expected {candidate.map_id}"
            )
        position = progress.get("position")
        actual_position = (
            {
                "x": cast(dict[str, object], position)["x"],
                "y": cast(dict[str, object], position)["y"],
            }
            if isinstance(position, dict)
            and type(cast(dict[str, object], position).get("x")) is int
            and type(cast(dict[str, object], position).get("y")) is int
            else None
        )
        actual["position"] = actual_position
        checks["position_matches_catalog"] = actual_position == candidate.position
        if not checks["position_matches_catalog"]:
            issues.append(
                "decoded position does not match catalog: "
                f"actual {actual_position}, expected {candidate.position}"
            )
        band = infer_progression_band(ir)
        actual["band"] = _band_payload(band)
        checks["band_matches_catalog"] = band.band_id == candidate.band_id
        if not checks["band_matches_catalog"]:
            issues.append(
                f"decoded progression band does not match catalog: actual {band.band_id}, "
                f"expected {candidate.band_id}"
            )
    except (OSError, SaveconvError) as exc:
        issues.append(str(exc))
    return _validation_result(candidate, resolved_path, checks, actual, issues)


def _band_payload(band: ProgressionBand) -> dict[str, object]:
    return {
        "band_id": band.band_id,
        "confidence": band.confidence,
        "map_id": band.map_id,
        "position": _position_payload(band.position),
    }


def _validation_result(
    candidate: TemplateCandidate,
    resolved_path: Path,
    checks: dict[str, bool],
    actual: dict[str, object],
    issues: list[str],
) -> CatalogTemplateValidation:
    return CatalogTemplateValidation(
        template_id=candidate.template_id,
        fixture_id=candidate.fixture_id,
        family_id=candidate.family_id,
        path=candidate.path,
        resolved_path=str(resolved_path),
        slot_number=candidate.slot_number,
        status="ok" if not issues else "error",
        checks=checks,
        actual=actual,
        issues=tuple(issues),
    )


def _missing_template_validation(
    candidate: TemplateCandidate,
    resolved_path: Path,
) -> CatalogTemplateValidation:
    return CatalogTemplateValidation(
        template_id=candidate.template_id,
        fixture_id=candidate.fixture_id,
        family_id=candidate.family_id,
        path=candidate.path,
        resolved_path=str(resolved_path),
        slot_number=candidate.slot_number,
        status="error",
        checks={
            "file_exists": False,
            "slot_index_valid": False,
            "checksum_valid": False,
            "active_party_matches_catalog": False,
            "map_id_matches_catalog": False,
            "position_matches_catalog": False,
            "band_matches_catalog": False,
        },
        actual={},
        issues=("catalog template file is missing",),
    )


def validate_ds_template_catalog(
    *,
    root: Path,
    include_supporting_only: bool = True,
) -> CatalogValidationReport:
    """Validate curated DS template metadata against local raw save bytes."""

    adapter = DsSaveAdapter()
    templates: list[CatalogTemplateValidation] = []
    candidates = catalog_template_candidates(include_supporting_only=include_supporting_only)
    for candidate in candidates:
        resolved_path = _resolve_template_path(root, candidate)
        if not resolved_path.exists():
            templates.append(_missing_template_validation(candidate, resolved_path))
            continue
        templates.append(
            _validate_loaded_template(
                adapter=adapter,
                candidate=candidate,
                resolved_path=resolved_path,
            )
        )
    ok_count = sum(1 for item in templates if item.status == "ok")
    error_count = len(templates) - ok_count
    missing_count = sum(1 for item in templates if not item.checks["file_exists"])
    return CatalogValidationReport(
        status="ok" if error_count == 0 else "error",
        root=str(root),
        totals={
            "templates": len(templates),
            "ok": ok_count,
            "errors": error_count,
            "missing": missing_count,
        },
        templates=tuple(templates),
    )
