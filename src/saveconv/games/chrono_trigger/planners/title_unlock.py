"""Opt-in, monotonic title unlock backed by source completion evidence."""

from dataclasses import replace

from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite, PlanIssue
from saveconv.games.chrono_trigger.adapters import ds, ds_settings
from saveconv.games.chrono_trigger.story_state import EVENTS_OFFSET, StoryFormat

TITLE_GROUP = "title_unlock"
SNES_TITLE_GATE = 0x1FE2
NO_PROOF_WARNING = (
    "New Game+ unlock skipped: source has no completed-game proof; no save output written."
)


def completion_proofs(raw: bytes, slot: bytes, fmt: StoryFormat) -> tuple[str, ...]:
    """The file's validated title gate and the selected slot's qualified event bits."""

    proofs: list[str] = []
    gate = raw[SNES_TITLE_GATE] != 0 if fmt == "snes-raw" else ds_settings.title_unlocked(raw)
    if gate:
        proofs.append(f"source {fmt} file title gate")
    events = EVENTS_OFFSET[fmt]
    if slot[events + 0x1CF] & 0x10:
        proofs.append("selected source slot event 0x1CF & 0x10 (New Game+ latch)")
    if fmt == "ds-raw" and slot[events + 0x1FB] & 0x45 == 0x45:
        proofs.append("selected DS source slot event 0x1FB & 0x45 == 0x45 (clear cycle)")
    return tuple(proofs)


def apply_title_unlock(
    plan: ConversionPlan,
    *,
    source: bytes,
    source_slot: bytes,
    target: bytes,
    source_format: StoryFormat,
    enabled: bool,
) -> ConversionPlan:
    """Grant file ownership only for this invocation; profiles never enable this group."""

    if not enabled:
        return plan
    target_ds = plan.meta.target_format == "ds-raw"
    # Refuse an unsupported destination even when its gate is already nonzero.
    if target_ds:
        ds_settings.validate_settings_record(target)
    proofs = completion_proofs(source, source_slot, source_format)
    if not proofs:
        return replace(
            plan,
            warnings=(*plan.warnings, NO_PROOF_WARNING),
            issues=(
                *plan.issues,
                PlanIssue(
                    TITLE_GROUP,
                    "preserve_target",
                    "warning",
                    NO_PROOF_WARNING,
                ),
            ),
        )
    offset, value = (ds_settings.TITLE_GATE_OFFSET, 1) if target_ds else (SNES_TITLE_GATE, 0xFF)
    message = "New Game+ completion proof: " + "; ".join(proofs) + ". "
    writes: tuple[PatchWrite, ...] = ()
    if target[offset]:
        message += "Destination title already unlocked; no file write needed."
    else:
        message += f"Unlock destination title at file offset 0x{offset:X}."
        writes = (PatchWrite("file", TITLE_GROUP, offset, 1, "u8", TITLE_GROUP, value),)
    return replace(
        plan,
        owned_field_groups=(*plan.owned_field_groups, TITLE_GROUP),
        writes=(*plan.writes, *writes),
        issues=(*plan.issues, PlanIssue(TITLE_GROUP, "derived", "info", message)),
    )


def output_skipped(plan: ConversionPlan) -> bool:
    """An unproven opt-in request produces a report but no save or sidecar."""

    return NO_PROOF_WARNING in plan.warnings


def file_owned_offsets(plan: ConversionPlan) -> set[int]:
    """Whitelisted file bytes, including the DS settings checksum maintained by its writer."""

    allowed: set[int] = set()
    expected = (
        ds_settings.TITLE_GATE_OFFSET if plan.meta.target_format == "ds-raw" else SNES_TITLE_GATE
    )
    for write in plan.writes:
        if write.space != "file":
            continue
        if (
            TITLE_GROUP not in plan.owned_field_groups
            or write.offset != expected
            or write.length != 1
        ):
            raise ValueError("undeclared or unsupported file write")
        allowed.add(expected)
        if plan.meta.target_format == "ds-raw":
            allowed.update(range(ds.SETTINGS_RECORD_OFFSET, ds.SETTINGS_RECORD_OFFSET + 4))
    return allowed
