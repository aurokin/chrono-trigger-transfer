"""Isolated summit return: exact sidecar-backed 5D/60/5D ownership.

This family has its own guards; the Tata tail and packaged window masks are
unchanged. Native controls inform the mechanism, not converted gameplay acceptance.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanAssumption,
    PreservedTargetFeature,
)
from saveconv.core.sidecars.document import SidecarExport, SidecarStory
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.inventory_state import inspect_inventory
from saveconv.games.chrono_trigger.planners import return_guards
from saveconv.games.chrono_trigger.planners.story_crossing import crossing_plan
from saveconv.games.chrono_trigger.story_report import StoryReportPayload
from saveconv.games.chrono_trigger.story_state import (
    EVENTS_OFFSET,
    EXCLUDED_EVENTS,
    Location,
    StoryFormat,
    StoryRecord,
    extract_story_record,
    record_from_regions,
    world_save_problems,
)

_EVENTS: Final[tuple[tuple[int, int, int], ...]] = (
    (0x000, 0x5D, 0x60),
    (0x074, 0x00, 0x03),
    (0x0F3, 0x00, 0x20),
    (0x1F3, 0x00, 0x10),
)
_STORY = "canonical.progress.story_state"
_CONTRACT_FIELD = f"{_STORY}.summit_return_contract"
_CONTRACT = "separate-sidecar-5D-60-5D"
_RULE = (
    "Separate sidecar-backed summit 5D/60/5D contract: the resolved plan checks "
    "export direction and both slots, exact origin/fork, four event changes, one "
    "unequipped bag Bent Sword, loss-free player transfer and exact location/output "
    "coupling. Stage 3b is the existing report serialization category, not a broader "
    "window admission. Converted gameplay acceptance remains pending."
)
_ENDPOINT: Final[tuple[Location, Location, Location]] = (
    Location(0x1F1, 49, 74, 1),
    Location(0x097, 8, 0, 1),
    Location(0x097, 5, 27, 4),
)
_TATA_FIELDS: Final[tuple[Location, Location]] = (
    Location(0x091, 20, 31, 0),
    Location(0x091, 19, 30, 0),
)
_TATA_WORLDS: Final[tuple[Location, ...]] = (
    Location(0x1F1, 53, 73, 1),
    Location(0x1F1, 54, 74, 1),
)


def candidate(source: StoryRecord, template: StoryRecord) -> bool:
    """Dispatch only the proposed return; other counter-60 shapes stay unsupported."""
    return source.events[0] == 0x60 and template.events[0] == 0x5D


def context_failures(
    plan: ConversionPlan,
    baseline: SidecarStory,
    export: SidecarExport | None,
    source_format: StoryFormat,
    template_format: StoryFormat,
) -> list[str]:
    """A bare story payload cannot certify the export direction and both slots."""
    return return_guards.context_failures(
        plan, baseline, export, source_format, template_format, family="summit"
    )


def role_failures(
    hop: tuple[StoryRecord, StoryRecord, StoryRecord], baseline: SidecarStory
) -> list[str]:
    ancestor, source, template = hop
    try:
        origin = record_from_regions(baseline.origin, template.format_id)
    except ValueError:
        return ["summit origin does not match the target platform"]
    reasons = _world_failures((ancestor, source, template, origin))
    if origin != template:
        reasons.append("summit origin story differs from the target template")
    reasons.extend(_location_failures(ancestor, source, template, origin))
    reasons.extend(_event_failures(ancestor, source, template, origin))
    reasons.extend(_membership_failures(ancestor, source, template, origin))
    return reasons


def _location_failures(
    ancestor: StoryRecord, source: StoryRecord, template: StoryRecord, origin: StoryRecord
) -> list[str]:
    reasons: list[str] = []
    if source.locations != _ENDPOINT:
        reasons.append("summit source must hold the exact recorded three endpoint tuples")
    if any(
        record.locations[0] not in _TATA_WORLDS or record.locations[1:] != _TATA_FIELDS
        for record in (ancestor, origin, template)
    ):
        reasons.append("summit pre-summit roles must hold the recorded Tata world and field tuples")
    if ancestor.locations != template.locations:
        reasons.append("summit ancestor location differs from the recorded origin")
    return reasons


def _event_failures(
    ancestor: StoryRecord, source: StoryRecord, template: StoryRecord, origin: StoryRecord
) -> list[str]:
    reasons: list[str] = []
    if template.events != ancestor.events:
        reasons.append("summit ancestor and original template story events differ")
    for record in (ancestor, template, origin):
        if any(record.events[index] != before for index, before, _ in _EVENTS):
            reasons.append("summit requires exact pre-summit 5D ancestor, origin and template")
    expected = bytearray(ancestor.events)
    for index, _, after in _EVENTS:
        expected[index] = after
    if source.events != bytes(expected):
        reasons.append("summit source must have exactly the four recorded event changes")
    return reasons


def _membership_failures(
    ancestor: StoryRecord, source: StoryRecord, template: StoryRecord, origin: StoryRecord
) -> list[str]:
    reasons: list[str] = []
    for record in (source, template, origin):
        if (record.roster, record.joined, record.keys) != (
            ancestor.roster,
            ancestor.joined,
            ancestor.keys,
        ):
            reasons.append("summit roster, joined mask or key items changed")
    return reasons


def _world_failures(records: tuple[StoryRecord, ...]) -> list[str]:
    reasons: list[str] = []
    for label, record in zip(("ancestor", "source", "template", "origin"), records, strict=True):
        problems = world_save_problems(record)
        if record.locations[0].map_id != 0x1F1 or problems:
            reasons.append(f"summit {label} must be a valid 1F1 world save: {'; '.join(problems)}")
        if record.events[0x007]:
            reasons.append(f"summit {label} optional chest byte 007 must be zero")
        if record.inventory_errors:
            reasons.append(f"summit {label} inventory is ambiguous")
    return reasons


def _equipped(slot: bytes, fmt: StoryFormat) -> bool:
    characters = (
        ds.decode_character_status_blocks(slot)
        if fmt == "ds-raw"
        else snes.decode_character_stats(slot)
    )
    return any(
        character.equipment is None or 0x50 in character.equipment.values()
        for character in characters.values()
    )


def item_failures(source_slot: bytes, template_slot: bytes, source: StoryRecord) -> list[str]:
    """The ordinary player plan carries the one bag award; it never adds or unions it."""
    target_format: StoryFormat = "snes-raw" if source.format_id == "ds-raw" else "ds-raw"
    return [
        *_item_failures("source", source_slot, source.format_id, 1),
        *_item_failures("template", template_slot, target_format, 0),
    ]


def _item_failures(label: str, slot: bytes, fmt: StoryFormat, count: int) -> list[str]:
    inventory = inspect_inventory(slot, fmt)
    awards = [item["count"] for item in inventory["ordinary"] if item["item_id"] == 0x50]
    if inventory["errors"] or sum(awards) != count or _equipped(slot, fmt):
        return [f"summit {label} requires bag Bent Sword count {count}, none equipped"]
    return []


def build_plan(
    plan: ConversionPlan, source: StoryRecord, template: StoryRecord, template_slot: bytes
) -> ConversionPlan:
    writes = tuple(
        PatchWrite(
            space="slot",
            field=f"{_STORY}.events[0x{index:03X}]",
            offset=EVENTS_OFFSET[template.format_id] + index,
            length=1,
            encoding="u8",
            planner="story_history",
            value_preview=after,
        )
        for index, _, after in _EVENTS
    )
    planned = replace(
        plan,
        owned_field_groups=(*plan.owned_field_groups, "story_history"),
        writes=(*plan.writes, *writes),
        issues=tuple(issue for issue in plan.issues if issue.field != _STORY),
        preserved_target_features=(
            *(feature for feature in plan.preserved_target_features if feature.field != _STORY),
            PreservedTargetFeature(
                field=f"{_STORY}.other_flags",
                class_="preserve_target",
                reason="Summit return owns only counter, Gauntlet, boss and wind event bytes; "
                "excluded scratch and other story bytes stay target-owned",
            ),
        ),
        warnings=(
            *plan.warnings,
            "Experimental separate summit return: converted gameplay "
            "acceptance pending; not a general stage-3c window",
        ),
    )
    return crossing_plan(planned, source, template, None, template_slot)


def output_failures(
    plan: ConversionPlan,
    hop: tuple[StoryRecord, StoryRecord, StoryRecord],
    source_slot: bytes,
    template_slot: bytes,
) -> list[str]:
    """Judge actual planned event/location/bag/equipment bytes, including other planners."""
    _, source, template = hop
    ownership = return_guards.owned_write_failures(
        plan,
        source,
        template.format_id,
        tuple((index, after) for index, _, after in _EVENTS),
        family="summit",
    )
    if ownership:
        return ownership
    output = bytearray(template_slot)
    for write in plan.writes:
        if isinstance(write.value_preview, int):
            output[write.offset : write.offset + write.length] = write.value_preview.to_bytes(
                write.length, "little"
            )
    slot = bytes(output)
    record = extract_story_record(slot, template.format_id)
    reasons = return_guards.output_story_failures(record, source, template, family="summit")
    reasons.extend(_item_failures("output", slot, template.format_id, 1))
    source_bag = inspect_inventory(source_slot, source.format_id)["ordinary"]
    output_bag = inspect_inventory(slot, template.format_id)["ordinary"]
    if sorted((i["item_id"], i["count"]) for i in source_bag) != sorted(
        (i["item_id"], i["count"]) for i in output_bag
    ):
        reasons.append("summit planned output ordinary bag differs from the source")
    base = EVENTS_OFFSET[template.format_id]
    if any(slot[base + index] != template_slot[base + index] for index in EXCLUDED_EVENTS):
        reasons.append("summit planned output changed target-owned excluded events")
    return reasons


def label_plan(plan: ConversionPlan) -> ConversionPlan:
    """Record dispatch into the separate contract; this label alone asserts no pass."""
    return replace(
        plan,
        assumptions=(
            *plan.assumptions,
            PlanAssumption(
                field=_CONTRACT_FIELD,
                class_="derived",
                reason=_RULE,
                chosen_value=_CONTRACT,
            ),
        ),
    )


def annotate_report(report: StoryReportPayload, plan: ConversionPlan) -> StoryReportPayload:
    """Use the actual guarded plan decision, not the generic table or counter alone."""
    if not any(
        a.field == _CONTRACT_FIELD and a.chosen_value == _CONTRACT for a in plan.assumptions
    ):
        return report
    reasons = [issue.message for issue in plan.issues if issue.severity == "error"]
    delta = report["delta"].copy()
    delta["verdict_rule"] = _RULE
    delta["verdict"] = "rejected" if reasons else "admissible"
    delta["reasons"] = reasons
    delta["reason"] = (
        "Separate summit contract refused"
        if reasons
        else ("Separate summit guards passed; converted gameplay acceptance pending")
    )
    if not reasons:
        delta["events"] = [
            {
                **event,
                "admission": "admitted",
                "reason": "Owned by the separately validated "
                "summit contract; no packaged-table or general window expansion",
            }
            for event in delta["events"]
        ]
    return {**report, "delta": delta}
