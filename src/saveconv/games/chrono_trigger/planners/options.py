"""Translate native player preferences without copying platform menu state."""

from dataclasses import replace
from typing import cast

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanAssumption,
    PreservedTargetFeature,
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr


def _options(ir: ChronoTriggerIr) -> list[int] | None:
    raw = ir.native["source"]["format_specific"].get("options_bytes")
    if not isinstance(raw, list):
        return None
    return [value for value in cast(list[object], raw)
            if isinstance(value, int) and 0 <= value <= 255]


def apply_options(
    plan: ConversionPlan, *, source: ChronoTriggerIr, target: object,
    profile: CapabilityProfile,
) -> ConversionPlan:
    """Own masked preferences in both player-state and campaign profiles.

    DS stores negative menu/battle-memory flags and the reverse battle-mode enum.
    Its independent battle-memory selector must agree with its two legacy flags.
    """
    if not profile.can_write("options") or not isinstance(target, ChronoTriggerIr):
        return plan
    src, dst = _options(source), _options(target)
    if src is None or dst is None or len(src) != 12 or len(dst) != 12:
        return replace(plan, preserved_target_features=(
            *plan.preserved_target_features,
            PreservedTargetFeature(
                field="canonical.options", class_="preserve_target",
                reason="Source or target preference bytes are absent or invalid; "
                                   "preserve destination settings."),
        ))
    forward = plan.meta.target_format == "ds-raw"
    out = dst.copy()
    out[0] = (dst[0] & ~0x67) | ((src[0] ^ 0x60) & 0x67)
    out[1] = src[1] ^ 0xC0
    if forward:
        out[2] = (dst[2] & ~3) | (((out[1] >> 6) ^ 3) & 3)
    offset = 0xD7E if forward else 0x590
    preserved = (
        "button assignments (platform action sets differ)",
        "battle gauge/status-bar layout (different platform choices)",
        "sound output, movement and other platform-specific flags",
        "DS control mode, shortcuts, movies, help, game mode and language",
    )
    writes = tuple(
        PatchWrite(space="slot", field=f"canonical.options.byte_{index}", offset=offset + index,
                   length=1, encoding="u8", planner="options", value_preview=out[index])
        for index in range(3 if forward else 2)
    )
    return replace(
        plan, owned_field_groups=(*plan.owned_field_groups, "options"),
        writes=(*plan.writes, *writes),
        assumptions=(*plan.assumptions, PlanAssumption(
            field="canonical.options", class_="derived",
            reason="Source battle/message speed, battle mode, menu/battle/tech cursor memory "
                   "and window background; invert mode and memory flags for the other platform.",
            source_value=src[:3], chosen_value=out[:3],
        )),
        preserved_target_features=(*plan.preserved_target_features, *(
            PreservedTargetFeature(field=f"canonical.options.preserved_{index}",
                                   class_="preserve_target", reason=reason)
            for index, reason in enumerate(preserved)
        )),
    )
