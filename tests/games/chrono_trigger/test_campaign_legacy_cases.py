"""The campaign profiles carry every input the per-step story and checkpoint profiles were
validated on (milestone M7, plans/project-completion.md).

Each recorded transport case of a legacy profile (story history and crossing, the Tata,
summit and Hero Medal returns, Cathedral and rescue checkpoints, cat/candy, Silver Points
and household) converts under the campaign profile of its direction. The output carries the
source's story record and the case's recorded ordinary counts. Cases skip when their private
payloads are absent. The manifests of the retired story profiles live in ``data/archive/``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import cast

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
from saveconv.games.chrono_trigger.inventory_state import inspect_inventory
from saveconv.games.chrono_trigger.planners.campaign_story import carried_mask
from saveconv.games.chrono_trigger.story_state import (
    EXCLUDED_EVENTS,
    StoryFormat,
    extract_story_record,
)

_REPO = Path(__file__).resolve().parents[3]
_LOCAL_DATA = Path(os.environ.get("SAVECONV_LOCAL_DATA", _REPO / "local-data"))
_LEGACY = ("story_", "cathedral", "rescue", "cat_candy", "silver_points", "household")
_MAGIC = 0x1E0


def _cases() -> list[dict[str, object]]:
    cases: list[dict[str, object]] = []
    manifests = [
        *(_REPO / "data").glob("*_transport_cases.json"),
        *(_REPO / "data/archive").glob("*_transport_cases.json"),
    ]
    for manifest in sorted(manifests, key=lambda path: path.name):
        document = cast(
            dict[str, list[dict[str, object]]], json.loads(manifest.read_text(encoding="utf-8"))
        )
        cases.extend(
            case
            for case in document["cases"]
            if any(key in str(case["profile"]) for key in _LEGACY)
        )
    return cases


_CASES = _cases()


def _file(entry: object) -> tuple[bytes, int]:
    record = cast(dict[str, object], entry)
    path = _LOCAL_DATA / Path(str(record["path"])).relative_to("local-data")
    if not path.exists():
        pytest.skip(f"local data absent: {record['path']}")
    return path.read_bytes(), cast(int, record["slot"]) - 1


def _all_slots(raw: bytes, slot: int) -> bytes:
    data = snes.extract_slots(raw)[slot].data
    filled = bytearray(raw)
    for index in range(snes.SLOT_COUNT):
        filled[index * snes.SLOT_SIZE : (index + 1) * snes.SLOT_SIZE] = data
    return snes.write_snes_checksums(bytes(filled))


@pytest.mark.parametrize("case", _CASES, ids=[str(case["id"]) for case in _CASES])
def test_legacy_case_converts_under_the_campaign_profile(case: dict[str, object]) -> None:
    source_raw, source_slot = _file(case["source"])
    template_raw, template_slot = _file(case["template"])
    to_ds = case["direction"] == "snes-to-ds"
    source_format: StoryFormat = "snes-raw" if to_ds else "ds-raw"
    target_format: StoryFormat = "ds-raw" if to_ds else "snes-raw"
    if to_ds:
        execution = SnesToDsDirection().execute_conversion(
            source_bytes=source_raw,
            source_slot=source_slot,
            target_bytes=template_raw,
            target_slot=template_slot,
            profile=get_target_profile("chrono_trigger.ds.campaign_experimental"),
            policy=compatible_policy(),
            output_wrapper="raw",
            input_wrapper_hint="ds-raw",
        )
        source_bytes = snes.extract_slots(source_raw)[source_slot].data
    else:
        execution = DsToSnesDirection().execute_conversion(
            source_bytes=source_raw,
            source_slot=source_slot,
            target_bytes=_all_slots(template_raw, template_slot),
            target_slot=template_slot,
            profile=get_write_target_profile("chrono_trigger.snes.campaign_experimental"),
            policy=compatible_policy(),
        )
        source_bytes = ds.extract_slots(source_raw)[source_slot].data

    assert [i.message for i in execution.plan.issues if i.severity == "error"] == []
    assert execution.output_bytes is not None
    extract = ds.extract_slots if to_ds else snes.extract_slots
    output = extract(execution.output_bytes)[template_slot].data
    record = extract_story_record(output, target_format)
    source = extract_story_record(source_bytes, source_format)
    assert [
        index
        for index in range(512)
        if index not in EXCLUDED_EVENTS
        and (record.events[index] ^ source.events[index])
        & carried_mask(index)
        & (0x7F if index == _MAGIC else 0xFF)
    ] == []
    assert (record.locations, record.roster, record.joined, record.keys) == (
        source.locations,
        source.roster,
        source.joined,
        source.keys,
    )
    expected = cast(dict[str, int] | None, case.get("expected_ordinary_counts"))
    if expected is not None:
        counts = {
            str(item["item_id"]): item["count"]
            for item in inspect_inventory(output, target_format)["ordinary"]
        }
        assert counts == expected
