from __future__ import annotations

from dataclasses import replace
from typing import TypedDict

import pytest

from saveconv.core.plans.conversion_plan import ConversionPlan, PlanIssue, PlanLoss
from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_DS_HOUSEHOLD_EXPERIMENTAL,
    CHRONO_TRIGGER_DS_SOURCE_INVENTORY,
    CHRONO_TRIGGER_SNES_HOUSEHOLD_EXPERIMENTAL,
    CHRONO_TRIGGER_SNES_SOURCE_INVENTORY,
    CapabilityProfile,
)
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.checkpoint_state import CATHEDRAL_CHECKPOINT_LAYOUTS
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.ds_to_snes import build_ds_to_snes_plan
from saveconv.games.chrono_trigger.planners.household import apply_household
from saveconv.games.chrono_trigger.planners.profiled import build_profiled_plan
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter, DsSlotWriterError
from saveconv.games.chrono_trigger.writers.snes_slot_writer import (
    SnesSlotWriter,
    SnesSlotWriterError,
)

FORMATS = ("ds-raw", "snes-raw")
EVENTS = (0x53, 0x5D, 0x5E, 0x5F)


def _base(fmt: str, slot: int) -> int:
    return (0x28 if fmt == "ds-raw" else 0) + slot * CATHEDRAL_CHECKPOINT_LAYOUTS[fmt].size


def _fixture(
    fmt: str,
    slot: int,
    household: tuple[int, int, int, int] = (0, 0, 0, 0),
    *,
    joined: int = 0xC0,
    map_id: int = 0x1F0,
    events: dict[int, int] | None = None,
    clone_key: bool = False,
) -> tuple[bytes, ChronoTriggerIr]:
    """Build a checksum-valid slot with complete player state and chosen household bytes."""

    layout = CATHEDRAL_CHECKPOINT_LAYOUTS[fmt]
    raw = bytearray([0xA5]) * (ds.MIN_FILE_SIZE if fmt == "ds-raw" else snes.FILE_SIZE)
    data = bytearray(layout.size)
    level, exp, next_exp, width = (
        (0x19, 0x1C, 0x3A, 4) if fmt == "ds-raw" else (0x12, 0x13, 0x2B, 3)
    )
    for index in range(7):
        char = layout.character_base + index * layout.character_stride
        data[char + level] = 5
        data[char + exp : char + exp + width] = (240).to_bytes(width, "little")
        data[char + next_exp : char + next_exp + 2] = (160).to_bytes(2, "little")
    names, stride, name_width = (0xC98, 16, 10) if fmt == "ds-raw" else (0x5B0, 6, 6)
    for index in range(8):
        encoded = b"Hero" + bytes(6) if fmt == "ds-raw" else snes.encode_snes_name("Hero")
        data[names + index * stride : names + index * stride + name_width] = encoded
    if fmt == "ds-raw":
        data[0xBB4:0xBB8] = bytes((7, 0x50, 1, 0))
        if clone_key:
            data[0xBB8:0xBBC] = bytes((0x13, 0x50, 1, 0))
        raw[4 : 4 + len(ds.FILE_HEADER_MARKER_BYTES)] = ds.FILE_HEADER_MARKER_BYTES
    else:
        data[0], data[0x100] = 0xD6, 1
        if clone_key:
            data[1], data[0x101] = 0xE2, 1
    data[layout.story] = 8
    for event, value in zip(EVENTS, household, strict=True):
        data[layout.story + event] = value
    for event, value in (events or {}).items():
        data[layout.story + event] = value
    data[layout.map_id : layout.map_id + 4] = bytes((map_id & 0xFF, map_id >> 8, 53, 29))
    data[layout.roster : layout.roster + 9] = bytes((0, 1, 128, 128, 128, 128, 128, 128, 128))
    data[layout.joined] = joined
    base = _base(fmt, slot)
    raw[base : base + layout.size] = data
    if fmt == "ds-raw":
        for index in range(3):
            raw = bytearray(ds.write_ds_slot_checksum(bytes(raw), index))
        adapter = ds.DsSaveAdapter()
        return bytes(raw), adapter.extract_ir(adapter.parse(bytes(raw)), slot)
    payload = snes.write_snes_checksums(bytes(raw))
    snes_adapter = snes.SnesSaveAdapter()
    return payload, snes_adapter.extract_ir(snes_adapter.parse(payload), slot)


def _other(fmt: str) -> str:
    return "snes-raw" if fmt == "ds-raw" else "ds-raw"


