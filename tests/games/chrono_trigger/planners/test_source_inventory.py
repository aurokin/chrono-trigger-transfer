from __future__ import annotations

from dataclasses import replace

import pytest

from games.chrono_trigger.synthetic import initialize_save
from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_DS_CAMPAIGN,
    CHRONO_TRIGGER_DS_DEFAULT,
    CHRONO_TRIGGER_SNES_CAMPAIGN,
    CHRONO_TRIGGER_SNES_DEFAULT,
    CapabilityProfile,
)
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.inventory_layout import INVENTORY_LAYOUT
from saveconv.games.chrono_trigger.inventory_state import inspect_inventory
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.ds_to_snes import build_ds_to_snes_plan
from saveconv.games.chrono_trigger.planners.profiled import build_profiled_plan
from saveconv.games.chrono_trigger.planners.source_inventory import SourceInventoryPlanner
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter, DsSlotWriterError
from saveconv.games.chrono_trigger.writers.snes_slot_writer import (
    SnesSlotWriter,
    SnesSlotWriterError,
)


def _base(fmt: str, slot: int) -> int:
    return 0x28 + 0x2800 * slot if fmt == "ds-raw" else 0xA00 * slot


def _decode(raw: bytes, fmt: str, slot: int) -> tuple[bytes, ChronoTriggerIr]:
    if fmt == "ds-raw":
        for index in range(3):
            raw = ds.write_ds_slot_checksum(raw, index)
        adapter = ds.DsSaveAdapter()
        return raw, adapter.extract_ir(adapter.parse(raw), slot)
    raw = snes.write_snes_checksums(raw)
    adapter_snes = snes.SnesSaveAdapter()
    return raw, adapter_snes.extract_ir(adapter_snes.parse(raw), slot)


def _fixture(fmt: str, *, source: bool) -> tuple[bytes, ChronoTriggerIr]:
    slot = 0 if source else 2
    raw = bytearray(ds.MIN_FILE_SIZE if fmt == "ds-raw" else snes.FILE_SIZE)
    initialize_save(raw, fmt)
    base = _base(fmt, slot)
    if fmt == "ds-raw":
        raw[4 : 4 + len(ds.FILE_HEADER_MARKER_BYTES)] = ds.FILE_HEADER_MARKER_BYTES
        entries = (
            [(0x6FC, 1, 2), (0xB08, 0x4001, 7), (0xB0C, 0x400B, 3), (0xBB8, 0x5007, 1)]
            if source
            else [(0x6FC, 2, 9), (0xB08, 0x4001, 20), (0xBB8, 0x5007, 1), (0xBBC, 0x5001, 4)]
        )
        for offset, item_id, count in entries:
            raw[base + offset : base + offset + 3] = item_id.to_bytes(2, "little") + bytes((count,))
        raw[base + 0xBBB] = 0xA5
        raw[base + 0xBBF] = 0x5A
        # One equipped copy is separate from the two copies in the bag.
        raw[base + 0x48E : base + 0x490] = (1).to_bytes(2, "little")
        raw[base + 0x2200] = 0xA5
    else:
        entries = (
            [(0, 1, 2), (1, 0xBD, 7), (2, 0xC7, 3), (7, 0xD6, 1)]
            if source
            else [(0, 2, 9), (1, 0xBD, 20), (3, 0xD6, 1), (8, 0xD0, 4)]
        )
        for index, item_id, count in entries:
            raw[base + index] = item_id
            raw[base + 0x100 + index] = count
        raw[base + 0x229] = 1
        raw[base + 0x900] = 0xA5
    # Distinct neighboring slots make accidental whole-file reconstruction visible.
    raw[_base(fmt, 1) + 0x900] = 0x5A
    return _decode(bytes(raw), fmt, slot)


def _profile(fmt: str) -> CapabilityProfile:
    return (
        CHRONO_TRIGGER_DS_CAMPAIGN
        if fmt == "ds-raw"
        else CHRONO_TRIGGER_SNES_CAMPAIGN
    )


