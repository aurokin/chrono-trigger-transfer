"""Spekkio's grant as one unit, on a story-crossing return across counter 0x4D.

Implements docs/research/story-stage3-plan.md (section 2, the Spekkio unit; section 3, reuse
in 2e). These checks belong to a hop whose ancestor stands below 0x4D and whose source stands
at or above it, all three records in one window; they know nothing about a window's pairs, so
a later window that spans the grant reuses them unchanged.

- W5' (``grant_failures``): the ancestor and template hold no magic access; the source's
  ``0x1E0&7F`` is exactly the grant to its active party, with Crono active and Robo not (G1);
  every tech byte and TP value equals the origin's except, per granted member, count
  ``c <= 2 -> 3``, single mask ``|E0`` and next-tech TP ``0xA0`` (Marle ``0x96``) (G2).
- O1 (``spekkio_tech_plan``): the one override of the default magic-access preservation
  (docs/research/magic-access-default-risk.md). It applies only when the tech plan kept the
  template's techs for the ``magic_access`` code alone: it re-emits the tech unit from the
  source with only that check disabled, and anything still preserved rejects the hop. M3 then
  checks each granted member's planned count and next-tech TP.
- ``output_failures``: the planned ``0x1E0`` write is ``(source & 7F) | (template & 80)``,
  and M1 (tech count ``>= 3`` exactly with the member's bit) holds on the planned output.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import replace
from typing import Final, Literal, NamedTuple, cast

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PlanLoss,
    PreservedTargetFeature,
)
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.ir import (
    CharacterCanonicalDict,
    ChronoTriggerIr,
    TechsCanonicalDict,
)
from saveconv.games.chrono_trigger.planners.tech_registry import apply_tech_registry
from saveconv.games.chrono_trigger.planners.techs import (
    TECH_PRESERVATION_REASONS,
    TechPreservedFeature,
    emit_tech_state,
)
from saveconv.games.chrono_trigger.story_state import StoryRecord
from saveconv.games.chrono_trigger.verified_party import PARTY_ID_TO_NAME

SPEKKIO_COUNTER: Final[int] = 0x4D
UNIT: Final[str] = "Spekkio's grant must move as one unit: "
MAGIC_FIELD: Final[str] = "canonical.techs.magic_access_mask"
_MAGIC_ACCESS: Final[int] = 0x1E0
_CRONO, _ROBO = 0, 3
# The members the grant teaches (Crono, Marle, Lucca, Frog) and the next-tech TP it sets.
GRANT_TP: Final[dict[int, int]] = {0: 0xA0, 1: 0x96, 2: 0xA0, 4: 0xA0}
_GRANT_COUNT: Final[int] = 3
_GRANT_SINGLE: Final[int] = 0xE0
# Spekkio sets 0x40 together with Crono's bit; it names no one.
_COMPANION: Final[int] = 0x40
# The bits of the dual and triple masks the tech plan writes.
_COMBO_MASKS: Final[tuple[tuple[Literal["dual_masks", "triple_masks"], int], ...]] = (
    ("dual_masks", 0xE0),
    ("triple_masks", 0x80),
)


def crosses_spekkio(ancestor: StoryRecord, source: StoryRecord) -> bool:
    """Whether the leg played Spekkio's grant: the ancestor stands below 0x4D, the source at or
    above it."""

    return ancestor.events[0] < SPEKKIO_COUNTER <= source.events[0]


def _active(record: StoryRecord) -> list[int]:
    """The members in roster positions 0-2, in order."""

    return [member for member in record.roster[:3] if member in PARTY_ID_TO_NAME]


def _named(members: Iterable[int]) -> str:
    """A member set, named in character order, or "none"."""

    names = [PARTY_ID_TO_NAME[member] for member in sorted(members)]
    return "{" + ", ".join(names) + "}" if names else "none"


def granted(source: StoryRecord) -> list[int]:
    """The members whose grant the source holds, among those Spekkio teaches."""

    return [member for member in GRANT_TP if source.events[_MAGIC_ACCESS] >> member & 1]


def _expected_grant(source: StoryRecord) -> int | None:
    """G1: the 0x1E0&7F value the grant gives the source's active party (positions 0-2), or
    None when Crono is not active or Robo is (no such grant is admitted)."""

    active = _active(source)
    if _CRONO not in active or _ROBO in active:
        return None
    return _COMPANION | sum(1 << member for member in active if member in GRANT_TP)


class _MemberTechs(NamedTuple):
    """One member's tech count, single-tech mask, next-tech TP and total TP."""

    learned: int
    single: int
    next_tp: int | None
    total_tp: int | None


