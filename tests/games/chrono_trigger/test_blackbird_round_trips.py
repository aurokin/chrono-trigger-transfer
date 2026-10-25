"""DS-only gear and the Blackbird stash across repeated DS -> SNES -> DS trips.

The saves are the hardening P1b play (gamefaqs18490 with DS-only gear worn into the
Blackbird): the cell save, a DS save after recovery on DS, and a SNES save after recovery
on SNES. Tests skip when those private payloads are absent.
"""

from __future__ import annotations

import os
from collections import Counter
from pathlib import Path

import pytest

from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirection,
    get_write_target_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesToDsDirection,
    get_target_profile,
)
from saveconv.games.chrono_trigger.inventory_state import ds_exclusive, inspect_inventory

_REPO = Path(__file__).resolve().parents[3]
_LOCAL_DATA = Path(os.environ.get("SAVECONV_LOCAL_DATA", _REPO / "local-data"))
_P1B = "runtime-probe/hardening-20261024/p1b"
_CELL = f"{_P1B}/a-cml-retry/frozen/cf-blackbird-cell.sav"
_RECOVERED_ON_DS = f"{_P1B}/a-immediate-escape/frozen/d2-native-control-recovered.sav"
_SNES_TEMPLATE = "runtime-probe/fair-history-20260927/snes-runtime/baseline.srm"
_GEAR = {
    "weapon": ds.CHAR_WEAPON_OFFSET,
    "armor": ds.CHAR_ARMOR_OFFSET,
    "helmet": ds.CHAR_HELMET_OFFSET,
    "accessory": ds.CHAR_ACCESSORY_OFFSET,
}


def _file(path: str) -> bytes:
    full = _LOCAL_DATA / path
    if not full.exists():
        pytest.skip(f"local data absent: {path}")
    return full.read_bytes()


def _snes_template() -> bytes:
    raw = _file(_SNES_TEMPLATE)
    data = snes.extract_slots(raw)[0].data
    tail = raw[snes.SLOT_COUNT * snes.SLOT_SIZE :]
    return snes.write_snes_checksums(data * snes.SLOT_COUNT + tail)


def _ds_only(raw: bytes) -> Counter[int]:
    """Every DS-only item the slot holds, in the bag or worn."""

    slot = ds.extract_slots(raw)[0].data
    held = Counter(
        {item["item_id"]: item["count"] for item in inspect_inventory(slot, "ds-raw")["ds_only"]}
    )
    for index in range(len(ds.CHARACTER_NAMES)):
        block = ds.STATUS_BLOCK_OFFSET + index * ds.STATUS_BLOCK_SIZE
        for part, offset in _GEAR.items():
            item = int.from_bytes(slot[block + offset : block + offset + 2], "little")
            if ds_exclusive(item, part):
                held[item] += 1
    return held


def _round_trip(ds_raw: bytes) -> bytes:
    exported = DsToSnesDirection().execute_conversion(
        source_bytes=ds_raw,
        source_slot=0,
        target_bytes=_snes_template(),
        target_slot=0,
        profile=get_write_target_profile(),
        policy=compatible_policy(),
    )
    assert exported.output_bytes is not None
    returned = SnesToDsDirection().execute_conversion(
        source_bytes=exported.output_bytes,
        source_slot=0,
        target_bytes=ds_raw,
        target_slot=0,
        profile=get_target_profile(),
        policy=compatible_policy(),
        sidecar_entries=exported.report.sidecar_captures,
        sidecar_story=exported.export_story,
    )
    assert returned.output_bytes is not None
    return returned.output_bytes


@pytest.mark.parametrize("path", [_CELL, _RECOVERED_ON_DS], ids=["cell", "recovered-on-ds"])
def test_repeated_round_trips_keep_ds_only_gear_counts(path: str) -> None:
    """Release review R2-01: after a restore on DS each trip added the stash pieces to the
    bag again. Neither the cell save nor the recovered save may gain or lose DS-only gear."""

    original = _file(path)
    current = original
    for _ in range(3):
        current = _round_trip(current)
        assert _ds_only(current) == _ds_only(original)
