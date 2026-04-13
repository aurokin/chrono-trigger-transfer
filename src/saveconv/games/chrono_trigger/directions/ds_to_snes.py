"""DS-to-SNES reverse dry-run/report orchestration."""

from __future__ import annotations

from dataclasses import dataclass

from saveconv.core.errors import SaveconvError
from saveconv.core.plans.conversion_plan import AppliedDecision, ConversionPlan
from saveconv.core.plans.report import ConversionReport, build_conversion_report
from saveconv.core.plans.resolve import resolve_conversion_plan
from saveconv.core.policies.capability_profiles import CapabilityProfile, default_profiles
from saveconv.core.policies.decisions import DecisionOverride
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.adapters.ds import DsSaveAdapter, DsSaveFile, validate_slot_index
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.ds_to_snes_report import (
    build_ds_to_snes_report_plan,
)


@dataclass(frozen=True, slots=True)
class DsToSnesDirectionSpec:
    """Metadata for the future DS-to-SNES direction."""

    direction_id: str = "chrono_trigger.ds_to_snes"
    source_format: str = "ds-raw"
    target_format: str = "snes-raw"
    default_target_profile: str = "chrono_trigger.snes.report_v1"


class DsToSnesDirectionError(SaveconvError):
    """Raised when DS-to-SNES reverse dry-run planning fails."""


@dataclass(frozen=True, slots=True)
class DsToSnesReportExecution:
    """Result of one DS-to-SNES reverse dry-run/report execution."""

    plan: ConversionPlan
    report: ConversionReport


def get_default_target_profile() -> CapabilityProfile:
    """Return the default reverse dry-run SNES profile."""

    return get_target_profile()


def available_target_profiles() -> tuple[CapabilityProfile, ...]:
    """Return built-in SNES target profiles for DS-to-SNES reporting."""

    spec = DsToSnesDirectionSpec()
    return tuple(
        profile
        for profile in default_profiles()
        if profile.game == "chrono-trigger" and profile.target_format == spec.target_format
    )


def get_target_profile(profile_id: str | None = None) -> CapabilityProfile:
    """Return one reverse-report SNES target profile by id."""

    selected_profile_id = (
        DsToSnesDirectionSpec().default_target_profile if profile_id is None else profile_id
    )
    for profile in available_target_profiles():
        if profile.profile_id == selected_profile_id:
            return profile
    if profile_id is None:
        raise DsToSnesDirectionError(f"unknown default target profile: {selected_profile_id}")
    raise DsToSnesDirectionError(f"unknown target profile: {selected_profile_id}")


def _load_source_ir(
    adapter: DsSaveAdapter,
    source_bytes: bytes,
    source_slot: int,
) -> ChronoTriggerIr:
    validate_slot_index(source_slot)
    save_file: DsSaveFile = adapter.parse(source_bytes)
    if (
        save_file.checksum_status.expected[source_slot]
        != save_file.checksum_status.actual[source_slot]
    ):
        raise DsToSnesDirectionError("selected DS source slot checksum is invalid")
    return adapter.extract_ir(save_file, source_slot)


class DsToSnesDirection:
    """Build reverse dry-run plans and reports without emitting SNES bytes."""

    direction_id = DsToSnesDirectionSpec.direction_id
    source_format = DsToSnesDirectionSpec.source_format
    target_format = DsToSnesDirectionSpec.target_format
    default_target_profile = DsToSnesDirectionSpec.default_target_profile

    def __init__(self) -> None:
        self._ds_adapter = DsSaveAdapter()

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
        """Build a reverse dry-run plan from parsed DS source IR."""

        del target, target_slot
        if not isinstance(source, ChronoTriggerIr):
            raise TypeError("DS-to-SNES direction expects ChronoTriggerIr source")
        return build_ds_to_snes_report_plan(
            source=source,
            source_slot=source_slot,
            profile=profile,
            policy=policy,
        )

    def build_plan_from_bytes(
        self,
        *,
        source_bytes: bytes,
        source_slot: int,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
    ) -> ConversionPlan:
        """Parse DS bytes and return the unresolved reverse dry-run plan."""

        source_ir = _load_source_ir(self._ds_adapter, source_bytes, source_slot)
        return self.build_plan(
            source=source_ir,
            source_slot=source_slot,
            target=None,
            target_slot=1,
            profile=profile,
            policy=policy,
        )

    def build_report_from_bytes(
        self,
        *,
        source_bytes: bytes,
        source_slot: int,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
        supplied_decisions: tuple[AppliedDecision, ...] = (),
        cli_overrides: tuple[DecisionOverride, ...] = (),
    ) -> DsToSnesReportExecution:
        """Resolve one reverse dry-run plan and build its report."""

        plan = self.build_plan_from_bytes(
            source_bytes=source_bytes,
            source_slot=source_slot,
            profile=profile,
            policy=policy,
        )
        resolved = resolve_conversion_plan(
            plan,
            policy=policy,
            supplied_decisions=supplied_decisions,
            cli_overrides=cli_overrides,
        )
        return DsToSnesReportExecution(
            plan=resolved,
            report=build_conversion_report(resolved),
        )
