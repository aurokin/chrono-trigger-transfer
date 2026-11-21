"""Browser contract, byte parity with the CLI, and explicit-sidecar return trips."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import cast

import pytest

from games.chrono_trigger.planners.story_saves import patch, save, slot_base
from games.chrono_trigger.test_snes_japanese import japanese_save
from games.chrono_trigger.test_title_unlock import fixture as title_fixture
from saveconv import player_summary, web
from saveconv.cli import main
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.adapters.ds_dsv import DsDsvAdapter
from saveconv.games.chrono_trigger.corpus import load_corpus
from saveconv.games.chrono_trigger.story_state import StoryFormat


def _selected(raw: bytes, fmt: StoryFormat, slot: int = 1) -> web.SelectedFile:
    return {
        "bytes": raw,
        "filename": "adventure.sav" if fmt == "ds-raw" else "adventure.srm",
        "slot": slot,
        "version": "usa",
    }


def _artifact(result: dict[str, object], key: str) -> web.Artifact:
    return cast(web.Artifact, result["outputArtifact" if key == "output" else key])


def test_inspect_ignores_the_title_gate_of_a_file_without_a_saved_game() -> None:
    # A blank SNES save some emulators fill with 0xFF: the gate byte is set, but no checksum
    # covers it and no slot holds a game.
    result = web.inspect(b"\xff" * 0x2000, "blank.srm")
    assert result["ok"] is True
    assert result["titleNewGamePlusUnlocked"] is False
    slots = cast(list[dict[str, object]], result["slots"])
    assert [slot["state"] for slot in slots] == ["invalid"] * 3


@pytest.mark.parametrize("fmt", ["snes-raw", "ds-raw"])
def test_inspect_saved_custom_names_and_independent_title_gate(fmt: StoryFormat) -> None:
    original = save(fmt, 0, {0x1CF: 0x10})
    raw = bytearray(original.raw)
    raw[0x7859 if fmt == "ds-raw" else 0x1FE2] = 1
    result = web.inspect(bytes(raw), "anything")
    assert result["ok"] is True
    assert result["platform"] == fmt.removesuffix("-raw")
    assert result["titleNewGamePlusUnlocked"] is True
    slots = cast(list[dict[str, object]], result["slots"])
    assert [slot["index"] for slot in slots] == [1, 2, 3]
    assert slots[0]["party"] == ["Hero", "Hero", "Hero"]
    assert slots[0]["leaderLevel"] == 5
    assert slots[0]["counter"] == "0x21"
    assert slots[0]["chapter"] is None
    assert slots[0]["location"] == "world"
    assert slots[0]["newGamePlus"] is True
    assert slots[0]["finishedGame"] is True
    assert slots[0]["campaignSource"] == {"ok": True, "problems": []}
    assert slots[0]["keepStorySource"] == {"ok": True, "problems": []}
    assert cast(dict[str, object], slots[0]["versionCheck"])["ok"] is True
    json.dumps(result)


@pytest.mark.parametrize("fmt", ["snes-raw", "ds-raw"])
def test_inspect_empty_damaged_and_field_slots(fmt: StoryFormat) -> None:
    raw = bytearray(save(fmt, 0).raw)
    base = slot_base(fmt, 1)
    size = ds.SLOT_SIZE if fmt == "ds-raw" else snes.SLOT_SIZE
    raw[base : base + size] = bytes(size)
    result = web.inspect(bytes(raw), "save")
    slots = cast(list[dict[str, object]], result["slots"])
    assert slots[1]["state"] == "empty"
    assert slots[1]["versionCheck"] == {"ok": None, "problems": [], "detail": None, "signals": []}
    raw[slot_base(fmt, 0) + 9] ^= 1
    damaged = cast(list[dict[str, object]], web.inspect(bytes(raw), "save")["slots"])
    assert damaged[0]["state"] == "invalid"
    assert damaged[0]["versionCheck"] == {"ok": None, "problems": [], "detail": None, "signals": []}
    assert (
        damaged[0]["keepStorySource"]
        == damaged[0]["campaignSource"]
        == {
            "ok": False,
            "problems": ["No usable save in this slot (never saved, or unreadable)."],
        }
    )
    field = save(fmt, 0, {0x1CF: 0x80}, map_id=0x47)
    slots = cast(list[dict[str, object]], web.inspect(field.raw, "save")["slots"])
    assert slots[0]["location"] == "save point"


def test_ds_unused_native_marker_and_invalid_record() -> None:
    raw = bytearray(save("ds-raw", 0).raw)
    raw[ds.SLOT_BASE + 4 : ds.SLOT_BASE + 0x24] = ds.UNUSED_SLOT_MARKER_BYTES
    assert (
        cast(list[dict[str, object]], web.inspect(bytes(raw), "x")["slots"])[0]["state"] == "empty"
    )
    raw[ds.SLOT_BASE + 4] = 0
    raw_bytes = ds.write_ds_slot_checksum(bytes(raw), 0)
    assert (
        cast(list[dict[str, object]], web.inspect(raw_bytes, "x")["slots"])[0]["state"] == "invalid"
    )


@pytest.mark.parametrize("fmt", ["snes-raw", "ds-raw"])
@pytest.mark.parametrize("name_index", range(8), ids=[*snes.CHARACTER_NAMES, "Epoch"])
def test_inspect_version_check_reads_every_name_in_each_slot(
    fmt: StoryFormat, name_index: int
) -> None:
    original = save(fmt, 1, roster=bytes((0, *([0x80] * 8))))
    start, stride, value = (ds.NAME_OFFSET, 16, 0x81) if fmt == "ds-raw" else (0x5B0, 6, 0x80)
    changed = patch(
        original, {start + name_index * stride: value, start + name_index * stride + 1: 0}
    )
    slots = cast(
        list[dict[str, object]], web.inspect(changed.raw, "save", snesVersion="usa")["slots"]
    )
    check = cast(dict[str, object], slots[1]["versionCheck"])
    assert check["ok"] is False
    assert check["problems"] and "Some names cannot be read" in str(check["problems"])
    assert "Some names cannot be read" in str(check["detail"])
    assert "names cannot be read" in str(check["detail"])
    if name_index:
        assert slots[1]["party"] == ["Hero"]
    before = cast(
        list[dict[str, object]], web.inspect(original.raw, "save", snesVersion="usa")["slots"]
    )
    assert slots[0]["versionCheck"] == before[0]["versionCheck"]
    assert slots[2]["versionCheck"] == before[2]["versionCheck"]


def test_japanese_names_flagged_even_when_active_party_looks_latin() -> None:
    raw = bytearray(japanese_save(name="いロノ"))
    raw[snes.PARTY_OFFSET : snes.PARTY_OFFSET + 9] = bytes((0, *([0x80] * 8)))
    source = snes.write_snes_checksums(bytes(raw))
    # With no version chosen, names that read only as Japanese decide the version.
    detected = cast(list[dict[str, object]], web.inspect(source, "jp.srm")["slots"])[0]
    assert detected["party"] == ["いロノ"]
    detected_check = cast(dict[str, object], detected["versionCheck"])
    assert detected_check["ok"] is True and detected_check["detected"] is True
    assert detected_check["usedVersion"] == "japan"
    wrong = cast(
        list[dict[str, object]], web.inspect(source, "jp.srm", snesVersion="usa")["slots"]
    )[0]
    assert wrong["party"] == ["N!a"]
    check = cast(dict[str, object], wrong["versionCheck"])
    assert check["ok"] is False
    assert "choose Japan" in str(check["problems"])
    assert "Some names cannot be read" in str(check["detail"])
    correct = cast(
        list[dict[str, object]], web.inspect(source, "jp.srm", snesVersion="japan")["slots"]
    )[0]
    assert cast(dict[str, object], correct["versionCheck"])["suggestedVersion"] == "japan"
    usa = patch(save("snes-raw", 0), {snes.NAME_AREA_OFFSET: 0x13})
    wrong_japan = cast(
        list[dict[str, object]], web.inspect(usa.raw, "usa.srm", snesVersion="japan")["slots"]
    )[0]
    assert "choose USA" in str(cast(dict[str, object], wrong_japan["versionCheck"])["problems"])


@pytest.mark.parametrize(
    ("manifest", "version"),
    [("sample_corpus.json", "usa"), ("snes_japan_corpus.json", "japan")],
)
def test_inspect_whole_corpus_has_no_version_problems(
    manifest: str, version: snes.SnesVersion
) -> None:
    repo = Path(__file__).resolve().parents[1]
    local = Path(os.environ.get("SAVECONV_LOCAL_DATA", repo / "local-data"))
    corpus = load_corpus(repo / "data" / manifest)
    records = [record for point in corpus.points for record in (point.snes, point.ds)]
    records.extend(record for _, _, record in corpus.unpaired)
    checked = 0
    for record in records:
        raw = record.file(local)
        if raw is None:
            continue
        result = web.inspect(raw, record.path, snesVersion=version)
        assert result["ok"] is True, record.path
        slot = cast(list[dict[str, object]], result["slots"])[record.slot - 1]
        assert slot["state"] == "saved", (record.path, record.slot)
        check = cast(dict[str, object], slot["versionCheck"])
        assert check["ok"] is True and check["signals"] == [], (record.path, check)
        checked += 1
    if not checked:
        pytest.skip("private native corpus unavailable")
    assert checked == len(records)


@pytest.mark.parametrize("reverse", [False, True])
def test_name_refusals_have_actionable_message_and_separate_detail(reverse: bool) -> None:
    if reverse:
        bad = patch(save("ds-raw", 0), {ds.NAME_OFFSET: 0x81, ds.NAME_OFFSET + 1: 0})
        source = _selected(bad.raw, "ds-raw")
        target = _selected(japanese_save(), "snes-raw")
        target["version"] = "japan"
    else:
        source = _selected(japanese_save(name="いロノ"), "snes-raw")
        bad = patch(save("ds-raw", 0), {ds.NAME_OFFSET: 0x81, ds.NAME_OFFSET + 1: 0})
        target = _selected(bad.raw, "ds-raw")
    result = web.convert(source, target)
    assert result["ok"] is False
    if reverse:
        assert result["error"] == (
            "The names in this DS save could not be read. Check that it is an in-game "
            "save from a supported DS version and try again."
        )
        assert "DS names contain invalid Shift_JIS" in str(result["detail"])
    else:
        assert result["error"] == (
            "The names in this save look like they are from the Japanese Super Famicom "
            "version. Choose 'Japan · Super Famicom' for this file and try again."
        )
        assert "Choose --snes-version japan" in str(result["detail"])
        source["version"] = "japan"
        assert web.convert(source, _selected(save("ds-raw", 0).raw, "ds-raw"))["ok"] is True
    assert "names" in str(result["detail"])
    if reverse:
        assert "The names in this DS save could not be read" in str(result["detail"])


def test_empty_party_and_capped_timer() -> None:
    raw = bytearray(snes.FILE_SIZE)
    raw[snes.SAVE_COUNT_OFFSET] = 1
    raw[snes.PARTY_OFFSET : snes.PARTY_OFFSET + 9] = bytes([0x80] * 9)
    raw[snes.TIME_OFFSET : snes.TIME_OFFSET + snes.TIME_SIZE] = bytes([0xFF] * snes.TIME_SIZE)
    result = web.inspect(snes.write_snes_checksums(bytes(raw)), "x.srm")
    slot = cast(list[dict[str, object]], result["slots"])[0]
    assert slot["party"] == []
    assert slot["leaderLevel"] is None
    assert slot["playtime"] == "99:59"


@pytest.mark.parametrize(
    ("raw", "name"),
    [(b"", "bad"), (bytes(8192), "broken.dsv"), (bytes(32768), "wrong.sav")],
    # Short IDs: pytest exports the test ID in an environment variable, which
    # Windows limits to 32,767 characters.
    ids=["empty", "zeroed-dsv", "zeroed-sav"],
)
def test_inspect_rejects_non_save(raw: bytes, name: str) -> None:
    assert web.inspect(raw, name)["ok"] is False


@pytest.mark.parametrize(
    "payload",
    [b"x", bytes(snes.FILE_SIZE), bytes(ds.MIN_FILE_SIZE)],
    ids=["one-byte", "snes-sized", "ds-minimum"],
)
def test_dsv_footer_does_not_admit_an_invalid_ds_payload(payload: bytes) -> None:
    wrapped = DsDsvAdapter().wrap(payload)
    assert web.inspect(wrapped, "invalid.dsv")["ok"] is False
    result = web.convert(
        _selected(save("snes-raw", 0).raw, "snes-raw"),
        {"bytes": wrapped, "filename": "invalid.dsv", "slot": 1},
    )
    assert result["ok"] is False
    assert result["output"] is None


def _assert_public_result(result: dict[str, object]) -> None:
    assert result["status"] == "converted" and result["refusal"] is None
    assert cast(dict[str, object], result["output"])["loadSlot"] == 3
    assert str(cast(dict[str, object], result["output"])["loadInstruction"]).startswith(
        "Load slot 3;"
    )
    assert "beside the source" not in str(result["text"])
    assert cast(dict[str, object], result["source"])["slot"] == 1
    assert cast(dict[str, object], result["destination"])["slot"] == 3
    assert cast(dict[str, object], result["restorationFile"])["written"] is True


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("keep_story", [False, True])
def test_convert_matches_cli_and_return_sidecar(
    tmp_path: Path,
    reverse: bool,
    keep_story: bool,
) -> None:
    src: StoryFormat = "ds-raw" if reverse else "snes-raw"
    dst: StoryFormat = "snes-raw" if reverse else "ds-raw"
    source = _selected(save(src, 0).raw, src)
    target = _selected(save(dst, 2).raw, dst, 3)
    before = bytes(target["bytes"])
    result = web.convert(source, target, keepDestinationStory=keep_story)
    assert result["ok"] is True, result
    _assert_public_result(result)
    source_path, target_path = tmp_path / "source", tmp_path / "destination"
    source_path.write_bytes(bytes(source["bytes"]))
    target_path.write_bytes(bytes(target["bytes"]))
    output = tmp_path / "continued"
    report_path = tmp_path / "report.json"
    args = [
        str(source_path),
        str(target_path),
        "--source-slot",
        "1",
        "--destination-slot",
        "3",
        "--out",
        str(output),
        "--report",
        str(report_path),
    ]
    args += ["--snes-version", "usa"]
    if keep_story:
        args += ["--keep-destination-story"]
    assert main(args) == 0
    assert bytes(_artifact(result, "output")["bytes"]) == output.read_bytes()
    assert target["bytes"] == before
    summary = cast(dict[str, object], result["summary"])
    cli_summary = json.loads(report_path.read_text(encoding="utf-8"))["technical"]["playerSummary"]
    browser_report = json.loads(bytes(_artifact(result, "report")["bytes"]))["technical"]
    assert summary["text"] == cli_summary["text"]
    assert summary["text"] == browser_report["playerSummary"]["text"]
    assert summary["sidecarHolds"] == cli_summary["sidecarHolds"]
    assert summary["newGamePlus"] == {
        "requested": False,
        "applied": False,
        "reason": "Not requested.",
    }
    assert cast(dict[str, object], summary["sidecarUsed"])["status"] == "none"
    # The CLI creates restoration files for reverse exports. Use the exact browser artifact.
    if result["sidecar"] is not None:
        sidecar = _artifact(result, "sidecar")
        played = _selected(bytes(_artifact(result, "output")["bytes"]), dst, 3)
        back = web.convert(
            played,
            source,
            sidecar={"bytes": bytes(sidecar["bytes"]), "filename": sidecar["filename"]},
            keepDestinationStory=keep_story,
        )
        assert back["ok"] is True, back
        used = cast(dict[str, object], cast(dict[str, object], back["summary"])["sidecarUsed"])
        assert used["status"] == "applied"
        played_path, sidecar_path = tmp_path / "played", tmp_path / "restoration.json"
        played_path.write_bytes(bytes(_artifact(result, "output")["bytes"]))
        sidecar_path.write_bytes(bytes(sidecar["bytes"]))
        back_path = tmp_path / "returned"
        back_args = [
            str(played_path),
            str(source_path),
            "--source-slot",
            "3",
            "--destination-slot",
            "1",
            "--out",
            str(back_path),
            "--restoration-file",
            str(sidecar_path),
        ]
        if keep_story:
            back_args += ["--keep-destination-story"]
        assert main(back_args) == 0
        assert bytes(_artifact(back, "output")["bytes"]) == back_path.read_bytes()
    transferred = cast(list[str], summary["transferred"])
    assert ("story" in transferred) is not keep_story
    json.dumps(result)


def test_dsv_inspection_and_template_preservation() -> None:
    ds_save = save("ds-raw", 2).raw
    wrapped = DsDsvAdapter().wrap(ds_save)
    assert web.inspect(wrapped, "template.dsv")["wrapper"] == "dsv"
    target = _selected(wrapped, "ds-raw", 3)
    target["filename"] = "template.dsv"
    result = web.convert(_selected(save("snes-raw", 0).raw, "snes-raw"), target)
    assert result["ok"] is True, result
    artifact = _artifact(result, "output")
    assert artifact["filename"] == "template-continued.dsv"
    assert web.inspect(bytes(artifact["bytes"]), artifact["filename"])["wrapper"] == "dsv"
    destination = _selected(save("snes-raw", 0).raw, "snes-raw")
    reverse = web.convert(target, destination)
    raw_reverse = web.convert(_selected(ds_save, "ds-raw", 3), destination)
    assert reverse["ok"] is True, reverse
    assert _artifact(reverse, "output")["bytes"] == _artifact(raw_reverse, "output")["bytes"]


@pytest.mark.parametrize(
    "problem", ["same", "slot", "boolean", "empty", "sidecar", "field", "counter"]
)
def test_conversion_refusals(problem: str) -> None:
    src = _selected(save("snes-raw", 0).raw, "snes-raw")
    dst = _selected(save("ds-raw", 2).raw, "ds-raw", 3)
    sidecar: web.InputFile | None = None
    if problem == "same":
        dst = src
    elif problem in ("slot", "boolean"):
        src["slot"] = 4 if problem == "slot" else True
    elif problem == "empty":
        src["bytes"] = bytes(snes.FILE_SIZE)
    elif problem == "sidecar":
        sidecar = {"bytes": b"{}", "filename": "unrelated.json"}
    elif problem == "field":
        src["bytes"] = save("snes-raw", 0, map_id=0x47).raw
    else:
        src["bytes"] = save("snes-raw", 0, {0: 0xD7}).raw
    result = web.convert(src, dst, sidecar)
    assert result["ok"] is False
    assert result["error"]
    assert result["detail"]
    if problem == "field":
        slot = cast(
            list[dict[str, object]], web.inspect(bytes(src["bytes"]), "field.srm")["slots"]
        )[0]
        assert slot["location"] is None
        assert cast(dict[str, object], slot["campaignSource"])["ok"] is False


def test_conversion_reports_losses_and_name_normalization() -> None:
    original = save("ds-raw", 0)
    original = patch(
        original, {ds.MONEY_OFFSET + i: b for i, b in enumerate((20_000_000).to_bytes(4, "little"))}
    )
    source = _selected(original.raw, "ds-raw")
    target = _selected(save("snes-raw", 2).raw, "snes-raw", 3)
    target["filename"] = "C:\\fakepath\\test.srm"
    result = web.convert(source, target, keepDestinationStory=True)
    assert result["ok"] is True, result
    assert _artifact(result, "output")["filename"] == "test-continued.srm"
    assert "Gold was limited" in str(cast(dict[str, object], result["summary"])["losses"])
    assert web._name("") == "save"  # pyright: ignore[reportPrivateUsage]


@pytest.mark.parametrize(
    ("field", "message"),
    [
        ("ds_only", "DS-only items stay on DS."),
        ("equipment", "Some equipment cannot be used on the destination platform."),
        ("names", "Names that cannot be represented were kept from the destination."),
        ("gold", "Gold was limited to the destination game's maximum."),
        ("save_count", "The save count was limited to the destination game's maximum."),
        ("timer", "Play time was limited to the destination game's maximum."),
        ("inventory", "Some inventory values were adjusted for the destination game."),
        ("other", "A value was adjusted to fit the destination game; see the report for details."),
    ],
)
def test_loss_summary_keeps_technical_detail_separate(field: str, message: str) -> None:
    summary = player_summary.summarize(  # pyright: ignore[reportPrivateUsage]
        {
            "outcome_summary": {"transferred": ["party"]},
            "meta": {"target_profile": "chrono_trigger.ds.default"},
            "sidecar": {"input": {"status": "ignored", "reason": "different slot"}},
            "losses": [{"field": field, "reason": "technical cause"}],
            "warnings": ["technical caution"],
        },
        False,
    )
    loss = cast(list[dict[str, object]], summary["losses"])[0]
    assert loss["what"] == message and loss["detail"] == "technical cause"
    assert loss["field"] == field and loss["kind"]
    assert summary["warnings"] == []
    assert summary["sidecarHolds"] == []
    assert summary["sidecarUsed"] == {"status": "ignored", "reason": "different slot"}


@pytest.mark.parametrize(
    "detail",
    [
        "checksum",
        "marker",
        "wrapper",
        "unknown failure",
        "warning: Version check: source slot 1: "
        "SNES names contain bytes outside the JAPAN name table",
    ],
)
def test_refusal_messages(detail: str) -> None:
    assert web._failure(detail, [])["error"]  # pyright: ignore[reportPrivateUsage]


def test_version_warning_does_not_hide_unrelated_refusal() -> None:
    detail = (
        "warning: Version check: SNES names contain bytes outside the USA name table\n"
        "error: unsupported story counter"
    )
    assert web._refusal(detail) == (  # pyright: ignore[reportPrivateUsage]
        "This story position is beyond the supported adventure."
    )


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("point_index", [0, 25, -1])
def test_real_corpus_inspect_convert_and_explicit_return_sidecar(
    reverse: bool,
    point_index: int,
) -> None:
    repo = Path(__file__).resolve().parents[1]
    point = load_corpus(repo / "data/sample_corpus.json").points[point_index]
    local = Path(os.environ.get("SAVECONV_LOCAL_DATA", repo / "local-data"))
    source_record, target_record = (point.ds, point.snes) if reverse else (point.snes, point.ds)
    source_raw, target_raw = source_record.file(local), target_record.file(local)
    if source_raw is None or target_raw is None:
        pytest.skip("private corpus absent")
    source = _selected(source_raw, source_record.platform, source_record.slot)
    target = _selected(target_raw, target_record.platform, target_record.slot)
    assert web.inspect(source_raw, source["filename"])["ok"] is True
    result = web.convert(source, target)
    assert result["ok"] is True, result
    sidecar = result["sidecar"]
    artifact = _artifact(result, "output")
    back = web.convert(
        _selected(bytes(artifact["bytes"]), target_record.platform, target_record.slot),
        source,
        None
        if sidecar is None
        else {"bytes": bytes(cast(web.Artifact, sidecar)["bytes"]), "filename": "restoration.json"},
    )
    assert back["ok"] is True, back


@pytest.mark.parametrize("fmt", ["snes-raw", "ds-raw"])
@pytest.mark.parametrize("problem", ["field", "counter"])
def test_keep_story_admits_source_without_campaign_story(fmt: StoryFormat, problem: str) -> None:
    source = save(fmt, 0, {0: 0xD7} if problem == "counter" else {}, map_id=0x47)
    target_format: StoryFormat = "snes-raw" if fmt == "ds-raw" else "ds-raw"
    slot = cast(list[dict[str, object]], web.inspect(source.raw, "source")["slots"])[0]
    assert cast(dict[str, object], slot["campaignSource"])["ok"] is False
    assert slot["keepStorySource"] == {"ok": True, "problems": []}
    result = web.convert(
        _selected(source.raw, fmt),
        _selected(save(target_format, 2).raw, target_format, 3),
        keepDestinationStory=True,
    )
    assert result["ok"] is True, result


def test_display_normalization_does_not_change_saved_names() -> None:
    original = save("ds-raw", 0)
    encoded = "Ｍａｒｌｅ".encode("shift_jis")  # noqa: RUF001 — native DS full-width name
    source = patch(original, {0xC98 + i: value for i, value in enumerate(encoded.ljust(16, b"\0"))})
    slot = cast(list[dict[str, object]], web.inspect(source.raw, "source.sav")["slots"])[0]
    assert cast(list[str], slot["party"])[0] == "Marle"
    assert source.ir.canonical["names"]["characters"]["Crono"] == "Ｍａｒｌｅ"  # noqa: RUF001


@pytest.mark.parametrize("entries", [1, 3])
def test_restoration_description_comes_from_actual_captures(entries: int) -> None:
    original = save("ds-raw", 0)
    source = patch(
        original,
        {
            **{
                0xB08 + index * 4 + offset: value
                for index in range(entries)
                for offset, value in enumerate((0x14 + index, 0x40, 3, 0))
            },
            ds.SAVE_COUNT_OFFSET: 0x2C,
            ds.SAVE_COUNT_OFFSET + 1: 1,
        },
    )
    result = web.convert(
        _selected(source.raw, "ds-raw"), _selected(save("snes-raw", 2).raw, "snes-raw", 3)
    )
    assert result["ok"] is True, result
    held = cast(dict[str, object], result["summary"])["sidecarHolds"]
    assert f"DS-only items: {entries} {'entry' if entries == 1 else 'entries'}" in cast(
        list[str], held
    )
    assert "The save count above the destination's maximum" in cast(list[str], held)
    assert "DS map exploration" in cast(list[str], held)
    report = cast(
        dict[str, object], json.loads(bytes(_artifact(result, "report")["bytes"]))["technical"]
    )
    sidecar = cast(dict[str, object], report["sidecar"])
    assert held == player_summary.restoration_contents(sidecar)  # pyright: ignore[reportPrivateUsage]
    assert cast(dict[str, object], result["summary"])["warnings"] == []


@pytest.mark.parametrize(
    ("field", "expected"),
    [
        ("canonical.ds_history.arena", "DS Arena monster and progress"),
        ("canonical.ds_history.ds_areas", "DS bonus-dungeon progress"),
        ("canonical.ds_history.future", "DS-only history"),
        (
            "canonical.characters.Ayla.equipment.helmet",
            "DS-only gear unequipped for the SNES: Ayla's helmet",
        ),
        (
            "canonical.progress.blackbird_stash[2].helmet",
            "DS-only gear in the Blackbird equipment stash",
        ),
        ("canonical.names.characters.Crono", "Original names before text conversion"),
        ("canonical.resources.gold", "Gold above the destination's maximum"),
        ("canonical.progress.timer", "Play time above the destination's maximum"),
        ("unknown", "Other values the destination cannot store (see the report)"),
    ],
)
def test_capture_descriptions(field: str, expected: str) -> None:
    assert player_summary.capture_label(field) == expected  # pyright: ignore[reportPrivateUsage]


@pytest.mark.parametrize(
    "warning",
    [
        "No recorded world entrance for field map 0x047; the DS world copies stay the template's",
        "Experimental Cathedral checkpoint: details",
        "Experimental cat/candy history: details",
        "Experimental household transfer details",
        "Experimental Silver Points transfer: details",
        "Fair history bytes details",
        "active party membership differs or contains duplicates",
        "Tech state retained because magic access differs",
        "New Game+ unlock skipped: the source shows no completed game",
    ],
)
def test_known_warning_descriptions_preserve_details(warning: str) -> None:
    summary = player_summary.summarize(  # pyright: ignore[reportPrivateUsage]
        {
            "outcome_summary": {"transferred": []},
            "meta": {"target_profile": "chrono_trigger.ds.default"},
            "sidecar": {"input": None},
            "losses": [],
            "warnings": [warning],
        },
        False,
    )
    warnings = cast(list[dict[str, str]], summary["warnings"])
    if warning.startswith(
        ("No recorded world entrance", "active party membership", "Tech state retained")
    ):
        assert warnings == []
    else:
        assert warnings[0]["detail"] == warning
        assert warnings[0]["text"] != "The converter noted something unusual."


@pytest.mark.parametrize("fmt", ["snes-raw", "ds-raw"])
@pytest.mark.parametrize("mode", ["proof", "already", "no-proof"])
def test_title_unlock_report_and_cli_parity(tmp_path: Path, fmt: StoryFormat, mode: str) -> None:
    target_format: StoryFormat = "snes-raw" if fmt == "ds-raw" else "ds-raw"
    source = _selected(title_fixture(fmt, {0x1CF: 0x10} if mode != "no-proof" else {}), fmt)
    target = _selected(
        title_fixture(target_format, gate=7 if mode == "already" else 0), target_format
    )
    result = web.convert(source, target, unlockNewGamePlus=True)
    assert result["ok"] is True, result
    summary = cast(dict[str, object], result["summary"])
    unlock = cast(dict[str, object], summary["newGamePlus"])
    assert unlock["requested"] is True
    assert unlock["applied"] is (mode == "proof")
    report = cast(
        dict[str, object], json.loads(bytes(_artifact(result, "report")["bytes"]))["technical"]
    )
    _assert_title_outcome(mode, report, unlock, summary)
    source_path, target_path, output = (tmp_path / name for name in ("source", "target", "output"))
    source_path.write_bytes(bytes(source["bytes"]))
    target_path.write_bytes(bytes(target["bytes"]))
    assert (
        main(
            [
                str(source_path),
                str(target_path),
                "--source-slot",
                "1",
                "--destination-slot",
                "1",
                "--out",
                str(output),
                "--unlock-new-game-plus",
            ]
        )
        == 0
    )
    assert bytes(_artifact(result, "output")["bytes"]) == output.read_bytes()


def _assert_title_outcome(
    mode: str, report: dict[str, object], unlock: dict[str, object], summary: dict[str, object]
) -> None:
    issues = cast(list[dict[str, object]], report["issues"])
    title = next(issue for issue in issues if issue["field_group"] == "title_unlock")
    if mode == "proof":
        assert "now offers New Game +" in str(unlock["reason"])
        assert unlock["detail"] == title["message"] and "0x1CF" in str(unlock["detail"])
        assert report["file_writes"]
        assert "title_unlock" not in cast(list[str], summary["transferred"])
    elif mode == "already":
        assert "already offers New Game +" in str(unlock["reason"])
        assert unlock["detail"] == title["message"]
        assert "file_writes" not in report
    else:
        assert unlock["reason"] == (
            "the source shows no completed game; converted without the unlock"
        )
        assert "file_writes" not in report
        assert cast(list[dict[str, object]], summary["warnings"])[0]["detail"] == title["message"]


@pytest.mark.parametrize("role", ["source", "destination"])
def test_inspection_version_signals_identify_file_slot_and_suggestion(role: web.Role) -> None:
    result = web.inspect(japanese_save(slot=2), "custom.srm", snesVersion="usa", role=role)
    slot = cast(list[dict[str, object]], result["slots"])[2]
    check = cast(dict[str, object], slot["versionCheck"])
    assert check["signals"] == [
        {
            "kind": "version",
            "role": role,
            "platform": "snes",
            "chosenVersion": "usa",
            "suggestedVersion": "japan",
            "slot": 3,
            "reason": "name_encoding",
        }
    ]


def test_names_that_read_only_as_japanese_decide_the_version_and_say_so() -> None:
    snes_file = _selected(japanese_save(name="いロノ"), "snes-raw")
    del snes_file["version"]
    result = web.convert(snes_file, _selected(save("ds-raw", 0).raw, "ds-raw"), preview=True)
    assert result["ok"] is True, result
    assert cast(dict[str, object], result["source"])["version"] == "japan"
    # Not an assumption: the page must not show USA as the selected answer.
    signals = cast(list[dict[str, object]], result["versionSignals"])
    assert [(s["reason"], s["chosenVersion"], s["role"]) for s in signals] == [
        ("detected_version", "japan", "source")
    ]
    warnings = cast(list[dict[str, object]], result["warnings"])
    said = [w for w in warnings if "Japanese save" in str(w["text"])]
    assert [(w["subject"], w["actions"]) for w in said] == [("source", [])]


@pytest.mark.parametrize("reverse", [False, True])
def test_assumed_version_warning_has_structured_identity(reverse: bool) -> None:
    snes_file = _selected(save("snes-raw", 0).raw, "snes-raw")
    del snes_file["version"]
    ds_file = _selected(save("ds-raw", 0).raw, "ds-raw")
    result = web.convert(ds_file, snes_file) if reverse else web.convert(snes_file, ds_file)
    assert result["ok"] is True, result
    signals = cast(list[dict[str, object]], result["versionSignals"])
    assert signals == [
        {
            "kind": "version",
            "role": "destination" if reverse else "source",
            "platform": "snes",
            "chosenVersion": "usa",
            "suggestedVersion": None,
            "slot": 1,
            "reason": "assumed_version",
        }
    ]
    summary = cast(dict[str, object], result["summary"])
    warning = next(
        w for w in cast(list[dict[str, object]], summary["warnings"]) if w.get("kind") == "version"
    )
    assert all(warning[key] == value for key, value in signals[0].items())
    assert warning["text"] and warning["detail"]


@pytest.mark.parametrize(
    "platform,role",
    [
        ("snes", "source"),
        ("snes", "destination"),
        ("ds", "destination"),
    ],
)
def test_invalid_conversion_version_has_structured_refusal(platform: str, role: str) -> None:
    snes_file = _selected(save("snes-raw", 0).raw, "snes-raw")
    ds_file = _selected(save("ds-raw", 0).raw, "ds-raw")
    (snes_file if platform == "snes" else ds_file)["version"] = "unknown"
    source, destination = (
        (snes_file, ds_file) if role == "source" or platform == "ds" else (ds_file, snes_file)
    )
    result = web.convert(source, destination)
    assert result["ok"] is False
    assert result["kind"] == "version" and result["role"] == role
    assert result["platform"] == platform and result["chosenVersion"] == "unknown"
    assert result["suggestedVersion"] is None and result["reason"] == "invalid_choice"
    assert result["versionSignals"]


def test_invalid_inspection_version_has_file_scoped_signal() -> None:
    result = web.inspect(
        save("snes-raw", 0).raw,
        "save.srm",
        snesVersion=cast(snes.SnesVersion, "unknown"),
        role="destination",
    )
    assert result["ok"] is False
    assert result["kind"] == "version" and result["role"] == "destination"
    assert result["slot"] is None and result["reason"] == "invalid_choice"


@pytest.mark.parametrize("version", ["usa", "japan"])
def test_unreadable_in_both_codecs_does_not_suggest_a_version(version: snes.SnesVersion) -> None:
    bad = patch(save("snes-raw", 0), {snes.NAME_AREA_OFFSET: 0x01})
    # 0x01 is outside both confirmed name tables.
    result = web.convert(
        _selected(save("ds-raw", 0).raw, "ds-raw"),
        {
            **_selected(bad.raw, "snes-raw"),
            "version": version,
        },
    )
    assert result["ok"] is False, result
    assert result["kind"] == "version" and result["role"] == "destination"
    assert result["suggestedVersion"] is None
    assert "Check its version" in str(result["error"])


@pytest.mark.parametrize("keep_story", [False, True])
def test_wrong_destination_version_refuses_and_correct_choice_converts(
    tmp_path: Path,
    keep_story: bool,
) -> None:
    source = _selected(save("ds-raw", 0).raw, "ds-raw")
    destination = _selected(japanese_save(name="いロノ", slot=2), "snes-raw", 3)
    result = web.convert(source, destination, keepDestinationStory=keep_story)
    assert result["ok"] is False, result
    assert {
        key: result["outputArtifact" if key == "output" else key]
        for key in (
            "kind",
            "role",
            "platform",
            "chosenVersion",
            "suggestedVersion",
            "slot",
            "reason",
        )
    } == {
        "kind": "version",
        "role": "destination",
        "platform": "snes",
        "chosenVersion": "usa",
        "suggestedVersion": "japan",
        "slot": 3,
        "reason": "name_encoding",
    }
    assert "Choose 'Japan · Super Famicom'" in str(result["error"])
    assert "Choose --snes-version japan" in str(result["detail"])
    destination["version"] = "japan"
    corrected = web.convert(source, destination, keepDestinationStory=keep_story)
    assert corrected["ok"] is True, corrected
    output = bytes(_artifact(corrected, "output")["bytes"])
    original = bytes(destination["bytes"])
    assert output[: 2 * snes.SLOT_SIZE] == original[: 2 * snes.SLOT_SIZE]
    assert (
        output[3 * snes.SLOT_SIZE : snes.CHECKSUM_BASE]
        == (original[3 * snes.SLOT_SIZE : snes.CHECKSUM_BASE])
    )
    # The selected slot checksum changes along with its mapped preferences.
    assert (
        output[snes.CHECKSUM_BASE : snes.CHECKSUM_BASE + 4]
        == (original[snes.CHECKSUM_BASE : snes.CHECKSUM_BASE + 4])
    )
    assert output[snes.CHECKSUM_BASE + 6 :] == original[snes.CHECKSUM_BASE + 6 :]
    cli_source, cli_target, cli_output = (tmp_path / name for name in ("ds", "snes", "out"))
    cli_source.write_bytes(bytes(source["bytes"]))
    cli_target.write_bytes(original)
    args = [
        str(cli_source),
        str(cli_target),
        "--source-slot",
        "1",
        "--destination-slot",
        "3",
        "--snes-version",
        "japan",
        "--out",
        str(cli_output),
    ]
    if keep_story:
        args += ["--keep-destination-story"]
    assert main(args) == 0
    assert cli_output.read_bytes() == output


def test_destination_guard_refusal_names_destination_over_source_clue() -> None:
    bad_source = patch(save("ds-raw", 0), {ds.NAME_OFFSET: 0x81, ds.NAME_OFFSET + 1: 0})
    result = web.convert(
        _selected(bad_source.raw, "ds-raw"),
        _selected(japanese_save(name="いロノ"), "snes-raw"),
    )
    assert result["ok"] is False, result
    assert result["role"] == "destination" and result["platform"] == "snes"
    assert result["suggestedVersion"] == "japan"
    signals = cast(list[dict[str, object]], result["versionSignals"])
    assert any(signal["role"] == "source" for signal in signals)


def test_version_clues_do_not_override_checksum_refusal() -> None:
    target = bytearray(japanese_save())
    target[3] ^= 1
    result = web.convert(
        _selected(save("ds-raw", 0).raw, "ds-raw"), _selected(bytes(target), "snes-raw")
    )
    assert result["ok"] is False
    assert "destination slot 1 is unusable" in str(result["error"])
    assert "kind" not in result
    assert result["versionSignals"]


def test_wrong_japanese_destination_choice_suggests_usa() -> None:
    target = patch(save("snes-raw", 0), {snes.NAME_AREA_OFFSET: 0x13})
    result = web.convert(
        _selected(save("ds-raw", 0).raw, "ds-raw"),
        {**_selected(target.raw, "snes-raw"), "version": "japan"},
    )
    assert result["ok"] is False
    assert result["kind"] == "version" and result["role"] == "destination"
    assert result["chosenVersion"] == "japan" and result["suggestedVersion"] == "usa"
    assert "Choose 'USA · SNES'" in str(result["error"])
    assert "Choose --snes-version usa" in str(result["detail"])


def test_tech_refusal_has_specific_player_cause(monkeypatch: pytest.MonkeyPatch) -> None:
    import sys

    def refuse(args: object) -> int:
        print("Campaign story: inconsistent tech data", file=sys.stderr)
        return 2

    monkeypatch.setattr(web, "main", refuse)
    result = web.convert(
        _selected(save("snes-raw", 0).raw, "snes-raw"), _selected(save("ds-raw", 0).raw, "ds-raw")
    )
    assert result["error"] == (
        "Technique data is inconsistent. Save again in the source game, then retry."
    )


@pytest.mark.parametrize("preview", [False, True])
@pytest.mark.parametrize("reverse", [False, True])
def test_page_options_route_versions_and_preview(preview: bool, reverse: bool) -> None:
    source = _selected(save("snes-raw", 0).raw, "snes-raw")
    destination = _selected(save("ds-raw", 0).raw, "ds-raw")
    if reverse:
        source, destination = destination, source
    source.pop("version")
    destination.pop("version")
    result = web.browser_convert(
        source, destination, snesVersion="usa", dsVersion="usa", preview=preview
    )
    assert result["ok"] is True
    assert result["status"] == ("preview" if preview else "converted")
    assert (result["outputArtifact"] is None) == preview
    assert result["sidecar"] is None if preview else result["sidecar"] is not None
    assert "version" not in source and "version" not in destination
    slot = cast(list[dict[str, object]], web.inspect(bytes(source["bytes"]), "save")["slots"])[0]
    assert slot["destination"] == {"ok": True, "problems": []}
    assert "completionProven" in slot


def test_page_unreadable_source_returns_refusal() -> None:
    result = web.browser_convert(
        _selected(b"bad", "snes-raw"), _selected(save("ds-raw", 0).raw, "ds-raw")
    )
    assert result["status"] == "refused" and result["output"] is None


def test_page_empty_slot_without_explicit_version_refuses() -> None:
    source = _selected(save("snes-raw", 0).raw, "snes-raw", 2)
    source.pop("version")
    result = web.browser_convert(source, _selected(save("ds-raw", 0).raw, "ds-raw"))
    assert result["status"] == "refused"


def test_page_malformed_wrapper_inspection_explains_raw_export() -> None:
    result = web.inspect(b"bad", "bad.dsv")
    assert result["error"] == "Export a raw battery save from the emulator before converting."
