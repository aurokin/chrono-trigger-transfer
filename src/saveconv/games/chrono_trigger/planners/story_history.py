"""Opt-in story history, stage 1a: admitted chest bits and Truce Inn NPC flags.

Implements docs/research/story-stage1-plan.md. Without a story sidecar the
conversion is an anchor (first hop): it writes no story byte and requires the
source and template to agree on every pickup byte and admitted flag. A return
whose sidecar a story-profile hop wrote is a delta against the recorded
ancestor: the admitted bits the source changed since then are merged into the
template. Gameplay acceptance is pending; every failed check rejects the whole
conversion.

Profiles that also own ``story_crossing`` (stage 3b, docs/research/story-stage3b-plan.md,
which merges docs/research/story-stage2-plan.md, docs/research/story-stage2b-plan.md,
docs/research/story-stage2c-plan.md, docs/research/story-stage2d-plan.md,
docs/research/story-stage3-plan.md and docs/research/story-stage2e-plan.md) replace the
stage-1a scope with the window checks of ``story_crossing.py``, phrase nominated-only changes
and named route bans as unsupported in the window, and add its key, location, Robo's-join and
End of Time roster writes. Records on the window's save point take the save-point test instead
of the world-save test, a return across Spekkio's grant re-plans the tech unit under
``spekkio_unit`` (O1) before the player guard runs, and the delta leaves the events the
location writer owns (the latch 0x1CF on a return between the save point and the world map)
to that writer, whose writes L2 and L2' check.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
from typing import Final

from saveconv.core.plans.conversion_plan import (
    BlockedFieldGroup,
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PreservedTargetFeature,
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.sidecars.document import SidecarExport, SidecarStory, UnreadableSidecarStory
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners import medal_return, summit_return
from saveconv.games.chrono_trigger.planners.campaign_story import (
    CAMPAIGN_GROUP,
    apply_campaign_story,
)
from saveconv.games.chrono_trigger.planners.player_state_guard import player_transfer_failure
from saveconv.games.chrono_trigger.planners.spekkio_unit import (
    grant_failures,
    spekkio_tech_plan,
)
from saveconv.games.chrono_trigger.planners.story_crossing import (
    CROSSING_GROUP,
    Window,
    accepted_arrive,
    accepted_join,
    accepted_key_entry,
    arrive_chests,
    arrive_failures,
    arrive_plan,
    change_bans,
    crosses_grant,
    crossing_plan,
    crossing_story_note,
    delta_events,
    hop_failures,
    hop_window,
    is_tata_hop,
    join_plan,
    leave_failures,
    magic_failures,
    nominated_failures,
    return_failures,
    same_save_point,
    save_point_of,
    scope_failure,
    stage_warning,
    tata_output_failures,
    tech_owns_magic,
    without_arrive_loss,
    without_bike_key_loss,
    without_join_loss,
)
from saveconv.games.chrono_trigger.story_admission import AdmissionTable, load_admission_table
from saveconv.games.chrono_trigger.story_report import (
    differing_events,
    join_problems,
    stage_1_scope,
)
from saveconv.games.chrono_trigger.story_state import (
    EVENTS_OFFSET,
    StoryFormat,
    StoryRecord,
    extract_story_record,
    record_from_regions,
    save_test,
    settled_slot_sha256,
)

# Chest bytes (chest index i sets event 1 + (i >> 3)) and the script pickup byte 0x1D3.
PICKUP_EVENTS: Final[tuple[int, ...]] = (*range(0x001, 0x021), 0x1D3)
# Sidecars from either story profile carry a usable ancestor (D0).
STORY_PROFILE_SUFFIXES: Final[tuple[str, ...]] = (
    ".story_history_experimental",
    ".story_crossing_experimental",
)
NO_SIDECAR_WARNING: Final[str] = (
    "no story sidecar: treated as a first hop; no story history written"
)
_GROUP = "story_history"
_STORY = "canonical.progress.story_state"
_EXCLUSIVE_GROUPS = ("checkpoint", "fair_history", "silver_points", "household")
_MAGIC_ACCESS = 0x1E0


def apply_story_history(
    plan: ConversionPlan,
    *,
    source_slot: bytes,
    source_format: StoryFormat,
    source_ir: ChronoTriggerIr,
    template_slot: bytes,
    template_format: StoryFormat,
    target: ChronoTriggerIr,
    baseline: SidecarStory | UnreadableSidecarStory | None,
    profile: CapabilityProfile,
    sidecar_export: SidecarExport | None = None,
) -> ConversionPlan:
    """Check an anchor, or write the admitted delta of a return; reject on any failure.

    Other profiles get the plan back unchanged, plus a warning when they return
    from a story_history hop with pickup or flag bits they will not carry. ``source_ir``
    is the source's decoded IR, from which a return across Spekkio's grant re-plans the
    tech unit.
    """

    if profile.can_write(CAMPAIGN_GROUP):
        return apply_campaign_story(
            plan,
            source_slot=source_slot,
            source_format=source_format,
            source_ir=source_ir,
            template_slot=template_slot,
            template_format=template_format,
            target=target,
            profile=profile,
        )
    if not profile.can_write(_GROUP):
        return _foreign_return_warning(
            plan, source_slot, source_format, template_slot, template_format, baseline
        )
    if profile.checkpoint_policy != "none" or any(map(profile.can_write, _EXCLUSIVE_GROUPS)):
        return _rejected(
            plan,
            [
                "story history cannot be combined with checkpoint, cat/candy, "
                "Silver Points or household transfer"
            ],
        )
    table = load_admission_table()
    source = extract_story_record(source_slot, source_format)
    template = extract_story_record(template_slot, template_format)
    crossing = profile.can_write(CROSSING_GROUP)
    if crossing and summit_return.candidate(source, template):
        return _quest_return_plan(
            plan,
            source,
            template,
            source_slot,
            template_slot,
            baseline,
            sidecar_export,
            target,
            profile,
        )
    if crossing and medal_return.candidate(source, template):
        return _quest_return_plan(
            plan,
            source,
            template,
            source_slot,
            template_slot,
            baseline,
            sidecar_export,
            target,
            profile,
            medal=True,
        )
    records = _record_failures(source, template, crossing=crossing)
    # Crossing checks of the source and template alone; a return runs them with its ancestor.
    pair = (("source", source, source_slot), ("template", template, template_slot))
    pair_failures = [*hop_failures(pair), *magic_failures(source, template)] if crossing else []
    if baseline is None:
        reasons = [*_player(plan, target, profile), *records, *pair_failures]
        facing_free = crossing and same_save_point(source, template)
        reasons.extend(_anchor_failures(source, template, table, facing_free=facing_free))
        if reasons:
            return _rejected(plan, reasons)
        return replace(plan, warnings=(*plan.warnings, NO_SIDECAR_WARNING))
    ancestor = (
        f"story ancestor unreadable: {baseline.reason}"
        if isinstance(baseline, UnreadableSidecarStory)
        else _ancestor(baseline, source_format)
    )
    if isinstance(ancestor, str):
        player = _player(plan, target, profile)
        return _rejected(plan, [*player, *records, *pair_failures, ancestor])
    assert isinstance(baseline, SidecarStory)  # only a readable sidecar yields an ancestor
    forked = settled_slot_sha256(template_slot, template_format) != baseline.origin_settled_sha256
    return _return_plan(
        plan,
        (ancestor, source, template),
        (source_slot, template_slot),
        records=records,
        forked=forked,
        irs=(source_ir, target),
        profile=profile,
        table=table,
    )


def _quest_return_plan(
    plan: ConversionPlan,
    source: StoryRecord,
    template: StoryRecord,
    source_slot: bytes,
    template_slot: bytes,
    baseline: SidecarStory | UnreadableSidecarStory | None,
    export: SidecarExport | None,
    target: ChronoTriggerIr,
    profile: CapabilityProfile,
    *,
    medal: bool = False,
) -> ConversionPlan:
    family = medal_return if medal else summit_return
    name = "Hero Medal" if medal else "summit"
    plan = family.label_plan(plan)
    if not isinstance(baseline, SidecarStory):
        return _rejected(plan, [f"{name} return requires a readable story sidecar"])
    ancestor = _ancestor(baseline, source.format_id)
    if isinstance(ancestor, str):
        return _rejected(plan, [ancestor])
    hop = (ancestor, source, template)
    reasons = [
        *_player(plan, target, profile),
        *family.context_failures(plan, baseline, export, source.format_id, template.format_id),
        *family.role_failures(hop, baseline),
        *family.item_failures(source_slot, template_slot, source),
    ]
    if settled_slot_sha256(template_slot, template.format_id) != baseline.origin_settled_sha256:
        reasons.append("template differs from the recorded origin (fork)")
    if reasons:
        return _rejected(plan, reasons)
    planned = family.build_plan(plan, source, template, template_slot)
    failures = family.output_failures(planned, hop, source_slot, template_slot)
    return _rejected(plan, failures) if failures else planned


def _spekkio_plan(
    plan: ConversionPlan,
    hop: tuple[StoryRecord, StoryRecord, StoryRecord],
    irs: tuple[ChronoTriggerIr, ChronoTriggerIr],
    window: Window | None,
) -> tuple[ConversionPlan, bool, list[str]]:
    """W5' and O1 of a return across Spekkio's grant: the plan, re-emitted when O1 applied,
    whether it applied, and the rejections. Any other hop keeps its plan."""

    if not crosses_grant(hop, window):
        return plan, False, []
    source_ir, target = irs
    grant = grant_failures(hop, source_ir, target)
    if grant:
        return plan, False, grant
    return spekkio_tech_plan(plan, hop[1], source_ir, target)


def _return_plan(
    plan: ConversionPlan,
    hop: tuple[StoryRecord, StoryRecord, StoryRecord],
    slots: tuple[bytes, bytes],
    *,
    records: list[str],
    forked: bool,
    irs: tuple[ChronoTriggerIr, ChronoTriggerIr],
    profile: CapabilityProfile,
    table: AdmissionTable,
) -> ConversionPlan:
    """Delta mode: run the return checks on (ancestor, source, template), their (source,
    template) slots and their (source, target) IRs, then write."""

    ancestor, source, template = hop
    source_slot, template_slot = slots
    target = irs[1]
    crossing = profile.can_write(CROSSING_GROUP)
    window = hop_window(hop) if crossing else None
    # O1 re-plans the tech unit of a return across Spekkio's grant before any check reads it;
    # a rejection reports the ordinary plan, so no tech write of the override shows.
    ordinary = plan
    plan, overridden, spekkio = _spekkio_plan(plan, hop, irs, window)
    # An accepted Bike Key gain replaces its key loss, and an accepted Robo's join or arrive
    # hop its party membership loss, before the player guard runs.
    key_entry = (
        accepted_key_entry(plan, ancestor, source, template, template_slot, window)
        if crossing
        else None
    )
    join = accepted_join(plan, hop, window)
    arrive = accepted_arrive(plan, hop, window)
    guarded = without_arrive_loss(
        without_join_loss(
            without_bike_key_loss(plan, source.format_id, key_entry), source, template, join
        ),
        source,
        template,
        arrive,
    )
    reasons = [*_player(guarded, target, profile), *records]
    if crossing:
        reasons.extend(
            hop_failures(
                (
                    ("ancestor", ancestor, None),
                    ("source", source, source_slot),
                    ("template", template, template_slot),
                )
            )
        )
        # W5a names a magic-access difference the tech plan keeps; after O1 it moves.
        reasons.extend([] if overridden else magic_failures(source, template))
    if forked:
        reasons.append("template differs from the recorded origin (fork)")
    reasons.extend(_delta_failures(hop, table, crossing=crossing, window=window))
    if crossing:
        reasons.extend(return_failures(plan, hop, template_slot, key_entry, window))
    reasons.extend(spekkio)
    if reasons:
        return _rejected(ordinary, reasons)
    # A crossing hop without one window has failed W2 above, so no window means stage 1a.
    planned = _delta_plan(plan, ancestor, source, template, window)
    if window is None:
        return planned
    crossed = crossing_plan(planned, source, template, key_entry, template_slot)
    if join:
        crossed = join_plan(crossed, source, template, template_slot, target)
    if arrive:
        crossed = arrive_plan(crossed, source, template)
    kind = [
        *leave_failures(crossed, hop, template_slot),
        *arrive_failures(crossed, hop, template_slot),
        *tata_output_failures(crossed, hop, template_slot),
    ]
    return _rejected(ordinary, kind) if kind else crossed


def _player(plan: ConversionPlan, target: ChronoTriggerIr, profile: CapabilityProfile) -> list[str]:
    player = player_transfer_failure(plan, target, profile, "Story history")
    return [] if player is None else [player]


def _foreign_return_warning(
    plan: ConversionPlan,
    source_slot: bytes,
    source_format: StoryFormat,
    template_slot: bytes,
    template_format: StoryFormat,
    baseline: SidecarStory | UnreadableSidecarStory | None,
) -> ConversionPlan:
    """Warn, without changing any write, when a non-story profile returns from a
    story_history hop while source and template differ in pickup or flag bits: the
    chest stays closed on the template although its item travels in the bag."""

    if not isinstance(baseline, SidecarStory) or not (baseline.profile_id or "").endswith(
        STORY_PROFILE_SUFFIXES
    ):
        return plan
    differences = _compared_differences(
        extract_story_record(source_slot, source_format),
        extract_story_record(template_slot, template_format),
        load_admission_table(),
    )
    if not differences:
        return plan
    message = (
        f"the story sidecar comes from a {baseline.profile_id} hop, but this profile "
        f"does not write story history; pickup or flag bits {_bits(differences)} stay as "
        "in the template, so a chest may award its item again. Return with the matching "
        "story profile."
    )
    return replace(
        plan,
        issues=(
            *plan.issues,
            PlanIssue(
                field_group=_GROUP,
                field=_STORY,
                classification="preserve_target",
                severity="warning",
                message=message,
            ),
        ),
    )


def _bits(pairs: Iterable[tuple[int, int]]) -> str:
    return ", ".join(f"0x{index:03X}&{mask:02X}" for index, mask in pairs)


def _compared_masks(table: AdmissionTable) -> dict[int, int]:
    """Whole pickup bytes plus every admitted pickup or history bit; A2 and D4 compare these.
    Admitted story bits (stages 2a to 2d) are compared by the join (A1) and by D7 instead."""

    masks = dict.fromkeys(PICKUP_EVENTS, 0xFF)
    for entry in table.entries:
        if entry.admission == "admitted" and entry.entry_class in ("pickup", "history"):
            masks[entry.index] = masks.get(entry.index, 0) | entry.mask
    return masks


def _compared_differences(
    left: StoryRecord, right: StoryRecord, table: AdmissionTable
) -> list[tuple[int, int]]:
    return [
        (index, bits)
        for index, mask in sorted(_compared_masks(table).items())
        if (bits := (left.events[index] ^ right.events[index]) & mask)
    ]


def _record_failures(source: StoryRecord, template: StoryRecord, *, crossing: bool) -> list[str]:
    """The world-save test, or on a crossing profile the save-point test (G3') for a record
    on a window's save point, and the key decode."""

    reasons: list[str] = []
    for label, record in (("source", source), ("template", template)):
        test, problems = save_test(record, save_point_of(record) if crossing else None)
        if problems:
            reasons.append(f"{label} fails the {test} test: " + "; ".join(problems))
        if record.inventory_errors:
            reasons.append(f"{label} keys are unknown: {record.inventory_errors[0]}")
    return reasons


def _anchor_failures(
    source: StoryRecord, template: StoryRecord, table: AdmissionTable, *, facing_free: bool
) -> list[str]:
    """A1 and A2. With ``facing_free`` (both saves on one save point) the join compares the
    primary on map and tile only (A1')."""

    reasons: list[str] = []
    join = join_problems(source, template, table, compare_facing=not facing_free)
    if join:
        reasons.append("not a first-hop pair: " + "; ".join(join))
    differences = _compared_differences(source, template, table)
    if differences:
        reasons.append(
            f"source and template differ at pickup or flag bits {_bits(differences)}; "
            "if this save returns from the other platform, supply its story sidecar"
        )
    return reasons


def _ancestor(baseline: SidecarStory, source_format: StoryFormat) -> StoryRecord | str:
    """Decode the ancestor of a story_history sidecar (D0, D1), or say why it is unusable."""

    if not (baseline.profile_id or "").endswith(STORY_PROFILE_SUFFIXES):
        return (
            "story sidecar was not written by a story_history hop "
            f"(profile {baseline.profile_id or 'not recorded'})"
        )
    try:
        ancestor = record_from_regions(baseline.ancestor, source_format)
    except ValueError:
        return "story ancestor does not match the source platform"
    if ancestor.inventory_errors:
        return f"ancestor keys are unknown: {ancestor.inventory_errors[0]}"
    return ancestor


def _scope_failure(ancestor: StoryRecord, source: StoryRecord, table: AdmissionTable) -> str | None:
    scope = stage_1_scope(ancestor, source, table)
    if scope["within_scope"]:
        return None
    changed = [
        label
        for label, flag in (
            ("counter", scope["counter_changed"]),
            ("roster", scope["roster_changed"]),
            ("joined mask", scope["joined_changed"]),
            ("keys", scope["keys_changed"]),
            ("primary map", scope["primary_map_changed"]),
        )
        if flag
    ]
    if scope["story_events_changed"]:
        changed.append("story events " + ", ".join(scope["story_events_changed"]))
    return "outside stage 1a: " + ", ".join(changed)


def _scope(
    ancestor: StoryRecord,
    source: StoryRecord,
    table: AdmissionTable,
    *,
    crossing: bool,
    window: Window | None,
) -> str | None:
    """D3 for story_history profiles; D3' in the hop's window for crossing profiles. A
    crossing hop without one window has already failed W2, so its scope is not judged."""

    if not crossing:
        return _scope_failure(ancestor, source, table)
    return None if window is None else scope_failure(ancestor, source, table, window)


def _delta_failures(
    hop: tuple[StoryRecord, StoryRecord, StoryRecord],
    table: AdmissionTable,
    *,
    crossing: bool,
    window: Window | None,
) -> list[str]:
    """D3 scope (D3' for crossing profiles), D4 template-ancestor agreement, D5 admission and
    D6 set-only for bitfield entries. In a crossing window a nominated-only change is named
    as unsupported in that window, with the fallback, and another unadmitted change is
    followed by the route bans among its bits. On the arrive hop the window also admits the
    Factory chests (S3), set-only, which the table only nominates."""

    ancestor, source, template = hop
    scope = _scope(ancestor, source, table, crossing=crossing, window=window)
    reasons = [] if scope is None else [scope]
    disagree = _compared_differences(template, ancestor, table)
    if disagree:
        reasons.append(f"template and ancestor disagree at pickup or flag bits {_bits(disagree)}")
    chests = arrive_chests(window, ancestor, source)
    cleared: list[tuple[int, int]] = []
    for index in delta_events(ancestor, source) if crossing else differing_events(ancestor, source):
        before, after = ancestor.events[index], source.events[index]
        extra = chests.get(index, 0)
        reasons.extend(
            _change_failures(table, window, index, before, (after & ~extra) | (before & extra))
        )
        if bits := before & ~after & (table.admitted_bits(index, "bitfield") | extra):
            cleared.append((index, bits))
    if cleared:
        reasons.append(f"pickup or flag cleared: {_bits(cleared)}")
    return reasons


def _change_failures(
    table: AdmissionTable, window: Window | None, index: int, before: int, after: int
) -> list[str]:
    """D5 for one event change (none when ``after`` equals ``before``)."""

    if before == after:
        return []
    verdict, reason = table.change_verdict(index, before, after)
    if verdict == "nominated" and window is not None:
        return nominated_failures(window, table, index, before ^ after)
    if verdict != "admitted":
        return [reason, *([] if window is None else change_bans(window, index, before ^ after))]
    return []


def _merged(ancestor: StoryRecord, source: StoryRecord, template: StoryRecord, index: int) -> int:
    """``(template & ~c) | (source & c)`` with ``c = ancestor ^ source``. Stage 1a changes
    are set-only, so for them this equals ``template | c``."""

    changed = ancestor.events[index] ^ source.events[index]
    return (template.events[index] & ~changed) | (source.events[index] & changed)


def _delta_plan(
    plan: ConversionPlan,
    ancestor: StoryRecord,
    source: StoryRecord,
    template: StoryRecord,
    window: Window | None,
) -> ConversionPlan:
    """Own story_history and merge each admitted change the source made since the ancestor;
    ``window`` is the crossing window of the hop, or None on a stage-1a return. Where the
    tech plan alone writes 0x1E0 (a window across Spekkio's grant), the delta skips it, as it
    skips the events the location writer owns on a crossing return."""

    base = EVENTS_OFFSET[template.format_id]
    skipped = {_MAGIC_ACCESS} if tech_owns_magic(window) else set[int]()
    changed = (
        differing_events(ancestor, source) if window is None else delta_events(ancestor, source)
    )
    writes = tuple(
        PatchWrite(
            space="slot",
            field=f"{_STORY}.events[0x{index:03X}]",
            offset=base + index,
            length=1,
            encoding="u8",
            planner=_GROUP,
            value_preview=_merged(ancestor, source, template, index),
        )
        for index in changed
        if index not in skipped
    )
    note = (
        crossing_story_note(window, tata=is_tata_hop(ancestor, source))
        if window is not None
        else "Story is preserved except admitted chest bits and Truce Inn flags "
        "carried from the story sidecar"
    )
    warning = (
        stage_warning(len(writes), window, tata=is_tata_hop(ancestor, source))
        if window is not None
        else "Experimental story history, stage 1a (gameplay acceptance pending): "
        f"{len(writes)} event byte(s) gain admitted chest or Truce Inn flag bits set on "
        "the other platform. Counter, roster, keys, location, inn, fair and other events "
        "stay target-owned."
    )
    return replace(
        plan,
        owned_field_groups=(*plan.owned_field_groups, _GROUP),
        writes=(*plan.writes, *writes),
        issues=tuple(issue for issue in plan.issues if issue.field != _STORY),
        preserved_target_features=(
            *(feature for feature in plan.preserved_target_features if feature.field != _STORY),
            PreservedTargetFeature(
                field=f"{_STORY}.other_flags",
                class_="preserve_target",
                reason=note,
            ),
        ),
        warnings=(*plan.warnings, warning),
    )


def _rejected(plan: ConversionPlan, reasons: list[str]) -> ConversionPlan:
    # A route ban can fail on several records or entries; name it once.
    reason = "; ".join(dict.fromkeys(reasons))
    return replace(
        plan,
        blocked_field_groups=(
            *plan.blocked_field_groups,
            BlockedFieldGroup(group=_GROUP, reason=reason),
        ),
        issues=(
            *plan.issues,
            PlanIssue(
                field_group=_GROUP,
                field=_STORY,
                classification="blocked",
                severity="error",
                message=reason,
                default_action="blocked",
            ),
        ),
    )
