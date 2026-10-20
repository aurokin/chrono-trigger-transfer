from __future__ import annotations

from dataclasses import replace
from typing import cast

import pytest

from games.chrono_trigger.synthetic import ds_slot
from saveconv.core.plans.conversion_plan import (
    BlockedFieldGroup,
    ConversionPlan,
    PlanIssue,
    PlanLoss,
    PreservedTargetFeature,
)
from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_DS_CAT_CANDY_EXPERIMENTAL,
    CHRONO_TRIGGER_DS_DEFAULT,
    CHRONO_TRIGGER_DS_SOURCE_INVENTORY,
    CHRONO_TRIGGER_SNES_CAT_CANDY_EXPERIMENTAL,
    CHRONO_TRIGGER_SNES_DEFAULT,
    CHRONO_TRIGGER_SNES_SOURCE_INVENTORY,
    CapabilityProfile,
)
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.checkpoint_state import (
    CATHEDRAL_CHECKPOINT_LAYOUTS,
    build_cathedral_checkpoint_state,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.cat_candy import (
    CAT_CANDY_REFERENCES,
    apply_cat_candy_history,
)
from saveconv.games.chrono_trigger.planners.ds_to_snes import build_ds_to_snes_plan
from saveconv.games.chrono_trigger.planners.profiled import build_profiled_plan
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter, DsSlotWriterError
from saveconv.games.chrono_trigger.writers.snes_slot_writer import (
    SnesSlotWriter,
    SnesSlotWriterError,
)


def _decode(raw: bytes, fmt: str, slot: int) -> tuple[bytes, ChronoTriggerIr]:
    if fmt == "ds-raw":
        for index in range(3):
            raw = ds.write_ds_slot_checksum(raw, index)
        adapter = ds.DsSaveAdapter()
        return raw, adapter.extract_ir(adapter.parse(raw), slot)
    raw = snes.write_snes_checksums(raw)
    adapter_snes = snes.SnesSaveAdapter()
    return raw, adapter_snes.extract_ir(adapter_snes.parse(raw), slot)


def _slot_base(fmt: str, slot: int) -> int:
    return (0x28 if fmt == "ds-raw" else 0) + slot * CATHEDRAL_CHECKPOINT_LAYOUTS[fmt].size


def _fixture(fmt: str, slot: int) -> tuple[bytes, ChronoTriggerIr]:
    layout = CATHEDRAL_CHECKPOINT_LAYOUTS[fmt]
    raw = bytearray([0xA5]) * (ds.MIN_FILE_SIZE if fmt == "ds-raw" else snes.FILE_SIZE)
    data = bytearray([0xA5]) * layout.size
    for start, end in layout.variable_ranges:
        data[start:end] = bytes(end - start)
    for index in range(7):
        char = layout.character_base + index * layout.character_stride
        for start, end in layout.character_ranges:
            data[char + start : char + end] = bytes(end - start)
        level, exp, next_exp, exp_width = (
            (0x19, 0x1C, 0x3A, 4) if fmt == "ds-raw" else (0x12, 0x13, 0x2B, 3)
        )
        data[char + level] = 5
        data[char + exp : char + exp + exp_width] = (240).to_bytes(exp_width, "little")
        data[char + next_exp : char + next_exp + 2] = (160).to_bytes(2, "little")
    names, stride, width = (0xC98, 16, 10) if fmt == "ds-raw" else (0x5B0, 6, 6)
    for index in range(8):
        encoded = b"Hero" + bytes(6) if fmt == "ds-raw" else snes.encode_snes_name("Hero")
        data[names + index * stride : names + index * stride + width] = encoded
    inventory_start, inventory_end = (0x6FC, 0xC68) if fmt == "ds-raw" else (0, 0x200)
    data[inventory_start:inventory_end] = bytes(inventory_end - inventory_start)
    if fmt == "ds-raw":
        data[0xBB4:0xBB8] = bytes((7, 0x50, 1, 0))
    else:
        data[0] = 0xD6
        data[0x100] = 1
    data[layout.story : layout.story + 512] = bytes(512)
    data[layout.story] = 0x21
    data[layout.story + 0x54 : layout.story + 0x56] = (
        bytes((0x0D, 0x84)) if fmt == "snes-raw" else bytes((0x0E, 0xB4))
    )
    data[layout.map_id : layout.map_id + 4] = bytes((0xF1, 1, 35, 26))
    data[layout.roster : layout.roster + 9] = bytes.fromhex("00 02 01 84 81 80 80 80 80")
    data[layout.joined] = 0xE8
    base = _slot_base(fmt, slot)
    if fmt == "ds-raw":
        data[4:0x28] = ds_slot()[4:0x28]
    raw[base : base + layout.size] = data
    if fmt == "ds-raw":
        raw[4 : 4 + len(ds.FILE_HEADER_MARKER_BYTES)] = ds.FILE_HEADER_MARKER_BYTES
    return _decode(bytes(raw), fmt, slot)


def _pair(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
) -> tuple[bytes, ChronoTriggerIr, bytes, ChronoTriggerIr]:
    source_fmt = "snes-raw" if fmt == "ds-raw" else "ds-raw"
    source_raw, source = _fixture(source_fmt, 0)
    template, target = _fixture(fmt, 2)
    for native_fmt, raw, slot in ((source_fmt, source_raw, 0), (fmt, template, 2)):
        layout = CATHEDRAL_CHECKPOINT_LAYOUTS[native_fmt]
        base = _slot_base(native_fmt, slot)
        state = build_cathedral_checkpoint_state(raw[base : base + layout.size], native_fmt)
        bits = (raw[base + layout.story + 0x54], raw[base + layout.story + 0x55])
        monkeypatch.setitem(CAT_CANDY_REFERENCES, native_fmt, {state["fingerprint_sha256"]: bits})
    return source_raw, source, template, target


def _profile(fmt: str) -> CapabilityProfile:
    return (
        CHRONO_TRIGGER_DS_CAT_CANDY_EXPERIMENTAL
        if fmt == "ds-raw"
        else CHRONO_TRIGGER_SNES_CAT_CANDY_EXPERIMENTAL
    )


def _plan(
    source: ChronoTriggerIr,
    target: object,
    fmt: str,
    *,
    profile: CapabilityProfile | None = None,
) -> ConversionPlan:
    build = build_profiled_plan if fmt == "ds-raw" else build_ds_to_snes_plan
    return build(
        source=source,
        source_slot=0,
        target=target,
        target_slot=2,
        profile=profile or _profile(fmt),
        policy=compatible_policy(),
    )


def _assert_rejected(plan: ConversionPlan, template: bytes, fmt: str) -> None:
    assert any(i.field_group == "fair_history" and i.severity == "error" for i in plan.issues)
    assert any(b.group == "fair_history" for b in plan.blocked_field_groups)
    assert not any(w.planner == "fair_history" for w in plan.writes)
    if fmt == "ds-raw":
        with pytest.raises(DsSlotWriterError, match="error-level"):
            DsSlotWriter().apply_plan(template, plan)
    else:
        with pytest.raises(SnesSlotWriterError, match="error-level"):
            SnesSlotWriter().apply_plan(template, plan)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_cat_candy_writes_only_selected_masks_and_declared_player_state(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
) -> None:
    _, source, template, target = _pair(monkeypatch, fmt)
    plan = _plan(source, target, fmt)
    assert not any(i.severity == "error" for i in plan.issues)
    assert _profile(fmt).checkpoint_policy == "none"
    writes = [w for w in plan.writes if w.planner == "fair_history"]
    layout = CATHEDRAL_CHECKPOINT_LAYOUTS[fmt]
    expected = (0x0D, 0x84) if fmt == "ds-raw" else (0x0E, 0xB4)
    assert [(w.field, w.offset, w.length, w.encoding, w.value_preview) for w in writes] == [
        ("canonical.progress.story_state.cat_history", layout.story + 0x54, 1, "u8", expected[0]),
        ("canonical.progress.story_state.candy_history", layout.story + 0x55, 1, "u8", expected[1]),
    ]
    _assert_story_preservation_report(plan)
    output = _write_and_assert_unowned_bytes(plan, template, fmt)
    _assert_event_preservation(plan, template, output, fmt, expected)


def _assert_story_preservation_report(plan: ConversionPlan) -> None:
    assert not any(w.planner == "checkpoint" for w in plan.writes)
    assert not any(
        f.field == "canonical.progress.story_state" for f in plan.preserved_target_features
    )
    assert not any(i.field == "canonical.progress.story_state" for i in plan.issues)
    assert any(
        f.field == "canonical.progress.story_state.other_flags"
        for f in plan.preserved_target_features
    )


def _write_and_assert_unowned_bytes(plan: ConversionPlan, template: bytes, fmt: str) -> bytes:
    base = _slot_base(fmt, 2)
    if fmt == "ds-raw":
        output = DsSlotWriter().apply_plan(template, plan)
        assert ds.DsSaveAdapter().parse(output).checksum_status.is_valid()
        allowed = set(range(base, base + 4))
    else:
        output = SnesSlotWriter().apply_plan(template, plan)
        assert snes.SnesSaveAdapter().parse(output).checksum_status.is_valid()
        allowed = set(range(0x1FF4, 0x1FF6))
    for write in plan.writes:
        allowed.update(range(base + write.offset, base + write.offset + write.length))
    assert len(output) == len(template)
    assert all(
        a == b for i, (a, b) in enumerate(zip(template, output, strict=True)) if i not in allowed
    )
    return output


def _assert_event_preservation(
    plan: ConversionPlan,
    template: bytes,
    output: bytes,
    fmt: str,
    expected: tuple[int, int],
) -> None:
    base = _slot_base(fmt, 2)
    layout = CATHEDRAL_CHECKPOINT_LAYOUTS[fmt]
    for offset in range(512):
        old = template[base + layout.story + offset]
        new = output[base + layout.story + offset]
        if offset in (0x54, 0x55):
            mask = 3 if offset == 0x54 else 0x30
            assert new == expected[offset - 0x54]
            assert new & ~mask == old & ~mask
        elif not any(
            w.planner != "fair_history" and w.offset <= layout.story + offset < w.offset + w.length
            for w in plan.writes
        ):
            assert new == old


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_default_and_source_inventory_profiles_preserve_fair_history(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
) -> None:
    _, source, _, target = _pair(monkeypatch, fmt)
    profiles = (
        (CHRONO_TRIGGER_DS_DEFAULT, CHRONO_TRIGGER_DS_SOURCE_INVENTORY)
        if fmt == "ds-raw"
        else (CHRONO_TRIGGER_SNES_DEFAULT, CHRONO_TRIGGER_SNES_SOURCE_INVENTORY)
    )
    for profile in profiles:
        plan = _plan(source, target, fmt, profile=profile)
        assert not any(w.planner == "fair_history" for w in plan.writes)
        assert apply_cat_candy_history(plan, source=source, target=target, profile=profile) == plan


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_reviewed_reference_keeps_target_bits_outside_both_masks(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
) -> None:
    _, source, template, _ = _pair(monkeypatch, fmt)
    layout = CATHEDRAL_CHECKPOINT_LAYOUTS[fmt]
    base = _slot_base(fmt, 2)
    changed = bytearray(template)
    changed[base + layout.story + 0x54] ^= 0x80
    changed[base + layout.story + 0x55] ^= 0x40
    template, target = _decode(bytes(changed), fmt, 2)
    state = build_cathedral_checkpoint_state(template[base : base + layout.size], fmt)
    values = tuple(template[base + layout.story + offset] for offset in (0x54, 0x55))
    # Register this synthetic reference to distinguish masking from copying full bytes.
    monkeypatch.setitem(
        CAT_CANDY_REFERENCES[fmt], state["fingerprint_sha256"], (values[0], values[1])
    )
    plan = _plan(source, target, fmt)
    assert not any(i.severity == "error" for i in plan.issues)
    output = (DsSlotWriter() if fmt == "ds-raw" else SnesSlotWriter()).apply_plan(template, plan)
    expected = (0x8D, 0xC4) if fmt == "ds-raw" else (0x8E, 0xF4)
    assert output[base + layout.story + 0x54 : base + layout.story + 0x56] == bytes(expected)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize("side", ["source", "target"])
@pytest.mark.parametrize(
    "mutation",
    [
        "opaque",
        "trial_votes",
        "trial_phase",
        "trial_flags",
        "special_verdict",
        "parcel",
        "household",
        "other_cat_bits",
        "other_candy_bits",
        "key_item",
        "location_history",
    ],
)
def test_nearby_unreviewed_state_rejects_even_with_valid_checksums(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
    side: str,
    mutation: str,
) -> None:
    source_raw, source, template, target = _pair(monkeypatch, fmt)
    changed_fmt = source.meta["source"]["format"] if side == "source" else fmt
    layout = CATHEDRAL_CHECKPOINT_LAYOUTS[changed_fmt]
    event = {
        "trial_votes": 0x50,
        "trial_phase": 0x51,
        "trial_flags": 0x59,
        "special_verdict": 0x57,
        "parcel": 0x19B,
        "household": 0x5D,
        "other_cat_bits": 0x54,
        "other_candy_bits": 0x55,
    }
    if mutation in event:
        offset = layout.story + event[mutation]
        mask = {
            "special_verdict": 4,
            "parcel": 0x80,
            "household": 0x80,
            "other_cat_bits": 4,
            "other_candy_bits": 1,
        }.get(mutation, 1)
    else:
        offset = {
            "opaque": layout.character_base + 1,
            "key_item": 0xBB6 if changed_fmt == "ds-raw" else 0x100,
            "location_history": layout.map_id + 6,
        }[mutation]
        mask = 1
    slot = 0 if side == "source" else 2
    raw = bytearray(source_raw if side == "source" else template)
    raw[_slot_base(changed_fmt, slot) + offset] ^= mask
    _, changed = _decode(bytes(raw), changed_fmt, slot)
    assert changed.meta["checksum_valid"] is True
    if side == "source":
        source = changed
    else:
        target = changed
    _assert_rejected(_plan(source, target, fmt), template, fmt)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize(
    "fault",
    [
        "no_target",
        "source_checksum",
        "target_checksum",
        "source_format",
        "target_format",
        "missing_state",
        "malformed_state",
        "malformed_digest",
        "unknown_digest",
    ],
)
def test_fair_history_requires_verified_native_pair(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
    fault: str,
) -> None:
    _, source, template, target = _pair(monkeypatch, fmt)
    candidate: object = target
    if fault == "no_target":
        candidate = None
    elif fault.endswith("checksum"):
        (source if fault.startswith("source") else target).meta["checksum_valid"] = False
    elif fault == "source_format":
        source.meta["source"]["format"] = fmt
    elif fault == "target_format":
        target.meta["source"]["format"] = source.meta["source"]["format"]
    else:
        native = source.native["source"]["format_specific"]
        if fault == "missing_state":
            native.pop("cathedral_checkpoint")
        elif fault == "malformed_state":
            native["cathedral_checkpoint"] = []
        else:
            state = cast(dict[str, object], native["cathedral_checkpoint"])
            state["fingerprint_sha256"] = [] if fault == "malformed_digest" else "0" * 64
    _assert_rejected(_plan(source, candidate, fmt), template, fmt)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize(
    "fault",
    [
        "inventory_missing",
        "inventory_blocked",
        "inventory_loss",
        "character_missing",
        "name_preserved",
        "tech_loss",
        "gold_missing",
        "timer_missing",
    ],
)
def test_fair_history_refuses_partial_player_transfer(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
    fault: str,
) -> None:
    _, source, template, target = _pair(monkeypatch, fmt)
    profile = (
        CHRONO_TRIGGER_DS_SOURCE_INVENTORY
        if fmt == "ds-raw"
        else CHRONO_TRIGGER_SNES_SOURCE_INVENTORY
    )
    ordinary = _plan(source, target, fmt, profile=profile)
    assert not any(i.severity == "error" for i in ordinary.issues)
    if fault in ("inventory_missing", "character_missing", "gold_missing", "timer_missing"):
        prefixes = {
            "inventory_missing": "canonical.inventory.",
            "character_missing": "canonical.characters.Frog.current_hp",
            "gold_missing": "canonical.resources.gold",
            "timer_missing": "canonical.progress.timer",
        }
        victim = next(w for w in ordinary.writes if w.field.startswith(prefixes[fault]))
        ordinary = replace(ordinary, writes=tuple(w for w in ordinary.writes if w is not victim))
    elif fault == "inventory_blocked":
        ordinary = replace(
            ordinary,
            blocked_field_groups=(BlockedFieldGroup(group="inventory", reason="invalid bag"),),
        )
    elif fault == "name_preserved":
        ordinary = replace(
            ordinary,
            preserved_target_features=(
                *ordinary.preserved_target_features,
                PreservedTargetFeature(
                    field="canonical.names.characters.Frog",
                    class_="preserve_target",
                    reason="unsupported name",
                ),
            ),
        )
    else:
        field = (
            "canonical.inventory.weapon" if fault == "inventory_loss" else "canonical.techs.counts"
        )
        ordinary = replace(
            ordinary,
            losses=(
                *ordinary.losses,
                PlanLoss(field=field, class_="lossy", reason="clamped source state"),
            ),
        )
    rejected = apply_cat_candy_history(
        ordinary, source=source, target=target, profile=_profile(fmt)
    )
    _assert_rejected(rejected, template, fmt)


def test_reverse_rejects_timer_clamping_with_unchanged_native_fingerprint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source_raw, source, template, target = _pair(monkeypatch, "snes-raw")
    changed = bytearray(source_raw)
    for offset in (ds.TIMER_OFFSET, ds.TIMER_MIRROR_OFFSET):
        changed[0x28 + offset : 0x28 + offset + 4] = (400_000).to_bytes(4, "little")
    _, changed_source = _decode(bytes(changed), "ds-raw", 0)
    assert changed_source.meta["checksum_valid"] is True
    assert (
        changed_source.native["source"]["format_specific"]["cathedral_checkpoint"]
        == source.native["source"]["format_specific"]["cathedral_checkpoint"]
    )
    plan = _plan(changed_source, target, "snes-raw")
    assert any(
        loss.field == "canonical.progress.timer"
        and loss.source_value == 400_000
        and loss.written_value == 359_999
        for loss in plan.losses
    )
    _assert_rejected(plan, template, "snes-raw")


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize("disabled_group", ["party", "progress"])
def test_fair_history_rejects_disabled_player_field_group(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
    disabled_group: str,
) -> None:
    _, source, template, target = _pair(monkeypatch, fmt)
    profile = _profile(fmt)
    partial = replace(
        profile,
        write_enabled_field_groups=profile.write_enabled_field_groups - {disabled_group},
    )
    _assert_rejected(_plan(source, target, fmt, profile=partial), template, fmt)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_fair_history_cannot_remove_an_existing_story_error(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
) -> None:
    _, source, template, target = _pair(monkeypatch, fmt)
    ordinary_profile = (
        CHRONO_TRIGGER_DS_SOURCE_INVENTORY
        if fmt == "ds-raw"
        else CHRONO_TRIGGER_SNES_SOURCE_INVENTORY
    )
    ordinary = _plan(source, target, fmt, profile=ordinary_profile)
    error = PlanIssue(
        field_group="progress",
        field="canonical.progress.story_state",
        classification="blocked",
        severity="error",
        message="Prior validation failure",
        default_action="blocked",
    )
    ordinary = replace(ordinary, issues=(*ordinary.issues, error))
    rejected = apply_cat_candy_history(
        ordinary, source=source, target=target, profile=_profile(fmt)
    )
    assert error in rejected.issues
    _assert_rejected(rejected, template, fmt)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize("checkpoint_ownership", [False, True])
def test_fair_history_cannot_be_composed_with_checkpoint_advancement(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
    checkpoint_ownership: bool,
) -> None:
    _, source, template, target = _pair(monkeypatch, fmt)
    profile = _profile(fmt)
    ordinary = _plan(
        source,
        target,
        fmt,
        profile=(
            CHRONO_TRIGGER_DS_SOURCE_INVENTORY
            if fmt == "ds-raw"
            else CHRONO_TRIGGER_SNES_SOURCE_INVENTORY
        ),
    )
    incompatible = (
        replace(
            profile, write_enabled_field_groups=profile.write_enabled_field_groups | {"checkpoint"}
        )
        if checkpoint_ownership
        else replace(profile, checkpoint_policy="cathedral")
    )
    rejected = apply_cat_candy_history(
        ordinary,
        source=source,
        target=target,
        profile=incompatible,
    )
    _assert_rejected(rejected, template, fmt)
