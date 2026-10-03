"""Offline story-transport checks against the census saves (design sections 2 and 8).

The saves live under ignored ``local-data/`` (or ``$SAVECONV_LOCAL_DATA``); a test
skips when a file it needs is absent and fails when a present file's hash drifts
from the census.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import replace
from pathlib import Path
from typing import TypedDict, cast

import pytest

from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.core.sidecars.document import SidecarStory, parse_sidecar_document
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.crosswalk import snes_to_ds_item
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirection,
    get_write_target_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesToDsDirection,
    get_target_profile,
)
from saveconv.games.chrono_trigger.inventory_layout import INVENTORY_LAYOUT
from saveconv.games.chrono_trigger.inventory_state import inspect_inventory
from saveconv.games.chrono_trigger.planners.story_crossing import (
    BIKE_KEY_AND_JOIN_BAN,
    WINDOW_3B,
    Window,
    crossing_plan,
    hop_failures,
    join_plan,
    window_of,
)
from saveconv.games.chrono_trigger.planners.story_history import NO_SIDECAR_WARNING
from saveconv.games.chrono_trigger.story_admission import load_admission_table
from saveconv.games.chrono_trigger.story_report import (
    build_story_export,
    check_join,
    compute_delta,
    differing_events,
)
from saveconv.games.chrono_trigger.story_state import (
    EVENTS_OFFSET,
    EXCLUDED_EVENTS,
    WORLD_MAP_IDS,
    StoryFormat,
    StoryRecord,
    extract_story_record,
    record_regions,
    settled_slot_sha256,
    world_save_problems,
)
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter
from saveconv.games.chrono_trigger.writers.snes_slot_writer import SnesSlotWriter

_REPO = Path(__file__).resolve().parents[3]
_LOCAL_DATA = Path(os.environ.get("SAVECONV_LOCAL_DATA", _REPO / "local-data"))
_CENSUS = cast(
    dict[str, object],
    json.loads((_REPO / "data/story_transport_census.json").read_text(encoding="utf-8")),
)
_TABLE = load_admission_table()


class _CensusLocation(TypedDict):
    map: str
    x: int
    y: int
    facing: int


class _CensusSave(TypedDict):
    platform: str
    file_sha256: str
    events_sha256: str
    story_counter: str
    location: list[_CensusLocation]
    roster: str
    joined_mask: str
    keys_ds_ids: list[str]


_SAVES = cast(dict[str, _CensusSave], _CENSUS["saves"])
_PAIRS = cast(list[dict[str, object]], _CENSUS["pairs"])
_PAIR_SAVES = {str(pair["id"]): (str(pair["snes_save"]), str(pair["ds_save"])) for pair in _PAIRS}
# Shared-transition boundary names that are not pair ids.
_PAIR_SAVES["office"] = _PAIR_SAVES["office_l5_l6"]
_PAIR_SAVES["office_grind"] = _PAIR_SAVES["office_l7_l6"]
# Files the hop and sibling checks read that the census ``saves`` list does not hash.
# Recorded from the frozen payloads; where a transport manifest lists the same file
# (future_arrival_transport_cases.json) its hash agrees.
_EXTRA_FILE_SHA256 = {
    "local-data/runtime-probe/future-arrival-20260930/conversions/direct-ds-to-snes.srm": (
        "e21d9fd4830c9e59e870a9ee91e7b9e7cff9c0f1c3c5c02ff2c68bbf20fc73cd"
    ),
    "local-data/runtime-probe/future-arrival-20260930/conversions/direct-snes-to-ds.sav": (
        "5954d425cbfdc1156e647c9fb3d7a51c773213f66016f2158dbdac5d5e292a8c"
    ),
    "local-data/runtime-probe/future-arrival-20260930/conversions/return-to-ds.sav": (
        "c346c00cc63959533fdc7680336ba33d6e4fad26831b37e3925afe070f7894bc"
    ),
    "local-data/runtime-probe/future-arrival-20260930/conversions/return-to-snes.srm": (
        "84b5e13a3bc89b7b6a30783a370a03b610a58c83e240f5a85c686a75c1379d6d"
    ),
    "local-data/runtime-probe/future-arrival-20260930/ds-d1/frozen/immediate.sav": (
        "f53a68f8433d59ff0e2e6299a1bf4579e1f6250185f47250eb917fdae1fd8b9b"
    ),
    "local-data/runtime-probe/future-arrival-20260930/ds-d2/frozen/continued.sav": (
        "4a8b1550b44d0d88b205d78e32ae9eaebc02c6eebc56184069c3d39fff606ec7"
    ),
    "local-data/runtime-probe/future-arrival-20260930/inputs/ds-native-start.sav": (
        "5d5b15c484ec3299ffaa3584667760a151d07869df2e651980e19991b374e3d1"
    ),
    "local-data/runtime-probe/future-arrival-20260930/inputs/snes-allslots-template.srm": (
        "9d41e4a92bcd9d4f1dfde2540c8e8d03b90f4895fba3cd75109977311ae5cf8f"
    ),
    "local-data/runtime-probe/future-arrival-20260930/inputs/snes-native-start.srm": (
        "c553e5592618c52f60cf6878bf34ce8203f892dc1226acc6bd02180ccfd8263d"
    ),
    "local-data/runtime-probe/future-arrival-20260930/snes-d1/frozen/immediate.srm": (
        "22e660ef8597981fff13d3fd36f995048c961c89183cc9242c7213e0a32f886d"
    ),
    "local-data/runtime-probe/future-arrival-20260930/snes-d2/frozen/continued.srm": (
        "be5ec5ea262cf4746b1f4d5801e786cce8eaba7d8577abafd5ed147012b502bc"
    ),
    "local-data/runtime-probe/switch-chain-20260930/conversions/leg1-source.srm": (
        "c553e5592618c52f60cf6878bf34ce8203f892dc1226acc6bd02180ccfd8263d"
    ),
    "local-data/runtime-probe/switch-chain-20260930/conversions/leg1.sav": (
        "5954d425cbfdc1156e647c9fb3d7a51c773213f66016f2158dbdac5d5e292a8c"
    ),
    "local-data/runtime-probe/switch-chain-20260930/conversions/leg2.srm": (
        "63f1e4e05c6ec0f9078467665f4abe954c6a164d0ad77c4e9de5ed8568b730e2"
    ),
    "local-data/runtime-probe/switch-chain-20260930/ds-l1a/frozen/immediate.sav": (
        "f53a68f8433d59ff0e2e6299a1bf4579e1f6250185f47250eb917fdae1fd8b9b"
    ),
    "local-data/runtime-probe/switch-chain-20260930/ds-l1b/frozen/final.sav": (
        "8ba606f3e198120cbca0a5dc8d1bd9989747a703e0cc1f78ebb2680820df8795"
    ),
    "local-data/runtime-probe/switch-chain-20260930/inputs/ds-native-start.sav": (
        "5d5b15c484ec3299ffaa3584667760a151d07869df2e651980e19991b374e3d1"
    ),
    "local-data/runtime-probe/switch-chain-20260930/inputs/snes-allslots-template.srm": (
        "9d41e4a92bcd9d4f1dfde2540c8e8d03b90f4895fba3cd75109977311ae5cf8f"
    ),
    # Stage 1a replays (data/story_stage1_admission_evidence.json, offline_simulation_1a).
    "local-data/runtime-probe/accessory-effect-20260930/inputs/snes-native-start.srm": (
        "cf4faee0b372a0e01f29fd5349bc0b9227d7807b2231666c1eb48e643ba4f489"
    ),
    "local-data/runtime-probe/accessory-effect-20260930/inputs/ds-native-start.sav": (
        "ce69db4af7f1d1e717f24da7dace609f9f7c1194bd3a7800297badf8a82bbd9b"
    ),
    "local-data/runtime-probe/accessory-effect-20260930/snes-n1/frozen/acquired.srm": (
        "39ee026f2391489fbbd30090b1ba23a369af488b2fd764600595c57e6115fd2f"
    ),
    "local-data/runtime-probe/accessory-effect-20260930/ds-n1/frozen/acquired.sav": (
        "a0c916f9d94fb8b1a9e6ccf9d96718f0b44d4d081371b81437aa5dc95fb4e1e6"
    ),
    "local-data/runtime-probe/campaign-denadoro-20260930/ds-agent/d09/frozen/arris-bikekey.sav": (
        "0474447b0aeecb15a2ca0c248c0cbc904703d545ed2be12bae199fbdee081d7a"
    ),
    # Stage 2a replays (data/story_stage2_admission_evidence.json, whole_slot_simulations).
    "local-data/runtime-probe/campaign-denadoro-20260930/ds-agent/d10/frozen/robo-joined.sav": (
        "496608448ba394e7d31d076a37e3d1da0542c6c4082f171ad560b831a54afb51"
    ),
    "local-data/runtime-probe/story-history-20260930/inputs/S-2300-allslots.srm": (
        "9d41e4a92bcd9d4f1dfde2540c8e8d03b90f4895fba3cd75109977311ae5cf8f"
    ),
    "local-data/runtime-probe/story-history-20260930/conversions/N8/source.srm": (
        "34a87dba84400a491013ef6a6e79af7fc214452beb0d9f16860310b5c7165762"
    ),
    # Stage 2c replays (data/story_stage2c_admission_evidence.json, whole_slot_simulations).
    "local-data/runtime-probe/campaign-denadoro-20260930/snes-agent/s15/frozen/heckran-done.srm": (
        "ec9484568ca2c75c4f6d374fb7cd51d8d3995eecd8a3ae61d014133bda75d689"
    ),
    "local-data/runtime-probe/campaign-denadoro-20260930/snes-agent/s16/frozen/zenan-pre.srm": (
        "1f8b40b2cfbe753349861212d012faa71a8e1ff532d59f8f205938aec219c9d6"
    ),
    "local-data/runtime-probe/campaign-denadoro-20260930/snes-agent/s17/frozen/zombor-done.srm": (
        "d1f03bbd2e4cfc7d3d43371dce90d6be32b3c0f630c9197e93585047616bae20"
    ),
    "local-data/runtime-probe/campaign-denadoro-20260930/ds-agent/d19/frozen/heckran-done.sav": (
        "b52abf4df1ee37b0436f1db516d5a6886b7eeae2f5844e5b8abcba988ada704a"
    ),
    "local-data/runtime-probe/campaign-denadoro-20260930/ds-agent/d20/frozen/zenan-pre.sav": (
        "cf04a1f847d9ece50c73d338ee2449a2ea9cc52698a09844a7d99a80bc7f4a2a"
    ),
    "local-data/runtime-probe/campaign-denadoro-20260930/ds-agent/d21/frozen/zombor-done.sav": (
        "543e28216277fbeca1d17c434f3c97738015982217a5faa9f4ebc28f5e67cec6"
    ),
}


def _file(reference: str) -> tuple[bytes, int]:
    """Read the whole file of ``local-data/...#slot`` and the 0-based slot (slot 1 when
    omitted), skipping when absent."""

    path, _, number = reference.partition("#")
    file = _LOCAL_DATA / Path(path).relative_to("local-data")
    if not file.exists():
        pytest.skip(f"local data absent: {path}")
    raw = file.read_bytes()
    recorded = _SAVES.get(reference)
    expected = recorded["file_sha256"] if recorded is not None else _EXTRA_FILE_SHA256[path]
    assert hashlib.sha256(raw).hexdigest() == expected, reference
    return raw, int(number or "1") - 1


def _slot(reference: str) -> tuple[StoryFormat, bytes]:
    """Read the slot of ``local-data/...#slot`` (slot 1 when omitted), skipping when absent."""

    raw, index = _file(reference)
    path = reference.partition("#")[0]
    if path.endswith(".srm"):
        return "snes-raw", snes.extract_slots(raw)[index].data
    return "ds-raw", ds.extract_slots(raw)[index].data


