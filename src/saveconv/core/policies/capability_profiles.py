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
    checkpoint_policy: Literal["none", "cathedral", "rescue"] = "none"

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
            "checkpoint_policy": self.checkpoint_policy,
        }


CHRONO_TRIGGER_DS_SAFE_V1 = CapabilityProfile(
    profile_id="chrono_trigger.ds.safe_v1",
    game="chrono-trigger",
    target_format="ds-raw",
    write_enabled_field_groups=frozenset({"names", "resources", "party"}),
    description=(
        "Legacy conservative SNES->DS compatibility profile for character names, "
        "Epoch name, money, save count, and verified active-party bytes."
    ),
)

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
        }
    ),
    description=(
        "Default SNES->DS migration profile for names, resources, party, confirmed "
        "character stats and equipment, timer mirroring, and template-aware inventory "
        "merge writes. World/map work remains behind preservation boundaries."
    ),
)

CHRONO_TRIGGER_DS_SAFE_V2 = CapabilityProfile(
    profile_id="chrono_trigger.ds.safe_v2",
    game="chrono-trigger",
    target_format="ds-raw",
    write_enabled_field_groups=CHRONO_TRIGGER_DS_DEFAULT.write_enabled_field_groups,
    description=("Legacy compatibility alias matching the default SNES->DS migration profile."),
)

CHRONO_TRIGGER_SNES_SAFE_V1 = CapabilityProfile(
    profile_id="chrono_trigger.snes.safe_v1",
    game="chrono-trigger",
    target_format="snes-raw",
    write_enabled_field_groups=frozenset(),
    description="Parse-first SNES target profile reserved for future reverse scaffolding.",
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
            "inventory",
            "characters",
        }
    ),
    description=(
        "DS->SNES write profile for names, resources, party, verified character fields, "
        "shared ordinary inventory, and play time; template key items and story are preserved."
    ),
)

CHRONO_TRIGGER_SNES_REPORT_V1 = CapabilityProfile(
    profile_id="chrono_trigger.snes.report_v1",
    game="chrono-trigger",
    target_format="snes-raw",
    write_enabled_field_groups=frozenset({"names", "resources", "party", "progress"}),
    description=(
        "Write-free DS->SNES reverse-report profile for names, gold, save count, "
        "active party, and SNES play-time planning without SNES output bytes."
    ),
)


CHRONO_TRIGGER_DS_SOURCE_INVENTORY = replace(
    CHRONO_TRIGGER_DS_DEFAULT,
    profile_id="chrono_trigger.ds.source_inventory",
    inventory_policy="source_shared",
    description=(
        "Source-exact shared ordinary inventory; template key items and progression remain. "
        "Rejects unsupported or malformed inventory instead of merging, dropping or clamping."
    ),
)

CHRONO_TRIGGER_SNES_SOURCE_INVENTORY = replace(
    CHRONO_TRIGGER_SNES_DEFAULT,
    profile_id="chrono_trigger.snes.source_inventory",
    inventory_policy="source_shared",
    description=(
        "Source-exact shared ordinary inventory; template key items and progression remain. "
        "Rejects unsupported or malformed inventory instead of dropping or clamping."
    ),
)


CHRONO_TRIGGER_DS_CATHEDRAL_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_DS_SOURCE_INVENTORY,
    profile_id="chrono_trigger.ds.cathedral_experimental",
    checkpoint_policy="cathedral",
    write_enabled_field_groups=CHRONO_TRIGGER_DS_DEFAULT.write_enabled_field_groups
    | {"checkpoint"},
    description=(
        "Experimental transfer of Cathedral recruitment, organ state and three pickup flags "
        "into the tested DS template family. "
        "Requires source-exact ordinary inventory and matched event/location/opaque state."
    ),
)

CHRONO_TRIGGER_SNES_CATHEDRAL_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_SNES_SOURCE_INVENTORY,
    profile_id="chrono_trigger.snes.cathedral_experimental",
    checkpoint_policy="cathedral",
    write_enabled_field_groups=CHRONO_TRIGGER_SNES_DEFAULT.write_enabled_field_groups
    | {"checkpoint"},
    description=(
        "Experimental transfer of Cathedral recruitment, organ state and three pickup flags "
        "into the tested SNES template family. "
        "Requires source-exact ordinary inventory and matched event/location/opaque state."
    ),
)


