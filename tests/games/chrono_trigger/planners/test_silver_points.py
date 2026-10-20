from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest

from games.chrono_trigger.synthetic import ds_slot
from saveconv.core.plans.conversion_plan import ConversionPlan, PlanIssue, PlanLoss
from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_DS_SILVER_POINTS_EXPERIMENTAL,
    CHRONO_TRIGGER_DS_SOURCE_INVENTORY,
    CHRONO_TRIGGER_SNES_SILVER_POINTS_EXPERIMENTAL,
    CHRONO_TRIGGER_SNES_SOURCE_INVENTORY,
    CapabilityProfile,
)
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.checkpoint_state import CATHEDRAL_CHECKPOINT_LAYOUTS
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.ds_to_snes import build_ds_to_snes_plan
from saveconv.games.chrono_trigger.planners.profiled import build_profiled_plan
from saveconv.games.chrono_trigger.planners.silver_points import (
    SILVER_POINTS_REFERENCES,
    apply_silver_points,
)
from saveconv.games.chrono_trigger.silver_points_state import (
    SilverPointsState,
    build_silver_points_state,
)
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter, DsSlotWriterError
from saveconv.games.chrono_trigger.writers.snes_slot_writer import (
    SnesSlotWriter,
    SnesSlotWriterError,
)


def _base(fmt: str, slot: int) -> int:
    return (0x28 if fmt == "ds-raw" else 0) + slot * CATHEDRAL_CHECKPOINT_LAYOUTS[fmt].size


def _decode(raw: bytes, fmt: str, slot: int) -> tuple[bytes, ChronoTriggerIr]:
    if fmt == "ds-raw":
        for index in range(3):
            raw = ds.write_ds_slot_checksum(raw, index)
        adapter = ds.DsSaveAdapter()
        return raw, adapter.extract_ir(adapter.parse(raw), slot)
    raw = snes.write_snes_checksums(raw)
    adapter_snes = snes.SnesSaveAdapter()
    return raw, adapter_snes.extract_ir(adapter_snes.parse(raw), slot)


def _fixture(fmt: str, slot: int, points: int) -> tuple[bytes, ChronoTriggerIr]:
    layout = CATHEDRAL_CHECKPOINT_LAYOUTS[fmt]
    raw = bytearray([0xA5]) * (ds.MIN_FILE_SIZE if fmt == "ds-raw" else snes.FILE_SIZE)
    data = bytearray(layout.size)
    for index in range(7):
        char = layout.character_base + index * layout.character_stride
        level, exp, next_exp, width = (
            (0x19, 0x1C, 0x3A, 4) if fmt == "ds-raw" else (0x12, 0x13, 0x2B, 3)
        )
        data[char + level] = 5
        data[char + exp : char + exp + width] = (240).to_bytes(width, "little")
        data[char + next_exp : char + next_exp + 2] = (160).to_bytes(2, "little")
    names, stride, width = (0xC98, 16, 10) if fmt == "ds-raw" else (0x5B0, 6, 6)
    for index in range(8):
        encoded = b"Hero" + bytes(6) if fmt == "ds-raw" else snes.encode_snes_name("Hero")
        data[names + index * stride : names + index * stride + width] = encoded
    if fmt == "ds-raw":
        data[0xBB4:0xBB8] = bytes((7, 0x50, 1, 0))
        raw[4 : 4 + len(ds.FILE_HEADER_MARKER_BYTES)] = ds.FILE_HEADER_MARKER_BYTES
    else:
        data[0] = 0xD6
        data[0x100] = 1
    data[layout.story] = 8
    data[layout.story + 0x52] = points
    data[layout.map_id : layout.map_id + 4] = bytes((0xF0, 1, 53, 29))
    data[layout.roster : layout.roster + 9] = bytes((0, 1, 128, 128, 128, 128, 128, 128, 128))
    data[layout.joined] = 0xC0
    base = _base(fmt, slot)
    if fmt == "ds-raw":
        data[4:0x28] = ds_slot()[4:0x28]
    raw[base : base + layout.size] = data
    return _decode(bytes(raw), fmt, slot)


