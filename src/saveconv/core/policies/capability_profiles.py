"""Capability-profile model describing allowed field-group ownership."""

from __future__ import annotations

from dataclasses import dataclass, replace

from saveconv.core.types import GameId


@dataclass(frozen=True, slots=True)
class CapabilityProfile:
    """Declare which field groups a target version may safely own."""

    profile_id: str
    game: GameId
    target_format: str
    write_enabled_field_groups: frozenset[str]
    description: str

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


CHRONO_TRIGGER_DS_CATHEDRAL_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_DS_DEFAULT,
    profile_id="chrono_trigger.ds.cathedral_experimental",
    write_enabled_field_groups=CHRONO_TRIGGER_DS_DEFAULT.write_enabled_field_groups
    | {"checkpoint"},
    description=(
        "Experimental Cathedral recruitment and organ transfer into the tested DS template family. "
        "Rejects unmatched event, inventory, location or opaque state; not general story transport."
    ),
)

CHRONO_TRIGGER_SNES_CATHEDRAL_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_SNES_DEFAULT,
    profile_id="chrono_trigger.snes.cathedral_experimental",
    write_enabled_field_groups=CHRONO_TRIGGER_SNES_DEFAULT.write_enabled_field_groups
    | {"checkpoint"},
    description=(
        "Experimental Cathedral recruitment and organ transfer "
        "into the tested SNES template family. "
        "Rejects unmatched event, inventory, location or opaque state; not general story transport."
    ),
)


def default_profiles() -> tuple[CapabilityProfile, ...]:
    """Return the built-in capability profiles shipped by the package."""

    return (
        CHRONO_TRIGGER_DS_DEFAULT,
        CHRONO_TRIGGER_DS_SAFE_V1,
        CHRONO_TRIGGER_DS_SAFE_V2,
        CHRONO_TRIGGER_DS_CATHEDRAL_EXPERIMENTAL,
        CHRONO_TRIGGER_SNES_DEFAULT,
        CHRONO_TRIGGER_SNES_SAFE_V1,
        CHRONO_TRIGGER_SNES_CATHEDRAL_EXPERIMENTAL,
        CHRONO_TRIGGER_SNES_REPORT_V1,
    )
