"""Version-declared native JP SFC corpus: differential state and real name round trips."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Literal, cast

import pytest

from games.chrono_trigger.test_campaign_differential import (
    _assert_carries,  # pyright: ignore[reportPrivateUsage]
    _assert_vehicles,  # pyright: ignore[reportPrivateUsage]
)
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.core.sidecars.document import build_sidecar_document, parse_sidecar_document
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.corpus import CorpusPoint, load_corpus
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirection,
    get_write_target_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesToDsDirection,
    get_target_profile,
)
from saveconv.games.chrono_trigger.story_state import extract_story_record

_REPO = Path(__file__).resolve().parents[3]
_LOCAL = Path(os.environ.get("SAVECONV_LOCAL_DATA", _REPO / "local-data"))
_MANIFEST = _REPO / "data/snes_japan_corpus.json"
_CORPUS = load_corpus(_MANIFEST)
_REGIONS = {
    p["id"]: p["ds_version"]
    for p in json.loads(_MANIFEST.read_text(encoding="utf-8"))["points"]
}
_RESIDUALS = {
    p["id"]: p["native_event_differences"]
    for p in json.loads(
        (_REPO / "data/snes_japan_validation.json").read_text(encoding="utf-8")
    )["t1"]["native_pair_event_residuals"]
}


@pytest.mark.parametrize("point", _CORPUS.points, ids=lambda p: p.id)
def test_native_pair_event_residuals_match_the_classified_record(point: CorpusPoint) -> None:
    snes_raw, ds_raw = point.snes.file(_LOCAL), point.ds.file(_LOCAL)
    if snes_raw is None or ds_raw is None:
        pytest.skip("private Japanese SFC corpus absent")
    snes_story = extract_story_record(point.snes.slot_bytes(snes_raw), "snes-raw")
    ds_story = extract_story_record(point.ds.slot_bytes(ds_raw), "ds-raw")
    assert snes_story.events[0] == ds_story.events[0] == point.counter
    assert [
        f"0x{index:03X}"
        for index, (left, right) in enumerate(zip(snes_story.events, ds_story.events, strict=True))
        if left != right
    ] == _RESIDUALS[point.id]


@pytest.mark.parametrize("point", _CORPUS.points, ids=lambda p: p.id)
@pytest.mark.parametrize("forward", [False, True], ids=["ds-to-sfc", "sfc-to-ds"])
def test_native_version_pairs_carry_owned_story_and_vehicles(
    point: CorpusPoint, forward: bool
) -> None:
    source, target = (point.snes, point.ds) if forward else (point.ds, point.snes)
    raw, template = source.file(_LOCAL), target.file(_LOCAL)
    if raw is None or template is None:
        pytest.skip("private Japanese SFC corpus absent")
    if forward:
        execution = SnesToDsDirection(
            snes_version="japan",
            ds_version=cast(Literal["usa", "europe", "japan"], _REGIONS[point.id]),
        ).execute_conversion(
            source_bytes=raw,
            source_slot=source.slot - 1,
            target_bytes=template,
            target_slot=target.slot - 1,
            profile=get_target_profile(),
            policy=compatible_policy(),
        )
    else:
        execution = DsToSnesDirection(snes_version="japan").execute_conversion(
            source_bytes=raw,
            source_slot=source.slot - 1,
            target_bytes=template,
            target_slot=target.slot - 1,
            profile=get_write_target_profile(),
            policy=compatible_policy(),
        )
    assert execution.output_bytes is not None
    output = target.slot_bytes(execution.output_bytes)
    native = source.slot_bytes(raw)
    _assert_carries(
        extract_story_record(output, target.platform), extract_story_record(native, source.platform)
    )
    _assert_vehicles(native if forward else output, output if forward else native)
    before, after = (
        (ds.extract_slots(template), ds.extract_slots(execution.output_bytes))
        if forward
        else (snes.extract_slots(template), snes.extract_slots(execution.output_bytes))
    )
    assert all(
        a.data == b.data
        for index, (a, b) in enumerate(zip(before, after, strict=True))
        if index != target.slot - 1
    )


def _kana_native() -> bytes:
    manifest = json.loads(_MANIFEST.read_text(encoding="utf-8"))
    entry = next(p["snes"] for p in manifest["native_sources"] if p["id"] == "kana03")
    path = _LOCAL / Path(entry["path"]).relative_to("local-data")
    if not path.exists():
        pytest.skip("independent native JP SFC opening absent")
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == entry["sha256"]
    decoded = snes.decode_slot_names(snes.extract_slots(raw)[0].data, version="japan")
    assert decoded == ("いロノ", "マール", "ぱ", "ロボ", "カエル", "エイラ", "魔王", "シルバード")
    return raw


@pytest.mark.parametrize("region", ["usa", "japan"])
def test_independent_native_kana_returns_all_48_bytes(region: str) -> None:
    source = _kana_native()
    ds_corpus = load_corpus(_REPO / "data/sample_corpus.json")
    template = next(
        p.ds for p in ds_corpus.points if p.id == ("fair_pre" if region == "usa" else "jp_kana03")
    ).file(_LOCAL)
    assert template is not None
    exported = SnesToDsDirection(
        snes_version="japan", ds_version=cast(Literal["usa", "japan"], region)
    ).execute_conversion(
        source_bytes=source,
        source_slot=0,
        target_bytes=template,
        target_slot=0,
        profile=get_target_profile(),
        policy=compatible_policy(),
    )
    assert exported.output_bytes is not None
    sidecar = parse_sidecar_document(
        build_sidecar_document(
            exported.report.meta,
            exported.report.sidecar_captures,
            exported.export_lineage,
            exported.export_story,
        ).to_dict()
    )
    # The seeded JP template has different native name bytes, so this proves restoration.
    back_template = _CORPUS.points[0].snes.file(_LOCAL)
    assert back_template is not None
    returned = DsToSnesDirection(snes_version="japan").execute_conversion(
        source_bytes=exported.output_bytes,
        source_slot=0,
        target_bytes=back_template,
        target_slot=0,
        profile=get_write_target_profile(),
        policy=compatible_policy(),
        sidecar_entries=sidecar.entries,
    )
    assert returned.output_bytes is not None
    assert returned.output_bytes[0x5B0:0x5E0] == source[0x5B0:0x5E0]
