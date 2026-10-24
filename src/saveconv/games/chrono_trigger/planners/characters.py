"""Characters planner for Chrono Trigger."""

from __future__ import annotations

from dataclasses import replace
from typing import cast

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PlanLoss,
    PreservedTargetFeature,
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.adapters.ds import (
    CHAR_ACCESSORY_OFFSET,
    CHAR_ARMOR_OFFSET,
    CHAR_BASE_EVADE_OFFSET,
    CHAR_BASE_HIT_OFFSET,
    CHAR_BASE_MAGDEF_OFFSET,
    CHAR_BASE_MAGIC_OFFSET,
    CHAR_BASE_MAX_HP_OFFSET,
    CHAR_BASE_POWER_OFFSET,
    CHAR_BASE_SPEED_OFFSET,
    CHAR_BASE_STAMINA_OFFSET,
    CHAR_CURRENT_ATTACK_OFFSET,
    CHAR_CURRENT_DEFENSE_OFFSET,
    CHAR_CURRENT_EVADE_OFFSET,
    CHAR_CURRENT_HIT_OFFSET,
    CHAR_CURRENT_MAGDEF_OFFSET,
    CHAR_CURRENT_MAGIC_OFFSET,
    CHAR_CURRENT_POWER_OFFSET,
    CHAR_CURRENT_SPEED_OFFSET,
    CHAR_CURRENT_STAMINA_OFFSET,
    CHAR_EXP_OFFSET,
    CHAR_HELMET_OFFSET,
    CHAR_HP_OFFSET,
    CHAR_LEVEL_OFFSET,
    CHAR_MAX_HP_OFFSET,
    CHAR_MAX_MP_OFFSET,
    CHAR_MP_OFFSET,
    CHAR_NEXT_LEVEL_EXP_OFFSET,
    CHAR_WEAPON_OFFSET,
    STATUS_BLOCK_OFFSET,
    STATUS_BLOCK_SIZE,
)
from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.crosswalk import snes_slot_equipment_to_ds
from saveconv.games.chrono_trigger.equipment_stats import DERIVED_FIELDS, INPUT_FIELDS, retarget
from saveconv.games.chrono_trigger.ir import CharacterCanonicalDict, ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.character_fields import (
    character_preservation_losses,
    field_is_confirmed,
    progression_preservation_reason,
)
from saveconv.games.chrono_trigger.planners.common import blocked_plan, planner_meta
from saveconv.games.chrono_trigger.planners.techs import emit_tech_state


class CharactersPlanner:
    """Plan character stat and equipment writes for SNES-to-DS conversion."""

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
    ):
        del policy
        source_ir = source
        if not isinstance(source_ir, ChronoTriggerIr):
            raise TypeError("characters planner expects ChronoTriggerIr source")
        meta = planner_meta(
            source_format=source_ir.meta["source"]["format"],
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
        characters = source_ir.canonical["characters"]
        if not any(
            key.startswith("canonical.characters.") and value == "confirmed"
            for key, value in source_ir.confidence.items()
        ):
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="character stats and equipment are not confirmed",
            )

        writes: list[PatchWrite] = []
        issues: list[PlanIssue] = []
        losses: list[PlanLoss] = []
        preserved: list[PreservedTargetFeature] = []

        loadouts_safe = True
        for char_index, name in enumerate(CHARACTER_NAMES):
            transferred = _emit_character_fields(
                writes=writes,
                losses=losses,
                issues=issues,
                preserved=preserved,
                name=name,
                block_base=STATUS_BLOCK_OFFSET + char_index * STATUS_BLOCK_SIZE,
                char_data=cast(CharacterCanonicalDict, characters[name]),
                source=source_ir,
            )
            loadouts_safe = loadouts_safe and transferred

        emit_tech_state(
            source=source_ir,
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
            issues=tuple(issues),
            losses=tuple(losses),
            preserved_target_features=tuple(preserved),
        )


def _u8_write(field: str, offset: int, value: int) -> PatchWrite:
    return PatchWrite(
        space="slot",
        field=field,
        offset=offset,
        length=1,
        encoding="u8",
        planner="characters",
        value_preview=value,
    )