def _record(reference: str) -> StoryRecord:
    format_id, slot = _slot(reference)
    return extract_story_record(slot, format_id)


@pytest.mark.parametrize("reference", sorted(_SAVES))
def test_story_record_reproduces_the_census_save_facts(reference: str) -> None:
    format_id, slot = _slot(reference)
    record = extract_story_record(slot, format_id)
    recorded = _SAVES[reference]
    events_offset = 0x603 if format_id == "snes-raw" else 0x228
    raw_events = slot[events_offset : events_offset + 512]

    assert hashlib.sha256(raw_events).hexdigest() == recorded["events_sha256"]
    assert record.events[0] == int(recorded["story_counter"], 16)
    assert [
        (location.map_id, location.x, location.y, location.facing) for location in record.locations
    ] == [
        (int(item["map"], 16), item["x"], item["y"], item["facing"])
        for item in recorded["location"]
    ]
    assert record.roster == bytes.fromhex(recorded["roster"])
    assert record.joined == int(recorded["joined_mask"], 16)
    assert [item_id for item_id, _ in record.keys] == sorted(
        int(item, 16) for item in recorded["keys_ds_ids"]
    )


@pytest.mark.parametrize("reference", sorted(_SAVES))
def test_world_save_test_holds_on_every_census_world_save_and_no_field_save(
    reference: str,
) -> None:
    record = _record(reference)

    assert (not world_save_problems(record)) == (record.locations[0].map_id in WORLD_MAP_IDS)


_EQUIVALENT_PAIRS = (
    "fair_pre",
    "fair_check_first",
    "fair_silver_cap",
    "post_lucca",
    "post_organ",
    "post_rescue",
    "post_marle",
    "return_1000",
    "future_arrival",
)
# Field saves (scene bytes set) and the office pair, whose prison bytes are held.
_NOT_EQUIVALENT_PAIRS = (
    "prison_before_parcel",
    "prison_after_parcel",
    "office_l5_l6",
    "arris_pre_guardian",
)


@pytest.mark.parametrize("pair_id", _EQUIVALENT_PAIRS)
def test_headline_world_pairs_join_only_modulo_their_nominated_history(pair_id: str) -> None:
    snes_reference, ds_reference = _PAIR_SAVES[pair_id]
    pair = next(item for item in _PAIRS if item["id"] == pair_id)
    expected = {
        int(cast(dict[str, str], item)["event"], 16)
        for item in cast(list[object], pair["event_differences"])
    } - EXCLUDED_EVENTS
    source, template = _record(snes_reference), _record(ds_reference)

    for left, right in ((source, template), (template, source)):
        join = check_join(left, right, _TABLE)
        assert join["equivalent_modulo_nominated_history"], join["reasons"]
        assert {int(item["index"], 16) for item in join["history"]} == expected
        # The headline pairs differ only in nominated history (inn, fair, tally) even under
        # the stage 1a table, so the strict verdict holds only without history.
        assert {item["admission"] for item in join["history"]} <= {"nominated"}
        assert (join["verdict"] == "story_equivalent") == (not expected)