CHRONO_TRIGGER_DS_RESCUE_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_DS_CATHEDRAL_EXPERIMENTAL,
    profile_id="chrono_trigger.ds.rescue_experimental",
    checkpoint_policy="rescue",
    description=(
        "Experimental transfer of the recorded post-rescue, post-farewell checkpoint "
        "before Marle rejoins into the original DS template. Requires complete coupled "
        "player state and exact event/location/opaque references."
    ),
)

CHRONO_TRIGGER_SNES_RESCUE_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_SNES_CATHEDRAL_EXPERIMENTAL,
    profile_id="chrono_trigger.snes.rescue_experimental",
    checkpoint_policy="rescue",
    description=(
        "Experimental transfer of the recorded post-rescue, post-farewell checkpoint "
        "before Marle rejoins into the original SNES template. Requires complete coupled "
        "player state and exact event/location/opaque references."
    ),
)


CHRONO_TRIGGER_DS_CAT_CANDY_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_DS_SOURCE_INVENTORY,
    profile_id="chrono_trigger.ds.cat_candy_experimental",
    write_enabled_field_groups=CHRONO_TRIGGER_DS_DEFAULT.write_enabled_field_groups
    | {"fair_history"},
    description=(
        "Experimental cat and candy trial-history transfer between exact reviewed post-Marle "
        "save families. Owns only event54&03 and event55&30; requires complete player state "
        "and source-exact ordinary inventory. Other story and location state remain target-owned."
    ),
)

CHRONO_TRIGGER_SNES_CAT_CANDY_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_SNES_SOURCE_INVENTORY,
    profile_id="chrono_trigger.snes.cat_candy_experimental",
    write_enabled_field_groups=CHRONO_TRIGGER_SNES_DEFAULT.write_enabled_field_groups
    | {"fair_history"},
    description=CHRONO_TRIGGER_DS_CAT_CANDY_EXPERIMENTAL.description,
)


CHRONO_TRIGGER_DS_SILVER_POINTS_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_DS_SOURCE_INVENTORY,
    profile_id="chrono_trigger.ds.silver_points_experimental",
    write_enabled_field_groups=CHRONO_TRIGGER_DS_SOURCE_INVENTORY.write_enabled_field_groups
    | {"silver_points"},
    description=(
        "Experimental Silver Points transfer at reviewed early fair world-save families. "
        "Requires balances from 0 through 200, matching household state and complete player "
        "transfer. Cat Food, prizes and other story state remain target-owned."
    ),
)

CHRONO_TRIGGER_SNES_SILVER_POINTS_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_SNES_SOURCE_INVENTORY,
    profile_id="chrono_trigger.snes.silver_points_experimental",
    write_enabled_field_groups=CHRONO_TRIGGER_SNES_SOURCE_INVENTORY.write_enabled_field_groups
    | {"silver_points"},
    description=CHRONO_TRIGGER_DS_SILVER_POINTS_EXPERIMENTAL.description,
)


CHRONO_TRIGGER_DS_HOUSEHOLD_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_DS_SOURCE_INVENTORY,
    profile_id="chrono_trigger.ds.household_experimental",
    write_enabled_field_groups=CHRONO_TRIGGER_DS_SOURCE_INVENTORY.write_enabled_field_groups
    | {"household"},
    description=(
        "Experimental fair household transfer; gameplay acceptance pending. Owns cat count, "
        "prize/won-cat flags, clone flags and Cat Food together, with complete player transfer. "
        "Rejects out-of-range values, unrecruited prize owners, the Clone route and fair-map "
        "templates. Silver Points, other story and location state remain target-owned."
    ),
)

CHRONO_TRIGGER_SNES_HOUSEHOLD_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_SNES_SOURCE_INVENTORY,
    profile_id="chrono_trigger.snes.household_experimental",
    write_enabled_field_groups=CHRONO_TRIGGER_SNES_SOURCE_INVENTORY.write_enabled_field_groups
    | {"household"},
    description=CHRONO_TRIGGER_DS_HOUSEHOLD_EXPERIMENTAL.description,
)