def _plan(source: object, target: object, profile: CapabilityProfile) -> ConversionPlan:
    return SourceInventoryPlanner().build_plan(
        source=source,
        source_slot=0,
        target=target,
        target_slot=2,
        profile=profile,
        policy=compatible_policy(),
    )


def _assert_rejected(plan: ConversionPlan, template: bytes, fmt: str) -> None:
    assert plan.writes == ()
    assert any(issue.severity == "error" for issue in plan.issues)
    assert any(group.group == "inventory" for group in plan.blocked_field_groups)
    if fmt == "ds-raw":
        with pytest.raises(DsSlotWriterError):
            DsSlotWriter().apply_plan(template, plan)
    else:
        with pytest.raises(SnesSlotWriterError):
            SnesSlotWriter().apply_plan(template, plan)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_source_exact_inventory_replaces_bag_preserving_template_keys_and_every_unowned_byte(
    fmt: str,
) -> None:
    source_fmt = "snes-raw" if fmt == "ds-raw" else "ds-raw"
    _, source = _fixture(source_fmt, source=True)
    equipment = source.canonical["characters"]["Crono"].get("equipment")
    assert equipment is not None and equipment["weapon"] == 1
    template, target = _fixture(fmt, source=False)
    plan = _plan(source, target, _profile(fmt))
    assert not plan.issues
    assert not plan.losses
    base = _base(fmt, 2)
    if fmt == "ds-raw":
        output = DsSlotWriter().apply_plan(template, plan)
        slot = output[base : base + 0x2800]
        allowed = set(range(base, base + 4))
        assert ds.validate_ds_checksums(output).is_valid()
        assert slot[0xBB4:0xC68] == template[base + 0xBB4 : base + 0xC68]
        for _, start, capacity in INVENTORY_LAYOUT:
            for index in range(capacity):
                offset = base + start + 4 * index + 3
                assert output[offset] == template[offset]
    else:
        output = SnesSlotWriter().apply_plan(template, plan)
        slot = output[base : base + 0xA00]
        allowed = set(range(0x1FF4, 0x1FF6))
        assert snes.validate_snes_checksums(output).is_valid()
        assert [(slot[index], slot[0x100 + index]) for index in (3, 8)] == [(0xD6, 1), (0xD0, 4)]
    state = inspect_inventory(slot, fmt)
    assert not state["errors"]
    assert {entry["item_id"]: entry["count"] for entry in state["ordinary"]} == {
        1: 2,
        0xBD: 7,
        0xC7: 3,
    }
    for write in plan.writes:
        allowed.update(range(base + write.offset, base + write.offset + write.length))
    assert all(
        old == new
        for index, (old, new) in enumerate(zip(template, output, strict=True))
        if index not in allowed
    )


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize("keep_story", [False, True], ids=["campaign", "keep-story"])
def test_source_inventory_profiles_route_full_conversion_through_exact_bag_planner(
    fmt: str, keep_story: bool,
) -> None:
    _, source = _fixture("snes-raw" if fmt == "ds-raw" else "ds-raw", source=True)
    _, target = _fixture(fmt, source=False)
    build = build_profiled_plan if fmt == "ds-raw" else build_ds_to_snes_plan
    profile = (
        (CHRONO_TRIGGER_DS_DEFAULT if fmt == "ds-raw" else CHRONO_TRIGGER_SNES_DEFAULT)
        if keep_story else _profile(fmt)
    )
    plan = build(
        source=source,
        source_slot=0,
        target=target,
        target_slot=2,
        profile=profile,
        policy=compatible_policy(),
    )
    expected = _plan(source, target, profile)
    assert tuple(write for write in plan.writes if write.planner == "inventory") == expected.writes


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_empty_source_bag_clears_target_ordinary_items_but_preserves_keys(fmt: str) -> None:
    source_fmt = "snes-raw" if fmt == "ds-raw" else "ds-raw"
    raw, _ = _fixture(source_fmt, source=True)
    changed = bytearray(raw)
    if source_fmt == "snes-raw":
        changed[:0x200] = bytes(0x200)
    else:
        changed[0x28 + 0x6FC : 0x28 + 0xC68] = bytes(0xC68 - 0x6FC)
    _, source = _decode(bytes(changed), source_fmt, 0)
    template, target = _fixture(fmt, source=False)
    plan = _plan(source, target, _profile(fmt))
    writer = DsSlotWriter() if fmt == "ds-raw" else SnesSlotWriter()
    output = writer.apply_plan(template, plan)
    base = _base(fmt, 2)
    size = 0x2800 if fmt == "ds-raw" else 0xA00
    before = inspect_inventory(template[base : base + size], fmt)
    after = inspect_inventory(output[base : base + size], fmt)
    assert after["ordinary"] == []
    assert after["keys"] == before["keys"]


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_inventory_error_prevents_writing_other_groups_in_full_conversion(fmt: str) -> None:
    _, source = _fixture("snes-raw" if fmt == "ds-raw" else "ds-raw", source=True)
    template, target = _fixture(fmt, source=False)
    source.native["source"]["format_specific"].pop("inventory_validation")
    build = build_profiled_plan if fmt == "ds-raw" else build_ds_to_snes_plan
    plan = build(
        source=source,
        source_slot=0,
        target=target,
        target_slot=2,
        profile=_profile(fmt),
        policy=compatible_policy(),
    )
    assert plan.writes
    assert all(write.planner != "inventory" for write in plan.writes)
    writer = DsSlotWriter() if fmt == "ds-raw" else SnesSlotWriter()
    with pytest.raises((DsSlotWriterError, SnesSlotWriterError), match="raw adapter validation"):
        writer.apply_plan(template, plan)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize("side", ["source", "target"])
