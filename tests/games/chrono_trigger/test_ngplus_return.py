"""A save that started New Game+ after its conversion returns with its restoration file.

Real lineages, read from private local data when present:
- SNES origin (M43): native SNES 6C → DS, played on DS through the ending into New Game+.
- DS origin (M13 case 2): public DS 22851 slot 1 → SNES, Lavos and New Game+ on SNES; native
  c3-ds is the same DS save played natively into New Game+, the oracle for the DS state.
- SNES lineage of M43: native DS 6C → SNES, played through the ending into New Game+; the DS
  lineage's own New Game+ save is the oracle for what a finished DS game holds.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from saveconv.cli_sidecar import SidecarInput, SidecarPaths, load_sidecar_input
from saveconv.core.errors import SaveconvError
from saveconv.core.policies.mismatch_policy import SidecarMode, compatible_policy
from saveconv.core.sidecars.document import CycleEvidence, SidecarStory, UnreadableSidecarStory
from saveconv.games.chrono_trigger.adapters import ds
from saveconv.games.chrono_trigger.directions.ds_to_snes import DsToSnesDirection
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    get_write_target_profile as snes_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesToDsDirection,
    get_target_profile,
)
from saveconv.games.chrono_trigger.planners import ds_completion, ds_history
from saveconv.games.chrono_trigger.sidecar_lineage import (
    NEW_CYCLE_REASON,
    captured_new_game_plus,
    cycle_evidence,
)

_REPO = Path(__file__).resolve().parents[3]
_PROBE = Path(os.environ.get("SAVECONV_LOCAL_DATA", _REPO / "local-data")) / "runtime-probe"
_M43 = "audit-20261115/play-long-ds/"
_M43_FILE = _M43 + "converted-6c.sav.saveconv.sidecar.json"
_SNES_6C = (
    "native-melchior-exam-20261011/snes-native-exam69-save33-01/frozen/"
    "native-melchior-exam6c-world-count34-v1.srm"
)
_M13 = "t3-story-20261017/m13/"
_M13_CYCLE_FILE = _M13 + "outputs/c1-ngplus-back.srm.saveconv.sidecar.json"
_EVENTS = 0x228


def _path(relative: str) -> Path:
    path = _PROBE / relative
    if not path.is_file():
        pytest.skip(f"local data absent: {path}")
    return path


def _bind(
    direction: DsToSnesDirection | SnesToDsDirection, source: bytes, file: str
) -> SidecarInput:
    ds_source = isinstance(direction, DsToSnesDirection)
    return load_sidecar_input(
        SidecarPaths(SidecarMode.AUTO, _path(file), "explicit"),
        source_format="ds-raw" if ds_source else "snes-raw",
        target_format="snes-raw" if ds_source else "ds-raw",
        source_slot=0,
        source_lineage=lambda: direction.source_lineage(source, 0),
        source_new_game_plus=lambda: direction.source_new_game_plus(source, 0),
    )


@pytest.mark.parametrize("save", ["checkpoint-ngplus", "relay9-ending-clear"])
def test_snes_origin_save_returns_from_ds_new_game_plus_with_its_file(save: str) -> None:
    """The New Game+ save (timer 162 against the exported 18803) binds like the ending
    save before it; the file's SNES bag order is valid in either cycle."""

    direction = DsToSnesDirection()
    source = _path(f"{_M43}s49/frozen/{save}.sav").read_bytes()
    bound = _bind(direction, source, _M43_FILE)
    execution = direction.execute_conversion(
        source_bytes=source, source_slot=0, target_bytes=_path(_SNES_6C).read_bytes(),
        target_slot=0, profile=snes_profile("chrono_trigger.snes.campaign"),
        policy=compatible_policy(), sidecar_entries=bound.entries, sidecar_story=bound.story,
    )
    assert bound.report is not None and bound.report["status"] == "applied"
    assert [(r.field, r.status) for r in execution.plan.sidecar_restorations] == [
        ("canonical.inventory.snes_full_bag_order", "restored")
    ]


