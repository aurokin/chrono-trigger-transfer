from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest

from games.chrono_trigger.synthetic import initialize_save
from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite, PlanMeta, SidecarCapture
from saveconv.core.sidecars.document import build_sidecar_document
from saveconv.games.chrono_trigger import transport_validation as validation
from saveconv.games.chrono_trigger.adapters import ds, snes


def _fixtures(tmp_path: Path) -> tuple[validation.Fixture, validation.Fixture]:
    snes_raw = bytearray(snes.FILE_SIZE)
    initialize_save(snes_raw, "snes-raw")
    ds_raw = bytearray(ds.MIN_FILE_SIZE)
    initialize_save(ds_raw, "ds-raw")
    ds_raw[
        ds.FILE_HEADER_MARKER_OFFSET : ds.FILE_HEADER_MARKER_OFFSET
        + len(ds.FILE_HEADER_MARKER_BYTES)
    ] = ds.FILE_HEADER_MARKER_BYTES
    for index in range(3):
        s = index * snes.SLOT_SIZE
        snes_raw[s + snes.PARTY_OFFSET : s + snes.PARTY_OFFSET + 3] = bytes((0, 1, 2))
        snes_raw[s + snes.ITEM_TYPE_OFFSET : s + snes.ITEM_TYPE_OFFSET + 3] = bytes((189, 213, 255))
        snes_raw[s + snes.ITEM_COUNT_OFFSET : s + snes.ITEM_COUNT_OFFSET + 3] = bytes((7, 1, 2))
        d = ds.ds_abs(index, 0)
        ds_raw[d + ds.PARTY_OFFSET : d + ds.PARTY_OFFSET + 3] = bytes((0, 1, 2))
        ds_raw[d + ds.CONSUMABLES_OFFSET : d + ds.CONSUMABLES_OFFSET + 4] = b"\x01\x40\x07\x00"
        ds_raw[d + ds.KEY_ITEMS_OFFSET : d + ds.KEY_ITEMS_OFFSET + 4] = b"\x01\x50\x01\x00"
        ds_raw[d + ds.WEAPONS_OFFSET : d + ds.WEAPONS_OFFSET + 4] = b"\x56\x00\x03\x00"
    snes_bytes = snes.write_snes_checksums(bytes(snes_raw))
    ds_bytes = bytes(ds_raw)
    for index in range(3):
        ds_bytes = ds.write_ds_slot_checksum(ds_bytes, index)
    fixtures: list[validation.Fixture] = []
    for name, payload in (("test.srm", snes_bytes), ("test.sav", ds_bytes)):
        path = tmp_path / name
        path.write_bytes(payload)
        fixtures.append(validation.Fixture(path, hashlib.sha256(payload).hexdigest(), 1))
    return fixtures[0], fixtures[1]


def _sidecar(tmp_path: Path, *, exported_slot: int = 1) -> validation.SidecarFixture:
    """A SNES->DS export sidecar recording gold 5 exported as 0 into DS slot ``exported_slot``."""
    meta = PlanMeta("chrono-trigger", "snes-raw", "ds-raw", "test", 1, exported_slot)
    capture = SidecarCapture("canonical.resources.gold", 5, 0, "test")
    payload = json.dumps(
        build_sidecar_document(meta, (capture,), {"canonical.progress.timer": 0}).to_dict()
    ).encode()
    path = tmp_path / "test.sav.saveconv.sidecar.json"
    path.write_bytes(payload)
    return validation.SidecarFixture(path, hashlib.sha256(payload).hexdigest())


_ZERO_TECHS = validation.TechState(learned_count=0, single_mask=0, total_tp=0, next_tech_tp=0)
_ZERO_STRENGTH = validation.StrengthContract(
    character="Crono",
    source_baseline=0,
    template_baseline=0,
    source_item_quantity=0,
    template_item_quantity=0,
)


_ZERO_HOUSEHOLD = {"53": 0, "5D": 0, "5E": 0, "5F": 0}


def _cases(tmp_path: Path) -> tuple[validation.TransportCase, ...]:
    snes_fixture, ds_fixture = _fixtures(tmp_path)
    return (
        validation.TransportCase(
            "forward",
            "snes-to-ds",
            snes_fixture,
            ds_fixture,
            "chrono_trigger.ds.default",
            {"189": 7},
        ),
        validation.TransportCase(
            "reverse",
            "ds-to-snes",
            ds_fixture,
            snes_fixture,
            "chrono_trigger.snes.default",
            {"189": 7},
            expected_first_two_characters=(_ZERO_TECHS, _ZERO_TECHS),
            expected_dual_group0=0,
            strength_contract=_ZERO_STRENGTH,
            expected_household=_ZERO_HOUSEHOLD,
            ancestry={"direct_case": "forward", "kind": "synthetic-return"},
        ),
    )


