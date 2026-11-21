"""Synthetic tests for the stage-0 story-transport records, admission table and report."""

from __future__ import annotations

import json
from dataclasses import replace
from importlib.resources import files
from typing import cast

import pytest

from saveconv.core.sidecars.document import SidecarStory, UnreadableSidecarStory
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.inventory_layout import KEY_ITEMS_OFFSET
from saveconv.games.chrono_trigger.story_admission import (
    AdmissionEntry,
    AdmissionTable,
    load_admission_table,
    parse_admission_table,
)
from saveconv.games.chrono_trigger.story_report import (
    DeltaPayload,
    build_story_export,
    build_story_report,
    check_join,
)
from saveconv.games.chrono_trigger.story_state import (
    DsWorldState,
    StoryFormat,
    extract_story_record,
    record_from_regions,
    record_regions,
    settled_slot_sha256,
    world_save_problems,
)

_ROSTER = bytes((0, 1, 2, 0x80, 0x80, 0x80, 0x80, 0x80, 0x80))
_TABLE = load_admission_table()


def _snes_slot(
    *,
    map_id: int = 0x1F1,
    x: int = 35,
    y: int = 26,
    events: dict[int, int] | None = None,
    roster: bytes = _ROSTER,
) -> bytes:
    slot = bytearray(snes.SLOT_SIZE)
    slot[0x5F3:0x5F5] = map_id.to_bytes(2, "little")
    slot[0x5F5], slot[0x5F6], slot[0x5F7] = x, y, 1
    slot[0x5F8:0x5FA] = (0x1D).to_bytes(2, "little")
    slot[0] = 0xD0  # first key item, mapped to DS 0x5001
    slot[0x100] = 1
    slot[snes.PARTY_OFFSET : snes.PARTY_OFFSET + 9] = roster
    slot[0x5AF] = 0xE0
    for index, value in (events or {}).items():
        slot[0x603 + index] = value
    return bytes(slot)


def _ds_slot(
    *,
    map_id: int = 0x1F1,
    x: int = 35,
    y: int = 26,
    events: dict[int, int] | None = None,
    modes: tuple[int, int, int] = (5, 0, 0),
) -> bytes:
    slot = bytearray(ds.SLOT_SIZE)
    slot[0x428:0x42A] = map_id.to_bytes(2, "little")
    slot[0x42A], slot[0x42B], slot[0x42C] = x, y, 1
    slot[0x42E:0x430] = (0x1D).to_bytes(2, "little")
    slot[KEY_ITEMS_OFFSET : KEY_ITEMS_OFFSET + 3] = bytes((0x01, 0x50, 1))
    slot[ds.PARTY_OFFSET : ds.PARTY_OFFSET + 9] = _ROSTER
    slot[0xD41] = 0xE0
    slot[0x2052:0x2054] = (x * 8).to_bytes(2, "little")
    slot[0x2054:0x2056] = (y * 8).to_bytes(2, "little")
    slot[0x204A], slot[0x2050], slot[0x2129] = modes
    for index, value in (events or {}).items():
        slot[0x228 + index] = value
    return bytes(slot)


def test_records_align_events_locations_roster_and_mapped_keys_across_platforms() -> None:
    events = {0x000: 0x33, 0x054: 0x0D, 0x14C: 0x10, 0x1EC: 0x01, 0x1EE: 0xC1}
    snes_record = extract_story_record(_snes_slot(events=events), "snes-raw")
    ds_record = extract_story_record(_ds_slot(events=events), "ds-raw")

    assert snes_record.events == ds_record.events
    # Excluded: the Proto Dome Portal touch counter 0x14C (S2), and battle status and
    # scratch, last battle lost (0x1EC) and 0x1EE.
    assert snes_record.events[0x14C] == snes_record.events[0x1EC] == 0
    assert snes_record.events[0x1EE] == 0
    assert snes_record.locations == ds_record.locations
    assert snes_record.locations[0].map_id == 0x1F1
    assert snes_record.roster == ds_record.roster == _ROSTER
    assert snes_record.joined == ds_record.joined == 0xE0
    assert snes_record.keys == ds_record.keys == ((0x5001, 1),)
    assert snes_record.ds_world is None
    assert ds_record.ds_world == DsWorldState(280, 208, (5, 0, 0))