def _register(monkeypatch: pytest.MonkeyPatch, ir: ChronoTriggerIr) -> None:
    state = cast(
        SilverPointsState, ir.native["source"]["format_specific"]["silver_points_checkpoint"]
    )
    fmt = ir.meta["source"]["format"]
    monkeypatch.setitem(
        SILVER_POINTS_REFERENCES,
        fmt,
        SILVER_POINTS_REFERENCES[fmt] | {state["fingerprint_sha256"]},
    )


def _pair(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
    points: int = 200,
) -> tuple[bytes, ChronoTriggerIr, bytes, ChronoTriggerIr]:
    other = "snes-raw" if fmt == "ds-raw" else "ds-raw"
    source_raw, source = _fixture(other, 0, points)
    template, target = _fixture(fmt, 2, 15)
    _register(monkeypatch, source)
    _register(monkeypatch, target)
    return source_raw, source, template, target


def _profile(fmt: str, *, ordinary: bool = False) -> CapabilityProfile:
    if ordinary:
        return (
            CHRONO_TRIGGER_DS_SOURCE_INVENTORY
            if fmt == "ds-raw"
            else CHRONO_TRIGGER_SNES_SOURCE_INVENTORY
        )
    return (
        CHRONO_TRIGGER_DS_SILVER_POINTS_EXPERIMENTAL
        if fmt == "ds-raw"
        else CHRONO_TRIGGER_SNES_SILVER_POINTS_EXPERIMENTAL
    )


def _plan(
    source: ChronoTriggerIr,
    target: object,
    fmt: str,
    *,
    ordinary: bool = False,
) -> ConversionPlan:
    build = build_profiled_plan if fmt == "ds-raw" else build_ds_to_snes_plan
    return build(
        source=source,
        source_slot=0,
        target=target,
        target_slot=2,
        profile=_profile(fmt, ordinary=ordinary),
        policy=compatible_policy(),
    )


def _assert_rejected(plan: ConversionPlan, template: bytes, fmt: str) -> None:
    assert any(i.field_group == "silver_points" and i.severity == "error" for i in plan.issues)
    assert any(b.group == "silver_points" for b in plan.blocked_field_groups)
    assert not any(w.planner == "silver_points" for w in plan.writes)
    writer = DsSlotWriter() if fmt == "ds-raw" else SnesSlotWriter()
    error = DsSlotWriterError if fmt == "ds-raw" else SnesSlotWriterError
    with pytest.raises(error, match="error-level"):
        writer.apply_plan(template, plan)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize("points", [0, 15, 185, 190, 195, 200])
def test_silver_points_transfer_owns_only_balance_beyond_ordinary_player_state(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
    points: int,
) -> None:
    _, source, template, target = _pair(monkeypatch, fmt, points)
    ordinary = _plan(source, target, fmt, ordinary=True)
    plan = _plan(source, target, fmt)
    assert not plan.losses and not any(i.severity == "error" for i in plan.issues)
    assert len(plan.writes) == len(ordinary.writes) + 1
    writer = DsSlotWriter() if fmt == "ds-raw" else SnesSlotWriter()
    baseline, output = (writer.apply_plan(template, p) for p in (ordinary, plan))
    base = _base(fmt, 2)
    offset = base + CATHEDRAL_CHECKPOINT_LAYOUTS[fmt].story + 0x52
    checksum = set(range(base, base + 4)) if fmt == "ds-raw" else {0x1FF4, 0x1FF5}
    assert output[offset] == points
    assert len(output) == len(template)
    assert all(
        a == b
        for i, (a, b) in enumerate(zip(baseline, output, strict=True))
        if i not in checksum | {offset}
    )
    assert any(p.field == "canonical.resources.cat_food" for p in plan.preserved_target_features)
    assert not any(
        p.field == "canonical.resources.silver_points" for p in plan.preserved_target_features
    )
    assert plan.preserved_target_features == tuple(
        p
        for p in ordinary.preserved_target_features
        if p.field != "canonical.resources.silver_points"
    )
    assert not any(i.field == "canonical.resources.silver_points" for i in plan.issues)
    parsed = (ds.DsSaveAdapter() if fmt == "ds-raw" else snes.SnesSaveAdapter()).parse(output)
    assert parsed.checksum_status.is_valid()


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_new_balance_fingerprint_does_not_widen_existing_history_fingerprint(fmt: str) -> None:
    raw, before = _fixture(fmt, 0, 0)
    changed = bytearray(raw)
    changed[_base(fmt, 0) + CATHEDRAL_CHECKPOINT_LAYOUTS[fmt].story + 0x52] = 200
    _, after = _decode(bytes(changed), fmt, 0)
    a = before.native["source"]["format_specific"]
    b = after.native["source"]["format_specific"]
    assert a["silver_points_checkpoint"] == b["silver_points_checkpoint"]
    assert a["cathedral_checkpoint"] != b["cathedral_checkpoint"]


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize("side", ["source", "target"])
@pytest.mark.parametrize("points", [201, 255])
def test_out_of_domain_balance_rejects_without_clamping(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
    side: str,
    points: int,
) -> None:
    _, source, template, target = _pair(monkeypatch, fmt)
    (source if side == "source" else target).canonical["resources"]["silver_points"] = points
    _assert_rejected(_plan(source, target, fmt), template, fmt)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
