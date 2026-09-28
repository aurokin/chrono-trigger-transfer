from __future__ import annotations

from typing import cast

import pytest

from saveconv.core.policies.capability_profiles import CHRONO_TRIGGER_SNES_DEFAULT
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters.ds import (
    FILE_HEADER_MARKER_BYTES,
    MIN_FILE_SIZE,
    DsSaveAdapter,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    SnesSaveAdapter,
    decode_snes_name,
    encode_snes_name,
    write_snes_checksums,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.ds_to_snes import ReverseNamesPlanner
from saveconv.games.chrono_trigger.writers.snes_slot_writer import SnesSlotWriter


def _source() -> ChronoTriggerIr:
    raw = bytearray(MIN_FILE_SIZE)
    raw[4:4 + len(FILE_HEADER_MARKER_BYTES)] = FILE_HEADER_MARKER_BYTES
    for index, name in enumerate(("Crono", "Marle", "Lucca", "Robo", "Frog", "Ayla", "Magus")):
        start = 0x28 + 0xC98 + index * 16
        raw[start:start + len(name)] = name.encode("ascii")
    # Actual DS default Frog spelling: four full-width Latin letters in Shift_JIS.
    raw[0xD00:0xD0A] = bytes.fromhex("82 65 82 92 82 8F 82 87 00 00")
    raw[0xD30:0xD35] = b"Epoch"
    adapter = DsSaveAdapter()
    return adapter.extract_ir(adapter.parse(write_ds_slot_checksum(bytes(raw), 0)), 0)


def _template() -> bytes:
    raw = bytearray(0x2000)
    for index in range(8):
        start = 0x5B0 + index * 6
        raw[start:start + 6] = encode_snes_name("Toad")
    return write_snes_checksums(bytes(raw))


def _plan(source: ChronoTriggerIr, target: object = None):
    return ReverseNamesPlanner().build_plan(
        source=source, source_slot=0, target=target, target_slot=0,
        profile=CHRONO_TRIGGER_SNES_DEFAULT, policy=compatible_policy(),
    )


def test_actual_ds_full_width_frog_name_writes_snes_ascii_without_mutating_source() -> None:
    source = _source()
    plan = _plan(source)
    output = SnesSlotWriter().apply_plan(_template(), plan)

    assert source.canonical["names"]["characters"]["Frog"] == "\uff26\uff52\uff4f\uff47"
    assert output[0x5C8:0x5CE] == bytes.fromhex("A5 CB C8 C0 00 00")
    assert plan.assumptions[0].source_value == "\uff26\uff52\uff4f\uff47"
    assert plan.assumptions[0].chosen_value == "Frog"
    assert not plan.losses


def test_full_width_ascii_punctuation_and_ideographic_space_are_narrowed() -> None:
    source = _source()
    source.canonical["names"]["characters"]["Frog"] = "\uff21\u3000\uff22\uff01"
    source.canonical["names"]["epoch"] = "\uff25\uff50\uff4f\uff43\uff48"
    output = SnesSlotWriter().apply_plan(_template(), _plan(source))

    assert decode_snes_name(output[0x5C8:0x5CE]) == "A B!"
    assert decode_snes_name(output[0x5DA:0x5E0]) == "Epoch"


@pytest.mark.parametrize("name", ["フロッグ", "é", "ABCDEF", "ABCDEFG", "A...BCDE"])
def test_unrepresentable_name_preserves_only_that_target_name_with_explicit_loss(name: str) -> None:
    source = _source()
    source.canonical["names"]["characters"]["Frog"] = name
    template = _template()
    adapter = SnesSaveAdapter()
    target = adapter.extract_ir(adapter.parse(template), 0)
    plan = _plan(source, target)
    output = SnesSlotWriter().apply_plan(template, plan)

    assert output[0x5C8:0x5CE] == template[0x5C8:0x5CE]
    assert decode_snes_name(output[0x5B0:0x5B6]) == "Crono"
    assert len(plan.losses) == 1
    assert plan.losses[0].source_value == name
    assert plan.losses[0].written_value == "Toad"
    assert plan.preserved_target_features[0].field == "canonical.names.characters.Frog"
    assert plan.issues[0].severity == "warning"
    assert source.canonical["names"]["characters"]["Frog"] == name


def test_unsupported_epoch_can_be_reported_without_target_or_any_writable_names() -> None:
    source = _source()
    names = cast(dict[str, str | None], source.canonical["names"]["characters"])
    for key in names:
        names[key] = "é"
    source.canonical["names"]["epoch"] = "é"
    plan = _plan(source)

    assert plan.writes == ()
    assert plan.owned_field_groups == ()
    assert len(plan.losses) == 8
    assert plan.losses[-1].field == "canonical.names.epoch"
    assert all(loss.written_value is None for loss in plan.losses)


def test_unsupported_epoch_reports_actual_preserved_target_name() -> None:
    source = _source()
    source.canonical["names"]["epoch"] = "é"
    adapter = SnesSaveAdapter()
    plan = _plan(source, adapter.extract_ir(adapter.parse(_template()), 0))

    assert plan.losses[-1].written_value == "Toad"
    assert plan.losses[-1].field == "canonical.names.epoch"


def test_encoding_preflight_uses_snes_glyph_capacity_for_ellipsis() -> None:
    source = _source()
    source.canonical["names"]["characters"]["Frog"] = "A...BCD"
    plan = _plan(source)
    output = SnesSlotWriter().apply_plan(_template(), plan)

    assert decode_snes_name(output[0x5C8:0x5CE]) == "A...BCD"
    assert not plan.losses


def test_reverse_empty_ds_name_writes_safe_native_blank_name() -> None:
    source = _source()
    source.canonical["names"]["characters"]["Crono"] = ""
    plan = _plan(source)
    output = SnesSlotWriter().apply_plan(_template(), plan)

    assert output[0x5B0:0x5B6] == bytes.fromhex("FF FF FF FF FF 00")
    assert decode_snes_name(output[0x5B0:0x5B6]) == ""
    assert not plan.losses
