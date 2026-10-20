from __future__ import annotations

import pytest

from games.chrono_trigger.synthetic import initialize_save
from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_DS_DEFAULT,
    CHRONO_TRIGGER_SNES_DEFAULT,
)
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters.ds import (
    FILE_HEADER_MARKER_BYTES,
    MIN_FILE_SIZE,
    DsSaveAdapter,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.adapters.snes import SnesSaveAdapter, write_snes_checksums
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.ds_to_snes import ReversePartyPlanner
from saveconv.games.chrono_trigger.planners.party import PartyPlanner
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter
from saveconv.games.chrono_trigger.writers.snes_slot_writer import SnesSlotWriter


def _pair(reverse: bool) -> tuple[ChronoTriggerIr, ChronoTriggerIr]:
    snes_raw = bytearray(0x2000)
    initialize_save(snes_raw, "snes-raw")
    snes_raw[0x580:0x583] = bytes((0, 2, 0x80))
    snes = SnesSaveAdapter()
    snes_ir = snes.extract_ir(snes.parse(write_snes_checksums(bytes(snes_raw))), 0)
    ds_raw = bytearray(MIN_FILE_SIZE)
    initialize_save(ds_raw, "ds-raw")
    ds_raw[4 : 4 + len(FILE_HEADER_MARKER_BYTES)] = FILE_HEADER_MARKER_BYTES
    ds_raw[0xD60:0xD63] = bytes((2, 0, 0x80))
    ds = DsSaveAdapter()
    ds_ir = ds.extract_ir(ds.parse(write_ds_slot_checksum(bytes(ds_raw), 0)), 0)
    return (ds_ir, snes_ir) if reverse else (snes_ir, ds_ir)


def _plan(source: ChronoTriggerIr, target: object, reverse: bool):
    planner = ReversePartyPlanner() if reverse else PartyPlanner()
    return planner.build_plan(
        source=source,
        source_slot=0,
        target=target,
        target_slot=0,
        profile=CHRONO_TRIGGER_SNES_DEFAULT if reverse else CHRONO_TRIGGER_DS_DEFAULT,
        policy=compatible_policy(),
    )


@pytest.mark.parametrize("reverse", [False, True])
def test_party_reordering_keeps_same_active_membership(reverse: bool) -> None:
    source, target = _pair(reverse)
    plan = _plan(source, target, reverse)

    assert [write.value_preview for write in plan.writes] == ([2, 0] if reverse else [0, 2])
    assert [write.offset for write in plan.writes] == (
        [0x580, 0x581] if reverse else [0xD38, 0xD39]
    )
    assert not plan.losses


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize(
    "case",
    [
        "changed_members",
        "source_duplicate",
        "target_duplicate",
        "missing_target",
        "unconfirmed_target",
        "wrong_target_format",
    ],
)
def test_party_preserves_target_when_membership_cannot_safely_transfer(
    reverse: bool,
    case: str,
) -> None:
    source, target = _pair(reverse)
    target_value: object = target
    if case == "changed_members":
        source.canonical["party"]["active"] = ["Crono", "Frog"]
    elif case == "source_duplicate":
        source.canonical["party"]["active"] = ["Crono", "Crono", "Lucca"]
    elif case == "target_duplicate":
        target.canonical["party"]["active"] = ["Crono", "Crono", "Lucca"]
    elif case == "missing_target":
        target_value = None
    elif case == "unconfirmed_target":
        target.confidence["canonical.party.active"] = "unknown"
    else:
        target.meta["source"]["format"] = source.meta["source"]["format"]

    plan = _plan(source, target_value, reverse)

    assert plan.writes == ()
    assert plan.losses[0].field == "canonical.party.active"
    assert plan.losses[0].source_value == source.canonical["party"]["active"]
    assert plan.issues[0].severity == "warning"
    assert plan.preserved_target_features[0].field == "canonical.party.active"


def _native_party(ds_format: bool, party: bytes) -> tuple[bytes, ChronoTriggerIr]:
    if ds_format:
        raw = bytearray(MIN_FILE_SIZE)
        initialize_save(raw, "ds-raw")
        raw[4 : 4 + len(FILE_HEADER_MARKER_BYTES)] = FILE_HEADER_MARKER_BYTES
        raw[0xD60:0xD63] = party
        raw[0xD63:0xD69] = bytes((1, 0x84, 0x80, 0x80, 0x80, 0x80))
        adapter = DsSaveAdapter()
        template = write_ds_slot_checksum(bytes(raw), 0)
        return template, adapter.extract_ir(adapter.parse(template), 0)
    raw = bytearray(0x2000)
    initialize_save(raw, "snes-raw")
    raw[0x580:0x583] = party
    raw[0x583:0x589] = bytes((1, 0x84, 0x80, 0x80, 0x80, 0x80))
    adapter_snes = SnesSaveAdapter()
    template = write_snes_checksums(bytes(raw))
    return template, adapter_snes.extract_ir(adapter_snes.parse(template), 0)


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("inactive", range(0x80, 0x87))
def test_native_inactive_roster_ids_are_confirmed_and_remain_unowned_during_reordering(
    reverse: bool,
    inactive: int,
) -> None:
    _, source = _native_party(reverse, bytes((2, 0, 0x84)))
    template, target = _native_party(not reverse, bytes((0, 2, inactive)))
    for ir, expected in ((source, [2, 0, 0x84]), (target, [0, 2, inactive])):
        assert ir.confidence["canonical.party.active"] == "confirmed"
        assert ir.native["source"]["format_specific"]["party_ids"] == expected
        assert ir.native["source"]["format_specific"]["unknown_party_ids"] == []
        assert not any(
            "unknown" in warning and "party" in warning for warning in ir.meta["warnings"]
        )
    plan = _plan(source, target, reverse)
    writer = SnesSlotWriter() if reverse else DsSlotWriter()
    output = writer.apply_plan(template, plan)
    base = 0x580 if reverse else 0xD60
    assert output[base : base + 3] == bytes((2, 0, inactive))
    assert [write.value_preview for write in plan.writes] == [2, 0]
    allowed = {base, base + 1} | (set(range(0x1FF0, 0x1FF2)) if reverse else set(range(0x28, 0x2C)))
    assert all(
        old == new
        for index, (old, new) in enumerate(zip(template, output, strict=True))
        if index not in allowed
    )


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize(
    "native,expected",
    [(bytes((0, 0x84, 2)), bytes((2, 0x84, 0))), (bytes((0x80, 0, 2)), bytes((0x80, 2, 0)))],
)
def test_reordering_preserves_inactive_holes_and_retained_identity_duplicates(
    reverse: bool,
    native: bytes,
    expected: bytes,
) -> None:
    _, source = _native_party(reverse, bytes((2, 0, 0x84)))
    template, target = _native_party(not reverse, native)
    assert target.canonical["party"]["active"] == ["Crono", "Lucca"]
    assert target.confidence["canonical.party.active"] == "confirmed"
    plan = _plan(source, target, reverse)
    output = (SnesSlotWriter() if reverse else DsSlotWriter()).apply_plan(template, plan)
    base = 0x580 if reverse else 0xD60
    assert output[base : base + 3] == expected
    assert len(plan.writes) == 2


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("unsupported", [0x87, 0xFE, 0xFF])
def test_unsupported_inactive_ids_remain_unknown_and_block_reordering(
    reverse: bool,
    unsupported: int,
) -> None:
    _, source = _native_party(reverse, bytes((2, 0, 0x84)))
    _, target = _native_party(not reverse, bytes((0, 2, unsupported)))
    assert target.confidence["canonical.party.active"] == "provisional"
    assert target.native["source"]["format_specific"]["unknown_party_ids"] == [unsupported]
    assert _plan(source, target, reverse).writes == ()


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize(
    "evidence", [None, "missing", [0, 2], [0, 2, "84"], [0, 2, 0x87], [0, 4, 0x84]]
)
def test_sparse_party_requires_native_positions_matching_decoded_active_order(
    reverse: bool,
    evidence: object,
) -> None:
    source, target = _pair(reverse)
    target.native["source"]["format_specific"]["party_ids"] = evidence
    plan = _plan(source, target, reverse)
    assert plan.writes == ()
    assert "native target party positions" in plan.losses[0].reason


@pytest.mark.parametrize("reverse", [False, True])
def test_full_active_party_can_reorder_without_sparse_position_metadata(reverse: bool) -> None:
    source, target = _pair(reverse)
    source.canonical["party"]["active"] = ["Lucca", "Crono", "Frog"]
    target.canonical["party"]["active"] = ["Crono", "Frog", "Lucca"]
    target.native["source"]["format_specific"].pop("party_ids")
    plan = _plan(source, target, reverse)
    assert [write.value_preview for write in plan.writes] == [2, 0, 4]


@pytest.mark.parametrize("reverse", [False, True])
def test_empty_active_party_preserves_every_inactive_identity(reverse: bool) -> None:
    _, source = _native_party(reverse, bytes((0x80, 0x80, 0x80)))
    template, target = _native_party(not reverse, bytes((0x81, 0x84, 0x86)))
    plan = _plan(source, target, reverse)
    assert not plan.writes and not plan.losses
    assert (SnesSlotWriter() if reverse else DsSlotWriter()).apply_plan(template, plan) == template
