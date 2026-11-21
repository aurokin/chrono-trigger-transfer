"""Player signals for the design-round-eight engine reproductions."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import cast

import pytest

from games.chrono_trigger.planners.story_saves import patch, save
from games.chrono_trigger.test_snes_japanese import japanese_save
from saveconv import cli_player, player_summary, web
from saveconv.games.chrono_trigger.adapters import snes
from test_web import _selected  # pyright: ignore[reportPrivateUsage]


def _summary(result: dict[str, object]) -> dict[str, object]:
    assert result["ok"], result
    return cast(dict[str, object], result["summary"])


def test_area_save_point_is_refused_during_inspection_and_conversion() -> None:
    source = save("ds-raw", 0, {0x1CF: 0x80}, map_id=0x1F8)
    slot = cast(list[dict[str, object]], web.inspect(source.raw, "sanctum.sav")["slots"])[0]
    admission = cast(dict[str, object], slot["campaignSource"])
    assert admission["ok"] is False and admission["kind"] == "ds_only_area"
    result = web.convert(
        _selected(source.raw, "ds-raw"), _selected(save("snes-raw", 0).raw, "snes-raw")
    )
    assert result["kind"] == "ds_only_area"
    assert result["error"] == cli_player.area_refusal(str(result["detail"]))
    assert slot["keepStorySource"] == {"ok": True, "problems": []}
    refusal = cast(dict[str, object], result["refusal"])
    assert admission["nextStep"] == refusal["nextStep"]
    # The page previews before converting, so a preview must refuse the same way.
    preview = web.convert(
        _selected(source.raw, "ds-raw"),
        _selected(save("snes-raw", 0).raw, "snes-raw"),
        preview=True,
    )
    assert preview["refusal"] == refusal and preview["kind"] == "ds_only_area"


def test_bag_refusal_counts_every_entry_and_retains_technical_detail() -> None:
    source = patch(save("ds-raw", 0), {0x800 + i * 4: 1 for i in range(9)})
    slot = cast(list[dict[str, object]], web.inspect(source.raw, "bad-bag.sav")["slots"])[0]
    admission = cast(dict[str, object], slot["campaignSource"])
    assert admission["count"] == 9 and len(cast(list[str], admission["problems"])) == 1
    result = web.convert(
        _selected(source.raw, "ds-raw"), _selected(save("snes-raw", 0).raw, "snes-raw")
    )
    assert result["kind"] == "damaged_bag" and result["count"] == 9
    assert result["error"] == cli_player.damaged_bag_message(9)
    assert "inventory" in str(result["detail"])


@pytest.mark.parametrize(
    "reason,expected",
    [
        ("sidecar describes a ds-raw export", "other conversion direction"),
        ("sidecar restores ds-raw values", "other conversion direction"),
        ("sidecar describes exported slot 3", "different save or slot"),
        ("source is not a continuation of the export", "different save or slot"),
        ("below the exported 3600; the sidecar was written during a New Game+ cycle",
         "started another New Game+"),
        ("sidecar records no lineage markers", "play history"),
        ("sidecar schema must be x", "not a readable restoration file"),
    ],
)
def test_restoration_reason_is_plain(reason: str, expected: str) -> None:
    assert expected in cli_player.restoration_reason(reason)
    assert expected in cli_player.explain_failure(
        f"Restoration file wrong.json cannot be used: {reason}"
    )


def test_uploaded_restoration_error_names_the_upload() -> None:
    result = web.convert(
        _selected(save("snes-raw", 0).raw, "snes-raw"),
        _selected(save("ds-raw", 0).raw, "ds-raw"),
        {"bytes": b"{}", "filename": "my-return.json"},
    )
    assert result["kind"] == "restoration_file" and result["filename"] == "my-return.json"
    assert "my-return.json" in str(result["error"])
    assert "/tmp/" not in str(result["error"]) and "--sidecar-in" not in str(result["error"])
    assert "schema" not in str(result["error"])
    assert "--sidecar-in" not in str(result["detail"])
    assert "saveconv-web-" not in str(result["detail"])


def test_keep_story_routes_deliberate_tech_key_and_party_preservation_to_kept() -> None:
    result = web.convert(
        _selected(save("snes-raw", 0).raw, "snes-raw"),
        _selected(save("ds-raw", 0).raw, "ds-raw"),
        keepDestinationStory=True,
    )
    summary = _summary(result)
    losses = cast(list[dict[str, object]], summary["losses"])
    kept = cast(list[dict[str, object]], summary["kept"])
    assert len(kept) == 1 and "settings" in str(kept[0]["what"])
    assert all("retained because" not in str(entry["detail"]) for entry in losses)


@pytest.mark.parametrize(
    "name,japanese,expected",
    [
        ("いロノ", False, True),
        ("いロノ", True, False),
        ("123", False, False),
    ],
    ids=["kana-latin-slot", "kana-japanese-slot", "digits-latin-slot"],
)
def test_kana_signal_uses_actual_source_names_and_destination_language(
    name: str,
    japanese: bool,
    expected: bool,
) -> None:
    raw = bytearray(japanese_save(name=name))
    if name == "123":
        for index in range(8):
            start = snes.NAME_AREA_OFFSET + index * 6
            raw[start : start + 6] = snes.encode_snes_name(name, version="japan")
    source: web.SelectedFile = {
        **_selected(snes.write_snes_checksums(bytes(raw)), "snes-raw"),
        "version": "japan",
    }
    target = patch(
        save("ds-raw", 0), {0x2208: 0 if japanese else 1, 0x2209: 0, 0x220A: 0, 0x220B: 0}
    )
    destination: web.SelectedFile = {
        **_selected(target.raw, "ds-raw"),
        "version": "japan" if japanese else "usa",
    }
    summary = _summary(web.convert(source, destination))
    assert summary["dsVersionRequiredForKana"] is expected
    check = cast(list[dict[str, object]], web.inspect(target.raw, "ds.sav")["slots"])[0][
        "versionCheck"
    ]
    assert "dsVersionRequiredForKana" not in cast(dict[str, object], check)


def test_completion_signal_is_boolean_with_browser_text() -> None:
    source = save("ds-raw", 0, {0x1CF: 0x10})
    target = bytearray(save("snes-raw", 0).raw)
    target[0x1FE2] = 0
    summary = _summary(
        web.convert(_selected(source.raw, "ds-raw"), _selected(bytes(target), "snes-raw"))
    )
    assert summary["newGamePlusNotCarried"] is True
    assert "You can carry" in str(summary["newGamePlusNotCarriedText"])


@pytest.mark.parametrize(
    "case,path",
    [
        (
            "area",
            "runtime-probe/audit-20261115/play-dsonly2/used-01/frozen/sanctum-village-saved.sav",
        ),
        ("bag", "saves/chrono-trigger-ds/public-candidates/gamefaqs/chrono-trigger.18394.raw.sav"),
        ("tech", "runtime-probe/audit-20261115/fix-core3/frog-ds/frozen/native-at-point.sav"),
        ("late", "saves/chrono-trigger-ds/public-candidates/gamefaqs/chrono-trigger.22851.raw.sav"),
    ],
    ids=["sanctum", "damaged-bag", "frog-tech", "late-items"],
)
def test_designer_reproductions(case: str, path: str) -> None:
    local = Path(os.environ.get("SAVECONV_LOCAL_DATA", "local-data"))
    source = local / path
    target = local / "runtime-probe/fair-history-20260927/snes-runtime/baseline.srm"
    if not source.exists() or not target.exists():
        pytest.skip("private design reproduction absent")
    result = web.convert(
        _selected(source.read_bytes(), "ds-raw"), _selected(target.read_bytes(), "snes-raw")
    )
    if case == "area":
        assert result["kind"] == "ds_only_area" and "Leave the area" in str(result["error"])
    elif case == "bag":
        assert result["kind"] == "damaged_bag" and result["count"] == 173
    elif case == "tech":
        assert any(
            "Frog's technique data is unusual" in str(entry["text"])
            for entry in cast(list[dict[str, object]], _summary(result)["warnings"])
        )
    else:
        losses = cast(list[dict[str, object]], _summary(result)["losses"])
        assert any(entry["kind"] == "ds_only_item" and entry.get("items") for entry in losses)
        json.dumps(losses)


def test_structured_losses_preserve_item_quantities_without_parsing_reasons() -> None:
    # Text is deliberately unstructured: the native field/value are authoritative.
    report: dict[str, object] = {
        "outcome_summary": {"transferred": []},
        "meta": {"target_profile": "chrono_trigger.snes.campaign"},
        "sidecar": {"input": None},
        "warnings": [],
        "losses": [
            {
                "field": "canonical.inventory.ds_only[0x201B]",
                "source_value": 2,
                "reason": "cannot carry",
            },
            {
                "field": "canonical.inventory.key_item[0x5001]",
                "source_value": {"count": 3},
                "reason": "key items follow preserved DS template story state",
            },
            {
                "field": "canonical.characters.Crono.equipment.weapon",
                "source_value": 96,
                "reason": "cannot carry",
            },
            {"field": "canonical.techs.counts", "reason": "retained because story differs"},
            {"field": "canonical.party.active", "reason": "story kept"},
        ],
        "preserved_target_features": [
            {"field": "canonical.ds_history", "reason": "The output inherits DS records"},
            {"field": "canonical.ds_history", "reason": "The output inherits DS records"},
            {"field": "canonical.inventory.ds_only", "reason": "template-exclusive items"},
            {"field": "canonical.progress.timer", "reason": "unrelated detail"},
        ],
        "assumptions": [
            {"reason": "DS unlock rule: derived from Black Omen"},
            {"reason": "other derivation"},
        ],
        "issues": [
            {
                "severity": "warning",
                "message": "Frog's technique data is unusual in this save; it is carried as it is",
            },
            {"severity": "warning", "classification": "lossy", "message": "cannot carry"},
            {"severity": "info", "message": "other"},
        ],
    }
    summary = player_summary.summarize(report, False)  # pyright: ignore[reportPrivateUsage]
    losses = cast(list[dict[str, object]], summary["losses"])
    assert losses[0]["items"] == [{"id": 8219, "name": "Master's Crown", "count": 2}]
    assert losses[1]["items"] == [{"id": 96, "name": "Dreamseeker", "count": 1}]
    assert len(cast(list[object], summary["warnings"])) == 1
    assert "Frog" in str(summary["warnings"])
    assert "Black Omen" in str(summary["notes"])
    assert "DS-only bag items stay" in str(summary["kept"])
