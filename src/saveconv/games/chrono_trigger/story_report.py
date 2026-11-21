"""Story-transport report: world-save test, join check and sidecar delta.

Implements the report of docs/research/story-transport-design.md. It reads the
source and template slots and, when a bound sidecar carries one, the recorded
story ancestor. It never adds a plan write. Default profiles report stage 0 with
``writes`` ``"none (stage 0)"``; campaign profiles report stage ``"campaign"`` and
list the campaign story's writes. Reports of earlier versions also named the stages
of the per-window story planners retired on 2026-10-17 (``"1a"`` through ``"3b"``).

- The **join** (first hop) asks whether source and template are story-equivalent:
  equal events outside admitted history and pickup entries, equal roster, joined
  mask, keys and primary tuple, both world saves, and no template pickup bit the
  source lacks.
- The **delta** (return trip) lists event indices where the source differs from
  the sidecar ancestor, each with its admission verdict, plus the fork check
  (template settled-slot hash against the recorded origin) and the story counter. A
  source that began New Game+ after a first-cycle export reports ``not_applicable``:
  the game reset the story the ancestor describes.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Final, Literal, TypedDict

from saveconv.core.plans.conversion_plan import PatchWrite
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.sidecars.document import SidecarStory, UnreadableSidecarStory
from saveconv.games.chrono_trigger.sidecar_lineage import record_new_game_plus
from saveconv.games.chrono_trigger.story_admission import (
    AdmissionTable,
    ChangeVerdict,
    load_admission_table,
)
from saveconv.games.chrono_trigger.story_state import (
    EVENT_COUNT,
    EVENTS_OFFSET,
    EXCLUDED_EVENTS,
    StoryFormat,
    StoryRecord,
    extract_story_record,
    record_from_regions,
    record_regions,
    settled_slot_sha256,
    world_save_problems,
)

type StoryStage = Literal[0, "campaign"]

STAGE_WRITES: Final[str] = "none (stage 0)"
# Planners whose writes the report lists: the campaign story's event, location, party, key
# and DS-derived writes.
STORY_PLANNERS: Final[tuple[str, ...]] = ("campaign_story",)
_EVENT_FIELD: Final[str] = "canonical.progress.story_state.events["
_STORY_COUNTER: Final[int] = 0x000
# Event 0x1CF bit 0x10, set by each New Game+ start (sidecar_lineage).
_CYCLE_LATCH: Final[int] = 0x1CF


class WorldSavePayload(TypedDict):
    format: StoryFormat
    passed: bool
    problems: list[str]


class WorldSavesPayload(TypedDict):
    source: WorldSavePayload
    template: WorldSavePayload


class HistoryDifferencePayload(TypedDict):
    index: str
    source: str
    template: str
    admission: ChangeVerdict
    reason: str


class JoinPayload(TypedDict):
    verdict: Literal["story_equivalent", "not_equivalent"]
    equivalent_modulo_nominated_history: bool
    reasons: list[str]
    history: list[HistoryDifferencePayload]


class EventChangePayload(TypedDict):
    index: str
    ancestor: str
    source: str
    changed_bits: str
    admission: ChangeVerdict
    reason: str


class ForkCheckPayload(TypedDict):
    passed: bool
    template_settled_sha256: str
    origin_settled_sha256: str


class StoryCounterPayload(TypedDict):
    ancestor: int
    source: int
    passed: bool


class StageOneScopePayload(TypedDict):
    counter_changed: bool
    roster_changed: bool
    joined_changed: bool
    keys_changed: bool
    primary_map_changed: bool
    story_events_changed: list[str]
    within_scope: bool


class DeltaPayload(TypedDict):
    status: Literal["no_ancestor", "unreadable", "computed", "not_applicable"]
    reason: str | None
    fork_check: ForkCheckPayload | None
    story_counter: StoryCounterPayload | None
    events: list[EventChangePayload]
    fields_changed: list[str]
    stage_1_scope: StageOneScopePayload | None
    verdict_rule: str
    verdict: Literal["no_change", "admissible", "rejected"] | None
    reasons: list[str]


class StoryWritePayload(TypedDict):
    field: str
    offset: str
    # Event index of an event-byte write; None for key, location and party writes.
    index: str | None
    template: str
    written: str


class StoryReportPayload(TypedDict):
    stage: StoryStage
    writes: str | list[StoryWritePayload]
    admission_table_version: int
    governing_check: Literal["join", "delta", "campaign"]
    world_save: WorldSavesPayload
    join: JoinPayload
    delta: DeltaPayload


def _event(index: int) -> str:
    return f"0x{index:03X}"


def _byte(value: int) -> str:
    return f"0x{value:02X}"


def _world_save(record: StoryRecord) -> WorldSavePayload:
    problems = world_save_problems(record)
    return {"format": record.format_id, "passed": not problems, "problems": list(problems)}


def differing_events(left: StoryRecord, right: StoryRecord) -> list[int]:
    """Event indices whose bytes differ, excluding battle scratch."""

    return [
        index
        for index in range(EVENT_COUNT)
        if index not in EXCLUDED_EVENTS and left.events[index] != right.events[index]
    ]


def _field_differences(left: StoryRecord, right: StoryRecord) -> list[str]:
    """Name the non-event story fields that differ (formats must match for ``ds_world``)."""

    fields = {
        "roster": (left.roster, right.roster),
        "joined": (left.joined, right.joined),
        "keys": (left.keys, right.keys),
        "primary": (left.locations[0], right.locations[0]),
        "secondary": (left.locations[1], right.locations[1]),
        "tertiary": (left.locations[2], right.locations[2]),
        "ds_world": (left.ds_world, right.ds_world),
    }
    return [name for name, (a, b) in fields.items() if a != b]


def record_problems(*labelled: tuple[str, StoryRecord]) -> list[str]:
    """World-save failures and key multisets the inventory decoder could not read."""

    problems: list[str] = []
    for label, record in labelled:
        if world_save_problems(record):
            problems.append(f"{label} fails the world-save test")
        if record.inventory_errors:
            problems.append(f"{label} keys are unknown: {record.inventory_errors[0]}")
    return problems


def _history_difference(
    table: AdmissionTable, index: int, source: int, template: int
) -> HistoryDifferencePayload:
    admission, reason = table.change_verdict(index, template, source)
    return {
        "index": _event(index),
        "source": _byte(source),
        "template": _byte(template),
        "admission": admission,
        "reason": reason,
    }


def _join_problems(source: StoryRecord, template: StoryRecord, table: AdmissionTable) -> list[str]:
    """Why a pair is not story-equivalent modulo nominated history, besides world-save and
    key problems: story fields, events outside history entries and template-ahead pickups."""

    reasons = [
        f"{name} differs"
        for name in _field_differences(source, template)
        if name in ("roster", "joined", "keys", "primary")
    ]
    outside = [
        _event(index)
        for index in differing_events(source, template)
        if not table.is_nominated_history(index, source.events[index] ^ template.events[index])
    ]
    if outside:
        reasons.append("events differ outside history entries: " + ", ".join(outside))
    ahead = [
        f"{_event(entry.index)}&{entry.mask:02X}"
        for entry in table.pickups()
        if template.events[entry.index] & entry.mask & ~source.events[entry.index]
    ]
    if ahead:
        reasons.append("template holds pickups the source lacks: " + ", ".join(ahead))
    return reasons


def check_join(source: StoryRecord, template: StoryRecord, table: AdmissionTable) -> JoinPayload:
    """Check story equivalence of a source and a template on the other platform.

    ``verdict`` follows the design: events must be equal outside *admitted*
    history entries, so a differing history byte that is only nominated keeps
    the pair ``not_equivalent``. ``equivalent_modulo_nominated_history`` is the
    informational check that also sets nominated history aside; it never
    authorizes a write.
    """

    reasons = record_problems(("source", source), ("template", template))
    reasons.extend(_join_problems(source, template, table))
    history = [
        _history_difference(table, index, source.events[index], template.events[index])
        for index in differing_events(source, template)
        if table.is_nominated_history(index, source.events[index] ^ template.events[index])
    ]
    modulo_nominated = not reasons
    unadmitted = [item["index"] for item in history if item["admission"] != "admitted"]
    if unadmitted:
        reasons.append("history differs at unadmitted entries: " + ", ".join(unadmitted))
    return {
        "verdict": "not_equivalent" if reasons else "story_equivalent",
        "equivalent_modulo_nominated_history": modulo_nominated,
        "reasons": reasons,
        "history": history,
    }


VERDICT_RULE: Final[str] = (
    "general return rule (design section 5, step 3) under the packaged admission table "
    "(admission_table_version; from version 3 it admits the stage-2a counter and Arris Dome "
    "entries): fork check, story counter, world saves and admitted event changes. No profile "
    "or stage scope is applied, so admissible does not mean the active profile writes the "
    "change; see stage_1_scope"
)


def _no_delta(status: Literal["no_ancestor", "unreadable"], reason: str) -> DeltaPayload:
    """A missing ancestor leaves the join governing; an unreadable one rejects the return."""

    unreadable = status == "unreadable"
    return {
        "status": status,
        "reason": reason,
        "fork_check": None,
        "story_counter": None,
        "events": [],
        "fields_changed": [],
        "stage_1_scope": None,
        "verdict_rule": VERDICT_RULE,
        "verdict": "rejected" if unreadable else None,
        "reasons": [reason] if unreadable else [],
    }


def _event_changes(
    ancestor: StoryRecord, source: StoryRecord, table: AdmissionTable
) -> list[EventChangePayload]:
    changes: list[EventChangePayload] = []
    for index in differing_events(ancestor, source):
        before, after = ancestor.events[index], source.events[index]
        admission, reason = table.change_verdict(index, before, after)
        changes.append(
            {
                "index": _event(index),
                "ancestor": _byte(before),
                "source": _byte(after),
                "changed_bits": _byte(before ^ after),
                "admission": admission,
                "reason": reason,
            }
        )
    return changes


def _stage_1_scope(
    ancestor: StoryRecord, source: StoryRecord, table: AdmissionTable
) -> StageOneScopePayload:
    """Stage 1 allows only history and pickup changes; these flags name what exceeds it."""

    fields = set(_field_differences(ancestor, source))
    story_events = [
        _event(index)
        for index in differing_events(ancestor, source)
        if not table.is_nominated_history(index, ancestor.events[index] ^ source.events[index])
    ]
    counter = ancestor.events[_STORY_COUNTER] != source.events[_STORY_COUNTER]
    primary_map = ancestor.locations[0].map_id != source.locations[0].map_id
    return {
        "counter_changed": counter,
        "roster_changed": "roster" in fields,
        "joined_changed": "joined" in fields,
        "keys_changed": "keys" in fields,
        "primary_map_changed": primary_map,
        "story_events_changed": story_events,
        "within_scope": not (
            counter or primary_map or story_events or fields & {"roster", "joined", "keys"}
        ),
    }


def compute_delta(
    source: StoryRecord,
    template_slot: bytes,
    template: StoryRecord,
    baseline: SidecarStory | UnreadableSidecarStory | None,
    table: AdmissionTable,
) -> DeltaPayload:
    """Compare a returning source with the ancestor its bound sidecar recorded.

    ``verdict`` applies the general return rule (``VERDICT_RULE``); it is not
    scoped to any stage. ``stage_1_scope`` flags what the narrower stage 1 forbids.
    """

    if baseline is None:
        return _no_delta("no_ancestor", "no bound sidecar records a story ancestor")
    if isinstance(baseline, UnreadableSidecarStory):
        return _no_delta("unreadable", baseline.reason)
    if record_new_game_plus(baseline.ancestor) is False and source.events[_CYCLE_LATCH] & 0x10:
        delta = _no_delta("no_ancestor", "the source began New Game+ after the export, so the "
                          "earlier cycle's ancestor does not describe its story")
        delta["status"] = "not_applicable"
        return delta
    try:
        ancestor = record_from_regions(baseline.ancestor, source.format_id)
        record_from_regions(baseline.origin, template.format_id)
    except ValueError as exc:
        return _no_delta("unreadable", str(exc))
    template_hash = settled_slot_sha256(template_slot, template.format_id)
    fork_passed = template_hash == baseline.origin_settled_sha256
    counter = (ancestor.events[_STORY_COUNTER], source.events[_STORY_COUNTER])
    events = _event_changes(ancestor, source, table)
    fields_changed = _field_differences(ancestor, source)
    reasons = [item["reason"] for item in events if item["admission"] != "admitted"]
    if not fork_passed:
        reasons.insert(0, "template differs from the recorded origin (fork)")
    if counter[1] < counter[0]:
        reasons.append(f"story counter fell from {_byte(counter[0])} to {_byte(counter[1])}")
    reasons.extend(record_problems(("source", source), ("template", template)))
    if ancestor.inventory_errors:
        reasons.append(f"ancestor keys are unknown: {ancestor.inventory_errors[0]}")
    if reasons:
        verdict: Literal["no_change", "admissible", "rejected"] = "rejected"
    else:
        verdict = "admissible" if events or fields_changed else "no_change"
    return {
        "status": "computed",
        "reason": None,
        "fork_check": {
            "passed": fork_passed,
            "template_settled_sha256": template_hash,
            "origin_settled_sha256": baseline.origin_settled_sha256,
        },
        "story_counter": {
            "ancestor": counter[0],
            "source": counter[1],
            "passed": counter[1] >= counter[0],
        },
        "events": events,
        "fields_changed": fields_changed,
        "stage_1_scope": _stage_1_scope(ancestor, source, table),
        "verdict_rule": VERDICT_RULE,
        "verdict": verdict,
        "reasons": reasons,
    }


def story_stage(profile: CapabilityProfile) -> StoryStage:
    """The story stage of a profile: campaign for the campaign story, else 0."""

    return "campaign" if profile.can_write("campaign_story") else 0


def _written(
    writes: Sequence[PatchWrite], template_slot: bytes, template_format: StoryFormat
) -> list[StoryWritePayload]:
    base = EVENTS_OFFSET[template_format]
    payload: list[StoryWritePayload] = []
    for write in writes:
        value = write.value_preview
        assert isinstance(value, int)  # story writes are u8 or u16le integers
        end = write.offset + write.length
        digits = 2 * write.length
        current = int.from_bytes(template_slot[write.offset : end], "little")
        if current == value:
            continue  # a write that leaves the template's value is not a story change
        payload.append(
            {
                "field": write.field,
                "offset": f"0x{write.offset:03X}",
                "index": _event(write.offset - base)
                if write.field.startswith(_EVENT_FIELD)
                else None,
                "template": f"0x{current:0{digits}X}",
                "written": f"0x{value:0{digits}X}",
            }
        )
    return payload


def build_story_report(
    *,
    source_slot: bytes,
    source_format: StoryFormat,
    template_slot: bytes,
    template_format: StoryFormat,
    baseline: SidecarStory | UnreadableSidecarStory | None,
    stage: StoryStage = 0,
    writes: Sequence[PatchWrite] = (),
) -> StoryReportPayload:
    """Build the ``story`` section for one conversion.

    ``writes`` are the plan's story writes (``STORY_PLANNERS``); they are listed
    from stage ``"campaign"`` on.
    """

    table = load_admission_table()
    source = extract_story_record(source_slot, source_format)
    template = extract_story_record(template_slot, template_format)
    if stage == "campaign":
        delta = _no_delta("no_ancestor", "campaign admission is reported by the conversion plan")
        delta["status"] = "not_applicable"
        delta["verdict_rule"] = "retired per-step admission does not govern campaign conversion"
    else:
        delta = compute_delta(source, template_slot, template, baseline, table)
    return {
        "stage": stage,
        "writes": STAGE_WRITES if stage == 0 else _written(writes, template_slot, template_format),
        "admission_table_version": table.version,
        "governing_check": "campaign"
        if stage == "campaign" else ("join" if baseline is None else "delta"),
        "world_save": {
            "source": _world_save(source),
            "template": _world_save(template),
        },
        "join": check_join(source, template, table),
        "delta": delta,
    }


def build_story_export(
    *,
    source_slot: bytes,
    source_format: StoryFormat,
    output_slot: bytes,
    output_format: StoryFormat,
    profile_id: str,
) -> SidecarStory:
    """Return the sidecar story for a written output: ancestor, origin, origin hash and the
    writing profile."""

    return SidecarStory(
        ancestor=record_regions(extract_story_record(output_slot, output_format)),
        origin=record_regions(extract_story_record(source_slot, source_format)),
        origin_settled_sha256=settled_slot_sha256(source_slot, source_format),
        profile_id=profile_id,
    )
