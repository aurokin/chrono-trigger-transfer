"""Characters planner for Chrono Trigger."""

from __future__ import annotations

from typing import cast

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanAssumption,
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
    CHAR_BASE_MAGIC_OFFSET,
    CHAR_BASE_POWER_OFFSET,
    CHAR_BASE_SPEED_OFFSET,
    CHAR_BASE_STAMINA_OFFSET,
    CHAR_CURRENT_EVADE_OFFSET,
    CHAR_CURRENT_HIT_OFFSET,
    CHAR_CURRENT_MAGIC_OFFSET,
    CHAR_CURRENT_POWER_OFFSET,
    CHAR_CURRENT_SPEED_OFFSET,
    CHAR_CURRENT_STAMINA_OFFSET,
    CHAR_HELMET_OFFSET,
    CHAR_HP_OFFSET,
    CHAR_LEVEL_COPY_OFFSET,
    CHAR_LEVEL_OFFSET,
    CHAR_MAX_HP_MIRROR_OFFSET,
    CHAR_MAX_HP_OFFSET,
    CHAR_WEAPON_OFFSET,
    STATUS_BLOCK_OFFSET,
    STATUS_BLOCK_SIZE,
)
from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.crosswalk import snes_equipment_to_ds
from saveconv.games.chrono_trigger.ir import CharacterCanonicalDict, ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.common import blocked_plan, planner_meta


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
        del target, policy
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
        stats_confirmed = source_ir.confidence.get("canonical.characters.stats") == "confirmed"
        equip_confirmed = source_ir.confidence.get("canonical.characters.equipment") == "confirmed"
        if not stats_confirmed and not equip_confirmed:
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="character stats and equipment are not confirmed",
            )

        writes: list[PatchWrite] = []
        assumptions: list[PlanAssumption] = []
        issues: list[PlanIssue] = []
        losses: list[PlanLoss] = []
        preserved: list[PreservedTargetFeature] = []

        for char_index, name in enumerate(CHARACTER_NAMES):
            _emit_character_fields(
                writes=writes,
                assumptions=assumptions,
                losses=losses,
                issues=issues,
                preserved=preserved,
                name=name,
                block_base=STATUS_BLOCK_OFFSET + char_index * STATUS_BLOCK_SIZE,
                char_data=cast(CharacterCanonicalDict, characters[name]),
                stats_confirmed=stats_confirmed,
                equip_confirmed=equip_confirmed,
            )

        # MP is not located in DS; preserve target
        preserved.append(PreservedTargetFeature(
            field="canonical.characters.current_mp",
            class_="preserve_target",
            reason="DS MP field location is unknown; preserving target template value",
        ))
        issues.append(PlanIssue(
            field_group=self.field_group,
            field="canonical.characters.current_mp",
            classification="preserve_target",
            severity="info",
            message="DS MP field location is unknown; preserving target template value",
            default_action="preserve_target",
        ))

        return ConversionPlan(
            meta=meta,
            owned_field_groups=(self.field_group,),
            writes=tuple(writes),
            assumptions=tuple(assumptions),
            issues=tuple(issues),
            losses=tuple(losses),
            preserved_target_features=tuple(preserved),
        )


def _u8_write(field: str, offset: int, value: int) -> PatchWrite:
    return PatchWrite(
        space="slot", field=field, offset=offset,
        length=1, encoding="u8", planner="characters",
        value_preview=value,
    )


def _u16_write(field: str, offset: int, value: int) -> PatchWrite:
    return PatchWrite(
        space="slot", field=field, offset=offset,
        length=2, encoding="u16le", planner="characters",
        value_preview=value,
    )


