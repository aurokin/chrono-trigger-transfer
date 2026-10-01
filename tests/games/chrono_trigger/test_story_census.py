"""Offline story-transport checks against the census saves (design sections 2 and 8).

The saves live under ignored ``local-data/`` (or ``$SAVECONV_LOCAL_DATA``); a test
skips when a file it needs is absent and fails when a present file's hash drifts
from the census.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import TypedDict, cast

import pytest

from saveconv.core.sidecars.document import SidecarStory
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.story_admission import load_admission_table
from saveconv.games.chrono_trigger.story_report import (
    build_story_export,
    check_join,
    compute_delta,
)
from saveconv.games.chrono_trigger.story_state import (
    EXCLUDED_EVENTS,
    WORLD_MAP_IDS,
    StoryFormat,
    StoryRecord,
    extract_story_record,
    record_regions,
    settled_slot_sha256,
    world_save_problems,
)

_LOCAL_DATA = Path(os.environ.get("SAVECONV_LOCAL_DATA", "local-data"))
_CENSUS = cast(
    dict[str, object],
    json.loads(Path("data/story_transport_census.json").read_text(encoding="utf-8")),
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


def _slot(reference: str) -> tuple[StoryFormat, bytes]:
    """Read ``local-data/...#slot`` (slot 1 when omitted), skipping when absent."""

    path, _, number = reference.partition("#")
    file = _LOCAL_DATA / Path(path).relative_to("local-data")
    if not file.exists():
        pytest.skip(f"local data absent: {path}")
    raw = file.read_bytes()
    recorded = _SAVES.get(reference)
    if recorded is not None:
        assert hashlib.sha256(raw).hexdigest() == recorded["file_sha256"], reference
    index = int(number or "1") - 1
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
def test_headline_world_pairs_join_modulo_their_census_history(pair_id: str) -> None:
    snes_reference, ds_reference = _PAIR_SAVES[pair_id]
    pair = next(item for item in _PAIRS if item["id"] == pair_id)
    expected = {
        int(cast(dict[str, str], item)["event"], 16)
        for item in cast(list[object], pair["event_differences"])
    } - EXCLUDED_EVENTS
    source, template = _record(snes_reference), _record(ds_reference)

    for left, right in ((source, template), (template, source)):
        join = check_join(left, right, _TABLE)
        assert join["verdict"] == "story_equivalent", join["reasons"]
        assert {int(item["index"], 16) for item in join["history"]} == expected
        assert {item["admission"] for item in join["history"]} <= {"nominated"}


@pytest.mark.parametrize("pair_id", _NOT_EQUIVALENT_PAIRS)
def test_field_save_and_prison_pairs_do_not_join(pair_id: str) -> None:
    snes_reference, ds_reference = _PAIR_SAVES[pair_id]

    join = check_join(_record(snes_reference), _record(ds_reference), _TABLE)

    assert join["verdict"] == "not_equivalent"


def _baseline(ancestor: str, origin: str) -> SidecarStory:
    ancestor_format, ancestor_slot = _slot(ancestor)
    origin_format, origin_slot = _slot(origin)
    return build_story_export(
        source_slot=origin_slot,
        source_format=origin_format,
        output_slot=ancestor_slot,
        output_format=ancestor_format,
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
    assert join["verdict"] == "story_equivalent", join["reasons"]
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