def _manifest(case: validation.TransportCase) -> dict[str, object]:
    def fixture(value: validation.Fixture) -> dict[str, object]:
        return {"path": str(value.path), "sha256": value.sha256, "slot": value.slot + 1}

    optional = {
        "expected_first_two_characters": case.expected_first_two_characters,
        "expected_dual_group0": case.expected_dual_group0,
        "strength_contract": case.strength_contract,
        "expected_household": case.expected_household,
        "expected_output_sha256": case.expected_output_sha256,
        "ancestry": case.ancestry,
        "sidecar": None
        if case.sidecar is None
        else {"path": str(case.sidecar.path), "sha256": case.sidecar.sha256},
    }
    return {
        "id": case.case_id,
        "direction": case.direction,
        "source": fixture(case.source),
        "template": fixture(case.template),
        "profile": case.profile,
        "expected_ordinary_counts": case.expected_ordinary_counts,
        **{key: value for key, value in optional.items() if value is not None},
    }


def test_both_directions_check_counts_bytes_and_selected_checksums(tmp_path: Path) -> None:
    cases = _cases(tmp_path)
    manifest = tmp_path / "cases.json"
    manifest.write_text(
        json.dumps({"version": 1, "cases": [_manifest(case) for case in cases]}), encoding="utf-8"
    )
    assert validation.load_cases(manifest) == cases
    output = tmp_path / "reports" / "result.json"
    assert validation.main([str(manifest), "--output", str(output)]) == 0
    report = cast(dict[str, object], json.loads(output.read_text(encoding="utf-8")))
    assert report["passed"] is True
    for result in cast(list[dict[str, object]], report["cases"]):
        assert result["passed"] is True
        assert result["actual_ordinary_counts"] == {"189": 7}
        assert result["undeclared_changed_offsets"] == []
        assert len(cast(str, result["output_sha256"])) == 64
        assert result["plan"]
    reverse = cast(list[dict[str, object]], report["cases"])[1]
    assert cast(dict[str, bool], reverse["checks"]).keys() >= {
        "first_two_characters",
        "dual_group0",
        "strength_contract",
        "household",
    }
    assert reverse["actual_household"] == _ZERO_HOUSEHOLD
    assert reverse["ancestry"] == {"direct_case": "forward", "kind": "synthetic-return"}
    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "cases.json",
        "reports",
        "test.sav",
        "test.srm",
    ]


@pytest.mark.parametrize("failure", ["hash", "missing", "conversion", "counts"])
def test_fixture_failures_have_actionable_reports(tmp_path: Path, failure: str) -> None:
    case = _cases(tmp_path)[0]
    if failure == "hash":
        case = replace(case, source=replace(case.source, sha256="0" * 64))
    elif failure == "missing":
        case = replace(case, source=replace(case.source, path=tmp_path / "missing.srm"))
    elif failure == "conversion":
        case = replace(case, profile="nonexistent")
    else:
        case = replace(case, expected_ordinary_counts={"189": 8})
    result = validation.run_case(case)
    assert result["passed"] is False
    if failure == "counts":
        assert result["actual_ordinary_counts"] == {"189": 7}
        assert result["expected_ordinary_counts"] == {"189": 8}
    else:
        assert {
            "hash": "SHA-256 mismatch",
            "missing": "missing.srm",
            "conversion": "unknown target profile",
        }[failure] in str(result["error"])


def _empty_plan() -> ConversionPlan:
    return ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile="test",
            source_slot=1,
            target_slot=1,
        )
    )


