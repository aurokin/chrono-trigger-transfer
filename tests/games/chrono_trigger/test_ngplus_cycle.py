"""M13 native saves qualify every owned DS New Game+ start byte when available."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters import ds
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
