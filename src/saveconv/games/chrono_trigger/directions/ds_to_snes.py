"""DS-to-SNES reverse-direction scaffold."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DsToSnesDirectionSpec:
    """Metadata for the future DS-to-SNES direction."""

    direction_id: str = "chrono_trigger.ds_to_snes"
    source_format: str = "ds-raw"
    target_format: str = "snes-raw"
    default_target_profile: str = "chrono_trigger.snes.safe_v1"