def test_slot_size_is_checked() -> None:
    with pytest.raises(ValueError, match="expected 2560 bytes for snes-raw"):
        extract_story_record(bytes(10), "snes-raw")


@pytest.mark.parametrize(
    ("format_id", "slot"),
    [("snes-raw", _snes_slot(events={1: 2})), ("ds-raw", _ds_slot(events={1: 2}))],
    ids=["snes-raw", "ds-raw"],
)
def test_record_regions_round_trip(format_id: StoryFormat, slot: bytes) -> None:
    record = extract_story_record(slot, format_id)
    regions = record_regions(record)

    assert record_from_regions(regions, format_id) == record
    assert ("ds_world" in regions) == (format_id == "ds-raw")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"ds_world": bytes(7)}, "story record regions must be"),
        ({"roster": bytes(8)}, "region roster must be 9 bytes"),
        ({"keys": bytes(4)}, "multiple of 3 bytes"),
    ],
)
def test_record_from_regions_rejects_malformed_records(
    change: dict[str, bytes], message: str
) -> None:
    regions = record_regions(extract_story_record(_snes_slot(), "snes-raw")) | change

    with pytest.raises(ValueError, match=message):
        record_from_regions(regions, "snes-raw")


def test_world_save_test_passes_world_saves_on_both_platforms() -> None:
    assert world_save_problems(extract_story_record(_snes_slot(), "snes-raw")) == ()
    assert world_save_problems(extract_story_record(_ds_slot(), "ds-raw")) == ()


def test_world_save_test_names_each_failed_condition() -> None:
    field = {0x1CF: 0x80, 0x1ED: 0x01, 0x197: 0x03}
    snes_record = extract_story_record(_snes_slot(map_id=0x1D, events=field), "snes-raw")
    ds_slot = bytearray(_ds_slot(modes=(3, 2, 0x80)))
    ds_slot[0x2052:0x2054] = (8).to_bytes(2, "little")
    ds_record = extract_story_record(bytes(ds_slot), "ds-raw")

    assert world_save_problems(snes_record) == (
        "primary map 0x01D is not a world map (0x1F0..0x1FF)",
        "event 0x1CF is 0x80, not 0",
        "event 0x1ED is 0x01, not 0",
        "event 0x197 is 0x03, not 0",
    )
    assert world_save_problems(ds_record) == (
        "DS 0x2052 is 8, not 280",
        "DS 0x204A is 3, not 5",
    )


@pytest.mark.parametrize(
    ("value", "passes"), [(0x00, True), (0x01, True), (0x06, False), (0x80, True), (0x81, True)]
)
def test_ds_world_save_test_accepts_only_the_observed_0x2129_values(
    value: int, passes: bool
) -> None:
    """World saves may retain the script input latch after a Vortex exit."""

    record = extract_story_record(_ds_slot(modes=(5, 0, value)), "ds-raw")

    expected = () if passes else (f"DS 0x2129 is {value}, not 0 or 1 or 128 or 129",)
    assert world_save_problems(record) == expected


def _with(slot: bytes, offset: int, value: int) -> bytes:
    changed = bytearray(slot)
    changed[offset] = value
    return bytes(changed)


@pytest.mark.parametrize("value", [0, 1, 2, 3, 4, 6, 0x80, 0x82, 0xFF])
def test_ds_world_flags_accept_only_the_two_native_saved_values(value: int) -> None:
    record = extract_story_record(_ds_slot(modes=(5, value, 0)), "ds-raw")

    expected = () if value in (0, 2) else (f"DS 0x2050 is {value}, not 0 or 2",)
    assert world_save_problems(record) == expected