CHRONO_TRIGGER_DS_STORY_HISTORY_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_DS_SOURCE_INVENTORY,
    profile_id="chrono_trigger.ds.story_history_experimental",
    write_enabled_field_groups=CHRONO_TRIGGER_DS_SOURCE_INVENTORY.write_enabled_field_groups
    | {"story_history"},
    description=(
        "Experimental story history, stage 1a: on a return with its story sidecar, "
        "carries admitted chest bits and Truce Inn NPC flags opened on the other platform. "
        "The first hop writes no story. Counter, roster, keys, location, inn, fair and "
        "other events stay target-owned. Gameplay acceptance pending."
    ),
)

CHRONO_TRIGGER_SNES_STORY_HISTORY_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_SNES_SOURCE_INVENTORY,
    profile_id="chrono_trigger.snes.story_history_experimental",
    write_enabled_field_groups=CHRONO_TRIGGER_SNES_SOURCE_INVENTORY.write_enabled_field_groups
    | {"story_history"},
    description=CHRONO_TRIGGER_DS_STORY_HISTORY_EXPERIMENTAL.description,
)


CHRONO_TRIGGER_DS_STORY_CROSSING_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_DS_STORY_HISTORY_EXPERIMENTAL,
    profile_id="chrono_trigger.ds.story_crossing_experimental",
    write_enabled_field_groups=(
        CHRONO_TRIGGER_DS_STORY_HISTORY_EXPERIMENTAL.write_enabled_field_groups
        | {"story_crossing"}
    ),
    description=(
        "Experimental story crossing, stage 3b: story history plus one window with two "
        "bands. The 2300 A.D. band runs from the Bike Key through Robo's join (counter 0x33, "
        "0x34, 0x37, 0x3C on the 2300 A.D. map): a return with its story sidecar carries the "
        "counter, the admitted Arris Dome, Proto Dome and Lab 32 race bits, the Bike Key "
        "gain and the world-map location; a return from 0x37 to 0x3C also carries Robo's "
        "join (the recorded roster, the joined mask and, on DS, Robo's name-entry and Extras "
        "bits). The later band runs from the End of Time save point (counter 0x4C and 0x4D on "
        "map 0x1D0) through Medina to Zombor (0x4E and 0x51 on the 1000 A.D. map, 0x57 and "
        "0x5A on the 600 A.D. map): a return carries the counter, Spekkio's flag 0x0E1&02, the "
        "Medina arrival, Heckran Cave, vortex, Truce Canyon pillar, Jerky chain and Zenan "
        "Bridge bits, and from 0x4C to 0x4D the tech unit with magic access when the source "
        "holds exactly the grant to its active party. Each hop may change only its band's "
        "story bits, except the arrive hop from a 2300 A.D. world save at 0x3C to the End of "
        "Time save point at 0x4C, which carries the Factory and End of Time arrival bits, the "
        "source's location and recorded End of Time roster, sets the save-point latch and, on "
        "DS, writes the save point's world copies, mode bytes and 0x2138. A source and template "
        "on the save point keep the template's location; any other return takes the source's, "
        "which may change the era, and a return from the save point to the 1000 A.D. world "
        "(0x4D to 0x4E or 0x51) also clears the save-point latch and, on DS, writes the world "
        "mode bytes. Every save of a hop must be a window save (world saves, or save-point "
        "saves at 0x4C and 0x4D); outside Robo's join and the arrive hop the roster and "
        "joined mask stay target-owned. The arrive hop also carries the Factory chests "
        "121-123, 125, 128-131, 147 and 148, and no other hop does. Gameplay acceptance "
        "pending; the arrive hop is unplayed. Not supported: "
        "a save inside the Factory or at the End of Time before Spekkio's first talk, Robo's "
        "join or Spekkio's grant in the same conversion as the arrival, crossing the End of "
        "Time on the world map, the Crane Room console or a crane code, Spekkio's grant and "
        "leaving the End of Time in one conversion, leaving the End of Time for 600 A.D. in "
        "one conversion, an End of Time save after Medina, Robo's Spekkio grant or talk and a "
        "won Spekkio fight."
    ),
)

