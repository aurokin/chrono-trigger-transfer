"""M13 native saves qualify every owned DS New Game+ start byte when available."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters import ds
from saveconv.games.chrono_trigger.corpus import load_corpus
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirection,
)
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    get_target_profile as get_snes_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesToDsDirection,
    get_target_profile,
)
from saveconv.games.chrono_trigger.planners.ds_cycle import (
    HISTORY_REGIONS,
    PROGRESS_REGIONS,
)

_REPO = Path(__file__).resolve().parents[3]
_LOCAL_DATA = Path(os.environ.get("SAVECONV_LOCAL_DATA", _REPO / "local-data"))
_M13 = _LOCAL_DATA / "runtime-probe/t3-story-20261017/m13"


def _read(relative: str) -> bytes:
    path = _M13 / relative
    if not path.is_file():
        pytest.skip(f"local data absent: {path}")
    return path.read_bytes()


@pytest.mark.parametrize("native", ["c3-ds", "c1-ds3"])
def test_m13_snes_ngplus_matches_native_ds_cycle_start_regions(native: str) -> None:
    execution = SnesToDsDirection().execute_conversion(
        source_bytes=_read("c2-snes10-ngplus-check/input.save"),
        source_slot=0,
        target_bytes=_read("inputs/ds-template.sav"),
        target_slot=0,
        profile=get_target_profile("chrono_trigger.ds.campaign"),
        policy=compatible_policy(),
    )
    assert execution.output_bytes is not None
    output = ds.extract_slots(execution.output_bytes)[0].data
    expected = ds.extract_slots(_read(f"{native}/frozen/ngplus-world.sav"))[0].data
    assert output[0x423] == expected[0x423] == 0x45
    assert output[0x2129] == expected[0x2129] == 1
    for start, length in HISTORY_REGIONS.values():
        assert output[start : start + length] == expected[start : start + length]
    for masks in PROGRESS_REGIONS.values():
        assert bytes(output[offset] & mask for offset, mask in masks.items()) == bytes(
            expected[offset] & mask for offset, mask in masks.items()
        )


@pytest.mark.parametrize(
    ("template", "gate"),
    [("inputs/ds-template.sav", 0), ("c1-ds3/frozen/ngplus-world.sav", 1)],
)
def test_snes_ngplus_preserves_ds_global_title_settings_and_raises_clear_count(
    template: str, gate: int
) -> None:
    """The title gate stays file-level and opt-in; the slot's clear count becomes at least
    the one completion a New Game+ source proves, and never drops (FIX-NGPLUS-2)."""
    target = _read(template)
    execution = SnesToDsDirection().execute_conversion(
        source_bytes=_read("c2-snes10-ngplus-check/input.save"),
        source_slot=0,
        target_bytes=target,
        target_slot=0,
        profile=get_target_profile("chrono_trigger.ds.campaign"),
        policy=compatible_policy(),
    )
    assert execution.output_bytes is not None
    output = execution.output_bytes
    # The ROM reads settings+31, outside the adventure slots, for the title gate.
    assert output[0x7828:0x8000] == target[0x7828:0x8000]
    assert output[0x7859] == target[0x7859] == gate
    slot = ds.extract_slots(output)[0].data
    before = int.from_bytes(ds.extract_slots(target)[0].data[0xD54:0xD56], "little")
    assert int.from_bytes(slot[0xD54:0xD56], "little") == max(before, 1)
    assert slot[0x3F7] & 0x10


@pytest.mark.parametrize(
    ("template", "gate"),
    [("inputs/snes-template.srm", 0), ("c2-snes10-ngplus-check/input.save", 0xFF)],
)
def test_ds_ngplus_preserves_snes_global_title_gate(template: str, gate: int) -> None:
    target = _read(template)
    execution = DsToSnesDirection().execute_conversion(
        source_bytes=_read("c1-ds3/frozen/ngplus-world.sav"),
        source_slot=0,
        target_bytes=target,
        target_slot=0,
        profile=get_snes_profile("chrono_trigger.snes.campaign"),
        policy=compatible_policy(),
    )
    assert execution.output_bytes is not None
    output = execution.output_bytes
    assert output[0x1FE2] == target[0x1FE2] == gate
    assert output[0x603 + 0x1CF] & 0x10


def test_native_ds_ngplus_return_onto_fair_template_restores_every_captured_cycle_region() -> None:
    corpus = load_corpus(_REPO / "data/sample_corpus.json")
    fair = corpus.points[0]
    rich = next(s for name, _, s in corpus.unpaired if name == "gamefaqs22851_s1")
    source = rich.file(_LOCAL_DATA)
    snes_template = fair.snes.file(_LOCAL_DATA)
    template = fair.ds.file(_LOCAL_DATA)
    if source is None or snes_template is None or template is None:
        pytest.skip("local corpus absent")
    exported = DsToSnesDirection().execute_conversion(
        source_bytes=source, source_slot=rich.slot - 1,
        target_bytes=snes_template, target_slot=fair.snes.slot - 1,
        profile=get_snes_profile("chrono_trigger.snes.campaign"), policy=compatible_policy(),
    )
    assert exported.output_bytes is not None
    returned = SnesToDsDirection().execute_conversion(
        source_bytes=exported.output_bytes, source_slot=fair.snes.slot - 1,
        target_bytes=template, target_slot=fair.ds.slot - 1,
        profile=get_target_profile("chrono_trigger.ds.campaign"), policy=compatible_policy(),
        sidecar_entries=exported.plan.sidecar_captures,
    )
    assert returned.output_bytes is not None
    original = ds.extract_slots(source)[rich.slot - 1].data
    output = ds.extract_slots(returned.output_bytes)[fair.ds.slot - 1].data
    assert output[0x423] == original[0x423] == 0x4F
    for start, length in HISTORY_REGIONS.values():
        assert output[start : start + length] == original[start : start + length]
    for masks in PROGRESS_REGIONS.values():
        assert all(output[o] & mask == original[o] & mask for o, mask in masks.items())
    restored = [r for r in returned.plan.sidecar_restorations if "adopted" in r.reason]
    assert len(restored) == 4
    assert all(r.status == "restored" for r in restored)
