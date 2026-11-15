"""Completion proof, narrow file ownership, and opt-in conversion behavior."""

from __future__ import annotations

import json
import os
from dataclasses import replace
from functools import partial
from pathlib import Path
from typing import cast

import pytest

from games.chrono_trigger.planners.story_saves import save
from saveconv.cli import main
from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite, PlanMeta
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters import ds, ds_settings, snes
from saveconv.games.chrono_trigger.adapters.ds_dsv import DsDsvAdapter
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirection,
    get_write_target_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesToDsDirection,
    get_target_profile,
)
from saveconv.games.chrono_trigger.planners.title_unlock import (
    SNES_TITLE_GATE,
    apply_title_unlock,
    completion_proofs,
    file_owned_offsets,
)
from saveconv.games.chrono_trigger.story_state import StoryFormat
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter, DsSlotWriterError
from saveconv.games.chrono_trigger.writers.snes_slot_writer import (
    SnesSlotWriter,
    SnesSlotWriterError,
)

FORMATS: tuple[StoryFormat, ...] = ("snes-raw", "ds-raw")
_LOCAL = Path(
    os.environ.get("SAVECONV_LOCAL_DATA", Path(__file__).resolve().parents[3] / "local-data")
)
_M13 = _LOCAL / "runtime-probe/t3-story-20261017/m13"


def fixture(fmt: StoryFormat, events: dict[int, int] | None = None, gate: int = 0) -> bytes:
    raw = bytearray(save(fmt, 0, events).raw)
    if fmt == "snes-raw":
        raw[SNES_TITLE_GATE] = gate
        return bytes(raw)
    base = ds.SETTINGS_RECORD_OFFSET
    raw[base : base + ds.SETTINGS_RECORD_SIZE] = bytes(ds.SETTINGS_RECORD_SIZE)
    raw[base + 4 : base + 0x24] = ds_settings.SETTINGS_MARKER
    raw[base + 0x24 : base + 0x28] = ds.SETTINGS_RECORD_SIZE.to_bytes(4, "little")
    raw[base + 0x28 : base + 0x2A] = (11).to_bytes(2, "little")
    raw[ds_settings.TITLE_GATE_OFFSET] = gate
    return ds_settings.write_settings_checksum(bytes(raw))


def slot(raw: bytes, fmt: StoryFormat, index: int = 0) -> bytes:
    return (ds.extract_slots(raw) if fmt == "ds-raw" else snes.extract_slots(raw))[index].data


def title_plan(fmt: StoryFormat, *, gate: int = 0) -> tuple[bytes, ConversionPlan]:
    target = fixture(fmt, gate=gate)
    source_fmt: StoryFormat = "ds-raw" if fmt == "snes-raw" else "snes-raw"
    source = fixture(source_fmt, {0x1CF: 0x10})
    plan = apply_title_unlock(
        ConversionPlan(PlanMeta("chrono-trigger", source_fmt, fmt, "test", 0, 0)),
        source=source,
        source_slot=slot(source, source_fmt),
        target=target,
        source_format=source_fmt,
        enabled=True,
    )
    return target, plan


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("proof", ["gate", "latch", "none"])
def test_each_shared_completion_proof_and_none(fmt: StoryFormat, proof: str) -> None:
    source = fixture(fmt, {0x1CF: 0x10} if proof == "latch" else {}, 7 if proof == "gate" else 0)
    proofs = completion_proofs(source, slot(source, fmt), fmt)
    assert len(proofs) == (0 if proof == "none" else 1)
    if proofs:
        assert ("file title gate" if proof == "gate" else "0x1CF") in proofs[0]


@pytest.mark.parametrize("bits,proves", [(0x45, True), (0x4F, True), (0x44, False), (0x05, False)])
def test_ds_cycle_requires_all_clear_bits(bits: int, proves: bool) -> None:
    source = fixture("ds-raw", {0x1FB: bits})
    assert bool(completion_proofs(source, slot(source, "ds-raw"), "ds-raw")) is proves


