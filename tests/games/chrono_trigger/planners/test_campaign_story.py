"""Synthetic campaign story tests; the corpus differential lives in test_campaign_differential."""

from __future__ import annotations

from dataclasses import replace

import pytest
from story_saves import (
    FORMATS,
    SOURCE_SLOT,
    TEMPLATE_SLOT,
    Save,
    ordinary_plan,
    other,
    patch,
    save,
    write_checked,
)

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PlanLoss,
    PreservedTargetFeature,
    SidecarCapture,
)
from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_DS_CAMPAIGN,
    CHRONO_TRIGGER_SNES_CAMPAIGN,
    CapabilityProfile,
)
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.directions.ds_to_snes import DsToSnesDirection
from saveconv.games.chrono_trigger.directions.snes_to_ds import SnesToDsDirection
from saveconv.games.chrono_trigger.planners.campaign_story import (
    CAMPAIGN_GROUP,
    RULE,
    apply_campaign_story,
    ds_derived_bytes,
    output_failures,
    reversed_joined,
)
from saveconv.games.chrono_trigger.planners.ds_cycle import HISTORY_REGIONS, PROGRESS_REGIONS
from saveconv.games.chrono_trigger.planners.techs import TechPreservedFeature
from saveconv.games.chrono_trigger.story_report import (
    STORY_PLANNERS,
    build_story_report,
    story_stage,
)
from saveconv.games.chrono_trigger.story_state import (
    EVENTS_OFFSET,
    EXCLUDED_EVENTS,
    StoryFormat,
    extract_story_record,
)

_CAMPAIGN: dict[StoryFormat, CapabilityProfile] = {
    "ds-raw": CHRONO_TRIGGER_DS_CAMPAIGN,
    "snes-raw": CHRONO_TRIGGER_SNES_CAMPAIGN,
}
# Crono, Robo and Lucca active: Robo is a new active member against the template's roster.
_ROBO_ROSTER = bytes.fromhex("00 03 02 81 84 80 80 80 80")
_SOURCE_EVENTS = {0x000: 0x5A, 0x011: 0x07, 0x0A8: 0x40, 0x14C: 0x09, 0x150: 0x0E}


def _plan(
    source: Save,
    template: Save,
    *,
    profile: CapabilityProfile | None = None,
    ordinary: ConversionPlan | None = None,
) -> ConversionPlan:
    chosen = profile or _CAMPAIGN[template.fmt]
    return apply_campaign_story(
        ordinary or ordinary_plan(source, template, chosen),
        source_slot=source.slot,
        source_format=source.fmt,
        source_ir=source.ir,
        template_slot=template.slot,
        template_format=template.fmt,
        target=template.ir,
        profile=chosen,
    )


def _error(plan: ConversionPlan) -> str:
    issues = [i for i in plan.issues if i.field_group == CAMPAIGN_GROUP and i.severity == "error"]
    assert len(issues) == 1
    assert not any(write.planner == CAMPAIGN_GROUP for write in plan.writes)
    return issues[0].message


def _pair(fmt: StoryFormat, map_id: int = 0x1F0) -> tuple[Save, Save]:
    source = save(
        other(fmt),
        SOURCE_SLOT,
        _SOURCE_EVENTS,
        map_id=map_id,
        roster=_ROBO_ROSTER,
        joined=0xF8,
        key_count=2,
    )
    template = save(fmt, TEMPLATE_SLOT, {0x14C: 0x05})
    if fmt == "ds-raw":
        # The DS join and era bytes of a native pre-fair save.
        pre_fair = {0xD5A: 0x05, 0xD5B: 0x01, 0x20AE: 0x01, 0x20AC: 0, 0x2138: 0, 0x2166: 0}
        template = patch(template, pre_fair)
    return source, template


def _cycle_offsets() -> set[int]:
    return {
        offset
        for start, length in HISTORY_REGIONS.values()
        for offset in range(start, start + length)
    } | {offset for masks in PROGRESS_REGIONS.values() for offset in masks}


def _assert_cycle_start(slot: bytes) -> None:
    assert slot[0xD8A:0x204A] == bytes(0x12C0)
    assert slot[0x209C:0x20AC] == bytes.fromhex("01002000001000800008040800000000")
    assert slot[0x217C:0x21DB] == bytes(0x5F)
    assert slot[0x21DB] == 2
    assert slot[0x21DC:0x21E8] == bytes(12)
    assert slot[0x21EC:0x21F0] == bytes(4)
    assert slot[0x2137] == 0x73  # owned Arena bits reset; Blackbird latch clear at B0
    assert all(
        slot[offset] & mask == 0
        for masks in PROGRESS_REGIONS.values()
        for offset, mask in masks.items()
        if offset != 0x21DB
    )


@pytest.mark.parametrize(
    ("source_ngplus", "template_marker", "reset"),
    [(True, 0x0A, True), (False, 0x0A, False), (True, 0x4F, False)],
)
def test_new_game_plus_initializes_only_a_first_cycle_ds_target(
    source_ngplus: bool, template_marker: int, reset: bool
) -> None:
    source, template = _pair("ds-raw")
    source = patch(source, {0x603: 0xB0, 0x603 + 0x1CF: 0x10 if source_ngplus else 0})
    cycle_offsets = _cycle_offsets()
    template = patch(template, dict.fromkeys(cycle_offsets, 0xFF) | {0x423: template_marker})

    plan = _plan(source, template)
    slot = ds.extract_slots(write_checked(plan, template))[TEMPLATE_SLOT].data

    assert slot[0x423] == (0x45 if reset else template_marker & ~0x0A)
    assert slot[0x2129] & 1 == source_ngplus
    if reset:
        _assert_cycle_start(slot)
        marker_write = next(w for w in plan.writes if w.offset == 0x423)
        assert marker_write.planner == CAMPAIGN_GROUP
        assert marker_write.field.endswith("events[0x1FB]")
    else:
        kept = [offset for offset in cycle_offsets if offset != 0x2137]
        assert all(slot[offset] == template.slot[offset] for offset in kept)
        assert slot[0x2137] == template.slot[0x2137] & 0x7F  # Blackbird latch clear at B0


@pytest.mark.parametrize(("captured", "cycle"), [(0x00, 0x45), (0x4F, 0x4F)])
def test_new_game_plus_source_outranks_only_a_first_cycle_capture(
    captured: int, cycle: int
) -> None:
    """A New Game+ SNES source returning with a first-cycle capture started the cycle on
    SNES: the latch decides. A captured later cycle stays the evidence."""

    source, template = _pair("ds-raw")
    source = patch(source, {0x603: 0xB0, 0x603 + 0x1CF: 0x10})

    values = ds_derived_bytes(
        extract_story_record(source.slot, "snes-raw"), template.slot, captured
    )

    assert values[0x423] == cycle
    assert (0xD8A in values) is (captured == 0)  # the cycle start clears the minimap


