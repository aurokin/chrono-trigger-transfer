"""Capability-profile model describing allowed field-group ownership."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal

from saveconv.core.types import GameId


@dataclass(frozen=True, slots=True)
class CapabilityProfile:
    """Declare which field groups a target version may safely own."""

    profile_id: str
    game: GameId
    target_format: str
    write_enabled_field_groups: frozenset[str]
    description: str
    inventory_policy: Literal["direction_default", "source_shared"] = "direction_default"

    def can_write(self, field_group: str) -> bool:
        """Return whether ``field_group`` is owned by this profile."""

        return field_group in self.write_enabled_field_groups

    def to_dict(self) -> dict[str, object]:
        """Serialize to a stable diagnostics-friendly dictionary."""

        return {
            "profile_id": self.profile_id,
            "game": self.game,
            "target_format": self.target_format,
            "write_enabled_field_groups": sorted(self.write_enabled_field_groups),
            "description": self.description,
            "inventory_policy": self.inventory_policy,
        }


CHRONO_TRIGGER_DS_DEFAULT = CapabilityProfile(
    profile_id="chrono_trigger.ds.default",
    game="chrono-trigger",
    target_format="ds-raw",
    write_enabled_field_groups=frozenset(
        {
            "names",
            "resources",
            "party",
            "characters",
            "inventory",
            "progress",
            "ds_history",
            "options",
        }
    ),
    inventory_policy="source_shared",
    description=(
        "Default SNES->DS migration profile for names, resources, party, confirmed "
        "character stats and equipment, timer mirroring, and source-exact ordinary "
        "inventory. Template key items stay with its story. World/map work remains "
        "behind preservation boundaries."
    ),
)


CHRONO_TRIGGER_SNES_DEFAULT = CapabilityProfile(
    profile_id="chrono_trigger.snes.default",
    game="chrono-trigger",
    target_format="snes-raw",
    write_enabled_field_groups=frozenset(
        {
            "names",
            "resources",
            "party",
            "progress",
            "options",
            "inventory",
            "characters",
        }
    ),
    inventory_policy="source_shared",
    description=(
        "DS->SNES write profile for names, resources, party, verified character fields, "
        "shared ordinary inventory, and play time; template key items and story are preserved."
    ),
)


CHRONO_TRIGGER_DS_CAMPAIGN = replace(
    CHRONO_TRIGGER_DS_DEFAULT,
    profile_id="chrono_trigger.ds.campaign",
    inventory_policy="source_shared",
    write_enabled_field_groups=CHRONO_TRIGGER_DS_DEFAULT.write_enabled_field_groups
    | {"campaign_story"},
    description=(
        "Default: continue the source playthrough. The whole event buffer, location "
        "tuples, roster, joined mask and key items of a world save or a save-point field "
        "save (counter up to 0xD6) replace the template's, with complete player transfer. "
        "Battle scratch, the Proto Dome counter and DS-only event bits stay template-owned. "
        "On DS output the world copies and mode bytes, the join and era bytes and the tech "
        "registry are derived. The Blackbird gear stash is translated between encodings, and "
        "the Epoch and Dactyl state travels with the story. Validated against native and "
        "public saves offline (T1), by automated load, save and reload (T2), and by play "
        "after conversion (T3). To keep the template's story and move player state only, "
        "choose the default migration profile instead."
    ),
)

CHRONO_TRIGGER_SNES_CAMPAIGN = replace(
    CHRONO_TRIGGER_SNES_DEFAULT,
    profile_id="chrono_trigger.snes.campaign",
    inventory_policy="source_shared",
    write_enabled_field_groups=CHRONO_TRIGGER_SNES_DEFAULT.write_enabled_field_groups
    | {"campaign_story"},
    description=CHRONO_TRIGGER_DS_CAMPAIGN.description,
)

def default_profiles() -> tuple[CapabilityProfile, ...]:
    """Return the built-in capability profiles shipped by the package."""

    return (
        CHRONO_TRIGGER_DS_DEFAULT,
        CHRONO_TRIGGER_DS_CAMPAIGN,
        CHRONO_TRIGGER_SNES_DEFAULT,
        CHRONO_TRIGGER_SNES_CAMPAIGN,
    )