@pytest.mark.parametrize("pair_id", _NOT_EQUIVALENT_PAIRS)
def test_field_save_and_prison_pairs_do_not_join(pair_id: str) -> None:
    snes_reference, ds_reference = _PAIR_SAVES[pair_id]

    join = check_join(_record(snes_reference), _record(ds_reference), _TABLE)

    assert join["verdict"] == "not_equivalent"
    assert not join["equivalent_modulo_nominated_history"]


def _baseline(ancestor: str, origin: str) -> SidecarStory:
    ancestor_format, ancestor_slot = _slot(ancestor)
    origin_format, origin_slot = _slot(origin)
    return build_story_export(
        source_slot=origin_slot,
        source_format=origin_format,
        output_slot=ancestor_slot,
        output_format=ancestor_format,
        profile_id="census",
    )


def test_native_delta_simulation_reproduces_eleven_of_twenty_rows() -> None:
    """Section 2: apply each platform's native step to the other platform's start."""

    exact = 0
    simulation = cast(dict[str, list[dict[str, str]]], _CENSUS["delta_simulation"])
    rows = simulation["results"]
    for row in rows:
        played = 0 if row["delta_platform"] == "snes" else 1
        start, end = _PAIR_SAVES[row["from"]], _PAIR_SAVES[row["to"]]
        template_format, template_slot = _slot(start[1 - played])
        template = extract_story_record(template_slot, template_format)
        delta = compute_delta(
            _record(end[played]),
            template_slot,
            template,
            _baseline(start[played], start[1 - played]),
            _TABLE,
        )
        assert delta["fork_check"] is not None and delta["fork_check"]["passed"]
        predicted = bytearray(template.events)
        for change in delta["events"]:
            predicted[int(change["index"], 16)] = int(change["source"], 16)
        native = _record(end[1 - played]).events
        mismatches = [index for index in range(512) if predicted[index] != native[index]]
        assert len(mismatches) == len(cast(list[object], row["bytewise_mismatches_vs_native"]))
        exact += not mismatches

    assert exact == 11


_HOPS = {
    "future_arrival_snes_origin": (
        "runtime-probe/future-arrival-20260930/inputs/ds-native-start.sav",
        "runtime-probe/future-arrival-20260930/inputs/snes-allslots-template.srm",
    ),
    "future_arrival_ds_origin": (
        "runtime-probe/future-arrival-20260930/inputs/snes-allslots-template.srm",
        "runtime-probe/future-arrival-20260930/inputs/ds-native-start.sav",
    ),
    "switch_chain_leg1": (
        "runtime-probe/switch-chain-20260930/inputs/ds-native-start.sav",
        "runtime-probe/switch-chain-20260930/inputs/snes-allslots-template.srm",
    ),
}
_JOIN_WRITES = {0x051, 0x054, 0x055, 0x166, 0x168, 0x16A, 0x16C}


@pytest.mark.parametrize("hop_id", sorted(_HOPS))
def test_converter_written_hops_join_and_return_with_an_empty_delta(hop_id: str) -> None:
    """Section 8, item 7: the three existing converter-written hops."""

    followups = cast(dict[str, dict[str, list[dict[str, object]]]], _CENSUS["review_followups"])
    hops = followups["converter_written_chains"]["results"]
    hop = next(item for item in hops if item["id"] == hop_id)
    first_template, return_template = (f"local-data/{path}" for path in _HOPS[hop_id])
    origin = str(hop["origin"])
    ancestor = str(hop["ancestor_converter_output"])

    join = check_join(_record(origin), _record(first_template), _TABLE)
    assert join["equivalent_modulo_nominated_history"], join["reasons"]
    assert join["verdict"] == "not_equivalent"
    assert {int(item["index"], 16) for item in join["history"]} == _JOIN_WRITES
    assert not world_save_problems(_record(ancestor))

    baseline = _baseline(ancestor, origin)
    template_format, template_slot = _slot(return_template)
    template = extract_story_record(template_slot, template_format)
    for played in cast(list[str], hop["played"]):
        delta = compute_delta(_record(played), template_slot, template, baseline, _TABLE)
        assert delta["fork_check"] is not None and delta["fork_check"]["passed"]
        assert delta["events"] == []
        assert not {"roster", "joined", "keys"} & set(delta["fields_changed"])
        assert delta["stage_1_scope"] is not None and delta["stage_1_scope"]["within_scope"]
    # With an empty delta the predicted return is the template's own story, as returned.
    returned = _record(str(hop["actual_return"]))
    assert record_regions(returned)["events"] == record_regions(_record(origin))["events"]


def test_re_save_only_sibling_template_keeps_the_origin_settled_hash() -> None:
    root = "local-data/runtime-probe/future-arrival-20260930/inputs"
    sibling_format, sibling = _slot(f"{root}/snes-allslots-template.srm")
    origin_format, origin = _slot(f"{root}/snes-native-start.srm")

    assert sibling != origin
    assert settled_slot_sha256(sibling, sibling_format) == settled_slot_sha256(
        origin, origin_format
    )


# Stage 1a (docs/research/story-stage1-plan.md): full conversions with the story profiles.

_STORY_PROFILES: dict[StoryFormat, str] = {
    "ds-raw": "chrono_trigger.ds.story_history_experimental",
    "snes-raw": "chrono_trigger.snes.story_history_experimental",
}
_ACCESSORY = "local-data/runtime-probe/accessory-effect-20260930"
# Truce Canyon chest 28 (Power Glove): native start and acquired world saves per platform.
_CHEST_28: dict[StoryFormat, tuple[str, str]] = {
    "snes-raw": (
        f"{_ACCESSORY}/inputs/snes-native-start.srm",
        f"{_ACCESSORY}/snes-n1/frozen/acquired.srm",
    ),
    "ds-raw": (
        f"{_ACCESSORY}/inputs/ds-native-start.sav",
        f"{_ACCESSORY}/ds-n1/frozen/acquired.sav",
    ),
}
_DENADORO = "local-data/runtime-probe/campaign-denadoro-20260930"


def _all_slots(raw: bytes, slot: int) -> bytes:
    """The SNES writer needs every slot checksum-valid: copy ``slot`` into all three."""

    data = snes.extract_slots(raw)[slot].data
    filled = bytearray(raw)
    for index in range(snes.SLOT_COUNT):
        filled[index * snes.SLOT_SIZE : (index + 1) * snes.SLOT_SIZE] = data
    return snes.write_snes_checksums(bytes(filled))