@pytest.mark.parametrize(
    ("counter", "latched"), [(0xCE, False), (0xCF, True), (0xD1, True), (0xD2, False)]
)
def test_ds_blackbird_latch_follows_the_source_counter(counter: int, latched: bool) -> None:
    """0x2137 bit 7 is set in the Blackbird cell and cleared after the exterior battle; a
    template saved in the cell keeps it only for a source inside that window."""

    source, template = _pair("ds-raw")
    source = patch(source, {0x603: counter})
    template = patch(template, {0x2137: 0x8C})

    slot = ds.extract_slots(write_checked(_plan(source, template), template))[TEMPLATE_SLOT].data

    assert slot[0x2137] == (0x8C if latched else 0x0C)


# The DS latch 0x1CF&10 appears only with the cycle bits 0x45 natively; a latch under a
# first-cycle marker means New Game+ began on SNES (test_new_game_plus_source_outranks...).
@pytest.mark.parametrize(
    ("ngplus_latch", "source_marker"), [(0, 0x0A), (0, 0x4F), (0x10, 0x4F)]
)
def test_campaign_round_trip_restores_ngplus_history_onto_a_first_cycle_template(
    ngplus_latch: int, source_marker: int
) -> None:
    source = patch(
        save("ds-raw", SOURCE_SLOT, {0x000: 0x03, 0x1CF: ngplus_latch, 0x1FB: source_marker}),
        {0xD8A: 0x80, 0xD8B: 0, 0x209C: 0x03, 0x217C: 0x05, 0x21DB: 0, 0x2129: 1},
    )
    snes_template = save("snes-raw", TEMPLATE_SLOT)
    exported = DsToSnesDirection().execute_conversion(
        source_bytes=source.raw,
        source_slot=SOURCE_SLOT,
        target_bytes=snes_template.raw,
        target_slot=TEMPLATE_SLOT,
        profile=_CAMPAIGN["snes-raw"],
        policy=compatible_policy(),
    )
    assert exported.output_bytes is not None
    template = patch(save("ds-raw", TEMPLATE_SLOT), {0xD8A: 1, 0xD8B: 0xFF, 0x209C: 0, 0x423: 0})
    returned = SnesToDsDirection().execute_conversion(
        source_bytes=exported.output_bytes,
        source_slot=TEMPLATE_SLOT,
        target_bytes=template.raw,
        target_slot=TEMPLATE_SLOT,
        profile=_CAMPAIGN["ds-raw"],
        policy=compatible_policy(),
        sidecar_entries=exported.report.sidecar_captures,
    )
    assert returned.output_bytes is not None
    slot = ds.extract_slots(returned.output_bytes)[TEMPLATE_SLOT].data
    assert slot[0x423] == source_marker
    assert slot[0xD8A] == (0x80 if source_marker & 0x45 else 0x81)
    assert slot[0xD8B] == (0 if source_marker & 0x45 else 0xFF)
    assert (slot[0x209C], slot[0x217C]) == (0x03, 0x05)
    assert slot[0x21DB] == 0  # M13's derived Arena initializer must not win over the capture
    for start, length in HISTORY_REGIONS.values():
        captured = source.slot[start : start + length]
        expected = captured if source_marker & 0x45 else bytes(
            a | b for a, b in zip(captured, template.slot[start : start + length], strict=True)
        )
        assert slot[start : start + length] == expected
    for masks in PROGRESS_REGIONS.values():
        assert all(slot[o] & mask == source.slot[o] & mask for o, mask in masks.items())

    assert not any(
        "another New Game+ cycle" in r.reason for r in returned.plan.sidecar_restorations
    )


def test_cycle_reset_keeps_the_campaigns_early_script_block_clear() -> None:
    source, template = _pair("ds-raw")
    source = patch(source, {0x603: 0x03, 0x603 + 0x1CF: 0x10})
    template = patch(template, {0x2137: 0xFF})

    slot = ds.extract_slots(write_checked(_plan(source, template), template))[TEMPLATE_SLOT].data

    assert slot[0x2137] == 0  # early campaign owns scratch bits too
    assert slot[0x21DB] == 2


@pytest.mark.parametrize("fmt", FORMATS)
def test_campaign_carries_the_source_story_and_keeps_excluded_events(fmt: StoryFormat) -> None:
    source, template = _pair(fmt)

    plan = _plan(source, template)
    output = write_checked(plan, template)

    extract = ds.extract_slots if fmt == "ds-raw" else snes.extract_slots
    slot = extract(output)[TEMPLATE_SLOT].data
    record = extract_story_record(slot, fmt)
    expected = extract_story_record(source.slot, source.fmt)
    assert record.events[0x14C] == 0  # excluded events read as 0 in a record
    assert slot[EVENTS_OFFSET[fmt] + 0x14C] == 0x05
    assert record.events == expected.events
    assert (record.locations, record.roster, record.joined, record.keys) == (
        expected.locations,
        expected.roster,
        expected.joined,
        expected.keys,
    )
    assert RULE in " ".join(plan.warnings)
    assert CAMPAIGN_GROUP in plan.owned_field_groups
    assert not plan.losses
    if fmt == "ds-raw":
        # Joined mask F8 (Crono to Frog); 600 A.D., 2300 A.D. and the End of Time reached.
        assert (slot[0xD5A], slot[0xD5B], slot[0x20AE], slot[0x20AC]) == (0x1F, 0x03, 0x1F, 0x08)
        assert (slot[0x2138], slot[0x2166]) == (0x07, 0x07)
        assert slot[0x2052:0x2056] == bytes((0x18, 0x01, 0xD0, 0x00))


@pytest.mark.parametrize("fmt", FORMATS)
def test_campaign_refuses_a_field_source_off_a_save_point(fmt: StoryFormat) -> None:
    source, template = _pair(fmt, map_id=0x050)

    assert "field save off a save point" in _error(_plan(source, template))


@pytest.mark.parametrize("fmt", FORMATS)
def test_campaign_refuses_an_ambiguous_bag(fmt: StoryFormat) -> None:
    source, template = _pair(fmt)
    duplicate = {0xBB8: 7, 0xBB9: 0x50, 0xBBA: 1} if source.fmt == "ds-raw" else {1: 0xD6, 0x101: 1}

    message = _error(_plan(patch(source, duplicate), template))

    assert "campaign source inventory is ambiguous" in message


