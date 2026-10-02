from __future__ import annotations

import json
import os
from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest

from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite, PlanMeta
from saveconv.games.chrono_trigger.adapters import ds
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.tech_registry import (
    apply_tech_registry,
    derive_tech_registry,
)

_REPO = Path(__file__).resolve().parents[4]
_LOCAL_DATA = Path(os.environ.get("SAVECONV_LOCAL_DATA", _REPO / "local-data"))


def _bits(registry: bytes) -> set[int]:
    return {i for i in range(len(registry) * 8) if registry[i >> 3] & (1 << (i & 7))}


def test_derivation_follows_the_game_producer_rule() -> None:
    singles = [0x80, 0x80, 0xC0, 0, 0x80, 0, 0]
    duals = [0x80, 0x20] + [0] * 13
    triples = [0] * 14 + [0x80]
    # Crono, Marle and Lucca joined; Frog's learned tech stays unregistered until he joins.
    registry = derive_tech_registry(singles, duals, triples, 0xE0)
    # Marle's Aura is 8, Lucca's Hypno Wave 17, Aura Whirl 56; bit 61 is dual group 1, j=2.
    assert _bits(registry) == {0, 8, 16, 17, 56, 61, 115}
    assert 32 in _bits(derive_tech_registry(singles, duals, triples, 0xE8))


def _target(registry: bytes, joined: int) -> tuple[ChronoTriggerIr, ConversionPlan]:
    raw = bytearray(ds.MIN_FILE_SIZE)
    raw[4 : 4 + len(ds.FILE_HEADER_MARKER_BYTES)] = ds.FILE_HEADER_MARKER_BYTES
    slot = ds.ds_abs(0, 0)
    raw[slot + ds.TECH_REGISTRY_OFFSET : slot + ds.TECH_REGISTRY_OFFSET + 15] = registry
    raw[slot + ds.JOINED_MASK_OFFSET] = joined
    adapter = ds.DsSaveAdapter()
    target = adapter.extract_ir(adapter.parse(ds.write_ds_slot_checksum(bytes(raw), 0)), 0)
    masks = {ds.TECH_SINGLE_MASKS_OFFSET + 1: 0x80, ds.TECH_SINGLE_MASKS_OFFSET + 2: 0xC0}
    masks[ds.TECH_DUAL_MASKS_OFFSET] = 0x80
    writes = tuple(
        PatchWrite(
            space="slot",
            field=f"tech[{offset:X}]",
            offset=offset,
            length=1,
            encoding="u8",
            planner="characters",
            value_preview=masks.get(offset, 0),
        )
        for start, count in (
            (ds.TECH_SINGLE_MASKS_OFFSET, 7),
            (ds.TECH_DUAL_MASKS_OFFSET, 15),
            (ds.TECH_TRIPLE_MASKS_OFFSET, 15),
        )
        for offset in range(start, start + count)
    )
    meta = PlanMeta(
        game="chrono-trigger",
        source_format="snes-raw",
        target_format="ds-raw",
        target_profile="registry-test",
        source_slot=0,
        target_slot=0,
    )
    return target, ConversionPlan(meta=meta, owned_field_groups=("characters",), writes=writes)


def test_registry_writes_or_derived_bits_into_the_template_and_never_clear() -> None:
    template = bytearray(15)
    template[0] = 0x01  # Crono's Cyclone, already registered
    template[14] = 0x80  # bit 119: not derivable from these masks, kept as is
    target, plan = _target(bytes(template), 0xE0)
    result = apply_tech_registry(plan, target=target)
    added = result.writes[len(plan.writes) :]
    assert {(w.offset - ds.TECH_REGISTRY_OFFSET, w.value_preview) for w in added} == {
        (1, 0x01),  # Marle's Aura
        (2, 0x03),  # Lucca's Flamethrower and Hypno Wave
        (7, 0x01),  # Aura Whirl
    }
    assert all(w.field.startswith("canonical.techs.ds_tech_registry[") for w in added)