@pytest.mark.parametrize("side", ["source", "target"])
@pytest.mark.parametrize(
    "offset_kind", ["retained", "household", "story", "key", "location", "roster", "joined"]
)
def test_unknown_retained_state_is_not_normalized(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
    side: str,
    offset_kind: str,
) -> None:
    raw, source, template, target = _pair(monkeypatch, fmt)
    other = source.meta["source"]["format"] if side == "source" else fmt
    slot = 0 if side == "source" else 2
    layout = CATHEDRAL_CHECKPOINT_LAYOUTS[other]
    # DS persists scene locals; the SNES probe changes retained opaque padding.
    offset = {
        "retained": 0x28 if other == "ds-raw" else 0x850,
        "household": layout.story + 0x5D,
        "story": layout.story + 0x7C,
        "key": 0xBB6 if other == "ds-raw" else 0x100,
        "location": layout.map_id + 6,
        "roster": layout.roster,
        "joined": layout.joined,
    }[offset_kind]
    changed = bytearray(raw if side == "source" else template)
    changed[_base(other, slot) + offset] ^= 1
    changed_raw, changed_ir = _decode(bytes(changed), other, slot)
    if side == "source":
        source = changed_ir
    else:
        template, target = changed_raw, changed_ir
    _assert_rejected(_plan(source, target, fmt), template, fmt)


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_reviewed_different_trial_history_is_reported_and_target_preserved(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
) -> None:
    raw, source, template, target = _pair(monkeypatch, fmt)
    source_format = source.meta["source"]["format"]
    start = _base(source_format, 0) + CATHEDRAL_CHECKPOINT_LAYOUTS[source_format].story + 0x54
    changed = bytearray(raw)
    changed[start : start + 2] = bytes((5, 0x84))
    _, source = _decode(bytes(changed), source_format, 0)
    _register(monkeypatch, source)
    plan = _plan(source, target, fmt)
    assert not plan.losses and not any(i.severity == "error" for i in plan.issues)
    assert any("source 05 84, template 00 00" in warning for warning in plan.warnings)
    writer = DsSlotWriter() if fmt == "ds-raw" else SnesSlotWriter()
    output = writer.apply_plan(template, plan)
    target_start = _base(fmt, 2) + CATHEDRAL_CHECKPOINT_LAYOUTS[fmt].story + 0x54
    assert output[target_start : target_start + 2] == template[target_start : target_start + 2]


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_even_reviewed_references_cannot_mix_different_households(
    monkeypatch: pytest.MonkeyPatch,
    fmt: str,
) -> None:
    raw, source, template, target = _pair(monkeypatch, fmt)
    other = source.meta["source"]["format"]
    changed = bytearray(raw)
    changed[_base(other, 0) + CATHEDRAL_CHECKPOINT_LAYOUTS[other].story + 0x5D] = 1
    _, source = _decode(bytes(changed), other, 0)
    _register(monkeypatch, source)
    _assert_rejected(_plan(source, target, fmt), template, fmt)