@pytest.mark.parametrize("fault", ["half_empty", "duplicate", "unknown", "dummy", "overcount"])
def test_raw_inventory_faults_block_entire_write(fmt: str, side: str, fault: str) -> None:
    source_fmt = "snes-raw" if fmt == "ds-raw" else "ds-raw"
    source_raw, source = _fixture(source_fmt, source=True)
    template, target = _fixture(fmt, source=False)
    changed_fmt = source_fmt if side == "source" else fmt
    slot = 0 if side == "source" else 2
    base = _base(changed_fmt, slot)
    changed = bytearray(source_raw if side == "source" else template)
    if changed_fmt == "snes-raw":
        item_id, count = {
            "half_empty": (0, 1),
            "duplicate": (0xBD, 1),
            "unknown": (0xFF, 1),
            "dummy": (0x1B, 1),
            "overcount": (0xC0, 100),
        }[fault]
        changed[base + 10], changed[base + 0x10A] = item_id, count
    else:
        offset, item_id, count = {
            "half_empty": (0xB20, 0, 1),
            "duplicate": (0xB20, 0x4001, 1),
            "unknown": (0xB20, 0xFFFF, 1),
            "dummy": (0x70C, 0x1B, 1),
            "overcount": (0xB20, 0x4004, 100),
        }[fault]
        changed[base + offset : base + offset + 3] = item_id.to_bytes(2, "little") + bytes((count,))
    _, bad = _decode(bytes(changed), changed_fmt, slot)
    plan = _plan(
        bad if side == "source" else source, bad if side == "target" else target, _profile(fmt)
    )
    _assert_rejected(plan, template, fmt)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize("fault", ["wrong_category", "opaque"])
