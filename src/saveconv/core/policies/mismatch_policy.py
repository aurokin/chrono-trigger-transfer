"""Loss handling shared by strict conversion and restoration planning."""

from dataclasses import dataclass
from enum import StrEnum


class LossyBehavior(StrEnum):
    """Behavior for lossy mappings."""

    WARN = "warn"
    FAIL = "fail"


class SidecarMode(StrEnum):
    """Behavior for optional lossy sidecar emission."""

    AUTO = "auto"
    OFF = "off"
    REQUIRED = "required"


@dataclass(frozen=True, slots=True)
class ConversionPolicy:
    """Only the player's loss and restoration requirements; planners own mappings."""

    on_lossy: LossyBehavior = LossyBehavior.WARN
    sidecar: SidecarMode = SidecarMode.AUTO


def compatible_policy() -> ConversionPolicy:
    """Allow reported losses and capture restoration data when available."""

    return ConversionPolicy()