def test_ds_origin_save_returns_from_snes_new_game_plus_as_native_ds_new_game_plus() -> None:
    direction = SnesToDsDirection()
    source = _path(f"{_M13}c2-snes10-ngplus-check/frozen/ngplus-world.srm").read_bytes()
    bound = _bind(direction, source, f"{_M13}inputs/c2-snes.srm.saveconv.sidecar.json")
    execution = direction.execute_conversion(
        source_bytes=source, source_slot=0,
        target_bytes=_path(f"{_M13}inputs/gamefaqs22851.sav").read_bytes(), target_slot=0,
        profile=get_target_profile("chrono_trigger.ds.campaign"), policy=compatible_policy(),
        output_wrapper="raw", sidecar_entries=bound.entries, sidecar_story=bound.story,
    )
    assert execution.output_bytes is not None
    output = ds.extract_slots(execution.output_bytes)[0].data
    native = ds.extract_slots(_path(f"{_M13}c3-ds/frozen/ngplus-world.sav").read_bytes())[0].data

    # Every DS-only region and event as the native New Game+ start left them. The clear count
    # differs by the ending played on SNES, which has no counter; 060 is the known residual.
    for name, masks in ds_history.capture_masks().items():
        same = all(output[offset] & mask == native[offset] & mask for offset, mask in masks.items())
        assert same is (name != "clear_count"), name
    assert [i for i in range(512) if output[_EVENTS + i] != native[_EVENTS + i]] == [
        0x060, 0x14C, 0x1EE
    ]
    restorations = {r.field: r for r in execution.plan.sidecar_restorations}
    dropped = {f for f, r in restorations.items() if r.reason.startswith(NEW_CYCLE_REASON)}
    assert {f.removeprefix("canonical.") for f in dropped} == {
        *(f"inventory.ds_only[0x{item:04X}]" for item in (0x401C, 0x401D, 0x401F, 0x4020, 0x501D)),
        *(f"ds_history.{name}" for name in ("minimap", "area_registry", "arena", "ds_areas",
                                            "ds_only_events")),
    }
    gear = [r for f, r in restorations.items() if ".equipment." in f]
    assert len(gear) == 12 and all("returned to the bag" in r.reason for r in gear)


def test_unrelated_saves_still_refuse_the_file() -> None:
    reverse, forward = DsToSnesDirection(), SnesToDsDirection()
    # A first-cycle DS save earlier than the export: lower clock and EXP, no New Game+.
    early = _path("fair-history-20260927/ds-runtime/native-pre-fair.sav").read_bytes()
    with pytest.raises(SaveconvError, match="not a continuation of the export"):
        _bind(reverse, early, _M43_FILE)
    # M13 case 1's file was written during New Game+. The M43 SNES New Game+ save is
    # another playthrough: its clock is lower, as after a later cycle, but so is its EXP.
    other = _path("audit-20261115/play-long-snes/s55/frozen/checkpoint-ngplus.srm").read_bytes()
    with pytest.raises(SaveconvError, match=r"exp is .* not a continuation of the export"):
        _bind(forward, other, _M13_CYCLE_FILE)


def test_a_file_written_in_new_game_plus_follows_the_save_into_a_later_cycle() -> None:
    """Two New Game+ slots show no cycle number. A play clock below the recorded one with
    no lost EXP is taken as a later cycle, and what a cycle resets is left out. The save
    here is M13 case 2's (clock 114 against the recorded 122): no real save was converted
    in New Game+ and then played through another ending."""

    direction = SnesToDsDirection()
    source = _path(f"{_M13}c2-snes10-ngplus-check/frozen/ngplus-world.srm").read_bytes()
    bound = _bind(direction, source, _M13_CYCLE_FILE)
    execution = direction.execute_conversion(
        source_bytes=source, source_slot=0,
        target_bytes=_path(f"{_M13}inputs/gamefaqs22851.sav").read_bytes(), target_slot=0,
        profile=get_target_profile("chrono_trigger.ds.campaign"), policy=compatible_policy(),
        output_wrapper="raw", sidecar_entries=bound.entries, sidecar_story=bound.story,
        sidecar_lineage=bound.lineage,
    )
    restorations = execution.plan.sidecar_restorations
    dropped = {r.field for r in restorations if r.reason.startswith(NEW_CYCLE_REASON)}
    assert dropped == {
        f"canonical.ds_history.{name}" for name in ("area_registry", "arena", "ds_only_events")
    }
    assert sum(r.status == "restored" for r in restorations) == 8


def test_a_clock_stopped_at_the_cap_is_not_a_later_cycle() -> None:
    latch = bytearray(512)
    latch[0x1CF] = 0x10
    story = SidecarStory({"events": bytes(latch)}, {"events": bytes(latch)}, "ab" * 32)
    timer = "canonical.progress.timer"

    def started(recorded: int, current: int) -> bool:
        return cycle_evidence(
            story, True, {timer: recorded}, {timer: current}, source_format="snes-raw"
        ).started_since_export

    assert started(3600, 10)
    assert not started(3600, 3600)
    # Older files could record more than the SNES cap of 359,999 seconds.
    assert not started(400_000, 359_999)
    # A file that recorded no clock gives nothing to compare.
    assert not cycle_evidence(
        story, True, {}, {timer: 10}, source_format="snes-raw"
    ).started_since_export


def test_cycle_evidence_needs_a_full_event_record() -> None:
    latch = bytearray(512)
    latch[0x1CF] = 0x10
    story = SidecarStory({"events": bytes(512)}, {"events": bytes(latch)}, "ab" * 32)

    assert cycle_evidence(story, True).started_since_export
    assert captured_new_game_plus(story) is True
    assert cycle_evidence(None, True) == CycleEvidence(None, True)
    assert captured_new_game_plus(UnreadableSidecarStory("damaged")) is None
    short = SidecarStory({"events": b"\x00"}, {}, "ab" * 32)
    assert cycle_evidence(short, True) == CycleEvidence(None, True)
    assert captured_new_game_plus(short) is None