CHRONO_TRIGGER_SNES_STORY_CROSSING_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_SNES_STORY_HISTORY_EXPERIMENTAL,
    profile_id="chrono_trigger.snes.story_crossing_experimental",
    write_enabled_field_groups=(
        CHRONO_TRIGGER_SNES_STORY_HISTORY_EXPERIMENTAL.write_enabled_field_groups
        | {"story_crossing"}
    ),
    description=CHRONO_TRIGGER_DS_STORY_CROSSING_EXPERIMENTAL.description,
)


CHRONO_TRIGGER_DS_CAMPAIGN_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_DS_SOURCE_INVENTORY,
    profile_id="chrono_trigger.ds.campaign_experimental",
    write_enabled_field_groups=CHRONO_TRIGGER_DS_SOURCE_INVENTORY.write_enabled_field_groups
    | {"campaign_story"},
    description=(
        "Experimental campaign story transport: the source world save's whole event buffer, "
        "location tuples, roster, joined mask and key items replace the template's, with "
        "complete player transfer. Battle scratch and the Proto Dome counter stay "
        "template-owned. On DS output the world copies and mode bytes, the join and era "
        "bytes and the tech registry are derived. Field and save-point sources are refused. "
        "Validated offline against paired native saves; gameplay acceptance pending."
    ),
)

CHRONO_TRIGGER_SNES_CAMPAIGN_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_SNES_SOURCE_INVENTORY,
    profile_id="chrono_trigger.snes.campaign_experimental",
    write_enabled_field_groups=CHRONO_TRIGGER_SNES_SOURCE_INVENTORY.write_enabled_field_groups
    | {"campaign_story"},
    description=CHRONO_TRIGGER_DS_CAMPAIGN_EXPERIMENTAL.description,
)

def default_profiles() -> tuple[CapabilityProfile, ...]:
    """Return the built-in capability profiles shipped by the package."""

    return (
        CHRONO_TRIGGER_DS_DEFAULT,
        CHRONO_TRIGGER_DS_SAFE_V1,
        CHRONO_TRIGGER_DS_SAFE_V2,
        CHRONO_TRIGGER_DS_SOURCE_INVENTORY,
        CHRONO_TRIGGER_DS_CATHEDRAL_EXPERIMENTAL,
        CHRONO_TRIGGER_DS_RESCUE_EXPERIMENTAL,
        CHRONO_TRIGGER_DS_CAT_CANDY_EXPERIMENTAL,
        CHRONO_TRIGGER_DS_SILVER_POINTS_EXPERIMENTAL,
        CHRONO_TRIGGER_DS_HOUSEHOLD_EXPERIMENTAL,
        CHRONO_TRIGGER_DS_STORY_HISTORY_EXPERIMENTAL,
        CHRONO_TRIGGER_DS_STORY_CROSSING_EXPERIMENTAL,
        CHRONO_TRIGGER_DS_CAMPAIGN_EXPERIMENTAL,
        CHRONO_TRIGGER_SNES_DEFAULT,
        CHRONO_TRIGGER_SNES_SAFE_V1,
        CHRONO_TRIGGER_SNES_SOURCE_INVENTORY,
        CHRONO_TRIGGER_SNES_CATHEDRAL_EXPERIMENTAL,
        CHRONO_TRIGGER_SNES_RESCUE_EXPERIMENTAL,
        CHRONO_TRIGGER_SNES_CAT_CANDY_EXPERIMENTAL,
        CHRONO_TRIGGER_SNES_SILVER_POINTS_EXPERIMENTAL,
        CHRONO_TRIGGER_SNES_HOUSEHOLD_EXPERIMENTAL,
        CHRONO_TRIGGER_SNES_STORY_HISTORY_EXPERIMENTAL,
        CHRONO_TRIGGER_SNES_STORY_CROSSING_EXPERIMENTAL,
        CHRONO_TRIGGER_SNES_CAMPAIGN_EXPERIMENTAL,
        CHRONO_TRIGGER_SNES_REPORT_V1,
    )
