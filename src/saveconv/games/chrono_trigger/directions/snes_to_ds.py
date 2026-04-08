"""SNES-to-DS direction scaffold."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SnesToDsDirectionSpec:
    """Metadata for the shipping SNES-to-DS direction."""

    direction_id: str = "chrono_trigger.snes_to_ds"
    source_format: str = "snes-raw"
    target_format: str = "ds-raw"
    default_target_profile: str = "chrono_trigger.ds.safe_v1"
