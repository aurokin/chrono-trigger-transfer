"""Offline fixture checks; paths in the version-1 manifest resolve from the current directory.

Run from the repository root with ``python -m saveconv.games.chrono_trigger.transport_validation
CASES_JSON --output REPORT_JSON``. Slots are one-based. Expected ordinary counts use
common SNES item IDs as decimal keys and exclude key items and DS-exclusive items.
Only a JSON report is written; these checks do not establish emulator/gameplay behavior.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

from saveconv.core.errors import SaveconvError
from saveconv.core.paths import validate_distinct_paths
from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.crosswalk import ds_to_snes_shared_item, snes_to_ds_item
from saveconv.games.chrono_trigger.directions import ds_to_snes, snes_to_ds


@dataclass(frozen=True)
class Fixture:
    path: Path
    sha256: str
    slot: int


@dataclass(frozen=True)
class TransportCase:
    case_id: str
    direction: Literal["snes-to-ds", "ds-to-snes"]
    source: Fixture
    template: Fixture
    profile: str
    expected_ordinary_counts: dict[str, int]


def _object(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError("expected a JSON object")
    return cast(dict[str, object], value)


def _text(value: object) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError("expected a nonempty string")
    return value


def _fixture(value: object) -> Fixture:
    raw = _object(value)
    slot = raw.get("slot")
    if type(slot) is not int or not 1 <= slot <= 3:
        raise ValueError("fixture slot must be one-based, from 1 through 3")
    digest = _text(raw.get("sha256"))
    if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        raise ValueError("fixture sha256 must be 64 lowercase hexadecimal characters")
    return Fixture(Path(_text(raw.get("path"))), digest, slot - 1)


def _counts(value: object) -> dict[str, int]:
    result: dict[str, int] = {}
    for key, count in _object(value).items():
        if not key.isascii() or not key.isdecimal() or str(int(key)) != key:
            raise ValueError("expected inventory IDs must be canonical decimal strings")
        mapped = snes_to_ds_item(int(key))
        if mapped is None or mapped.category == "key_item":
            raise ValueError(f"expected inventory ID {key} is not a common ordinary item")
        if type(count) is not int or count <= 0:
            raise ValueError("expected inventory counts must be positive integers")
        result[key] = count
    return result


def load_cases(path: Path) -> tuple[TransportCase, ...]:
    """Validate the manifest before touching any fixture payloads."""
    document = _object(json.loads(path.read_text()))
    if type(document.get("version")) is not int or document["version"] != 1:
        raise ValueError("manifest version must be 1")
    raw_cases = document.get("cases")
    if not isinstance(raw_cases, list) or not raw_cases:
        raise ValueError("manifest cases must be a nonempty list")
    cases: list[TransportCase] = []
    ids: set[str] = set()
    for value in cast(list[object], raw_cases):
        raw = _object(value)
        case_id = _text(raw.get("id"))
        if case_id in ids:
            raise ValueError(f"duplicate case ID: {case_id}")
        ids.add(case_id)
        direction = raw.get("direction")
        if direction not in ("snes-to-ds", "ds-to-snes"):
            raise ValueError(f"unsupported direction: {direction!r}")
        cases.append(
            TransportCase(
                case_id,
                direction,
                _fixture(raw.get("source")),
                _fixture(raw.get("template")),
                _text(raw.get("profile")),
                _counts(raw.get("expected_ordinary_counts")),
            )
        )
    return tuple(cases)


def _read_fixture(fixture: Fixture) -> bytes:
    payload = fixture.path.read_bytes()
    actual = hashlib.sha256(payload).hexdigest()
    if actual != fixture.sha256:
        raise ValueError(
            f"SHA-256 mismatch for {fixture.path}: expected {fixture.sha256}, got {actual}"
        )
    return payload


def _ordinary_counts(slot: bytes, *, target_ds: bool) -> dict[str, int]:
    counts: Counter[str] = Counter()
    if target_ds:
        for entry in ds.decode_inventory_entries(slot):
            mapped = ds_to_snes_shared_item(cast(int, entry["ds_id"]))
            if mapped is not None and mapped.category != "key_item":
                counts[str(mapped.ds_id)] += cast(int, entry["count"])
    else:
        for entry in snes.decode_inventory(slot):
            mapped = snes_to_ds_item(entry["snes_id"])
            if mapped is not None and mapped.category != "key_item":
                counts[str(entry["snes_id"])] += entry["count"]
    return dict(sorted(counts.items(), key=lambda item: int(item[0])))


def check_output(
    case: TransportCase,
    template: bytes,
    output: bytes,
    plan: ConversionPlan,
) -> dict[str, object]:
    """Independently check ownership, checksum, and expected common inventory counts."""
    target_ds = case.direction == "snes-to-ds"
    slot_index = case.template.slot
    if target_ds:
        parsed = ds.DsSaveAdapter().parse(output)
        base = ds.ds_abs(slot_index, 0)
        checksum_start = base + ds.CHECKSUM_OFFSET
        checksum_size = ds.CHECKSUM_SIZE
    else:
        parsed = snes.SnesSaveAdapter().parse(output)
        base = slot_index * snes.SLOT_SIZE
        checksum_start = snes.CHECKSUM_BASE + slot_index * 2
        checksum_size = 2
    allowed = set(range(checksum_start, checksum_start + checksum_size))
    for write in plan.writes:
        if write.space != "slot":
            raise ValueError(f"unsupported plan write space: {write.space}")
        allowed.update(range(base + write.offset, base + write.offset + write.length))
    changed = {
        index
        for index, (before, after) in enumerate(zip(template, output, strict=False))
        if before != after
    }
    undeclared = sorted(changed - allowed)
    checksum_valid = (
        parsed.checksum_status.actual[slot_index] == parsed.checksum_status.expected[slot_index]
    )
    counts = _ordinary_counts(parsed.slots[slot_index].data, target_ds=target_ds)
    checks = {
        "input_hashes": True,
        "output_size": len(output) == len(template),
        "selected_checksum": checksum_valid,
        "declared_byte_changes_only": not undeclared,
        "ordinary_counts": counts == case.expected_ordinary_counts,
    }
    return {
        "passed": all(checks.values()),
        "checks": checks,
        "output_sha256": hashlib.sha256(output).hexdigest(),
        "changed_byte_count": len(changed),
        "undeclared_changed_offsets": undeclared,
        "expected_ordinary_counts": case.expected_ordinary_counts,
        "actual_ordinary_counts": counts,
        "plan": plan.to_dict(),
    }


def run_case(case: TransportCase) -> dict[str, object]:
    """Run one conversion in memory and compare independently declared expectations."""
    result: dict[str, object] = {
        "id": case.case_id,
        "direction": case.direction,
        "profile": case.profile,
        "inputs": {
            name: {"path": str(fixture.path), "sha256": fixture.sha256, "slot": fixture.slot + 1}
            for name, fixture in (("source", case.source), ("template", case.template))
        },
    }
    try:
        source = _read_fixture(case.source)
        template = _read_fixture(case.template)
        if case.direction == "snes-to-ds":
            execution = snes_to_ds.SnesToDsDirection().execute_conversion(
                source_bytes=source,
                source_slot=case.source.slot,
                target_bytes=template,
                target_slot=case.template.slot,
                profile=snes_to_ds.get_target_profile(case.profile),
                policy=compatible_policy(),
                output_wrapper="raw",
                input_wrapper_hint="ds-raw",
            )
        else:
            execution = ds_to_snes.DsToSnesDirection().execute_conversion(
                source_bytes=source,
                source_slot=case.source.slot,
                target_bytes=template,
                target_slot=case.template.slot,
                profile=ds_to_snes.get_write_target_profile(case.profile),
                policy=compatible_policy(),
            )
        assert execution.output_bytes is not None
        result.update(check_output(case, template, execution.output_bytes, execution.plan))
    except (OSError, ValueError, SaveconvError) as exc:
        result.update(passed=False, error=str(exc))
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    output = cast(Path, args.output)
    report: dict[str, object] = {
        "version": 1,
        "scope": "offline conversion; no gameplay validation",
    }
    try:
        validate_distinct_paths((("manifest", args.cases), ("report output", output)))
        cases = load_cases(args.cases)
        for case in cases:
            for fixture in (case.source, case.template):
                validate_distinct_paths(
                    (("input fixture", fixture.path), ("report output", output))
                )
        results = [run_case(case) for case in cases]
        report.update(cases=results, passed=all(result["passed"] for result in results))
    except SaveconvError as exc:
        print(f"report output must not overwrite a manifest or input fixture: {exc}")
        return 1
    except (OSError, ValueError) as exc:
        report.update(passed=False, error=str(exc))
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2) + "\n")
    except OSError as exc:
        print(f"cannot write validation report: {exc}")
        return 1
    return 0 if report["passed"] else 1


if __name__ == "__main__":  # pragma: no cover - module entry point
    raise SystemExit(main())