@pytest.mark.parametrize(
    ("offset", "value", "problem"),
    [
        (0x428, 0xD0, "primary map 0x1D0 is not a world map"),
        (0x228 + 0x1CF, 0x80, "event 0x1CF is 0x80, not 0"),
        (0x228 + 0x1ED, 1, "event 0x1ED is 0x01, not 0"),
        (0x228 + 0x197, 1, "event 0x197 is 0x01, not 0"),
        (0x2052, 0, "DS 0x2052 is 256, not 280"),
        (0x2054, 0, "DS 0x2054 is 0, not 208"),
        (0x204A, 3, "DS 0x204A is 3, not 5"),
        (0x2129, 0x40, "DS 0x2129 is 64, not 0 or 1 or 128 or 129"),
    ],
)
def test_ds_world_flag_two_keeps_the_coupled_checkpoint_guards(
    offset: int, value: int, problem: str
) -> None:
    record = extract_story_record(_with(_ds_slot(modes=(5, 2, 0)), offset, value), "ds-raw")

    (actual,) = world_save_problems(record)
    assert actual.startswith(problem)


@pytest.mark.parametrize(
    ("format_id", "slot", "resave_offsets", "story_offset"),
    [
        ("snes-raw", _snes_slot(), (0x59C, 0x5AD, 0x5E3, 0x5E9), 0x5E0),
        ("ds-raw", _ds_slot(), (0x0, 0x3, 0xD48, 0xD4C, 0xD57, 0x21E8), 0xD44),
    ],
    ids=["snes-raw", "ds-raw"],
)
def test_settled_hash_ignores_only_re_save_fields(
    format_id: StoryFormat, slot: bytes, resave_offsets: tuple[int, ...], story_offset: int
) -> None:
    settled = settled_slot_sha256(slot, format_id)

    for offset in resave_offsets:
        assert settled_slot_sha256(_with(slot, offset, 0x11), format_id) == settled
    assert settled_slot_sha256(_with(slot, story_offset, 0x11), format_id) != settled


def _table_document() -> dict[str, object]:
    path = files("saveconv.data").joinpath("story_admission_table.json")
    return cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))


def test_packaged_table_has_one_pickup_entry_per_chest_at_its_rule_bit() -> None:
    document = _table_document()
    entries = cast(list[dict[str, object]], document["entries"])
    chests = {
        cast(int, entry["chest_index"]): (
            int(cast(str, entry["index"]), 16),
            int(cast(str, entry["mask"]), 16),
        )
        for entry in entries
        if "chest_index" in entry
    }

    assert (document["version"], _TABLE.version) == (11, 11)
    assert sorted(chests) == list(range(249))
    for chest, (index, mask) in chests.items():
        assert (index, mask) == (1 + (chest >> 3), 1 << (chest & 7))
        assert {entry.entry_class for entry in _TABLE.covering(index, mask)} == {"pickup"}