def _u16_write(field: str, offset: int, value: int) -> PatchWrite:
    return PatchWrite(
        space="slot",
        field=field,
        offset=offset,
        length=2,
        encoding="u16le",
        planner="characters",
        value_preview=value,
    )


def _emit_character_fields(
    *,
    writes: list[PatchWrite],
    losses: list[PlanLoss],
    issues: list[PlanIssue],
    preserved: list[PreservedTargetFeature],
    name: str,
    block_base: int,
    char_data: CharacterCanonicalDict,
    source: ChronoTriggerIr,
) -> bool:
    if not char_data:
        return False
    equipment_writes = _equipment_writes(source, name, block_base, char_data.get("equipment", {}))
    reason = progression_preservation_reason(source, name, char_data)
    if reason is not None or equipment_writes is None:
        reason = reason or (
            "equipment lacks a confirmed same-category DS equivalent; "
            "preserving the entire target character to keep combat stats coherent"
        )
        losses.extend(character_preservation_losses(name, char_data, reason))
        preserved.append(
            PreservedTargetFeature(
                field=f"canonical.characters.{name}",
                class_="preserve_target",
                reason=reason,
            )
        )
        issues.append(
            PlanIssue(
                field_group="characters",
                field=f"canonical.characters.{name}",
                classification="blocked",
                severity="warning",
                message=reason,
                default_action="preserve_target",
            )
        )
        return False

    candidates: list[PatchWrite] = []
    scalar_fields = (
        ("level", CHAR_LEVEL_OFFSET, 1, char_data.get("level")),
        ("current_hp", CHAR_HP_OFFSET, 2, char_data.get("current_hp")),
        ("max_hp", CHAR_MAX_HP_OFFSET, 2, char_data.get("max_hp")),
        ("base_max_hp", CHAR_BASE_MAX_HP_OFFSET, 2, char_data.get("base_max_hp")),
        ("current_mp", CHAR_MP_OFFSET, 2, char_data.get("current_mp")),
        ("max_mp", CHAR_MAX_MP_OFFSET, 2, char_data.get("max_mp")),
    )
    for field, offset, width, value in scalar_fields:
        if value is not None:
            encode = _u8_write if width == 1 else _u16_write
            candidates.append(
                encode(f"canonical.characters.{name}.{field}", block_base + offset, value)
            )

    exp = char_data.get("exp")
    next_level_exp = char_data.get("next_level_exp")
    assert exp is not None and next_level_exp is not None
    candidates.append(
        PatchWrite(
            space="slot",
            field=f"canonical.characters.{name}.exp",
            offset=block_base + CHAR_EXP_OFFSET,
            length=4,
            encoding="u32le",
            planner="characters",
            value_preview=exp,
        )
    )
    candidates.append(
        _u16_write(
            f"canonical.characters.{name}.next_level_exp",
            block_base + CHAR_NEXT_LEVEL_EXP_OFFSET,
            next_level_exp,
        )
    )

    stats = char_data.get("stats", {})
    _emit_base_stats(candidates, name, block_base, stats)
    _emit_current_stats(candidates, name, block_base, stats)
    assert equipment_writes is not None
    candidates = _retargeted(source, name, char_data, equipment_writes, candidates)
    writes.extend(equipment_writes)
    prefix = f"canonical.characters.{name}."
    for write in candidates:
        if field_is_confirmed(source, name, write.field.removeprefix(prefix)):
            writes.append(write)
        else:
            preserved.append(
                PreservedTargetFeature(
                    field=write.field,
                    class_="preserve_target",
                    reason="source field is unconfirmed",
                )
            )
    return True


