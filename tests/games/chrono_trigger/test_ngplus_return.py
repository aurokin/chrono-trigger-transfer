"""A save that started New Game+ after its conversion returns with its restoration file.

Real lineages, read from private local data when present:
- SNES origin (M43): native SNES 6C → DS, played on DS through the ending into New Game+.
- DS origin (M13 case 2): public DS 22851 slot 1 → SNES, Lavos and New Game+ on SNES; native
  c3-ds is the same DS save played natively into New Game+, the oracle for the DS state.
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
from saveconv.games.chrono_trigger.planners import ds_history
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
    # M13 case 1's file was written during New Game+; case 2's New Game+ save has a lower
    # clock and higher EXP, which a later cycle would also show.
    other = _path(f"{_M13}c2-snes10-ngplus-check/frozen/ngplus-world.srm").read_bytes()
    with pytest.raises(SaveconvError, match="written during a New Game\\+ cycle"):
        _bind(forward, other, f"{_M13}outputs/c1-ngplus-back.srm.saveconv.sidecar.json")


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
