"""Rerun every frozen offline manifest and write one release-qualification summary.

Run ``python -m saveconv.games.chrono_trigger.release_check --output SUMMARY_JSON``
from the repository root. Every ``*_transport_cases.json`` and ``*_reload_cases.json``
under ``--data`` runs through the existing transport or runtime-reload checker.
Manifest payload paths begin with ``local-data/`` and resolve under ``--local-data``.
A case whose local payloads are absent is reported as unavailable, not failed.
Passing cases reproduce only the checkers' byte comparisons, not gameplay behavior.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from dataclasses import replace
from pathlib import Path
from typing import Literal, cast

from saveconv.core.errors import SaveconvError
from saveconv.core.paths import validate_distinct_paths
from saveconv.games.chrono_trigger import runtime_validation, transport_validation

type Kind = Literal["transport", "reload"]
type Case = transport_validation.TransportCase | runtime_validation.RuntimeCase

MANIFEST_SUFFIXES: dict[Kind, str] = {
    "transport": "_transport_cases.json",
    "reload": "_reload_cases.json",
}
# Case fields each checker verifies; provenance fields are shape- and link-checked and
# copied to the checker report but not proven. Any other case field is reported as unchecked.
CHECKED_FIELDS: dict[Kind, frozenset[str]] = {
    "transport": frozenset(
        (
            "id",
            "direction",
            "source",
            "template",
            "profile",
            "expected_ordinary_counts",
            "expected_first_two_characters",
            "expected_dual_group0",
            "strength_contract",
            "expected_household",
            "expected_output_sha256",
            "sidecar",
        )
    ),
    "reload": frozenset(("id", "format", "save", "regions", "evidence")),
}
PROVENANCE_FIELDS: dict[Kind, frozenset[str]] = {
    "transport": frozenset(("ancestry",)),
    "reload": frozenset(),
}
LOCAL_DATA_PREFIX = "local-data"


def discover(data_dir: Path) -> list[tuple[Path, Kind]]:
    """Return a nonempty manifest inventory from an existing data directory."""
    if not data_dir.is_dir():
        raise ValueError(f"data directory does not exist or is not a directory: {data_dir}")
    found: list[tuple[Path, Kind]] = [
        (path, kind)
        for kind, suffix in MANIFEST_SUFFIXES.items()
        for path in data_dir.glob(f"*{suffix}")
    ]
    if not found:
        raise ValueError(f"data directory contains no transport or reload manifests: {data_dir}")
    return sorted(found, key=lambda item: item[0].name)


def _relocate(path: Path, local_data: Path) -> Path:
    if path.is_absolute() or path.parts[:1] != (LOCAL_DATA_PREFIX,):
        raise ValueError(f"payload path must start with {LOCAL_DATA_PREFIX}/: {path}")
    return local_data.joinpath(*path.parts[1:])


def _relocated_cases(path: Path, kind: Kind, local_data: Path) -> tuple[Case, ...]:
    if kind == "transport":
        return tuple(
            replace(
                case,
                source=replace(case.source, path=_relocate(case.source.path, local_data)),
                template=replace(case.template, path=_relocate(case.template.path, local_data)),
                sidecar=None
                if case.sidecar is None
                else replace(case.sidecar, path=_relocate(case.sidecar.path, local_data)),
            )
            for case in transport_validation.load_cases(path)
        )
    return tuple(
        replace(
            case,
            save=replace(case.save, path=_relocate(case.save.path, local_data)),
            regions=tuple(
                replace(
                    region,
                    artifact=replace(
                        region.artifact, path=_relocate(region.artifact.path, local_data)
                    ),
                )
                for region in case.regions
            ),
        )
        for case in runtime_validation.load_cases(path)
    )


def _payloads(case: Case) -> tuple[Path, ...]:
    if isinstance(case, transport_validation.TransportCase):
        return transport_validation.payload_paths(case)
    return (case.save.path, *(region.artifact.path for region in case.regions))


def _failure_detail(result: dict[str, object]) -> list[str]:
    """Name the failed checks without copying plans or captured byte lists."""
    if "error" in result:
        return [str(result["error"])]
    if "checks" in result:
        checks = cast(dict[str, bool], result["checks"])
        return [name for name, passed in checks.items() if not passed]
    detail = [] if result["selected_checksum_valid"] else ["selected_checksum"]
    for region in cast(list[dict[str, object]], result["regions"]):
        if not region["passed"]:
            detail.append(f"{region['name']}: {region.get('error', region.get('status'))}")
    return detail


def _run_case(case: Case) -> dict[str, object]:
    missing = [str(path) for path in _payloads(case) if not path.exists()]
    if missing:
        return {"id": case.case_id, "status": "unavailable", "missing_payloads": missing}
    if isinstance(case, transport_validation.TransportCase):
        result = transport_validation.run_case(case)
    else:
        result = runtime_validation.run_case(case)
    if result["passed"]:
        return {"id": case.case_id, "status": "pass"}
    return {"id": case.case_id, "status": "fail", "failures": _failure_detail(result)}


def _field_report(path: Path, kind: Kind) -> dict[str, list[str]]:
    document = cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))
    cases = cast(list[dict[str, object]], document["cases"])
    fields = {key for case in cases for key in case} - CHECKED_FIELDS[kind]
    return {
        "provenance_case_fields": sorted(fields & PROVENANCE_FIELDS[kind]),
        "unchecked_case_fields": sorted(fields - PROVENANCE_FIELDS[kind]),
    }


def check_manifest(path: Path, kind: Kind, local_data: Path) -> dict[str, object]:
    """Summarize one manifest as pass, fail or unavailable, with per-case statuses."""
    summary: dict[str, object] = {"manifest": path.name, "kind": kind}
    try:
        cases = _relocated_cases(path, kind, local_data)
    except (OSError, ValueError) as exc:
        summary.update(status="fail", error=f"invalid manifest: {exc}")
        return summary
    results = [_run_case(case) for case in cases]
    counts = Counter(cast(str, result["status"]) for result in results)
    status = "fail" if counts["fail"] else "unavailable" if counts["unavailable"] else "pass"
    summary.update(
        status=status,
        case_counts={name: counts[name] for name in ("pass", "fail", "unavailable")},
        **_field_report(path, kind),
        cases=results,
    )
    return summary


def build_summary(data_dir: Path, local_data: Path) -> dict[str, object]:
    manifests = [check_manifest(path, kind, local_data) for path, kind in discover(data_dir)]
    manifest_counts = Counter(cast(str, item["status"]) for item in manifests)
    case_counts: Counter[str] = Counter()
    for item in manifests:
        case_counts.update(cast(dict[str, int], item.get("case_counts", {})))
    statuses = ("pass", "fail", "unavailable")
    return {
        "version": 1,
        "scope": "offline byte comparisons of frozen manifests; no emulator or gameplay validation",
        "data_dir": str(data_dir),
        "local_data": str(local_data),
        "passed": manifest_counts["fail"] == 0,
        "complete": manifest_counts["fail"] == 0 and manifest_counts["unavailable"] == 0,
        "totals": {
            "manifests": {name: manifest_counts[name] for name in statuses},
            "cases": {name: case_counts[name] for name in statuses},
        },
        "manifests": manifests,
    }


def _protected(data_dir: Path, local_data: Path) -> list[tuple[str, Path]]:
    """Manifests plus the payloads of every loadable manifest; the summary must not alias them."""
    protected: list[tuple[str, Path]] = []
    for path, kind in discover(data_dir):
        protected.append(("manifest", path))
        try:
            cases = _relocated_cases(path, kind, local_data)
        except (OSError, ValueError):
            continue
        protected.extend(("payload", payload) for case in cases for payload in _payloads(case))
    return protected


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--local-data", type=Path, default=Path(LOCAL_DATA_PREFIX))
    args = parser.parse_args(argv)
    output = cast(Path, args.output)
    data_dir = cast(Path, args.data)
    local_data = cast(Path, args.local_data)
    try:
        for protected in _protected(data_dir, local_data):
            validate_distinct_paths((protected, ("summary output", output)))
        summary = build_summary(data_dir, local_data)
    except ValueError as exc:
        print(f"invalid release data: {exc}")
        return 1
    except SaveconvError as exc:
        print(f"summary output must not overwrite a manifest or payload: {exc}")
        return 1
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        print(f"cannot write release summary: {exc}")
        return 1
    cases = cast(dict[str, dict[str, int]], summary["totals"])["cases"]
    print(
        f"passed={summary['passed']} complete={summary['complete']}: "
        f"{cases['pass']} cases pass, {cases['fail']} fail, {cases['unavailable']} unavailable "
        f"(details in {output})"
    )
    return 0 if summary["passed"] else 1


if __name__ == "__main__":  # pragma: no cover - module entry point
    raise SystemExit(main())