def test_packaged_table_admits_exactly_the_stage_1a_to_3b_entries_and_s1() -> None:
    """Change S3 lives in the 3b window, not here: the Factory chests stay nominated, so only
    the arrive hop admits them."""

    admitted = {
        (entry.index, entry.mask, entry.merge)
        for entry in _TABLE.entries
        if entry.admission == "admitted"
    }
    # Stage 1a chests, and chest 119 from change S1 of the stage 2b plan.
    chests = (9, 24, 28, 30, 109, 110, 111, 119, 208, 235, 246)
    story_2a = {
        (0x000, 0xFF, "value"),
        (0x0A4, 0x01, "bitfield"),
        (0x0A4, 0x20, "value"),
        (0x0A4, 0x40, "value"),
        (0x0EC, 0x01, "bitfield"),
        (0x0EC, 0x20, "bitfield"),
        (0x0EC, 0x40, "bitfield"),
    }
    story_2b = {
        (0x148, 0x0F, "value"),
        (0x150, 0x03, "value"),
        (0x150, 0x04, "bitfield"),
        (0x150, 0x08, "bitfield"),
        (0x154, 0x0F, "value"),
    }
    story_2c = {
        (0x0A6, 0x01, "bitfield"),
        (0x0A9, 0x1E, "bitfield"),
        (0x19A, 0x01, "bitfield"),
        (0x19A, 0x06, "bitfield"),
    }
    # Stage 2d: Melchior's hut, the cave entry, the six observed Heckran Cave ambushes and
    # the vortex, all story entries of the 2d window.
    story_2d = {(0x19A, 0x40, "bitfield"), (0x1A3, 0x02, "bitfield"), (0x1F0, 0x01, "bitfield")}
    story_2d |= {(0x1AE, mask, "bitfield") for mask in (0x01, 0x02, 0x04, 0x10, 0x20, 0x80)}
    # Stage 3a: Spekkio's flag and magic access, which only the tech plan writes.
    story_3a = {(0x0E1, 0x02, "bitfield"), (0x1E0, 0x7F, "value")}
    # Stage 2e: the Medina arrival bits, story entries of the 2e window.
    story_2e = {(0x199, 0x80, "bitfield"), (0x19C, 0x20, "bitfield"), (0x1A2, 0x01, "bitfield")}
    # Stage 3b: the Factory, the B1 hatch, Gaspar's first talk, the password and Power Core.
    story_3b = {
        (0x058, 0x05, "value"),
        (0x05C, 0x20, "bitfield"),
        (0x0A8, 0x40, "bitfield"),
        (0x1D0, 0x01, "bitfield"),
        (0x1D0, 0x02, "bitfield"),
    }

    assert (
        admitted
        == {(1 + (chest >> 3), 1 << (chest & 7), "bitfield") for chest in chests}
        | {(0x144, mask, "bitfield") for mask in (0x04, 0x08, 0x10, 0x20)}
        | story_2a
        | story_2b
        | story_2c
        | story_2d
        | story_3a
        | story_2e
        | story_3b
    )
    (counter,) = _TABLE.covering(0x000, 0xFF)
    assert counter.observed == {0x33, 0x34, 0x37, 0x3C, 0x4C, 0x4D, 0x4E, 0x51, 0x57, 0x5A, 0x5D}
    (magic,) = _TABLE.covering(0x1E0, 0x7F)
    assert magic.observed == {0x00, 0x47}
    held = {(e.index, e.mask) for e in _TABLE.entries if e.admission == "held"}
    assert {(0x0A4, 0x04), (0x0EC, 0x04)} <= held
    nominated = {(e.index, e.mask) for e in _TABLE.entries if e.admission == "nominated"}
    assert {
        (0x0EC, 0x10),
        (0x010, 0x01),
        (0x010, 0x02),
        (0x010, 0x10),
        (0x013, 0x08),
        (0x011, 0x10),
        (0x058, 0x20),
        (0x004, 0x80),
        (0x166, 0x7D),
        (0x1AE, 0x08),
        (0x1AE, 0x40),
        (0x0E2, 0x01),
    } <= nominated


def test_tata_counter_observation_does_not_admit_denadoro_chest_or_gauntlet() -> None:
    assert _TABLE.change_verdict(0x000, 0x5A, 0x5D)[0] == "admitted"
    assert _TABLE.change_verdict(0x000, 0x5A, 0x5B)[0] != "admitted"
    assert _TABLE.change_verdict(0x000, 0x5A, 0x5C)[0] != "admitted"
    (chest,) = _TABLE.covering(0x007, 0x04)
    assert (chest.entry_class, chest.admission) == ("pickup", "nominated")


def test_packaged_table_admits_the_medina_arrival_as_story_and_keeps_the_latch_a_scene() -> None:
    """Version 9: the Medina arrival bits are story entries of the 2e window, and the
    save-point latch stays a scene byte that only the location writer clears."""

    assert {entry.entry_class for entry in _TABLE.covering(0x199, 0x80)} == {"story"}
    assert _TABLE.change_verdict(0x199, 0x00, 0x80)[0] == "admitted"
    assert _TABLE.change_verdict(0x1CF, 0x80, 0x00)[0] == "scene"


def test_packaged_table_admits_the_2c_story_bits_as_one_entry_per_chain() -> None:
    """Version 4: a partial Jerky chain is a value never observed, not an admitted change."""

    assert {entry.entry_class for entry in _TABLE.covering(0x0A9, 0x1E)} == {"story"}
    assert _TABLE.change_verdict(0x0A9, 0x00, 0x1E)[0] == "admitted"
    assert _TABLE.change_verdict(0x0A9, 0x00, 0x0E)[0] == "value_not_observed"
    # The Zenan Bridge bits 0x07, and since version 7 Melchior's hut 0x40, a story entry.
    assert {entry.entry_class for entry in _TABLE.covering(0x19A, 0x40)} == {"story"}