@pytest.mark.parametrize("mutation", ["undeclared", "checksum", "size", "space"])
def test_output_validation_catches_writer_regressions(tmp_path: Path, mutation: str) -> None:
    case = _cases(tmp_path)[0]
    template = case.template.path.read_bytes()
    output = bytearray(template)
    plan = _empty_plan()
    if mutation == "undeclared":
        output[ds.ds_abs(0, 0x200)] ^= 1
        output = bytearray(ds.write_ds_slot_checksum(bytes(output), 0))
    elif mutation == "checksum":
        output[ds.ds_abs(case.template.slot, ds.CHECKSUM_OFFSET)] ^= 1
    elif mutation == "size":
        output.append(0)
    else:
        plan = replace(
            plan,
            writes=(
                PatchWrite(
                    space="other",
                    field="bad",
                    offset=0,
                    length=1,
                    encoding="u8",
                    planner="bad",
                ),
            ),
        )
        with pytest.raises(ValueError, match="unsupported plan write space"):
            validation.check_output(case, template, template, bytes(output), plan)
        return
    result = validation.check_output(case, template, template, bytes(output), plan)
    assert result["passed"] is False
    checks = cast(dict[str, bool], result["checks"])
    assert (
        checks[
            {
                "undeclared": "declared_byte_changes_only",
                "checksum": "selected_checksum",
                "size": "output_size",
            }[mutation]
        ]
        is False
    )


