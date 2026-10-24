"""Plan confirmed character writes into an existing SNES save slot."""

from __future__ import annotations

from dataclasses import replace
from typing import Final, cast

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PlanLoss,
    PreservedTargetFeature,
    SidecarCapture,
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.adapters.snes import (
    CHARACTER_BLOCK_OFFSET,
    CHARACTER_BLOCK_SIZE,
    CHARACTER_NAMES,
)
from saveconv.games.chrono_trigger.crosswalk import EMPTY_EQUIPMENT, ds_slot_equipment_to_snes
from saveconv.games.chrono_trigger.equipment_stats import (
    DERIVED_FIELDS,
    INPUT_FIELDS,
    derive,
    retarget,
)
from saveconv.games.chrono_trigger.inventory_state import ds_exclusive
from saveconv.games.chrono_trigger.ir import CharacterCanonicalDict, ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.character_fields import (
    character_preservation_losses,
    field_is_confirmed,
    progression_preservation_reason,
)
from saveconv.games.chrono_trigger.planners.common import blocked_plan, planner_meta
from saveconv.games.chrono_trigger.planners.techs import emit_tech_state

DS_ONLY_GEAR_REASON: Final[str] = (
    "DS-only gear unequipped on SNES; kept in the restoration sidecar"
)
_EQUIPMENT_OFFSETS = {"helmet": 0x27, "armor": 0x28, "weapon": 0x29, "accessory": 0x2A}
_STAT_OFFSETS = {
    "base_power": 0x0B,
    "base_stamina": 0x0C,
    "base_speed": 0x0D,
    "base_magic": 0x0E,
    "base_hit": 0x0F,
    "base_evade": 0x10,
    "base_magdef": 0x11,
    "baseline_power": 0x2F,
    "baseline_stamina": 0x30,
    "baseline_hit": 0x32,
    "baseline_evade": 0x33,
    "baseline_magic": 0x34,
    "baseline_magdef": 0x35,
    "current_power": 0x36,
    "current_stamina": 0x37,
    "current_speed": 0x38,
    "current_magic": 0x39,
    "current_hit": 0x3A,
    "current_evade": 0x3B,
    "current_magdef": 0x3C,
    "current_attack": 0x3D,
    "current_defense": 0x3E,
}


class ReverseCharactersPlanner:
    """Transfer shared loadouts while preserving characters with unsupported equipment."""

    field_group = "characters"

    def build_plan(
        self,
        *,
        source: object,
        source_slot: int | None,
        target: object,
        target_slot: int | None,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
    ) -> ConversionPlan:
        del policy
        if not isinstance(source, ChronoTriggerIr):
            raise TypeError("reverse characters planner expects ChronoTriggerIr source")
        meta = planner_meta(
            source_format=source.meta["source"]["format"],
            target_format=profile.target_format,
            target_profile=profile.profile_id,
            source_slot=source_slot,
            target_slot=target_slot,
        )
        if not profile.can_write(self.field_group):
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="target profile does not allow characters writes",
            )

        writes: list[PatchWrite] = []
        losses: list[PlanLoss] = []
        issues: list[PlanIssue] = []
        preserved: list[PreservedTargetFeature] = []
        captures: list[SidecarCapture] = []
        loadouts_safe = True
        for index, name in enumerate(CHARACTER_NAMES):
            character = cast(CharacterCanonicalDict, source.canonical["characters"][name])
            if not character:
                loadouts_safe = False
                continue
            block = CHARACTER_BLOCK_OFFSET + index * CHARACTER_BLOCK_SIZE
            equipment_writes, equipment_losses, unequipped = _map_equipment(
                source, name, character, block
            )
            if unequipped and not _derivable(source, name, character):
                equipment_losses.extend(
                    _equipment_loss(name, slot, value) for slot, value in unequipped.items()
                )
            equipment_losses.extend(_invalid_exp_losses(source, name, character))
            reason = progression_preservation_reason(source, name, character)
            if equipment_losses or reason is not None:
                loadouts_safe = False
                reason = reason or (
                    "unrepresentable character state; preserving the entire SNES character"
                )
                losses.extend(equipment_losses)
                reported_fields = {loss.field for loss in equipment_losses}
                losses.extend(
                    loss
                    for loss in character_preservation_losses(name, character, reason)
                    if loss.field not in reported_fields
                )
                preserved.append(
                    PreservedTargetFeature(
                        field=f"canonical.characters.{name}",
                        class_="preserve_target",
                        reason=reason,
                    )
                )
                issues.append(
                    PlanIssue(
                        field_group=self.field_group,
                        field=f"canonical.characters.{name}",
                        classification="blocked",
                        severity="warning",
                        message=reason,
                        default_action="preserve_target",
                    )
                )
                continue
            character_writes = list(equipment_writes)
            _append_confirmed_fields(source, name, character, block, character_writes, preserved)
            if unequipped:
                character_writes = _rederived(name, character, unequipped, character_writes)
                losses.extend(_unequipped_losses(name, unequipped))
                captures.extend(_unequipped_captures(name, unequipped))
            elif _derivable(source, name, character):
                character_writes = _retargeted(name, character, character_writes)
            writes.extend(character_writes)

        emit_tech_state(
            source=source,
            target=target,
            target_format=profile.target_format,
            loadouts_safe=loadouts_safe,
            writes=writes,
            issues=issues,
            losses=losses,
            preserved=preserved,
        )

        return ConversionPlan(
            meta=meta,
            owned_field_groups=(self.field_group,),
            writes=tuple(writes),
            losses=tuple(losses),
            issues=tuple(issues),
            preserved_target_features=tuple(preserved),
            sidecar_captures=tuple(captures),
        )