@pytest.mark.parametrize("fmt", FORMATS)
def test_campaign_requires_a_loss_free_player_plan(fmt: StoryFormat) -> None:
    source, template = _pair(fmt)
    ordinary = ordinary_plan(source, template, _CAMPAIGN[fmt])
    loss = PlanLoss("canonical.resources.gold", "lossy", "clamped", 1, 0, "warning")

    lossy = replace(ordinary, losses=(*ordinary.losses, loss))

    plan = _plan(source, template, ordinary=lossy)

    assert "loss-free player transfer" in _error(plan)
    # The refusal keeps the incoming plan: no re-planned tech unit, every loss still reported.
    assert plan.writes == lossy.writes
    assert plan.losses == lossy.losses


@pytest.mark.parametrize("fmt", FORMATS)
def test_campaign_requires_character_writes_for_a_new_member(fmt: StoryFormat) -> None:
    source, template = _pair(fmt)
    ordinary = ordinary_plan(source, template, _CAMPAIGN[fmt])
    without_robo = replace(
        ordinary,
        writes=tuple(
            w for w in ordinary.writes if not w.field.startswith("canonical.characters.Robo.")
        ),
    )

    message = _error(_plan(source, template, ordinary=without_robo))

    assert "new active member Robo" in message


@pytest.mark.parametrize("fmt", FORMATS)
def test_campaign_refuses_an_output_that_another_planner_changes(fmt: StoryFormat) -> None:
    source, template = _pair(fmt)
    ordinary = ordinary_plan(source, template, _CAMPAIGN[fmt])
    offset = EVENTS_OFFSET[fmt] + 0x011
    foreign = PatchWrite("slot", "other", offset, 1, "u8", "household", 0x01)

    message = _error(
        _plan(source, template, ordinary=replace(ordinary, writes=(*ordinary.writes, foreign)))
    )

    assert "events differ from the source at 0x011" in message


def test_output_failures_accept_only_the_magic_access_flag_bit_7() -> None:
    source = save("snes-raw", SOURCE_SLOT, {0x1E0: 0x41})
    template = save("ds-raw", TEMPLATE_SLOT)
    record = extract_story_record(source.slot, "snes-raw")
    magic = EVENTS_OFFSET["ds-raw"] + 0x1E0

    plan = ordinary_plan(source, template, _CAMPAIGN["ds-raw"])

    def failures(value: int) -> list[str]:
        write = PatchWrite("slot", "magic", magic, 1, "u8", "techs", value)
        return output_failures(replace(plan, writes=(write,)), record, template.slot, "ds-raw")

    assert not any("events differ" in reason for reason in failures(0xC1))
    assert any("events differ from the source at 0x1E0" in reason for reason in failures(0x40))
    assert "campaign output locations differ from the source" not in failures(0xC1)


def test_output_failures_name_each_differing_record_part() -> None:
    source = save("snes-raw", SOURCE_SLOT, map_id=0x1F0, joined=0xF8, key_count=2)
    template = save("ds-raw", TEMPLATE_SLOT, map_id=0x050)
    record = extract_story_record(source.slot, "snes-raw")
    empty = replace(ordinary_plan(source, template, _CAMPAIGN["ds-raw"]), writes=())

    reasons = output_failures(empty, record, template.slot, "ds-raw")

    for part in ("locations", "joined mask", "key items"):
        assert f"campaign output {part} differ from the source" in reasons
    assert "campaign output: field save off a save point (0x1CF&80 is clear)" in reasons


def _derived(
    counter: int,
    events: dict[int, int] | None = None,
    *,
    map_id: int = 0x1F1,
    joined: int = 0xE8,
) -> dict[int, int]:
    """The derived DS bytes for a SNES source at ``counter`` onto a template whose derived
    bytes are all set, so every cleared bit shows the rule overriding the template."""

    source = save(
        "snes-raw", SOURCE_SLOT, {0x000: counter, **(events or {})}, map_id=map_id, joined=joined
    ).slot
    template = bytearray(save("ds-raw", TEMPLATE_SLOT).slot)
    for offset in (0xD5A, 0xD5B, 0x20AC, 0x20AE, 0x2138, 0x2166):
        template[offset] = 0xFF
    return ds_derived_bytes(extract_story_record(source, "snes-raw"), bytes(template))


@pytest.mark.parametrize(
    ("counter", "events", "map_id", "expected"),
    [
        (0x0B, {}, 0x1F0, 0x00),
        (0x0C, {}, 0x1F0, 0x02),  # 600 A.D. reached through the gate (map 0x071)
        (0x33, {}, 0x1F0, 0x06),  # 2300 A.D. (map 0x0D0)
        (0x47, {0x0A8: 0x40}, 0x1F0, 0x07),  # the Gaspar talk implies the End of Time
        (0x48, {}, 0x1F0, 0x07),
        (0x6C, {}, 0x1F0, 0x07),  # 6C in 1000 A.D.: prehistory not reached yet
        (0x6C, {}, 0x1F3, 0x0F),  # 6C on the prehistory world
        (0x6C, {}, 0x111, 0x0F),  # 6C in a field: the template's bit
        (0x6D, {}, 0x1F0, 0x0F),
        (0x9F, {}, 0x1F0, 0x1F),  # 12,000 B.C. (map 0x15F); bits 5-7 never set
    ],
)
def test_era_bits_follow_their_arrival_scenes(
    counter: int, events: dict[int, int], map_id: int, expected: int
) -> None:
    assert _derived(counter, events, map_id=map_id)[0x2138] == expected


@pytest.mark.parametrize(
    ("counter", "events", "map_id", "expected"),
    [
        (0x0B, {}, 0x1F0, 0x00),
        (0x0B, {}, 0x1F1, 0x01),  # the minimap loader sets a world's bit on that world
        (0x33, {}, 0x1F0, 0x03),
        (0x33, {0x199: 0x04}, 0x1F0, 0x07),
        (0x49, {0x0A8: 0x40}, 0x1F0, 0x07),
        (0x9F, {}, 0x1F0, 0x0B),  # 9F off world 0x1F4: the template's bit 3
        (0x9F, {}, 0x1F4, 0x0B),
        (0xA2, {0x0AF: 0x20, 0x1A3: 0x80}, 0x1F0, 0x3B),
    ],
)
def test_script_flags_follow_worlds_and_their_setting_scenes(
    counter: int, events: dict[int, int], map_id: int, expected: int
) -> None:
    assert _derived(counter, events, map_id=map_id)[0x2166] == expected


