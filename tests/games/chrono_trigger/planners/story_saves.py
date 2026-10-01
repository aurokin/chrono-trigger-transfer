"""Synthetic, checksum-valid story saves and plan checks shared by the story planner tests.

Moved from test_story_history.py so that the stage-2a crossing tests reuse the same slots.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.core.sidecars.document import SidecarStory
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.checkpoint_state import CATHEDRAL_CHECKPOINT_LAYOUTS
from saveconv.games.chrono_trigger.story_report import build_story_export
from saveconv.games.chrono_trigger.story_state import StoryFormat
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter, DsSlotWriterError
from saveconv.games.chrono_trigger.writers.snes_slot_writer import (
    SnesSlotWriter,
    SnesSlotWriterError,
)

FORMATS: tuple[StoryFormat, ...] = ("ds-raw", "snes-raw")
ROSTER = bytes.fromhex("00 02 01 84 81 80 80 80 80")
_COUNTER = {0x000: 0x21}
SOURCE_SLOT, TEMPLATE_SLOT = 0, 2


class Save:
    """One checksum-valid synthetic save, its decoded IR and the selected slot's bytes."""

    fmt: StoryFormat

    def __init__(self, raw: bytes, fmt: StoryFormat, slot: int) -> None:
        if fmt == "ds-raw":
            for index in range(3):
                raw = ds.write_ds_slot_checksum(raw, index)
            ds_adapter = ds.DsSaveAdapter()
            self.ir = ds_adapter.extract_ir(ds_adapter.parse(raw), slot)
            self.slot = ds.extract_slots(raw)[slot].data
        else:
            raw = snes.write_snes_checksums(raw)
            snes_adapter = snes.SnesSaveAdapter()
            self.ir = snes_adapter.extract_ir(snes_adapter.parse(raw), slot)
            self.slot = snes.extract_slots(raw)[slot].data
        self.raw = raw
        self.fmt = fmt


def other(fmt: StoryFormat) -> StoryFormat:
    return "snes-raw" if fmt == "ds-raw" else "ds-raw"


def slot_base(fmt: StoryFormat, slot: int) -> int:
    return (ds.SLOT_BASE if fmt == "ds-raw" else 0) + slot * CATHEDRAL_CHECKPOINT_LAYOUTS[fmt].size


def _slot_data(
    fmt: StoryFormat,
    *,
    events: dict[int, int],
    map_id: int,
    roster: bytes,
    joined: int,
    key_count: int,
    entrance_x8: int | None,
    tonics: int,
) -> bytearray:
    """A world save at (35,26) that passes the complete player-state plan (cf. test_cat_candy)."""

    layout = CATHEDRAL_CHECKPOINT_LAYOUTS[fmt]
    data = bytearray([0xA5]) * layout.size
    for start, end in layout.variable_ranges:
        data[start:end] = bytes(end - start)
    for index in range(7):
        char = layout.character_base + index * layout.character_stride
        for start, end in layout.character_ranges:
            data[char + start : char + end] = bytes(end - start)
        level, exp, next_exp, width = (
            (0x19, 0x1C, 0x3A, 4) if fmt == "ds-raw" else (0x12, 0x13, 0x2B, 3)
        )
        data[char + level] = 5
        data[char + exp : char + exp + width] = (240).to_bytes(width, "little")
        data[char + next_exp : char + next_exp + 2] = (160).to_bytes(2, "little")
    names, stride, name_width = (0xC98, 16, 10) if fmt == "ds-raw" else (0x5B0, 6, 6)
    for index in range(8):
        encoded = b"Hero" + bytes(6) if fmt == "ds-raw" else snes.encode_snes_name("Hero")
        data[names + index * stride : names + index * stride + name_width] = encoded
    bag_start, bag_end = (0x6FC, 0xC68) if fmt == "ds-raw" else (0, 0x200)
    data[bag_start:bag_end] = bytes(bag_end - bag_start)
    if fmt == "ds-raw":
        data[0xBB4:0xBB8] = bytes((7, 0x50, key_count, 0))
        if tonics:
            data[0xB08:0xB0C] = bytes((0x01, 0x40, tonics, 0))  # DS 0x4001 = SNES 0xBD
        data[0x2052:0x2054] = (35 * 8 if entrance_x8 is None else entrance_x8).to_bytes(2, "little")
        data[0x2054:0x2056] = (26 * 8).to_bytes(2, "little")
        data[0x204A], data[0x2050], data[0x2129] = 5, 0, 0
    else:
        data[0], data[0x100] = 0xD6, key_count
        if tonics:
            data[1], data[0x101] = 0xBD, tonics
    data[layout.story : layout.story + 512] = bytes(512)
    for index, value in (_COUNTER | events).items():
        data[layout.story + index] = value
    data[layout.map_id : layout.map_id + 4] = bytes((map_id & 0xFF, map_id >> 8, 35, 26))
    data[layout.roster : layout.roster + 9] = roster
    data[layout.joined] = joined
    return data


