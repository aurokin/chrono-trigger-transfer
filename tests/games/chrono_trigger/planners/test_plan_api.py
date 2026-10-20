"""Public planning must describe exactly the writes that execution applies."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from story_saves import SOURCE_SLOT, TEMPLATE_SLOT, other, save

from saveconv.core.errors import SaveconvError
from saveconv.core.plans.conversion_plan import SidecarCapture, error_summary
from saveconv.core.plans.resolve import resolve_conversion_plan
from saveconv.core.policies.capability_profiles import CapabilityProfile, default_profiles
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.corpus import load_corpus
from saveconv.games.chrono_trigger.directions.ds_to_snes import DsToSnesDirection
from saveconv.games.chrono_trigger.directions.snes_to_ds import SnesToDsDirection
from saveconv.games.chrono_trigger.story_state import StoryFormat
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter
from saveconv.games.chrono_trigger.writers.snes_slot_writer import SnesSlotWriter

_REPO = Path(__file__).resolve().parents[4]
_LOCAL = Path(os.environ.get("SAVECONV_LOCAL_DATA", _REPO / "local-data"))


def _assert_same_plan_and_output(
    source: bytes, source_slot: int, template: bytes, target_slot: int, profile: CapabilityProfile
) -> None:
    direction = SnesToDsDirection() if profile.target_format == "ds-raw" else DsToSnesDirection()
    writer = DsSlotWriter() if profile.target_format == "ds-raw" else SnesSlotWriter()
    policy = compatible_policy()
    plan = direction.build_plan_from_bytes(
        source_bytes=source, source_slot=source_slot, target_bytes=template,
        target_slot=target_slot, profile=profile, policy=policy,
    )
    resolved = resolve_conversion_plan(plan, policy=policy)
    execution = direction.execute_conversion(
        source_bytes=source, source_slot=source_slot, target_bytes=template,
        target_slot=target_slot, profile=profile, policy=policy, dry_run=True,
    )
    assert resolved == execution.plan
    if error_summary(resolved) is None and not resolved.decision_requests:
        execution = direction.execute_conversion(
            source_bytes=source, source_slot=source_slot, target_bytes=template,
            target_slot=target_slot, profile=profile, policy=policy,
        )
        assert writer.apply_plan(template, resolved) == execution.output_bytes


@pytest.mark.parametrize("profile", default_profiles(), ids=lambda p: p.profile_id)
def test_every_profile_uses_the_same_planning_pipeline(profile: CapabilityProfile) -> None:
    fmt: StoryFormat = "ds-raw" if profile.target_format == "ds-raw" else "snes-raw"
    source = save(other(fmt), SOURCE_SLOT)
    template = save(fmt, TEMPLATE_SLOT)
    _assert_same_plan_and_output(source.raw, SOURCE_SLOT, template.raw, TEMPLATE_SLOT, profile)


@pytest.mark.parametrize(
    "profile", [p for p in default_profiles() if p.can_write("campaign_story")],
    ids=lambda p: p.profile_id,
)
def test_campaign_plan_and_execution_match_on_native_corpus_pair(
    profile: CapabilityProfile,
) -> None:
    corpus = load_corpus(_REPO / "data/sample_corpus.json")
    point = next(p for p in corpus.points if p.id == "fair_silver_cap")
    forward = profile.target_format == "ds-raw"
    source_save = point.snes if forward else point.ds
    template_save = corpus.points[0].ds if forward else corpus.points[0].snes
    source, template = source_save.file(_LOCAL), template_save.file(_LOCAL)
    if source is None or template is None:
        pytest.skip("private native corpus pair absent")
    if not forward:
        template = snes.write_snes_checksums(template)
    _assert_same_plan_and_output(
        source, source_save.slot - 1, template, template_save.slot - 1, profile
    )


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_ir_only_campaign_planning_requires_native_slot_context(fmt: StoryFormat) -> None:
    source, target = save(other(fmt), SOURCE_SLOT), save(fmt, TEMPLATE_SLOT)
    profile = next(p for p in default_profiles() if p.target_format == fmt
                   and p.can_write("campaign_story"))
    direction = SnesToDsDirection() if fmt == "ds-raw" else DsToSnesDirection()
    with pytest.raises(SaveconvError, match="requires native source and template slot bytes"):
        direction.build_plan(
            source=source.ir, source_slot=SOURCE_SLOT, target=target.ir,
            target_slot=TEMPLATE_SLOT, profile=profile, policy=compatible_policy(),
        )
    if fmt == "snes-raw":
        with pytest.raises(SaveconvError, match="with target_bytes"):
            DsToSnesDirection().build_report_from_bytes(
                source_bytes=source.raw, source_slot=SOURCE_SLOT,
                profile=profile, policy=compatible_policy(),
            )


def test_history_planning_requires_native_template_context() -> None:
    source, target = save("snes-raw", SOURCE_SLOT), save("ds-raw", TEMPLATE_SLOT)
    profile = next(p for p in default_profiles() if p.profile_id == "chrono_trigger.ds.default")
    with pytest.raises(SaveconvError, match="history restoration requires native template"):
        SnesToDsDirection().build_plan(
            source=source.ir, source_slot=SOURCE_SLOT, target=target.ir,
            target_slot=TEMPLATE_SLOT, profile=profile, policy=compatible_policy(),
            sidecar_entries=(SidecarCapture("canonical.ds_history.bestiary", "80" * 48, "", "t"),),
        )


def test_ir_only_player_plan_keeps_the_same_writes_as_execution() -> None:
    source, target = save("ds-raw", SOURCE_SLOT), save("snes-raw", TEMPLATE_SLOT)
    profile = next(p for p in default_profiles() if p.profile_id == "chrono_trigger.snes.default")
    direction = DsToSnesDirection()
    plan = direction.build_plan(
        source=source.ir, source_slot=SOURCE_SLOT, target=target.ir,
        target_slot=TEMPLATE_SLOT, profile=profile, policy=compatible_policy(),
    )
    execution = direction.execute_conversion(
        source_bytes=source.raw, source_slot=SOURCE_SLOT, target_bytes=target.raw,
        target_slot=TEMPLATE_SLOT, profile=profile, policy=compatible_policy(),
    )
    assert plan.writes == execution.plan.writes
    assert SnesSlotWriter().apply_plan(target.raw, plan) == execution.output_bytes


@pytest.mark.parametrize("fmt", ["ds-raw", "snes-raw"])
def test_plan_api_and_execution_apply_the_same_template_guards(fmt: StoryFormat) -> None:
    source, target = save(other(fmt), SOURCE_SLOT), save(fmt, TEMPLATE_SLOT)
    profile = next(p for p in default_profiles() if p.target_format == fmt
                   and p.can_write("campaign_story"))
    direction = SnesToDsDirection() if fmt == "ds-raw" else DsToSnesDirection()
    damaged = bytearray(target.raw)
    if fmt == "ds-raw":
        damaged[ds.ds_abs(TEMPLATE_SLOT, ds.SLOT_MARKER_OFFSET)] ^= 1
        template = ds.write_ds_slot_checksum(bytes(damaged), TEMPLATE_SLOT)
    else:
        damaged[TEMPLATE_SLOT * snes.SLOT_SIZE + snes.GOLD_OFFSET] ^= 1
        template = bytes(damaged)
    for method in (direction.build_plan_from_bytes, direction.execute_conversion):
        with pytest.raises(SaveconvError):
            method(
                source_bytes=source.raw, source_slot=SOURCE_SLOT, target_bytes=template,
                target_slot=TEMPLATE_SLOT, profile=profile, policy=compatible_policy(),
            )