def _emit_character_fields(
    *,
    writes: list[PatchWrite],
    assumptions: list[PlanAssumption],
    losses: list[PlanLoss],
    issues: list[PlanIssue],
    preserved: list[PreservedTargetFeature],
    name: str,
    block_base: int,
    char_data: CharacterCanonicalDict,
    stats_confirmed: bool,
    equip_confirmed: bool,
) -> None:
    level = char_data.get("level")
    if level is not None:
        writes.append(
            _u16_write(
                f"canonical.characters.{name}.level",
                block_base + CHAR_LEVEL_OFFSET,
                level,
            )
        )
        writes.append(
            _u16_write(
                f"canonical.characters.{name}.level_copy",
                block_base + CHAR_LEVEL_COPY_OFFSET,
                level,
            )
        )
        assumptions.append(
            PlanAssumption(
                field=f"canonical.characters.{name}.level_copy",
                class_="derived",
                reason="DS level copy field mirrors level",
                chosen_value=level,
            )
        )

    hp = char_data.get("current_hp")
    if hp is not None:
        writes.append(
            _u16_write(
                f"canonical.characters.{name}.current_hp",
                block_base + CHAR_HP_OFFSET,
                hp,
            )
        )
    max_hp = char_data.get("max_hp")
    if max_hp is not None:
        writes.append(
            _u16_write(
                f"canonical.characters.{name}.max_hp",
                block_base + CHAR_MAX_HP_OFFSET,
                max_hp,
            )
        )
        writes.append(
            _u16_write(
                f"canonical.characters.{name}.max_hp_mirror",
                block_base + CHAR_MAX_HP_MIRROR_OFFSET,
                max_hp,
            )
        )

    exp = char_data.get("exp")
    if exp is not None:
        preserved.append(
            PreservedTargetFeature(
                field=f"canonical.characters.{name}.exp",
                class_="preserve_target",
                reason=(
                    "DS EXP field remains provisional; preserving target template value"
                ),
            )
        )
        issues.append(
            PlanIssue(
                field_group="characters",
                field=f"canonical.characters.{name}.exp",
                classification="preserve_target",
                severity="info",
                message=(
                    "DS EXP field remains provisional; preserving target template value"
                ),
                default_action="preserve_target",
            )
        )

    stats = char_data.get("stats")
    if stats is not None and stats_confirmed:
        _emit_base_stats(writes, name, block_base, stats)
        _emit_current_stats(writes, name, block_base, stats)

    equipment = char_data.get("equipment")
    if equipment is not None and equip_confirmed:
        _emit_equipment(writes, losses, issues, preserved, name, block_base, equipment)


def _emit_base_stats(
    writes: list[PatchWrite], name: str, block_base: int, stats: dict[str, int | None]
) -> None:
    base_fields = (
        ("base_power", CHAR_BASE_POWER_OFFSET),
        ("base_stamina", CHAR_BASE_STAMINA_OFFSET),
        ("base_speed", CHAR_BASE_SPEED_OFFSET),
        ("base_magic", CHAR_BASE_MAGIC_OFFSET),
        ("base_hit", CHAR_BASE_HIT_OFFSET),
        ("base_evade", CHAR_BASE_EVADE_OFFSET),
    )
    for stat_name, ds_offset in base_fields:
        value = stats.get(stat_name)
        if value is not None:
            writes.append(_u8_write(
                f"canonical.characters.{name}.stats.{stat_name}",
                block_base + ds_offset, value,
            ))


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
    )
    for stat_name, ds_offset in current_fields:
        value = stats.get(stat_name)
        if value is not None:
            writes.append(_u8_write(
                f"canonical.characters.{name}.stats.{stat_name}",
                block_base + ds_offset, value,
            ))


def _emit_equipment(
    writes: list[PatchWrite],
    losses: list[PlanLoss],
    issues: list[PlanIssue],
    preserved: list[PreservedTargetFeature],
    name: str,
    block_base: int,
    equipment: dict[str, int | None],
) -> None:
    slots = (
        ("weapon", CHAR_WEAPON_OFFSET),
        ("armor", CHAR_ARMOR_OFFSET),
        ("helmet", CHAR_HELMET_OFFSET),
        ("accessory", CHAR_ACCESSORY_OFFSET),
    )
    for slot_name, ds_offset in slots:
        snes_id = equipment.get(slot_name)
        if snes_id is None or snes_id == 0:
            writes.append(_u16_write(
                f"canonical.characters.{name}.equipment.{slot_name}",
                block_base + ds_offset, 0,
            ))
            continue
        ds_id = snes_equipment_to_ds(snes_id)
        if ds_id is None:
            issues.append(PlanIssue(
                field_group="characters",
                field=f"canonical.characters.{name}.equipment.{slot_name}",
                classification="lossy",
                severity="warning",
                message=(
                    f"SNES equipment ID 0x{snes_id:02X} has no DS equivalent; "
                    "preserving target"
                ),
            ))
            preserved.append(PreservedTargetFeature(
                field=f"canonical.characters.{name}.equipment.{slot_name}",
                class_="preserve_target",
                reason=f"SNES equipment ID 0x{snes_id:02X} has no DS equivalent",
            ))
            losses.append(PlanLoss(
                field=f"canonical.characters.{name}.equipment.{slot_name}",
                class_="lossy",
                reason=f"SNES equipment ID 0x{snes_id:02X} has no DS equivalent",
                source_value=snes_id,
            ))
            continue
        writes.append(_u16_write(
            f"canonical.characters.{name}.equipment.{slot_name}",
            block_base + ds_offset, ds_id,
        ))
