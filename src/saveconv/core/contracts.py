"""Protocol contracts for adapters, planners, writers, and directions."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.core.plans.report import ConversionReport
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy


@runtime_checkable
class SaveAdapter(Protocol):
    """Parses a native save container into game-specific data structures."""

    format_id: str

    def parse(self, raw_bytes: bytes) -> object:
        """Parse raw save bytes into adapter-defined data."""

        ...


@runtime_checkable
class FieldPlanner(Protocol):
    """Builds a field-group-specific patch plan from parsed source/target data."""

    field_group: str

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
        """Return a conversion plan contribution for this field group."""

        ...


@runtime_checkable
class TargetWriter(Protocol):
    """Applies explicit plan writes to a native target container."""

    format_id: str

    def apply_plan(self, raw_bytes: bytes, plan: ConversionPlan) -> bytes:
        """Return patched bytes after applying the explicit writes in ``plan``."""

        ...


@runtime_checkable
class Direction(Protocol):
    """Orchestrates source parse, planning, writing, and reporting for one direction."""

    direction_id: str
    source_format: str
    target_format: str
    default_target_profile: str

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
        """Build a plan for this direction without mutating target bytes."""

        ...

    def execute(
        self,
        *,
        source_bytes: bytes,
        source_slot: int | None,
        target_bytes: bytes,
        target_slot: int | None,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
    ) -> tuple[bytes, ConversionReport]:
        """Run the full direction pipeline and return output bytes plus report."""

        ...


def protocol_names() -> Sequence[str]:
    """Return the stable public protocol names for contract tests and diagnostics."""

    return (
        "SaveAdapter",
        "FieldPlanner",
        "TargetWriter",
        "Direction",
    )
