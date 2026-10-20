from __future__ import annotations

from dataclasses import replace

import pytest

from games.chrono_trigger.synthetic import ds_slot
from saveconv.core.plans.conversion_plan import ConversionPlan, PlanLoss, PreservedTargetFeature
from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_DS_CATHEDRAL_EXPERIMENTAL,
    CHRONO_TRIGGER_DS_DEFAULT,
    CHRONO_TRIGGER_DS_RESCUE_EXPERIMENTAL,
    CHRONO_TRIGGER_SNES_CATHEDRAL_EXPERIMENTAL,
    CHRONO_TRIGGER_SNES_DEFAULT,
    CHRONO_TRIGGER_SNES_RESCUE_EXPERIMENTAL,
    CapabilityProfile,
)
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.checkpoint_state import (
    CATHEDRAL_CHECKPOINT_FINGERPRINTS,
    CATHEDRAL_CHECKPOINT_LAYOUTS,
    build_cathedral_checkpoint_state,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.checkpoint import apply_cathedral_checkpoint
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


def _fixture(fmt: str, *, post: bool) -> tuple[bytes, ChronoTriggerIr]:
    layout = CATHEDRAL_CHECKPOINT_LAYOUTS[fmt]
    slot = 0 if post else 2
    base = (0x28 if fmt == "ds-raw" else 0) + slot * layout.size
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
    data[layout.story] = 0x15 if post else 0x12
    data[layout.story + 4] = 0x58 if fmt == "snes-raw" else 0x18
    data[layout.story + 0x1E] = 8 if fmt == "snes-raw" else 0
    data[layout.story + 0x1D3] = 8 if fmt == "snes-raw" else 0
    data[layout.story + 0xA1] = 3
    data[layout.story + 0xF3] = 0
    data[layout.story + 0xFE] = 0
    data[layout.story + 0xFF] = 0
    data[layout.map_id : layout.map_id + 4] = bytes((0xF1, 1, 25, 35 if post else 34))
    data[layout.roster : layout.roster + 9] = bytes((0, 2, 4 if post else 128, 1, *([128] * 5)))
    data[layout.joined] = 0xE8 if post else 0xE0
    if fmt == "ds-raw":
        data[4:0x28] = ds_slot()[4:0x28]
        raw[4 : 4 + len(ds.FILE_HEADER_MARKER_BYTES)] = ds.FILE_HEADER_MARKER_BYTES
    raw[base : base + layout.size] = data
    return _decode(bytes(raw), fmt, slot)


def _pair(
    monkeypatch: pytest.MonkeyPatch,
    target_format: str,
    *,
    post_organ: bool = False,
) -> tuple[bytes, ChronoTriggerIr, bytes, ChronoTriggerIr]:
    source_format = "snes-raw" if target_format == "ds-raw" else "ds-raw"
    source_raw, source = _fixture(source_format, post=True)
    target_raw, target = _fixture(target_format, post=False)
    source_stage = "post_organ" if post_organ else "post"
    if post_organ:
        changed = bytearray(source_raw)
        base = 0x28 if source_format == "ds-raw" else 0
        changed[base + CATHEDRAL_CHECKPOINT_LAYOUTS[source_format].story + 0xFF] = 0x10
        source_raw, source = _decode(bytes(changed), source_format, 0)
    for fmt, raw, stage, index in (
        (source_format, source_raw, source_stage, 0),
        (target_format, target_raw, "pre", 2),
    ):
        layout = CATHEDRAL_CHECKPOINT_LAYOUTS[fmt]
        base = (0x28 if fmt == "ds-raw" else 0) + index * layout.size
        state = build_cathedral_checkpoint_state(raw[base : base + layout.size], fmt)
        values = {**CATHEDRAL_CHECKPOINT_FINGERPRINTS[fmt], stage: state["fingerprint_sha256"]}
        monkeypatch.setitem(CATHEDRAL_CHECKPOINT_FINGERPRINTS, fmt, values)
    return source_raw, source, target_raw, target


def _plan(
    source: ChronoTriggerIr,
    target: object,
    target_format: str,
    *,
    experimental: bool = True,
    profile: CapabilityProfile | None = None,
) -> ConversionPlan:
    if target_format == "ds-raw":
        profile = profile or (
            CHRONO_TRIGGER_DS_CATHEDRAL_EXPERIMENTAL if experimental else CHRONO_TRIGGER_DS_DEFAULT
        )
        return build_profiled_plan(
            source=source,
            source_slot=0,
            target=target,
            target_slot=2,
            profile=profile,
            policy=compatible_policy(),
        )
    profile = profile or (
        CHRONO_TRIGGER_SNES_CATHEDRAL_EXPERIMENTAL if experimental else CHRONO_TRIGGER_SNES_DEFAULT
    )
    return build_ds_to_snes_plan(
        source=source,
        source_slot=0,
        target=target,
        target_slot=2,
        profile=profile,
        policy=compatible_policy(),
    )


def _assert_rejected(plan: ConversionPlan, template: bytes, fmt: str) -> None:
    assert any(
        issue.field_group == "checkpoint" and issue.severity == "error" for issue in plan.issues
    )
    assert any(block.group == "checkpoint" for block in plan.blocked_field_groups)
    assert not any(write.planner == "checkpoint" for write in plan.writes)
    if fmt == "ds-raw":
        with pytest.raises(DsSlotWriterError, match="error-level"):
            DsSlotWriter().apply_plan(template, plan)
    else:
        with pytest.raises(SnesSlotWriterError, match="error-level"):
            SnesSlotWriter().apply_plan(template, plan)


def _rescue_pair(
    monkeypatch: pytest.MonkeyPatch, fmt: str, *, hall_suppressed: bool = True
) -> tuple[bytes, ChronoTriggerIr, bytes, ChronoTriggerIr, CapabilityProfile]:
    raw, source, template, target = _pair(monkeypatch, fmt)
    source_format = source.meta["source"]["format"]
    layout = CATHEDRAL_CHECKPOINT_LAYOUTS[source_format]
    base = 0x28 if source_format == "ds-raw" else 0
    changed = bytearray(raw)
    for offset, value in (
        (0, 0x1C),
        (0xA1, 0x23),
        (0xF3, 8 if hall_suppressed else 0),
        (0xFE, 8),
        (0xFF, 0x16),
    ):
        changed[base + layout.story + offset] = value
    changed[base + layout.roster : base + layout.roster + 9] = bytes.fromhex(
        "00 02 84 84 01 80 80 80 80"
    )
    changed[base + layout.map_id + 2 : base + layout.map_id + 4] = bytes((35, 26))
    raw, source = _decode(bytes(changed), source_format, 0)
    fingerprint = build_cathedral_checkpoint_state(raw[base : base + layout.size], source_format)[
        "fingerprint_sha256"
    ]
    monkeypatch.setitem(
        CATHEDRAL_CHECKPOINT_FINGERPRINTS,
        source_format,
        {**CATHEDRAL_CHECKPOINT_FINGERPRINTS[source_format], "post_rescue": fingerprint},
    )
    profile = (
        CHRONO_TRIGGER_DS_RESCUE_EXPERIMENTAL
        if fmt == "ds-raw"
        else CHRONO_TRIGGER_SNES_RESCUE_EXPERIMENTAL
    )
    return raw, source, template, target, profile


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize("hall_suppressed", [False, True])
def test_rescue_writes_coupled_farewell_roster_and_puzzle_state(
    monkeypatch: pytest.MonkeyPatch, fmt: str, hall_suppressed: bool
) -> None:
    _, source, template, target, profile = _rescue_pair(
        monkeypatch, fmt, hall_suppressed=hall_suppressed
    )
    plan = _plan(source, target, fmt, profile=profile)
    assert not any(issue.severity == "error" for issue in plan.issues)
    layout = CATHEDRAL_CHECKPOINT_LAYOUTS[fmt]
    expected = {
        layout.story: 0x1C,
        layout.story + 4: 0x58 if fmt == "ds-raw" else 0x18,
        layout.story + 0x1E: 8 if fmt == "ds-raw" else 0,
        layout.story + 0x1D3: 8 if fmt == "ds-raw" else 0,
        layout.story + 0xA1: 0x23,
        layout.story + 0xF3: 8 if hall_suppressed else 0,
        layout.story + 0xFE: 8,
        layout.story + 0xFF: 0x16,
        layout.joined: 0xE8,
        layout.map_id + 2: 35,
        layout.map_id + 3: 26,
        **{
            layout.roster + i: value
            for i, value in enumerate(bytes.fromhex("00 02 84 84 01 80 80 80 80"))
        },
    }
    assert {w.offset: w.value_preview for w in plan.writes if w.planner == "checkpoint"} == expected
    base = (0x28 if fmt == "ds-raw" else 0) + 2 * layout.size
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
    assert all(
        a == b for i, (a, b) in enumerate(zip(template, output, strict=True)) if i not in allowed
    )
    for offset, value in expected.items():
        assert output[base + offset] == value
    # Only the declared event bits change; history, facing and unrelated bits stay bound.
    for offset, mask in ((4, 0x40), (0x1E, 8), (0xA1, 0x20), (0xF3, 8), (0xFE, 8), (0xFF, 0x16)):
        before, after = template[base + layout.story + offset], output[base + layout.story + offset]
        assert before & ~mask == after & ~mask
    _assert_rejected(_plan(source, target, fmt), template, fmt)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize("fault", ["farewell", "marle", "hall", "conveyor", "roster", "history"])
def test_rescue_rejects_other_substages_and_changed_bound_state(
    monkeypatch: pytest.MonkeyPatch, fmt: str, fault: str
) -> None:
    raw, source, template, target, profile = _rescue_pair(monkeypatch, fmt)
    source_format = source.meta["source"]["format"]
    layout = CATHEDRAL_CHECKPOINT_LAYOUTS[source_format]
    base = 0x28 if source_format == "ds-raw" else 0
    offset, value = {
        "farewell": (layout.story + 0xA1, 3),
        "marle": (layout.story, 0x21),
        "hall": (layout.story + 0xF3, 0),
        "conveyor": (layout.story + 0xFE, 0x10),
        "roster": (layout.roster + 3, 4),
        "history": (layout.map_id + 6, 0),
    }[fault]
    changed = bytearray(raw)
    changed[base + offset] = value
    _, source = _decode(bytes(changed), source_format, 0)
    _assert_rejected(_plan(source, target, fmt, profile=profile), template, fmt)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_rescue_requires_its_own_reference_and_complete_player_transfer(
    monkeypatch: pytest.MonkeyPatch, fmt: str
) -> None:
    _, source, template, target, profile = _rescue_pair(monkeypatch, fmt)
    source.canonical["names"]["characters"]["Frog"] = (
        "ABCDEFG" if fmt == "snes-raw" else "............"
    )
    _assert_rejected(_plan(source, target, fmt, profile=profile), template, fmt)
    _, source, template, target = _pair(monkeypatch, fmt, post_organ=True)
    _assert_rejected(_plan(source, target, fmt, profile=profile), template, fmt)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_rescue_does_not_admit_unreviewed_return_aliases(
    monkeypatch: pytest.MonkeyPatch, fmt: str
) -> None:
    _, source, template, target, profile = _rescue_pair(monkeypatch, fmt)
    source_format = source.meta["source"]["format"]
    known = CATHEDRAL_CHECKPOINT_FINGERPRINTS[source_format]
    monkeypatch.setitem(
        CATHEDRAL_CHECKPOINT_FINGERPRINTS,
        source_format,
        {**known, "post_rescue": "0" * 64, "post_rescue_unreviewed": known["post_rescue"]},
    )
    _assert_rejected(_plan(source, target, fmt, profile=profile), template, fmt)


def test_rescue_accepts_observed_ds_return_only_under_rescue_policy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, source, template, target, profile = _rescue_pair(monkeypatch, "snes-raw")
    known = CATHEDRAL_CHECKPOINT_FINGERPRINTS["ds-raw"]
    monkeypatch.setitem(
        CATHEDRAL_CHECKPOINT_FINGERPRINTS,
        "ds-raw",
        {**known, "post_rescue": "0" * 64, "post_rescue_return": known["post_rescue"]},
    )
    plan = _plan(source, target, "snes-raw", profile=profile)
    assert not any(issue.severity == "error" for issue in plan.issues)
    output = SnesSlotWriter().apply_plan(template, plan)
    assert snes.SnesSaveAdapter().parse(output).checksum_status.is_valid()
    _assert_rejected(_plan(source, target, "snes-raw"), template, "snes-raw")


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_checkpoint_capability_without_policy_cannot_advance_story(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
) -> None:
    _, source, template, target = _pair(monkeypatch, fmt)
    profile = replace(
        CHRONO_TRIGGER_DS_CATHEDRAL_EXPERIMENTAL
        if fmt == "ds-raw"
        else CHRONO_TRIGGER_SNES_CATHEDRAL_EXPERIMENTAL,
        checkpoint_policy="none",
    )
    plan = _plan(source, target, fmt, profile=profile)
    _assert_rejected(plan, template, fmt)
    assert "explicit supported checkpoint policy" in plan.blocked_field_groups[-1].reason
    assert profile.to_dict()["checkpoint_policy"] == "none"


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize("post_organ", [False, True])
def test_checkpoint_complete_plans_write_only_declared_bytes(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
    post_organ: bool,
) -> None:
    _, source, template, target = _pair(monkeypatch, fmt, post_organ=post_organ)
    plan = _plan(source, target, fmt)
    assert not any(issue.severity == "error" for issue in plan.issues)
    checkpoint = [write for write in plan.writes if write.planner == "checkpoint"]
    layout = CATHEDRAL_CHECKPOINT_LAYOUTS[fmt]
    expected = {
        layout.story: 0x15,
        layout.story + 4: 0x58 if fmt == "ds-raw" else 0x18,
        layout.story + 0x1E: 8 if fmt == "ds-raw" else 0,
        layout.story + 0x1D3: 8 if fmt == "ds-raw" else 0,
        layout.story + 0xFF: 0x10 if post_organ else 0,
        layout.joined: 0xE8,
        layout.map_id + 2: 25,
        layout.map_id + 3: 35,
        **{layout.roster + i: value for i, value in enumerate((0, 2, 4, 1, *([128] * 5)))},
    }
    assert {write.offset: write.value_preview for write in checkpoint} == expected
    assert all(write.length == 1 for write in checkpoint)
    assert not any(loss.field.startswith("canonical.party") for loss in plan.losses)
    assert not any(
        feature.field in ("canonical.progress.story_state", "canonical.party.active")
        for feature in plan.preserved_target_features
    )
    assert any(
        feature.field == "canonical.progress.story_state.other_flags"
        for feature in plan.preserved_target_features
    )
    _assert_checkpoint_output(template, plan, fmt, expected)


def _assert_checkpoint_output(
    template: bytes, plan: ConversionPlan, fmt: str, expected: dict[int, int]
) -> None:
    layout = CATHEDRAL_CHECKPOINT_LAYOUTS[fmt]
    base = (0x28 if fmt == "ds-raw" else 0) + 2 * layout.size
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
    assert all(
        a == b for i, (a, b) in enumerate(zip(template, output, strict=True)) if i not in allowed
    )
    for offset, value in expected.items():
        assert output[base + offset] == value


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize("side", ["source", "target"])
@pytest.mark.parametrize(
    "field",
    ["event", "organ", "treasure", "power_tab", "inventory", "opaque", "roster", "joined", "map"],
)
def test_checkpoint_rejects_changed_bound_state(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
    side: str,
    field: str,
) -> None:
    source_raw, source, template, target = _pair(monkeypatch, fmt)
    changed_ir = source if side == "source" else target
    changed_format = changed_ir.meta["source"]["format"]
    layout = CATHEDRAL_CHECKPOINT_LAYOUTS[changed_format]
    index = 0 if side == "source" else 2
    base = (0x28 if changed_format == "ds-raw" else 0) + index * layout.size
    offsets = {
        "event": layout.story + 4,
        "organ": layout.story + 0xFF,
        "treasure": layout.story + 0x1E,
        "power_tab": layout.story + 0x1D3,
        "inventory": 0x6FC if changed_format == "ds-raw" else 0,
        "opaque": layout.character_base + 1,
        "roster": layout.roster + 8,
        "joined": layout.joined,
        "map": layout.map_id,
    }
    raw = bytearray(source_raw if side == "source" else template)
    raw[base + offsets[field]] ^= {"organ": 0x10, "treasure": 8, "power_tab": 8}.get(field, 1)
    _, changed_ir = _decode(bytes(raw), changed_format, index)
    if side == "source":
        source = changed_ir
    else:
        target = changed_ir
    _assert_rejected(_plan(source, target, fmt), template, fmt)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize("fault", ["equipment", "name", "long_name", "tech", "partial_character"])
def test_checkpoint_rejects_incomplete_coupled_transfer(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
    fault: str,
) -> None:
    _, source, template, target = _pair(monkeypatch, fmt)
    if fault == "equipment":
        source.canonical["characters"]["Frog"]["equipment"] = {"weapon": 0xFFFF}
    elif fault == "long_name":
        source.canonical["names"]["characters"]["Frog"] = (
            "............" if fmt == "ds-raw" else "ABCDEFG"
        )
    elif fault == "name":
        if fmt == "snes-raw":
            source.canonical["names"]["characters"]["Frog"] = "雪"
        else:
            source.confidence["canonical.names"] = "unknown"
    elif fault == "tech":
        source.confidence["canonical.techs"] = "unknown"
    else:
        source.confidence["canonical.characters.Frog.current_hp"] = "unknown"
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
        "metadata",
        "queen_chamber_chest_open",
        "queen_tower_chest_open",
        "guardia_forest_power_tab_collected",
        "hall_encounters_suppressed",
    ],
)
def test_checkpoint_requires_verified_native_pair(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
    fault: str,
) -> None:
    _, source, template, target = _pair(monkeypatch, fmt)
    candidate: object = target
    if fault == "no_target":
        candidate = None
    elif fault == "source_checksum":
        source.meta["checksum_valid"] = False
    elif fault == "target_checksum":
        target.meta["checksum_valid"] = False
    elif fault == "source_format":
        source.meta["source"]["format"] = fmt
    elif fault == "target_format":
        target.meta["source"]["format"] = source.meta["source"]["format"]
    elif fault == "metadata":
        source.native["source"]["format_specific"].pop("cathedral_checkpoint")
    else:
        from typing import cast

        state = cast(
            dict[str, object], source.native["source"]["format_specific"]["cathedral_checkpoint"]
        )
        state.pop(fault)
    _assert_rejected(_plan(source, candidate, fmt), template, fmt)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize("problem", ["loss", "preservation", "unsupported_target"])