def test_packaged_table_holds_the_unseen_ambush_bits_at_00_only() -> None:
    """Version 7: 0x1AE&08 and 0x1AE&40 are nominated with only 0x00 observed, so setting
    either is a value never observed; the other ambush bits are admitted. All are story
    entries, so no join treats them as history."""

    assert _TABLE.change_verdict(0x1AE, 0x00, 0x08) == (
        "value_not_observed",
        "0x1AE&08 value 0x08 was never observed natively",
    )
    assert _TABLE.change_verdict(0x1AE, 0x00, 0xB7)[0] == "admitted"
    assert not _TABLE.is_nominated_history(0x1AE, 0x01)
    assert not _TABLE.is_nominated_history(0x19A, 0x40)


def test_packaged_table_entries_never_overlap_and_hold_prison_bytes() -> None:
    for index in {entry.index for entry in _TABLE.entries}:
        masks = [entry.mask for entry in _TABLE.entries if entry.index == index]
        union = 0
        for mask in masks:
            assert not union & mask, f"0x{index:03X}"
            union |= mask
    admissions = {(entry.index, entry.admission) for entry in _TABLE.entries}

    assert {(0x190, "held"), (0x191, "held"), (0x199, "held")} <= admissions
    assert {entry.index for entry in _TABLE.entries if entry.admission == "never"} == {
        0x058,
        0x05C,
        0x0F3,
        0x197,
        0x1CF,
        0x1ED,
    }
    assert not _TABLE.covering(0x1EE, 0xFF)


def _entry(mask: int, admission: str, observed: tuple[int, ...] = (0, 1)) -> AdmissionEntry:
    table = parse_admission_table(
        {
            "version": 1,
            "entries": [
                {
                    "index": "0x010",
                    "mask": f"0x{mask:02X}",
                    "merge": "value",
                    "class": "history",
                    "admission": admission,
                    "observed": [f"0x{value:02X}" for value in observed],
                }
            ],
        }
    )
    return table.entries[0]


@pytest.mark.parametrize(
    ("admission", "after", "verdict"),
    [
        ("admitted", 1, "admitted"),
        ("nominated", 1, "nominated"),
        ("nominated", 3, "value_not_observed"),
        ("held", 1, "held"),
        ("never", 1, "scene"),
    ],
)
def test_change_verdict_applies_admission_and_observed_values(
    admission: str, after: int, verdict: str
) -> None:
    table = AdmissionTable(1, (_entry(0x03, admission),))

    assert table.change_verdict(0x010, 0, after)[0] == verdict


def test_change_verdict_reports_unlisted_bits_and_takes_the_worst_entry() -> None:
    table = AdmissionTable(
        1, (_entry(0x01, "admitted"), replace(_entry(0x02, "held"), observed=frozenset((2,))))
    )

    assert table.change_verdict(0x011, 0, 1) == ("unlisted", "0x011 bits 0x01 have no entry")
    assert table.change_verdict(0x010, 0, 0x04)[0] == "unlisted"
    assert table.change_verdict(0x010, 0, 0x01)[0] == "admitted"
    assert table.change_verdict(0x010, 0, 0x03)[0] == "held"
    assert not table.is_nominated_history(0x010, 0x03)
    assert table.is_nominated_history(0x010, 0x01)


_MALFORMED_TABLES: list[tuple[object, str]] = [
    ([], "table must be an object"),
    ({"version": 1}, "entries list"),
    ({"version": 1, "entries": [1]}, "entry must be an object"),
    ({"version": 1, "entries": [{"observed": {}}]}, "observed must be a list"),
    ({"version": 1, "entries": [{"observed": []}]}, "mask must be a hex string"),
    (
        {"version": 1, "entries": [{"observed": [], "mask": "0x1", "index": "0"}]},
        "merge must be one of",
    ),
    (
        {
            "version": 1,
            "entries": [{"observed": [], "mask": "0x1", "index": "0", "merge": "bitfield"}],
        },
        "class must be one of",
    ),
]