def _member_techs(ir: ChronoTriggerIr, techs: TechsCanonicalDict, member: int) -> _MemberTechs:
    character = cast(CharacterCanonicalDict, ir.canonical["characters"][CHARACTER_NAMES[member]])
    return _MemberTechs(
        techs["counts"][member],
        techs["single_masks"][member],
        character.get("next_tech_tp"),
        character.get("total_tp"),
    )


def _member_differs(member: int, after: _MemberTechs, before: _MemberTechs, taught: bool) -> bool:
    """G2 for one member: equal total TP, and the grant's delta when ``taught``, else equal
    techs and next-tech TP."""

    if after.total_tp != before.total_tp:
        return True
    if taught:
        expected = (_GRANT_COUNT, before.single | _GRANT_SINGLE, GRANT_TP[member])
        return before.learned >= _GRANT_COUNT or after[:3] != expected
    return after[:3] != before[:3]


def _delta_failures(
    source: StoryRecord, source_ir: ChronoTriggerIr, origin_ir: ChronoTriggerIr
) -> list[str]:
    """G2: the source's techs and TP against the origin's, beyond the grant."""

    source_techs, origin_techs = source_ir.canonical.get("techs"), origin_ir.canonical.get("techs")
    if source_techs is None or origin_techs is None:
        return [UNIT + "the source or origin tech state is not decoded"]
    taught = set(granted(source))
    differing = [
        name
        for member, name in enumerate(CHARACTER_NAMES)
        if _member_differs(
            member,
            _member_techs(source_ir, source_techs, member),
            _member_techs(origin_ir, origin_techs, member),
            member in taught,
        )
    ]
    if any(
        [value & mask for value in source_techs[key]]
        != [value & mask for value in origin_techs[key]]
        for key, mask in _COMBO_MASKS
    ):
        differing.append("dual or triple techs")
    if not differing:
        return []
    return [UNIT + "techs or TP differ from the origin beyond the grant: " + ", ".join(differing)]


def grant_failures(
    hop: tuple[StoryRecord, StoryRecord, StoryRecord],
    source_ir: ChronoTriggerIr,
    origin_ir: ChronoTriggerIr,
) -> list[str]:
    """W5' on (ancestor, source, template): no magic access before the grant, G1 and G2
    against the origin, whose tech IR is the template's."""

    ancestor, source, template = hop
    reasons = [
        f"{UNIT}the {label} already holds magic access 0x{record.events[_MAGIC_ACCESS] & 0x7F:02X}"
        for label, record in (("ancestor", ancestor), ("template", template))
        if record.events[_MAGIC_ACCESS] & 0x7F
    ]
    held = source.events[_MAGIC_ACCESS] & 0x7F
    if held != _expected_grant(source):
        members = [member for member in range(5) if held >> member & 1]
        reasons.append(
            f"{UNIT}source magic access {_named(members)} is not the grant to the active "
            f"party {_named(_active(source))}"
        )
    reasons.extend(_delta_failures(source, source_ir, origin_ir))
    return reasons


def grant_write_failures(writes: Sequence[PatchWrite], members: Iterable[int]) -> list[str]:
    """M3: each granted member's planned next-tech TP is the grant's and its count is 3."""

    planned = {write.field: write.value_preview for write in writes}
    reasons: list[str] = []
    for member in members:
        name = CHARACTER_NAMES[member]
        tp = planned.get(f"canonical.characters.{name}.next_tech_tp")
        if tp != GRANT_TP[member]:
            reasons.append(f"{UNIT}planned next-tech TP for {name} is {tp}, not {GRANT_TP[member]}")
        count = planned.get(f"canonical.techs.counts[{member}]")
        if count != _GRANT_COUNT:
            reasons.append(f"{UNIT}planned tech count for {name} is {count}, not {_GRANT_COUNT}")
    return reasons


