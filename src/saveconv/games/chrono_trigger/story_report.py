"""Story-transport report: world-save test, join check and sidecar delta.

Implements the report of docs/research/story-transport-design.md. It reads the
source and template slots and, when a bound sidecar carries one, the recorded
story ancestor. It never adds a plan write. Default profiles report stage 0 with
``writes`` ``"none (stage 0)"``; story_history profiles report stage ``"1a"``
and list the writes their planner added (docs/research/story-stage1-plan.md);
story_crossing profiles report the stage of the window, ``"3b"``
(``planners/story_crossing.report_stage``; docs/research/story-stage2-plan.md,
docs/research/story-stage2b-plan.md, docs/research/story-stage2c-plan.md,
docs/research/story-stage2d-plan.md, docs/research/story-stage3-plan.md,
docs/research/story-stage2e-plan.md and docs/research/story-stage3b-plan.md), and also list
the key, location and party writes. Reports of earlier versions named the 2300 A.D. window
``"2a"`` or ``"2b"``, the Medina-to-Zombor window ``"2c"`` (before it reached Medina) or
``"2d"``, the End of Time save-point window ``"3a"``, and the window from the End of Time to
Zombor ``"2e"``. The ``world_save`` section and the delta apply
the save-point test instead of the world-save test to a record the caller names a save
point for (``planners/story_crossing.report_save_points``: a record on a window's save
point).

- The **join** (first hop) asks whether source and template are story-equivalent:
  equal events outside admitted history and pickup entries, equal roster, joined
  mask, keys and primary tuple, both world saves, and no template pickup bit the
  source lacks.
- The **delta** (return trip) lists event indices where the source differs from
  the sidecar ancestor, each with its admission verdict, plus the fork check
  (template settled-slot hash against the recorded origin) and the story counter.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Final, Literal, TypedDict

from saveconv.core.plans.conversion_plan import PatchWrite
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.sidecars.document import SidecarStory, UnreadableSidecarStory
from saveconv.games.chrono_trigger.story_admission import (
    AdmissionTable,
    ChangeVerdict,
    load_admission_table,
)
from saveconv.games.chrono_trigger.story_state import (
    EVENT_COUNT,
    EVENTS_OFFSET,
    EXCLUDED_EVENTS,
    SavePoint,
    StoryFormat,
    StoryRecord,
    extract_story_record,
    record_from_regions,
    record_regions,
    save_test,
    settled_slot_sha256,
)

type StoryStage = Literal[0, "1a", "2a", "2b", "2c", "2d", "3a", "2e", "3b", "campaign"]

STAGE_WRITES: Final[str] = "none (stage 0)"
# Planners whose writes the report lists: story-history event bytes, crossing writes and the
# campaign story's event, location, party, key and DS-derived writes.
STORY_PLANNERS: Final[tuple[str, ...]] = ("story_history", "story_crossing", "campaign_story")
_EVENT_FIELD: Final[str] = "canonical.progress.story_state.events["
_STORY_COUNTER: Final[int] = 0x000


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
    status: Literal["no_ancestor", "unreadable", "computed"]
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
    # Event index of a story_history write; None for crossing key, location and party writes.
    index: str | None
    template: str
    written: str


class StoryReportPayload(TypedDict):
    stage: StoryStage
    writes: str | list[StoryWritePayload]
    admission_table_version: int
    governing_check: Literal["join", "delta"]
    world_save: WorldSavesPayload
    join: JoinPayload
    delta: DeltaPayload


def _event(index: int) -> str:
    return f"0x{index:03X}"


def _byte(value: int) -> str:
    return f"0x{value:02X}"


def _world_save(record: StoryRecord, point: SavePoint | None) -> WorldSavePayload:
    _, problems = save_test(record, point)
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


def record_problems(*labelled: tuple[str, StoryRecord, SavePoint | None]) -> list[str]:
    """World-save failures (save-point failures for a record given a save point), and key
    multisets the inventory decoder could not read."""

    problems: list[str] = []
    for label, record, point in labelled:
        test, failed = save_test(record, point)
        if failed:
            problems.append(f"{label} fails the {test} test")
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


def join_problems(
    source: StoryRecord,
    template: StoryRecord,
    table: AdmissionTable,
    *,
    compare_facing: bool = True,
) -> list[str]:
    """Why a pair is not story-equivalent modulo nominated history, besides world-save and
    key problems: story fields, events outside history entries and template-ahead pickups.
    Without ``compare_facing`` the primary is compared on map and tile only (A1')."""

    primary = (
        source.locations[0] != template.locations[0]
        if compare_facing
        else source.locations[0][:3] != template.locations[0][:3]
    )
    reasons = [
        f"{name} differs"
        for name in _field_differences(source, template)
        if name in ("roster", "joined", "keys") or (name == "primary" and primary)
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


def check_join(
    source: StoryRecord,
    template: StoryRecord,
    table: AdmissionTable,
    save_points: tuple[SavePoint | None, SavePoint | None] = (None, None),
) -> JoinPayload:
    """Check story equivalence of a source and a template on the other platform.

    ``verdict`` follows the design: events must be equal outside *admitted*
    history entries, so a differing history byte that is only nominated keeps
    the pair ``not_equivalent``. ``equivalent_modulo_nominated_history`` is the
    informational check that also sets nominated history aside; it never
    authorizes a write. ``save_points`` (see ``build_story_report``) replace the
    world-save test per record; when both records stand on the same save point their
    primaries are compared without the facing (A1'), as the story planner does.
    """

    source_point, template_point = save_points
    reasons = record_problems(
        ("source", source, source_point), ("template", template, template_point)
    )
    facing_free = source_point is not None and source_point is template_point
    reasons.extend(join_problems(source, template, table, compare_facing=not facing_free))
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
    "change; see stage_1_scope and the plan's story_history issues"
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
    ancestor: StoryRecord, source: StoryRecord, table: AdmissionTable, skipped: frozenset[int]
) -> list[EventChangePayload]:
    changes: list[EventChangePayload] = []
    for index in differing_events(ancestor, source):
        if index in skipped:
            continue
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


def stage_1_scope(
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
    save_points: tuple[SavePoint | None, SavePoint | None] = (None, None),
    location_owned: frozenset[int] = frozenset(),
) -> DeltaPayload:
    """Compare a returning source with the ancestor its bound sidecar recorded.

    ``verdict`` applies the general return rule (``VERDICT_RULE``); it is not
    scoped to any stage. ``stage_1_scope`` flags what the narrower stage 1 forbids.
    ``save_points`` names the source's and template's save point, if any (see
    ``build_story_report``). ``location_owned`` events, which a story-crossing location
    writer owns on this hop, are left out of ``events``.
    """

    if baseline is None:
        return _no_delta("no_ancestor", "no bound sidecar records a story ancestor")
    if isinstance(baseline, UnreadableSidecarStory):
        return _no_delta("unreadable", baseline.reason)
    try:
        ancestor = record_from_regions(baseline.ancestor, source.format_id)
        record_from_regions(baseline.origin, template.format_id)
    except ValueError as exc:
        return _no_delta("unreadable", str(exc))
    template_hash = settled_slot_sha256(template_slot, template.format_id)
    fork_passed = template_hash == baseline.origin_settled_sha256
    counter = (ancestor.events[_STORY_COUNTER], source.events[_STORY_COUNTER])
    events = _event_changes(ancestor, source, table, location_owned)
    fields_changed = _field_differences(ancestor, source)
    reasons = [item["reason"] for item in events if item["admission"] != "admitted"]
    if not fork_passed:
        reasons.insert(0, "template differs from the recorded origin (fork)")
    if counter[1] < counter[0]:
        reasons.append(f"story counter fell from {_byte(counter[0])} to {_byte(counter[1])}")
    source_point, template_point = save_points
    reasons.extend(
        record_problems(("source", source, source_point), ("template", template, template_point))
    )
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
        "stage_1_scope": stage_1_scope(ancestor, source, table),
        "verdict_rule": VERDICT_RULE,
        "verdict": verdict,
        "reasons": reasons,
    }