def _retargeted(
    source: ChronoTriggerIr,
    name: str,
    char_data: CharacterCanonicalDict,
    equipment_writes: list[PatchWrite],
    candidates: list[PatchWrite],
) -> list[PatchWrite]:
    """The derived stats as the DS menu computes them where its caps differ from the SNES's,
    for example a doubled Third Eye evade capped at 99. Needs every input and output
    confirmed; gear as the DS IDs the equipment writes hold."""

    prefix = f"canonical.characters.{name}."
    values: dict[str, int | None] = {
        "level": char_data.get("level"),
        "base_max_hp": char_data.get("base_max_hp"),
        "max_hp": char_data.get("max_hp"),
        **{f"stats.{key}": value for key, value in char_data.get("stats", {}).items()},
    }
    for write in equipment_writes:
        values[write.field.removeprefix(prefix)] = cast(int, write.value_preview)
    fields = (*INPUT_FIELDS, *DERIVED_FIELDS)
    if not all(
        values.get(field) is not None and field_is_confirmed(source, name, field)
        for field in fields
    ):
        return candidates
    changes = retarget(name, {field: cast(int, values[field]) for field in fields}, "snes", "ds")
    return [
        replace(write, value_preview=changes[field])
        if (field := write.field.removeprefix(prefix)) in changes
        else write
        for write in candidates
    ]


def _emit_base_stats(
    writes: list[PatchWrite], name: str, block_base: int, stats: dict[str, int | None]
) -> None:
    base_fields = (
        ("baseline_power", 0x3E),
        ("baseline_stamina", 0x3F),
        ("baseline_hit", 0x40),
        ("baseline_evade", 0x41),
        ("baseline_magic", 0x42),
        ("baseline_magdef", 0x43),
        ("base_power", CHAR_BASE_POWER_OFFSET),
        ("base_stamina", CHAR_BASE_STAMINA_OFFSET),
        ("base_speed", CHAR_BASE_SPEED_OFFSET),
        ("base_magic", CHAR_BASE_MAGIC_OFFSET),
        ("base_hit", CHAR_BASE_HIT_OFFSET),
        ("base_evade", CHAR_BASE_EVADE_OFFSET),
        ("base_magdef", CHAR_BASE_MAGDEF_OFFSET),
    )
    for stat_name, ds_offset in base_fields:
        value = stats.get(stat_name)
        if value is not None:
            writes.append(
                _u8_write(
                    f"canonical.characters.{name}.stats.{stat_name}",
                    block_base + ds_offset,
                    value,
                )
            )


def _emit_current_stats(
    writes: list[PatchWrite], name: str, block_base: int, stats: dict[str, int | None]
) -> None:
    current_fields = (
        ("current_power", CHAR_CURRENT_POWER_OFFSET),
        ("current_stamina", CHAR_CURRENT_STAMINA_OFFSET),
        ("current_speed", CHAR_CURRENT_SPEED_OFFSET),
        ("current_magic", CHAR_CURRENT_MAGIC_OFFSET),
        ("current_hit", CHAR_CURRENT_HIT_OFFSET),
        ("current_evade", CHAR_CURRENT_EVADE_OFFSET),
        ("current_magdef", CHAR_CURRENT_MAGDEF_OFFSET),
        ("current_attack", CHAR_CURRENT_ATTACK_OFFSET),
        ("current_defense", CHAR_CURRENT_DEFENSE_OFFSET),
    )
    for stat_name, ds_offset in current_fields:
        value = stats.get(stat_name)
        if value is not None:
            writes.append(
                _u8_write(
                    f"canonical.characters.{name}.stats.{stat_name}",
                    block_base + ds_offset,
                    value,
                )
            )


def _equipment_writes(
    source: ChronoTriggerIr,
    name: str,
    block_base: int,
    equipment: dict[str, int | None],
) -> list[PatchWrite] | None:
    slots = (
        ("weapon", CHAR_WEAPON_OFFSET),
        ("armor", CHAR_ARMOR_OFFSET),
        ("helmet", CHAR_HELMET_OFFSET),
        ("accessory", CHAR_ACCESSORY_OFFSET),
    )
    writes: list[PatchWrite] = []
    for slot, offset in slots:
        value = equipment.get(slot)
        if value is None or not field_is_confirmed(source, name, f"equipment.{slot}"):
            return None
        mapped = 0 if value == 0 else snes_slot_equipment_to_ds(slot, value)
        if mapped is None:
            return None
        writes.append(
            _u16_write(f"canonical.characters.{name}.equipment.{slot}", block_base + offset, mapped)
        )
    return writes
