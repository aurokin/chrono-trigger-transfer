"""Policy enums and model for mismatch handling."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class PolicyMode(StrEnum):
    """Supported top-level policy profiles."""

    STRICT = "strict"
    COMPATIBLE = "compatible"
    PERMISSIVE = "permissive"


class AmbiguousBehavior(StrEnum):
    """Behavior for unresolved ambiguous mappings."""

    ASK = "ask"
    DEFAULT = "default"
    FAIL = "fail"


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
    """Concrete policy used by direction orchestration and planners."""

    mode: PolicyMode
    allow_documented_assumptions: bool
    allow_downgrades: bool
    allow_clamp: bool
    allow_truncate: bool
    preserve_target_only_features: bool
    on_ambiguous: AmbiguousBehavior
    on_lossy: LossyBehavior
    sidecar: SidecarMode
    interactive: bool = False
    decision_overrides: dict[str, object] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        """Serialize to a schema-shaped dictionary."""

        return {
            "mode": self.mode.value,
            "allow_documented_assumptions": self.allow_documented_assumptions,
            "allow_downgrades": self.allow_downgrades,
            "allow_clamp": self.allow_clamp,
            "allow_truncate": self.allow_truncate,
            "preserve_target_only_features": self.preserve_target_only_features,
            "on_ambiguous": self.on_ambiguous.value,
            "on_lossy": self.on_lossy.value,
            "sidecar": self.sidecar.value,
            "interactive": self.interactive,
            "decision_overrides": dict(self.decision_overrides),
        }


def compatible_policy() -> ConversionPolicy:
    """Return the recommended default policy profile."""

    return ConversionPolicy(
        mode=PolicyMode.COMPATIBLE,
        allow_documented_assumptions=True,
        allow_downgrades=True,
        allow_clamp=True,
        allow_truncate=True,
        preserve_target_only_features=True,
        on_ambiguous=AmbiguousBehavior.ASK,
        on_lossy=LossyBehavior.WARN,
        sidecar=SidecarMode.AUTO,
    )


def strict_policy() -> ConversionPolicy:
    """Return the strict policy profile."""

    return ConversionPolicy(
        mode=PolicyMode.STRICT,
        allow_documented_assumptions=False,
        allow_downgrades=False,
        allow_clamp=False,
        allow_truncate=False,
        preserve_target_only_features=True,
        on_ambiguous=AmbiguousBehavior.FAIL,
        on_lossy=LossyBehavior.FAIL,
        sidecar=SidecarMode.REQUIRED,
    )


def permissive_policy() -> ConversionPolicy:
    """Return the permissive policy profile."""

    return ConversionPolicy(
        mode=PolicyMode.PERMISSIVE,
        allow_documented_assumptions=True,
        allow_downgrades=True,
        allow_clamp=True,
        allow_truncate=True,
        preserve_target_only_features=True,
        on_ambiguous=AmbiguousBehavior.DEFAULT,
        on_lossy=LossyBehavior.WARN,
        sidecar=SidecarMode.AUTO,
    )