@pytest.mark.parametrize(
    ("counter", "joined", "events", "expected"),
    [
        # (0xD5A, 0xD5B, 0x20AE, 0x20AC)
        (0x03, 0xA0, {}, (0x05, 0x01, 0x85, 0xFF)),  # Crono and Lucca; before Marle's name
        (0x3C, 0xF0, {}, (0x0F | 0x08, 0x03, 0x8F, 0xFF)),  # Robo joined: movie 3
        (0x6F, 0xF8, {}, (0x3F, 0x03, 0x9F, 0xFF)),  # Ayla named in the meeting before joining
        (0xCF, 0xFE, {0x0EE: 0x80}, (0xFF, 0x03, 0xFF, 0xFF)),  # Epoch named, Magus joined
    ],
)
def test_join_bytes_follow_names_and_joins(
    counter: int, joined: int, events: dict[int, int], expected: tuple[int, int, int, int]
) -> None:
    values = _derived(counter, events, joined=joined)

    assert (values[0xD5A], values[0xD5B], values[0x20AE], values[0x20AC]) == expected


def test_reversed_joined_puts_character_id_order_in_the_low_bits() -> None:
    assert reversed_joined(0x80) == 0x01
    assert reversed_joined(0xE8) == 0x17
    assert reversed_joined(0xF8) == 0x1F


@pytest.mark.parametrize("fmt", FORMATS)
def test_story_report_names_the_campaign_stage_and_lists_its_writes(fmt: StoryFormat) -> None:
    source, template = _pair(fmt)
    plan = _plan(source, template)
    writes = tuple(write for write in plan.writes if write.planner in STORY_PLANNERS)

    report = build_story_report(
        source_slot=source.slot,
        source_format=source.fmt,
        template_slot=template.slot,
        template_format=fmt,
        baseline=None,
        stage=story_stage(_CAMPAIGN[fmt]),
        writes=writes,
    )

    assert report["stage"] == "campaign"
    listed = report["writes"]
    assert isinstance(listed, list)
    counter = next(item for item in listed if item["field"].endswith("events[0x000]"))
    assert (counter["index"], counter["written"]) == ("0x000", "0x5A")
    assert all(item["index"] is None for item in listed if "roster" in item["field"])


@pytest.mark.parametrize("fmt", FORMATS)
def test_campaign_refuses_a_source_past_the_corpus_evidence(fmt: StoryFormat) -> None:
    source, template = _pair(fmt)
    late = patch(source, {EVENTS_OFFSET[source.fmt]: 0xD7})

    assert "counter 0xD7 is past the corpus evidence" in _error(_plan(late, template))


def test_campaign_zeroes_the_ds_script_block_engine_bytes_and_key_flags() -> None:
    source, template = _pair("ds-raw")
    noisy = patch(template, {0x2140: 0x33, 0x43A: 0x01, 0xBB7: 0x09})

    output = write_checked(_plan(source, noisy), noisy)
    slot = ds.extract_slots(output)[TEMPLATE_SLOT].data

    assert (slot[0x2140], slot[0x43A], slot[0xBB7]) == (0, 0, 0)


@pytest.mark.parametrize("fmt", FORMATS)
def test_campaign_carries_a_residual_prison_countdown_but_refuses_a_save_latch(
    fmt: StoryFormat,
) -> None:
    source, template = _pair(fmt)
    base = EVENTS_OFFSET[source.fmt]

    output = write_checked(_plan(patch(source, {base + 0x197: 0x01}), template), template)
    extract = ds.extract_slots if fmt == "ds-raw" else snes.extract_slots
    assert extract(output)[TEMPLATE_SLOT].data[EVENTS_OFFSET[fmt] + 0x197] == 0x01

    latched = _plan(patch(source, {base + 0x1CF: 0x80}), template)
    assert "event 0x1CF is 0x80, not 0" in _error(latched)


@pytest.mark.parametrize("fmt", FORMATS)
def test_campaign_carries_a_new_game_plus_world_save(fmt: StoryFormat) -> None:
    source, template = _pair(fmt)
    new_game_plus = patch(source, {EVENTS_OFFSET[source.fmt] + 0x1CF: 0x10})

    output = write_checked(_plan(new_game_plus, template), template)

    extract = ds.extract_slots if fmt == "ds-raw" else snes.extract_slots
    slot = extract(output)[TEMPLATE_SLOT].data
    assert slot[EVENTS_OFFSET[fmt] + 0x1CF] == 0x10
    if fmt == "ds-raw":
        assert slot[0x2129] == 0x01  # the DS copy of the New Game+ bit


def test_the_script_block_is_zero_through_a2_and_the_templates_later() -> None:
    early = _derived(0xA2)
    late = _derived(0xD2)

    assert early[0x2140] == 0x00
    assert 0x2140 not in late


@pytest.mark.parametrize("fmt", FORMATS)
def test_campaign_keeps_the_templates_ds_only_event_bits(fmt: StoryFormat) -> None:
    source, template = _pair(fmt)
    source_base, base = EVENTS_OFFSET[source.fmt], EVENTS_OFFSET[fmt]
    source = patch(source, {source_base + 0x1FA: 0x02})
    template = patch(template, {base + 0x021: 0xFF, base + 0x1FA: 0x09, base + 0x1FB: 0x45})

    output = write_checked(_plan(source, template), template)

    extract = ds.extract_slots if fmt == "ds-raw" else snes.extract_slots
    slot = extract(output)[TEMPLATE_SLOT].data
    # The carried 0x1FA&02 joins the template's DS-only 0x1FA&09.
    assert (slot[base + 0x021], slot[base + 0x1FA], slot[base + 0x1FB]) == (0xFF, 0x0B, 0x45)


def test_campaign_carries_a_save_count_clamped_to_the_ds_maximum() -> None:
    source, template = _pair("ds-raw")
    counted = patch(source, {snes.SAVE_COUNT_OFFSET: 150})

    plan = _plan(counted, template)
    output = write_checked(plan, template)

    slot = ds.extract_slots(output)[TEMPLATE_SLOT].data
    assert int.from_bytes(slot[ds.SAVE_COUNT_OFFSET : ds.SAVE_COUNT_OFFSET + 4], "little") == 99
    clamp = [loss for loss in plan.losses if loss.field == "canonical.resources.save_count"]
    assert [(loss.source_value, loss.written_value) for loss in clamp] == [(150, 99)]


@pytest.mark.parametrize(
    ("map_id", "modes", "copies", "warned"),
    [
        (0x047, (3, 2, 0x80), (35 * 8, 25 * 8), False),  # derived from the castle's world exit
        (0x1D0, (2, 0, 0x80), (54 * 8, 24 * 8), False),  # recorded End of Time entrance
        (0x194, (3, 2, 0x80), (35 * 8, 26 * 8), True),  # script-only area: template copies
    ],
)
def test_campaign_carries_a_save_point_field_save_to_ds(
    map_id: int, modes: tuple[int, int, int], copies: tuple[int, int], warned: bool
) -> None:
    source, template = _pair("ds-raw", map_id=map_id)
    source = patch(source, {EVENTS_OFFSET["snes-raw"] + 0x1CF: 0x80})

    plan = _plan(source, template)
    slot = ds.extract_slots(write_checked(plan, template))[TEMPLATE_SLOT].data

    assert (slot[0x204A], slot[0x2050], slot[0x2129]) == modes
    x8, y8 = (int.from_bytes(slot[offset : offset + 2], "little") for offset in (0x2052, 0x2054))
    assert (x8, y8) == copies
    assert any("No recorded world entrance" in warning for warning in plan.warnings) == warned
    record = extract_story_record(slot, "ds-raw")
    assert record.locations[0].map_id == map_id and record.events[0x1CF] == 0x80