@pytest.mark.parametrize(
    "fault",
    [
        "missing_target",
        "checksum",
        "format",
        "missing_state",
        "malformed_digest",
        "scene",
        "chapter",
        "missing_points",
    ],
)
def test_requires_valid_ordinary_world_source_and_target(
    monkeypatch: pytest.MonkeyPatch,
    fault: str,
) -> None:
    _, source, template, target = _pair(monkeypatch, "ds-raw")
    candidate: object = target
    state = cast(
        dict[str, object], source.native["source"]["format_specific"]["silver_points_checkpoint"]
    )
    if fault == "missing_target":
        candidate = None
    elif fault == "checksum":
        source.meta["checksum_valid"] = False
    elif fault == "format":
        source.meta["source"]["format"] = "ds-raw"
    elif fault == "missing_state":
        source.native["source"]["format_specific"].pop("silver_points_checkpoint")
    elif fault == "malformed_digest":
        state["fingerprint_sha256"] = []
    elif fault in ("scene", "chapter"):
        state["map_id" if fault == "scene" else "story_counter"] = 5
    else:
        source.canonical["resources"]["silver_points"] = None
    _assert_rejected(_plan(source, candidate, "ds-raw"), template, "ds-raw")


@pytest.mark.parametrize("fault", ["timer", "character", "inventory", "loss", "error"])
def test_silver_points_cannot_accompany_partial_player_transfer(
    monkeypatch: pytest.MonkeyPatch,
    fault: str,
) -> None:
    _, source, template, target = _pair(monkeypatch, "ds-raw")
    plan = _plan(source, target, "ds-raw", ordinary=True)
    if fault in ("timer", "character", "inventory"):
        prefix = {
            "timer": "canonical.progress.timer",
            "character": "canonical.characters.",
            "inventory": "canonical.inventory.",
        }[fault]
        victim = next(w for w in plan.writes if w.field.startswith(prefix))
        plan = replace(plan, writes=tuple(w for w in plan.writes if w is not victim))
    elif fault == "loss":
        plan = replace(
            plan,
            losses=(PlanLoss(field="canonical.resources.gold", class_="lossy", reason="overflow"),),
        )
    else:
        plan = replace(
            plan,
            issues=(
                *plan.issues,
                PlanIssue(
                    field_group="resources",
                    field="canonical.resources.silver_points",
                    classification="blocked",
                    severity="error",
                    message="invalid input",
                    default_action="blocked",
                ),
            ),
        )
    rejected = apply_silver_points(plan, source=source, target=target, profile=_profile("ds-raw"))
    _assert_rejected(rejected, template, "ds-raw")


@pytest.mark.parametrize("group", ["checkpoint", "fair_history", "policy"])
def test_silver_points_cannot_be_composed_with_history_advancement(
    monkeypatch: pytest.MonkeyPatch,
    group: str,
) -> None:
    _, source, template, target = _pair(monkeypatch, "ds-raw")
    ordinary = _plan(source, target, "ds-raw", ordinary=True)
    profile = _profile("ds-raw")
    mixed = (
        replace(profile, checkpoint_policy="rescue")
        if group == "policy"
        else replace(
            profile, write_enabled_field_groups=profile.write_enabled_field_groups | {group}
        )
    )
    rejected = apply_silver_points(ordinary, source=source, target=target, profile=mixed)
    _assert_rejected(rejected, template, "ds-raw")


def test_silver_points_state_reuses_strict_slot_validation() -> None:
    with pytest.raises(ValueError, match="unsupported"):
        build_silver_points_state(bytes(0xA00), "unknown")
    with pytest.raises(ValueError, match="expected"):
        build_silver_points_state(bytes(4), "snes-raw")


def test_registered_families_match_reviewed_reference_metadata() -> None:
    path = Path(__file__).resolve().parents[4] / "data/silver_points_transport_model.json"
    model = cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))
    references = cast(list[dict[str, object]], model["references"])
    assert {reference["format"] for reference in references} == set(SILVER_POINTS_REFERENCES)
    for fmt, registered in SILVER_POINTS_REFERENCES.items():
        assert registered == {
            reference["fingerprint_sha256"]
            for reference in references
            if reference["format"] == fmt
        }
    for reference in references:
        assert reference["selected_checksum_valid"] is True
        assert reference["story_counter"] == 8 and reference["map_id"] == 0x1F0
        assert reference["coordinates"] == [53, 29]
        assert reference["roster"] == [0, 1, 128, 128, 128, 128, 128, 128, 128]
        assert reference["joined_mask"] == 0xC0
        assert reference["household"] == {"53": 0, "5D": 0, "5E": 0, "5F": 0}