# FIX-NGPLUS-2: the SNES lineage of M43 (DS 6C → SNES, played through the ending into New
# Game+) returned to its DS file, and the same New Game+ save onto a fresh DS file.
_LONG_SNES = "audit-20261115/play-long-snes/"
_DS_6C = (
    "native-denadoro-summit-20261008/ds-native-hilt69-world33-reload-20261015T0815-v1/frozen/"
    "native-hilt6C-world34.sav"
)
_FRESH_DS = "fair-history-20260927/ds-runtime/native-pre-fair.sav"
# Slot bytes the DS game writes as Extras: movies, unlocks, the music list, endings.
_EXTRAS = (*range(0x20AC, 0x20BB), 0x20F6, 0x20F7, 0x20F8)


def _to_ds(source: str, destination: str, file: str | None) -> tuple[bytes, tuple[str, ...]]:
    """The returned slot 1 and the plan's assumption reasons."""

    direction = SnesToDsDirection()
    raw = _path(source).read_bytes()
    bound = _bind(direction, raw, file) if file is not None else SidecarInput()
    execution = direction.execute_conversion(
        source_bytes=raw, source_slot=0, target_bytes=_path(destination).read_bytes(),
        target_slot=0, profile=get_target_profile("chrono_trigger.ds.campaign"),
        policy=compatible_policy(), output_wrapper="raw", sidecar_entries=bound.entries,
        sidecar_story=bound.story,
    )
    assert execution.output_bytes is not None
    reasons = tuple(a.reason for a in execution.plan.assumptions)
    return ds.extract_slots(execution.output_bytes)[0].data, reasons


def _nothing_invented(output: bytes, destination: bytes) -> None:
    """Every Extras bit is the destination's or one a DS-played finished game holds, and
    what depends on the ending (endings log, movies 10/11, second-clear bits) is the
    destination's alone."""

    native = ds.extract_slots(_path(f"{_M43}s49/frozen/checkpoint-ngplus.sav").read_bytes())[0]
    for offset in _EXTRAS:
        assert output[offset] & ~(native.data[offset] | destination[offset]) == 0, hex(offset)
    assert output[0x20AC] & 0x07 == destination[0x20AC] & 0x07
    assert output[0x20B0] & 0x80 == destination[0x20B0] & 0x80
    assert output[0x20B1] == destination[0x20B1]
    assert output[0x20F6:0x20F9] == destination[0x20F6:0x20F9]


@pytest.mark.parametrize(
    ("destination", "file"),
    [(_DS_6C, f"{_LONG_SNES}converted.srm.saveconv.sidecar.json"), (_FRESH_DS, None)],
    ids=["return", "first-trip"],
)
def test_snes_new_game_plus_shows_a_finished_game_on_ds(destination: str, file: str | None) -> None:
    ngplus = f"{_LONG_SNES}s55/frozen/checkpoint-ngplus.srm"
    output, reasons = _to_ds(ngplus, destination, file)
    before = ds.extract_slots(_path(destination).read_bytes())[0].data

    # The same lineage's return one checkpoint before the ending: never more than this one,
    # except Magus's optional join, which a New Game+ save cannot show.
    d6, _ = _to_ds(f"{_LONG_SNES}s44/frozen/checkpoint-d6.srm", _DS_6C,
                   f"{_LONG_SNES}converted.srm.saveconv.sidecar.json")
    assert (output[0x20AC], output[0x20AD]) == (0xF8, 0x03) == (d6[0x20AC], d6[0x20AD])
    assert output[0x20AE] == d6[0x20AE] & ~0x40 | before[0x20AE] == 0x3F
    # What every completion sets: cleared bit, first-clear unlocks, music list, clear count.
    assert (output[0x20AF], output[0x20B0]) == (0x80, 0x7F)
    assert output[0x20B2:0x20BB] == b"\xff" * 9
    assert output[0xD54:0xD56] == b"\x01\x00"
    # The Dojo list: everything the D6 return registered except Magus's eight techs.
    missing = bytes(b & ~a for a, b in zip(output[0x20BB:0x20CA], d6[0x20BB:0x20CA], strict=True))
    assert missing == bytes([0, 0, 0, 0, 0, 0, 0xFF, *[0] * 8])
    _nothing_invented(output, before)
    assert any(r.startswith(ds_completion.REASON_PREFIX) for r in reasons)


def test_first_cycle_return_adds_no_completion() -> None:
    output, reasons = _to_ds(f"{_LONG_SNES}s44/frozen/checkpoint-d6.srm", _DS_6C,
                             f"{_LONG_SNES}converted.srm.saveconv.sidecar.json")
    before = ds.extract_slots(_path(_DS_6C).read_bytes())[0].data

    assert not any(r.startswith(ds_completion.REASON_PREFIX) for r in reasons)
    assert output[0x20AF:0x20BB] == before[0x20AF:0x20BB]
    assert output[0xD54:0xD56] == before[0xD54:0xD56]