def _invalid_exp_losses(
    source: ChronoTriggerIr,
    name: str,
    character: CharacterCanonicalDict,
) -> list[PlanLoss]:
    exp = character.get("exp")
    if not field_is_confirmed(source, name, "exp") or exp is None or 0 <= exp <= 9_999_999:
        return []
    return [
        PlanLoss(
            field=f"canonical.characters.{name}.exp",
            class_="lossy",
            reason="EXP exceeds the confirmed shared range 0..9,999,999",
            source_value=exp,
        )
    ]


def _equipment_loss(name: str, slot: str, value: int | None) -> PlanLoss:
    return PlanLoss(
        field=f"canonical.characters.{name}.equipment.{slot}",
        class_="lossy",
        reason="equipment lacks a confirmed same-category SNES equivalent",
        source_value=value,
    )


def _map_equipment(
    source: ChronoTriggerIr,
    name: str,
    character: CharacterCanonicalDict,
    block: int,
) -> tuple[list[PatchWrite], list[PlanLoss], dict[str, int]]:
    """SNES equipment writes, the losses, and the DS-only gear (by slot) left unequipped:
    a DS-only item becomes the slot's SNES placeholder."""

    equipment = character.get("equipment", {})
    writes: list[PatchWrite] = []
    losses: list[PlanLoss] = []
    unequipped: dict[str, int] = {}
    for slot, offset in _EQUIPMENT_OFFSETS.items():
        value = equipment.get(slot)
        confirmed = field_is_confirmed(source, name, f"equipment.{slot}")
        if confirmed and value is not None and ds_exclusive(value, slot):
            unequipped[slot] = value
            snes_id = EMPTY_EQUIPMENT[slot][0]
        else:
            snes_id = (
                None
                if value is None
                else 0
                if value == 0
                else ds_slot_equipment_to_snes(slot, value)
            )
        if not confirmed or snes_id is None:
            losses.append(_equipment_loss(name, slot, value))
            continue
        writes.append(
            PatchWrite(
                space="slot",
                field=f"canonical.characters.{name}.equipment.{slot}",
                offset=block + offset,
                length=1,
                encoding="u8",
                planner="characters",
                value_preview=snes_id,
            )
        )
    return writes, losses, unequipped


def _values(character: CharacterCanonicalDict) -> dict[str, int | None]:
    """A character's fields by path relative to ``canonical.characters.<name>``."""

    values: dict[str, int | None] = {
        "level": character.get("level"),
        "base_max_hp": character.get("base_max_hp"),
        "max_hp": character.get("max_hp"),
        "current_hp": character.get("current_hp"),
    }
    values.update({f"stats.{k}": v for k, v in character.get("stats", {}).items()})
    values.update({f"equipment.{k}": v for k, v in character.get("equipment", {}).items()})
    return values


