from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path
from typing import Any, cast

import pytest

import saveconv.cli as cli_module
import saveconv.games.chrono_trigger.template_compatibility as tc
from games.chrono_trigger.synthetic import ds_slot, initialize_save, snes_slot
from saveconv.cli import build_parser, main
from saveconv.games.chrono_trigger.adapters.ds import (
    CONSUMABLES_OFFSET,
    EPOCH_NAME_OFFSET,
    FILE_HEADER_MARKER_BYTES,
    FILE_HEADER_MARKER_OFFSET,
    INVENTORY_ENTRY_SIZE,
    KEY_ITEMS_OFFSET,
    MAP_ID_OFFSET,
    MIN_FILE_SIZE,
    MONEY_OFFSET,
    NAME_OFFSET,
    NAME_STRIDE,
    NAME_TEXT_LENGTH,
    PARTY_OFFSET,
    POSITION_WORD_OFFSET,
    SAVE_COUNT_OFFSET,
    SLOT_BASE,
    SLOT_SIZE,
    WEAPONS_OFFSET,
    DsSaveAdapter,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.adapters.ds_dsv import DsDsvAdapter, build_dsv_footer_bytes
from saveconv.games.chrono_trigger.adapters.snes import (
    FILE_SIZE as SNES_FILE_SIZE,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    GOLD_OFFSET,
    ITEM_COUNT_OFFSET,
    ITEM_TYPE_OFFSET,
    NAME_AREA_OFFSET,
    NAME_ENTRY_SIZE,
    PLAYER_XY_OFFSET,
    WORLD_OFFSET,
    write_snes_checksums,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    PARTY_OFFSET as SNES_PARTY_OFFSET,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    SAVE_COUNT_OFFSET as SNES_SAVE_COUNT_OFFSET,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    SLOT_SIZE as SNES_SLOT_SIZE,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesTemplateRanking,
    SnesToDsDirection,
)
from saveconv.games.chrono_trigger.template_compatibility import (
    ProgressionBand,
    RankedTemplateCandidate,
    TemplateCandidate,
    TemplateCompatibility,
    assess_template_selection_policy,
)
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter


def _encode_ds_text(text: str) -> bytes:
    payload = text.encode("shift_jis")
    if len(payload) > NAME_TEXT_LENGTH:
        raise AssertionError("test fixture text exceeds DS text length")
    return payload + b"\x00" * (NAME_TEXT_LENGTH - len(payload))


def _make_ds_slot(
    *,
    epoch_name: str = "Epoch",
    money: int = 0,
    save_count: int = 0,
    map_id: int = 496,
    position: tuple[int, int] = (53, 29),
) -> bytes:
    slot = ds_slot()
    slot[EPOCH_NAME_OFFSET : EPOCH_NAME_OFFSET + NAME_TEXT_LENGTH] = _encode_ds_text(epoch_name)
    slot[PARTY_OFFSET : PARTY_OFFSET + 3] = b"\x00\x01\x02"
    slot[MONEY_OFFSET : MONEY_OFFSET + 4] = money.to_bytes(4, "little")
    slot[SAVE_COUNT_OFFSET : SAVE_COUNT_OFFSET + 4] = save_count.to_bytes(4, "little")
    slot[MAP_ID_OFFSET : MAP_ID_OFFSET + 2] = map_id.to_bytes(2, "little")
    slot[POSITION_WORD_OFFSET : POSITION_WORD_OFFSET + 2] = (
        position[0] | (position[1] << 8)
    ).to_bytes(2, "little")
    for index, name in enumerate(("Crono", "Marle", "Lucca", "Robo", "Frog", "Ayla", "Magus")):
        start = NAME_OFFSET + index * NAME_STRIDE
        slot[start : start + NAME_TEXT_LENGTH] = _encode_ds_text(name)
    return bytes(slot)


def _write_ds_raw_fixture(path: Path) -> None:
    raw = bytearray(MIN_FILE_SIZE)
    initialize_save(raw, "ds-raw")
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    for slot_index, slot in enumerate(
        (
            _make_ds_slot(money=111, save_count=1),
            _make_ds_slot(epoch_name="Ship", money=222, save_count=2),
            _make_ds_slot(money=333, save_count=3),
        )
    ):
        start = SLOT_BASE + slot_index * SLOT_SIZE
        raw[start : start + SLOT_SIZE] = slot
    out = bytes(raw)
    for slot_index in range(3):
        out = write_ds_slot_checksum(out, slot_index)
    path.write_bytes(out)


def _write_ds_late_open_fixture(path: Path) -> None:
    raw = bytearray(MIN_FILE_SIZE)
    initialize_save(raw, "ds-raw")
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    for slot_index, slot in enumerate(
        (
            _make_ds_slot(money=111, save_count=1, map_id=464, position=(24, 22)),
            _make_ds_slot(
                epoch_name="Ship",
                money=222,
                save_count=2,
                map_id=464,
                position=(24, 22),
            ),
            _make_ds_slot(money=333, save_count=3, map_id=464, position=(24, 22)),
        )
    ):
        start = SLOT_BASE + slot_index * SLOT_SIZE
        raw[start : start + SLOT_SIZE] = slot
    out = bytes(raw)
    for slot_index in range(3):
        out = write_ds_slot_checksum(out, slot_index)
    path.write_bytes(out)


def _write_ds_final_approach_fixture(path: Path) -> None:
    raw = bytearray(MIN_FILE_SIZE)
    initialize_save(raw, "ds-raw")
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    for slot_index, slot in enumerate(
        (
            _make_ds_slot(money=111, save_count=1, map_id=474, position=(11, 60)),
            _make_ds_slot(
                epoch_name="Ship",
                money=222,
                save_count=2,
                map_id=474,
                position=(11, 60),
            ),
            _make_ds_slot(money=333, save_count=3, map_id=474, position=(11, 60)),
        )
    ):
        start = SLOT_BASE + slot_index * SLOT_SIZE
        raw[start : start + SLOT_SIZE] = slot
    out = bytes(raw)
    for slot_index in range(3):
        out = write_ds_slot_checksum(out, slot_index)
    path.write_bytes(out)


def _make_snes_slot(
    *,
    gold: int = 0,
    save_count: int = 0,
    party: tuple[int, int, int] = (0, 1, 2),
    names: tuple[bytes, ...] | None = None,
    inventory_items: tuple[tuple[int, int], ...] = (),
    map_id: int = 496,
    position: tuple[int, int] = (53, 29),
) -> bytes:
    slot = snes_slot()
    slot[SNES_PARTY_OFFSET : SNES_PARTY_OFFSET + 3] = bytes(party)
    slot[SNES_SAVE_COUNT_OFFSET] = save_count
    slot[GOLD_OFFSET : GOLD_OFFSET + 3] = gold.to_bytes(3, "little")
    slot[WORLD_OFFSET : WORLD_OFFSET + 2] = map_id.to_bytes(2, "little")
    slot[PLAYER_XY_OFFSET] = position[0]
    slot[PLAYER_XY_OFFSET + 1] = position[1]
    for index, (snes_id, count) in enumerate(inventory_items):
        slot[ITEM_TYPE_OFFSET + index] = snes_id
        slot[ITEM_COUNT_OFFSET + index] = count
    default_names = names or (
        b"\xad\xae\xb5\xa0\x00\x00",
        b"\xac\xa8\xb1\xa0\x00\x00",
        b"\xab\xb4\xad\xa0\x00\x00",
        b"\xa1\xae\xab\xb3\x00\x00",
        b"\xa6\xab\xa4\xad\x00\x00",
        b"\xa0\xb8\xab\xa0\x00\x00",
        b"\xa9\xa0\xad\xb4\xb2\x00",
        b"\xb6\xa8\xad\xa6\xb2\x00",
    )
    for index, name_bytes in enumerate(default_names):
        start = NAME_AREA_OFFSET + index * NAME_ENTRY_SIZE
        slot[start : start + NAME_ENTRY_SIZE] = name_bytes
    return bytes(slot)


def _write_snes_fixture(path: Path) -> None:
    raw = bytearray(SNES_FILE_SIZE)
    initialize_save(raw, "snes-raw")
    raw[0:SNES_SLOT_SIZE] = _make_snes_slot(gold=654321, save_count=9)
    raw[SNES_SLOT_SIZE : SNES_SLOT_SIZE * 2] = _make_snes_slot(gold=111, save_count=2)
    raw[SNES_SLOT_SIZE * 2 : SNES_SLOT_SIZE * 3] = _make_snes_slot(gold=222, save_count=3)
    path.write_bytes(write_snes_checksums(bytes(raw)))


def _write_snes_late_open_fixture(path: Path) -> None:
    raw = bytearray(SNES_FILE_SIZE)
    initialize_save(raw, "snes-raw")
    raw[0:SNES_SLOT_SIZE] = _make_snes_slot(
        gold=654321, save_count=9, map_id=464, position=(24, 22)
    )
    raw[SNES_SLOT_SIZE : SNES_SLOT_SIZE * 2] = _make_snes_slot(gold=111, save_count=2)
    raw[SNES_SLOT_SIZE * 2 : SNES_SLOT_SIZE * 3] = _make_snes_slot(gold=222, save_count=3)
    path.write_bytes(write_snes_checksums(bytes(raw)))


def _write_snes_final_approach_fixture(path: Path) -> None:
    raw = bytearray(SNES_FILE_SIZE)
    initialize_save(raw, "snes-raw")
    raw[0:SNES_SLOT_SIZE] = _make_snes_slot(
        gold=654321, save_count=9, map_id=474, position=(11, 60)
    )
    raw[SNES_SLOT_SIZE : SNES_SLOT_SIZE * 2] = _make_snes_slot(gold=111, save_count=2)
    raw[SNES_SLOT_SIZE * 2 : SNES_SLOT_SIZE * 3] = _make_snes_slot(gold=222, save_count=3)
    path.write_bytes(write_snes_checksums(bytes(raw)))


def _write_snes_v2_inventory_fixture(path: Path) -> None:
    raw = bytearray(SNES_FILE_SIZE)
    initialize_save(raw, "snes-raw")
    raw[0:SNES_SLOT_SIZE] = _make_snes_slot(
        gold=654321,
        save_count=9,
        inventory_items=((0x01, 1), (0xBD, 10)),
    )
    raw[SNES_SLOT_SIZE : SNES_SLOT_SIZE * 2] = _make_snes_slot(gold=111, save_count=2)
    raw[SNES_SLOT_SIZE * 2 : SNES_SLOT_SIZE * 3] = _make_snes_slot(gold=222, save_count=3)
    path.write_bytes(write_snes_checksums(bytes(raw)))


def _write_snes_v2_inventory_late_open_fixture(path: Path) -> None:
    raw = bytearray(SNES_FILE_SIZE)
    initialize_save(raw, "snes-raw")
    raw[0:SNES_SLOT_SIZE] = _make_snes_slot(
        gold=654321,
        save_count=9,
        inventory_items=((0x01, 1), (0xBD, 10)),
        map_id=464,
        position=(24, 22),
    )
    raw[SNES_SLOT_SIZE : SNES_SLOT_SIZE * 2] = _make_snes_slot(gold=111, save_count=2)
    raw[SNES_SLOT_SIZE * 2 : SNES_SLOT_SIZE * 3] = _make_snes_slot(gold=222, save_count=3)
    path.write_bytes(write_snes_checksums(bytes(raw)))


def _set_ds_inventory_entry(
    slot: bytearray,
    *,
    base_offset: int,
    index: int,
    ds_id: int,
    count: int,
) -> None:
    start = base_offset + index * INVENTORY_ENTRY_SIZE
    slot[start : start + 2] = ds_id.to_bytes(2, "little")
    slot[start + 2 : start + 4] = count.to_bytes(2, "little")


def _write_ds_v2_inventory_fixture(path: Path) -> None:
    raw = bytearray(MIN_FILE_SIZE)
    initialize_save(raw, "ds-raw")
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    for slot_index, slot in enumerate(
        (
            _make_ds_slot(money=111, save_count=1),
            _make_ds_slot(epoch_name="Ship", money=222, save_count=2),
            _make_ds_slot(money=333, save_count=3),
        )
    ):
        start = SLOT_BASE + slot_index * SLOT_SIZE
        raw[start : start + SLOT_SIZE] = slot
    target_start = SLOT_BASE + SLOT_SIZE
    target_slot = bytearray(raw[target_start : target_start + SLOT_SIZE])
    _set_ds_inventory_entry(target_slot, base_offset=WEAPONS_OFFSET, index=0, ds_id=0x0005, count=2)
    _set_ds_inventory_entry(
        target_slot, base_offset=CONSUMABLES_OFFSET, index=0, ds_id=0x4001, count=3
    )
    _set_ds_inventory_entry(
        target_slot, base_offset=CONSUMABLES_OFFSET, index=1, ds_id=0x4090, count=1
    )
    _set_ds_inventory_entry(
        target_slot, base_offset=KEY_ITEMS_OFFSET, index=0, ds_id=0x5001, count=1
    )
    raw[target_start : target_start + SLOT_SIZE] = target_slot
    out = bytes(raw)
    for slot_index in range(3):
        out = write_ds_slot_checksum(out, slot_index)
    path.write_bytes(out)


def _replace_ds_slot_progress(
    raw_bytes: bytes,
    *,
    slot_index: int,
    map_id: int,
    position: tuple[int, int],
) -> bytes:
    raw = bytearray(raw_bytes)
    slot_start = SLOT_BASE + slot_index * SLOT_SIZE
    raw[slot_start + MAP_ID_OFFSET : slot_start + MAP_ID_OFFSET + 2] = map_id.to_bytes(2, "little")
    raw[slot_start + POSITION_WORD_OFFSET : slot_start + POSITION_WORD_OFFSET + 2] = (
        position[0] | (position[1] << 8)
    ).to_bytes(2, "little")
    return write_ds_slot_checksum(bytes(raw), slot_index)


def _ranked_candidate(
    *,
    rank: int,
    candidate: TemplateCandidate,
    compatibility: TemplateCompatibility,
    reasons: tuple[str, ...],
) -> RankedTemplateCandidate:
    party_match = cast(
        Any,
        tc._party_match_payload,  # pyright: ignore[reportPrivateUsage]
    )(("Crono", "Marle"), candidate.active_party)
    return RankedTemplateCandidate(
        rank=rank,
        candidate=candidate,
        compatibility=compatibility,
        selection_policy=assess_template_selection_policy(
            candidate=candidate,
            compatibility=compatibility,
        ),
        party_match=party_match,
        reasons=reasons,
    )


def test_snes_to_ds_help_advertises_resolution_flags(
    capsys: pytest.CaptureFixture[str],
) -> None:
    parser = build_parser()

    with suppress(SystemExit):
        parser.parse_args(["snes-to-ds", "--help"])

    help_text = capsys.readouterr().out
    assert "--policy" in help_text
    assert "--decision" in help_text
    assert "--decisions-file" in help_text
    assert "--target-profile" in help_text
    assert "--template-raw" in help_text
    assert "--template-dsv" in help_text


def test_auto_snes_to_ds_help_advertises_selection_flags(
    capsys: pytest.CaptureFixture[str],
) -> None:
    parser = build_parser()

    with suppress(SystemExit):
        parser.parse_args(["auto-snes-to-ds", "--help"])

    help_text = capsys.readouterr().out
    assert "--exclude-supporting-only" in help_text
    assert "--allow-untrusted-template" in help_text
    assert "--target-profile" in help_text
    assert "--output-dsv" in help_text


def test_main_snes_to_ds_converts_raw_template_and_writes_report(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    assert captured.out.strip() == str(out_path)
    report = json.loads(report_path.read_text(encoding="utf-8"))
    converted = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(out_path.read_bytes()), 1)
    assert report["meta"]["source_slot"] == 0
    assert report["meta"]["target_slot"] == 1
    assert report["meta"]["target_format"] == "ds-raw"
    assert report["status"] == "warning"
    assert report["byte_diff_summary"]["comparison_space"] == "raw"
    assert report["template_compatibility"]["classification"] == "risky"
    assert report["template_band_validation"]["classification"] == "matches_template"
    assert converted.canonical["names"]["epoch"] == "WINGS"
    assert converted.canonical["resources"]["gold"] == 654321
    assert converted.canonical["resources"]["save_count"] == 9


def test_main_auto_snes_to_ds_selects_template_and_writes_report(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "catalog-template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    def _mock_rank_templates(
        self: SnesToDsDirection,
        *,
        source_bytes: bytes,
        source_slot: int,
        include_supporting_only: bool = True,
        top: int | None = None,
    ) -> SnesTemplateRanking:
        del self, source_bytes, source_slot, include_supporting_only, top
        candidate = TemplateCandidate(
            template_id="temp_catalog_slot1",
            fixture_id="fixture",
            family_id="temp_catalog",
            spawn_profile_id="early_present_anchor",
            path=str(ds_template_path),
            slot_number=1,
            band_id="early_present",
            active_party=("Crono", "Marle"),
            support_level="trusted",
            selection_role="primary",
            map_id=496,
            position={"x": 53, "y": 29},
            notes=(),
        )
        compatibility = TemplateCompatibility(
            classification="risky",
            score=80,
            source_band=ProgressionBand(
                band_id="early_present",
                label="Early Present",
                confidence="weak",
                map_id=496,
                position={"x": 53, "y": 29},
                reasons=("source looks like early-present progression",),
            ),
            target_band=ProgressionBand(
                band_id="early_present",
                label="Early Present",
                confidence="strong",
                map_id=496,
                position={"x": 53, "y": 29},
                reasons=("trusted template anchor",),
            ),
            reasons=("same band but weaker source evidence",),
        )
        return SnesTemplateRanking(
            source_band=ProgressionBand(
                band_id="early_present",
                label="Early Present",
                confidence="weak",
                map_id=496,
                position={"x": 53, "y": 29},
                reasons=("source looks like early-present progression",),
            ),
            ranked_candidates=(
                _ranked_candidate(
                    rank=1,
                    candidate=candidate,
                    compatibility=compatibility,
                    reasons=("catalog prefers this candidate as the primary anchor for its band",),
                ),
            ),
        )

    monkeypatch.setattr(SnesToDsDirection, "rank_templates", _mock_rank_templates)

    assert (
        main(
            [
                "auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--allow-untrusted-template",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )

    assert capsys.readouterr().out.strip() == str(out_path)
    report = json.loads(report_path.read_text(encoding="utf-8"))
    converted = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(out_path.read_bytes()), 0)
    for role, path in (("source", snes_path), ("template", ds_template_path), ("output", out_path)):
        assert report["meta"][f"{role}_file"] == {
            "path": str(path.resolve()),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    assert report["template_selection"]["template_id"] == "temp_catalog_slot1"
    assert report["template_selection"]["family_id"] == "temp_catalog"
    assert report["template_selection"]["slot_number"] == 1
    assert report["template_selection"]["active_party"] == ["Crono", "Marle"]
    assert report["template_selection"]["party_match"]["classification"] == "exact"
    assert report["template_selection"]["auto_selected"] is True
    assert report["template_selection"]["selection_policy"]["action"] == "require_override"
    assert report["template_selection"]["spawn_safety"]["level"] == "trusted_anchor"
    assert report["template_selection"]["override_used"] is True
    assert report["template_compatibility"]["classification"] == "risky"
    assert report["template_band_validation"]["classification"] == "matches_template"
    assert report["template_band_validation"]["output_band"]["band_id"] == "early_present"
    assert report["outcome_summary"]["continuation_status"] == "risky"
    assert converted.canonical["resources"]["gold"] == 654321


def test_main_auto_snes_to_ds_marks_trusted_continuation_for_compatible_template(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "catalog-template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    def _compatible_early_present(*_args: object, **_kwargs: object) -> TemplateCompatibility:
        early_present = ProgressionBand(
            band_id="early_present",
            label="Early Present",
            confidence="strong",
            map_id=496,
            position={"x": 53, "y": 29},
            reasons=("trusted anchor match",),
        )
        return TemplateCompatibility(
            classification="compatible",
            score=100,
            source_band=early_present,
            target_band=early_present,
            reasons=("same trusted progression band",),
        )

    def _mock_rank_templates(
        self: SnesToDsDirection,
        *,
        source_bytes: bytes,
        source_slot: int,
        include_supporting_only: bool = True,
        top: int | None = None,
    ) -> SnesTemplateRanking:
        del self, source_bytes, source_slot, include_supporting_only, top
        candidate = TemplateCandidate(
            template_id="temp_catalog_slot1",
            fixture_id="fixture",
            family_id="temp_catalog",
            spawn_profile_id="early_present_anchor",
            path=str(ds_template_path),
            slot_number=1,
            band_id="early_present",
            active_party=("Crono", "Marle"),
            support_level="trusted",
            selection_role="primary",
            map_id=496,
            position={"x": 53, "y": 29},
            notes=(),
        )
        compatibility = _compatible_early_present()
        return SnesTemplateRanking(
            source_band=compatibility.source_band,
            ranked_candidates=(
                _ranked_candidate(
                    rank=1,
                    candidate=candidate,
                    compatibility=compatibility,
                    reasons=("catalog prefers this candidate as the primary anchor for its band",),
                ),
            ),
        )

    monkeypatch.setattr(SnesToDsDirection, "rank_templates", _mock_rank_templates)
    monkeypatch.setattr(
        "saveconv.games.chrono_trigger.directions.snes_to_ds.score_template_compatibility",
        _compatible_early_present,
    )

    assert (
        main(
            [
                "auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    assert captured.out.strip() == str(out_path)
    assert "policy allow" in captured.err
    report = json.loads(report_path.read_text(encoding="utf-8"))
    converted = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(out_path.read_bytes()), 0)
    assert report["template_selection"]["selection_policy"]["action"] == "allow"
    assert report["template_selection"]["override_used"] is False
    assert report["template_compatibility"]["classification"] == "compatible"
    assert report["template_band_validation"]["classification"] == "matches_template"
    assert report["template_band_validation"]["source_output_classification"] == "compatible"
    assert report["outcome_summary"]["continuation_status"] == "trusted"
    assert converted.canonical["resources"]["gold"] == 654321


def test_main_auto_snes_to_ds_does_not_mark_override_used_when_flag_is_unneeded(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "catalog-template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    def _compatible_early_present(*_args: object, **_kwargs: object) -> TemplateCompatibility:
        early_present = ProgressionBand(
            band_id="early_present",
            label="Early Present",
            confidence="strong",
            map_id=496,
            position={"x": 53, "y": 29},
            reasons=("trusted anchor match",),
        )
        return TemplateCompatibility(
            classification="compatible",
            score=100,
            source_band=early_present,
            target_band=early_present,
            reasons=("same trusted progression band",),
        )

    def _mock_rank_templates(
        self: SnesToDsDirection,
        *,
        source_bytes: bytes,
        source_slot: int,
        include_supporting_only: bool = True,
        top: int | None = None,
    ) -> SnesTemplateRanking:
        del self, source_bytes, source_slot, include_supporting_only, top
        candidate = TemplateCandidate(
            template_id="temp_catalog_slot1",
            fixture_id="fixture",
            family_id="temp_catalog",
            spawn_profile_id="early_present_anchor",
            path=str(ds_template_path),
            slot_number=1,
            band_id="early_present",
            active_party=("Crono", "Marle"),
            support_level="trusted",
            selection_role="primary",
            map_id=496,
            position={"x": 53, "y": 29},
            notes=(),
        )
        compatibility = _compatible_early_present()
        return SnesTemplateRanking(
            source_band=compatibility.source_band,
            ranked_candidates=(
                _ranked_candidate(
                    rank=1,
                    candidate=candidate,
                    compatibility=compatibility,
                    reasons=("catalog prefers this candidate as the primary anchor for its band",),
                ),
            ),
        )

    monkeypatch.setattr(SnesToDsDirection, "rank_templates", _mock_rank_templates)
    monkeypatch.setattr(
        "saveconv.games.chrono_trigger.directions.snes_to_ds.score_template_compatibility",
        _compatible_early_present,
    )

    assert (
        main(
            [
                "auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--allow-untrusted-template",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    assert captured.out.strip() == str(out_path)
    assert "policy allow" in captured.err
    assert "override used" not in captured.err
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["template_selection"]["selection_policy"]["action"] == "allow"
    assert report["template_selection"]["override_used"] is False


def test_main_auto_snes_to_ds_marks_trusted_continuation_for_late_open_hub_template(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "catalog-template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_late_open_fixture(snes_path)
    _write_ds_late_open_fixture(ds_template_path)

    def _compatible_late_open(*_args: object, **_kwargs: object) -> TemplateCompatibility:
        late_open = ProgressionBand(
            band_id="late_open_hub",
            label="End of Time / Late-Open Hub",
            confidence="strong",
            map_id=464,
            position={"x": 24, "y": 22},
            reasons=("trusted late-open anchor match",),
        )
        return TemplateCompatibility(
            classification="compatible",
            score=100,
            source_band=late_open,
            target_band=late_open,
            reasons=("same trusted progression band",),
        )

    def _mock_rank_templates(
        self: SnesToDsDirection,
        *,
        source_bytes: bytes,
        source_slot: int,
        include_supporting_only: bool = True,
        top: int | None = None,
    ) -> SnesTemplateRanking:
        del self, source_bytes, source_slot, include_supporting_only, top
        candidate = TemplateCandidate(
            template_id="temp_late_open_slot1",
            fixture_id="fixture",
            family_id="temp_late_open",
            spawn_profile_id="late_open_hub_anchor",
            path=str(ds_template_path),
            slot_number=1,
            band_id="late_open_hub",
            active_party=("Crono", "Marle"),
            support_level="trusted",
            selection_role="primary",
            map_id=464,
            position={"x": 24, "y": 22},
            notes=(),
        )
        compatibility = _compatible_late_open()
        return SnesTemplateRanking(
            source_band=compatibility.source_band,
            ranked_candidates=(
                _ranked_candidate(
                    rank=1,
                    candidate=candidate,
                    compatibility=compatibility,
                    reasons=("catalog prefers this candidate as the primary anchor for its band",),
                ),
            ),
        )

    monkeypatch.setattr(SnesToDsDirection, "rank_templates", _mock_rank_templates)
    monkeypatch.setattr(
        "saveconv.games.chrono_trigger.directions.snes_to_ds.score_template_compatibility",
        _compatible_late_open,
    )

    assert (
        main(
            [
                "auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    assert captured.out.strip() == str(out_path)
    assert "policy allow" in captured.err
    report = json.loads(report_path.read_text(encoding="utf-8"))
    converted = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(out_path.read_bytes()), 0)
    assert report["template_selection"]["spawn_safety"]["level"] == "trusted_anchor"
    assert report["template_selection"]["selection_policy"]["action"] == "allow"
    assert report["template_compatibility"]["classification"] == "compatible"
    assert report["template_band_validation"]["classification"] == "matches_template"
    assert report["template_band_validation"]["output_band"]["band_id"] == "late_open_hub"
    assert report["outcome_summary"]["continuation_status"] == "trusted"
    assert converted.canonical["progress"]["world"] == {"map_id": 464}
    assert converted.canonical["progress"]["position"] == {"x": 24, "y": 22}


def test_main_auto_snes_to_ds_reports_shifted_template_band_validation(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "catalog-template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    def _compatible_early_present(*_args: object, **_kwargs: object) -> TemplateCompatibility:
        early_present = ProgressionBand(
            band_id="early_present",
            label="Early Present",
            confidence="strong",
            map_id=496,
            position={"x": 53, "y": 29},
            reasons=("trusted anchor match",),
        )
        return TemplateCompatibility(
            classification="compatible",
            score=100,
            source_band=early_present,
            target_band=early_present,
            reasons=("same trusted progression band",),
        )

    def _mock_rank_templates(
        self: SnesToDsDirection,
        *,
        source_bytes: bytes,
        source_slot: int,
        include_supporting_only: bool = True,
        top: int | None = None,
    ) -> SnesTemplateRanking:
        del self, source_bytes, source_slot, include_supporting_only, top
        candidate = TemplateCandidate(
            template_id="temp_catalog_slot1",
            fixture_id="fixture",
            family_id="temp_catalog",
            spawn_profile_id="early_present_anchor",
            path=str(ds_template_path),
            slot_number=1,
            band_id="early_present",
            active_party=("Crono", "Marle"),
            support_level="trusted",
            selection_role="primary",
            map_id=496,
            position={"x": 53, "y": 29},
            notes=(),
        )
        compatibility = _compatible_early_present()
        return SnesTemplateRanking(
            source_band=compatibility.source_band,
            ranked_candidates=(
                _ranked_candidate(
                    rank=1,
                    candidate=candidate,
                    compatibility=compatibility,
                    reasons=("catalog prefers this candidate as the primary anchor for its band",),
                ),
            ),
        )

    def _emit_shifted_output(_self: DsSlotWriter, template: bytes, _plan: object) -> bytes:
        return _replace_ds_slot_progress(template, slot_index=0, map_id=474, position=(11, 60))

    monkeypatch.setattr(SnesToDsDirection, "rank_templates", _mock_rank_templates)
    monkeypatch.setattr(
        "saveconv.games.chrono_trigger.directions.snes_to_ds.score_template_compatibility",
        _compatible_early_present,
    )
    monkeypatch.setattr(DsSlotWriter, "apply_plan", _emit_shifted_output)

    assert (
        main(
            [
                "auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    assert captured.out.strip() == str(out_path)
    assert "policy allow" in captured.err
    assert "continuation risky" in captured.err
    report = json.loads(report_path.read_text(encoding="utf-8"))
    converted = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(out_path.read_bytes()), 0)
    assert report["template_selection"]["selection_policy"]["action"] == "allow"
    assert report["template_band_validation"]["classification"] == "shifted"
    assert report["template_band_validation"]["source_output_classification"] == "compatible"
    assert report["template_band_validation"]["output_band"]["band_id"] == "final_approach"
    assert report["outcome_summary"]["continuation_status"] == "risky"
    assert converted.canonical["progress"]["world"] == {"map_id": 474}
    assert converted.canonical["progress"]["position"] == {"x": 11, "y": 60}


def test_main_auto_snes_to_ds_reports_unknown_template_band_validation(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "catalog-template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    def _compatible_early_present(*_args: object, **_kwargs: object) -> TemplateCompatibility:
        early_present = ProgressionBand(
            band_id="early_present",
            label="Early Present",
            confidence="strong",
            map_id=496,
            position={"x": 53, "y": 29},
            reasons=("trusted anchor match",),
        )
        return TemplateCompatibility(
            classification="compatible",
            score=100,
            source_band=early_present,
            target_band=early_present,
            reasons=("same trusted progression band",),
        )

    def _mock_rank_templates(
        self: SnesToDsDirection,
        *,
        source_bytes: bytes,
        source_slot: int,
        include_supporting_only: bool = True,
        top: int | None = None,
    ) -> SnesTemplateRanking:
        del self, source_bytes, source_slot, include_supporting_only, top
        candidate = TemplateCandidate(
            template_id="temp_catalog_slot1",
            fixture_id="fixture",
            family_id="temp_catalog",
            spawn_profile_id="early_present_anchor",
            path=str(ds_template_path),
            slot_number=1,
            band_id="early_present",
            active_party=("Crono", "Marle"),
            support_level="trusted",
            selection_role="primary",
            map_id=496,
            position={"x": 53, "y": 29},
            notes=(),
        )
        compatibility = _compatible_early_present()
        return SnesTemplateRanking(
            source_band=compatibility.source_band,
            ranked_candidates=(
                _ranked_candidate(
                    rank=1,
                    candidate=candidate,
                    compatibility=compatibility,
                    reasons=("catalog prefers this candidate as the primary anchor for its band",),
                ),
            ),
        )

    def _emit_unknown_output(_self: DsSlotWriter, template: bytes, _plan: object) -> bytes:
        return _replace_ds_slot_progress(template, slot_index=0, map_id=123, position=(9, 9))

    monkeypatch.setattr(SnesToDsDirection, "rank_templates", _mock_rank_templates)
    monkeypatch.setattr(
        "saveconv.games.chrono_trigger.directions.snes_to_ds.score_template_compatibility",
        _compatible_early_present,
    )
    monkeypatch.setattr(DsSlotWriter, "apply_plan", _emit_unknown_output)

    assert (
        main(
            [
                "auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    assert captured.out.strip() == str(out_path)
    assert "policy allow" in captured.err
    assert "continuation unknown" in captured.err
    report = json.loads(report_path.read_text(encoding="utf-8"))
    converted = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(out_path.read_bytes()), 0)
    assert report["template_selection"]["selection_policy"]["action"] == "allow"
    assert report["template_band_validation"]["classification"] == "unknown"
    assert report["template_band_validation"]["source_output_classification"] == "compatible"
    assert report["template_band_validation"]["output_band"]["band_id"] == "unknown"
    assert report["outcome_summary"]["continuation_status"] == "unknown"
    assert converted.canonical["progress"]["world"] == {"map_id": 123}
    assert converted.canonical["progress"]["position"] == {"x": 9, "y": 9}


def test_main_auto_snes_to_ds_rejects_incompatible_best_template(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    _write_snes_fixture(snes_path)

    def _mock_rank_templates(
        self: SnesToDsDirection,
        *,
        source_bytes: bytes,
        source_slot: int,
        include_supporting_only: bool = True,
        top: int | None = None,
    ) -> SnesTemplateRanking:
        del self, source_bytes, source_slot, include_supporting_only, top
        candidate = TemplateCandidate(
            template_id="bad_template",
            fixture_id="fixture",
            family_id="bad_template",
            spawn_profile_id="final_approach_stable_anchor",
            path=str(tmp_path / "missing.sav"),
            slot_number=1,
            band_id="final_approach",
            active_party=("Crono", "Marle", "Lucca"),
            support_level="trusted",
            selection_role="primary",
            map_id=474,
            position={"x": 11, "y": 60},
            notes=(),
        )
        compatibility = TemplateCompatibility(
            classification="incompatible",
            score=20,
            source_band=ProgressionBand(
                band_id="unknown",
                label="Unknown",
                confidence="unknown",
                map_id=None,
                position=None,
                reasons=("unknown",),
            ),
            target_band=ProgressionBand(
                band_id="final_approach",
                label="Final Approach / Lavos Area",
                confidence="strong",
                map_id=474,
                position={"x": 11, "y": 60},
                reasons=("trusted template anchor",),
            ),
            reasons=("different progression families",),
        )
        return SnesTemplateRanking(
            source_band=ProgressionBand(
                band_id="unknown",
                label="Unknown",
                confidence="unknown",
                map_id=None,
                position=None,
                reasons=("unknown",),
            ),
            ranked_candidates=(
                _ranked_candidate(
                    rank=1,
                    candidate=candidate,
                    compatibility=compatibility,
                    reasons=("catalog prefers this candidate as the primary anchor for its band",),
                ),
            ),
        )

    monkeypatch.setattr(SnesToDsDirection, "rank_templates", _mock_rank_templates)

    assert (
        main(
            [
                "auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--out",
                str(tmp_path / "result.sav"),
            ]
        )
        == 2
    )
    assert "blocked by the current selection policy" in capsys.readouterr().err


def test_main_auto_snes_to_ds_requires_override_for_risky_real_write(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "catalog-template.sav"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    def _mock_rank_templates(
        self: SnesToDsDirection,
        *,
        source_bytes: bytes,
        source_slot: int,
        include_supporting_only: bool = True,
        top: int | None = None,
    ) -> SnesTemplateRanking:
        del self, source_bytes, source_slot, include_supporting_only, top
        candidate = TemplateCandidate(
            template_id="temp_catalog_slot1",
            fixture_id="fixture",
            family_id="temp_catalog",
            spawn_profile_id="early_present_anchor",
            path=str(ds_template_path),
            slot_number=1,
            band_id="early_present",
            active_party=("Crono", "Marle"),
            support_level="trusted",
            selection_role="primary",
            map_id=496,
            position={"x": 53, "y": 29},
            notes=(),
        )
        compatibility = TemplateCompatibility(
            classification="risky",
            score=80,
            source_band=ProgressionBand(
                band_id="early_present",
                label="Early Present",
                confidence="weak",
                map_id=496,
                position={"x": 53, "y": 29},
                reasons=("source looks like early-present progression",),
            ),
            target_band=ProgressionBand(
                band_id="early_present",
                label="Early Present",
                confidence="strong",
                map_id=496,
                position={"x": 53, "y": 29},
                reasons=("trusted template anchor",),
            ),
            reasons=("same band but weaker source evidence",),
        )
        return SnesTemplateRanking(
            source_band=ProgressionBand(
                band_id="early_present",
                label="Early Present",
                confidence="weak",
                map_id=496,
                position={"x": 53, "y": 29},
                reasons=("source looks like early-present progression",),
            ),
            ranked_candidates=(
                _ranked_candidate(
                    rank=1,
                    candidate=candidate,
                    compatibility=compatibility,
                    reasons=("catalog prefers this candidate as the primary anchor for its band",),
                ),
            ),
        )

    monkeypatch.setattr(SnesToDsDirection, "rank_templates", _mock_rank_templates)

    assert (
        main(
            [
                "auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--out",
                str(tmp_path / "result.sav"),
            ]
        )
        == 2
    )
    assert "--allow-untrusted-template" in capsys.readouterr().err


def test_main_auto_snes_to_ds_requires_override_for_conditional_anchor_real_write(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "catalog-template.sav"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    def _mock_rank_templates(
        self: SnesToDsDirection,
        *,
        source_bytes: bytes,
        source_slot: int,
        include_supporting_only: bool = True,
        top: int | None = None,
    ) -> SnesTemplateRanking:
        del self, source_bytes, source_slot, include_supporting_only, top
        candidate = TemplateCandidate(
            template_id="temp_final_slot1",
            fixture_id="fixture",
            family_id="temp_final",
            spawn_profile_id="final_approach_stable_anchor",
            path=str(ds_template_path),
            slot_number=1,
            band_id="final_approach",
            active_party=("Crono", "Marle", "Lucca"),
            support_level="trusted",
            selection_role="primary",
            map_id=474,
            position={"x": 11, "y": 60},
            notes=(),
        )
        compatibility = TemplateCompatibility(
            classification="compatible",
            score=100,
            source_band=ProgressionBand(
                band_id="final_approach",
                label="Final Approach / Lavos Area",
                confidence="strong",
                map_id=474,
                position={"x": 11, "y": 60},
                reasons=("source looks like final approach",),
            ),
            target_band=ProgressionBand(
                band_id="final_approach",
                label="Final Approach / Lavos Area",
                confidence="strong",
                map_id=474,
                position={"x": 11, "y": 60},
                reasons=("trusted template anchor",),
            ),
            reasons=("same trusted progression band",),
        )
        return SnesTemplateRanking(
            source_band=ProgressionBand(
                band_id="final_approach",
                label="Final Approach / Lavos Area",
                confidence="strong",
                map_id=474,
                position={"x": 11, "y": 60},
                reasons=("source looks like final approach",),
            ),
            ranked_candidates=(
                _ranked_candidate(
                    rank=1,
                    candidate=candidate,
                    compatibility=compatibility,
                    reasons=("catalog prefers this candidate as the primary anchor for its band",),
                ),
            ),
        )

    monkeypatch.setattr(SnesToDsDirection, "rank_templates", _mock_rank_templates)

    assert (
        main(
            [
                "auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--out",
                str(tmp_path / "result.sav"),
            ]
        )
        == 2
    )
    assert "--allow-untrusted-template" in capsys.readouterr().err


def test_main_auto_snes_to_ds_allows_override_for_conditional_final_approach_write(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "catalog-template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_final_approach_fixture(snes_path)
    _write_ds_final_approach_fixture(ds_template_path)

    def _compatible_final_approach(*_args: object, **_kwargs: object) -> TemplateCompatibility:
        final_approach = ProgressionBand(
            band_id="final_approach",
            label="Final Approach / Lavos Area",
            confidence="strong",
            map_id=474,
            position={"x": 11, "y": 60},
            reasons=("trusted endgame anchor match",),
        )
        return TemplateCompatibility(
            classification="compatible",
            score=100,
            source_band=final_approach,
            target_band=final_approach,
            reasons=("same trusted progression band",),
        )

    def _mock_rank_templates(
        self: SnesToDsDirection,
        *,
        source_bytes: bytes,
        source_slot: int,
        include_supporting_only: bool = True,
        top: int | None = None,
    ) -> SnesTemplateRanking:
        del self, source_bytes, source_slot, include_supporting_only, top
        candidate = TemplateCandidate(
            template_id="temp_final_slot1",
            fixture_id="fixture",
            family_id="temp_final",
            spawn_profile_id="final_approach_stable_anchor",
            path=str(ds_template_path),
            slot_number=1,
            band_id="final_approach",
            active_party=("Crono", "Marle", "Lucca"),
            support_level="trusted",
            selection_role="primary",
            map_id=474,
            position={"x": 11, "y": 60},
            notes=(),
        )
        compatibility = _compatible_final_approach()
        return SnesTemplateRanking(
            source_band=compatibility.source_band,
            ranked_candidates=(
                _ranked_candidate(
                    rank=1,
                    candidate=candidate,
                    compatibility=compatibility,
                    reasons=("catalog prefers this candidate as the primary anchor for its band",),
                ),
            ),
        )

    monkeypatch.setattr(SnesToDsDirection, "rank_templates", _mock_rank_templates)
    monkeypatch.setattr(
        "saveconv.games.chrono_trigger.directions.snes_to_ds.score_template_compatibility",
        _compatible_final_approach,
    )

    assert (
        main(
            [
                "auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--allow-untrusted-template",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    assert captured.out.strip() == str(out_path)
    assert "policy require_override" in captured.err
    report = json.loads(report_path.read_text(encoding="utf-8"))
    converted = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(out_path.read_bytes()), 0)
    assert report["template_selection"]["selection_policy"]["action"] == "require_override"
    assert report["template_selection"]["spawn_safety"]["level"] == "conditional_anchor"
    assert report["template_selection"]["override_used"] is True
    assert report["template_compatibility"]["classification"] == "compatible"
    assert report["template_band_validation"]["classification"] == "matches_template"
    assert report["template_band_validation"]["output_band"]["band_id"] == "final_approach"
    assert report["outcome_summary"]["continuation_status"] == "risky"
    assert converted.canonical["progress"]["world"] == {"map_id": 474}
    assert converted.canonical["progress"]["position"] == {"x": 11, "y": 60}


def test_main_auto_snes_to_ds_dry_run_writes_report_with_decisions_file(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "catalog-template.sav"
    report_path = tmp_path / "report.json"
    decisions_path = tmp_path / "decisions.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)
    decisions_path.write_text(
        json.dumps(
            {
                "game": "chrono-trigger",
                "decisions": [
                    {
                        "decision_id": "party.toggle",
                        "field": "canonical.party.active",
                        "resolution": "skip",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    def _mock_rank_templates(
        self: SnesToDsDirection,
        *,
        source_bytes: bytes,
        source_slot: int,
        include_supporting_only: bool = True,
        top: int | None = None,
    ) -> SnesTemplateRanking:
        del self, source_bytes, source_slot, include_supporting_only, top
        candidate = TemplateCandidate(
            template_id="temp_catalog_slot1",
            fixture_id="fixture",
            family_id="temp_catalog",
            spawn_profile_id="early_present_anchor",
            path=str(ds_template_path),
            slot_number=1,
            band_id="early_present",
            active_party=("Crono", "Marle"),
            support_level="trusted",
            selection_role="primary",
            map_id=496,
            position={"x": 53, "y": 29},
            notes=(),
        )
        compatibility = TemplateCompatibility(
            classification="risky",
            score=80,
            source_band=ProgressionBand(
                band_id="early_present",
                label="Early Present",
                confidence="weak",
                map_id=496,
                position={"x": 53, "y": 29},
                reasons=("source looks like early-present progression",),
            ),
            target_band=ProgressionBand(
                band_id="early_present",
                label="Early Present",
                confidence="strong",
                map_id=496,
                position={"x": 53, "y": 29},
                reasons=("trusted template anchor",),
            ),
            reasons=("same band but weaker source evidence",),
        )
        return SnesTemplateRanking(
            source_band=ProgressionBand(
                band_id="early_present",
                label="Early Present",
                confidence="weak",
                map_id=496,
                position={"x": 53, "y": 29},
                reasons=("source looks like early-present progression",),
            ),
            ranked_candidates=(
                _ranked_candidate(
                    rank=1,
                    candidate=candidate,
                    compatibility=compatibility,
                    reasons=("catalog prefers this candidate as the primary anchor for its band",),
                ),
            ),
        )

    monkeypatch.setattr(SnesToDsDirection, "rank_templates", _mock_rank_templates)

    assert (
        main(
            [
                "auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--dry-run",
                "--json-report",
                str(report_path),
                "--decisions-file",
                str(decisions_path),
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    plan = json.loads(captured.out)
    assert "selected template: temp_catalog_slot1" in captured.err
    assert "policy require_override" in captured.err
    assert "outcome: transferred names" in captured.err
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert plan["meta"]["source_slot"] == 0
    assert report["template_selection"]["template_id"] == "temp_catalog_slot1"
    assert report["template_selection"]["family_id"] == "temp_catalog"
    assert report["template_selection"]["active_party"] == ["Crono", "Marle"]
    assert report["template_selection"]["party_match"]["classification"] == "exact"
    assert report["template_selection"]["selection_policy"]["action"] == "require_override"
    assert report["template_selection"]["spawn_safety"]["level"] == "trusted_anchor"
    assert report["template_selection"]["override_used"] is False
    assert report["template_band_validation"] is None
    assert report["outcome_summary"]["continuation_status"] == "risky"


def test_main_auto_snes_to_ds_dry_run_does_not_mark_override_used_when_flag_is_passed(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "catalog-template.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    def _mock_rank_templates(
        self: SnesToDsDirection,
        *,
        source_bytes: bytes,
        source_slot: int,
        include_supporting_only: bool = True,
        top: int | None = None,
    ) -> SnesTemplateRanking:
        del self, source_bytes, source_slot, include_supporting_only, top
        candidate = TemplateCandidate(
            template_id="temp_catalog_slot1",
            fixture_id="fixture",
            family_id="temp_catalog",
            spawn_profile_id="early_present_anchor",
            path=str(ds_template_path),
            slot_number=1,
            band_id="early_present",
            active_party=("Crono", "Marle"),
            support_level="trusted",
            selection_role="primary",
            map_id=496,
            position={"x": 53, "y": 29},
            notes=(),
        )
        compatibility = TemplateCompatibility(
            classification="risky",
            score=80,
            source_band=ProgressionBand(
                band_id="early_present",
                label="Early Present",
                confidence="weak",
                map_id=496,
                position={"x": 53, "y": 29},
                reasons=("source looks like early-present progression",),
            ),
            target_band=ProgressionBand(
                band_id="early_present",
                label="Early Present",
                confidence="strong",
                map_id=496,
                position={"x": 53, "y": 29},
                reasons=("trusted template anchor",),
            ),
            reasons=("same band but weaker source evidence",),
        )
        return SnesTemplateRanking(
            source_band=ProgressionBand(
                band_id="early_present",
                label="Early Present",
                confidence="weak",
                map_id=496,
                position={"x": 53, "y": 29},
                reasons=("source looks like early-present progression",),
            ),
            ranked_candidates=(
                _ranked_candidate(
                    rank=1,
                    candidate=candidate,
                    compatibility=compatibility,
                    reasons=("catalog prefers this candidate as the primary anchor for its band",),
                ),
            ),
        )

    monkeypatch.setattr(SnesToDsDirection, "rank_templates", _mock_rank_templates)

    assert (
        main(
            [
                "auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--dry-run",
                "--allow-untrusted-template",
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    assert "selected template: temp_catalog_slot1" in captured.err
    assert "policy require_override" in captured.err
    assert "override used" not in captured.err
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["template_selection"]["selection_policy"]["action"] == "require_override"
    assert report["template_selection"]["override_used"] is False


def test_main_auto_snes_to_ds_rejects_empty_catalog(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    _write_snes_fixture(snes_path)

    def _mock_rank_templates(
        self: SnesToDsDirection,
        *,
        source_bytes: bytes,
        source_slot: int,
        include_supporting_only: bool = True,
        top: int | None = None,
    ) -> SnesTemplateRanking:
        del self, source_bytes, source_slot, include_supporting_only, top
        return SnesTemplateRanking(
            source_band=ProgressionBand(
                band_id="unknown",
                label="Unknown",
                confidence="unknown",
                map_id=None,
                position=None,
                reasons=("unknown",),
            ),
            ranked_candidates=(),
        )

    monkeypatch.setattr(SnesToDsDirection, "rank_templates", _mock_rank_templates)

    assert (
        main(
            [
                "auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--out",
                str(tmp_path / "result.sav"),
            ]
        )
        == 2
    )
    assert "no curated DS templates are available" in capsys.readouterr().err


def test_main_snes_to_ds_defaults_to_dsv_output_for_dsv_template(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.dsv"
    out_path = tmp_path / "result.dsv"
    _write_snes_fixture(snes_path)
    raw_template = tmp_path / "template.sav"
    _write_ds_raw_fixture(raw_template)
    ds_template_path.write_bytes(DsDsvAdapter().wrap(raw_template.read_bytes()))

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
            ]
        )
        == 0
    )

    assert capsys.readouterr().out.strip() == str(out_path)
    reparsed = DsDsvAdapter().parse(out_path.read_bytes())
    converted = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(reparsed.raw_bytes), 1)
    assert converted.canonical["resources"]["gold"] == 654321


def test_main_snes_to_ds_dry_run_prints_plan_json(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--dry-run",
                "--print-plan",
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["meta"]["source_slot"] == 0
    assert payload["meta"]["target_slot"] == 1
    assert payload["meta"]["target_profile"] == "chrono_trigger.ds.safe_v1"
    assert set(payload["owned_field_groups"]) == {"names", "party", "resources"}
    assert not any(
        write["field"] == "canonical.characters.Crono.level" for write in payload["writes"]
    )
    assert not any(write["field"] == "canonical.progress.timer" for write in payload["writes"])
    assert any(write["field"] == "canonical.party.active[2]" for write in payload["writes"])
    assert "Preview: names, gold and save counts, party." in captured.err


def test_main_snes_to_ds_dry_run_supports_safe_v2_target_profile(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    report_path = tmp_path / "report.json"
    _write_snes_v2_inventory_fixture(snes_path)
    _write_ds_v2_inventory_fixture(ds_template_path)

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--target-profile",
                "chrono_trigger.ds.safe_v2",
                "--dry-run",
                "--print-plan",
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert payload["meta"]["target_profile"] == "chrono_trigger.ds.safe_v2"
    assert "inventory" in payload["owned_field_groups"]
    assert report["template_compatibility"]["classification"] == "risky"
    assert report["template_band_validation"] is None
    assert report["outcome_summary"]["continuation_status"] == "risky"
    assert any(
        write["field"] == "canonical.inventory.consumable[0].count" for write in payload["writes"]
    )
    assert not any(".key_item[" in write["field"] for write in payload["writes"])
    assert any(
        feature["field"] == "canonical.inventory.key_item"
        for feature in report["preserved_target_features"]
    )
    assert "Preview: names, gold and save counts, party, character stats" in captured.err


def test_main_snes_to_ds_dry_run_can_write_report_file(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--dry-run",
                "--print-plan",
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )

    payload = json.loads(capsys.readouterr().out)
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert payload["meta"]["target_slot"] == 1
    assert report["meta"]["target_slot"] == 1
    assert report["meta"]["target_format"] == "ds-raw"
    assert report["outcome_summary"]["transferred"] == [
        "names",
        "resources",
        "party",
    ]


def test_main_snes_to_ds_dry_run_report_tracks_forced_dsv_output_format(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--dry-run",
                "--print-plan",
                "--output-dsv",
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )

    payload = json.loads(capsys.readouterr().out)
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert payload["meta"]["target_format"] == "ds-raw"
    assert report["meta"]["target_format"] == "ds-dsv"


def test_main_snes_to_ds_defaults_output_path(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
            ]
        )
        == 0
    )
    assert "template-continued.sav" in capsys.readouterr().err
    assert (tmp_path / "template-continued.sav").exists()


def test_main_snes_to_ds_can_force_raw_output_from_dsv_template(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.dsv"
    out_path = tmp_path / "result.sav"
    _write_snes_fixture(snes_path)
    raw_template = tmp_path / "template.sav"
    _write_ds_raw_fixture(raw_template)
    ds_template_path.write_bytes(DsDsvAdapter().wrap(raw_template.read_bytes()))

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
                "--output-raw",
            ]
        )
        == 0
    )

    assert capsys.readouterr().out.strip() == str(out_path)
    assert not out_path.read_bytes().endswith(b"|-DESMUME SAVE-|")


def test_main_snes_to_ds_default_profile_writes_inventory(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_v2_inventory_fixture(snes_path)
    _write_ds_v2_inventory_fixture(ds_template_path)

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    assert captured.out.strip() == str(out_path)
    converted = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(out_path.read_bytes()), 1)
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["meta"]["target_profile"] == "chrono_trigger.ds.default"
    assert report["outcome_summary"]["resolution_status"] == "resolved"
    assert report["outcome_summary"]["continuation_status"] == "risky"
    assert (
        "canonical.inventory.consumable[0x4090]"
        in report["outcome_summary"]["preservation_posture"]["source_absent"]
    )
    assert (
        "canonical.inventory.consumable[0x4090]"
        not in report["outcome_summary"]["preservation_posture"]["unresolved_mapping"]
    )
    assert converted.canonical["inventory"]["native_items"][:4] == [
        {"category": "weapon", "ds_id": 0x0005, "count": 2},
        {"category": "weapon", "ds_id": 0x0001, "count": 1},
        {"category": "consumable", "ds_id": 0x4001, "count": 10},
        {"category": "consumable", "ds_id": 0x4090, "count": 1},
    ]
    assert any(
        feature["field"] == "canonical.inventory.key_item"
        for feature in report["preserved_target_features"]
    )
    assert (
        "Kept from the destination:" in captured.err
        and "Moved: names, gold and save counts, party, character stats" in captured.err
    )


def test_main_auto_snes_to_ds_default_profile_writes_inventory_and_preserves_template_progress(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "catalog-template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_v2_inventory_late_open_fixture(snes_path)
    _write_ds_v2_inventory_fixture(ds_template_path)

    def _risky_early_present(*_args: object, **_kwargs: object) -> TemplateCompatibility:
        return TemplateCompatibility(
            classification="risky",
            score=80,
            source_band=ProgressionBand(
                band_id="late_open_hub",
                label="End of Time / Late-Open Hub",
                confidence="strong",
                map_id=464,
                position={"x": 24, "y": 22},
                reasons=("source looks like late-open progression",),
            ),
            target_band=ProgressionBand(
                band_id="early_present",
                label="Early Present",
                confidence="strong",
                map_id=496,
                position={"x": 53, "y": 29},
                reasons=("trusted template anchor",),
            ),
            reasons=("template remains usable but progression stays template-dependent",),
        )

    def _mock_rank_templates(
        self: SnesToDsDirection,
        *,
        source_bytes: bytes,
        source_slot: int,
        include_supporting_only: bool = True,
        top: int | None = None,
    ) -> SnesTemplateRanking:
        del self, source_bytes, source_slot, include_supporting_only, top
        candidate = TemplateCandidate(
            template_id="temp_catalog_slot2",
            fixture_id="fixture",
            family_id="temp_catalog",
            spawn_profile_id="early_present_anchor",
            path=str(ds_template_path),
            slot_number=2,
            band_id="early_present",
            active_party=("Crono", "Marle"),
            support_level="trusted",
            selection_role="primary",
            map_id=496,
            position={"x": 53, "y": 29},
            notes=(),
        )
        compatibility = _risky_early_present()
        return SnesTemplateRanking(
            source_band=compatibility.source_band,
            ranked_candidates=(
                _ranked_candidate(
                    rank=1,
                    candidate=candidate,
                    compatibility=compatibility,
                    reasons=("catalog prefers this candidate as the primary anchor for its band",),
                ),
            ),
        )

    monkeypatch.setattr(SnesToDsDirection, "rank_templates", _mock_rank_templates)
    monkeypatch.setattr(
        "saveconv.games.chrono_trigger.directions.snes_to_ds.score_template_compatibility",
        _risky_early_present,
    )

    assert (
        main(
            [
                "auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--allow-untrusted-template",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    assert captured.out.strip() == str(out_path)
    converted = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(out_path.read_bytes()), 1)
    report = json.loads(report_path.read_text(encoding="utf-8"))
    progress = converted.canonical["progress"]
    assert report["meta"]["target_profile"] == "chrono_trigger.ds.default"
    assert report["template_selection"]["selection_policy"]["action"] == "require_override"
    assert report["template_selection"]["override_used"] is True
    assert report["template_compatibility"]["classification"] == "risky"
    assert report["template_band_validation"]["classification"] == "matches_template"
    assert report["template_band_validation"]["output_band"]["band_id"] == "early_present"
    assert report["outcome_summary"]["continuation_status"] == "risky"
    assert converted.canonical["inventory"]["native_items"][:4] == [
        {"category": "weapon", "ds_id": 0x0005, "count": 2},
        {"category": "weapon", "ds_id": 0x0001, "count": 1},
        {"category": "consumable", "ds_id": 0x4001, "count": 10},
        {"category": "consumable", "ds_id": 0x4090, "count": 1},
    ]
    assert progress["world"] == {"map_id": 496}
    assert progress["position"] == {"x": 53, "y": 29}
    assert any(
        feature["field"] == "canonical.inventory.key_item"
        for feature in report["preserved_target_features"]
    )
    assert "continuation risky" in captured.err


def test_main_snes_to_ds_can_force_dsv_output_from_raw_template(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.dsv"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
                "--output-dsv",
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )

    assert capsys.readouterr().out.strip() == str(out_path)
    assert out_path.read_bytes().endswith(b"|-DESMUME SAVE-|")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["meta"]["target_format"] == "ds-dsv"
    assert report["byte_diff_summary"]["comparison_space"] == "artifact"
    assert report["byte_diff_summary"]["before_size"] == MIN_FILE_SIZE
    assert report["byte_diff_summary"]["after_size"] > MIN_FILE_SIZE
    assert report["byte_diff_summary"]["output_format"] == "ds-dsv"


def test_main_snes_to_ds_rejects_structured_invalid_footer_tail_for_sav_path(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.sav"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)
    ds_template_path.write_bytes(
        ds_template_path.read_bytes()
        + build_dsv_footer_bytes(
            actually_written_size=MIN_FILE_SIZE,
            padded_size=0xFFFFFFFF,
            save_type=7,
            address_size=2,
            save_size=65536,
            version_number=0,
        )
    )

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
            ]
        )
        == 2
    )
    assert "ambiguous DS template" in capsys.readouterr().err


def test_main_snes_to_ds_rejects_invalid_dsv_cookie_tail_with_dsv_hint(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.sav"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)
    ds_template_path.write_bytes(ds_template_path.read_bytes() + b"\xaa|-DESMUME SAVE-|")

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--template-dsv",
                "--out",
                str(out_path),
            ]
        )
        == 2
    )
    assert "malformed DeSmuME .dsv template" in capsys.readouterr().err


def test_main_snes_to_ds_treats_structured_invalid_footer_tail_as_raw_with_hint(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.sav"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)
    ds_template_path.write_bytes(
        ds_template_path.read_bytes()
        + build_dsv_footer_bytes(
            actually_written_size=MIN_FILE_SIZE,
            padded_size=0xFFFFFFFF,
            save_type=7,
            address_size=2,
            save_size=65536,
            version_number=0,
        )
    )

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--template-raw",
                "--out",
                str(out_path),
            ]
        )
        == 0
    )
    assert capsys.readouterr().out.strip() == str(out_path)


def test_main_snes_to_ds_rejects_malformed_dsv_for_dsv_path(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.dsv"
    out_path = tmp_path / "result.dsv"
    _write_snes_fixture(snes_path)
    raw_template = tmp_path / "template.sav"
    _write_ds_raw_fixture(raw_template)
    ds_template_path.write_bytes(DsDsvAdapter().wrap(raw_template.read_bytes()))
    malformed = bytearray(ds_template_path.read_bytes())
    malformed[-36:-32] = (0xFFFFFFFF).to_bytes(4, "little")
    ds_template_path.write_bytes(bytes(malformed))

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
            ]
        )
        == 2
    )
    assert "ambiguous DS template" in capsys.readouterr().err


def test_main_snes_to_ds_rejects_zero_padded_size_dsv_for_dsv_path(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.dsv"
    out_path = tmp_path / "result.dsv"
    _write_snes_fixture(snes_path)
    raw_template = tmp_path / "template.sav"
    _write_ds_raw_fixture(raw_template)
    ds_template_path.write_bytes(DsDsvAdapter().wrap(raw_template.read_bytes()))
    malformed = bytearray(ds_template_path.read_bytes())
    malformed[-36:-32] = (0).to_bytes(4, "little")
    ds_template_path.write_bytes(bytes(malformed))

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
            ]
        )
        == 2
    )
    assert "ambiguous DS template" in capsys.readouterr().err


def test_main_snes_to_ds_rejects_malformed_dsv_for_dsv_path_with_hint(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.dsv"
    out_path = tmp_path / "result.dsv"
    _write_snes_fixture(snes_path)
    raw_template = tmp_path / "template.sav"
    _write_ds_raw_fixture(raw_template)
    ds_template_path.write_bytes(DsDsvAdapter().wrap(raw_template.read_bytes()))
    malformed = bytearray(ds_template_path.read_bytes())
    malformed[-36:-32] = (0xFFFFFFFF).to_bytes(4, "little")
    ds_template_path.write_bytes(bytes(malformed))

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--template-dsv",
                "--out",
                str(out_path),
            ]
        )
        == 2
    )
    assert "malformed DeSmuME .dsv template" in capsys.readouterr().err


def test_main_snes_to_ds_rejects_malformed_dsv_renamed_to_sav_path(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "renamed-template.sav"
    out_path = tmp_path / "result.sav"
    _write_snes_fixture(snes_path)
    raw_template = tmp_path / "template.sav"
    _write_ds_raw_fixture(raw_template)
    ds_template_path.write_bytes(DsDsvAdapter().wrap(raw_template.read_bytes()))
    malformed = bytearray(ds_template_path.read_bytes())
    malformed[-36:-32] = (0xFFFFFFFF).to_bytes(4, "little")
    ds_template_path.write_bytes(bytes(malformed))

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
            ]
        )
        == 2
    )
    assert "ambiguous DS template" in capsys.readouterr().err


def test_main_snes_to_ds_rejects_output_and_report_path_collisions(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    shared_path = tmp_path / "shared.bin"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(shared_path),
                "--json-report",
                str(shared_path),
            ]
        )
        == 2
    )
    assert "must not reuse the same path" in capsys.readouterr().err


def test_main_snes_to_ds_rejects_report_path_that_matches_input(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.sav"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
                "--json-report",
                str(ds_template_path),
            ]
        )
        == 2
    )
    assert "must not reuse the same path" in capsys.readouterr().err


def test_main_snes_to_ds_rejects_decisions_file_path_collision(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    decisions_path = tmp_path / "decisions.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)
    decisions_path.write_text(
        json.dumps({"applied_decisions": []}) + "\n",
        encoding="utf-8",
    )

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(decisions_path),
                "--decisions-file",
                str(decisions_path),
            ]
        )
        == 2
    )
    assert "must not reuse the same path" in capsys.readouterr().err


def test_main_snes_to_ds_rejects_hard_link_alias_collision(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    snes_alias_path = tmp_path / "source-link.srm"
    ds_template_path = tmp_path / "template.sav"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)
    snes_alias_path.hardlink_to(snes_path)

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(snes_alias_path),
            ]
        )
        == 2
    )
    assert "must not reuse the same path" in capsys.readouterr().err


def test_main_snes_to_ds_ignores_samefile_oserror_during_collision_check(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.sav"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    def broken_samefile(self: Path, other: Path) -> bool:
        raise OSError("simulated samefile failure")

    monkeypatch.setattr(type(snes_path), "samefile", broken_samefile)

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
            ]
        )
        == 0
    )
    assert capsys.readouterr().out.strip() == str(out_path)


def test_main_snes_to_ds_returns_error_for_invalid_input(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.sav"
    _write_ds_raw_fixture(ds_template_path)

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(tmp_path / "missing.srm"),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
            ]
        )
        == 2
    )
    assert "error:" in capsys.readouterr().err


def test_main_snes_to_ds_returns_error_for_output_write_failure(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "missing" / "result.sav"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
            ]
        )
        == 2
    )
    assert "error:" in capsys.readouterr().err


def test_main_snes_to_ds_rolls_back_output_when_report_commit_fails(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)
    out_path.write_bytes(b"original output")
    report_path.write_text('{"original": true}\n', encoding="utf-8")

    original_replace = cli_module.os.replace
    failure_injected = False

    def flaky_replace(src: str | Path, dst: str | Path) -> None:
        nonlocal failure_injected
        destination = Path(dst)
        if destination == report_path and not failure_injected:
            failure_injected = True
            raise OSError("simulated report commit failure")
        original_replace(src, dst)

    monkeypatch.setattr("saveconv.cli.os.replace", flaky_replace)

    assert (
        main(
            [
                "snes-to-ds",
                "--force",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 2
    )

    err = capsys.readouterr().err
    assert "simulated report commit failure" in err
    assert out_path.read_bytes() == b"original output"
    assert report_path.read_text(encoding="utf-8") == '{"original": true}\n'


def test_main_snes_to_ds_cleans_up_temp_files_after_internal_stage_failure(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    def broken_fdopen(file_descriptor: int, mode: str):  # type: ignore[no-untyped-def]
        cli_module.os.close(file_descriptor)
        raise OSError("simulated temp write failure")

    monkeypatch.setattr("saveconv.cli.os.fdopen", broken_fdopen)

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--dry-run",
                "--print-plan",
                "--json-report",
                str(report_path),
            ]
        )
        == 2
    )

    assert "simulated temp write failure" in capsys.readouterr().err
    assert not report_path.exists()
    temp_files = tuple(path for path in tmp_path.iterdir() if path.name.endswith(".tmp"))
    assert temp_files == ()


def test_main_snes_to_ds_cleans_up_partial_temp_files_when_second_stage_fails(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    original_fdopen = cli_module.os.fdopen
    call_count = 0

    def flaky_fdopen(file_descriptor: int, mode: str):  # type: ignore[no-untyped-def]
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            cli_module.os.close(file_descriptor)
            raise OSError("simulated second stage failure")
        return original_fdopen(file_descriptor, mode)

    monkeypatch.setattr("saveconv.cli.os.fdopen", flaky_fdopen)

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 2
    )

    assert "simulated second stage failure" in capsys.readouterr().err
    assert not out_path.exists()
    assert not report_path.exists()
    temp_files = tuple(path for path in tmp_path.iterdir() if path.name.endswith(".tmp"))
    assert temp_files == ()


def test_main_snes_to_ds_restores_remaining_backups_when_one_backup_is_missing(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)
    out_path.write_bytes(b"original output")
    report_path.write_text('{"original": true}\n', encoding="utf-8")

    original_replace = cli_module.os.replace
    failure_injected = False

    def flaky_replace(src: str | Path, dst: str | Path) -> None:
        nonlocal failure_injected
        destination = Path(dst)
        if destination == report_path and not failure_injected:
            failure_injected = True
            for backup_path in tmp_path.glob(f".{report_path.name}.*.bak"):
                backup_path.unlink()
            raise OSError("simulated report commit failure")
        original_replace(src, dst)

    monkeypatch.setattr("saveconv.cli.os.replace", flaky_replace)

    assert (
        main(
            [
                "snes-to-ds",
                "--force",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 2
    )

    assert "simulated report commit failure" in capsys.readouterr().err
    assert out_path.read_bytes() == b"original output"
    assert not report_path.exists()


def test_main_snes_to_ds_restores_existing_targets_when_second_backup_fails(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)
    out_path.write_bytes(b"original output")
    report_path.write_text('{"original": true}\n', encoding="utf-8")

    original_replace = cli_module.os.replace

    def flaky_replace(src: str | Path, dst: str | Path) -> None:
        destination = Path(dst)
        if destination.name.startswith(f".{report_path.name}.") and destination.suffix == ".bak":
            raise OSError("simulated second backup failure")
        original_replace(src, dst)

    monkeypatch.setattr("saveconv.cli.os.replace", flaky_replace)

    assert (
        main(
            [
                "snes-to-ds",
                "--force",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 2
    )

    assert "simulated second backup failure" in capsys.readouterr().err
    assert out_path.read_bytes() == b"original output"
    assert report_path.read_text(encoding="utf-8") == '{"original": true}\n'
    backup_files = tuple(path for path in tmp_path.iterdir() if path.name.endswith(".bak"))
    assert backup_files == ()


def test_main_snes_to_ds_restores_existing_targets_when_second_backup_allocation_fails(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)
    out_path.write_bytes(b"original output")
    report_path.write_text('{"original": true}\n', encoding="utf-8")

    original_mkstemp: Callable[..., tuple[int, str]] = cli_module.tempfile.mkstemp
    call_count = 0

    def flaky_mkstemp(
        suffix: str | None = None,
        prefix: str | None = None,
        dir: str | None = None,
        text: bool = False,
    ) -> tuple[int, str]:
        nonlocal call_count
        call_count += 1
        if call_count == 4:
            raise OSError("simulated second backup allocation failure")
        return original_mkstemp(suffix=suffix, prefix=prefix, dir=dir, text=text)

    monkeypatch.setattr("saveconv.cli.tempfile.mkstemp", flaky_mkstemp)

    assert (
        main(
            [
                "snes-to-ds",
                "--force",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 2
    )

    assert "simulated second backup allocation failure" in capsys.readouterr().err
    assert out_path.read_bytes() == b"original output"
    assert report_path.read_text(encoding="utf-8") == '{"original": true}\n'
    backup_files = tuple(path for path in tmp_path.iterdir() if path.name.endswith(".bak"))
    assert backup_files == ()


def test_main_snes_to_ds_preserves_backup_files_when_restore_fails(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)
    out_path.write_bytes(b"original output")
    report_path.write_text('{"original": true}\n', encoding="utf-8")

    original_replace = cli_module.os.replace
    commit_failure_injected = False
    restore_failure_injected = False

    def flaky_replace(src: str | Path, dst: str | Path) -> None:
        nonlocal commit_failure_injected, restore_failure_injected
        source_path = Path(src)
        destination = Path(dst)
        if destination == report_path and not commit_failure_injected:
            commit_failure_injected = True
            raise OSError("simulated report commit failure")
        if (
            source_path.name.endswith(".bak")
            and destination == out_path
            and not restore_failure_injected
        ):
            restore_failure_injected = True
            raise OSError("simulated restore failure")
        original_replace(src, dst)

    monkeypatch.setattr("saveconv.cli.os.replace", flaky_replace)

    assert (
        main(
            [
                "snes-to-ds",
                "--force",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 2
    )

    captured = capsys.readouterr()
    assert "rollback failed; backup files preserved" in captured.err
    assert out_path.exists()
    backup_files = tuple(path for path in tmp_path.iterdir() if path.name.endswith(".bak"))
    assert backup_files


def test_main_snes_to_ds_reports_output_unlink_failure_during_rollback(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)
    report_path.write_text('{"original": true}\n', encoding="utf-8")

    original_replace = cli_module.os.replace
    original_unlink = Path.unlink
    commit_failure_injected = False

    def flaky_replace(src: str | Path, dst: str | Path) -> None:
        nonlocal commit_failure_injected
        destination = Path(dst)
        if destination == report_path and not commit_failure_injected:
            commit_failure_injected = True
            raise OSError("simulated report commit failure")
        original_replace(src, dst)

    def flaky_unlink(self: Path, missing_ok: bool = False) -> None:
        if self == out_path:
            raise OSError("simulated committed output unlink failure")
        original_unlink(self, missing_ok=missing_ok)

    monkeypatch.setattr("saveconv.cli.os.replace", flaky_replace)
    monkeypatch.setattr(Path, "unlink", flaky_unlink)

    assert (
        main(
            [
                "snes-to-ds",
                "--force",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 2
    )

    captured = capsys.readouterr()
    assert "rollback failed; backup files preserved" in captured.err
    assert out_path.exists()
    assert out_path.read_bytes()
    assert report_path.read_text(encoding="utf-8") == '{"original": true}\n'


def test_main_snes_to_ds_ignores_output_unlink_failure_when_backup_restore_succeeds(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)
    out_path.write_bytes(b"original output")
    report_path.write_text('{"original": true}\n', encoding="utf-8")

    original_replace = cli_module.os.replace
    original_unlink = Path.unlink
    commit_failure_injected = False

    def flaky_replace(src: str | Path, dst: str | Path) -> None:
        nonlocal commit_failure_injected
        destination = Path(dst)
        if destination == report_path and not commit_failure_injected:
            commit_failure_injected = True
            raise OSError("simulated report commit failure")
        original_replace(src, dst)

    def flaky_unlink(self: Path, missing_ok: bool = False) -> None:
        if self == out_path:
            raise OSError("simulated committed output unlink failure")
        original_unlink(self, missing_ok=missing_ok)

    monkeypatch.setattr("saveconv.cli.os.replace", flaky_replace)
    monkeypatch.setattr(Path, "unlink", flaky_unlink)

    assert (
        main(
            [
                "snes-to-ds",
                "--force",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 2
    )

    captured = capsys.readouterr()
    assert "simulated report commit failure" in captured.err
    assert "rollback failed; backup files preserved" not in captured.err
    assert out_path.read_bytes() == b"original output"
    assert report_path.read_text(encoding="utf-8") == '{"original": true}\n'
    backup_files = tuple(path for path in tmp_path.iterdir() if path.name.endswith(".bak"))
    assert backup_files == ()


def test_main_snes_to_ds_preserves_backup_files_when_backup_rollback_fails(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)
    out_path.write_bytes(b"original output")
    report_path.write_text('{"original": true}\n', encoding="utf-8")

    original_replace = cli_module.os.replace

    def flaky_replace(src: str | Path, dst: str | Path) -> None:
        source_path = Path(src)
        destination = Path(dst)
        if destination.name.startswith(f".{report_path.name}.") and destination.suffix == ".bak":
            raise OSError("simulated second backup failure")
        if source_path.name.endswith(".bak") and destination == out_path:
            raise OSError("simulated backup rollback restore failure")
        original_replace(src, dst)

    monkeypatch.setattr("saveconv.cli.os.replace", flaky_replace)

    assert (
        main(
            [
                "snes-to-ds",
                "--force",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--out",
                str(out_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 2
    )

    captured = capsys.readouterr()
    assert "rollback failed; backup files preserved" in captured.err
    assert not out_path.exists()
    backup_files = tuple(path for path in tmp_path.iterdir() if path.name.endswith(".bak"))
    assert backup_files


def test_main_snes_to_ds_dry_run_report_failure_emits_no_stdout(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    report_path = tmp_path / "report.json"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    def broken_fdopen(file_descriptor: int, mode: str):  # type: ignore[no-untyped-def]
        cli_module.os.close(file_descriptor)
        raise OSError("simulated dry-run report failure")

    monkeypatch.setattr("saveconv.cli.os.fdopen", broken_fdopen)

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--dry-run",
                "--print-plan",
                "--json-report",
                str(report_path),
            ]
        )
        == 2
    )

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "simulated dry-run report failure" in captured.err


def test_main_snes_to_ds_dry_run_returns_error_for_invalid_template(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)
    raw = bytearray(ds_template_path.read_bytes())
    raw[SLOT_BASE + SLOT_SIZE + MONEY_OFFSET] ^= 0x01
    ds_template_path.write_bytes(bytes(raw))

    assert (
        main(
            [
                "snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.safe_v1",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--ds-template",
                str(ds_template_path),
                "--ds-slot",
                "2",
                "--dry-run",
                "--print-plan",
            ]
        )
        == 2
    )
    assert "error:" in capsys.readouterr().err
