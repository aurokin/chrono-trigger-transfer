"""Transport the coupled shared tech state after character loadout validation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal, cast

from saveconv.core.plans.conversion_plan import (
    PatchWrite,
    PlanIssue,
    PlanLoss,
    PreservedTargetFeature,
)
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.ir import (
    CharacterCanonicalDict,
    ChronoTriggerIr,
    TechsCanonicalDict,
)
from saveconv.games.chrono_trigger.planners.character_fields import field_is_confirmed

_ArrayKey = Literal["counts", "single_masks", "dual_masks", "triple_masks"]
# Why the tech unit keeps the template's state, checked in this order; the first that applies
# wins. Callers match the code, never the message.
type TechPreservation = Literal[
    "loadout",
    "source_unconfirmed",
    "target_missing",
    "target_unconfirmed",
    "invalid",
    "magic_access",
    "tp_unconfirmed",
]
TECH_PRESERVATION_REASONS: Final[dict[TechPreservation, str]] = {
    "loadout": "Tech state retained because at least one source character loadout cannot transfer",
    "source_unconfirmed": "Source learned tech state is not confirmed",
    "target_missing": "Decoded target tech state is required to preserve unrelated flag bits",
    "target_unconfirmed": "Target tech flag bytes are not confirmed",
    "invalid": "Learned tech counts or masks are invalid or inconsistent",
    # Spekkio grants magic together with the story counter, so moving the grant mask alone
    # would give or remove magic outside the target's story.
    "magic_access": "Tech state retained because magic access differs from the target's story",
    "tp_unconfirmed": "Source TP totals or next-tech countdowns are unconfirmed or out of range",
}


@dataclass(frozen=True, slots=True, kw_only=True)
class TechPreservedFeature(PreservedTargetFeature):
    """The preserved tech unit, with the typed code whose message ``reason`` holds."""

    code: TechPreservation


def emit_tech_state(
    *,
    source: ChronoTriggerIr,
    target: object,
    target_format: str,
    loadouts_safe: bool,
    writes: list[PatchWrite],
    issues: list[PlanIssue],
    losses: list[PlanLoss],
    preserved: list[PreservedTargetFeature],
    magic_follows_story: bool = False,
) -> None:
    """Write shared TP, learned masks and magic access as one validated unit.

    Rock triples depend on accessories. A rejected loadout therefore prevents
    global tech transport, even when the ordinary character stats can transfer.
    Instruction and table comparisons live in character_runtime_static_evidence.json.
    ``magic_follows_story`` skips only the magic-access check, for the campaign story,
    which carries the magic-access flags with the event buffer; every other check, the TP
    confirmation included, still runs.
    """

    source_techs = source.canonical.get("techs")
    target_techs = target.canonical.get("techs") if isinstance(target, ChronoTriggerIr) else None
    code = _preservation(source, target, target_format, loadouts_safe, magic_follows_story)
    tp_values = _tp_values(source)
    if code is None and tp_values is None:
        code = "tp_unconfirmed"
    if code is not None:
        reason = TECH_PRESERVATION_REASONS[code]
        _preservation_losses(source, target, reason, losses)
        preserved.append(
            TechPreservedFeature(
                field="canonical.techs",
                class_="preserve_target",
                reason=reason,
                code=code,
            )
        )
        issues.append(
            PlanIssue(
                field_group="characters",
                field="canonical.techs",
                classification="preserve_target",
                severity="warning",
                message=reason,
                default_action="preserve_target",
            )
        )
        return

    assert source_techs is not None and target_techs is not None and tp_values is not None
    issues.extend(_unusual_tech_issues(source_techs))
    if target_format == "ds-raw":
        adapter = ds
        char_base, stride, tp_width = ds.STATUS_BLOCK_OFFSET, ds.STATUS_BLOCK_SIZE, 4
    elif target_format == "snes-raw":
        adapter = snes
        char_base, stride, tp_width = snes.CHARACTER_BLOCK_OFFSET, snes.CHARACTER_BLOCK_SIZE, 3
    else:
        raise ValueError(f"unsupported tech target format: {target_format}")

    groups: tuple[tuple[_ArrayKey, int, int], ...] = (
        ("counts", adapter.TECH_COUNTS_OFFSET, 0xFF),
        ("single_masks", adapter.TECH_SINGLE_MASKS_OFFSET, 0xFF),
        ("dual_masks", adapter.TECH_DUAL_MASKS_OFFSET, 0xE0),
        ("triple_masks", adapter.TECH_TRIPLE_MASKS_OFFSET, 0x80),
    )
    for key, offset, mask in groups:
        for index, value in enumerate(source_techs[key]):
            merged = (value & mask) | (target_techs[key][index] & (0xFF ^ mask))
            writes.append(_write(f"canonical.techs.{key}[{index}]", offset + index, merged))
    magic = (source_techs["magic_access_mask"] & 0x7F) | (target_techs["magic_access_mask"] & 0x80)
    writes.append(_write("canonical.techs.magic_access_mask", adapter.MAGIC_ACCESS_OFFSET, magic))
    for index, (name, total, remaining) in enumerate(tp_values):
        base = char_base + index * stride
        writes.extend(
            (
                _write(
                    f"canonical.characters.{name}.total_tp",
                    base + adapter.CHAR_TOTAL_TP_OFFSET,
                    total,
                    tp_width,
                ),
                _write(
                    f"canonical.characters.{name}.next_tech_tp",
                    base + adapter.CHAR_NEXT_TECH_TP_OFFSET,
                    remaining,
                    2,
                ),
            )
        )
        # Bit 0x10 (all eight singles learned) stops TP awards, so it follows the techs.
        flags = cast(CharacterCanonicalDict, source.canonical["characters"][name]).get("tech_flags")
        if isinstance(flags, int) and field_is_confirmed(source, name, "tech_flags"):
            writes.append(
                _write(
                    f"canonical.characters.{name}.tech_flags",
                    base + adapter.CHAR_TECH_FLAGS_OFFSET,
                    flags,
                )
            )



def _unusual_tech_issues(techs: TechsCanonicalDict) -> list[PlanIssue]:
    issues: list[PlanIssue] = []
    for name, count, mask in zip(
        snes.CHARACTER_NAMES, techs["counts"], techs["single_masks"], strict=True
    ):
        if mask != ((0xFF << (8 - count)) & 0xFF):
            issues.append(
                PlanIssue(
                    field_group="characters",
                    field=f"canonical.characters.{name}.techs",
                    classification="exact",
                    severity="warning",
                    message=(
                        f"{name}'s technique data is unusual in this save; "
                        "it is carried as it is"
                    ),
                    default_action="write",
                )
            )
    return issues


def _preservation_losses(
    source: ChronoTriggerIr,
    target: object,
    reason: str,
    losses: list[PlanLoss],
) -> None:
    """Retain skipped source semantics in loss reports without duplicating character losses."""

    source_techs = source.canonical.get("techs")
    target_techs = target.canonical.get("techs") if isinstance(target, ChronoTriggerIr) else None
    entries = _learned_tech_differences(source_techs, target_techs)
    entries.extend(_tp_differences(source, target))
    reported = {loss.field for loss in losses}
    losses.extend(
        PlanLoss(
            field=field,
            class_="lossy",
            reason=reason,
            source_value=value,
            written_value=retained,
            severity="warning",
        )
        for field, value, retained in entries
        if field not in reported
    )


def _learned_tech_differences(
    source_techs: TechsCanonicalDict | None, target_techs: TechsCanonicalDict | None
) -> list[tuple[str, object, object]]:
    entries: list[tuple[str, object, object]] = []
    if source_techs is not None:
        arrays: tuple[tuple[_ArrayKey, int], ...] = (
            ("counts", 0xFF),
            ("single_masks", 0xFF),
            ("dual_masks", 0xE0),
            ("triple_masks", 0x80),
        )
        for key, mask in arrays:
            values = source_techs[key]
            retained = target_techs[key] if target_techs is not None else None
            if retained is not None and [value & mask for value in values] == [
                value & mask for value in retained
            ]:
                continue
            entries.append((f"canonical.techs.{key}", values, retained))
        access = source_techs["magic_access_mask"]
        retained_access = target_techs["magic_access_mask"] if target_techs is not None else None
        if retained_access is None or access & 0x7F != retained_access & 0x7F:
            entries.append(("canonical.techs.magic_access_mask", access, retained_access))

    return entries


def _tp_differences(source: ChronoTriggerIr, target: object) -> list[tuple[str, object, object]]:
    entries: list[tuple[str, object, object]] = []
    for name in snes.CHARACTER_NAMES:
        character = cast(CharacterCanonicalDict, source.canonical["characters"][name])
        target_character: CharacterCanonicalDict = (
            cast(CharacterCanonicalDict, target.canonical["characters"][name])
            if isinstance(target, ChronoTriggerIr)
            else {}
        )
        fields: tuple[Literal["total_tp", "next_tech_tp"], ...] = ("total_tp", "next_tech_tp")
        for field in fields:
            value = character.get(field)
            retained = target_character.get(field)
            if value is not None and value != retained:
                entries.append((f"canonical.characters.{name}.{field}", value, retained))
    return entries


def _preservation(
    source: ChronoTriggerIr,
    target: object,
    target_format: str,
    loadouts_safe: bool,
    magic_follows_story: bool,
) -> TechPreservation | None:
    source_techs = source.canonical.get("techs")
    target_techs = target.canonical.get("techs") if isinstance(target, ChronoTriggerIr) else None
    code: TechPreservation | None = None
    if not loadouts_safe:
        code = "loadout"
    elif source.confidence.get("canonical.techs") != "confirmed":
        code = "source_unconfirmed"
    elif (
        not isinstance(target, ChronoTriggerIr) or target.meta["source"]["format"] != target_format
    ):
        code = "target_missing"
    elif target.confidence.get("canonical.techs") != "confirmed":
        code = "target_unconfirmed"
    elif (
        not _valid_techs(source_techs)
        or not _valid_techs(target_techs)
        or _unusual_learning_unsafe(source)
    ):
        code = "invalid"
    elif not magic_follows_story and _magic_access(source_techs) != _magic_access(target_techs):
        code = "magic_access"
    return code



def _unusual_learning_unsafe(source: ChronoTriggerIr) -> bool:
    # SNES skips TP awards via the maxed flag, before indexing the next tech.
    # A completed count with missing mask bits is safe only with that guard.
    techs = source.canonical.get("techs")
    assert techs is not None
    for name, count, mask in zip(
        snes.CHARACTER_NAMES, techs["counts"], techs["single_masks"], strict=True
    ):
        if count == 8 and mask != 0xFF:
            character = cast(CharacterCanonicalDict, source.canonical["characters"][name])
            flags = character.get("tech_flags")
            if not field_is_confirmed(source, name, "tech_flags") or not (
                isinstance(flags, int) and flags & 0x10
            ):
                return True
    return False


def _magic_access(techs: TechsCanonicalDict | None) -> int | None:
    return None if techs is None else techs["magic_access_mask"] & 0x7F


def _valid_techs(techs: TechsCanonicalDict | None) -> bool:
    if techs is None:
        return False
    for values, length in (
        (techs["counts"], 7),
        (techs["single_masks"], 7),
        (techs["dual_masks"], 15),
        (techs["triple_masks"], 15),
    ):
        if len(values) != length:
            return False
        if any(type(value) is not int or not 0 <= value <= 255 for value in values):
            return False
    magic = techs.get("magic_access_mask")
    if type(magic) is not int or not 0 <= magic <= 255:
        return False
    # Counts index the eight-entry learning sequence; masks independently select
    # available singles. Native saves can retain different values (M42).
    return all(count <= 8 for count in techs["counts"])


def _tp_values(source: ChronoTriggerIr) -> list[tuple[str, int, int]] | None:
    values: list[tuple[str, int, int]] = []
    for name in snes.CHARACTER_NAMES:
        character = cast(CharacterCanonicalDict, source.canonical["characters"][name])
        total = character.get("total_tp")
        remaining = character.get("next_tech_tp")
        if (
            not field_is_confirmed(source, name, "total_tp")
            or not field_is_confirmed(source, name, "next_tech_tp")
            or type(total) is not int
            or not 0 <= total <= 9_999_999
            or type(remaining) is not int
            or not 0 <= remaining <= 0xFFFF
        ):
            return None
        values.append((name, total, remaining))
    return values


def _write(field: str, offset: int, value: int, width: int = 1) -> PatchWrite:
    return PatchWrite(
        space="slot",
        field=field,
        offset=offset,
        length=width,
        encoding="u8" if width == 1 else f"u{width * 8}le",
        planner="characters",
        value_preview=value,
    )
