"""Corrupted saves either refuse cleanly or convert into valid, slot-local output.

Every input starts as a checksum-valid synthetic save and is then damaged: scattered byte
edits, filled runs, stray edits anywhere in the file, optional checksum resealing (so the
damage reaches the decoders instead of stopping at the checksum check) and resizing.
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
from collections.abc import Callable
from contextlib import redirect_stdout
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import pytest
from hypothesis import event, given
from hypothesis import strategies as st
from jsonschema import Draft202012Validator
from jsonschema.protocols import Validator

from games.chrono_trigger.planners.story_saves import save, slot_base
from saveconv.cli import main
from saveconv.core.errors import SaveconvError
from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.adapters.ds_dsv import (
    DSV_FOOTER_SIZE,
    DsDsvAdapter,
    build_dsv_footer_bytes,
    classify_dsv_candidate,
    wrap_dsv,
)
from saveconv.games.chrono_trigger.directions import ds_to_snes, snes_to_ds

Format = Literal["ds-raw", "snes-raw"]

_PLAN_SCHEMA = Path(__file__).resolve().parents[1] / "schemas" / "conversion-plan.schema.json"
_PLAN_VALIDATOR: Validator = Draft202012Validator(
    json.loads(_PLAN_SCHEMA.read_text(encoding="utf-8"))
)
_FORWARD_PROFILES = snes_to_ds.available_target_profiles()
_REVERSE_PROFILES = tuple(
    profile
    for profile in ds_to_snes.available_target_profiles()
    if profile.profile_id != "chrono_trigger.snes.report_v1"
)


def _slot_size(fmt: Format) -> int:
    return ds.SLOT_SIZE if fmt == "ds-raw" else snes.SLOT_SIZE


def _reseal(raw: bytes, fmt: Format) -> bytes:
    if fmt == "snes-raw":
        return snes.write_snes_checksums(raw)
    for index in range(3):
        raw = ds.write_ds_slot_checksum(raw, index)
    return raw


def _three_live_slots(fmt: Format) -> bytes:
    """A save whose three slots all hold distinct, convertible world saves."""

    raw = bytearray(save(fmt, 0).raw)
    size = _slot_size(fmt)
    for slot, variant in ((1, save(fmt, 1, tonics=3, key_count=2)), (2, save(fmt, 2, joined=0xF8))):
        start = slot_base(fmt, slot)
        raw[start : start + size] = variant.raw[start : start + size]
    return _reseal(bytes(raw), fmt)


_BASE: dict[Format, bytes] = {fmt: _three_live_slots(fmt) for fmt in ("ds-raw", "snes-raw")}


@dataclass(frozen=True, slots=True)
class Damage:
    """One reproducible corruption of a save, centred on its selected slot."""

    edits: tuple[tuple[int, int], ...]
    fills: tuple[tuple[int, int, int], ...]
    stray: tuple[tuple[int, int], ...]
    reseal: bool
    resize: int

    def apply(self, raw: bytes, fmt: Format, slot: int) -> bytes:
        data = bytearray(raw)
        base = slot_base(fmt, slot)
        size = _slot_size(fmt)
        for offset, value in self.edits:
            data[base + offset] = value
        for offset, length, value in self.fills:
            end = min(offset + length, size)
            data[base + offset : base + end] = bytes([value]) * (end - offset)
        for offset, value in self.stray:
            data[offset % len(data)] = value
        damaged = _reseal(bytes(data), fmt) if self.reseal else bytes(data)
        if self.resize < 0:
            return damaged[: self.resize]
        return damaged + bytes(self.resize)


def _damage(fmt: Format) -> st.SearchStrategy[Damage]:
    """Damage weighted towards resealed, full-size saves so most of it reaches the decoders."""

    size = _slot_size(fmt)
    byte = st.integers(0, 0xFF)
    return st.builds(
        Damage,
        edits=st.lists(st.tuples(st.integers(0, size - 1), byte), max_size=12).map(tuple),
        fills=st.lists(
            st.tuples(st.integers(0, size - 1), st.integers(1, 0x200), byte), max_size=3
        ).map(tuple),
        stray=st.lists(st.tuples(st.integers(0, 0xFFFF), byte), max_size=2).map(tuple),
        reseal=st.sampled_from((True, True, True, False)),
        resize=st.sampled_from((0,) * 12 + (-1, 1, -size, size)),
    )


_INTACT = Damage(edits=(), fills=(), stray=(), reseal=False, resize=0)


def _maybe_damage(fmt: Format) -> st.SearchStrategy[Damage]:
    return st.one_of(st.just(_INTACT), _damage(fmt), _damage(fmt))


_SLOTS = st.integers(0, 2)


def _attempt[T](convert: Callable[[], T]) -> T | None:
    """Run one conversion; a SaveconvError is the clean refusal the property allows."""

    try:
        result = convert()
    except SaveconvError as exc:
        event(f"refused: {type(exc).__name__}")
        return None
    event("planned")
    return result


def _check_plan(plan: ConversionPlan) -> None:
    _PLAN_VALIDATOR.validate(json.loads(json.dumps(plan.to_dict())))


def _ds_payload(wrapped_or_raw: bytes) -> bytes:
    if classify_dsv_candidate(wrapped_or_raw) == "valid_dsv":
        return DsDsvAdapter().unwrap(wrapped_or_raw)
    return wrapped_or_raw


def _check_ds_output(template: bytes, output: bytes, slot: int) -> None:
    before, after = _ds_payload(template), _ds_payload(output)
    assert len(after) == len(before)
    start = slot_base("ds-raw", slot)
    end = start + ds.SLOT_SIZE
    assert after[:start] == before[:start]
    assert after[end:] == before[end:]
    reparsed = ds.DsSaveAdapter().parse(after)
    assert reparsed.checksum_status.expected[slot] == reparsed.checksum_status.actual[slot]


def _check_snes_output(template: bytes, output: bytes, slot: int) -> None:
    assert len(output) == len(template) == snes.FILE_SIZE
    owned = set(range(slot * snes.SLOT_SIZE, (slot + 1) * snes.SLOT_SIZE))
    owned.update(range(snes.CHECKSUM_BASE + 2 * slot, snes.CHECKSUM_BASE + 2 * slot + 2))
    assert all(
        before == after
        for index, (before, after) in enumerate(zip(template, output, strict=True))
        if index not in owned
    )
    reparsed = snes.SnesSaveAdapter().parse(output)
    assert reparsed.checksum_status.expected[slot] == reparsed.checksum_status.actual[slot]


@given(
    source_damage=_maybe_damage("snes-raw"),
    template_damage=_maybe_damage("ds-raw"),
    source_slot=_SLOTS,
    target_slot=_SLOTS,
    profile=st.sampled_from(_FORWARD_PROFILES),
    wrap=st.booleans(),
    footer_edits=st.lists(st.tuples(st.integers(1, DSV_FOOTER_SIZE), st.integers(0, 0xFF))),
    dry_run=st.booleans(),
)
def test_forward_conversion_refuses_or_patches_only_the_target_slot(
    source_damage: Damage,
    template_damage: Damage,
    source_slot: int,
    target_slot: int,
    profile: CapabilityProfile,
    wrap: bool,
    footer_edits: list[tuple[int, int]],
    dry_run: bool,
) -> None:
    source = source_damage.apply(_BASE["snes-raw"], "snes-raw", source_slot)
    template = template_damage.apply(_BASE["ds-raw"], "ds-raw", target_slot)
    if wrap:
        wrapped = bytearray(wrap_dsv(template))
        for distance, value in footer_edits:
            wrapped[-distance] = value
        template = bytes(wrapped)
    execution = _attempt(
        lambda: snes_to_ds.SnesToDsDirection().execute_conversion(
            source_bytes=source,
            source_slot=source_slot,
            target_bytes=template,
            target_slot=target_slot,
            profile=profile,
            policy=compatible_policy(),
            dry_run=dry_run,
        )
    )
    if execution is None:
        return
    _check_plan(execution.plan)
    if dry_run:
        assert execution.output_bytes is None
        return
    assert execution.output_bytes is not None
    _check_ds_output(template, execution.output_bytes, target_slot)


@given(
    source_damage=_maybe_damage("ds-raw"),
    template_damage=_maybe_damage("snes-raw"),
    source_slot=_SLOTS,
    target_slot=_SLOTS,
    profile=st.sampled_from(_REVERSE_PROFILES),
    dry_run=st.booleans(),
)
def test_reverse_conversion_refuses_or_patches_only_the_target_slot(
    source_damage: Damage,
    template_damage: Damage,
    source_slot: int,
    target_slot: int,
    profile: CapabilityProfile,
    dry_run: bool,
) -> None:
    source = source_damage.apply(_BASE["ds-raw"], "ds-raw", source_slot)
    template = template_damage.apply(_BASE["snes-raw"], "snes-raw", target_slot)
    execution = _attempt(
        lambda: ds_to_snes.DsToSnesDirection().execute_conversion(
            source_bytes=source,
            source_slot=source_slot,
            target_bytes=template,
            target_slot=target_slot,
            profile=profile,
            policy=compatible_policy(),
            dry_run=dry_run,
        )
    )
    if execution is None:
        return
    _check_plan(execution.plan)
    if dry_run:
        assert execution.output_bytes is None
        return
    assert execution.output_bytes is not None
    _check_snes_output(template, execution.output_bytes, target_slot)


def _assert_clean_refusal(err: str) -> None:
    assert err.startswith("error: ")
    assert err.count("\n") == 1
    assert "Traceback" not in err


@pytest.mark.parametrize(
    ("command", "fmt"), [("inspect-ds-raw", "ds-raw"), ("inspect-snes-raw", "snes-raw")]
)
@given(data=st.data())
def test_inspect_reports_or_refuses_damaged_saves(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    command: str,
    fmt: Format,
    data: st.DataObject,
) -> None:
    damage = data.draw(_damage(fmt))
    path = tmp_path / "damaged.bin"
    path.write_bytes(damage.apply(_BASE[fmt], fmt, data.draw(_SLOTS)))

    status = main([command, str(path)])

    out, err = capsys.readouterr()
    if status == 0:
        assert isinstance(json.loads(out)["slots"], list)
    else:
        assert status == 2
        _assert_clean_refusal(err)


def _cli_conversion(direction: str, source: Path, template: Path, output: Path) -> list[str]:
    if direction == "snes-to-ds":
        return [
            "snes-to-ds",
            "--snes",
            str(source),
            "--snes-slot",
            "1",
            "--ds-template",
            str(template),
            "--ds-slot",
            "3",
            "--out",
            str(output),
        ]
    return [
        "ds-to-snes",
        "--ds",
        str(source),
        "--ds-slot",
        "1",
        "--snes-template",
        str(template),
        "--snes-slot",
        "3",
        "--out",
        str(output),
    ]


def _cli_inputs(direction: str) -> tuple[bytes, bytes]:
    if direction == "snes-to-ds":
        return _BASE["snes-raw"], _BASE["ds-raw"]
    return _BASE["ds-raw"], _BASE["snes-raw"]


def _sized(payload: bytes, size: int) -> bytes:
    return payload[:size] + bytes(max(0, size - len(payload)))


@pytest.mark.parametrize("direction", ["snes-to-ds", "ds-to-snes"])
@given(data=st.data())
def test_cli_refuses_truncated_or_oversized_inputs_without_a_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], direction: str, data: st.DataObject
) -> None:
    source_bytes, template_bytes = _cli_inputs(direction)
    work = Path(tempfile.mkdtemp(dir=tmp_path))
    source, template, output = work / "source", work / "template", work / "out"
    resized = data.draw(st.sampled_from(("source", "template")))
    original = source_bytes if resized == "source" else template_bytes
    size = data.draw(
        st.one_of(st.integers(0, len(original) - 1), st.integers(len(original) + 1, 0x10000))
    )
    source.write_bytes(_sized(source_bytes, size) if resized == "source" else source_bytes)
    template.write_bytes(_sized(template_bytes, size) if resized == "template" else template_bytes)

    status = main(_cli_conversion(direction, source, template, output))

    _, err = capsys.readouterr()
    if status == 0:
        # Only DS saves may carry trailing bytes; a template's are preserved, never trimmed.
        assert size > len(original)
        assert (direction, resized) in {("snes-to-ds", "template"), ("ds-to-snes", "source")}
        check = _check_ds_output if direction == "snes-to-ds" else _check_snes_output
        check(template.read_bytes(), output.read_bytes(), 2)
        return
    assert status == 2
    _assert_clean_refusal(err)
    assert sorted(path.name for path in work.iterdir()) == ["source", "template"]


def _footer(*, written: int, padded: int) -> bytes:
    return build_dsv_footer_bytes(
        actually_written_size=written,
        padded_size=padded,
        save_type=0,
        address_size=0,
        save_size=0,
        version_number=0,
    )


_TEMPLATE = _BASE["ds-raw"]
_MALFORMED_DSV_TEMPLATES = {
    "footer only": _footer(written=1, padded=1),
    "zero padded size": _TEMPLATE + _footer(written=len(_TEMPLATE), padded=0),
    "padded size past the footer": _TEMPLATE
    + _footer(written=len(_TEMPLATE), padded=len(_TEMPLATE) + 1),
    "payload shorter than a DS save": _TEMPLATE + _footer(written=0x100, padded=0x100),
    "cookie ending a short save": _TEMPLATE[:-DSV_FOOTER_SIZE] + b"|-DESMUME SAVE-|",
    "wrapper around a truncated save": wrap_dsv(_TEMPLATE[: ds.MIN_FILE_SIZE // 2]),
}


@pytest.mark.parametrize("hint", [[], ["--template-dsv"], ["--template-raw"]])
@pytest.mark.parametrize("case", sorted(_MALFORMED_DSV_TEMPLATES))
def test_cli_refuses_malformed_dsv_templates_without_a_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], case: str, hint: list[str]
) -> None:
    source, template, output = tmp_path / "source.srm", tmp_path / "t.dsv", tmp_path / "out.dsv"
    source.write_bytes(_BASE["snes-raw"])
    template.write_bytes(_MALFORMED_DSV_TEMPLATES[case])

    status = main([*_cli_conversion("snes-to-ds", source, template, output), *hint])

    if status == 0:
        # Forced raw, a complete save followed by a broken footer is a save with trailing
        # bytes; the footer travels through untouched.
        assert hint == ["--template-raw"]
        _check_ds_output(template.read_bytes(), output.read_bytes(), 2)
        return
    assert status == 2
    _assert_clean_refusal(capsys.readouterr().err)
    assert not output.exists()


_FULL_WIDTH_NAME = "\uff26\uff52\uff4f\uff47"


def _full_width_ds_save() -> bytes:
    raw = bytearray(_BASE["ds-raw"])
    start = slot_base("ds-raw", 0) + ds.NAME_OFFSET
    name = _FULL_WIDTH_NAME.encode("shift_jis")
    raw[start : start + ds.NAME_TEXT_LENGTH] = name.ljust(ds.NAME_TEXT_LENGTH, b"\x00")
    return _reseal(bytes(raw), "ds-raw")


def test_inspect_emits_utf8_json_through_a_legacy_code_page_stdout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Windows encodes redirected stdout with the ANSI code page unless told otherwise.
    path = tmp_path / "full-width.sav"
    path.write_bytes(_full_width_ds_save())
    buffer = io.BytesIO()
    stdout = io.TextIOWrapper(buffer, encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", stdout)

    assert main(["inspect-ds-raw", str(path)]) == 0

    stdout.flush()
    report = json.loads(buffer.getvalue().decode("utf-8"))
    assert report["slots"][0]["character_names"]["Crono"] == _FULL_WIDTH_NAME


def test_inspect_prints_into_a_redirected_text_stream(tmp_path: Path) -> None:
    path = tmp_path / "full-width.sav"
    path.write_bytes(_full_width_ds_save())
    stream = io.StringIO()

    with redirect_stdout(stream):
        assert main(["inspect-ds-raw", str(path)]) == 0

    assert json.loads(stream.getvalue())["slots"][0]["slot_number"] == 1


@pytest.mark.parametrize("flag", ["--decisions-file", "--sidecar-in"])
@pytest.mark.parametrize("payload", [b'{"game": "\xff"}', b"[" * 100_000], ids=["latin1", "deep"])
def test_cli_refuses_unreadable_json_inputs_without_a_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], flag: str, payload: bytes
) -> None:
    source, template, output = tmp_path / "source.sav", tmp_path / "t.srm", tmp_path / "out.srm"
    source.write_bytes(_BASE["ds-raw"])
    template.write_bytes(_BASE["snes-raw"])
    document = tmp_path / "input.json"
    document.write_bytes(payload)

    status = main([*_cli_conversion("ds-to-snes", source, template, output), flag, str(document)])

    assert status == 2
    _assert_clean_refusal(capsys.readouterr().err)
    assert not output.exists()