def _derivable(source: ChronoTriggerIr, name: str, character: CharacterCanonicalDict) -> bool:
    """Whether every input and output of the stat recompute is confirmed in the source."""

    values = _values(character)
    return all(
        values.get(field) is not None and field_is_confirmed(source, name, field)
        for field in (*INPUT_FIELDS, *DERIVED_FIELDS, "current_hp")
    )


def _rederived(
    name: str,
    character: CharacterCanonicalDict,
    unequipped: dict[str, int],
    writes: list[PatchWrite],
) -> list[PatchWrite]:
    """Recompute the menu-derived stats for the gear left after unequipping, as the SNES
    menu would, and lower current HP to the new max HP."""

    values = {field: value for field, value in _values(character).items() if value is not None}
    values.update({f"equipment.{slot}": EMPTY_EQUIPMENT[slot][1] for slot in unequipped})
    derived = derive(name, values, "snes")
    derived["current_hp"] = min(values["current_hp"], derived["max_hp"])
    return _replaced(name, derived, writes)


def _retargeted(
    name: str, character: CharacterCanonicalDict, writes: list[PatchWrite]
) -> list[PatchWrite]:
    """The derived stats as the SNES menu computes them where its caps differ from the DS's,
    for example a doubled Third Eye evade above 99."""

    values = {field: value for field, value in _values(character).items() if value is not None}
    return _replaced(name, retarget(name, values, "ds", "snes"), writes)


def _replaced(name: str, values: dict[str, int], writes: list[PatchWrite]) -> list[PatchWrite]:
    prefix = f"canonical.characters.{name}."
    return [
        replace(write, value_preview=values[field])
        if (field := write.field.removeprefix(prefix)) in values
        else write
        for write in writes
    ]


def _unequipped_losses(name: str, unequipped: dict[str, int]) -> list[PlanLoss]:
    return [
        PlanLoss(
            field=f"canonical.characters.{name}.equipment.{slot}",
            class_="lossy",
            reason=DS_ONLY_GEAR_REASON,
            source_value=value,
            written_value=EMPTY_EQUIPMENT[slot][0],
        )
        for slot, value in unequipped.items()
    ]


def _unequipped_captures(name: str, unequipped: dict[str, int]) -> list[SidecarCapture]:
    return [
        SidecarCapture(
            field=f"canonical.characters.{name}.equipment.{slot}",
            original_value=value,
            exported_value=EMPTY_EQUIPMENT[slot][0],
            reason=DS_ONLY_GEAR_REASON,
        )
        for slot, value in unequipped.items()
    ]


def _append_confirmed_fields(
    source: ChronoTriggerIr,
    name: str,
    character: CharacterCanonicalDict,
    block: int,
    writes: list[PatchWrite],
    preserved: list[PreservedTargetFeature],
) -> None:
    fields = [
        ("level", 0x12, 1, character.get("level")),
        ("exp", 0x13, 3, character.get("exp")),
        ("next_level_exp", 0x2B, 2, character.get("next_level_exp")),
        ("current_hp", 0x03, 2, character.get("current_hp")),
        ("base_max_hp", 0x05, 2, character.get("base_max_hp")),
        ("max_hp", 0x3F, 2, character.get("max_hp")),
        ("current_mp", 0x07, 2, character.get("current_mp")),
        ("max_mp", 0x09, 2, character.get("max_mp")),
    ]
    stats = character.get("stats", {})
    fields.extend(
        (f"stats.{field}", offset, 1, stats.get(field)) for field, offset in _STAT_OFFSETS.items()
    )
    for field, offset, length, value in fields:
        path = f"canonical.characters.{name}.{field}"
        if not field_is_confirmed(source, name, field) or value is None:
            preserved.append(
                PreservedTargetFeature(
                    field=path,
                    class_="preserve_target",
                    reason="source field is absent or unconfirmed",
                )
            )
            continue
        writes.append(
            PatchWrite(
                space="slot",
                field=path,
                offset=block + offset,
                length=length,
                encoding={1: "u8", 2: "u16le", 3: "u24le"}[length],
                planner="characters",
                value_preview=value,
            )
        )