def test_a_written_joined_mask_replaces_the_template_mask() -> None:
    target, plan = _target(bytes(15), 0x80)
    assert {
        w.offset for w in apply_tech_registry(plan, target=target).writes[len(plan.writes) :]
    } == {ds.TECH_REGISTRY_OFFSET + 7}
    joined = PatchWrite(
        space="slot",
        field="canonical.party.joined_mask",
        offset=ds.JOINED_MASK_OFFSET,
        length=1,
        encoding="u8",
        planner="checkpoint",
        value_preview=0xE0,
    )
    plan = replace(plan, writes=(*plan.writes, joined))
    added = apply_tech_registry(plan, target=target).writes[len(plan.writes) :]
    assert {w.offset - ds.TECH_REGISTRY_OFFSET for w in added} == {1, 2, 7}


def _joined_write(
    value: int, *, offset: int = ds.JOINED_MASK_OFFSET, length: int = 1
) -> PatchWrite:
    return PatchWrite(
        space="slot",
        field="canonical.party.joined_mask",
        offset=offset,
        length=length,
        encoding="u8" if length == 1 else "u16le",
        planner="story_crossing",
        value_preview=value,
    )


def test_a_rerun_is_idempotent_and_takes_a_later_joined_write() -> None:
    """The story crossing writes the joined mask after the first run and re-runs this: the
    re-run replaces the earlier registry writes, as if the joined write had come first."""

    target, plan = _target(bytes(15), 0x80)
    once = apply_tech_registry(plan, target=target)
    assert {w.offset - ds.TECH_REGISTRY_OFFSET for w in once.writes[len(plan.writes) :]} == {7}
    assert apply_tech_registry(once, target=target) == once

    joined = _joined_write(0xE0)
    rerun = apply_tech_registry(replace(once, writes=(*once.writes, joined)), target=target)

    assert rerun == apply_tech_registry(replace(plan, writes=(*plan.writes, joined)), target=target)
    added = rerun.writes[len(plan.writes) + 1 :]
    assert {w.offset - ds.TECH_REGISTRY_OFFSET for w in added} == {1, 2, 7}


@pytest.mark.parametrize(
    "joined",
    [
        (_joined_write(0xE0), _joined_write(0xF0)),
        (_joined_write(0xE0E0, offset=ds.JOINED_MASK_OFFSET - 1, length=2),),
    ],
    ids=["two-writes", "multi-byte"],
)
def test_any_write_over_the_joined_mask_but_one_byte_raises(joined: tuple[PatchWrite, ...]) -> None:
    target, plan = _target(bytes(15), 0xE0)

    with pytest.raises(ValueError, match="at most one 1-byte write"):
        apply_tech_registry(replace(plan, writes=(*plan.writes, *joined)), target=target)


def test_plans_without_transported_techs_or_a_ds_target_are_unchanged() -> None:
    target, plan = _target(bytes(15), 0xE0)
    preserved = replace(plan, writes=())
    assert apply_tech_registry(preserved, target=target) is preserved
    snes_plan = replace(plan, meta=replace(plan.meta, target_format="snes-raw"))
    assert apply_tech_registry(snes_plan, target=target) is snes_plan


def _census_ds_slots() -> list[tuple[str, bytes]]:
    census = json.loads((_REPO / "data/story_transport_census.json").read_text(encoding="utf-8"))
    saves = cast(dict[str, dict[str, str]], census["saves"])
    slots: list[tuple[str, bytes]] = []
    for key, save in saves.items():
        path, _, slot = key.partition("#")
        file = _LOCAL_DATA / Path(path).relative_to("local-data")
        if save["platform"] == "ds" and file.exists():
            slot_index = int(slot or 1) - 1
            start = ds.ds_abs(slot_index, 0)
            slots.append((key, file.read_bytes()[start : start + ds.SLOT_SIZE]))
    return slots


def test_derived_registry_equals_every_native_ds_census_registry() -> None:
    slots = _census_ds_slots()
    if not slots:
        pytest.skip("no census DS saves in local data")
    for key, slot in slots:
        derived = derive_tech_registry(
            slot[ds.TECH_SINGLE_MASKS_OFFSET : ds.TECH_SINGLE_MASKS_OFFSET + 7],
            slot[ds.TECH_DUAL_MASKS_OFFSET : ds.TECH_DUAL_MASKS_OFFSET + 15],
            slot[ds.TECH_TRIPLE_MASKS_OFFSET : ds.TECH_TRIPLE_MASKS_OFFSET + 15],
            slot[ds.JOINED_MASK_OFFSET],
        )
        native = slot[ds.TECH_REGISTRY_OFFSET : ds.TECH_REGISTRY_OFFSET + 15]
        assert derived == native, key