def _convert(
    source: str,
    template: str,
    baseline: SidecarStory | None = None,
    *,
    dry_run: bool = False,
    profiles: dict[StoryFormat, str] = _STORY_PROFILES,
) -> tuple[ConversionPlan, bytes | None, SidecarStory | None]:
    """Run one story-profile conversion: the resolved plan, output file and export story."""

    source_raw, source_slot = _file(source)
    template_raw, template_slot = _file(template)
    if template.partition("#")[0].endswith(".srm"):
        template_raw = _all_slots(template_raw, template_slot)
    if template.partition("#")[0].endswith(".sav"):
        forward = SnesToDsDirection().execute_conversion(
            source_bytes=source_raw,
            source_slot=source_slot,
            target_bytes=template_raw,
            target_slot=template_slot,
            profile=get_target_profile(profiles["ds-raw"]),
            policy=compatible_policy(),
            output_wrapper="raw",
            input_wrapper_hint="ds-raw",
            dry_run=dry_run,
            sidecar_story=baseline,
        )
        return forward.plan, forward.output_bytes, forward.export_story
    reverse = DsToSnesDirection().execute_conversion(
        source_bytes=source_raw,
        source_slot=source_slot,
        target_bytes=template_raw,
        target_slot=template_slot,
        profile=get_write_target_profile(profiles["snes-raw"]),
        policy=compatible_policy(),
        dry_run=dry_run,
        sidecar_story=baseline,
    )
    return reverse.plan, reverse.output_bytes, reverse.export_story


def _story_writes(plan: ConversionPlan) -> list[tuple[int, object]]:
    return [
        (write.offset, write.value_preview)
        for write in plan.writes
        if write.planner == "story_history"
    ]


def _story_error(plan: ConversionPlan) -> str:
    return "; ".join(issue.message for issue in plan.issues if issue.field_group == "story_history")


@pytest.mark.parametrize("pair_id", _EQUIVALENT_PAIRS)
@pytest.mark.parametrize("played", [0, 1])
def test_stage_1a_anchor_passes_for_the_headline_world_pairs(pair_id: str, played: int) -> None:
    source, template = _PAIR_SAVES[pair_id][played], _PAIR_SAVES[pair_id][1 - played]

    plan, _, _ = _convert(source, template, dry_run=True)

    assert not _story_error(plan)
    assert _story_writes(plan) == []
    assert NO_SIDECAR_WARNING in plan.warnings


@pytest.mark.parametrize("origin_format", ["snes-raw", "ds-raw"])
def test_stage_1a_chest_28_delta_reproduces_the_native_counterpart(
    origin_format: StoryFormat,
) -> None:
    """Anchor the origin start onto the other start, play chest 28 there, return by delta."""

    other: StoryFormat = "ds-raw" if origin_format == "snes-raw" else "snes-raw"
    origin_start, origin_acquired = _CHEST_28[origin_format]
    other_start, other_acquired = _CHEST_28[other]

    anchor, _, export = _convert(origin_start, other_start)
    assert _story_writes(anchor) == [] and NO_SIDECAR_WARNING in anchor.warnings
    assert export is not None and export.profile_id == _STORY_PROFILES[other]
    plan, output, _ = _convert(other_acquired, origin_start, export)

    events = 0x603 if origin_format == "snes-raw" else 0x228
    assert _story_writes(plan) == [(events + 0x004, 0x10)]
    assert output is not None
    slots = snes.extract_slots(output) if origin_format == "snes-raw" else ds.extract_slots(output)
    returned = extract_story_record(slots[0].data, origin_format)
    assert returned.events == _record(origin_acquired).events


def _bag(slot: bytes, format_id: StoryFormat) -> dict[int, int]:
    """Ordinary counts by common (SNES) item ID."""

    return {
        item["item_id"]: item["count"] for item in inspect_inventory(slot, format_id)["ordinary"]
    }


def _add_item(slot: bytearray, format_id: StoryFormat, item_id: int, gained: int) -> None:
    """Add ``gained`` of an ordinary item (common SNES ID) to a decoded slot, as a pickup."""

    held = {
        item["item_id"]: item["index"]
        for item in inspect_inventory(bytes(slot), format_id)["ordinary"]
    }
    if format_id == "snes-raw":
        index = held.get(
            item_id, next(i for i in range(256) if not slot[i] and not slot[0x100 + i])
        )
        slot[index], slot[0x100 + index] = item_id, slot[0x100 + index] + gained
        return
    shared = snes_to_ds_item(item_id)
    assert shared is not None
    base = next(base for category, base, _ in INVENTORY_LAYOUT if category == shared.category)
    index = held.get(
        item_id, next(i for i in range(64) if not any(slot[base + i * 4 : base + i * 4 + 3]))
    )
    offset = base + index * 4
    slot[offset : offset + 2] = shared.ds_id.to_bytes(2, "little")
    slot[offset + 2] += gained


def _gains(format_id: StoryFormat, start: str, acquired: str) -> dict[int, int]:
    """Ordinary items the native start -> acquired play added."""

    _, start_slot = _slot(start)
    _, acquired_slot = _slot(acquired)
    before, after = _bag(start_slot, format_id), _bag(acquired_slot, format_id)
    return {
        item_id: count - before.get(item_id, 0)
        for item_id, count in after.items()
        if count > before.get(item_id, 0)
    }


def _played_on(output: bytes, format_id: StoryFormat, gains: dict[int, int]) -> bytes:
    """Replay the native chest-28 pickup onto a converted output: set the chest bit and add
    the items the native play added, then refresh the checksum."""

    if format_id == "snes-raw":
        slot = bytearray(snes.extract_slots(output)[0].data)
        base = 0
    else:
        slot = bytearray(ds.extract_slots(output)[0].data)
        base = ds.SLOT_BASE
    slot[(0x603 if format_id == "snes-raw" else 0x228) + 0x004] |= 0x10
    for item_id, gained in gains.items():
        _add_item(slot, format_id, item_id, gained)
    raw = bytearray(output)
    raw[base : base + len(slot)] = slot
    if format_id == "snes-raw":
        return snes.write_snes_checksums(bytes(raw))
    return ds.write_ds_slot_checksum(bytes(raw), 0)


@pytest.mark.parametrize("origin_format", ["snes-raw", "ds-raw"])
def test_stage_1a_chest_28_return_from_a_save_descended_from_the_anchor_output(
    origin_format: StoryFormat,
) -> None:
    """The native pickup replayed onto the anchor's own output returns with the chest open,
    as in the origin platform's native acquired save, and the source bag counted once."""

    other: StoryFormat = "ds-raw" if origin_format == "snes-raw" else "snes-raw"
    origin_start, origin_acquired = _CHEST_28[origin_format]
    other_start, other_acquired = _CHEST_28[other]
    _, output, export = _convert(origin_start, other_start)
    assert output is not None and export is not None
    gains = _gains(other, other_start, other_acquired)
    assert gains.get(0x97) == 1  # the Power Glove from chest 28
    played = _played_on(output, other, gains)
    origin_raw, _ = _file(origin_start)
    template = _all_slots(origin_raw, 0) if origin_format == "snes-raw" else origin_raw
    if origin_format == "snes-raw":
        execution = DsToSnesDirection().execute_conversion(
            source_bytes=played,
            source_slot=0,
            target_bytes=template,
            target_slot=0,
            profile=get_write_target_profile(_STORY_PROFILES["snes-raw"]),
            policy=compatible_policy(),
            sidecar_story=export,
        )
        plan, returned = execution.plan, execution.output_bytes
    else:
        forward = SnesToDsDirection().execute_conversion(
            source_bytes=played,
            source_slot=0,
            target_bytes=template,
            target_slot=0,
            profile=get_target_profile(_STORY_PROFILES["ds-raw"]),
            policy=compatible_policy(),
            output_wrapper="raw",
            input_wrapper_hint="ds-raw",
            sidecar_story=export,
        )
        plan, returned = forward.plan, forward.output_bytes

    events = 0x603 if origin_format == "snes-raw" else 0x228
    assert _story_writes(plan) == [(events + 0x004, 0x10)]
    assert returned is not None
    slots = (
        snes.extract_slots(returned) if origin_format == "snes-raw" else ds.extract_slots(returned)
    )
    _, start_slot = _slot(origin_start)
    expected = _bag(start_slot, origin_format)
    for item_id, gained in gains.items():
        expected[item_id] = expected.get(item_id, 0) + gained
    returned_slot = slots[0].data
    assert extract_story_record(returned_slot, origin_format).events == (
        _record(origin_acquired).events
    )
    assert _bag(returned_slot, origin_format) == expected