@pytest.mark.parametrize(("new_game_plus", "kept"), [(False, True), (True, False)])
def test_a_return_to_the_ds_save_spot_keeps_its_world_bytes(
    new_game_plus: bool, kept: bool
) -> None:
    """A native End of Time save holds 0x2129 = 00 and a script-placed entrance copy; a return
    onto that save keeps them, unless the source's New Game+ bit no longer matches."""

    source, _ = _pair("ds-raw", map_id=0x1D0)
    latch = 0x90 if new_game_plus else 0x80
    source = patch(source, {EVENTS_OFFSET["snes-raw"] + 0x1CF: latch})
    native = {0x204A: 2, 0x2050: 0, 0x2129: 0, 0x2052: 0xA0, 0x2053: 0x01, 0x2054: 0x10}
    template = patch(save("ds-raw", TEMPLATE_SLOT, {0x14C: 0x05}, map_id=0x1D0), native)

    slot = ds.extract_slots(write_checked(_plan(source, template), template))[TEMPLATE_SLOT].data

    held = {offset: slot[offset] for offset in native}
    assert (held == native) == kept
    if not kept:
        assert (slot[0x204A], slot[0x2050], slot[0x2129]) == (2, 0, 0x81)


def test_campaign_carries_a_save_point_field_save_to_snes() -> None:
    source, template = _pair("snes-raw", map_id=0x031)
    source = patch(source, {EVENTS_OFFSET["ds-raw"] + 0x1CF: 0x80})

    slot = snes.extract_slots(write_checked(_plan(source, template), template))[TEMPLATE_SLOT].data

    record = extract_story_record(slot, "snes-raw")
    assert (record.locations[0].map_id, record.events[0x1CF]) == (0x031, 0x80)


# One party slot's stash: SNES helmet Iron Helm 7C, armor Hide Tunic 5B, weapon Wood Sword 01,
# accessory Bandana 95; DS helmet 2001, armor 1001 (u16 events), weapon 0001, accessory 3001
# (DS-only block 0x216D).
_SNES_STASH = {0x0BA: 0x01, 0x0BB: 0x7C, 0x0BC: 0x5B, 0x0BD: 0x01, 0x0BE: 0x95}


def test_campaign_translates_the_blackbird_stash_to_ds() -> None:
    source, template = _pair("ds-raw")
    stashed = patch(source, {EVENTS_OFFSET["snes-raw"] + i: v for i, v in _SNES_STASH.items()})

    slot = ds.extract_slots(write_checked(_plan(stashed, template), template))[TEMPLATE_SLOT].data

    events = EVENTS_OFFSET["ds-raw"]
    assert slot[events + 0x0BB : events + 0x0BF] == bytes((0x01, 0x20, 0x01, 0x10))
    assert slot[0x216D:0x2171] == bytes((0x01, 0x00, 0x01, 0x30))


def test_campaign_translates_the_blackbird_stash_to_snes() -> None:
    source, template = _pair("snes-raw")
    events = EVENTS_OFFSET["ds-raw"]
    ds_stash = {events + 0x0BA: 0x80, events + 0x0BB: 0x01, events + 0x0BC: 0x20}
    ds_stash |= {events + 0x0BD: 0x00, events + 0x0BE: 0x10}  # armor empty
    ds_stash |= {0x216D: 0x01, 0x216E: 0x00, 0x216F: 0x00, 0x2170: 0x30}  # accessory empty
    ds_stash |= dict.fromkeys(range(0x2171, 0x2179), 0)  # party slots 1 and 2 stashed nothing
    stashed = patch(source, ds_stash)

    slot = snes.extract_slots(write_checked(_plan(stashed, template), template))[TEMPLATE_SLOT].data

    base = EVENTS_OFFSET["snes-raw"]
    assert slot[base + 0x0BB : base + 0x0BF] == bytes((0x7C, 0x5A, 0x01, 0x94))


def test_campaign_refuses_a_stashed_item_without_an_equivalent() -> None:
    source, template = _pair("ds-raw")
    stashed = patch(source, {EVENTS_OFFSET["snes-raw"] + i: v for i, v in _SNES_STASH.items()})
    stashed = patch(stashed, {EVENTS_OFFSET["snes-raw"] + 0x0BD: 0x1B})  # a dummy weapon

    assert "stashed weapon of party slot 0 has no DS equivalent" in _error(_plan(stashed, template))


def test_campaign_leaves_a_ds_only_stashed_item_empty_on_snes_and_captures_it() -> None:
    source, template = _pair("snes-raw")
    events = EVENTS_OFFSET["ds-raw"]
    ds_stash = {events + 0x0BA: 0x01, events + 0x0BB: 0x00, events + 0x0BC: 0x20}
    ds_stash |= {events + 0x0BD: 0x00, events + 0x0BE: 0x10}  # helmet and armor empty
    ds_stash |= {0x216D: 0x5D, 0x216E: 0x00, 0x216F: 0x00, 0x2170: 0x30}  # DS-only weapon 005D
    ds_stash |= dict.fromkeys(range(0x2171, 0x2179), 0)  # party slots 1 and 2 stashed nothing
    stashed = patch(source, ds_stash)

    plan = _plan(stashed, template)
    slot = snes.extract_slots(write_checked(plan, template))[TEMPLATE_SLOT].data

    assert slot[EVENTS_OFFSET["snes-raw"] + 0x0BD] == 0x00  # the empty weapon placeholder
    field = "canonical.progress.blackbird_stash[0].weapon"
    assert [(c.field, c.original_value, c.exported_value) for c in plan.sidecar_captures] == [
        (field, 0x5D, 0x00)
    ]
    assert any(loss.field == field for loss in plan.losses)


def test_campaign_refuses_an_unused_stashed_item_on_snes() -> None:
    source, template = _pair("snes-raw")
    events = EVENTS_OFFSET["ds-raw"]
    stashed = patch(source, {events + 0x0BA: 0x01, 0x216D: 0x56})  # unused weapon ID 0056

    assert "has no SNES equivalent" in _error(_plan(stashed, template))


