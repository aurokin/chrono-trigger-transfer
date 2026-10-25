from __future__ import annotations

import pytest

from games.chrono_trigger.synthetic import initialize_save
from saveconv.core.policies.capability_profiles import CHRONO_TRIGGER_DS_DEFAULT
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.names import NamesPlanner
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter


def _pair() -> tuple[ChronoTriggerIr, bytes, ChronoTriggerIr]:
    raw_snes = bytearray(snes.FILE_SIZE)
    initialize_save(raw_snes, "snes-raw")
    for index in range(8):
        raw_snes[0x5B0 + index * 6 : 0x5B6 + index * 6] = snes.encode_snes_name("Hero")
    snes_adapter = snes.SnesSaveAdapter()
    source = snes_adapter.extract_ir(
        snes_adapter.parse(snes.write_snes_checksums(bytes(raw_snes))), 0
    )
    raw_ds = bytearray(ds.MIN_FILE_SIZE)
    initialize_save(raw_ds, "ds-raw")
    raw_ds[4 : 4 + len(ds.FILE_HEADER_MARKER_BYTES)] = ds.FILE_HEADER_MARKER_BYTES
    for index in range(8):
        start = 0x28 + 0xC98 + index * 16
        raw_ds[start : start + 10] = b"Keep" + bytes(6)
    template = ds.write_ds_slot_checksum(bytes(raw_ds), 0)
    ds_adapter = ds.DsSaveAdapter()
    target = ds_adapter.extract_ir(ds_adapter.parse(template), 0)
    return source, template, target


@pytest.mark.parametrize("name", ["............", "😀", "あいうえおか"])
def test_forward_name_preflight_preserves_only_unrepresentable_name_with_explicit_loss(
    name: str,
) -> None:
    source, template, target = _pair()
    source.canonical["names"]["characters"]["Frog"] = name
    plan = NamesPlanner().build_plan(
        source=source,
        source_slot=0,
        target=target,
        target_slot=0,
        profile=CHRONO_TRIGGER_DS_DEFAULT,
        policy=compatible_policy(),
    )
    output = DsSlotWriter().apply_plan(template, plan)
    adapter = ds.DsSaveAdapter()
    names = adapter.extract_ir(adapter.parse(output), 0).canonical["names"]
    assert names["characters"]["Frog"] == "Keep"
    assert names["characters"]["Crono"] == names["epoch"] == "Hero"
    assert output[0xD00:0xD0A] == template[0xD00:0xD0A]
    assert len(plan.writes) == 7
    assert len(plan.losses) == 1
    assert plan.losses[0].source_value == name
    assert plan.losses[0].written_value == "Keep"
    assert plan.preserved_target_features[0].field == "canonical.names.characters.Frog"
    assert plan.issues[0].severity == "warning"
    assert source.canonical["names"]["characters"]["Frog"] == name


def test_forward_unsupported_epoch_can_be_reported_without_decoded_target() -> None:
    source, _, _ = _pair()
    source.canonical["names"]["epoch"] = "............"
    plan = NamesPlanner().build_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=0,
        profile=CHRONO_TRIGGER_DS_DEFAULT,
        policy=compatible_policy(),
    )
    assert len(plan.writes) == 7
    assert plan.losses[0].field == "canonical.names.epoch"
    assert plan.losses[0].written_value is None


def test_forward_name_accepts_exact_ten_byte_capacity_without_truncation() -> None:
    source, template, target = _pair()
    source.canonical["names"]["epoch"] = "A........."
    plan = NamesPlanner().build_plan(
        source=source,
        source_slot=0,
        target=target,
        target_slot=0,
        profile=CHRONO_TRIGGER_DS_DEFAULT,
        policy=compatible_policy(),
    )
    output = DsSlotWriter().apply_plan(template, plan)
    assert output[0xD30:0xD40] == b"A........." + bytes(6)
    assert not plan.losses


def test_forward_blank_names_use_nonempty_spelling_and_preserve_name_padding() -> None:
    source, template, target = _pair()
    source.canonical["names"]["characters"]["Crono"] = ""
    source.canonical["names"]["epoch"] = ""
    plan = NamesPlanner().build_plan(
        source=source, source_slot=0, target=target, target_slot=0,
        profile=CHRONO_TRIGGER_DS_DEFAULT, policy=compatible_policy(),
    )
    output = DsSlotWriter().apply_plan(template, plan)
    adapter = ds.DsSaveAdapter()
    names = adapter.extract_ir(adapter.parse(output), 0).canonical["names"]
    assert names == source.canonical["names"]
    for start in (0x28 + ds.NAME_OFFSET, 0x28 + ds.EPOCH_NAME_OFFSET):
        assert output[start : start + 10] == b"     " + bytes(5)
        assert output[start + 10 : start + 16] == template[start + 10 : start + 16]
    assert not plan.losses
