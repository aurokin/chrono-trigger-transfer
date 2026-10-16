"""Shared identity and resolved-output checks for separate recorded quest returns.

Families declare their own event and item ownership. These checks do not admit
an event counter or widen the packaged story window.
"""

from __future__ import annotations

from typing import Final

from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.core.sidecars.document import SidecarExport, SidecarStory
from saveconv.games.chrono_trigger.story_report import STORY_PLANNERS
from saveconv.games.chrono_trigger.story_state import (
    DS_ENTRANCE_OFFSET,
    EVENTS_OFFSET,
    LOCATION_OFFSETS,
    StoryFormat,
    StoryRecord,
    world_save_problems,
)

_PROFILES: Final[dict[StoryFormat, str]] = {
    "ds-raw": "chrono_trigger.ds.story_crossing_experimental",
    "snes-raw": "chrono_trigger.snes.story_crossing_experimental",
}
_EXPORT_FORMATS: Final[dict[StoryFormat, tuple[str, ...]]] = {
    "ds-raw": ("ds-raw", "ds-dsv"),
    "snes-raw": ("snes-raw",),
}
_STORY = "canonical.progress.story_state"


def context_failures(
    plan: ConversionPlan,
    baseline: SidecarStory,
    export: SidecarExport | None,
    source_format: StoryFormat,
    template_format: StoryFormat,
    *,
    family: str,
) -> list[str]:
    """Bind the return direction, selected slots and supported profile identities."""
    if export is None:
        return [f"{family} return requires the sidecar export context"]
    expected = _PROFILES[source_format]
    identity = (
        export.game == plan.meta.game == "chrono-trigger",
        source_format != template_format,
        plan.meta.source_format == source_format,
        plan.meta.target_format == template_format,
        plan.meta.target_profile == _PROFILES[template_format],
        export.source_format in _EXPORT_FORMATS[template_format],
        export.target_format in _EXPORT_FORMATS[source_format],
        export.source_slot == plan.meta.target_slot,
        export.target_slot == plan.meta.source_slot,
        export.target_profile == expected,
        baseline.profile_id == expected,
    )
    return (
        [] if all(identity) else [f"{family} sidecar export direction, slots or profile mismatch"]
    )


def _expected_writes(
    source: StoryRecord,
    fmt: StoryFormat,
    event_values: tuple[tuple[int, int], ...],
) -> set[tuple[str, int, int, str, int]]:
    expected = {
        (f"{_STORY}.events[0x{index:03X}]", EVENTS_OFFSET[fmt] + index, 1, "u8", value)
        for index, value in event_values
    }
    for number, (base, location) in enumerate(
        zip(LOCATION_OFFSETS[fmt], source.locations, strict=True)
    ):
        field = f"canonical.progress.locations[{number}]"
        expected.add((f"{field}.map_id", base, 2, "u16le", location.map_id))
        for offset, name in enumerate(("x", "y", "facing"), 2):
            expected.add((f"{field}.{name}", base + offset, 1, "u8", location[offset - 1]))
    if fmt == "ds-raw":
        for index, value in enumerate((source.locations[0].x, source.locations[0].y)):
            name = "x" if index == 0 else "y"
            expected.add(
                (
                    f"canonical.progress.ds_world.entrance_{name}8",
                    DS_ENTRANCE_OFFSET + index * 2,
                    2,
                    "u16le",
                    value * 8,
                )
            )
    return expected


def owned_write_failures(
    plan: ConversionPlan,
    source: StoryRecord,
    fmt: StoryFormat,
    event_values: tuple[tuple[int, int], ...],
    *,
    family: str,
) -> list[str]:
    """Require the explicit event/location unit before judging actual output bytes."""
    expected = _expected_writes(source, fmt, event_values)
    writes = [write for write in plan.writes if write.planner in STORY_PLANNERS]
    actual = {(w.field, w.offset, w.length, w.encoding, w.value_preview) for w in writes}
    if (
        actual != expected
        or len(writes) != len(expected)
        or any(w.space != "slot" or type(w.value_preview) is not int for w in writes)
    ):
        return [f"{family} planned output lacks the exact owned event/location write unit"]
    if _has_overlap(plan, expected):
        return [f"{family} planned output has overlapping event/location ownership"]
    return []


def _has_overlap(plan: ConversionPlan, expected: set[tuple[str, int, int, str, int]]) -> bool:
    owned = {
        byte for _, offset, length, _, _ in expected for byte in range(offset, offset + length)
    }
    return any(
        write.planner not in STORY_PLANNERS
        and write.space == "slot"
        and any(byte in owned for byte in range(write.offset, write.offset + write.length))
        for write in plan.writes
    )


def output_story_failures(
    output: StoryRecord,
    source: StoryRecord,
    template: StoryRecord,
    *,
    family: str,
) -> list[str]:
    """Keep membership, keys and DS world modes outside the quest return's ownership."""
    reasons: list[str] = []
    if output.events != source.events or output.locations != source.locations:
        reasons.append(f"{family} planned output events or all three locations differ from source")
    if world_save_problems(output):
        reasons.append(f"{family} planned output fails the world-save test")
    if (output.roster, output.joined, output.keys) != (
        template.roster,
        template.joined,
        template.keys,
    ):
        reasons.append(f"{family} planned output changed target roster, joined mask or keys")
    if template.ds_world and (
        not output.ds_world or output.ds_world.modes != template.ds_world.modes
    ):
        reasons.append(f"{family} planned output changed target-owned DS world modes")
    return reasons