@pytest.mark.parametrize("fmt", FORMATS)
def test_campaign_refuses_a_tech_re_plan_that_still_keeps_the_target_techs(
    fmt: StoryFormat,
) -> None:
    """Magic access hides the TP check on the first plan; the re-plan with magic access
    following the story runs it, and unconfirmed TP keeps the unit, so the story refuses."""

    source, template = _pair(fmt)
    source = patch(source, {EVENTS_OFFSET[source.fmt] + 0x1E0: 0x47})
    source.ir.confidence["canonical.characters.Crono.next_tech_tp"] = "unknown"

    message = _error(_plan(source, template))

    assert message.startswith(
        "campaign story: the tech plan still keeps the target's techs: "
        "Source TP totals or next-tech countdowns are unconfirmed or out of range"
    )


@pytest.mark.parametrize("fmt", FORMATS)
def test_campaign_re_plans_the_tech_unit_when_only_magic_access_kept_it(fmt: StoryFormat) -> None:
    source, template = _pair(fmt)
    source = patch(source, {EVENTS_OFFSET[source.fmt] + 0x1E0: 0x47})
    ordinary = ordinary_plan(source, template, _CAMPAIGN[fmt])
    kept = ordinary.preserved_target_features
    assert [f.code for f in kept if isinstance(f, TechPreservedFeature)] == ["magic_access"]

    output = write_checked(_plan(source, template, ordinary=ordinary), template)

    extract = ds.extract_slots if fmt == "ds-raw" else snes.extract_slots
    slot = extract(output)[TEMPLATE_SLOT].data
    assert slot[EVENTS_OFFSET[fmt] + 0x1E0] & 0x7F == 0x47


@pytest.mark.parametrize("fmt", FORMATS)
def test_directions_run_the_campaign_story_and_report_its_stage(fmt: StoryFormat) -> None:
    source, template = _pair(fmt)

    if fmt == "ds-raw":
        execution = SnesToDsDirection().execute_conversion(
            source_bytes=source.raw,
            source_slot=SOURCE_SLOT,
            target_bytes=template.raw,
            target_slot=TEMPLATE_SLOT,
            profile=_CAMPAIGN[fmt],
            policy=compatible_policy(),
            output_wrapper="raw",
            input_wrapper_hint="ds-raw",
            dry_run=True,
        )
    else:
        execution = DsToSnesDirection().execute_conversion(
            source_bytes=source.raw,
            source_slot=SOURCE_SLOT,
            target_bytes=template.raw,
            target_slot=TEMPLATE_SLOT,
            profile=_CAMPAIGN[fmt],
            policy=compatible_policy(),
            dry_run=True,
        )

    assert any(write.planner == CAMPAIGN_GROUP for write in execution.plan.writes)
    story = execution.report.story
    assert story is not None and story["stage"] == "campaign"


def test_campaign_carries_a_ds_save_with_ds_only_items_to_snes() -> None:
    source, template = _pair("snes-raw")
    # A DS-only consumable and a DS-only key item in the DS source.
    ds_only = {0xB20: 0x20, 0xB21: 0x40, 0xB22: 3, 0xBB8: 0x20, 0xBB9: 0x50, 0xBBA: 1}
    with_ds_only = patch(source, ds_only)

    plan = _plan(with_ds_only, template)
    write_checked(plan, template)

    assert {c.field for c in plan.sidecar_captures} >= {
        "canonical.inventory.ds_only[0x4020]",
        "canonical.inventory.ds_only[0x5020]",
    }


def test_campaign_keeps_the_ds_templates_own_ds_only_keys() -> None:
    source, template = _pair("ds-raw")
    template = patch(template, {0xBB8: 0x20, 0xBB9: 0x50, 0xBBA: 1})

    slot = ds.extract_slots(write_checked(_plan(source, template), template))[TEMPLATE_SLOT].data

    keys = [int.from_bytes(slot[0xBB4 + 4 * i : 0xBB6 + 4 * i], "little") for i in range(4)]
    assert 0x5020 in keys


@pytest.mark.parametrize(
    ("counter", "expected"),
    [
        (0x3B, 0),
        (0x3C, 0x08),
        (0x6E, 0x08),
        (0x6F, 0x18),
        (0x86, 0x18),
        (0x87, 0x38),
        (0x89, 0x38),
        (0x8A, 0x78),
        (0x92, 0x78),
        (0x93, 0xF8),
    ],
)
@pytest.mark.parametrize("history", [0, 0x07, 0xF8, 0xFF])
def test_movie_log_adds_only_story_proven_movies(counter: int, expected: int, history: int) -> None:
    source = save("snes-raw", SOURCE_SLOT, {0: counter}).slot
    template = bytearray(save("ds-raw", TEMPLATE_SLOT).slot)
    template[0x20AC] = history

    values = ds_derived_bytes(extract_story_record(source, "snes-raw"), bytes(template))

    assert values[0x20AC] == history | expected


@pytest.mark.parametrize("change", ["none", "order", "count", "key"])
def test_ds_key_list_keeps_equivalent_holes_and_flags_else_rewrites(change: str) -> None:
    source, template = _pair("ds-raw")
    source = patch(source, {1: 0xD5, 0x101: 3})  # Pendant, Gate Key, in that order.
    native = bytes.fromhex("07500209 00000007 06500306")
    template = patch(template, {0xBB4 + i: value for i, value in enumerate(native)})
    if change == "order":
        template = patch(template, {0xBB4: 6, 0xBB6: 3, 0xBBC: 7, 0xBBE: 2})
    elif change == "count":
        template = patch(template, {0xBBE: 4})
    elif change == "key":
        template = patch(template, {0xBBC: 1})
    original = template.slot[0xBB4:0xC68]

    plan = _plan(source, template)
    output = ds.extract_slots(write_checked(plan, template))[TEMPLATE_SLOT].data

    if change == "none":
        assert output[0xBB4:0xC68] == original
        assert not any(0xBB4 <= w.offset < 0xC68 for w in plan.writes)
    else:
        assert output[0xBB4:0xBC0] == bytes.fromhex("07500200 06500300 00000000")