@pytest.mark.parametrize("mutation", ["type", "length", "version", "checksum", "truncated"])
def test_invalid_ds_settings_never_prove_completion(mutation: str) -> None:
    source = bytearray(fixture("ds-raw", gate=1))
    offset = {"type": 4, "length": 0x24, "version": 0x28, "checksum": 0, "truncated": 0}
    source[ds.SETTINGS_RECORD_OFFSET + offset[mutation]] ^= 1
    source_slot = slot(bytes(source), "ds-raw")
    if mutation == "truncated":
        source = source[:-1]
    assert completion_proofs(bytes(source), source_slot, "ds-raw") == ()


@pytest.mark.parametrize("fmt", FORMATS)
def test_file_writer_changes_only_gate_and_required_checksum(fmt: StoryFormat) -> None:
    target, plan = title_plan(fmt)
    writer = DsSlotWriter() if fmt == "ds-raw" else SnesSlotWriter()
    output = writer.apply_plan(target, plan)
    changed = {i for i, (a, b) in enumerate(zip(target, output, strict=True)) if a != b}
    expected_gate = ds_settings.TITLE_GATE_OFFSET if fmt == "ds-raw" else SNES_TITLE_GATE
    assert output[expected_gate] == (1 if fmt == "ds-raw" else 0xFF)
    assert changed <= file_owned_offsets(plan)
    assert expected_gate in changed
    assert all(slot(target, fmt, i) == slot(output, fmt, i) for i in range(3))
    if fmt == "ds-raw":
        assert ds_settings.title_unlocked(output)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    "mutation", ["owner", "offset", "length", "encoding", "field", "planner", "bool", "value"]
)
def test_file_writer_refuses_unowned_or_non_whitelisted_write(
    fmt: StoryFormat, mutation: str
) -> None:
    target, plan = title_plan(fmt)
    write = plan.writes[0]
    changes: dict[str, object] = {
        "offset": {"offset": write.offset + 1},
        "length": {"length": 2},
        "encoding": {"encoding": "u16le"},
        "field": {"field": "other"},
        "planner": {"planner": "other"},
        "bool": {"value_preview": True},
        "value": {"value_preview": 0},
    }
    if mutation == "owner":
        plan = replace(plan, owned_field_groups=())
    else:
        plan = replace(plan, writes=(replace(write, **cast(dict[str, object], changes[mutation])),))
    writer = DsSlotWriter() if fmt == "ds-raw" else SnesSlotWriter()
    with pytest.raises((DsSlotWriterError, SnesSlotWriterError), match="unsupported file write"):
        writer.apply_plan(target, plan)


@pytest.mark.parametrize("fmt", FORMATS)
def test_file_write_overlap_and_mixed_address_spaces(fmt: StoryFormat) -> None:
    target, plan = title_plan(fmt)
    writer = DsSlotWriter() if fmt == "ds-raw" else SnesSlotWriter()
    with pytest.raises((DsSlotWriterError, SnesSlotWriterError), match="overlapping"):
        writer.apply_plan(target, replace(plan, writes=plan.writes * 2))
    # A slot write in a different address space cannot conflict with a file write.
    mixed = replace(
        plan, writes=(*plan.writes, PatchWrite("slot", "test", 0x200, 1, "u8", "test", 0))
    )
    output = writer.apply_plan(target, mixed)
    assert file_owned_offsets(mixed) == file_owned_offsets(plan)
    assert output != target
    with pytest.raises(ValueError, match="unsupported file write"):
        file_owned_offsets(replace(plan, owned_field_groups=()))
    with pytest.raises(ValueError, match="unsupported file write"):
        file_owned_offsets(replace(plan, writes=(replace(plan.writes[0], offset=1),)))
    with pytest.raises(ValueError, match="unsupported file write"):
        file_owned_offsets(replace(plan, writes=(replace(plan.writes[0], length=2),)))


def test_ds_writer_rechecks_settings_before_file_write() -> None:
    target, plan = title_plan("ds-raw")
    raw = bytearray(target)
    raw[ds.SETTINGS_RECORD_OFFSET + 0x28] = 10
    with pytest.raises(ds.DsAdapterError, match="version"):
        DsSlotWriter().apply_plan(bytes(raw), plan)