def test_ds_uncertain_inventory_blocks_forward_and_reverse(fmt: str, fault: str) -> None:
    source_fmt = "snes-raw" if fmt == "ds-raw" else "ds-raw"
    source_raw, source = _fixture(source_fmt, source=True)
    template, target = _fixture(fmt, source=False)
    slot = 2 if fmt == "ds-raw" else 0
    base = _base("ds-raw", slot)
    changed = bytearray(template if fmt == "ds-raw" else source_raw)
    changed[base + 0xB20 : base + 0xB24] = {
        "wrong_category": bytes.fromhex("01 10 01 00"),
        "opaque": bytes.fromhex("00 00 00 A5"),
    }[fault]
    _, bad = _decode(bytes(changed), "ds-raw", slot)
    plan = _plan(
        source if fmt == "ds-raw" else bad, bad if fmt == "ds-raw" else target, _profile(fmt)
    )
    _assert_rejected(plan, template, fmt)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize(
    "fault",
    [
        "source_checksum",
        "target_checksum",
        "source_metadata",
        "target_metadata",
        "target_type",
        "source_format",
        "target_format",
        "profile_policy",
        "profile_permissions",
        "profile_format",
    ],
)
def test_strict_inventory_requires_verified_matching_save_pair_and_profile(
    fmt: str, fault: str
) -> None:
    _, source = _fixture("snes-raw" if fmt == "ds-raw" else "ds-raw", source=True)
    template, target = _fixture(fmt, source=False)
    profile = _profile(fmt)
    candidate: object = target
    if fault.endswith("checksum"):
        (source if fault.startswith("source") else target).meta["checksum_valid"] = False
    elif fault.endswith("metadata"):
        (source if fault.startswith("source") else target).native["source"]["format_specific"].pop(
            "inventory_validation"
        )
    elif fault == "target_type":
        candidate = object()
    elif fault == "source_format":
        source.meta["source"]["format"] = fmt
    elif fault == "target_format":
        target.meta["source"]["format"] = source.meta["source"]["format"]
    elif fault == "profile_policy":
        profile = replace(profile, inventory_policy="direction_default")
    elif fault == "profile_permissions":
        profile = replace(profile, write_enabled_field_groups=frozenset())
    else:
        profile = replace(profile, target_format="unsupported")
    _assert_rejected(_plan(source, candidate, profile), template, fmt)


def test_source_inventory_rejects_non_ir_source() -> None:
    with pytest.raises(TypeError, match="ChronoTriggerIr source"):
        _plan(object(), None, CHRONO_TRIGGER_DS_CAMPAIGN)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_source_key_mismatch_is_reported_without_altering_template_story_keys(fmt: str) -> None:
    source_fmt = "snes-raw" if fmt == "ds-raw" else "ds-raw"
    raw, _ = _fixture(source_fmt, source=True)
    changed = bytearray(raw)
    changed[0x107 if source_fmt == "snes-raw" else 0x28 + 0xBBA] = 2
    _, source = _decode(bytes(changed), source_fmt, 0)
    _, target = _fixture(fmt, source=False)
    plan = _plan(source, target, _profile(fmt))
    assert len(plan.losses) == 1
    assert plan.losses[0].source_value == 2
    assert plan.losses[0].written_value == 1
    assert plan.preserved_target_features[0].field == "canonical.inventory.key_item"


def _with_ds_entries(fmt_slot: int, raw: bytes, entries: list[tuple[int, int, int]]) -> bytes:
    changed = bytearray(raw)
    base = _base("ds-raw", fmt_slot)
    for offset, item_id, count in entries:
        changed[base + offset : base + offset + 3] = item_id.to_bytes(2, "little") + bytes((count,))
    return bytes(changed)