def test_checkpoint_rechecks_loss_even_when_complete_writes_exist(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
    problem: str,
) -> None:
    _, source, _, target = _pair(monkeypatch, fmt)
    plan = _plan(source, target, fmt)
    plan = replace(plan, writes=tuple(w for w in plan.writes if w.planner != "checkpoint"))
    if problem == "loss":
        plan = replace(
            plan,
            losses=(
                PlanLoss(
                    field="canonical.characters.Frog.exp",
                    class_="lossy",
                    reason="range clamp",
                ),
            ),
        )
    elif problem == "preservation":
        plan = replace(
            plan,
            preserved_target_features=(
                PreservedTargetFeature(
                    field="canonical.techs",
                    class_="preserve_target",
                    reason="unsupported tech",
                ),
            ),
        )
    else:
        plan = replace(plan, meta=replace(plan.meta, target_format="ds-dsv"))
    profile = (
        CHRONO_TRIGGER_DS_CATHEDRAL_EXPERIMENTAL
        if fmt == "ds-raw"
        else CHRONO_TRIGGER_SNES_CATHEDRAL_EXPERIMENTAL
    )
    result = apply_cathedral_checkpoint(plan, source=source, target=target, profile=profile)
    assert any(
        issue.severity == "error" and issue.field_group == "checkpoint" for issue in result.issues
    )
    assert not any(w.planner == "checkpoint" for w in result.writes)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_default_profile_preserves_checkpoint_even_with_matching_pair(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
) -> None:
    _, source, _, target = _pair(monkeypatch, fmt)
    plan = _plan(source, target, fmt, experimental=False)
    assert not any(write.planner == "checkpoint" for write in plan.writes)
    assert any(loss.field == "canonical.party.active" for loss in plan.losses)
    assert not any(
        write.field.startswith("canonical.progress.story_state") for write in plan.writes
    )


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize(
    "fault", ["default_policy", "blocked", "missing_write", "loss", "preserved"]
)
def test_checkpoint_requires_complete_source_exact_inventory(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
    fault: str,
) -> None:
    from saveconv.core.plans.conversion_plan import BlockedFieldGroup

    _, source, template, target = _pair(monkeypatch, fmt)
    plan = _plan(source, target, fmt)
    plan = replace(plan, writes=tuple(w for w in plan.writes if w.planner != "checkpoint"))
    profile = (
        CHRONO_TRIGGER_DS_CATHEDRAL_EXPERIMENTAL
        if fmt == "ds-raw"
        else CHRONO_TRIGGER_SNES_CATHEDRAL_EXPERIMENTAL
    )
    if fault == "default_policy":
        profile = replace(profile, inventory_policy="direction_default")
    elif fault == "blocked":
        plan = replace(plan, blocked_field_groups=(BlockedFieldGroup("inventory", "invalid bag"),))
    elif fault == "missing_write":
        first = next(write for write in plan.writes if write.planner == "inventory")
        plan = replace(plan, writes=tuple(write for write in plan.writes if write != first))
    elif fault == "loss":
        plan = replace(plan, losses=(PlanLoss("canonical.inventory.consumable", "lossy", "clamp"),))
    else:
        plan = replace(
            plan,
            preserved_target_features=(
                PreservedTargetFeature(
                    "canonical.inventory.weapon", "preserve_target", "extra item"
                ),
            ),
        )
    result = apply_cathedral_checkpoint(plan, source=source, target=target, profile=profile)
    _assert_rejected(result, template, fmt)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_checkpoint_accepts_earned_ordinary_items_without_weakening_key_guard(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
) -> None:
    raw, source, template, target = _pair(monkeypatch, fmt, post_organ=True)
    source_format = source.meta["source"]["format"]
    changed = bytearray(raw)
    if source_format == "snes-raw":
        changed[0] = 0xC7
        changed[0x100] = 2
    else:
        changed[0x28 + 0xB08 : 0x28 + 0xB0B] = bytes.fromhex("0B 40 02")
    _, earned = _decode(bytes(changed), source_format, 0)
    plan = _plan(earned, target, fmt)
    assert not any(issue.severity == "error" for issue in plan.issues)
    assert any(write.planner == "checkpoint" for write in plan.writes)
    # A bag that the raw adapter cannot validate must never advance progression.
    earned.native["source"]["format_specific"].pop("inventory_validation")
    _assert_rejected(_plan(earned, target, fmt), template, fmt)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize("reference", ["post_rescue", "post_organ_unreviewed"])