def story_stage(profile: CapabilityProfile) -> StoryStage:
    """The story stage of a profile without ``story_crossing``: campaign for the campaign
    story, 1a for story history, else 0. Crossing reports name the hop's window
    (``planners/story_crossing.report_stage``)."""

    if profile.can_write("campaign_story"):
        return "campaign"
    return "1a" if profile.can_write("story_history") else 0


def _event_write(write: PatchWrite) -> bool:
    if write.planner == "story_history":
        return True
    return write.planner == "campaign_story" and write.field.startswith(_EVENT_FIELD)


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
        payload.append(
            {
                "field": write.field,
                "offset": f"0x{write.offset:03X}",
                "index": _event(write.offset - base) if _event_write(write) else None,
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
    save_points: tuple[SavePoint | None, SavePoint | None] = (None, None),
    location_owned: frozenset[int] = frozenset(),
) -> StoryReportPayload:
    """Build the ``story`` section for one conversion.

    ``writes`` are the plan's story writes (``STORY_PLANNERS``); they are listed
    from stage ``"1a"`` on. ``save_points`` are the source's and template's save points,
    whose test the ``world_save`` section and the delta apply in place of the world-save test.
    ``location_owned`` are the events the delta leaves to a story-crossing location writer
    (``planners/story_crossing.report_location_owned``).
    """

    table = load_admission_table()
    source = extract_story_record(source_slot, source_format)
    template = extract_story_record(template_slot, template_format)
    delta = compute_delta(
        source, template_slot, template, baseline, table, save_points, location_owned
    )
    source_point, template_point = save_points
    return {
        "stage": stage,
        "writes": STAGE_WRITES if stage == 0 else _written(writes, template_slot, template_format),
        "admission_table_version": table.version,
        "governing_check": "join" if baseline is None else "delta",
        "world_save": {
            "source": _world_save(source, source_point),
            "template": _world_save(template, template_point),
        },
        "join": check_join(source, template, table, save_points),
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