def _profile(fmt: str, *, ordinary: bool = False) -> CapabilityProfile:
    if ordinary:
        return (
            CHRONO_TRIGGER_DS_SOURCE_INVENTORY
            if fmt == "ds-raw"
            else CHRONO_TRIGGER_SNES_SOURCE_INVENTORY
        )
    return (
        CHRONO_TRIGGER_DS_HOUSEHOLD_EXPERIMENTAL
        if fmt == "ds-raw"
        else CHRONO_TRIGGER_SNES_HOUSEHOLD_EXPERIMENTAL
    )


def _plan(
    source: ChronoTriggerIr, target: object, fmt: str, *, ordinary: bool = False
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


def _writer(fmt: str) -> DsSlotWriter | SnesSlotWriter:
    return DsSlotWriter() if fmt == "ds-raw" else SnesSlotWriter()


def _assert_rejected(plan: ConversionPlan, template: bytes, fmt: str, match: str) -> None:
    errors = [i for i in plan.issues if i.field_group == "household" and i.severity == "error"]
    assert len(errors) == 1 and match in errors[0].message
    assert any(b.group == "household" and match in b.reason for b in plan.blocked_field_groups)
    assert not any(w.planner == "household" for w in plan.writes)
    error = DsSlotWriterError if fmt == "ds-raw" else SnesSlotWriterError
    with pytest.raises(error, match="error-level"):
        _writer(fmt).apply_plan(template, plan)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize(
    "household",
    [(0, 0, 0, 0), (0, 1, 1, 200), (1, 0x81, 1, 97), (0, 0x81, 1, 32), (16, 0x83, 3, 0)],
)
def test_household_owns_exactly_four_bytes_beyond_ordinary_player_state(
    fmt: str, household: tuple[int, int, int, int]
) -> None:
    _, source = _fixture(_other(fmt), 0, household)
    template, target = _fixture(fmt, 2, (0, 1, 1, 12))
    ordinary = _plan(source, target, fmt, ordinary=True)
    plan = _plan(source, target, fmt)
    assert not plan.losses and not any(i.severity == "error" for i in plan.issues)
    assert "household" in plan.owned_field_groups
    assert len(plan.writes) == len(ordinary.writes) + 4
    baseline, output = (_writer(fmt).apply_plan(template, p) for p in (ordinary, plan))
    base = _base(fmt, 2)
    story = base + CATHEDRAL_CHECKPOINT_LAYOUTS[fmt].story
    owned = {story + event for event in EVENTS}
    checksum = set(range(base, base + 4)) if fmt == "ds-raw" else {0x1FF4, 0x1FF5}
    assert [output[offset] for offset in sorted(owned)] == list(household)
    assert [baseline[offset] for offset in sorted(owned)] == [0, 1, 1, 12]
    assert len(output) == len(template)
    assert all(
        a == b
        for i, (a, b) in enumerate(zip(baseline, output, strict=True))
        if i not in checksum | owned
    )
    fields = {p.field for p in plan.preserved_target_features}
    assert "canonical.resources.cat_food" not in fields
    assert "canonical.resources.silver_points" in fields
    assert "canonical.progress.story_state.other_flags" in fields
    assert not any(i.field == "canonical.resources.cat_food" for i in plan.issues)
    assert any("gameplay acceptance pending" in warning for warning in plan.warnings)
    parsed = (ds.DsSaveAdapter() if fmt == "ds-raw" else snes.SnesSaveAdapter()).parse(output)
    assert parsed.checksum_status.is_valid()


class _Options(TypedDict, total=False):
    household: tuple[int, int, int, int]
    joined: int
    map_id: int
    events: dict[int, int]
    clone_key: bool


_REJECTIONS: dict[str, tuple[_Options, _Options, str]] = {
    "count_above_16": ({"household": (17, 0x80, 0, 0)}, {}, "cat count 17 exceeds 16"),
    "food_above_200": ({"household": (0, 0, 0, 201)}, {}, "Cat Food 201 exceeds 200"),
    "clone_bit_80": ({"household": (0, 0, 0x80, 0)}, {}, "never-used bit 0x80"),
    "cats_without_won_cat": ({"household": (1, 0x01, 0, 0)}, {}, "without the won-cat flag"),
    "prize_unrecruited": ({"household": (0, 0x04, 0, 0)}, {}, "prize flags belong"),
    "clone_unrecruited": ({"household": (0, 0, 0x41, 0)}, {}, "clone flags belong"),
    "won_cat_one_joined": (
        {"household": (0, 0x81, 0, 0)},
        {"joined": 0x80},
        "at least two joined characters",
    ),
    "source_7c": ({"events": {0x7C: 1}}, {}, "Source has Clone revival-route flags"),
    "source_14f": ({"events": {0x14F: 1}}, {}, "Source has Clone revival-route flags"),
    "template_7c": ({}, {"events": {0x7C: 1}}, "Template has Clone revival-route flags"),
    "template_14f": ({}, {"events": {0x14F: 1}}, "Template has Clone revival-route flags"),
    "source_clone_key": ({"clone_key": True}, {}, "Source holds the Clone key"),
    "template_clone_key": ({}, {"clone_key": True}, "Template holds the Clone key"),
    "template_leene_square": ({}, {"map_id": 0x05}, "fair map 0x5"),
    "template_fair_1b2": ({}, {"map_id": 0x1B2}, "fair map 0x1B2"),
    "template_fair_1b7": ({}, {"map_id": 0x1B7}, "fair map 0x1B7"),
}


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("guard", sorted(_REJECTIONS))
def test_each_household_guard_rejects_the_conversion(fmt: str, guard: str) -> None:
    source_options, target_options, message = _REJECTIONS[guard]
    _, source = _fixture(_other(fmt), 0, **source_options)
    template, target = _fixture(fmt, 2, **target_options)
    _assert_rejected(_plan(source, target, fmt), template, fmt, message)


@pytest.mark.parametrize("fmt", FORMATS)
def test_clone_route_flags_need_their_own_bit(fmt: str) -> None:
    _, source = _fixture(_other(fmt), 0, events={0x7C: 0xFE, 0x14F: 0xFE})
    _, target = _fixture(fmt, 2)
    assert "household" in _plan(source, target, fmt).owned_field_groups


@pytest.mark.parametrize("group", ["silver_points", "fair_history", "checkpoint", "policy"])
def test_household_cannot_be_combined_with_other_history_profiles(group: str) -> None:
    _, source = _fixture("snes-raw", 0, (0, 1, 1, 200))
    template, target = _fixture("ds-raw", 2)
    ordinary = _plan(source, target, "ds-raw", ordinary=True)
    profile = _profile("ds-raw")
    mixed = (
        replace(profile, checkpoint_policy="cathedral")
        if group == "policy"
        else replace(
            profile, write_enabled_field_groups=profile.write_enabled_field_groups | {group}
        )
    )
    rejected = apply_household(ordinary, source=source, target=target, profile=mixed)
    _assert_rejected(rejected, template, "ds-raw", "cannot be combined")


@pytest.mark.parametrize("fault", ["missing_target", "checksum", "format", "missing_state"])
def test_requires_checksum_valid_slots_of_both_formats(fault: str) -> None:
    _, source = _fixture("snes-raw", 0)
    template, target = _fixture("ds-raw", 2)
    candidate: object = target
    if fault == "missing_target":
        candidate = None
    elif fault == "checksum":
        target.meta["checksum_valid"] = False
    elif fault == "format":
        source.meta["source"]["format"] = "ds-raw"
    else:
        source.native["source"]["format_specific"].pop("household_state")
    _assert_rejected(_plan(source, candidate, "ds-raw"), template, "ds-raw", "checksum-valid")


@pytest.mark.parametrize("fault", ["timer", "character", "inventory", "loss", "error"])
def test_household_cannot_accompany_partial_player_transfer(fault: str) -> None:
    _, source = _fixture("snes-raw", 0, (0, 1, 1, 200))
    template, target = _fixture("ds-raw", 2)
    plan = _plan(source, target, "ds-raw", ordinary=True)
    message = "player"
    if fault in ("timer", "character", "inventory"):
        prefix = {
            "timer": "canonical.progress.timer",
            "character": "canonical.characters.",
            "inventory": "canonical.inventory.",
        }[fault]
        victim = next(w for w in plan.writes if w.field.startswith(prefix))
        plan = replace(plan, writes=tuple(w for w in plan.writes if w is not victim))
        message = {"timer": "player", "character": "complete", "inventory": "inventory"}[fault]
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
                    field="canonical.resources.gold",
                    classification="blocked",
                    severity="error",
                    message="invalid input",
                    default_action="blocked",
                ),
            ),
        )
    rejected = apply_household(plan, source=source, target=target, profile=_profile("ds-raw"))
    assert not any(w.planner == "household" for w in rejected.writes)
    assert any(
        b.group == "household" and message in b.reason for b in rejected.blocked_field_groups
    )
    with pytest.raises(DsSlotWriterError, match="error-level"):
        DsSlotWriter().apply_plan(template, rejected)