@pytest.mark.parametrize(
    ("source", "template", "expected"),
    [
        (
            f"{_DENADORO}/ds-agent/d09/frozen/arris-bikekey.sav",
            f"{_DENADORO}/snes-agent/s03/frozen/future-arrival.srm#1",
            (
                "Story history requires loss-free player transfer",
                "outside stage 1a: counter, keys, story events 0x000, 0x0A4, 0x0EC",
            ),
        ),
        (
            f"{_DENADORO}/ds-agent/d06/frozen/arris-pre-guardian.sav#1",
            f"{_DENADORO}/snes-agent/s03/frozen/future-arrival.srm#1",
            ("source fails the world-save test", "0x1CF&80 is a scene byte"),
        ),
        (
            f"{_DENADORO}/ds-agent/d05/frozen/escape-2300.sav#1",
            f"{_DENADORO}/snes-agent/s04/frozen/arris-pre-guardian.srm#1",
            ("template differs from the recorded origin (fork)",),
        ),
    ],
)
def test_stage_1a_rejects_story_crossings_field_saves_and_forked_templates(
    source: str, template: str, expected: tuple[str, ...]
) -> None:
    """Returns to the SNES 2300 A.D. arrival (s03) whose ancestor is the DS arrival (d05)."""

    baseline = replace(
        _baseline(
            f"{_DENADORO}/ds-agent/d05/frozen/escape-2300.sav#1",
            f"{_DENADORO}/snes-agent/s03/frozen/future-arrival.srm#1",
        ),
        profile_id=_STORY_PROFILES["ds-raw"],
    )

    plan, _, _ = _convert(source, template, baseline, dry_run=True)

    for reason in expected:
        assert reason in _story_error(plan)
    assert _story_writes(plan) == []


# Stage 2a (docs/research/story-stage2-plan.md): the Bike Key crossing, both directions.

_CROSSING_PROFILES: dict[StoryFormat, str] = {
    "ds-raw": "chrono_trigger.ds.story_crossing_experimental",
    "snes-raw": "chrono_trigger.snes.story_crossing_experimental",
}
_STAGE_2 = cast(
    dict[str, dict[str, list[dict[str, object]]]],
    json.loads((_REPO / "data/story_stage2_admission_evidence.json").read_text(encoding="utf-8")),
)
_SIMULATIONS = {str(case["case"]): case for case in _STAGE_2["whole_slot_simulations"]["cases"]}
_S2300_ALL = "local-data/runtime-probe/story-history-20260930/inputs/S-2300-allslots.srm#1"
_S03 = f"{_DENADORO}/snes-agent/s03/frozen/future-arrival.srm#1"
_D05 = f"{_DENADORO}/ds-agent/d05/frozen/escape-2300.sav#1"
# Anchor (origin -> other start), played source, return template and native counterpart.
_CROSSINGS = {
    "2a-ds-to-snes-33-37": (
        _S03,
        _D05,
        f"{_DENADORO}/ds-agent/d09/frozen/arris-bikekey.sav",
        _S2300_ALL,
        f"{_DENADORO}/snes-agent/s05/frozen/arris-bikekey.srm#1",
    ),
    "2a-snes-to-ds-33-34": (
        _D05,
        _S2300_ALL,
        "local-data/runtime-probe/story-history-20260930/conversions/N8/source.srm",
        _D05,
        f"{_DENADORO}/ds-agent/d06/frozen/arris-pre-guardian.sav#1",
    ),
}


def _crossing_writes(plan: ConversionPlan) -> set[int]:
    return {
        offset
        for write in plan.writes
        if write.planner in ("story_history", "story_crossing")
        for offset in range(write.offset, write.offset + write.length)
    }


@pytest.mark.parametrize("case_id", sorted(_CROSSINGS))
def test_stage_2a_crossing_reproduces_the_whole_slot_simulation(case_id: str) -> None:
    """Anchor, then return the native play: writes and every slot difference from the native
    counterpart match the plan's simulation, region by region."""

    origin, other_start, played, template, native = _CROSSINGS[case_id]
    case = _SIMULATIONS[case_id]
    _, _, export = _convert(origin, other_start, profiles=_CROSSING_PROFILES)
    assert export is not None

    plan, output, _ = _convert(played, template, export, profiles=_CROSSING_PROFILES)

    assert not _story_error(plan)  # N8 (0x34) also passes the window
    assert not plan.losses
    assert _crossing_writes(plan) == {
        int(str(item["offset"]), 16) + step
        for item in cast(list[dict[str, object]], case["crossing_writes"])
        for step in range(cast(int, item["len"]))
    }
    assert output is not None
    native_format, native_slot = _slot(native)
    slots = snes.extract_slots(output) if native_format == "snes-raw" else ds.extract_slots(output)
    returned = slots[0].data
    differing = [i for i, (a, b) in enumerate(zip(returned, native_slot, strict=True)) if a != b]
    rows = [
        (int(str(row["first"]), 16), int(str(row["last"]), 16), cast(int, row["bytes"]))
        for row in cast(list[dict[str, object]], case["differences_vs_native"])
    ]
    assert len(differing) == sum(count for _, _, count in rows)
    for first, last, count in rows:
        assert sum(first <= offset <= last for offset in differing) == count


def test_the_bike_key_and_robos_join_in_one_return_reject() -> None:
    """d05 -> d10 crosses the Bike Key and Robo's join in one hop (W12)."""

    _, _, export = _convert(_S03, _D05, profiles=_CROSSING_PROFILES)
    assert export is not None

    plan, _, _ = _convert(
        f"{_DENADORO}/ds-agent/d10/frozen/robo-joined.sav",
        _S2300_ALL,
        export,
        dry_run=True,
        profiles=_CROSSING_PROFILES,
    )

    error = _story_error(plan)
    assert f"not supported in the 3b window: {BIKE_KEY_AND_JOIN_BAN}" in error
    assert "not supported in the 3b window: roster, joined mask" in error
    assert _story_writes(plan) == []


# Stage 2c (docs/research/story-stage2c-plan.md): Heckran to Zombor across the era change.