def test_checkpoint_rejects_unreviewed_reference_stages(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
    reference: str,
) -> None:
    _, source, template, target = _pair(monkeypatch, fmt)
    source_format = source.meta["source"]["format"]
    known = CATHEDRAL_CHECKPOINT_FINGERPRINTS[source_format]
    monkeypatch.setitem(
        CATHEDRAL_CHECKPOINT_FINGERPRINTS,
        source_format,
        {**known, "post": "0" * 64, reference: known["post"]},
    )
    _assert_rejected(_plan(source, target, fmt), template, fmt)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize(
    "reference,allowed_source",
    [("post_organ_return", "snes-raw"), ("post_organ_treasure_return", "ds-raw")],
)
def test_checkpoint_organ_return_aliases_are_format_specific(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
    reference: str,
    allowed_source: str,
) -> None:
    _, source, template, target = _pair(monkeypatch, fmt, post_organ=True)
    source_format = source.meta["source"]["format"]
    known = CATHEDRAL_CHECKPOINT_FINGERPRINTS[source_format]
    monkeypatch.setitem(
        CATHEDRAL_CHECKPOINT_FINGERPRINTS,
        source_format,
        {**known, "post_organ": "0" * 64, reference: known["post_organ"]},
    )
    plan = _plan(source, target, fmt)
    if source_format != allowed_source:
        _assert_rejected(plan, template, fmt)
    else:
        organ = next(
            write
            for write in plan.writes
            if write.field == "canonical.progress.story_state.cathedral_organ_open"
        )
        assert organ.value_preview == 0x10
        assert not any(issue.severity == "error" for issue in plan.issues)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_checkpoint_requires_enabled_resource_transfer(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
) -> None:
    _, source, template, target = _pair(monkeypatch, fmt)
    source.canonical["resources"]["gold"] = 600
    source.canonical["resources"]["save_count"] = 3
    normal = _plan(source, target, fmt)
    assert not any(issue.severity == "error" for issue in normal.issues)
    assert {
        write.field: write.value_preview for write in normal.writes if write.planner == "resources"
    } == {"canonical.resources.gold": 600, "canonical.resources.save_count": 3}
    profile = (
        CHRONO_TRIGGER_DS_CATHEDRAL_EXPERIMENTAL
        if fmt == "ds-raw"
        else CHRONO_TRIGGER_SNES_CATHEDRAL_EXPERIMENTAL
    )
    disabled = replace(
        profile, write_enabled_field_groups=profile.write_enabled_field_groups - {"resources"}
    )
    _assert_rejected(_plan(source, target, fmt, profile=disabled), template, fmt)


