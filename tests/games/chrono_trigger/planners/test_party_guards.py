from __future__ import annotations

import pytest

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


def _pair(reverse: bool) -> tuple[ChronoTriggerIr, ChronoTriggerIr]:
    snes_raw = bytearray(0x2000)
    snes_raw[0x580:0x583] = bytes((0, 2, 0x80))
    snes = SnesSaveAdapter()
    snes_ir = snes.extract_ir(snes.parse(write_snes_checksums(bytes(snes_raw))), 0)
    ds_raw = bytearray(MIN_FILE_SIZE)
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

    assert [write.value_preview for write in plan.writes] == (
        [2, 0, 0x80] if reverse else [0, 2, 0x80]
    )
    assert [write.offset for write in plan.writes] == (
        [0x580, 0x581, 0x582] if reverse else [0xD38, 0xD39, 0xD3A]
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