_STAGE_2C = cast(
    dict[str, dict[str, list[dict[str, object]]]],
    json.loads((_REPO / "data/story_stage2c_admission_evidence.json").read_text(encoding="utf-8")),
)
_SIMULATIONS_2C = {str(case["case"]): case for case in _STAGE_2C["whole_slot_simulations"]["cases"]}
# The six native window saves (slot 1); "S15all"/"S16all" templates are their all-slot copies.
_SAVES_2C = {
    "s15": f"{_DENADORO}/snes-agent/s15/frozen/heckran-done.srm#1",
    "s16": f"{_DENADORO}/snes-agent/s16/frozen/zenan-pre.srm#1",
    "s17": f"{_DENADORO}/snes-agent/s17/frozen/zombor-done.srm#1",
    "d19": f"{_DENADORO}/ds-agent/d19/frozen/heckran-done.sav#1",
    "d20": f"{_DENADORO}/ds-agent/d20/frozen/zenan-pre.sav#1",
    "d21": f"{_DENADORO}/ds-agent/d21/frozen/zombor-done.sav#1",
}
_SOURCE_INVENTORY_PROFILES: dict[StoryFormat, str] = {
    "ds-raw": "chrono_trigger.ds.source_inventory",
    "snes-raw": "chrono_trigger.snes.source_inventory",
}


def _save_2c(name: str) -> str:
    return _SAVES_2C[name.lower().removesuffix("all")]


@pytest.mark.parametrize("name", sorted(_SAVES_2C))
def test_native_2c_window_saves_pass_the_window_guards(name: str) -> None:
    """W2, W3, W10, W11, W13 and the world-save test hold on every native 2c window save,
    now in the 3b window."""

    format_id, slot = _slot(_SAVES_2C[name])
    record = extract_story_record(slot, format_id)

    assert window_of(record) is WINDOW_3B
    assert hop_failures((("source", record, slot),)) == []
    assert world_save_problems(record) == ()


def _proposed_events(
    ancestor: StoryRecord, source: StoryRecord, template: StoryRecord, window: Window = WINDOW_3B
) -> list[PatchWrite]:
    """The simulation's event writes, built here rather than by the planner: the story masks
    of the hop's band of ``c = ancestor ^ source``, merged as ``(template & ~c) | (source & c)``;
    unadmitted route changes are not written."""

    base = EVENTS_OFFSET[template.format_id]
    masks = window.story_masks.of_hop(ancestor.events[0x000], source.events[0x000])
    return [
        PatchWrite(
            "slot",
            f"canonical.progress.story_state.events[0x{index:03X}]",
            base + index,
            1,
            "u8",
            "story_history",
            (template.events[index] & ~bits) | (source.events[index] & bits),
        )
        for index in differing_events(ancestor, source)
        if (bits := (ancestor.events[index] ^ source.events[index]) & masks.get(index, 0))
    ]


def _narrowest_counts(differing: list[int], rows: list[tuple[str, int, int]]) -> dict[str, int]:
    """Count each differing offset once, under the narrowest evidence row whose range holds it
    (the rows name byte classes; the "unclassified" row's range spans other rows)."""

    counts = dict.fromkeys((name for name, _, _ in rows), 0)
    for offset in differing:
        holding = [row for row in rows if row[1] <= offset <= row[2]]
        assert holding, f"0x{offset:X} lies in no simulation row"
        counts[min(holding, key=lambda row: row[2] - row[1])[0]] += 1
    return counts


@pytest.mark.parametrize("case_id", sorted(_SIMULATIONS_2C))
def test_stage_2c_write_set_leaves_the_simulated_differences(case_id: str) -> None:
    """The plan's six simulations, as a write-set check rather than a run of the planner
    (the native legs fail its guards): a source_inventory conversion plus the proposed 2c
    writes (the window's event masks, ``crossing_plan``'s tuples and DS copies, no key) has
    the recorded write offsets and leaves exactly the recorded differences from the native
    counterpart, region by region."""

    case = _SIMULATIONS_2C[case_id]
    source, template, ancestor, native = (
        _save_2c(str(case[key])) for key in ("source", "template", "ancestor", "native_counterpart")
    )
    plan, _, _ = _convert(source, template, dry_run=True, profiles=_SOURCE_INVENTORY_PROFILES)
    template_format, template_slot = _slot(template)
    records = (
        _record(ancestor),
        _record(source),
        extract_story_record(template_slot, template_format),
    )
    events = _proposed_events(*records)
    planned = crossing_plan(
        replace(plan, writes=(*plan.writes, *events)), records[1], records[2], None, template_slot
    )

    assert _crossing_writes(planned) == {
        int(str(item["offset"]), 16) + step
        for item in cast(list[dict[str, object]], case["crossing_writes"])
        for step in range(cast(int, item["len"]))
    }
    raw, index = _file(template)
    if template_format == "snes-raw":
        output = snes.extract_slots(SnesSlotWriter().apply_plan(_all_slots(raw, index), planned))
    else:
        output = ds.extract_slots(DsSlotWriter().apply_plan(raw, planned))
    _, native_slot = _slot(native)
    differing = [
        offset
        for offset, (a, b) in enumerate(zip(output[index].data, native_slot, strict=True))
        if a != b
    ]
    rows = [
        (str(row["region"]), int(str(row["first"]), 16), int(str(row["last"]), 16))
        for row in cast(list[dict[str, object]], case["differences_vs_native"])
    ]
    assert _narrowest_counts(differing, rows) == {
        str(row["region"]): cast(int, row["bytes"])
        for row in cast(list[dict[str, object]], case["differences_vs_native"])
    }


# Native returns (test 12): each 51 -> 57 or 51 -> 5A leg carries a route ban, so the real
# converter rejects it; the native pairs do not anchor (A1).
_NATIVE_RETURNS_2C = {
    # source, ancestor (the source platform's 0x51 save), origin and the expected route reason
    "snes-51-57": ("s16", "s15", "d19", "not supported in the 3b window: an inn rest (0x166)"),
    "snes-51-5A": ("s17", "s15", "d19", "not supported in the 3b window: an inn rest (0x166)"),
    "ds-51-57": ("d20", "d19", "s15", "not supported in the 3b window: chest 31 (0x004&80)"),
    "ds-51-5A": ("d21", "d19", "s15", "not supported in the 3b window: chest 31 (0x004&80)"),
}


@pytest.mark.parametrize("case_id", sorted(_NATIVE_RETURNS_2C))
def test_native_2c_returns_reject_with_their_route_ban(case_id: str) -> None:
    *names, expected = _NATIVE_RETURNS_2C[case_id]
    source, ancestor, origin = (_SAVES_2C[name] for name in names)
    origin_format = "ds-raw" if origin.endswith(".sav#1") else "snes-raw"
    baseline = replace(_baseline(ancestor, origin), profile_id=_CROSSING_PROFILES[origin_format])

    plan, _, _ = _convert(source, origin, baseline, dry_run=True, profiles=_CROSSING_PROFILES)

    assert expected in _story_error(plan)
    assert _story_writes(plan) == []


@pytest.mark.parametrize(("source", "template"), [("s15", "d19"), ("d19", "s15")])
def test_native_2c_heckran_saves_do_not_anchor(source: str, template: str) -> None:
    plan, _, _ = _convert(
        _SAVES_2C[source], _SAVES_2C[template], dry_run=True, profiles=_CROSSING_PROFILES
    )

    error = _story_error(plan)
    assert "not a first-hop pair: primary differs" in error
    assert all(index in error for index in ("0x058", "0x0A4"))


# Stage 2b (docs/research/story-stage2b-plan.md): Robo's join, against the native joins and
# gate step 0's recorded rosters (data/story_stage2b_native_rosters.json).

