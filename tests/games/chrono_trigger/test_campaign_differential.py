"""Tier T1 (plans/process.md): campaign story conversions of the native sample corpus.

Every paired world-save point converts in both directions onto the earliest and the latest
native template of the other platform. The output must carry the source's story record and,
on DS, hold the DS-only join and era bytes the native DS save at the same point holds. Round
trips restore the source. Points skip when their private saves are absent; a present file
whose hash drifts from ``data/sample_corpus.json`` fails.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal, cast

import pytest

from saveconv.core.plans.conversion_plan import ConversionPlan, PlanMeta, SidecarCapture
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.core.sidecars.document import (
    build_sidecar_document,
    parse_sidecar_document,
    sidecar_binding_problem,
)
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.corpus import CorpusPoint, CorpusSave, load_corpus
from saveconv.games.chrono_trigger.crosswalk import (
    ds_slot_equipment_to_snes,
    snes_slot_equipment_to_ds,
)
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirection,
    get_write_target_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesToDsDirection,
    get_target_profile,
)
from saveconv.games.chrono_trigger.equipment_stats import derive
from saveconv.games.chrono_trigger.inventory_state import inspect_inventory
from saveconv.games.chrono_trigger.planners import confiscation_stash, ds_completion
from saveconv.games.chrono_trigger.planners.campaign_story import (
    SUPPORTED_THROUGH,
    carried_mask,
    ds_derived_bytes,
    save_kind_problems,
)
from saveconv.games.chrono_trigger.story_state import (
    EVENTS_OFFSET,
    EXCLUDED_EVENTS,
    StoryRecord,
    extract_story_record,
)

_REPO = Path(__file__).resolve().parents[3]
_LOCAL_DATA = Path(os.environ.get("SAVECONV_LOCAL_DATA", _REPO / "local-data"))
_CORPUS = load_corpus(_REPO / "data/sample_corpus.json")
_DIFFERENTIAL = cast(
    dict[str, object],
    json.loads((_REPO / "data/campaign_differential.json").read_text(encoding="utf-8")),
)
_RECORDED = {
    str(point["id"]): point["native_event_differences"]
    for point in cast(list[dict[str, object]], _DIFFERENTIAL["points"])
}
_WORLD = [point for point in _CORPUS.points if point.world_pair]
_FIELD = [point for point in _CORPUS.points if point.snes.kind == point.ds.kind == "field"]
_UNPAIRED_SNES = [item for item in _CORPUS.unpaired if item[2].platform == "snes-raw"]
# DS bytes the planner derives: join/movies (0xD5A, 0xD5B, 0x20AE, 0x20AC/D), era (0x2138, 0x2166)
# and the story-opened gate bits in event 0x1FB (0x423).
_DS_DERIVED = (0xD5A, 0xD5B, 0x20AE, 0x20AC, 0x20AD, 0x2138, 0x2166, 0x423)
_MAGIC = 0x1E0
_DS_KEYS = slice(0xBB4, 0xBB4 + 45 * 4)  # key list: ID u16, count, flags
type _Template = Literal["earliest", "latest"]


def _file(save: CorpusSave) -> bytes:
    raw = save.file(_LOCAL_DATA)
    if raw is None:
        pytest.skip(f"local data absent: {save.path}")
    return raw


def _all_slots(raw: bytes, slot: int) -> bytes:
    """The SNES writer needs every slot checksum-valid: copy ``slot`` into all three."""

    data = snes.extract_slots(raw)[slot].data
    filled = bytearray(raw)
    for index in range(snes.SLOT_COUNT):
        filled[index * snes.SLOT_SIZE : (index + 1) * snes.SLOT_SIZE] = data
    return snes.write_snes_checksums(bytes(filled))


def _errors(plan: ConversionPlan) -> list[str]:
    return [issue.message for issue in plan.issues if issue.severity == "error"]


def _snes_to_ds(
    source: CorpusSave, source_raw: bytes, template: CorpusSave, template_raw: bytes
) -> ConversionPlan:
    return SnesToDsDirection().execute_conversion(
        source_bytes=source_raw,
        source_slot=source.slot - 1,
        target_bytes=template_raw,
        target_slot=template.slot - 1,
        profile=get_target_profile("chrono_trigger.ds.campaign"),
        policy=compatible_policy(),
        output_wrapper="raw",
        input_wrapper_hint="ds-raw",
        dry_run=True,
    ).plan


def _to_ds(
    source: CorpusSave, source_raw: bytes, template: CorpusSave, template_raw: bytes
) -> bytes:
    execution = SnesToDsDirection().execute_conversion(
        source_bytes=source_raw,
        source_slot=source.slot - 1,
        target_bytes=template_raw,
        target_slot=template.slot - 1,
        profile=get_target_profile("chrono_trigger.ds.campaign"),
        policy=compatible_policy(),
        output_wrapper="raw",
        input_wrapper_hint="ds-raw",
    )
    assert _errors(execution.plan) == []
    assert execution.output_bytes is not None
    return execution.output_bytes


def _to_snes(
    source: CorpusSave, source_raw: bytes, template: CorpusSave, template_raw: bytes,
    *, sidecar_entries: tuple[SidecarCapture, ...] = (),
) -> bytes:
    execution = DsToSnesDirection().execute_conversion(
        source_bytes=source_raw,
        source_slot=source.slot - 1,
        target_bytes=_all_slots(template_raw, template.slot - 1),
        target_slot=template.slot - 1,
        profile=get_write_target_profile("chrono_trigger.snes.campaign"),
        policy=compatible_policy(),
        sidecar_entries=sidecar_entries,
    )
    assert _errors(execution.plan) == []
    assert execution.output_bytes is not None
    return execution.output_bytes


def _assert_carries(output: StoryRecord, source: StoryRecord) -> None:
    # DS-only event bits stay the template's; the tech unit keeps magic-access bit 7. Across
    # platforms the Blackbird stash changes encoding (test_blackbird_stash_round_trips).
    translated = output.format_id != source.format_id and confiscation_stash.written(source)
    differing = [
        index
        for index in range(512)
        if index not in EXCLUDED_EVENTS
        and not (translated and index in confiscation_stash.STASH_EVENTS)
        and (output.events[index] ^ source.events[index])
        & carried_mask(index)
        & (0x7F if index == _MAGIC else 0xFF)
    ]
    assert differing == []
    assert (output.locations, output.roster, output.joined, output.keys) == (
        source.locations,
        source.roster,
        source.joined,
        source.keys,
    )
    assert save_kind_problems(output) == ()


# The vehicle block (planners/vehicles.py): SNES offset, DS offset, size, and the flags byte
# whose presence bit makes the field meaningful.
_VEHICLES = (
    (0x803, 0x204C, 2, None),
    (0x805, 0x2060, 4, 0x809),
    (0x809, 0x2064, 1, None),
    (0x80F, 0x206C, 4, 0x813),
    (0x813, 0x2070, 1, None),
    (0x814, 0x2072, 2, 0x809),
)


def _assert_vehicles(snes_slot: bytes, ds_slot: bytes) -> None:
    """Both slots hold the same Epoch and Dactyls (positions only where present)."""

    for snes_offset, ds_offset, size, flags in _VEHICLES:
        if flags is None or snes_slot[flags] & 0x80:
            assert snes_slot[snes_offset : snes_offset + size] == ds_slot[
                ds_offset : ds_offset + size
            ], f"SNES 0x{snes_offset:X} / DS 0x{ds_offset:X}"


def _template(platform: Literal["snes", "ds"], which: _Template) -> CorpusSave:
    choose = min if which == "earliest" else max
    point = choose(_WORLD, key=lambda point: point.counter)
    return point.snes if platform == "snes" else point.ds


@pytest.mark.parametrize("point", _CORPUS.points, ids=lambda point: point.id)
def test_native_pair_differences_match_the_recorded_differential(point: CorpusPoint) -> None:
    snes_record = extract_story_record(point.snes.slot_bytes(_file(point.snes)), "snes-raw")
    ds_record = extract_story_record(point.ds.slot_bytes(_file(point.ds)), "ds-raw")

    assert snes_record.events[0] == ds_record.events[0] == point.counter
    assert [
        f"0x{index:03X}"
        for index in range(512)
        if snes_record.events[index] != ds_record.events[index]
    ] == _RECORDED[point.id]


@pytest.mark.parametrize("which", ["earliest", "latest"])
@pytest.mark.parametrize("point", _WORLD, ids=lambda point: point.id)
def test_snes_world_save_converts_to_ds_with_native_derived_bytes(
    point: CorpusPoint, which: _Template
) -> None:
    template = _template("ds", which)
    source_raw, native = _file(point.snes), point.ds.slot_bytes(_file(point.ds))

    output = ds.extract_slots(_to_ds(point.snes, source_raw, template, _file(template)))
    slot = output[template.slot - 1].data
    _assert_vehicles(point.snes.slot_bytes(source_raw), slot)

    _assert_carries(
        extract_story_record(slot, "ds-raw"),
        extract_story_record(point.snes.slot_bytes(source_raw), "snes-raw"),
    )
    expected = {offset: native[offset] for offset in _DS_DERIVED}
    # A watched-movie log ORs history, never clears it: later template movies survive.
    # All other derived bytes still equal native in full; early templates prove exact
    # native movie equality when they contribute no later bits.
    for offset in (0x20AC, 0x20AD):
        expected[offset] |= template.slot_bytes(_file(template))[offset]
    assert {offset: slot[offset] for offset in _DS_DERIVED} == expected
    if which == "earliest":
        assert slot[0x20AC] == native[0x20AC]


@pytest.mark.parametrize("which", ["earliest", "latest"])
@pytest.mark.parametrize("point", _WORLD, ids=lambda point: point.id)
def test_ds_world_save_converts_to_snes(point: CorpusPoint, which: _Template) -> None:
    template = _template("snes", which)
    source_raw = _file(point.ds)

    output = snes.extract_slots(_to_snes(point.ds, source_raw, template, _file(template)))
    _assert_vehicles(output[template.slot - 1].data, point.ds.slot_bytes(source_raw))

    _assert_carries(
        extract_story_record(output[template.slot - 1].data, "snes-raw"),
        extract_story_record(point.ds.slot_bytes(source_raw), "ds-raw"),
    )


def _ordered_bag(
    slot: bytes, fmt: Literal["snes-raw", "ds-raw"] = "ds-raw"
) -> list[tuple[int, int]]:
    inventory = inspect_inventory(slot, fmt)
    return [(item["item_id"], item["count"]) for item in inventory["ordinary"]]


@pytest.mark.parametrize(
    "source", [point.snes for point in _WORLD]
    + [save for name, _, save in _UNPAIRED_SNES if name == "owner_snes_s1"],
    ids=[point.id for point in _WORLD] + ["owner_snes_s1"],
)
def test_snes_round_trip_restores_story_bag_and_characters(source: CorpusSave) -> None:
    source_raw = _file(source)
    early = _template("ds", "earliest")
    export = SnesToDsDirection().execute_conversion(
        source_bytes=source_raw, source_slot=source.slot - 1,
        target_bytes=_file(early), target_slot=early.slot - 1,
        profile=get_target_profile("chrono_trigger.ds.campaign"),
        policy=compatible_policy(), output_wrapper="raw", input_wrapper_hint="ds-raw",
    )
    forward = export.output_bytes
    assert forward is not None
    document = build_sidecar_document(
        export.report.meta, export.report.sidecar_captures, export.export_lineage,
        export.export_story,
    )
    sidecar = parse_sidecar_document(json.loads(json.dumps(document.to_dict())))
    assert sidecar_binding_problem(
        sidecar, game="chrono-trigger", source_format="ds-raw", target_format="snes-raw",
        source_slot=early.slot - 1,
        source_lineage=DsToSnesDirection().source_lineage(forward, early.slot - 1),
    ) is None
    returned = _to_snes(
        CorpusSave("ds-raw", "local-data/forward", early.slot, "", "world"),
        forward,
        source,
        source_raw,
        sidecar_entries=sidecar.entries,
    )
    original = source.slot_bytes(source_raw)
    back = snes.extract_slots(returned)[source.slot - 1].data

    _assert_carries(
        extract_story_record(back, "snes-raw"), extract_story_record(original, "snes-raw")
    )
    assert _ordered_bag(back, "snes-raw") == _ordered_bag(original, "snes-raw")
    assert [(back[index], back[0x100 + index]) for index in range(256) if back[index]] == [
        (original[index], original[0x100 + index]) for index in range(256) if original[index]
    ]
    if source.path == "local-data/corpus/incoming/owner-saves/Chrono Trigger (USA).srm":
        assert back[:0x200] == original[:0x200]
        assert [index for index, (before, after) in enumerate(zip(original, back, strict=True))
                if before != after] == [0x5E3]
    assert snes.decode_character_stats(back) == snes.decode_character_stats(original)


@pytest.mark.parametrize("point", _WORLD, ids=lambda point: point.id)
def test_ds_round_trip_restores_story_bag_and_characters(point: CorpusPoint) -> None:
    source_raw = _file(point.ds)
    early = _template("snes", "earliest")
    reverse = _to_snes(point.ds, source_raw, early, _file(early))
    returned = _to_ds(
        CorpusSave("snes-raw", "local-data/reverse", early.slot, "", "world"),
        reverse,
        point.ds,
        source_raw,
    )
    original = point.ds.slot_bytes(source_raw)
    back = ds.extract_slots(returned)[point.ds.slot - 1].data

    _assert_carries(extract_story_record(back, "ds-raw"), extract_story_record(original, "ds-raw"))
    # DS lists are per category, so the player's arrangement returns exactly.
    assert _ordered_bag(back) == _ordered_bag(original)
    assert ds.decode_character_status_blocks(back) == ds.decode_character_status_blocks(original)
    assert {offset: back[offset] for offset in _DS_DERIVED} == {
        offset: original[offset] for offset in _DS_DERIVED
    }
    assert back[_DS_KEYS] == original[_DS_KEYS]


@pytest.mark.parametrize(
    "unpaired", _UNPAIRED_SNES, ids=[name for name, _, _ in _UNPAIRED_SNES]
)
def test_unpaired_snes_save_converts_inside_the_corpus_range_only(
    unpaired: tuple[str, int, CorpusSave],
) -> None:
    _, counter, save = unpaired
    source_raw = _file(save)
    source = extract_story_record(save.slot_bytes(source_raw), "snes-raw")
    early = _template("ds", "earliest")
    problems = save_kind_problems(source)

    if counter > SUPPORTED_THROUGH or problems:
        errors = _errors(_snes_to_ds(save, source_raw, early, _file(early)))
        expected = (
            problems[0]
            if problems
            else f"counter 0x{counter:02X} is past the corpus"
        )
        assert any(expected in error for error in errors)
        return
    output = ds.extract_slots(_to_ds(save, source_raw, early, _file(early)))[early.slot - 1].data
    _assert_carries(extract_story_record(output, "ds-raw"), source)
    _assert_vehicles(save.slot_bytes(source_raw), output)


_UNPAIRED_DS = [item for item in _CORPUS.unpaired if item[2].platform == "ds-raw"]
@pytest.mark.parametrize("unpaired", _UNPAIRED_DS, ids=[name for name, _, _ in _UNPAIRED_DS])
def test_unpaired_ds_save_carries_its_epoch_to_snes(unpaired: tuple[str, int, CorpusSave]) -> None:
    """The public DS saves (New Game+ past 6C) reach the Epoch and the Dactyls."""

    name, _, save = unpaired
    source_raw = _file(save)
    source = extract_story_record(save.slot_bytes(source_raw), "ds-raw")
    if save_kind_problems(source) or source.inventory_errors:
        pytest.skip(f"{name} is not a campaign source")
    early = _template("snes", "earliest")
    output = snes.extract_slots(_to_snes(save, source_raw, early, _file(early)))[early.slot - 1]
    _assert_carries(extract_story_record(output.data, "snes-raw"), source)
    _assert_vehicles(output.data, save.slot_bytes(source_raw))


@pytest.mark.parametrize("which", ["earliest", "latest"])
@pytest.mark.parametrize("point", _FIELD, ids=lambda point: point.id)
def test_snes_field_save_converts_to_ds_with_native_world_bytes(
    point: CorpusPoint, which: _Template
) -> None:
    template = _template("ds", which)
    source_raw, native = _file(point.snes), point.ds.slot_bytes(_file(point.ds))

    output = ds.extract_slots(_to_ds(point.snes, source_raw, template, _file(template)))
    slot = output[template.slot - 1].data
    _assert_vehicles(point.snes.slot_bytes(source_raw), slot)

    _assert_carries(
        extract_story_record(slot, "ds-raw"),
        extract_story_record(point.snes.slot_bytes(source_raw), "snes-raw"),
    )
    checked = _DS_DERIVED
    # Fresh field load replaces 204A/2050/2052..2055, then clears 2129 bit 7
    # before script dispatch. Only that input latch is masked; all other bits, including
    # bit 0 (New Game+), remain exact on every pair, including prison and D6.
    # ROM control-flow evidence: data/ds_field_route_residue.json.
    assert slot[0x2129] & 0x7F == native[0x2129] & 0x7F
    source = extract_story_record(point.snes.slot_bytes(source_raw), "snes-raw")
    assert slot[0x2129] & 1 == (source.events[0x1CF] & 0x10) >> 4
    expected = {offset: native[offset] for offset in checked}
    for offset in (0x20AC, 0x20AD):
        expected[offset] |= template.slot_bytes(_file(template))[offset]
    assert {offset: slot[offset] for offset in checked} == expected
    if which == "earliest":
        assert slot[0x20AC] == native[0x20AC]


@pytest.mark.parametrize("point", _FIELD, ids=lambda point: point.id)
def test_ds_field_save_converts_to_snes(point: CorpusPoint) -> None:
    template = _template("snes", "earliest")
    source_raw = _file(point.ds)

    output = snes.extract_slots(_to_snes(point.ds, source_raw, template, _file(template)))
    _assert_vehicles(output[template.slot - 1].data, point.ds.slot_bytes(source_raw))

    _assert_carries(
        extract_story_record(output[template.slot - 1].data, "snes-raw"),
        extract_story_record(point.ds.slot_bytes(source_raw), "ds-raw"),
    )


_STASHED = (
    [item for item in _UNPAIRED_SNES if item[1] >= 0xCF and item[2].kind == "world"]
    + [
        item for item in _UNPAIRED_SNES if item[0] in ("enhasa_thenewking_s1", "srm_crono_gone_s1")
    ]
    + [(point.id, point.counter, point.snes) for point in _CORPUS.points if point.counter >= 0xCF]
)


@pytest.mark.parametrize("unpaired", _STASHED, ids=[name for name, _, _ in _STASHED])
def test_blackbird_stash_round_trips(unpaired: tuple[str, int, CorpusSave]) -> None:
    """The stash takes the DS encoding on DS output and comes back byte-exact on SNES."""

    _, _, save = unpaired
    source_raw = _file(save)
    source = extract_story_record(save.slot_bytes(source_raw), "snes-raw")
    if not confiscation_stash.written(source):
        pytest.skip("no stash in this save")
    early = _template("ds", "earliest")
    forward = _to_ds(save, source_raw, early, _file(early))
    ds_slot = ds.extract_slots(forward)[early.slot - 1].data
    translated = confiscation_stash.translate(source, save.slot_bytes(source_raw), "ds-raw")
    assert not isinstance(translated, str)
    ds_record = extract_story_record(ds_slot, "ds-raw")
    assert {i: ds_record.events[i] for i in translated.events} == translated.events
    assert {offset: ds_slot[offset] for offset in translated.block} == translated.block

    returned = _to_snes(
        CorpusSave("ds-raw", "local-data/forward", early.slot, "", "world"),
        forward,
        save,
        source_raw,
    )
    back = extract_story_record(snes.extract_slots(returned)[save.slot - 1].data, "snes-raw")
    stash = confiscation_stash.STASH_EVENTS
    assert back.events[stash.start : stash.stop] == source.events[stash.start : stash.stop]


@pytest.mark.parametrize(
    "point",
    [point for point in _CORPUS.points if point.counter >= 0xCF],
    ids=lambda point: point.id,
)
def test_native_ds_blackbird_stash_round_trips(point: CorpusPoint) -> None:
    """Native DS stash events and weapon/accessory storage survive a SNES round trip."""

    source_raw = _file(point.ds)
    original = point.ds.slot_bytes(source_raw)
    source = extract_story_record(original, "ds-raw")
    assert confiscation_stash.written(source)
    early = _template("snes", "earliest")
    reverse = _to_snes(point.ds, source_raw, early, _file(early))
    translated = confiscation_stash.translate(source, original, "snes-raw")
    assert not isinstance(translated, str)
    reversed_record = extract_story_record(
        snes.extract_slots(reverse)[early.slot - 1].data, "snes-raw"
    )
    assert {i: reversed_record.events[i] for i in translated.events} == translated.events

    returned = _to_ds(
        CorpusSave("snes-raw", "local-data/reverse", early.slot, "", point.snes.kind),
        reverse,
        point.ds,
        source_raw,
    )
    back = ds.extract_slots(returned)[point.ds.slot - 1].data
    stash = confiscation_stash.STASH_EVENTS
    events = extract_story_record(back, "ds-raw").events
    assert events[stash.start : stash.stop] == source.events[stash.start : stash.stop]
    block = confiscation_stash.DS_STASH_BLOCK
    assert back[block : block + 12] == original[block : block + 12]


_NATIVE_DS = [(point.id, point.ds) for point in _CORPUS.points] + [
    (name, save) for name, _, save in _CORPUS.unpaired if save.platform == "ds-raw"
]


@pytest.mark.parametrize(("name", "save"), _NATIVE_DS, ids=[name for name, _ in _NATIVE_DS])
def test_movie_rule_matches_all_native_ds_cycles(name: str, save: CorpusSave) -> None:
    """Every native DS corpus save, including earlier-cycle history."""

    native = save.slot_bytes(_file(save))
    source = extract_story_record(native, "ds-raw")
    for offset in (0x20AC, 0x20AD):
        derived = ds_derived_bytes(source, bytes(len(native)))[offset]
        assert derived & ~native[offset] == 0, name
        assert ds_derived_bytes(source, native)[offset] == native[offset], name
        if not source.events[0x1FB] & 0x45:
            assert derived == native[offset], name



def test_completion_rule_adds_nothing_to_a_native_finished_ds_save() -> None:
    """Every native DS save of a finished game (New Game+ latch or cleared cycle 1FB&45:
    19 public, EU and JP New Game+) already holds each bit ds_completion derives, with the
    second-clear bits wherever its own clear count reaches 2."""

    finished: list[str] = []
    for name, save in _NATIVE_DS:
        native = save.slot_bytes(_file(save))
        events = EVENTS_OFFSET["ds-raw"]
        if native[events + 0x1CF] & 0x10 or native[events + 0x1FB] & 0x45 == 0x45:
            clears = int.from_bytes(native[0xD54:0xD56], "little")
            plan = ConversionPlan(PlanMeta("chrono-trigger", "snes-raw", "ds-raw", "t", 0, 0))
            assert ds_completion.apply_completion(plan, native, clears).writes == (), name
            finished.append(name)
    assert len(finished) == 21


_THIRD_EYE = 0x3014
_SNES_CURRENT = 0x36  # power .. defense, then max HP at 0x3F (SNES character block)


def test_third_eye_evade_follows_each_platforms_cap() -> None:
    """Hardening review P2: native D6 Ayla (base evade 51) wearing the Third Eye has SNES
    evade 102 and DS evade 99; each direction writes its target menu's value."""

    point = next(point for point in _CORPUS.points if point.id == "srm_lavos_s1")
    snes_raw, ds_raw = _file(point.snes), _file(point.ds)
    adapter = snes.SnesSaveAdapter()
    ayla = adapter.extract_ir(adapter.parse(snes_raw), point.snes.slot - 1).canonical[
        "characters"
    ]["Ayla"]
    values = {"level": ayla.get("level"), "base_max_hp": ayla.get("base_max_hp")}
    values |= {f"stats.{key}": value for key, value in ayla.get("stats", {}).items()}
    values |= {
        f"equipment.{slot}": snes_slot_equipment_to_ds(slot, cast(int, item))
        for slot, item in ayla.get("equipment", {}).items()
    }
    values["equipment.accessory"] = _THIRD_EYE
    on_snes = derive("Ayla", cast(dict[str, int], values), "snes")
    on_ds = derive("Ayla", cast(dict[str, int], values), "ds")
    assert (on_snes["stats.current_evade"], on_ds["stats.current_evade"]) == (102, 99)

    # The source as the SNES menu would store it with the Third Eye equipped.
    raw = bytearray(snes_raw)
    block = (
        (point.snes.slot - 1) * snes.SLOT_SIZE
        + snes.CHARACTER_BLOCK_OFFSET
        + snes.CHARACTER_NAMES.index("Ayla") * snes.CHARACTER_BLOCK_SIZE
    )
    raw[block + 0x2A] = cast(int, ds_slot_equipment_to_snes("accessory", _THIRD_EYE))
    stats = ("power", "stamina", "speed", "magic", "hit", "evade", "magdef", "attack", "defense")
    for index, stat in enumerate(stats):
        raw[block + _SNES_CURRENT + index] = on_snes[f"stats.current_{stat}"]
    raw[block + 0x3F : block + 0x41] = on_snes["max_hp"].to_bytes(2, "little")
    source = snes.write_snes_checksums(bytes(raw))

    forward = _to_ds(point.snes, source, point.ds, ds_raw)
    ds_slot = ds.extract_slots(forward)[point.ds.slot - 1].data
    index = snes.CHARACTER_NAMES.index("Ayla")
    ds_block = ds.STATUS_BLOCK_OFFSET + index * ds.STATUS_BLOCK_SIZE
    assert ds_slot[ds_block + ds.CHAR_CURRENT_EVADE_OFFSET] == 99

    back = _to_snes(point.ds, forward, point.snes, source)
    snes_slot = snes.extract_slots(back)[point.snes.slot - 1].data
    ayla_block = snes.CHARACTER_BLOCK_OFFSET + index * snes.CHARACTER_BLOCK_SIZE
    assert snes_slot[ayla_block + _SNES_CURRENT + 5] == 102


@pytest.mark.parametrize(("name", "save"), _NATIVE_DS, ids=[name for name, _ in _NATIVE_DS])
def test_ds_gate_rule_matches_every_native_corpus_save(name: str, save: CorpusSave) -> None:
    native = save.slot_bytes(_file(save))
    source = extract_story_record(native, "ds-raw")
    derived = ds_derived_bytes(source, bytes(len(native)))
    assert derived[0x423] & 0x0A == native[0x423] & 0x0A, name