@pytest.mark.parametrize("hole", [True, False])
def test_campaign_sidecar_restores_keys_into_equivalent_list_without_moving_bytes(
    hole: bool,
) -> None:
    source, template = _pair("ds-raw")
    source = patch(source, {1: 0xD5, 0x101: 3})
    native = bytes.fromhex("07500209 00000007 06500306" if hole else "07500209 06500306")
    template = patch(template, {0xBB4 + i: value for i, value in enumerate(native)})
    returning = SnesToDsDirection().execute_conversion(
        source_bytes=source.raw, source_slot=SOURCE_SLOT,
        target_bytes=template.raw, target_slot=TEMPLATE_SLOT,
        profile=_CAMPAIGN["ds-raw"], policy=compatible_policy(),
        sidecar_entries=tuple(SidecarCapture(
            f"canonical.inventory.ds_only[0x{item:04X}]", 1, 0, "DS-only key"
        ) for item in (0x501D, 0x501E)),
    )
    assert returning.output_bytes is not None
    output = ds.extract_slots(returning.output_bytes)[TEMPLATE_SLOT].data
    expected = bytearray(template.slot[0xBB4:0xC68])
    first = 4 if hole else 8
    second = 12
    for index, item in ((first, 0x501D), (second, 0x501E)):
        expected[index:index + 3] = item.to_bytes(2, "little") + b"\x01"
    assert output[0xBB4:0xC68] == bytes(expected)
    assert all(r.status == "restored" for r in returning.plan.sidecar_restorations)


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("new_game_plus", [False, True])
def test_every_campaign_preservation_names_bytes_that_stay_the_templates(
    fmt: StoryFormat, new_game_plus: bool
) -> None:
    source, template = _pair(fmt)
    source = patch(
        source,
        {
            EVENTS_OFFSET[source.fmt]: 0xA2,
            EVENTS_OFFSET[source.fmt] + 0x052: 200,
            EVENTS_OFFSET[source.fmt] + 0x05F: 77,
            EVENTS_OFFSET[source.fmt] + 0x1CF: 0x10 if new_game_plus else 0,
        },
    )
    ordinary = ordinary_plan(source, template, _CAMPAIGN[fmt])
    # The older reverse inventory plan uses this broad alias instead of key_item.
    field = "canonical.inventory.key_items_and_unknown_ids"
    ordinary = replace(
        ordinary,
        issues=(
            *ordinary.issues,
            PlanIssue(
                field_group="inventory",
                field=field,
                classification="preserve_target",
                severity="info",
                message="old",
            ),
            PlanIssue(
                field_group="progress",
                classification="derived",
                severity="info",
                message="unscoped diagnostic stays",
            ),
        ),
        preserved_target_features=(
            *ordinary.preserved_target_features,
            PreservedTargetFeature(field, "preserve_target", "old"),
        ),
    )
    plan = _plan(source, template, ordinary=ordinary)
    output = write_checked(plan, template)
    extract = ds.extract_slots if fmt == "ds-raw" else snes.extract_slots
    slot = extract(output)[TEMPLATE_SLOT].data

    preserved = {feature.field for feature in plan.preserved_target_features
                 if not feature.field.startswith("canonical.options.")}
    prefix = "canonical.progress.story_state.events["
    assert preserved == {f"{prefix}0x{index:03X}]" for index in EXCLUDED_EVENTS}
    for field in preserved:
        index = int(field.removeprefix(prefix).removesuffix("]"), 16)
        offset = EVENTS_OFFSET[fmt] + index
        assert slot[offset] == template.slot[offset], field
    stale = {
        "canonical.progress.world",
        "canonical.resources.silver_points",
        "canonical.resources.cat_food",
        "canonical.inventory.key_items_and_unknown_ids",
    }
    assert not stale.intersection(issue.field for issue in plan.issues)
    assert any(issue.message == "unscoped diagnostic stays" for issue in plan.issues)
    for index, value in ((0x052, 200), (0x05F, 77)):
        assert slot[EVENTS_OFFSET[fmt] + index] == value
        assert slot[EVENTS_OFFSET[fmt] + index] != template.slot[EVENTS_OFFSET[fmt] + index]
    if fmt == "ds-raw":
        assert slot[0x20AC] != template.slot[0x20AC]
        if new_game_plus:
            assert slot[0xD8A] != template.slot[0xD8A]


@pytest.mark.parametrize("name", ["éàç", "\uff23\uff48\uff52\uff4f\uff4e\uff4f", "クロノ", "魔王"])
def test_reverse_campaign_allows_reported_name_fallback_with_exact_sidecar(name: str) -> None:
    from saveconv.games.chrono_trigger.ds_names import encode_name

    source, template = _pair("snes-raw")
    encoded = encode_name(name).ljust(ds.NAME_TEXT_LENGTH, b"\0")
    source = patch(source, {ds.NAME_OFFSET + i: value for i, value in enumerate(encoded)})
    plan = _plan(source, template)
    assert not plan.blocked_field_groups
    assert any(write.planner == CAMPAIGN_GROUP for write in plan.writes)
    loss = next(loss for loss in plan.losses if loss.field == "canonical.names.characters.Crono")
    assert loss.source_value == name and loss.written_value == "Hero"
    assert "keeping destination name" in loss.reason
    assert any(capture.original_value == name for capture in plan.sidecar_captures)
    ordinary = ordinary_plan(source, template, _CAMPAIGN[template.fmt])
    uncaptured = replace(ordinary, sidecar_captures=())
    assert "loss-free player transfer" in _error(_plan(source, template, ordinary=uncaptured))


@pytest.mark.parametrize("fault", ["original", "exported", "missing_preservation"])
def test_campaign_name_exception_requires_matching_capture_and_preservation(fault: str) -> None:
    source, template = _pair("snes-raw")
    source = patch(source, {ds.NAME_OFFSET: 0x85, ds.NAME_OFFSET + 1: 0x1F,
                            ds.NAME_OFFSET + 2: 0})
    ordinary = ordinary_plan(source, template, _CAMPAIGN[template.fmt])
    name_field = "canonical.names.characters.Crono"
    if fault == "missing_preservation":
        ordinary = replace(ordinary, preserved_target_features=tuple(
            item for item in ordinary.preserved_target_features if item.field != name_field
        ))
    else:
        captures = tuple(
            replace(item, original_value="changed") if fault == "original"
            else replace(item, exported_value="changed")
            for item in ordinary.sidecar_captures
        )
        ordinary = replace(ordinary, sidecar_captures=captures)
    assert "loss-free player transfer" in _error(_plan(source, template, ordinary=ordinary))


def test_ds_only_location_cannot_reach_snes() -> None:
    from saveconv.games.chrono_trigger.story_state import LOCATION_OFFSETS

    source, template = _pair("snes-raw")
    offset = LOCATION_OFFSETS["ds-raw"][0]
    source = patch(source, {offset: 0x14, offset + 1: 0x02, 0x228 + 0x1CF: 0x80})
    assert "Arena of the Ages, Lost Sanctum" in _error(_plan(source, template))