_STEP_0 = cast(
    dict[str, dict[str, dict[str, str]]],
    json.loads((_REPO / "data/story_stage2b_native_rosters.json").read_text(encoding="utf-8")),
)
_ROSTER_SAVES = _STEP_0["saves"]
_EXTRA_FILE_SHA256.update({save["path"]: save["sha256"] for save in _ROSTER_SAVES.values()})
_GATE_2A = "local-data/runtime-probe/story-crossing-20260930"
_STEP_0_DIR = "local-data/runtime-probe/story-stage2b-step0-20261001"
_C2_ORIGIN = f"{_GATE_2A}/ds-C2a/frozen/immediate.sav"
_EXTRA_FILE_SHA256[_C2_ORIGIN] = "dfee3897b61f81e8e38e19ca8e4bad453b5877a617e18c409c8094ab40651382"
_C2_SIDECAR = (
    f"{_GATE_2A}/conversions/C2/C2-return.srm.saveconv.sidecar.json",
    "39903fe0d9dbc5f22269a23eaa53e30bd53c6939520999732f801fc02dc5ec82",
)
_N2_PRE = f"{_STEP_0_DIR}/snes-02/frozen/N2-pre.srm"
_N2_SOURCE = f"{_GATE_2A}/snes-N2a/frozen/N2-source.srm"
_SNES_L = f"{_STEP_0_DIR}/snes-03/frozen/SNES-L.srm"
_D37 = f"{_STEP_0_DIR}/inputs/D37.sav"
_DS_LAB32 = f"{_STEP_0_DIR}/ds-02/frozen/ds-lab32.sav"
_DS_M = f"{_STEP_0_DIR}/ds-03/frozen/DS-M.sav"
_D09 = f"{_DENADORO}/ds-agent/d09/frozen/arris-bikekey.sav"
_D10 = f"{_DENADORO}/ds-agent/d10/frozen/robo-joined.sav"
_MARLE_STAYS = bytes.fromhex("00 03 02 82 01 80 80 80 80")
_LUCCA_STAYS = bytes.fromhex("00 03 01 02 81 80 80 80 80")


def _sidecar_story(path: str, sha256: str) -> SidecarStory:
    file = _LOCAL_DATA / Path(path).relative_to("local-data")
    if not file.exists():
        pytest.skip(f"local data absent: {path}")
    raw = file.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == sha256, path
    story = parse_sidecar_document(json.loads(raw)).story
    assert isinstance(story, SidecarStory)
    return story


@pytest.mark.parametrize("name", sorted(_ROSTER_SAVES))
def test_every_recorded_native_roster_passes_the_2b_window_guards(name: str) -> None:
    """J1-J3 (and W2, W3, W10, W11) hold on every save gate step 0 recorded, its swap and
    swap-back saves included: the layout table admits every native reserve order."""

    recorded = _ROSTER_SAVES[name]
    format_id, slot = _slot(recorded["path"])
    record = extract_story_record(slot, format_id)

    assert record.roster.hex(" ").upper() == recorded["roster"]
    assert f"{record.joined:02X}" == recorded["joined"]
    assert window_of(record) is WINDOW_3B
    assert hop_failures((("source", record, slot),)) == []


def _crossing_offsets(plan: ConversionPlan) -> dict[int, object]:
    return {
        write.offset: write.value_preview
        for write in plan.writes
        if write.planner in ("story_history", "story_crossing")
    }


@pytest.mark.parametrize(
    ("source", "roster", "choice"),
    [(_N2_SOURCE, _MARLE_STAYS, 0x05), (_SNES_L, _LUCCA_STAYS, 0x06)],
    ids=["N2-marle", "SNES-L-lucca"],
)
def test_p0_replays_the_played_snes_join_onto_the_c2_origin(
    source: str, roster: bytes, choice: int
) -> None:
    """P0: the 2a gate's played SNES join (N2, Marle staying) and step 0's Lucca-staying
    replay of it, each returned onto the C2 origin with the C2 sidecar, write exactly the
    declared set and strip exactly the membership loss."""

    baseline = _sidecar_story(*_C2_SIDECAR)

    plan, output, _ = _convert(source, _C2_ORIGIN, baseline, profiles=_CROSSING_PROFILES)

    assert not _story_error(plan)
    assert plan.losses == ()
    written = _crossing_offsets(plan)
    events = {0x000: 0x3C, 0x148: 0x0F, 0x150: choice, 0x154: 0x09}
    assert {index for index in range(512) if 0x228 + index in written} == set(events)
    assert all(written[0x228 + index] == value for index, value in events.items())
    assert [written[0xD38 + index] for index in range(9)] == list(roster)
    assert (written[0xD41], written[0xD5A], written[0x20AE]) == (0xF8, 0x1F, 0x1F)
    assert (written[0x2052], written[0x2054]) == (912, 408)
    registry = [w.value_preview for w in plan.writes if w.offset == ds.TECH_REGISTRY_OFFSET + 3]
    assert registry == [0x03]
    assert output is not None
    returned = extract_story_record(ds.extract_slots(output)[0].data, "ds-raw")
    assert (returned.roster, returned.joined, returned.events[0x000]) == (roster, 0xF8, 0x3C)


def test_n2a_the_native_joins_with_different_choices_do_not_anchor() -> None:
    """N2a: s06 (SNES, Marle stayed) onto d10 (DS, Lucca stayed)."""

    plan, _, _ = _convert(
        f"{_DENADORO}/snes-agent/s06/frozen/robo-joined.srm#1",
        _D10,
        dry_run=True,
        profiles=_CROSSING_PROFILES,
    )

    error = _story_error(plan)
    assert "not a first-hop pair: roster differs; primary differs" in error
    assert "0x150" in error
    assert _story_writes(plan) == []


# Robo's character block (SNES 0x50 bytes from 0x2F0, DS 0x60 bytes from 0x57C).
_ROBO_BLOCK: dict[StoryFormat, range] = {
    "snes-raw": range(0x200 + 3 * 0x50, 0x200 + 4 * 0x50),
    "ds-raw": range(0x45C + 3 * 0x60, 0x45C + 4 * 0x60),
}


@pytest.mark.parametrize(
    ("before", "after"),
    [
        (
            f"{_DENADORO}/snes-agent/s05/frozen/arris-bikekey.srm#1",
            f"{_DENADORO}/snes-agent/s06/frozen/robo-joined.srm#1",
        ),
        (_N2_PRE, _SNES_L),
        (_D09, _D10),
        (_DS_LAB32, _DS_M),
    ],
)
def test_robos_record_is_unchanged_by_the_native_join(before: str, after: str) -> None:
    """Section 6: the join writes nothing in Robo's block on either platform, so the guarded
    character writes carry his whole record."""

    format_id, pre = _slot(before)
    _, post = _slot(after)

    assert all(pre[offset] == post[offset] for offset in _ROBO_BLOCK[format_id])


# The SNES slot ranges the native join leaves alone (data/story_stage2b_admission_evidence.json,
# snes_join_diff): no SNES join bytes outside the roster and the joined mask.
_SNES_UNCHANGED_BY_JOIN = (
    range(0x45C, 0x580),
    range(0x589, 0x59C),
    range(0x59D, 0x5AD),
    range(0x5EA, 0x5F3),
    range(0x602, 0x603),
    range(0x803, 0xA00),
)