@pytest.mark.parametrize(
    "replacement, message",
    [
        ([], "JSON object"),
        ({"version": True}, "version"),
        ({"version": 2}, "version"),
        ({"version": 1, "cases": []}, "nonempty list"),
        ({"version": 1, "cases": {}}, "nonempty list"),
    ],
)
def test_rejects_bad_manifest(tmp_path: Path, replacement: object, message: str) -> None:
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(replacement), encoding="utf-8")
    report = tmp_path / "report.json"
    assert validation.main([str(path), "--output", str(report)]) == 1
    assert message in report.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "key, value, message",
    [
        ("id", "", "nonempty string"),
        ("id", 3, "nonempty string"),
        ("direction", "bad", "unsupported direction"),
        ("source", {"slot": True}, "one-based"),
        ("source", {"slot": 4}, "one-based"),
        ("source", {"slot": 1, "sha256": "abc"}, "hexadecimal"),
        ("source", {"slot": 1, "sha256": "z" * 64}, "hexadecimal"),
        ("expected_ordinary_counts", {"01": 2}, "decimal"),
        ("expected_ordinary_counts", {"a": 2}, "decimal"),
        ("expected_ordinary_counts", {"\u0661": 2}, "decimal"),
        ("expected_ordinary_counts", {"0": 2}, "ordinary item"),
        ("expected_ordinary_counts", {"213": 2}, "ordinary item"),
        ("expected_ordinary_counts", {"189": True}, "positive integers"),
        ("expected_ordinary_counts", {"189": 0}, "positive integers"),
        ("expected_first_two_characters", "x", "exactly two"),
        ("expected_first_two_characters", [_ZERO_TECHS], "exactly two"),
        ("expected_first_two_characters", [{"total_tp": 0}, _ZERO_TECHS], "exactly these keys"),
        (
            "expected_first_two_characters",
            [{**_ZERO_TECHS, "learned_count": 256}, _ZERO_TECHS],
            "learned_count must be",
        ),
        (
            "expected_first_two_characters",
            [_ZERO_TECHS, {**_ZERO_TECHS, "total_tp": True}],
            "total_tp must be",
        ),
        ("expected_dual_group0", -1, "expected_dual_group0 must be"),
        ("expected_dual_group0", 0x10, "0xE0 bits"),
        ("strength_contract", {"character": "Crono"}, "exactly these keys"),
        ("strength_contract", {**_ZERO_STRENGTH, "character": "Nobody"}, "character"),
        ("strength_contract", {**_ZERO_STRENGTH, "character": 0}, "character"),
        ("strength_contract", {**_ZERO_STRENGTH, "source_baseline": 256}, "source_baseline"),
        ("expected_household", {"53": 0}, "exactly these keys"),
        ("expected_household", {**_ZERO_HOUSEHOLD, "5F": 256}, "expected_household 5F"),
        ("expected_output_sha256", "A" * 64, "hexadecimal"),
        ("ancestry", [], "JSON object"),
        ("ancestry", {"kind": "x"}, "needs direct_case"),
        ("ancestry", {"direct_case": "reverse", "other": "x"}, "only these keys"),
        ("ancestry", {"direct_case": ""}, "nonempty string"),
        ("ancestry", {"direct_case": "absent"}, "opposite-direction"),
        ("ancestry", {"direct_case": "forward"}, "opposite-direction"),
        ("sidecar", {"path": "x.json"}, "exactly these keys"),
        ("sidecar", {"path": "x.json", "sha256": "abc"}, "hexadecimal"),
    ],
)
def test_rejects_invalid_case_fields(
    tmp_path: Path,
    key: str,
    value: object,
    message: str,
) -> None:
    case = _manifest(_cases(tmp_path)[0])
    case[key] = value
    path = tmp_path / "cases.json"
    path.write_text(json.dumps({"version": 1, "cases": [case]}), encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        validation.load_cases(path)


def test_duplicate_case_and_unwritable_report(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    case = _manifest(_cases(tmp_path)[0])
    manifest = tmp_path / "cases.json"
    manifest.write_text(json.dumps({"version": 1, "cases": [case, case]}), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate case ID"):
        validation.load_cases(manifest)
    assert validation.main([str(manifest), "--output", str(tmp_path)]) == 1
    assert "cannot write validation report" in capsys.readouterr().out


@pytest.mark.parametrize("input_kind", ["manifest", "source", "template", "sidecar"])
def test_report_cannot_overwrite_inputs(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    input_kind: str,
) -> None:
    case = replace(_cases(tmp_path)[1], sidecar=_sidecar(tmp_path), ancestry=None)
    assert case.sidecar is not None
    manifest = tmp_path / "cases.json"
    manifest.write_text(json.dumps({"version": 1, "cases": [_manifest(case)]}), encoding="utf-8")
    target = {
        "manifest": manifest,
        "source": case.source.path,
        "template": case.template.path,
        "sidecar": case.sidecar.path,
    }[input_kind]
    before = target.read_bytes()
    assert validation.main([str(manifest), "--output", str(target)]) == 1
    assert target.read_bytes() == before
    assert "must not overwrite" in capsys.readouterr().out


def test_case_failure_returns_nonzero_and_continues_other_cases(tmp_path: Path) -> None:
    forward, reverse = _cases(tmp_path)
    forward = replace(forward, expected_ordinary_counts={"189": 99})
    manifest = tmp_path / "cases.json"
    manifest.write_text(
        json.dumps(
            {
                "version": 1,
                "cases": [
                    _manifest(forward),
                    _manifest(reverse),
                ],
            }
        ), encoding="utf-8"
    )
    report_path = tmp_path / "result.json"
    assert validation.main([str(manifest), "--output", str(report_path)]) == 1
    report = cast(dict[str, object], json.loads(report_path.read_text(encoding="utf-8")))
    results = cast(list[dict[str, object]], report["cases"])
    assert [result["passed"] for result in results] == [False, True]


def test_recorded_expectations_are_compared_with_decoded_output(tmp_path: Path) -> None:
    forward = _cases(tmp_path)[0]
    slot = forward.template.slot
    source = bytearray(forward.source.path.read_bytes())
    source[slot * snes.SLOT_SIZE + snes.CHARACTER_BLOCK_OFFSET + 0x2F] = 6
    template = bytearray(forward.template.path.read_bytes())
    crono = ds.ds_abs(slot, ds.STATUS_BLOCK_OFFSET)
    capsule = ds.ds_abs(slot, ds.CONSUMABLES_OFFSET + ds.INVENTORY_ENTRY_SIZE)
    template[crono + 0x3E] = 5
    template[capsule : capsule + 4] = b"\x11\x40\x01\x00"
    output = bytearray(template)
    output[crono + 0x3E] = 6
    output[capsule : capsule + 4] = bytes(4)
    output[ds.ds_abs(slot, ds.TECH_COUNTS_OFFSET)] = 1
    output[ds.ds_abs(slot, ds.TECH_SINGLE_MASKS_OFFSET)] = 0x80
    output[ds.ds_abs(slot, ds.TECH_DUAL_MASKS_OFFSET)] = 0x9F
    output[crono + ds.CHAR_NEXT_TECH_TP_OFFSET] = 78
    output[crono + ds.STATUS_BLOCK_SIZE + ds.CHAR_TOTAL_TP_OFFSET] = 9
    source_bytes = snes.write_snes_checksums(bytes(source))
    template_bytes = ds.write_ds_slot_checksum(bytes(template), slot)
    output_bytes = ds.write_ds_slot_checksum(bytes(output), slot)
    crono_techs = validation.TechState(
        learned_count=1, single_mask=0x80, total_tp=0, next_tech_tp=78
    )
    marle_techs = validation.TechState(learned_count=0, single_mask=0, total_tp=9, next_tech_tp=0)
    contract = validation.StrengthContract(
        character="Crono",
        source_baseline=6,
        template_baseline=5,
        source_item_quantity=0,
        template_item_quantity=1,
    )
    case = replace(
        forward,
        expected_first_two_characters=(crono_techs, marle_techs),
        expected_dual_group0=0x80,
        strength_contract=contract,
    )

    def field_checks(expected: validation.TransportCase) -> list[bool]:
        result = validation.check_output(
            expected, source_bytes, template_bytes, output_bytes, _empty_plan()
        )
        checks = cast(dict[str, bool], result["checks"])
        return [
            checks[name] for name in ("first_two_characters", "dual_group0", "strength_contract")
        ]

    assert field_checks(case) == [True, True, True]
    wrong = replace(
        case,
        expected_first_two_characters=(crono_techs, {**marle_techs, "next_tech_tp": 1}),
        expected_dual_group0=0xA0,
        strength_contract={**contract, "template_item_quantity": 2},
    )
    assert field_checks(wrong) == [False, False, False]


def test_empty_output_slot_fails_recorded_expectations(tmp_path: Path) -> None:
    reverse = _cases(tmp_path)[1]
    source = reverse.source.path.read_bytes()
    template = reverse.template.path.read_bytes()
    output = snes.write_snes_checksums(bytes(snes.FILE_SIZE))
    result = validation.check_output(reverse, source, template, output, _empty_plan())
    checks = cast(dict[str, bool], result["checks"])
    assert not any(checks[name] for name in ("first_two_characters", "dual_group0"))
    assert result["actual_first_two_characters"] is None
    assert result["actual_dual_group0"] is None


def test_household_expectation_is_compared_with_decoded_output(tmp_path: Path) -> None:
    reverse = _cases(tmp_path)[1]
    source = reverse.source.path.read_bytes()
    template = reverse.template.path.read_bytes()
    output = bytearray(template)
    output[reverse.template.slot * snes.SLOT_SIZE + snes.CAT_FOOD_OFFSET] = 97
    output_bytes = snes.write_snes_checksums(bytes(output))
    result = validation.check_output(reverse, source, template, output_bytes, _empty_plan())
    assert cast(dict[str, bool], result["checks"])["household"] is False
    assert result["actual_household"] == {**_ZERO_HOUSEHOLD, "5F": 97}


def test_output_hash_expectation_is_byte_exact(tmp_path: Path) -> None:
    reverse = _cases(tmp_path)[1]
    source = reverse.source.path.read_bytes()
    template = reverse.template.path.read_bytes()
    digest = hashlib.sha256(template).hexdigest()

    def passed(expected: str) -> bool:
        case = replace(reverse, expected_output_sha256=expected)
        result = validation.check_output(case, source, template, template, _empty_plan())
        return cast(dict[str, bool], result["checks"])["output_sha256"]

    assert passed(digest)
    assert not passed("0" * 64)


def test_declared_sidecar_is_bound_and_applied(tmp_path: Path) -> None:
    reverse = _cases(tmp_path)[1]
    case = replace(reverse, sidecar=_sidecar(tmp_path), ancestry=None)
    manifest = tmp_path / "cases.json"
    manifest.write_text(json.dumps({"version": 1, "cases": [_manifest(case)]}), encoding="utf-8")
    assert validation.load_cases(manifest) == (case,)
    result = validation.run_case(case)
    assert result["passed"] is True
    assert result["sidecar"] == {
        "binding": "applied",
        "restorations": {"canonical.resources.gold": "restored"},
    }
    assert cast(dict[str, object], result["inputs"])["sidecar"] == {
        "path": str(tmp_path / "test.sav.saveconv.sidecar.json"),
        "sha256": cast(validation.SidecarFixture, case.sidecar).sha256,
    }
    assert result["output_sha256"] != validation.run_case(reverse)["output_sha256"]


@pytest.mark.parametrize(
    "failure, message",
    [("hash", "SHA-256 mismatch"), ("unbound", "cannot be used: sidecar describes exported slot")],
)
def test_declared_sidecar_failures_fail_the_case(
    tmp_path: Path, failure: str, message: str
) -> None:
    sidecar = _sidecar(tmp_path, exported_slot=0 if failure == "unbound" else 1)
    if failure == "hash":
        sidecar = replace(sidecar, sha256="0" * 64)
    result = validation.run_case(replace(_cases(tmp_path)[1], sidecar=sidecar))
    assert result["passed"] is False
    assert message in str(result["error"])
    assert "sidecar" not in result