def test_ds_only_source_items_are_left_out_on_snes_reported_and_captured() -> None:
    source_raw, _ = _fixture("ds-raw", source=True)
    # A DS-only consumable (index 0x20, past the 19 shared ones) and a DS-only key item.
    raw = _with_ds_entries(0, source_raw, [(0xB20, 0x4020, 3), (0xBC0, 0x5020, 1)])
    _, source = _decode(raw, "ds-raw", 0)
    template, target = _fixture("snes-raw", source=False)

    plan = _plan(source, target, _profile("snes-raw"))
    output = SnesSlotWriter().apply_plan(template, plan)

    assert not [issue for issue in plan.issues if issue.severity == "error"]
    assert {(loss.field, loss.source_value) for loss in plan.losses} >= {
        ("canonical.inventory.ds_only[0x4020]", 3),
        ("canonical.inventory.ds_only[0x5020]", 1),
    }
    assert {(c.field, c.original_value, c.exported_value) for c in plan.sidecar_captures} == {
        ("canonical.inventory.ds_only[0x4020]", 3, 0),
        ("canonical.inventory.ds_only[0x5020]", 1, 0),
    }
    snes_slot = snes.extract_slots(output)[2].data
    assert not inspect_inventory(snes_slot, "snes-raw")["errors"]


def test_a_ds_destination_keeps_its_own_ds_only_items() -> None:
    _, source = _fixture("snes-raw", source=True)
    template_raw, _ = _fixture("ds-raw", source=False)
    template = _with_ds_entries(2, template_raw, [(0xB20, 0x4020, 3)])
    template, target = _decode(template, "ds-raw", 2)

    output = DsSlotWriter().apply_plan(template, _plan(source, target, _profile("ds-raw")))

    state = inspect_inventory(ds.extract_slots(output)[2].data, "ds-raw")
    assert {(item["item_id"], item["count"]) for item in state["ds_only"]} == {(0x4020, 3)}


def test_a_ds_category_that_cannot_hold_the_kept_ds_only_items_refuses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, source = _fixture("snes-raw", source=True)
    template_raw, _ = _fixture("ds-raw", source=False)
    # Model a capacity constraint using valid native IDs: no malformed item should hide
    # the capacity guard before it sees the source Tonic plus the preserved DS-only item.
    monkeypatch.setattr(
        "saveconv.games.chrono_trigger.planners.source_inventory.INVENTORY_LAYOUT",
        tuple((category, offset, 1 if category == "consumable" else capacity)
              for category, offset, capacity in INVENTORY_LAYOUT),
    )
    full = [(0xB08, 0x4014, 1)]
    template, target = _decode(_with_ds_entries(2, template_raw, full), "ds-raw", 2)

    plan = _plan(source, target, _profile("ds-raw"))

    _assert_rejected(plan, template, "ds-raw")
    assert any("consumable list cannot hold" in issue.message for issue in plan.issues)


def test_bag_order_follows_the_source_and_survives_a_round_trip() -> None:
    """The player's arrangement travels: a DS bag with Mid Tonic (0x400B) before Tonic
    (0x4001) lands on SNES in that order, and comes back to DS in that order."""

    source_raw, _ = _fixture("ds-raw", source=True)
    reordered = _with_ds_entries(0, source_raw, [(0xB08, 0x400B, 3), (0xB0C, 0x4001, 7)])
    _, source = _decode(reordered, "ds-raw", 0)
    snes_template, snes_target = _fixture("snes-raw", source=False)

    snes_out = SnesSlotWriter().apply_plan(
        snes_template, _plan(source, snes_target, _profile("snes-raw"))
    )
    snes_state = inspect_inventory(snes.extract_slots(snes_out)[2].data, "snes-raw")
    assert [item["item_id"] for item in snes_state["ordinary"]] == [1, 0xC7, 0xBD]

    _, back_source = _decode(snes_out, "snes-raw", 2)
    ds_template, ds_target = _fixture("ds-raw", source=False)
    ds_out = DsSlotWriter().apply_plan(
        ds_template, _plan(back_source, ds_target, _profile("ds-raw"))
    )
    ds_state = inspect_inventory(ds.extract_slots(ds_out)[2].data, "ds-raw")
    assert [item["item_id"] for item in ds_state["ordinary"]] == [1, 0xC7, 0xBD]
    consumables = ds.extract_slots(ds_out)[2].data[0xB08:0xB10]
    assert (consumables[0:2], consumables[4:6]) == (b"\x0b\x40", b"\x01\x40")
