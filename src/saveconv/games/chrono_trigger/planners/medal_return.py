"""Separate recorded Hero Medal return; native controls are not converted acceptance."""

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

_FAMILY = "Hero Medal"
_STORY = "canonical.progress.story_state"
_CONTRACT_FIELD = f"{_STORY}.hero_medal_return_contract"
_CONTRACT = "separate-sidecar-60-66-60"
_RULE = (
    "Separate sidecar-backed Hero Medal 60/66/60 contract: exact origin/export, "
    "one counter change, recorded locations, one unequipped Medal and retained "
    "Bent Sword, loss-free player transfer and resolved output coupling. "
    "Converted gameplay acceptance remains pending."
)
_BEFORE: Final[tuple[Location, Location, Location]] = (
    Location(0x1F1, 49, 74, 1),
    Location(0x097, 8, 0, 1),
    Location(0x097, 5, 27, 4),
)
_AFTER: Final[tuple[Location, Location, Location]] = (
    Location(0x1F1, 51, 110, 0),
    Location(0x098, 41, 46, 0),
    Location(0x098, 42, 44, 4),
)


def candidate(source: StoryRecord, template: StoryRecord) -> bool:
    """Dispatch the exact counter pair to guards, never to the packaged window."""
    return source.events[0] == 0x66 and template.events[0] == 0x60


def context_failures(
    plan: ConversionPlan,
    baseline: SidecarStory,
    export: SidecarExport | None,
    source_format: StoryFormat,
    template_format: StoryFormat,
) -> list[str]:
    """Require both slot identities and the direction of the preceding export."""
    return return_guards.context_failures(
        plan, baseline, export, source_format, template_format, family=_FAMILY
    )


def role_failures(
    hop: tuple[StoryRecord, StoryRecord, StoryRecord], baseline: SidecarStory
) -> list[str]:
    ancestor, source, template = hop
    try:
        origin = record_from_regions(baseline.origin, template.format_id)
    except ValueError:
        return ["Hero Medal origin does not match the target platform"]
    reasons: list[str] = []
    if origin != template:
        reasons.append("Hero Medal origin story differs from the target template")
    for label, record in zip(
        ("ancestor", "source", "template", "origin"),
        (ancestor, source, template, origin),
        strict=True,
    ):
        if world_save_problems(record):
            reasons.append(f"Hero Medal {label} must be a valid world save")
        if record.events[7] or record.inventory_errors:
            reasons.append(f"Hero Medal {label} optional history or ambiguous inventory")
        locations = _AFTER if label == "source" else _BEFORE
        if record.locations != locations:
            reasons.append(f"Hero Medal {label} lacks the exact recorded three location tuples")
        if (record.roster, record.joined, record.keys) != (
            ancestor.roster,
            ancestor.joined,
            ancestor.keys,
        ):
            reasons.append(f"Hero Medal {label} roster, joined mask or key items changed")
    if ancestor.events[0] != 0x60 or template.events != ancestor.events:
        reasons.append("Hero Medal requires matching counter60 ancestor and original template")
    expected = bytearray(ancestor.events)
    expected[0] = 0x66
    if source.events != bytes(expected):
        reasons.append("Hero Medal source must have exactly the counter60 to66 event change")
    return reasons


def _item_failures(label: str, slot: bytes, fmt: StoryFormat, medal_count: int) -> list[str]:
    inventory = inspect_inventory(slot, fmt)
    bag = {item["item_id"]: item["count"] for item in inventory["ordinary"]}
    characters = (
        ds.decode_character_status_blocks(slot)
        if fmt == "ds-raw"
        else snes.decode_character_stats(slot)
    )
    # Equipment retains native IDs, whereas inspect_inventory returns common IDs.
    forbidden = (0x50, 0x301F) if fmt == "ds-raw" else (0x50, 0xB3)
    equipped = any(
        character.equipment is None
        or any(item in character.equipment.values() for item in forbidden)
        for character in characters.values()
    )
    if inventory["errors"] or bag.get(0xB3, 0) != medal_count or bag.get(0x50, 0) != 1 or equipped:
        return [
            f"Hero Medal {label} requires bag Medal count {medal_count} and Bent Sword count1, "
            "none equipped"
        ]
    return []