@pytest.mark.parametrize("fmt", FORMATS)
def test_already_unlocked_keeps_nonzero_gate_and_flag_off_returns_same_plan(
    fmt: StoryFormat,
) -> None:
    target, plan = title_plan(fmt, gate=7)
    assert plan.writes == ()
    assert "already unlocked" in plan.issues[-1].message
    assert (
        apply_title_unlock(
            plan,
            source=b"",
            source_slot=b"",
            target=b"",
            source_format=fmt,
            enabled=False,
        )
        is plan
    )
    writer = DsSlotWriter() if fmt == "ds-raw" else SnesSlotWriter()
    assert writer.apply_plan(target, plan) == target


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("mode", ["proof", "no-proof", "already", "off", "dry-run"])
def test_cli_unlock_paths(
    fmt: StoryFormat, mode: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target_fmt: StoryFormat = "ds-raw" if fmt == "snes-raw" else "snes-raw"
    source = fixture(fmt, {0x1CF: 0x10} if mode != "no-proof" else {})
    target = fixture(target_fmt, gate=7 if mode == "already" else 0)
    src, dst, out, report = (
        tmp_path / name for name in ("source", "template", "output", "report.json")
    )
    src.write_bytes(source)
    dst.write_bytes(target)
    command, src_arg, dst_arg, src_slot, dst_slot = (
        ("snes-to-ds", "--snes", "--ds-template", "--snes-slot", "--ds-slot")
        if fmt == "snes-raw"
        else ("ds-to-snes", "--ds", "--snes-template", "--ds-slot", "--snes-slot")
    )
    args = [
        command,
        src_arg,
        str(src),
        dst_arg,
        str(dst),
        src_slot,
        "1",
        dst_slot,
        "1",
        "--out",
        str(out),
        "--json-report",
        str(report),
        "--sidecar",
        "off",
    ]
    if mode != "off":
        args.append("--unlock-new-game-plus")
    if mode == "dry-run":
        args.append("--dry-run")
    assert main(args) == 0
    captured = capsys.readouterr()
    payload = cast(dict[str, object], json.loads(report.read_text(encoding="utf-8")))
    _check_cli_result(mode, target_fmt, out, payload, captured.out, captured.err)


def _check_cli_result(
    mode: str,
    target_fmt: StoryFormat,
    out: Path,
    payload: dict[str, object],
    stdout: str,
    stderr: str,
) -> None:
    if mode == "dry-run":
        assert not out.exists()
        assert "Preview:" in stderr and not stdout
        assert "file_writes" in payload
        return
    if mode == "no-proof":
        assert "no completed game" in stderr
        assert "no completed game" in str(payload["warnings"])
    gate = ds_settings.TITLE_GATE_OFFSET if target_fmt == "ds-raw" else SNES_TITLE_GATE
    expected = {
        "already": 7,
        "off": 0,
        "no-proof": 0,
        "proof": 1 if target_fmt == "ds-raw" else 0xFF,
    }
    assert out.read_bytes()[gate] == expected[mode]
    messages = {
        "already": "already unlocked",
        "proof": "0x1CF",
        "off": "Moved:",
        "no-proof": "Moved:",
    }
    assert messages[mode] in stderr
    assert ("file_writes" in payload) is (mode == "proof")


@pytest.mark.parametrize("offset,match", [(0x24, "length"), (0x28, "version")])
def test_cli_rejects_bad_destination_settings_without_output(
    offset: int, match: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src, dst, out = (tmp_path / name for name in ("source", "template", "output"))
    src.write_bytes(fixture("snes-raw", gate=0xFF))
    target = bytearray(fixture("ds-raw"))
    target[ds.SETTINGS_RECORD_OFFSET + offset] ^= 1
    dst.write_bytes(target)
    assert (
        main(
            [
                "snes-to-ds",
                "--snes",
                str(src),
                "--snes-slot",
                "1",
                "--ds-template",
                str(dst),
                "--ds-slot",
                "1",
                "--out",
                str(out),
                "--unlock-new-game-plus",
            ]
        )
        == 2
    )
    assert match in capsys.readouterr().err
    assert not out.exists()


def test_wrapped_template_preserves_wrapper_and_default_output_is_identical() -> None:
    source = fixture("snes-raw", gate=0xFF)
    target = fixture("ds-raw")
    wrapper = DsDsvAdapter()
    wrapped = wrapper.wrap(target)
    direction = SnesToDsDirection()
    run = partial(
        direction.execute_conversion,
        source_bytes=source,
        source_slot=0,
        target_bytes=wrapped,
        target_slot=0,
        profile=get_target_profile(),
        policy=compatible_policy(),
    )
    baseline = run()
    off = run(unlock_new_game_plus=False)
    on = run(unlock_new_game_plus=True)
    assert baseline.output_bytes == off.output_bytes
    assert on.output_bytes is not None and baseline.output_bytes is not None
    parsed, before = wrapper.parse(on.output_bytes), wrapper.parse(baseline.output_bytes)
    assert parsed.footer == before.footer
    assert parsed.raw_bytes[ds_settings.TITLE_GATE_OFFSET] == 1
    assert ds_settings.title_unlocked(parsed.raw_bytes)


def _native(relative: str) -> bytes:
    path = _M13 / relative
    if not path.is_file():
        pytest.skip(f"private evidence absent: {path}")
    return path.read_bytes()


def test_native_ds_finished_record_reproduced_by_unlocking_locked_copy() -> None:
    native = _native("c1-ds2/frozen/clear-data.sav")
    target = bytearray(native)
    target[ds_settings.TITLE_GATE_OFFSET] = 0
    _, plan = title_plan("ds-raw")
    output = DsSlotWriter().apply_plan(bytes(target), plan)
    assert output == native


def test_native_snes_completion_changes_only_gate_without_any_checksum() -> None:
    before = _native("c2-snes8/frozen/pre-lavos-equipped.srm")
    after = _native("c2-snes9-ngplus/input.save")
    _, plan = title_plan("snes-raw")
    assert SnesSlotWriter().apply_plan(before, plan) == after


@pytest.mark.parametrize("fmt", FORMATS)
def test_native_conversion_default_has_identical_bytes_when_flag_explicitly_off(
    fmt: StoryFormat,
) -> None:
    if fmt == "snes-raw":
        source, target = _native("c2-snes9-ngplus/input.save"), _native("inputs/ds-template.sav")
        direction, profile = SnesToDsDirection(), get_target_profile()
    else:
        source, target = _native("c1-ds2/frozen/clear-data.sav"), _native("c2-snes8/input.save")
        direction, profile = DsToSnesDirection(), get_write_target_profile()
    baseline = direction.execute_conversion(
        source_bytes=source,
        source_slot=0,
        target_bytes=target,
        target_slot=0,
        profile=profile,
        policy=compatible_policy(),
    )
    off = direction.execute_conversion(
        source_bytes=source,
        source_slot=0,
        target_bytes=target,
        target_slot=0,
        profile=profile,
        policy=compatible_policy(),
        unlock_new_game_plus=False,
    )
    assert baseline == off


@pytest.mark.parametrize("fmt", FORMATS)
def test_writer_keeps_existing_nonzero_gate_even_for_a_stale_unlock_plan(fmt: StoryFormat) -> None:
    _, plan = title_plan(fmt)
    target = fixture(fmt, gate=7)
    writer = DsSlotWriter() if fmt == "ds-raw" else SnesSlotWriter()
    assert writer.apply_plan(target, plan) == target


@pytest.mark.parametrize("fmt", FORMATS)
def test_output_invariants_allow_declared_file_bytes_and_catch_other_bytes(
    fmt: StoryFormat,
    tmp_path: Path,
) -> None:
    from saveconv.games.chrono_trigger.transport_validation import (
        Fixture,
        TransportCase,
        check_output,
    )

    target, plan = title_plan(fmt)
    writer = DsSlotWriter() if fmt == "ds-raw" else SnesSlotWriter()
    output = writer.apply_plan(target, plan)
    fixture_ref = Fixture(tmp_path / "unused", "0" * 64, 0)
    case = TransportCase(
        "title",
        "snes-to-ds" if fmt == "ds-raw" else "ds-to-snes",
        fixture_ref,
        fixture_ref,
        "test",
        {},
    )
    assert check_output(case, target, target, output, plan)["passed"] is True
    damaged = bytearray(output)
    damaged[0x1FE3 if fmt == "snes-raw" else 0x785A] ^= 1
    checks = check_output(case, target, target, bytes(damaged), plan)
    assert checks["passed"] is False
    assert checks["undeclared_changed_offsets"] == [0x1FE3 if fmt == "snes-raw" else 0x785A]


@pytest.mark.parametrize("proof", [True, False])
def test_auto_cli_propagates_opt_in_to_real_conversion(
    proof: bool,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from saveconv.games.chrono_trigger.template_compatibility import TemplateCandidate

    src, dst, out = (tmp_path / name for name in ("source", "template", "output"))
    src.write_bytes(fixture("snes-raw", gate=0xFF if proof else 0))
    dst.write_bytes(fixture("ds-raw"))
    candidate = TemplateCandidate(
        template_id="early",
        fixture_id="test",
        family_id="test",
        spawn_profile_id="early_present_anchor",
        path=str(dst),
        slot_number=1,
        band_id="early_present",
        active_party=("Hero",),
        support_level="trusted",
        selection_role="primary",
        map_id=0x1F1,
        position={"x": 35, "y": 26},
        notes=(),
    )

    def candidates(**_: object) -> tuple[TemplateCandidate, ...]:
        return (candidate,)

    monkeypatch.setattr(
        "saveconv.games.chrono_trigger.template_compatibility.catalog_template_candidates",
        candidates,
    )
    assert (
        main(
            [
                "auto-snes-to-ds",
                "--snes",
                str(src),
                "--snes-slot",
                "1",
                "--out",
                str(out),
                "--allow-untrusted-template",
                "--unlock-new-game-plus",
                "--sidecar",
                "off",
            ]
        )
        == 0
    )
    if proof:
        assert ds_settings.title_unlocked(out.read_bytes())
    else:
        assert not ds_settings.title_unlocked(out.read_bytes())
        assert "no completed game" in capsys.readouterr().err


def test_no_proof_still_converts_without_the_unlock(tmp_path: Path) -> None:
    """An unproven request is a skipped option, not a refusal: the save is written."""

    src, dst, out = (tmp_path / name for name in ("source", "template", "output"))
    src.write_bytes(fixture("snes-raw"))
    dst.write_bytes(fixture("ds-raw"))
    out.write_bytes(b"existing output")
    sidecar = tmp_path / "output.saveconv.sidecar.json"
    sidecar.write_bytes(b"existing sidecar")
    assert (
        main(
            [
                "snes-to-ds",
                "--force",
                "--snes",
                str(src),
                "--snes-slot",
                "1",
                "--ds-template",
                str(dst),
                "--ds-slot",
                "1",
                "--out",
                str(out),
                "--unlock-new-game-plus",
            ]
        )
        == 0
    )
    written = out.read_bytes()
    assert written != b"existing output"
    assert not ds_settings.title_unlocked(written)


def test_only_selected_slot_events_supply_completion_proof() -> None:
    source = fixture("ds-raw", {0x1CF: 0x10, 0x1FB: 0x45})
    unproven_slot = slot(fixture("ds-raw"), "ds-raw")
    assert completion_proofs(source, unproven_slot, "ds-raw") == ()
    damaged = bytearray(source)
    damaged[ds.SETTINGS_RECORD_OFFSET] ^= 1
    proofs = completion_proofs(bytes(damaged), slot(bytes(damaged), "ds-raw"), "ds-raw")
    assert len(proofs) == 2
    assert all("file title gate" not in proof for proof in proofs)


@pytest.mark.parametrize("fmt", FORMATS)
def test_file_write_plan_and_report_validate_against_schemas(fmt: StoryFormat) -> None:
    import jsonschema

    from saveconv.core.plans.report import build_conversion_report

    _, plan = title_plan(fmt)
    schema_root = Path(__file__).resolve().parents[3] / "schemas"
    report = build_conversion_report(plan).to_dict()
    for name, payload in (("conversion-plan", plan.to_dict()), ("conversion-report", report)):
        schema = (schema_root / f"{name}.schema.json").read_text(encoding="utf-8")
        jsonschema.validate(payload, json.loads(schema))