@pytest.mark.parametrize("field,value", [("gold", 0x1000000), ("save_count", 256)])
def test_checkpoint_rejects_reverse_resource_clamping(
    monkeypatch: pytest.MonkeyPatch,
    field: str,
    value: int,
) -> None:
    _, source, template, target = _pair(monkeypatch, "snes-raw")
    if field == "gold":
        source.canonical["resources"]["gold"] = value
    else:
        source.canonical["resources"]["save_count"] = value
    plan = _plan(source, target, "snes-raw")
    assert any(loss.field == f"canonical.resources.{field}" for loss in plan.losses)
    _assert_rejected(plan, template, "snes-raw")


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize("field", ["gold", "save_count"])
def test_checkpoint_rejects_resource_preservation_even_with_writes(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
    field: str,
) -> None:
    _, source, template, target = _pair(monkeypatch, fmt)
    plan = _plan(source, target, fmt)
    plan = replace(
        plan,
        writes=tuple(write for write in plan.writes if write.planner != "checkpoint"),
        preserved_target_features=(
            PreservedTargetFeature(
                field=f"canonical.resources.{field}",
                class_="preserve_target",
                reason="resource was preserved",
            ),
        ),
    )
    profile = (
        CHRONO_TRIGGER_DS_CATHEDRAL_EXPERIMENTAL
        if fmt == "ds-raw"
        else CHRONO_TRIGGER_SNES_CATHEDRAL_EXPERIMENTAL
    )
    result = apply_cathedral_checkpoint(plan, source=source, target=target, profile=profile)
    _assert_rejected(result, template, fmt)


@pytest.mark.parametrize(
    "fingerprint",
    [
        "233793cb97d0d676b3df0a3ab02bd8d882bb716165869656ee89086603395c7b",
        "9ecb031972de3b68719a76fc69e648f8887f24ffd582f938e7ec2e1dc35e6075",
        "e1e65aafb03a01ea70b247ec9d198523ee53b6f872a0b49959148bc79cb5015e",
    ],
)
def test_superseded_returns_cannot_restore_collected_pickups(
    monkeypatch: pytest.MonkeyPatch,
    fingerprint: str,
) -> None:
    _, source, template, target = _pair(monkeypatch, "snes-raw", post_organ=True)
    state = source.native["source"]["format_specific"]["cathedral_checkpoint"]
    assert isinstance(state, dict)
    # These descendants copied player state while losing collected pickup flags.
    state["fingerprint_sha256"] = fingerprint
    _assert_rejected(_plan(source, target, "snes-raw"), template, "snes-raw")
