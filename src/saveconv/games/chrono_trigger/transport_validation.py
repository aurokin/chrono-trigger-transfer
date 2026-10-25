"""Offline fixture checks; paths in the version-1 manifest resolve from the current directory.

Run from the repository root with ``python -m saveconv.games.chrono_trigger.transport_validation
CASES_JSON --output REPORT_JSON``. Slots are one-based. Expected ordinary counts use
common SNES item IDs as decimal keys and exclude key items and DS-exclusive items.

Optional case fields are checked against the decoded output: ``expected_first_two_characters``
(Crono's and Marle's learned-tech count, single-tech mask, total TP and next-tech countdown),
``expected_dual_group0`` (the transported 0xE0 bits of the first dual-tech mask),
``strength_contract`` (the named character's permanent strength baseline and Power Tab
quantity, which must match in source and template and carry the source values into the
output), ``expected_household`` (output fair household events 53/5D/5E/5F) and
``expected_output_sha256`` (the whole output file, byte-exact). ``sidecar`` is a
``{path, sha256}`` restoration sidecar bound and applied exactly as ``ct-convert --sidecar-in``
does; a declared sidecar that does not bind fails the case. ``ancestry``
is recorded provenance: its ``direct_case`` must name an opposite-direction case in the same
manifest; the rest is copied to the report unverified.
Only a JSON report is written; these checks do not establish emulator/gameplay behavior.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, TypedDict, cast

from saveconv.cli_sidecar import SidecarInput, SidecarPaths, load_sidecar_input
from saveconv.core.errors import SaveconvError
from saveconv.core.paths import validate_distinct_paths
from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.core.policies.mismatch_policy import SidecarMode, compatible_policy
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.crosswalk import ds_to_snes_shared_item, snes_to_ds_item
from saveconv.games.chrono_trigger.directions import ds_to_snes, snes_to_ds
from saveconv.games.chrono_trigger.household_state import HouseholdState
from saveconv.games.chrono_trigger.ir import CharacterCanonicalDict, ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.title_unlock import file_owned_offsets

# Power Tab / Strength Capsule, keyed like expected_ordinary_counts; see
# data/character_boost_static_evidence.json.
STRENGTH_ITEM = "205"
# The tech planner transports only these bits of each dual-tech mask.
DUAL_OWNED_MASK = 0xE0
HOUSEHOLD_KEYS = ("53", "5D", "5E", "5F")
ANCESTRY_KEYS = frozenset(("direct_case", "kind", "source_kind", "source_reload_case", "endpoint"))


class TechState(TypedDict):
    learned_count: int
    single_mask: int
    total_tp: int | None
    next_tech_tp: int | None


class StrengthContract(TypedDict):
    character: str
    source_baseline: int
    template_baseline: int
    source_item_quantity: int
    template_item_quantity: int


@dataclass(frozen=True)
class Fixture:
    path: Path
    sha256: str
    slot: int


@dataclass(frozen=True)
class SidecarFixture:
    path: Path
    sha256: str


@dataclass(frozen=True)
class TransportCase:
    case_id: str
    direction: Literal["snes-to-ds", "ds-to-snes"]
    source: Fixture
    template: Fixture
    profile: str
    expected_ordinary_counts: dict[str, int]
    expected_first_two_characters: tuple[TechState, TechState] | None = None
    expected_dual_group0: int | None = None
    strength_contract: StrengthContract | None = None
    expected_household: dict[str, int] | None = None
    expected_output_sha256: str | None = None
    ancestry: dict[str, str] | None = None
    sidecar: SidecarFixture | None = None


def _object(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError("expected a JSON object")
    return cast(dict[str, object], value)


def _text(value: object) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError("expected a nonempty string")
    return value


def _int(value: object, maximum: int, name: str) -> int:
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f"{name} must be an integer from 0 through {maximum}")
    return value


def _exact(value: object, keys: tuple[str, ...], name: str) -> dict[str, object]:
    raw = _object(value)
    if set(raw) != set(keys):
        raise ValueError(f"{name} must have exactly these keys: {', '.join(keys)}")
    return raw


def _sha256(value: object) -> str:
    digest = _text(value)
    if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        raise ValueError("sha256 must be 64 lowercase hexadecimal characters")
    return digest


def _fixture(value: object) -> Fixture:
    raw = _object(value)
    slot = raw.get("slot")
    if type(slot) is not int or not 1 <= slot <= 3:
        raise ValueError("fixture slot must be one-based, from 1 through 3")
    digest = _sha256(raw.get("sha256"))
    return Fixture(Path(_text(raw.get("path"))), digest, slot - 1)


def _sidecar(value: object) -> SidecarFixture:
    raw = _exact(value, ("path", "sha256"), "sidecar")
    return SidecarFixture(Path(_text(raw["path"])), _sha256(raw["sha256"]))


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


def _tech_state(value: object) -> TechState:
    raw = _exact(value, tuple(TechState.__annotations__), "character tech expectation")
    return TechState(
        learned_count=_int(raw["learned_count"], 0xFF, "learned_count"),
        single_mask=_int(raw["single_mask"], 0xFF, "single_mask"),
        total_tp=_int(raw["total_tp"], 9_999_999, "total_tp"),
        next_tech_tp=_int(raw["next_tech_tp"], 0xFFFF, "next_tech_tp"),
    )


def _first_two(value: object) -> tuple[TechState, TechState]:
    if not isinstance(value, list) or len(cast(list[object], value)) != 2:
        raise ValueError("expected_first_two_characters must list exactly two characters")
    first, second = cast(list[object], value)
    return _tech_state(first), _tech_state(second)


def _dual_group0(value: object) -> int:
    mask = _int(value, 0xFF, "expected_dual_group0")
    if mask & ~DUAL_OWNED_MASK:
        raise ValueError("expected_dual_group0 may set only the transported 0xE0 bits")
    return mask


def _strength_contract(value: object) -> StrengthContract:
    raw = _exact(value, tuple(StrengthContract.__annotations__), "strength_contract")
    character = raw["character"]
    if not isinstance(character, str) or character not in snes.CHARACTER_NAMES:
        raise ValueError(f"unknown strength_contract character: {character!r}")
    return StrengthContract(
        character=character,
        source_baseline=_int(raw["source_baseline"], 0xFF, "source_baseline"),
        template_baseline=_int(raw["template_baseline"], 0xFF, "template_baseline"),
        source_item_quantity=_int(raw["source_item_quantity"], 0xFF, "source_item_quantity"),
        template_item_quantity=_int(raw["template_item_quantity"], 0xFF, "template_item_quantity"),
    )


def _household(value: object) -> dict[str, int]:
    raw = _exact(value, HOUSEHOLD_KEYS, "expected_household")
    return {key: _int(raw[key], 0xFF, f"expected_household {key}") for key in HOUSEHOLD_KEYS}


def _ancestry(value: object) -> dict[str, str]:
    raw = _object(value)
    if "direct_case" not in raw or not raw.keys() <= ANCESTRY_KEYS:
        raise ValueError(f"ancestry needs direct_case and only these keys: {sorted(ANCESTRY_KEYS)}")
    return {key: _text(item) for key, item in raw.items()}


def _optional[T](raw: dict[str, object], key: str, parse: Callable[[object], T]) -> T | None:
    return parse(raw[key]) if key in raw else None


def _case(raw: dict[str, object]) -> TransportCase:
    """Parse one case; unknown top-level fields are left for release_check to report."""
    case_id = _text(raw.get("id"))
    direction = raw.get("direction")
    if direction not in ("snes-to-ds", "ds-to-snes"):
        raise ValueError(f"unsupported direction: {direction!r}")
    return TransportCase(
        case_id,
        direction,
        _fixture(raw.get("source")),
        _fixture(raw.get("template")),
        _text(raw.get("profile")),
        _counts(raw.get("expected_ordinary_counts")),
        _optional(raw, "expected_first_two_characters", _first_two),
        _optional(raw, "expected_dual_group0", _dual_group0),
        _optional(raw, "strength_contract", _strength_contract),
        _optional(raw, "expected_household", _household),
        _optional(raw, "expected_output_sha256", _sha256),
        _optional(raw, "ancestry", _ancestry),
        _optional(raw, "sidecar", _sidecar),
    )


def load_cases(path: Path) -> tuple[TransportCase, ...]:
    """Validate the manifest before touching any fixture payloads."""
    document = _object(json.loads(path.read_text(encoding="utf-8")))
    if type(document.get("version")) is not int or document["version"] != 1:
        raise ValueError("manifest version must be 1")
    raw_cases = document.get("cases")
    if not isinstance(raw_cases, list) or not raw_cases:
        raise ValueError("manifest cases must be a nonempty list")
    directions: dict[str, str] = {}
    cases: list[TransportCase] = []
    for value in cast(list[object], raw_cases):
        case = _case(_object(value))
        if case.case_id in directions:
            raise ValueError(f"duplicate case ID: {case.case_id}")
        directions[case.case_id] = case.direction
        cases.append(case)
    for case in cases:
        linked = None if case.ancestry is None else directions.get(case.ancestry["direct_case"])
        if case.ancestry is not None and linked in (None, case.direction):
            raise ValueError(
                f"{case.case_id} ancestry direct_case must name an opposite-direction case"
            )
    return tuple(cases)


def payload_paths(case: TransportCase) -> tuple[Path, ...]:
    """Every file the case reads: source, template and any declared sidecar."""
    sidecar = () if case.sidecar is None else (case.sidecar.path,)
    return (case.source.path, case.template.path, *sidecar)


def _read_fixture(fixture: Fixture | SidecarFixture) -> bytes:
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


@dataclass(frozen=True)
class _Decoded:
    checksum_valid: bool
    ir: ChronoTriggerIr
    slot: bytes


def _decode(payload: bytes, slot_index: int, *, is_ds: bool) -> _Decoded:
    if is_ds:
        ds_adapter = ds.DsSaveAdapter()
        ds_parsed = ds_adapter.parse(payload)
        status, slot = ds_parsed.checksum_status, ds_parsed.slots[slot_index].data
        ir = ds_adapter.extract_ir(ds_parsed, slot_index)
    else:
        snes_adapter = snes.SnesSaveAdapter()
        snes_parsed = snes_adapter.parse(payload)
        status, slot = snes_parsed.checksum_status, snes_parsed.slots[slot_index].data
        ir = snes_adapter.extract_ir(snes_parsed, slot_index)
    return _Decoded(status.actual[slot_index] == status.expected[slot_index], ir, slot)


def _character(ir: ChronoTriggerIr, name: str) -> CharacterCanonicalDict:
    return cast(CharacterCanonicalDict, ir.canonical["characters"][name])


def _tech_states(ir: ChronoTriggerIr) -> list[TechState] | None:
    techs = ir.canonical.get("techs")
    if techs is None:
        return None
    return [
        TechState(
            learned_count=techs["counts"][index],
            single_mask=techs["single_masks"][index],
            total_tp=_character(ir, name).get("total_tp"),
            next_tech_tp=_character(ir, name).get("next_tech_tp"),
        )
        for index, name in enumerate(snes.CHARACTER_NAMES[:2])
    ]


def _strength(decoded: _Decoded, character: str, *, is_ds: bool) -> dict[str, int | None]:
    stats = _character(decoded.ir, character).get("stats", {})
    return {
        "baseline": stats.get("baseline_power"),
        "item_quantity": _ordinary_counts(decoded.slot, target_ds=is_ds).get(STRENGTH_ITEM, 0),
    }


def _strength_check(
    case: TransportCase,
    contract: StrengthContract,
    inputs: tuple[bytes, bytes],
    output: _Decoded,
) -> tuple[bool, dict[str, object]]:
    """Inputs must match the recorded contract; the output must carry the source values."""
    target_ds = case.direction == "snes-to-ds"
    name = contract["character"]
    source = _decode(inputs[0], case.source.slot, is_ds=not target_ds)
    template = _decode(inputs[1], case.template.slot, is_ds=target_ds)
    actual = {
        "source": _strength(source, name, is_ds=not target_ds),
        "template": _strength(template, name, is_ds=target_ds),
        "output": _strength(output, name, is_ds=target_ds),
    }
    source_values = {
        "baseline": contract["source_baseline"],
        "item_quantity": contract["source_item_quantity"],
    }
    expected = {
        "source": source_values,
        "template": {
            "baseline": contract["template_baseline"],
            "item_quantity": contract["template_item_quantity"],
        },
        "output": source_values,
    }
    return actual == expected, cast(dict[str, object], actual)


def _field_checks(
    case: TransportCase, inputs: tuple[bytes, bytes], output: _Decoded
) -> tuple[dict[str, bool], dict[str, object]]:
    """Compare the optional per-case expectations with the decoded output slot."""
    checks: dict[str, bool] = {}
    actual: dict[str, object] = {}
    if case.expected_first_two_characters is not None:
        states = _tech_states(output.ir)
        checks["first_two_characters"] = states == list(case.expected_first_two_characters)
        actual["actual_first_two_characters"] = states
    if case.expected_dual_group0 is not None:
        techs = output.ir.canonical.get("techs")
        dual = None if techs is None else techs["dual_masks"][0] & DUAL_OWNED_MASK
        checks["dual_group0"] = dual == case.expected_dual_group0
        actual["actual_dual_group0"] = dual
    if case.strength_contract is not None:
        passed, strength = _strength_check(case, case.strength_contract, inputs, output)
        checks["strength_contract"] = passed
        actual["actual_strength"] = strength
    if case.expected_household is not None:
        native = output.ir.native["source"]["format_specific"]
        state = cast(HouseholdState, native["household_state"])
        household = dict(zip(HOUSEHOLD_KEYS, state["household"], strict=True))
        checks["household"] = household == case.expected_household
        actual["actual_household"] = household
    return checks, actual


def check_output(
    case: TransportCase,
    source: bytes,
    template: bytes,
    output: bytes,
    plan: ConversionPlan,
) -> dict[str, object]:
    """Independently check ownership, checksum, inventory counts and recorded expectations."""
    target_ds = case.direction == "snes-to-ds"
    slot_index = case.template.slot
    if target_ds:
        base = ds.ds_abs(slot_index, 0)
        checksum_start = base + ds.CHECKSUM_OFFSET
        checksum_size = ds.CHECKSUM_SIZE
    else:
        base = slot_index * snes.SLOT_SIZE
        checksum_start = snes.CHECKSUM_BASE + slot_index * 2
        checksum_size = 2
    decoded = _decode(output, slot_index, is_ds=target_ds)
    allowed = set(range(checksum_start, checksum_start + checksum_size)) | file_owned_offsets(plan)
    for write in plan.writes:
        if write.space == "file":
            continue
        if write.space != "slot":
            raise ValueError(f"unsupported plan write space: {write.space}")
        allowed.update(range(base + write.offset, base + write.offset + write.length))
    changed = {
        index
        for index, (before, after) in enumerate(zip(template, output, strict=False))
        if before != after
    }
    undeclared = sorted(changed - allowed)
    counts = _ordinary_counts(decoded.slot, target_ds=target_ds)
    field_checks, actual_fields = _field_checks(case, (source, template), decoded)
    output_sha256 = hashlib.sha256(output).hexdigest()
    if case.expected_output_sha256 is not None:
        field_checks["output_sha256"] = output_sha256 == case.expected_output_sha256
    checks = {
        "input_hashes": True,
        "output_size": len(output) == len(template),
        "selected_checksum": decoded.checksum_valid,
        "declared_byte_changes_only": not undeclared,
        "ordinary_counts": counts == case.expected_ordinary_counts,
        **field_checks,
    }
    return {
        "passed": all(checks.values()),
        "checks": checks,
        "output_sha256": output_sha256,
        "changed_byte_count": len(changed),
        "undeclared_changed_offsets": undeclared,
        "expected_ordinary_counts": case.expected_ordinary_counts,
        "actual_ordinary_counts": counts,
        **actual_fields,
        "plan": plan.to_dict(),
    }


def _bind_sidecar(
    case: TransportCase,
    direction: snes_to_ds.SnesToDsDirection | ds_to_snes.DsToSnesDirection,
    spec: snes_to_ds.SnesToDsDirectionSpec | ds_to_snes.DsToSnesDirectionSpec,
    source: bytes,
    mode: SidecarMode,
) -> SidecarInput:
    """Bind the declared sidecar as ``--sidecar-in`` does; one that does not bind raises."""
    if case.sidecar is None:
        return SidecarInput()
    _read_fixture(case.sidecar)
    return load_sidecar_input(
        SidecarPaths(mode=mode, input_path=case.sidecar.path, input_origin="explicit"),
        source_format=spec.source_format,
        target_format=spec.target_format,
        source_slot=case.source.slot,
        source_lineage=lambda: direction.source_lineage(source, case.source.slot),
    )


def _convert(
    case: TransportCase, source: bytes, template: bytes
) -> tuple[bytes | None, ConversionPlan, SidecarInput]:
    policy = compatible_policy()
    if case.direction == "snes-to-ds":
        forward = snes_to_ds.SnesToDsDirection()
        sidecar = _bind_sidecar(
            case, forward, snes_to_ds.SnesToDsDirectionSpec(), source, policy.sidecar
        )
        execution = forward.execute_conversion(
            source_bytes=source,
            source_slot=case.source.slot,
            target_bytes=template,
            target_slot=case.template.slot,
            profile=snes_to_ds.get_target_profile(case.profile),
            policy=policy,
            output_wrapper="raw",
            input_wrapper_hint="ds-raw",
            sidecar_entries=sidecar.entries,
            sidecar_story=sidecar.story,
        )
    else:
        reverse = ds_to_snes.DsToSnesDirection()
        sidecar = _bind_sidecar(
            case, reverse, ds_to_snes.DsToSnesDirectionSpec(), source, policy.sidecar
        )
        execution = reverse.execute_conversion(
            source_bytes=source,
            source_slot=case.source.slot,
            target_bytes=template,
            target_slot=case.template.slot,
            profile=ds_to_snes.get_write_target_profile(case.profile),
            policy=policy,
            sidecar_entries=sidecar.entries,
            sidecar_story=sidecar.story,
        )
    return execution.output_bytes, execution.plan, sidecar


def run_case(case: TransportCase) -> dict[str, object]:
    """Run one conversion in memory and compare independently declared expectations."""
    inputs: dict[str, object] = {
        name: {"path": str(fixture.path), "sha256": fixture.sha256, "slot": fixture.slot + 1}
        for name, fixture in (("source", case.source), ("template", case.template))
    }
    if case.sidecar is not None:
        inputs["sidecar"] = {"path": str(case.sidecar.path), "sha256": case.sidecar.sha256}
    result: dict[str, object] = {
        "id": case.case_id,
        "direction": case.direction,
        "profile": case.profile,
        "inputs": inputs,
    }
    if case.ancestry is not None:
        result["ancestry"] = case.ancestry
    try:
        source = _read_fixture(case.source)
        template = _read_fixture(case.template)
        output, plan, sidecar = _convert(case, source, template)
        assert output is not None
        if sidecar.report is not None:
            result["sidecar"] = {
                "binding": sidecar.report["status"],
                "restorations": {item.field: item.status for item in plan.sidecar_restorations},
            }
        result.update(check_output(case, source, template, output, plan))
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
            for path in payload_paths(case):
                validate_distinct_paths((("input fixture", path), ("report output", output)))
        results = [run_case(case) for case in cases]
        report.update(cases=results, passed=all(result["passed"] for result in results))
    except SaveconvError as exc:
        print(f"report output must not overwrite a manifest or input fixture: {exc}")
        return 1
    except (OSError, ValueError) as exc:
        report.update(passed=False, error=str(exc))
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        print(f"cannot write validation report: {exc}")
        return 1
    return 0 if report["passed"] else 1


if __name__ == "__main__":  # pragma: no cover - module entry point
    raise SystemExit(main())