def item_failures(source_slot: bytes, template_slot: bytes, source: StoryRecord) -> list[str]:
    target_format: StoryFormat = "snes-raw" if source.format_id == "ds-raw" else "ds-raw"
    return [
        *_item_failures("source", source_slot, source.format_id, 1),
        *_item_failures("template", template_slot, target_format, 0),
    ]


def build_plan(
    plan: ConversionPlan, source: StoryRecord, template: StoryRecord, template_slot: bytes
) -> ConversionPlan:
    """The ordinary inventory planner transports the award; story owns only counter/location."""
    write = PatchWrite(
        space="slot",
        field=f"{_STORY}.events[0x000]",
        offset=EVENTS_OFFSET[template.format_id],
        length=1,
        encoding="u8",
        planner="story_history",
        value_preview=0x66,
    )
    planned = replace(
        plan,
        owned_field_groups=(*plan.owned_field_groups, "story_history"),
        writes=(*plan.writes, write),
        issues=tuple(issue for issue in plan.issues if issue.field != _STORY),
        preserved_target_features=(
            *(feature for feature in plan.preserved_target_features if feature.field != _STORY),
            PreservedTargetFeature(
                field=f"{_STORY}.other_flags",
                class_="preserve_target",
                reason="Hero Medal return owns only counter000; every other story byte stays "
                "target-owned",
            ),
        ),
        warnings=(*plan.warnings, "Experimental separate Hero Medal return: gameplay pending"),
    )
    return crossing_plan(planned, source, template, None, template_slot)


def output_failures(
    plan: ConversionPlan,
    hop: tuple[StoryRecord, StoryRecord, StoryRecord],
    source_slot: bytes,
    template_slot: bytes,
) -> list[str]:
    """Validate explicit ownership and the resolved output before any writer runs."""
    _, source, template = hop
    ownership = return_guards.owned_write_failures(
        plan, source, template.format_id, ((0, 0x66),), family=_FAMILY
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
    reasons = return_guards.output_story_failures(record, source, template, family=_FAMILY)
    reasons.extend(_item_failures("output", slot, template.format_id, 1))
    source_bag = inspect_inventory(source_slot, source.format_id)["ordinary"]
    output_bag = inspect_inventory(slot, template.format_id)["ordinary"]
    if sorted((i["item_id"], i["count"]) for i in source_bag) != sorted(
        (i["item_id"], i["count"]) for i in output_bag
    ):
        reasons.append("Hero Medal planned output ordinary bag differs from the source")
    base = EVENTS_OFFSET[template.format_id]
    if any(slot[base + index] != template_slot[base + index] for index in EXCLUDED_EVENTS):
        reasons.append("Hero Medal planned output changed target-owned excluded events")
    return reasons


def label_plan(plan: ConversionPlan) -> ConversionPlan:
    return replace(
        plan,
        assumptions=(
            *plan.assumptions,
            PlanAssumption(_CONTRACT_FIELD, "derived", _RULE, _CONTRACT),
        ),
    )


def annotate_report(report: StoryReportPayload, plan: ConversionPlan) -> StoryReportPayload:
    """The guarded plan decision determines the verdict; the generic table does not."""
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
        "Separate Hero Medal contract refused"
        if reasons
        else "Separate Hero Medal guards passed; converted gameplay acceptance pending"
    )
    if not reasons:
        delta["events"] = [
            {
                **event,
                "admission": "admitted",
                "reason": "Owned by the separate Hero Medal contract",
            }
            for event in delta["events"]
        ]
    return {**report, "delta": delta}