@pytest.mark.parametrize(("payload", "message"), _MALFORMED_TABLES)
def test_admission_table_parser_rejects_malformed_documents(payload: object, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        parse_admission_table(payload)


def test_join_needs_admitted_history_and_reports_nominated_history_separately() -> None:
    source = extract_story_record(_snes_slot(events={0x054: 0x0D, 0x1D3: 0x08}), "snes-raw")
    template = extract_story_record(_ds_slot(events={0x054: 0x0E}), "ds-raw")

    join = check_join(source, template, _TABLE)

    assert join["verdict"] == "not_equivalent"
    assert join["equivalent_modulo_nominated_history"] is True
    assert join["reasons"] == ["history differs at unadmitted entries: 0x054, 0x1D3"]
    assert [(item["index"], item["source"], item["template"]) for item in join["history"]] == [
        ("0x054", "0x0D", "0x0E"),
        ("0x1D3", "0x08", "0x00"),
    ]
    assert {item["admission"] for item in join["history"]} == {"nominated"}

    admitted = AdmissionTable(
        1,
        tuple(
            replace(entry, admission="admitted") if entry.index in (0x054, 0x1D3) else entry
            for entry in _TABLE.entries
        ),
    )
    strict = check_join(source, template, admitted)
    assert (strict["verdict"], strict["reasons"]) == ("story_equivalent", [])


def test_join_rejects_story_progress_fields_recency_and_field_saves() -> None:
    source = extract_story_record(
        _snes_slot(map_id=0x1D, events={0x000: 0x34}, roster=bytes(9)), "snes-raw"
    )
    template = extract_story_record(_ds_slot(events={0x000: 0x33, 0x1D3: 0x08}), "ds-raw")

    join = check_join(source, template, _TABLE)

    assert join["verdict"] == "not_equivalent"
    assert join["reasons"] == [
        "source fails the world-save test",
        "roster differs",
        "primary differs",
        "events differ outside history entries: 0x000",
        "template holds pickups the source lacks: 0x1D3&08",
        "history differs at unadmitted entries: 0x1D3",
    ]
    assert join["equivalent_modulo_nominated_history"] is False


def _duplicate_key(slot: bytes, format_id: StoryFormat) -> bytes:
    changed = bytearray(slot)
    if format_id == "snes-raw":
        changed[1], changed[0x101] = 0xD0, 1
    else:
        changed[KEY_ITEMS_OFFSET + 4 : KEY_ITEMS_OFFSET + 7] = bytes((0x01, 0x50, 1))
    return bytes(changed)


def test_undecodable_keys_are_surfaced_and_block_the_join() -> None:
    source = extract_story_record(_duplicate_key(_snes_slot(), "snes-raw"), "snes-raw")
    template = extract_story_record(_duplicate_key(_ds_slot(), "ds-raw"), "ds-raw")

    assert source.keys == template.keys == ((0x5001, 1),)
    assert len(source.inventory_errors) == 1
    assert "duplicate item ID" in source.inventory_errors[0]
    assert record_from_regions(record_regions(template), "ds-raw") == template
    join = check_join(source, template, _TABLE)
    assert join["verdict"] == "not_equivalent"
    assert join["reasons"] == [
        f"source keys are unknown: {source.inventory_errors[0]}",
        f"template keys are unknown: {template.inventory_errors[0]}",
    ]


def _story(source: bytes, output: bytes, source_format: StoryFormat = "ds-raw") -> SidecarStory:
    output_format: StoryFormat = "snes-raw" if source_format == "ds-raw" else "ds-raw"
    return build_story_export(
        source_slot=source,
        source_format=source_format,
        output_slot=output,
        output_format=output_format,
        profile_id="chrono_trigger.snes.default",
    )


def test_report_without_an_ancestor_governs_by_join_and_writes_nothing() -> None:
    report = build_story_report(
        source_slot=_snes_slot(),
        source_format="snes-raw",
        template_slot=_ds_slot(),
        template_format="ds-raw",
        baseline=None,
    )

    assert report["writes"] == "none (stage 0)"
    assert report["stage"] == 0
    assert report["governing_check"] == "join"
    assert report["world_save"]["source"] == {"format": "snes-raw", "passed": True, "problems": []}
    assert report["join"]["verdict"] == "story_equivalent"
    assert report["delta"]["status"] == "no_ancestor"
    assert report["delta"]["verdict"] is None


def _return_report(
    source: bytes, template: bytes, baseline: SidecarStory | UnreadableSidecarStory
) -> DeltaPayload:
    report = build_story_report(
        source_slot=source,
        source_format="snes-raw",
        template_slot=template,
        template_format="ds-raw",
        baseline=baseline,
    )
    assert report["governing_check"] == "delta"
    return report["delta"]


def test_delta_against_the_ancestor_is_empty_admissible_or_rejected() -> None:
    origin, exported = _ds_slot(), _snes_slot(events={0x000: 0x33})
    baseline = _story(origin, exported)

    unchanged = _return_report(exported, origin, baseline)
    assert unchanged["verdict"] == "no_change"
    assert unchanged["fork_check"] == {
        "passed": True,
        "template_settled_sha256": baseline.origin_settled_sha256,
        "origin_settled_sha256": baseline.origin_settled_sha256,
    }
    assert unchanged["story_counter"] == {"ancestor": 0x33, "source": 0x33, "passed": True}
    assert "general return rule" in str(unchanged["verdict_rule"])
    assert unchanged["stage_1_scope"] == {
        "counter_changed": False,
        "roster_changed": False,
        "joined_changed": False,
        "keys_changed": False,
        "primary_map_changed": False,
        "story_events_changed": [],
        "within_scope": True,
    }

    moved = _return_report(_snes_slot(x=40, events={0x000: 0x33}), origin, baseline)
    assert (moved["verdict"], moved["fields_changed"]) == ("admissible", ["primary"])
    assert moved["stage_1_scope"] == unchanged["stage_1_scope"]

    progressed = _snes_slot(map_id=0x1F2, roster=bytes(9), events={0x000: 0x34, 0x054: 0x01})
    scope = _return_report(progressed, origin, baseline)["stage_1_scope"]
    assert scope == {
        "counter_changed": True,
        "roster_changed": True,
        "joined_changed": False,
        "keys_changed": False,
        "primary_map_changed": True,
        "story_events_changed": ["0x000"],
        "within_scope": False,
    }

    played = _snes_slot(events={0x000: 0x33, 0x058: 0x20})
    changed = _return_report(played, origin, baseline)
    assert changed["verdict"] == "rejected"
    assert changed["events"] == [
        {
            "index": "0x058",
            "ancestor": "0x00",
            "source": "0x20",
            "changed_bits": "0x20",
            "admission": "nominated",
            "reason": "0x058&20 is nominated only; not admitted for writing",
        }
    ]
    # Table v3 admits the Arris Dome masks; the general return rule is not stage-scoped.
    arris = _return_report(_snes_slot(events={0x000: 0x33, 0x0A4: 0x61}), origin, baseline)
    assert arris["verdict"] == "admissible"
    assert [item["admission"] for item in arris["events"]] == ["admitted"]


@pytest.mark.parametrize(("event", "value"), [(0x1EC, 0x01), (0x14C, 0x10)])
def test_an_excluded_event_is_neither_joined_nor_part_of_the_delta(event: int, value: int) -> None:
    """S0 and S2: 0x1EC (last battle lost) and 0x14C (Proto Dome Portal touches) are
    excluded, even from a sidecar written before the exclusion whose ancestor still holds
    the raw byte."""

    lost = {0x000: 0x33, event: value}
    join = check_join(
        extract_story_record(_snes_slot(events=lost), "snes-raw"),
        extract_story_record(_ds_slot(events={0x000: 0x33}), "ds-raw"),
        _TABLE,
    )
    assert (join["verdict"], join["history"]) == ("story_equivalent", [])

    origin = _ds_slot()
    baseline = _story(origin, _snes_slot(events={0x000: 0x33}))
    raw_events = bytearray(baseline.ancestor["events"])
    raw_events[event] = value
    old_sidecar = replace(baseline, ancestor={**baseline.ancestor, "events": bytes(raw_events)})
    for story in (baseline, old_sidecar):
        for source_events in (lost, {0x000: 0x33}):
            delta = _return_report(_snes_slot(events=source_events), origin, story)
            assert (delta["verdict"], delta["events"]) == ("no_change", [])


def test_delta_reports_fork_counter_and_world_save_failures() -> None:
    origin = _ds_slot()
    baseline = _story(origin, _snes_slot(events={0x000: 0x33}))
    forked = _ds_slot(map_id=0x1D)
    regressed = _snes_slot(events={0x000: 0x32})

    delta = _return_report(regressed, forked, baseline)

    assert delta["reasons"] == [
        "template differs from the recorded origin (fork)",
        "0x000&FF value 0x32 was never observed natively",
        "story counter fell from 0x33 to 0x32",
        "template fails the world-save test",
    ]
    assert delta["verdict"] == "rejected"


def test_delta_rejects_undecodable_keys_on_source_template_or_ancestor() -> None:
    origin = _duplicate_key(_ds_slot(), "ds-raw")
    exported = _duplicate_key(_snes_slot(), "snes-raw")
    baseline = _story(origin, exported)

    delta = _return_report(exported, origin, baseline)

    assert delta["verdict"] == "rejected"
    assert [reason.split(":")[0] for reason in delta["reasons"]] == [
        "source keys are unknown",
        "template keys are unknown",
        "ancestor keys are unknown",
    ]


def test_delta_reports_an_unreadable_sidecar_story() -> None:
    delta = _return_report(_snes_slot(), _ds_slot(), UnreadableSidecarStory("bad story"))

    assert (delta["status"], delta["verdict"], delta["reasons"]) == (
        "unreadable",
        "rejected",
        ["bad story"],
    )


def test_delta_reports_an_unreadable_ancestor_record() -> None:
    baseline = _story(_ds_slot(), _snes_slot())
    broken = replace(baseline, ancestor={"events": bytes(512)})

    delta = _return_report(_snes_slot(), _ds_slot(), broken)

    assert delta["status"] == "unreadable"
    assert delta["verdict"] == "rejected"
    assert "story record regions must be" in str(delta["reason"])


def test_story_export_records_the_written_ancestor_and_the_source_origin() -> None:
    source, output = _ds_slot(events={0x054: 0x0E}), _snes_slot(events={0x054: 0x0D})

    story = _story(source, output)

    assert story.ancestor == record_regions(extract_story_record(output, "snes-raw"))
    assert story.origin == record_regions(extract_story_record(source, "ds-raw"))
    assert story.origin_settled_sha256 == settled_slot_sha256(source, "ds-raw")
    assert story.profile_id == "chrono_trigger.snes.default"


@pytest.mark.parametrize("baseline_kind", ["absent", "valid", "unreadable"])
def test_campaign_reports_do_not_apply_retired_admission(baseline_kind: str) -> None:
    origin, ancestor = _ds_slot(), _snes_slot(events={0: 0x6C})
    baseline = {
        "absent": None,
        "valid": _story(origin, ancestor),
        "unreadable": UnreadableSidecarStory("bad ancestor"),
    }[baseline_kind]
    report = build_story_report(
        source_slot=_snes_slot(events={0: 0x6F}), source_format="snes-raw",
        template_slot=origin, template_format="ds-raw", baseline=baseline, stage="campaign",
    )
    assert report["governing_check"] == "campaign"
    assert report["delta"]["status"] == "not_applicable"
    assert report["delta"]["verdict"] is None
    assert report["delta"]["events"] == report["delta"]["reasons"] == []


def test_delta_does_not_apply_after_a_new_game_plus_started_since_the_export() -> None:
    """The game reset the story the first-cycle ancestor describes; a fallen counter is
    the new cycle, not a rejected return. A file written in New Game+ still compares."""

    origin = _ds_slot()
    first_cycle = _story(origin, _snes_slot(events={0x000: 0xD6}))
    in_cycle = _story(origin, _snes_slot(events={0x000: 0xD6, 0x1CF: 0x10}))
    new_cycle = _snes_slot(events={0x000: 0x03, 0x1CF: 0x10})

    delta = _return_report(new_cycle, origin, first_cycle)
    assert (delta["status"], delta["verdict"]) == ("not_applicable", None)
    assert "began New Game+ after the export" in str(delta["reason"])
    assert _return_report(new_cycle, origin, in_cycle)["verdict"] == "rejected"