def save(
    fmt: StoryFormat,
    slot: int,
    events: dict[int, int] | None = None,
    *,
    map_id: int = 0x1F1,
    roster: bytes = ROSTER,
    joined: int = 0xE8,
    key_count: int = 1,
    entrance_x8: int | None = None,
    tonics: int = 0,
) -> Save:
    raw = bytearray([0xA5]) * (ds.MIN_FILE_SIZE if fmt == "ds-raw" else snes.FILE_SIZE)
    base = slot_base(fmt, slot)
    data = _slot_data(
        fmt,
        events=events or {},
        map_id=map_id,
        roster=roster,
        joined=joined,
        key_count=key_count,
        entrance_x8=entrance_x8,
        tonics=tonics,
    )
    raw[base : base + len(data)] = data
    if fmt == "ds-raw":
        raw[4 : 4 + len(ds.FILE_HEADER_MARKER_BYTES)] = ds.FILE_HEADER_MARKER_BYTES
    return Save(bytes(raw), fmt, slot)


def story_baseline(
    origin: Save,
    ancestor: Save,
    profile_id: str | None = "chrono_trigger.x.story_history_experimental",
) -> SidecarStory:
    """The sidecar story a story_history hop from ``origin`` to ``ancestor`` would write."""

    story = build_story_export(
        source_slot=origin.slot,
        source_format=origin.fmt,
        output_slot=ancestor.slot,
        output_format=ancestor.fmt,
        profile_id="unused",
    )
    return replace(story, profile_id=profile_id)


def story_error(plan: ConversionPlan) -> str:
    issues = [i for i in plan.issues if i.field_group == "story_history" and i.severity == "error"]
    assert len(issues) == 1
    assert [b.reason for b in plan.blocked_field_groups if b.group == "story_history"] == [
        issues[0].message
    ]
    return issues[0].message


def assert_rejected(plan: ConversionPlan, template: Save, *expected: str) -> None:
    message = story_error(plan)
    for reason in expected:
        assert reason in message
    assert not any(write.planner == "story_history" for write in plan.writes)
    if template.fmt == "ds-raw":
        with pytest.raises(DsSlotWriterError, match="error-level"):
            DsSlotWriter().apply_plan(template.raw, plan)
    else:
        with pytest.raises(SnesSlotWriterError, match="error-level"):
            SnesSlotWriter().apply_plan(template.raw, plan)


def write_checked(plan: ConversionPlan, template: Save) -> bytes:
    """Apply the plan and check that only declared bytes and the checksum changed."""

    assert not any(issue.severity == "error" for issue in plan.issues)
    base = slot_base(template.fmt, TEMPLATE_SLOT)
    if template.fmt == "ds-raw":
        output = DsSlotWriter().apply_plan(template.raw, plan)
        allowed = set(range(base, base + ds.CHECKSUM_SIZE))
    else:
        output = SnesSlotWriter().apply_plan(template.raw, plan)
        allowed = set(range(0x1FF4, 0x1FF6))
    for write in plan.writes:
        allowed.update(range(base + write.offset, base + write.offset + write.length))
    assert all(
        a == b
        for i, (a, b) in enumerate(zip(template.raw, output, strict=True))
        if i not in allowed
    )
    return output