def _reemitted_tech_plan(
    plan: ConversionPlan, source_ir: ChronoTriggerIr, target: ChronoTriggerIr, unit: str
) -> tuple[ConversionPlan, tuple[PatchWrite, ...] | None, list[str]]:
    """The plan with the tech unit re-emitted from the source with magic access following the
    story, the re-emitted writes (None when nothing applied) and the rejections.

    It applies only when the tech plan kept the template's techs for the ``magic_access`` code
    alone; the plan comes back unchanged otherwise. When the re-emit still preserves, the plan
    stays unchanged and the reasons say why; the unit is never written in part.
    """

    codes = [f.code for f in plan.preserved_target_features if isinstance(f, TechPreservedFeature)]
    if codes != ["magic_access"]:
        return plan, None, []
    writes: list[PatchWrite] = []
    issues: list[PlanIssue] = []
    losses: list[PlanLoss] = []
    preserved: list[PreservedTargetFeature] = []
    # The magic-access check runs after the loadout check, so the loadouts were safe.
    emit_tech_state(
        source=source_ir,
        target=target,
        target_format=plan.meta.target_format,
        loadouts_safe=True,
        writes=writes,
        issues=issues,
        losses=losses,
        preserved=preserved,
        magic_follows_story=True,
    )
    if issues or losses or preserved:
        kept = [issue.message for issue in issues] or ["the re-plan reported a loss"]
        return (
            plan,
            None,
            [f"{unit}the tech plan still keeps the target's techs: {r}" for r in kept],
        )
    reason = TECH_PRESERVATION_REASONS["magic_access"]
    replanned = replace(
        plan,
        writes=(*plan.writes, *writes),
        losses=tuple(loss for loss in plan.losses if loss.reason != reason),
        issues=tuple(
            issue
            for issue in plan.issues
            if (issue.field, issue.message) != ("canonical.techs", reason)
        ),
        preserved_target_features=tuple(
            f for f in plan.preserved_target_features if not isinstance(f, TechPreservedFeature)
        ),
    )
    return apply_tech_registry(replanned, target=target), tuple(writes), []


def story_magic_tech_plan(
    plan: ConversionPlan, source_ir: ChronoTriggerIr, target: ChronoTriggerIr
) -> tuple[ConversionPlan, list[str]]:
    """The plan with the tech unit carried from the source when only magic access kept it,
    for transports whose story owns the magic-access flags; plus any rejections."""

    replanned, _, reasons = _reemitted_tech_plan(plan, source_ir, target, "campaign story: ")
    return replanned, reasons


def spekkio_tech_plan(
    plan: ConversionPlan,
    source: StoryRecord,
    source_ir: ChronoTriggerIr,
    target: ChronoTriggerIr,
) -> tuple[ConversionPlan, bool, list[str]]:
    """O1: the plan with the tech unit re-emitted from the source, whether the override
    applied, and its rejections.

    Call only on a return across Spekkio's grant whose ``grant_failures`` are empty. It
    applies only when the tech plan kept the template's techs for the ``magic_access`` code
    alone; the plan comes back unchanged otherwise, so the player guard and W5' still reject.
    When the re-emit still preserves, the hop rejects and the plan stays unchanged; O1 never
    writes part of the unit.
    """

    replanned, writes, reasons = _reemitted_tech_plan(plan, source_ir, target, UNIT)
    if writes is None:
        return replanned, False, reasons
    return replanned, True, grant_write_failures(writes, granted(source))


def _m1_failures(magic: int, counts: Sequence[int]) -> list[str]:
    """M1 on the planned output: tech count >= 3 exactly for the members whose bit is set."""

    differing = [
        CHARACTER_NAMES[member]
        for member in GRANT_TP
        if (counts[member] >= _GRANT_COUNT) != bool(magic >> member & 1)
    ]
    if not differing:
        return []
    return [
        f"magic access 0x1E0 does not match the tech counts: planned output 0x1E0 is "
        f"0x{magic:02X} for " + ", ".join(differing)
    ]


def output_failures(
    plan: ConversionPlan,
    hop: tuple[StoryRecord, StoryRecord, StoryRecord],
    template_slot: bytes,
) -> list[str]:
    """W5' and M1 on the planned output of a return across Spekkio's grant: the tech plan
    writes the source's grant, and the output's counts (the tech writes, else the template's)
    agree with its magic access."""

    _, source, template = hop
    planned = {write.field: write.value_preview for write in plan.writes}
    reasons: list[str] = []
    expected = (source.events[_MAGIC_ACCESS] & 0x7F) | (template.events[_MAGIC_ACCESS] & 0x80)
    if planned.get(MAGIC_FIELD) != expected:
        reasons.append(UNIT + "the tech plan keeps the template's magic access")
    offset = (ds if template.format_id == "ds-raw" else snes).TECH_COUNTS_OFFSET
    counts = [
        cast(int, planned.get(f"canonical.techs.counts[{member}]", template_slot[offset + member]))
        for member in range(len(CHARACTER_NAMES))
    ]
    magic = cast(int, planned.get(MAGIC_FIELD, template.events[_MAGIC_ACCESS]))
    reasons.extend(_m1_failures(magic, counts))
    return reasons