def test_the_snes_join_diff_finds_no_join_bytes() -> None:
    """N2-pre -> SNES-L, one lineage across the native join with Lucca staying."""

    _, pre = _slot(_N2_PRE)
    _, post = _slot(_SNES_L)

    changed = {offset for offset, (a, b) in enumerate(zip(pre, post, strict=True)) if a != b}
    assert changed & {0x581, 0x583, 0x584, 0x5AF}
    assert not any(offset in span for span in _SNES_UNCHANGED_BY_JOIN for offset in changed)


# Whole-slot simulated joins: the native pre-join save as template, the source's join from
# the other platform, compared with the template's own native join. (s05, the SNES save
# before s06, is a field save, so the SNES Marle case uses N2-pre -> N2-source.)
_JOIN_SIMULATIONS = {
    # case: source, ancestor (the source's 0x37 save), template, native counterpart
    "snes-to-ds-marle": (_N2_SOURCE, _N2_PRE, _DS_LAB32, _DS_M),
    "snes-to-ds-lucca": (_SNES_L, _N2_PRE, _D09, _D10),
    "ds-to-snes-marle": (_DS_M, _D37, _N2_PRE, _N2_SOURCE),
    "ds-to-snes-lucca": (_D10, _D09, _N2_PRE, _SNES_L),
}
# Slot ranges whose differences come from each lineage's own play (player state, transferred
# by the ordinary planners or recomputed by the game) rather than from the join.
_PLAYER_STATE: dict[StoryFormat, tuple[range, ...]] = {
    "snes-raw": (
        range(0x000, 0x45C),  # inventory, characters, techs
        range(0x59C, 0x59D),  # save count
        range(0x5AD, 0x5AE),  # RNG
        range(0x5B0, 0x5EA),  # names, gold, time
    ),
    "ds-raw": (
        range(0x000, 0x004),  # checksum
        range(0x45C, 0xC94),  # characters, inventory, techs
        range(0xC98, 0xD18),  # names
        range(0xD44, 0xD50),  # gold, save count, timer
        range(0xD57, 0xD58),  # RNG
        range(0x21E8, 0x21EC),  # timer mirror
    ),
}
# DS-only state the plan leaves with the template (risk 2), by documented region
# (docs/research/ds-only-state.md): saved locals, the music request 0xD58, the name-entry
# scratch 0xD6F, the area registry 0x209C..0x20AB, the movie scalar 0x20AC, the music
# history 0x20B2..0x20BA and the registry bytes of other members.
_DS_TEMPLATE_OWNED = (
    range(0x028, 0x228),
    range(0xD58, 0xD59),
    range(0xD6F, 0xD70),
    range(0x209C, 0x20AD),
    range(0x20B2, 0x20BE),
    range(0x20BF, 0x20CA),
)
# Known, unexplained differences, also left with the template: bytes the native play from
# the template to its join changed. Minimap record 110 (0x12B7..0x12B9) changes across both
# native DS joins (ds-lab32 -> DS-M, d09 -> d10); records 107-109 change with d09 -> d10's
# Lab 32 play; 0x458/0x459 sit in the undecoded block before the character records. Which
# maps the records bind is unverified.
_DS_UNEXPLAINED: dict[str, frozenset[int]] = {
    "snes-to-ds-marle": frozenset((0x459, 0x12B7, 0x12B8, 0x12B9)),
    "snes-to-ds-lucca": frozenset(
        (
            0x458,
            *range(0x1292, 0x1296),
            *range(0x129C, 0x12A4),
            0x12AA,
            0x12AB,
            0x12B7,
            0x12B8,
            0x12B9,
        )
    ),
}


def _simulated_join(source: str, ancestor: str, template: str) -> tuple[bytes, StoryRecord]:
    """The join's write set, built rather than planned (the native legs are not one hop's
    lineage): a source_inventory conversion plus the 2b event masks, ``crossing_plan`` and
    ``join_plan``, written onto the template slot."""

    plan, _, _ = _convert(source, template, dry_run=True, profiles=_SOURCE_INVENTORY_PROFILES)
    template_format, template_slot = _slot(template)
    records = (
        _record(ancestor),
        _record(source),
        extract_story_record(template_slot, template_format),
    )
    events = _proposed_events(*records, window=WINDOW_3B)
    planned = crossing_plan(
        replace(plan, writes=(*plan.writes, *events)), records[1], records[2], None, template_slot
    )
    raw, index = _file(template)
    if template_format == "snes-raw":
        raw = _all_slots(raw, index)
        target = snes.SnesSaveAdapter().extract_ir(snes.SnesSaveAdapter().parse(raw), index)
        planned = join_plan(planned, records[1], records[2], template_slot, target)
        return snes.extract_slots(SnesSlotWriter().apply_plan(raw, planned))[index].data, records[1]
    target = ds.DsSaveAdapter().extract_ir(ds.DsSaveAdapter().parse(raw), index)
    planned = join_plan(planned, records[1], records[2], template_slot, target)
    assert planned.losses == ()
    return ds.extract_slots(DsSlotWriter().apply_plan(raw, planned))[index].data, records[1]


@pytest.mark.parametrize("case_id", sorted(_JOIN_SIMULATIONS))
def test_a_simulated_join_matches_the_native_join_in_every_join_byte(case_id: str) -> None:
    """Whole slot: the simulated output equals the template's native join in the roster, the
    joined mask, the counter, 0x148, the choice, 0x154 and, on DS, 0xD5A, 0x20AE and Robo's
    registry byte; every other difference is player state, the source's own play (event
    bits and location) or DS-only state the plan leaves with the template."""

    source, ancestor, template, native = _JOIN_SIMULATIONS[case_id]
    output, played = _simulated_join(source, ancestor, template)
    format_id, counterpart = _slot(native)
    native_record = extract_story_record(counterpart, format_id)
    events = EVENTS_OFFSET[format_id]

    join_bytes = [
        *(range(0x580, 0x589) if format_id == "snes-raw" else range(0xD38, 0xD41)),
        0x5AF if format_id == "snes-raw" else 0xD41,
        *(events + index for index in (0x000, 0x148, 0x154)),
        *((0xD5A, 0x20AE, ds.TECH_REGISTRY_OFFSET + 3) if format_id == "ds-raw" else ()),
    ]
    assert [output[offset] for offset in join_bytes] == [counterpart[o] for o in join_bytes]
    assert output[events + 0x150] & 0x03 == counterpart[events + 0x150] & 0x03
    own_play = {
        events + index
        for index in range(512)
        if played.events[index] != native_record.events[index] or index in EXCLUDED_EVENTS
    }
    location = range(0x5F3, 0x603) if format_id == "snes-raw" else range(0x428, 0x43A)
    allowed = (
        *_PLAYER_STATE[format_id],
        *(_DS_TEMPLATE_OWNED if format_id == "ds-raw" else ()),
        *((location,) if played.locations != native_record.locations else ()),
    )
    unexplained = [
        f"0x{offset:X}"
        for offset, (a, b) in enumerate(zip(output, counterpart, strict=True))
        if a != b
        and offset not in own_play
        and offset not in _DS_UNEXPLAINED.get(case_id, frozenset())
        and not any(offset in span for span in allowed)
    ]
    assert unexplained == []
