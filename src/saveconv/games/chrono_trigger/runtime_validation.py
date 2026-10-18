"""Recheck frozen saves against captured runtime bytes without operating an emulator.

Run ``python -m saveconv.games.chrono_trigger.runtime_validation CASES --output REPORT``.
Version-1 manifest paths resolve from the current directory; slots are one-based.
Each region declares a contiguous slot range and an equally sized captured artifact.
Expected differences are exact byte triples, never masks or wildcard allowances.
Passing checks establish only the declared byte comparisons, not gameplay behavior.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal, cast

from saveconv.core.errors import SaveconvError
from saveconv.games.chrono_trigger.adapters import ds, snes


@dataclass(frozen=True)
class Artifact:
    path: Path
    sha256: str


@dataclass(frozen=True, order=True)
class Difference:
    offset: int
    saved: int
    runtime: int


@dataclass(frozen=True)
class RuntimeRegion:
    name: str
    slot_offset: int
    ram_address: int
    artifact: Artifact
    length: int
    expected_differences: tuple[Difference, ...]


@dataclass(frozen=True)
class RuntimeCase:
    case_id: str
    format: Literal["snes-raw", "ds-raw"]
    save: Artifact
    slot: int
    regions: tuple[RuntimeRegion, ...]
    evidence: dict[str, object]


def _object(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError("expected a JSON object")
    return cast(dict[str, object], value)


def _list(value: object) -> list[object]:
    if not isinstance(value, list):
        raise ValueError("expected a JSON list")
    return cast(list[object], value)


def _text(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("expected a nonempty string")
    return value


def _integer(value: object, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"expected an integer from {minimum} through {maximum}")
    return value


def _artifact(value: object) -> Artifact:
    raw = _object(value)
    digest = _text(raw.get("sha256"))
    if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        raise ValueError("artifact sha256 must be 64 lowercase hexadecimal characters")
    return Artifact(Path(_text(raw.get("path"))), digest)


def _differences(value: object, length: int) -> tuple[Difference, ...]:
    result: list[Difference] = []
    offsets: set[int] = set()
    for item in _list(value):
        raw = _object(item)
        difference = Difference(
            _integer(raw.get("offset"), 0, length - 1),
            _integer(raw.get("saved"), 0, 255),
            _integer(raw.get("runtime"), 0, 255),
        )
        if difference.offset in offsets:
            raise ValueError(f"duplicate expected difference offset: {difference.offset}")
        if difference.saved == difference.runtime:
            raise ValueError("expected differences must contain unequal bytes")
        offsets.add(difference.offset)
        result.append(difference)
    return tuple(sorted(result))


def _regions(value: object, slot_size: int) -> tuple[RuntimeRegion, ...]:
    result: list[RuntimeRegion] = []
    names: set[str] = set()
    for item in _list(value):
        raw = _object(item)
        name = _text(raw.get("name"))
        if name in names:
            raise ValueError(f"duplicate region name: {name}")
        names.add(name)
        length = _integer(raw.get("length"), 1, slot_size)
        offset = _integer(raw.get("slot_offset"), 0, slot_size - length)
        address = _integer(raw.get("ram_address"), 0, 0x100000000 - length)
        result.append(
            RuntimeRegion(
                name,
                offset,
                address,
                _artifact(raw.get("artifact")),
                length,
                _differences(raw.get("expected_differences"), length),
            )
        )
    if not result:
        raise ValueError("case regions must be nonempty")
    return tuple(result)


def load_cases(path: Path) -> tuple[RuntimeCase, ...]:
    """Validate the complete manifest before opening any save or capture payload."""
    document = _object(json.loads(path.read_text(encoding="utf-8")))
    _integer(document.get("version"), 1, 1)
    cases: list[RuntimeCase] = []
    ids: set[str] = set()
    for item in _list(document.get("cases")):
        raw = _object(item)
        case_id = _text(raw.get("id"))
        if case_id in ids:
            raise ValueError(f"duplicate case ID: {case_id}")
        ids.add(case_id)
        format_id = raw.get("format")
        if format_id not in ("snes-raw", "ds-raw"):
            raise ValueError(f"unsupported format: {format_id!r}")
        save = _object(raw.get("save"))
        cases.append(
            RuntimeCase(
                case_id,
                format_id,
                _artifact(save),
                _integer(save.get("slot"), 1, 3),
                _regions(
                    raw.get("regions"), snes.SLOT_SIZE if format_id == "snes-raw" else ds.SLOT_SIZE
                ),
                _object(raw.get("evidence", {})),
            )
        )
    if not cases:
        raise ValueError("manifest cases must be nonempty")
    return tuple(cases)


def _read(artifact: Artifact) -> bytes:
    payload = artifact.path.read_bytes()
    actual = hashlib.sha256(payload).hexdigest()
    if actual != artifact.sha256:
        raise ValueError(
            f"SHA-256 mismatch for {artifact.path}: expected {artifact.sha256}, got {actual}"
        )
    return payload


def _check_region(region: RuntimeRegion, slot: bytes) -> dict[str, object]:
    result: dict[str, object] = {
        "name": region.name,
        "slot_offset": region.slot_offset,
        "ram_address": region.ram_address,
        "length": region.length,
        "artifact": {"path": str(region.artifact.path), "sha256": region.artifact.sha256},
        "expected_differences": [asdict(item) for item in region.expected_differences],
    }
    try:
        runtime = _read(region.artifact)
        if len(runtime) != region.length:
            raise ValueError(
                f"capture length mismatch: expected {region.length}, got {len(runtime)}"
            )
        saved = slot[region.slot_offset : region.slot_offset + region.length]
        actual = tuple(
            Difference(offset, before, after)
            for offset, (before, after) in enumerate(zip(saved, runtime, strict=True))
            if before != after
        )
        passed = actual == region.expected_differences
        status = "exact" if not actual else "observed_differences"
        result.update(
            passed=passed,
            status=status if passed else "unexpected_differences",
            actual_differences=[asdict(item) for item in actual],
        )
    except (OSError, ValueError) as exc:
        result.update(passed=False, error=str(exc))
    return result


def run_case(case: RuntimeCase) -> dict[str, object]:
    """Recheck the selected checksum and every declared capture independently."""
    result: dict[str, object] = {
        "id": case.case_id,
        "format": case.format,
        "save": {"path": str(case.save.path), "sha256": case.save.sha256, "slot": case.slot},
        "evidence": case.evidence,
    }
    try:
        payload = _read(case.save)
        parsed = (
            snes.SnesSaveAdapter().parse(payload)
            if case.format == "snes-raw"
            else ds.DsSaveAdapter().parse(payload)
        )
        index = case.slot - 1
        valid = parsed.checksum_status.actual[index] == parsed.checksum_status.expected[index]
        result["selected_checksum_valid"] = valid
        regions = [_check_region(region, parsed.slots[index].data) for region in case.regions]
        result.update(regions=regions, passed=valid and all(region["passed"] for region in regions))
    except (OSError, ValueError, SaveconvError) as exc:
        result.update(passed=False, error=str(exc))
    return result


def _protect_output(output: Path, manifest: Path, cases: tuple[RuntimeCase, ...]) -> None:
    protected = [manifest]
    for case in cases:
        protected.append(case.save.path)
        protected.extend(region.artifact.path for region in case.regions)
    for path in protected:
        if output.resolve() == path.resolve() or (
            output.exists() and path.exists() and output.samefile(path)
        ):
            raise ValueError("report output must not overwrite a manifest, save or capture")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    manifest = cast(Path, args.cases)
    output = cast(Path, args.output)
    try:
        cases = load_cases(manifest)
        _protect_output(output, manifest, cases)
    except (OSError, ValueError) as exc:
        print(f"cannot validate runtime manifest: {exc}")
        return 1
    results = [run_case(case) for case in cases]
    passed = all(result["passed"] for result in results)
    report = {
        "version": 1,
        "scope": "offline captured-byte comparisons; no emulator operation or gameplay validation",
        "passed": passed,
        "cases": results,
    }
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        print(f"cannot write validation report: {exc}")
        return 1
    return 0 if passed else 1


if __name__ == "__main__":  # pragma: no cover - module entry point
    raise SystemExit(main())