def test_bound_return_replaces_another_templates_exclusive_item_set() -> None:
    source, template = _pair("ds-raw")
    # A template bag with seven copies, plus an unrelated exclusive key.
    template = patch(template, {0x8B8: 0x21, 0x8B9: 0x10, 0x8BA: 7,
                                0xBB8: 0x20, 0xBB9: 0x50, 0xBBA: 1})
    returning = SnesToDsDirection().execute_conversion(
        source_bytes=source.raw, source_slot=SOURCE_SLOT,
        target_bytes=template.raw, target_slot=TEMPLATE_SLOT,
        profile=_CAMPAIGN["ds-raw"], policy=compatible_policy(),
        sidecar_entries=(SidecarCapture("canonical.inventory.ds_only[0x1021]", 3, 0, "DS-only"),),
    )
    assert returning.output_bytes is not None
    output = ds.extract_slots(returning.output_bytes)[TEMPLATE_SLOT].data
    assert output[0x8B8:0x8BB] == bytes((0x21, 0x10, 3))
    assert output[0xBB8:0xBBB] == bytes(3)


def test_campaign_clock_refusal_reports_the_actual_limit() -> None:
    source, template = _pair("snes-raw")
    seconds = 400_000
    changes = {offset + i: value for offset in (ds.TIMER_OFFSET, ds.TIMER_MIRROR_OFFSET)
               for i, value in enumerate(seconds.to_bytes(4, "little"))}
    source = patch(source, changes)
    assert _error(_plan(source, template)).startswith("SNES timer stores at most 99:59:59")


def test_player_only_ir_plan_does_not_require_native_template_for_displaced_gear() -> None:
    from saveconv.core.policies.capability_profiles import CHRONO_TRIGGER_DS_DEFAULT

    source, template = _pair("ds-raw")
    plan = SnesToDsDirection().build_plan(
        source=source.ir, source_slot=SOURCE_SLOT, target=template.ir,
        target_slot=TEMPLATE_SLOT, profile=CHRONO_TRIGGER_DS_DEFAULT,
        policy=compatible_policy(),
    )
    assert plan.writes
    assert not any(issue.severity == "error" for issue in plan.issues)


@pytest.mark.parametrize("tuple_index", [1, 2])
@pytest.mark.parametrize("map_id", [0x1F1, 0x031], ids=["world", "save-point"])
def test_stale_ds_only_return_tuple_does_not_refuse_shared_save(
    tuple_index: int, map_id: int
) -> None:
    from saveconv.games.chrono_trigger.story_state import LOCATION_OFFSETS

    source, template = _pair("snes-raw", map_id=map_id)
    offset = LOCATION_OFFSETS["ds-raw"][tuple_index]
    source = patch(source, {offset: 0x8E, offset + 1: 0x02,
                            0x228 + 0x1CF: 0x80 if map_id < 0x1F0 else 0})
    assert not any(issue.severity == "error" for issue in _plan(source, template).issues)


@pytest.mark.parametrize("counter", [0x6C, 0xD3, 0xD5, 0xD6])
@pytest.mark.parametrize("omen_seen", [False, True])
@pytest.mark.parametrize("captured", [None, 0x45])
def test_ds_gate_derivation_keeps_bound_history_and_unowned_progress(
    counter: int, captured: int | None, omen_seen: bool,
) -> None:
    source, template = _pair("ds-raw")
    source = patch(source, {0x603: counter, 0x603 + 0x0CC: 0x02 if omen_seen else 0})
    template = patch(template, {0x423: 0xF5, 0x249: 0xA5, 0x422: 0x09})
    plan = _plan(source, template)
    output = ds.extract_slots(write_checked(plan, template))[TEMPLATE_SLOT].data
    assert output[0x423] == 0xF5 | (0x0A if omen_seen else 0)
    assert output[0x249] == 0xA5  # DS-only chest history
    assert output[0x422] & 0x09 == 0x09
    assert any(a.class_ == "derived" and "1FB" in a.field for a in plan.assumptions)
    derived = ds_derived_bytes(extract_story_record(source.slot, "snes-raw"), template.slot,
                               captured)
    assert derived[0x423] == (captured if captured is not None else output[0x423])


@pytest.mark.parametrize(("counter", "epoch", "expected"), [
    (0xBD, False, 0), (0xAE, True, 1), (0xCE, True, 1), (0xCF, True, 3),
])
@pytest.mark.parametrize("history", [0, 0x80, 3, 0xFF])
def test_late_movies_follow_epoch_departure_and_ocean_palace(
    counter: int, epoch: bool, expected: int, history: int,
) -> None:
    source = save("snes-raw", SOURCE_SLOT, {0: counter, 0xEF: 0x10 if epoch else 0}).slot
    template = bytearray(save("ds-raw", TEMPLATE_SLOT).slot)
    template[0x20AD] = history
    values = ds_derived_bytes(extract_story_record(source, "snes-raw"), bytes(template))
    assert values[0x20AD] == history | expected


@pytest.mark.parametrize("mode", [0x80, 0x81])
def test_post_vortex_world_latch_exports_without_copying_ds_mode(mode: int) -> None:
    source = patch(save("ds-raw", SOURCE_SLOT, {0x1CF: (mode & 1) << 4}), {0x2129: mode})
    template = save("snes-raw", TEMPLATE_SLOT)
    output = write_checked(_plan(source, template), template)
    slot = snes.extract_slots(output)[TEMPLATE_SLOT].data
    assert slot[0x5F3:0x5F7] == source.slot[0x428:0x42C]
    inside = patch(source, {0x428: 0x98, 0x429: 2})
    assert "Dimensional Vortex" in _error(_plan(inside, template))


@pytest.mark.parametrize("new_cycle", [False, True])
def test_bound_new_cycle_starts_the_ds_cycle_even_on_a_marked_template(new_cycle: bool) -> None:
    """With a sidecar captured before the SNES New Game+ start, the DS cycle regions and
    DS-only events hold the start values (ARM9 0x02029C28) whatever the template's marker;
    without that evidence a marked template keeps them (M13 rule)."""

    source, template = _pair("ds-raw")
    source = patch(source, {0x603 + 0x1CF: 0x10})
    template = patch(template, {0x423: 0x4F, 0x249: 0xA5, 0x422: 0x09, 0xD8A: 0x01})
    profile = _CAMPAIGN["ds-raw"]
    plan = apply_campaign_story(
        ordinary_plan(source, template, profile), source_slot=source.slot,
        source_format=source.fmt, source_ir=source.ir, template_slot=template.slot,
        template_format=template.fmt, target=template.ir, profile=profile,
        ds_cycle_marker=0x4F, ds_new_cycle=new_cycle,
    )
    output = ds.extract_slots(write_checked(plan, template))[TEMPLATE_SLOT].data
    assert (output[0x249], output[0x422] & 0x09, output[0xD8A]) == (
        (0, 0, 0) if new_cycle else (0xA5, 0x09, 0x01)
    )
    assert output[0x423] == (0x45 if new_cycle else 0x4F)
