"""Native USA/EU French names: decoding, reported SNES fallback and exact return."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import pytest

from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.core.sidecars.document import build_sidecar_document, parse_sidecar_document
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.adapters.identity import VERSION_WARNING_PREFIX
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirection,
    get_write_target_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesToDsDirection,
    get_target_profile,
)

_REPO = Path(__file__).resolve().parents[3]
_LOCAL = Path(os.environ.get("SAVECONV_LOCAL_DATA", _REPO / "local-data"))


def _native(region: str) -> bytes:
    evidence_path = _REPO / "data/ds_french_name_validation.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    case = next(case for case in evidence["native_saves"] if case["region"] == region)
    path = _LOCAL / Path(case["path"]).relative_to("local-data")
    if not path.exists():
        pytest.skip(f"native French evidence absent: {path}")
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == case["sha256"]
    adapter = ds.DsSaveAdapter()
    source = adapter.extract_ir(adapter.parse(raw), 0)
    assert source.canonical["names"]["characters"]["Crono"] == (
        "\uff23\uff48\uff52\uff4f\uff4e\uff4f"
    )
    assert source.canonical["names"]["characters"]["Lucca"] == "éèêëœç"
    assert source.confidence["canonical.names"] == "confirmed"
    assert not any(w.startswith(VERSION_WARNING_PREFIX) for w in source.meta["warnings"])
    return raw


def _snes_template() -> bytes:
    template_path = _LOCAL / "runtime-probe/fair-history-20260927/snes-runtime/baseline.srm"
    prepared = bytearray(template_path.read_bytes())
    native_snes = snes.extract_slots(bytes(prepared))[0].data
    for index in range(snes.SLOT_COUNT):
        prepared[index * snes.SLOT_SIZE:(index + 1) * snes.SLOT_SIZE] = native_snes
    return snes.write_snes_checksums(bytes(prepared))


@pytest.mark.parametrize("region", ["eu", "usa"])
def test_native_french_names_return_exactly_through_campaign_sidecar(region: str) -> None:
    raw, template = _native(region), _snes_template()
    original_target = snes.SnesSaveAdapter().extract_ir(snes.SnesSaveAdapter().parse(template), 0)
    exported = DsToSnesDirection().execute_conversion(
        source_bytes=raw, source_slot=0, target_bytes=template, target_slot=0,
        profile=get_write_target_profile("chrono_trigger.snes.campaign"),
        policy=compatible_policy(),
    )
    assert exported.output_bytes is not None
    snes_ir = snes.SnesSaveAdapter().extract_ir(
        snes.SnesSaveAdapter().parse(exported.output_bytes), 0
    )
    for name in ("Crono", "Lucca"):
        assert snes_ir.canonical["names"]["characters"][name] == (
            original_target.canonical["names"]["characters"][name]
        )
        loss = next(loss for loss in exported.report.losses
                    if loss.field == f"canonical.names.characters.{name}")
        assert "keeping destination name" in loss.reason
    document = build_sidecar_document(
        exported.report.meta, exported.report.sidecar_captures, exported.export_lineage,
        exported.export_story,
    )
    sidecar = parse_sidecar_document(json.loads(json.dumps(document.to_dict())))
    early_ds = (_LOCAL / "runtime-probe/fair-history-20260927/ds-runtime/native-pre-fair.sav")
    returned = SnesToDsDirection().execute_conversion(
        source_bytes=exported.output_bytes, source_slot=0,
        target_bytes=early_ds.read_bytes(), target_slot=0,
        profile=get_target_profile("chrono_trigger.ds.campaign"), policy=compatible_policy(),
        sidecar_entries=sidecar.entries,
    )
    assert returned.output_bytes is not None
    native_slot = ds.extract_slots(raw)[0].data
    output_slot = ds.extract_slots(returned.output_bytes)[0].data
    assert output_slot[ds.NAME_OFFSET:ds.NAME_OFFSET + 128] == (
        native_slot[ds.NAME_OFFSET:ds.NAME_OFFSET + 128]
    )
    assert not any(issue.severity == "error" for issue in returned.report.issues)
