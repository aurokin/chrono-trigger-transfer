"""Shared confidence and loss accounting for character planners."""

from __future__ import annotations

from typing import cast

from saveconv.core.plans.conversion_plan import PlanLoss
from saveconv.games.chrono_trigger.equipment_stats import validate_level
from saveconv.games.chrono_trigger.ir import CharacterCanonicalDict, ChronoTriggerIr


def field_is_confirmed(source: ChronoTriggerIr, name: str, field: str) -> bool:
    """Honor specific confidence before a confirmed field-group fallback."""

    keys = [f"canonical.characters.{name}.{field}", f"canonical.characters.{field}"]
    if "." in field:
        group = field.split(".", 1)[0]
        keys.extend((f"canonical.characters.{name}.{group}", f"canonical.characters.{group}"))
    for key in keys:
        if key in source.confidence:
            return source.confidence[key] == "confirmed"
    return False


def character_preservation_losses(
    name: str,
    character: CharacterCanonicalDict,
    reason: str,
) -> list[PlanLoss]:
    """Account for every source value suppressed by whole-character preservation."""

    losses: list[PlanLoss] = []
    for field, value in character.items():
        values = (
            [(f"{field}.{key}", item) for key, item in cast(dict[str, object], value).items()]
            if isinstance(value, dict)
            else [(field, value)]
        )
        for path, item in values:
            if item is not None:
                losses.append(
                    PlanLoss(
                        field=f"canonical.characters.{name}.{path}",
                        class_="lossy",
                        reason=reason,
                        source_value=item,
                    )
                )
    return losses


def progression_preservation_reason(
    source: ChronoTriggerIr,
    name: str,
    character: CharacterCanonicalDict,
) -> str | None:
    """Level, cumulative EXP and the next-level countdown must move together."""

    level = character.get("level")
    if level is not None:
        validate_level(name, level)
    for field in ("level", "exp", "next_level_exp"):
        if character.get(field) is None or not field_is_confirmed(source, name, field):
            return (
                f"source {field} is absent or unconfirmed; preserve the entire character "
                "to keep level, EXP, next-level countdown and growth stats coherent"
            )
    return None
