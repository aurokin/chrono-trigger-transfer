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


# Native saves on either side of Robo's join (docs/research/story-stage2b-plan.md) and gate
# step 0's recorded rosters (data/story_stage2b_native_rosters.json), which hash them.
_STEP_0 = cast(
    dict[str, dict[str, dict[str, str]]],
    json.loads((_REPO / "data/story_stage2b_native_rosters.json").read_text(encoding="utf-8")),
)
_EXTRA_FILE_SHA256.update({save["path"]: save["sha256"] for save in _STEP_0["saves"].values()})
_DENADORO = "local-data/runtime-probe/campaign-denadoro-20260930"
_STEP_0_DIR = "local-data/runtime-probe/story-stage2b-step0-20261001"
_N2_PRE = f"{_STEP_0_DIR}/snes-02/frozen/N2-pre.srm"
_SNES_L = f"{_STEP_0_DIR}/snes-03/frozen/SNES-L.srm"
_DS_LAB32 = f"{_STEP_0_DIR}/ds-02/frozen/ds-lab32.sav"
_DS_M = f"{_STEP_0_DIR}/ds-03/frozen/DS-M.sav"
_D09 = f"{_DENADORO}/ds-agent/d09/frozen/arris-bikekey.sav"
_D10 = f"{_DENADORO}/ds-agent/d10/frozen/robo-joined.sav"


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
