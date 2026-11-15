from __future__ import annotations

# pyright: reportPrivateUsage=false
import hashlib
import json
from dataclasses import replace
from importlib.metadata import version
from pathlib import Path
from typing import Any, cast

import pytest

import saveconv.games.chrono_trigger.template_compatibility as tc
from games.chrono_trigger.synthetic import ds_slot, initialize_save, snes_slot
from saveconv import __version__
from saveconv.cli import (
    _finalize_execution_output,
    _json_bytes,
    _report_outcome_summary,
    build_parser,
    main,
)
from saveconv.cli_sidecar import SidecarInput, SidecarPaths
from saveconv.core.errors import SaveconvError
from saveconv.core.paths import _raise_for_existing_alias
from saveconv.core.plans.conversion_plan import ConversionPlan, PlanIssue, PlanMeta, error_summary
from saveconv.core.plans.report import ConversionReport
from saveconv.core.policies.mismatch_policy import SidecarMode
from saveconv.games.chrono_trigger.adapters.ds import (
    CAT_FOOD_OFFSET,
    CHAR_ACCESSORY_OFFSET,
    CHAR_ARMOR_OFFSET,
    CHAR_BASE_EVADE_OFFSET,
    CHAR_BASE_HIT_OFFSET,
    CHAR_BASE_MAGIC_OFFSET,
    CHAR_BASE_MAX_HP_OFFSET,
    CHAR_BASE_POWER_OFFSET,
    CHAR_BASE_SPEED_OFFSET,
    CHAR_BASE_STAMINA_OFFSET,
    CHAR_CURRENT_EVADE_OFFSET,
    CHAR_CURRENT_HIT_OFFSET,
    CHAR_CURRENT_MAGIC_OFFSET,
    CHAR_CURRENT_POWER_OFFSET,
    CHAR_CURRENT_SPEED_OFFSET,
    CHAR_CURRENT_STAMINA_OFFSET,
    CHAR_EXP_OFFSET,
    CHAR_HELMET_OFFSET,
    CHAR_HP_OFFSET,
    CHAR_LEVEL_OFFSET,
    CHAR_MAX_HP_OFFSET,
    CHAR_MAX_MP_OFFSET,
    CHAR_MP_OFFSET,
    CHAR_WEAPON_OFFSET,
    EPOCH_NAME_OFFSET,
    ERA_INDICATOR_OFFSET,
    FILE_HEADER_MARKER_BYTES,
    FILE_HEADER_MARKER_OFFSET,
    MAP_ID_OFFSET,
    MIN_FILE_SIZE,
    MONEY_OFFSET,
    NAME_OFFSET,
    NAME_STRIDE,
    NAME_TEXT_LENGTH,
    PARTY_ID_TO_NAME,
    PARTY_OFFSET,
    POSITION_WORD_OFFSET,
    SAVE_COUNT_OFFSET,
    SILVER_POINTS_OFFSET,
    SLOT_BASE,
    SLOT_SIZE,
    STATUS_BLOCK_OFFSET,
    STATUS_BLOCK_SIZE,
    TIMER_MIRROR_OFFSET,
    TIMER_OFFSET,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    FILE_SIZE as SNES_FILE_SIZE,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    GOLD_OFFSET,
    NAME_AREA_OFFSET,
    NAME_ENTRY_SIZE,
    SnesSaveAdapter,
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
from saveconv.games.chrono_trigger.batch_auto import BatchAutoReport
from saveconv.games.chrono_trigger.catalog_validation import (
    CatalogTemplateValidation,
    CatalogValidationReport,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesTemplateRanking,
    SnesToDsDirection,
    SnesToDsExecution,
)
from saveconv.games.chrono_trigger.template_compatibility import (
    ProgressionBand,
    RankedTemplateCandidate,
    TemplateCandidate,
    TemplateCompatibility,
    assess_template_selection_policy,
)


def _encode_ds_text(text: str) -> bytes:
    payload = text.encode("shift_jis")
    if len(payload) > NAME_TEXT_LENGTH:
        raise AssertionError("test fixture text exceeds DS text length")
    return payload + b"\x00" * (NAME_TEXT_LENGTH - len(payload))


def _make_ds_slot(*, money: int, save_count: int, silver_points: int, cat_food: int) -> bytes:
    slot = ds_slot()
    slot[SILVER_POINTS_OFFSET] = silver_points
    slot[CAT_FOOD_OFFSET] = cat_food
    slot[EPOCH_NAME_OFFSET : EPOCH_NAME_OFFSET + NAME_TEXT_LENGTH] = _encode_ds_text("Epoch")
    slot[PARTY_OFFSET : PARTY_OFFSET + 3] = b"\x00\x01\x02"
    slot[MONEY_OFFSET : MONEY_OFFSET + 4] = money.to_bytes(4, "little")
    slot[SAVE_COUNT_OFFSET : SAVE_COUNT_OFFSET + 4] = save_count.to_bytes(4, "little")
    slot[TIMER_OFFSET : TIMER_OFFSET + 4] = (21600).to_bytes(4, "little")
    slot[TIMER_MIRROR_OFFSET : TIMER_MIRROR_OFFSET + 4] = (21600).to_bytes(4, "little")
    slot[MAP_ID_OFFSET : MAP_ID_OFFSET + 2] = (464).to_bytes(2, "little")
    slot[POSITION_WORD_OFFSET : POSITION_WORD_OFFSET + 2] = bytes((24, 22))
    slot[ERA_INDICATOR_OFFSET : ERA_INDICATOR_OFFSET + 2] = (2).to_bytes(2, "little")
    for index, name in enumerate(("Crono", "Marle", "Lucca", "Robo", "Frog", "Ayla", "Magus")):
        start = NAME_OFFSET + index * NAME_STRIDE
        slot[start : start + NAME_TEXT_LENGTH] = _encode_ds_text(name)
    for index in range(7):
        block_base = STATUS_BLOCK_OFFSET + index * STATUS_BLOCK_SIZE
        slot[block_base] = index
        slot[block_base + CHAR_HP_OFFSET : block_base + CHAR_HP_OFFSET + 2] = (
            100 + index
        ).to_bytes(2, "little")
        slot[block_base + CHAR_MAX_HP_OFFSET : block_base + CHAR_MAX_HP_OFFSET + 2] = (
            150 + index
        ).to_bytes(2, "little")
        slot[block_base + CHAR_LEVEL_OFFSET] = 10 + index
        slot[block_base + CHAR_MP_OFFSET : block_base + CHAR_MP_OFFSET + 2] = (8 + index).to_bytes(
            2, "little"
        )
        slot[block_base + CHAR_MAX_MP_OFFSET : block_base + CHAR_MAX_MP_OFFSET + 2] = (
            12 + index
        ).to_bytes(2, "little")
        slot[block_base + CHAR_BASE_MAX_HP_OFFSET : block_base + CHAR_BASE_MAX_HP_OFFSET + 2] = (
            150 + index
        ).to_bytes(2, "little")
        slot[block_base + CHAR_BASE_POWER_OFFSET] = 20 + index
        slot[block_base + CHAR_BASE_STAMINA_OFFSET] = 21 + index
        slot[block_base + CHAR_BASE_SPEED_OFFSET] = 22 + index
        slot[block_base + CHAR_BASE_MAGIC_OFFSET] = 23 + index
        slot[block_base + CHAR_BASE_HIT_OFFSET] = 24 + index
        slot[block_base + CHAR_BASE_EVADE_OFFSET] = 25 + index
        slot[block_base + CHAR_EXP_OFFSET : block_base + CHAR_EXP_OFFSET + 4] = (
            1000 + index
        ).to_bytes(4, "little")
        slot[block_base + CHAR_WEAPON_OFFSET : block_base + CHAR_WEAPON_OFFSET + 2] = (
            0x100 + index
        ).to_bytes(2, "little")
        slot[block_base + CHAR_ARMOR_OFFSET : block_base + CHAR_ARMOR_OFFSET + 2] = (
            0x200 + index
        ).to_bytes(2, "little")
        slot[block_base + CHAR_HELMET_OFFSET : block_base + CHAR_HELMET_OFFSET + 2] = (
            0x300 + index
        ).to_bytes(2, "little")
        slot[block_base + CHAR_ACCESSORY_OFFSET : block_base + CHAR_ACCESSORY_OFFSET + 2] = (
            0x400 + index
        ).to_bytes(2, "little")
        slot[block_base + CHAR_CURRENT_POWER_OFFSET] = 30 + index
        slot[block_base + CHAR_CURRENT_STAMINA_OFFSET] = 31 + index
        slot[block_base + CHAR_CURRENT_SPEED_OFFSET] = 32 + index
        slot[block_base + CHAR_CURRENT_MAGIC_OFFSET] = 33 + index
        slot[block_base + CHAR_CURRENT_HIT_OFFSET] = 34 + index
        slot[block_base + CHAR_CURRENT_EVADE_OFFSET] = 35 + index
    return bytes(slot)


def _write_ds_raw_fixture(path: Path) -> None:
    raw = bytearray(MIN_FILE_SIZE)
    initialize_save(raw, "ds-raw")
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    for slot_index, slot in enumerate(
        (
            _make_ds_slot(money=12345, save_count=7, silver_points=9, cat_food=1),
            _make_ds_slot(money=54321, save_count=8, silver_points=4, cat_food=2),
            _make_ds_slot(money=111, save_count=9, silver_points=0, cat_food=3),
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
) -> bytes:
    slot = snes_slot()
    slot[SNES_PARTY_OFFSET : SNES_PARTY_OFFSET + 3] = bytes(party)
    slot[SNES_SAVE_COUNT_OFFSET] = save_count
    slot[GOLD_OFFSET : GOLD_OFFSET + 3] = gold.to_bytes(3, "little")
    default_names = (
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


def _mutate_ds_raw_fixture(path: Path) -> None:
    raw = bytearray(path.read_bytes())
    raw[0] = 0xAA
    money_start = SLOT_BASE + MONEY_OFFSET
    raw[money_start : money_start + 4] = (54321).to_bytes(4, "little")
    out = write_ds_slot_checksum(bytes(raw), 0)
    path.write_bytes(out)


def _mutate_ds_epoch_and_tail_fixture(path: Path) -> None:
    raw = bytearray(path.read_bytes() + b"\xaa\xbb")
    epoch_start = SLOT_BASE + EPOCH_NAME_OFFSET
    raw[epoch_start : epoch_start + NAME_TEXT_LENGTH] = _encode_ds_text("Skyway")
    out = write_ds_slot_checksum(bytes(raw), 0)
    path.write_bytes(out)


def _mutate_ds_epoch_fixture(path: Path) -> None:
    raw = bytearray(path.read_bytes())
    epoch_start = SLOT_BASE + EPOCH_NAME_OFFSET
    raw[epoch_start : epoch_start + NAME_TEXT_LENGTH] = _encode_ds_text("Skyway")
    out = write_ds_slot_checksum(bytes(raw), 0)
    path.write_bytes(out)


def _mutate_ds_resources_only_fixture(path: Path) -> None:
    raw = bytearray(path.read_bytes())
    money_start = SLOT_BASE + MONEY_OFFSET
    raw[money_start : money_start + 4] = (54321).to_bytes(4, "little")
    save_count_start = SLOT_BASE + SAVE_COUNT_OFFSET
    raw[save_count_start : save_count_start + 4] = (8).to_bytes(4, "little")
    out = write_ds_slot_checksum(bytes(raw), 0)
    path.write_bytes(out)


def _mutate_ds_timer_only_fixture(path: Path) -> None:
    raw = bytearray(path.read_bytes())
    timer_start = SLOT_BASE + TIMER_OFFSET
    timer_mirror_start = SLOT_BASE + TIMER_MIRROR_OFFSET
    raw[timer_start : timer_start + 4] = (21642).to_bytes(4, "little")
    raw[timer_mirror_start : timer_mirror_start + 4] = (21642).to_bytes(4, "little")
    out = write_ds_slot_checksum(bytes(raw), 0)
    path.write_bytes(out)


def _mutate_ds_map_and_position_fixture(path: Path) -> None:
    raw = bytearray(path.read_bytes())
    map_start = SLOT_BASE + MAP_ID_OFFSET
    position_start = SLOT_BASE + POSITION_WORD_OFFSET
    raw[map_start : map_start + 2] = (496).to_bytes(2, "little")
    raw[position_start : position_start + 2] = bytes((53, 29))
    out = write_ds_slot_checksum(bytes(raw), 0)
    path.write_bytes(out)


def _mutate_ds_timer_map_and_unknown_fixture(path: Path) -> None:
    raw = bytearray(path.read_bytes())
    timer_start = SLOT_BASE + TIMER_OFFSET
    timer_mirror_start = SLOT_BASE + TIMER_MIRROR_OFFSET
    map_start = SLOT_BASE + MAP_ID_OFFSET
    unknown_probe_start = SLOT_BASE + 0x10AF
    raw[timer_start : timer_start + 4] = (21642).to_bytes(4, "little")
    raw[timer_mirror_start : timer_mirror_start + 4] = (21642).to_bytes(4, "little")
    raw[map_start : map_start + 2] = (496).to_bytes(2, "little")
    raw[unknown_probe_start] ^= 0x01
    out = write_ds_slot_checksum(bytes(raw), 0)
    path.write_bytes(out)


def _mutate_ds_party_only_fixture(path: Path) -> None:
    raw = bytearray(path.read_bytes())
    party_start = SLOT_BASE + PARTY_OFFSET
    raw[party_start : party_start + 3] = bytes((0, 2, 1))
    out = write_ds_slot_checksum(bytes(raw), 0)
    path.write_bytes(out)


def _mock_execution(*, output_bytes: bytes | None) -> SnesToDsExecution:
    return SnesToDsExecution(
        plan=ConversionPlan(
            meta=PlanMeta(
                game="chrono-trigger",
                source_format="snes-raw",
                target_format="ds-raw",
                target_profile="chrono_trigger.ds.default",
                source_slot=0,
                target_slot=1,
            ),
            owned_field_groups=("names",),
            writes=(),
        ),
        report=ConversionReport(
            status="ok",
            meta=PlanMeta(
                game="chrono-trigger",
                source_format="snes-raw",
                target_format="ds-raw",
                target_profile="chrono_trigger.ds.default",
                source_slot=0,
                target_slot=1,
            ),
            mapped_fields=(),
        ),
        output_bytes=output_bytes,
        output_format="ds-raw",
    )


def _corrupt_ds_slot_checksum(path: Path) -> None:
    raw = bytearray(path.read_bytes())
    raw[SLOT_BASE : SLOT_BASE + 4] = b"\x00" * 4
    path.write_bytes(raw)


def test_version_constant_is_semverish() -> None:
    assert __version__ == version("saveconv")
    assert len(__version__.split(".")) == 3
    assert all(part.isdigit() for part in __version__.split("."))


def test_cli_version_flag_prints_version(capsys: pytest.CaptureFixture[str]) -> None:
    parser = build_parser()

    with pytest.raises(SystemExit) as excinfo:
        parser.parse_args(["--version"])

    assert excinfo.value.code == 0
    assert capsys.readouterr().out == f"ct-convert {version('saveconv')}\n"


@pytest.mark.parametrize(
    ("command", "retired", "replacement"),
    [
        (
            ["snes-to-ds", "--snes", "a", "--snes-slot", "1", "--ds-template", "b"],
            "chrono_trigger.ds.story_crossing_experimental",
            "chrono_trigger.ds.campaign",
        ),
        (
            ["ds-to-snes", "--ds", "a", "--ds-slot", "1", "--snes-template", "b"],
            "chrono_trigger.snes.story_history_experimental",
            "chrono_trigger.snes.campaign",
        ),
    ],
)
def test_retired_profile_ids_name_their_replacement(
    command: list[str], retired: str, replacement: str, capsys: pytest.CaptureFixture[str]
) -> None:
    slot = "--ds-slot" if command[0] == "snes-to-ds" else "--snes-slot"

    with pytest.raises(SystemExit) as excinfo:
        build_parser().parse_args([*command, slot, "1", "--target-profile", retired])

    assert excinfo.value.code == 2
    assert f"{retired} was retired on 2026-10-17; use {replacement}" in capsys.readouterr().err


def test_main_returns_usage_error_for_empty_args(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main([]) == 2
    assert "usage:" in capsys.readouterr().err


def test_main_inspect_ds_raw_prints_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    raw_path = tmp_path / "fixture.sav"
    _write_ds_raw_fixture(raw_path)

    assert main(["inspect-ds-raw", str(raw_path)]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["path"] == str(raw_path)
    assert report["file_size"] == MIN_FILE_SIZE
    assert report["header_marker"] == "フォーマット済みファイルデータ"
    assert report["checksum_expected"] == report["checksum_actual"]
    assert len(report["slots"]) == 3
    assert report["slots"][0]["resources"] == {
        "gold": 12345,
        "save_count": 7,
        "silver_points": 9,
        "cat_food": 1,
    }
    assert report["slots"][0]["party_ids"] == [0, 1, 2]
    assert report["slots"][0]["party_active"] == [
        PARTY_ID_TO_NAME[value] for value in report["slots"][0]["party_ids"]
    ]
    assert report["slots"][0]["characters"]["Crono"] == {
        "total_tp": 0,
        "next_tech_tp": 0,
        "tech_flags": 0,
        "level": 10,
        "exp": 1000,
        "next_level_exp": 0,
        "current_hp": 100,
        "max_hp": 150,
        "base_max_hp": 150,
        "current_mp": 8,
        "max_mp": 12,
        "stats": {
            "baseline_power": 0,
            "baseline_stamina": 0,
            "baseline_hit": 0,
            "baseline_evade": 0,
            "baseline_magic": 0,
            "baseline_magdef": 0,
            "base_power": 20,
            "base_stamina": 21,
            "base_speed": 22,
            "base_magic": 23,
            "base_hit": 24,
            "base_evade": 25,
            "base_magdef": 0,
            "current_power": 30,
            "current_stamina": 31,
            "current_speed": 32,
            "current_magic": 33,
            "current_hit": 34,
            "current_evade": 35,
            "current_magdef": 0,
            "current_attack": 0,
            "current_defense": 0,
        },
        "equipment": {
            "weapon": 0x100,
            "armor": 0x200,
            "helmet": 0x300,
            "accessory": 0x400,
        },
    }
    assert report["slots"][0]["progress"] == {
        "timer": {"seconds": 21600},
        "world": {"map_id": 464},
        "position": {"x": 24, "y": 22},
        "story_state": None,
    }
    assert report["slots"][0]["exploration"]["slot_state"] == "valid"
    assert "heuristic classification" in report["slots"][0]["exploration"]["slot_state_note"]
    assert report["slots"][0]["exploration"]["character_status_blocks"][0] == {
        "name": "Crono",
        "block_index": 0,
        "local_offset": STATUS_BLOCK_OFFSET,
        "char_id": 0,
        "current_hp": 100,
        "max_hp": 150,
        "base_max_hp": 150,
        "current_mp": 8,
        "max_mp": 12,
        "level": 10,
        "stats": {
            "baseline_power": 0,
            "baseline_stamina": 0,
            "baseline_hit": 0,
            "baseline_evade": 0,
            "baseline_magic": 0,
            "baseline_magdef": 0,
            "base_power": 20,
            "base_stamina": 21,
            "base_speed": 22,
            "base_magic": 23,
            "base_hit": 24,
            "base_evade": 25,
            "base_magdef": 0,
            "current_power": 30,
            "current_stamina": 31,
            "current_speed": 32,
            "current_magic": 33,
            "current_hit": 34,
            "current_evade": 35,
            "current_magdef": 0,
            "current_attack": 0,
            "current_defense": 0,
        },
        "equipment": {
            "weapon": 0x100,
            "armor": 0x200,
            "helmet": 0x300,
            "accessory": 0x400,
        },
        "exp": 1000,
        "next_level_exp": 0,
    }
    assert report["slots"][0]["exploration"]["progress_candidates"] == {
        "timer_mirror_seconds": 21600,
        "map_id_candidate": 464,
        "position_candidate": {"word": 5656, "x": 24, "y": 22},
        "era_indicator_candidate": 2,
    }
    assert report["slots"][0]["confidence"] == {
        "canonical.names": "confirmed",
        "canonical.party.active": "confirmed",
        "canonical.characters.level": "confirmed",
        "canonical.characters.current_hp": "confirmed",
        "canonical.characters.max_hp": "confirmed",
        "canonical.characters.base_max_hp": "confirmed",
        "canonical.characters.current_mp": "confirmed",
        "canonical.characters.max_mp": "confirmed",
        "canonical.characters.exp": "confirmed",
        "canonical.characters.next_level_exp": "confirmed",
        "canonical.characters.stats": "confirmed",
        "canonical.characters.equipment": "confirmed",
        "canonical.progress.timer": "confirmed",
        "canonical.progress.world": "confirmed",
        "canonical.progress.position": "confirmed",
        "canonical.progress.story_state": "unknown",
    }


def test_main_rank_ds_templates_prints_ranked_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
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
            template_id="gbatemp_jp_slot1",
            fixture_id="fixture",
            family_id="gbatemp_jp",
            spawn_profile_id="early_present_anchor",
            path="template.sav",
            slot_number=1,
            band_id="early_present",
            active_party=("Crono",),
            support_level="trusted",
            selection_role="primary",
            map_id=496,
            position={"x": 55, "y": 35},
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
                position={"x": 55, "y": 35},
                reasons=("source world matches an early-present planning band",),
            ),
            target_band=ProgressionBand(
                band_id="early_present",
                label="Early Present",
                confidence="strong",
                map_id=496,
                position={"x": 55, "y": 35},
                reasons=("catalog template belongs to early-present band",),
            ),
            reasons=("same band but weaker source evidence",),
        )
        return SnesTemplateRanking(
            source_band=ProgressionBand(
                band_id="early_present",
                label="Early Present",
                confidence="weak",
                map_id=496,
                position={"x": 55, "y": 35},
                reasons=("source world matches an early-present planning band",),
            ),
            ranked_candidates=(
                RankedTemplateCandidate(
                    rank=1,
                    candidate=candidate,
                    compatibility=compatibility,
                    selection_policy=assess_template_selection_policy(
                        candidate=candidate,
                        compatibility=compatibility,
                    ),
                    party_match=cast(
                        Any,
                        tc._party_match_payload,  # pyright: ignore[reportPrivateUsage]
                    )(("Crono",), candidate.active_party),
                    reasons=("catalog prefers this candidate as the primary anchor for its band",),
                ),
            ),
            source_party=("Crono",),
        )

    monkeypatch.setattr(SnesToDsDirection, "rank_templates", _mock_rank_templates)

    assert main(["rank-ds-templates", "--snes", str(snes_path), "--snes-slot", "1"]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["source"]["path"] == str(snes_path)
    assert report["source"]["slot_number"] == 1
    assert report["source_party"] == ["Crono"]
    assert report["source_band"]["band_id"] == "early_present"
    assert report["ranked_templates"][0]["rank"] == 1
    assert report["ranked_templates"][0]["candidate"]["template_id"] == "gbatemp_jp_slot1"
    assert report["ranked_templates"][0]["candidate"]["family_id"] == "gbatemp_jp"
    assert report["ranked_templates"][0]["candidate"]["active_party"] == ["Crono"]
    assert report["ranked_templates"][0]["party_match"]["classification"] == "exact"
    assert report["ranked_templates"][0]["candidate"]["spawn_safety"]["level"] == "trusted_anchor"
    assert report["ranked_templates"][0]["compatibility"]["classification"] == "risky"
    assert report["ranked_templates"][0]["selection_policy"]["action"] == "require_override"
    assert report["ranked_templates"][0]["selection_summary"] == "override-only"
    assert (
        report["ranked_templates"][0]["recommended_command"]
        == "auto-snes-to-ds --allow-untrusted-template"
    )


def test_main_rank_ds_templates_can_exclude_supporting_only(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    snes_path = tmp_path / "source.srm"
    _write_snes_fixture(snes_path)

    assert (
        main(
            [
                "rank-ds-templates",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--exclude-supporting-only",
            ]
        )
        == 0
    )

    report = json.loads(capsys.readouterr().out)
    assert all(
        item["candidate"]["support_level"] == "trusted" for item in report["ranked_templates"]
    )


def test_main_rank_ds_templates_rejects_bad_top(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    snes_path = tmp_path / "source.srm"
    _write_snes_fixture(snes_path)

    assert (
        main(
            [
                "rank-ds-templates",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--top",
                "0",
            ]
        )
        == 2
    )
    assert "--top must be >= 1" in capsys.readouterr().err


def test_main_validate_ds_template_catalog_prints_report(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _mock_validate(
        *,
        root: Path,
        include_supporting_only: bool = True,
    ) -> CatalogValidationReport:
        assert root == tmp_path
        assert include_supporting_only is False
        return CatalogValidationReport(
            status="ok",
            root=str(root),
            totals={"templates": 1, "ok": 1, "errors": 0, "missing": 0},
            templates=(
                CatalogTemplateValidation(
                    template_id="template",
                    fixture_id="fixture",
                    family_id="family",
                    path="template.sav",
                    resolved_path=str(root / "template.sav"),
                    slot_number=1,
                    status="ok",
                    checks={"file_exists": True},
                    actual={},
                    issues=(),
                ),
            ),
        )

    monkeypatch.setattr("saveconv.cli.validate_ds_template_catalog", _mock_validate)

    assert (
        main(
            [
                "validate-ds-template-catalog",
                "--root",
                str(tmp_path),
                "--exclude-supporting-only",
            ]
        )
        == 0
    )

    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "ok"
    assert report["totals"]["templates"] == 1
    assert report["templates"][0]["template_id"] == "template"


def test_main_validate_ds_template_catalog_returns_one_for_catalog_errors(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _mock_validate(
        *,
        root: Path,
        include_supporting_only: bool = True,
    ) -> CatalogValidationReport:
        del include_supporting_only
        return CatalogValidationReport(
            status="error",
            root=str(root),
            totals={"templates": 1, "ok": 0, "errors": 1, "missing": 1},
            templates=(),
        )

    monkeypatch.setattr("saveconv.cli.validate_ds_template_catalog", _mock_validate)

    assert main(["validate-ds-template-catalog", "--root", str(tmp_path)]) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "error"


def test_main_validate_ds_template_catalog_returns_error_for_invalid_catalog(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _mock_validate(
        *,
        root: Path,
        include_supporting_only: bool = True,
    ) -> CatalogValidationReport:
        del root, include_supporting_only
        raise ValueError("invalid catalog")

    monkeypatch.setattr("saveconv.cli.validate_ds_template_catalog", _mock_validate)

    assert main(["validate-ds-template-catalog"]) == 2
    assert "invalid catalog" in capsys.readouterr().err


def test_main_batch_auto_snes_to_ds_requires_dry_run(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    report_path = tmp_path / "batch.json"

    assert (
        main(
            [
                "batch-auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--manifest",
                str(tmp_path / "fixtures.json"),
                "--out-report",
                str(report_path),
            ]
        )
        == 2
    )
    assert "--dry-run is required" in capsys.readouterr().err


def test_main_batch_auto_snes_to_ds_writes_report(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manifest_path = tmp_path / "fixtures.json"
    report_path = tmp_path / "batch.json"

    def _mock_batch_report(
        *,
        manifest_path: Path,
        profile: object,
        policy: object,
        include_supporting_only: bool = True,
        template_root: Path = Path("."),
    ) -> BatchAutoReport:
        del profile, policy
        assert manifest_path == tmp_path / "fixtures.json"
        assert include_supporting_only is False
        assert template_root == tmp_path
        return BatchAutoReport(
            status="ok",
            manifest_path=str(manifest_path),
            dry_run=True,
            totals={"fixtures": 1, "snes_slots": 1, "ok": 1, "errors": 0},
            entries=(),
        )

    monkeypatch.setattr("saveconv.cli.build_batch_auto_snes_to_ds_report", _mock_batch_report)

    assert (
        main(
            [
                "batch-auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--manifest",
                str(manifest_path),
                "--dry-run",
                "--out-report",
                str(report_path),
                "--template-root",
                str(tmp_path),
                "--exclude-supporting-only",
            ]
        )
        == 0
    )

    assert capsys.readouterr().out.strip() == str(report_path)
    assert json.loads(report_path.read_text(encoding="utf-8"))["status"] == "ok"


def test_main_batch_auto_snes_to_ds_returns_one_for_entry_errors(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    report_path = tmp_path / "batch.json"

    def _mock_batch_report(
        *,
        manifest_path: Path,
        profile: object,
        policy: object,
        include_supporting_only: bool = True,
        template_root: Path = Path("."),
    ) -> BatchAutoReport:
        del profile, policy, include_supporting_only, template_root
        return BatchAutoReport(
            status="error",
            manifest_path=str(manifest_path),
            dry_run=True,
            totals={"fixtures": 1, "snes_slots": 1, "ok": 0, "errors": 1},
            entries=(),
        )

    monkeypatch.setattr("saveconv.cli.build_batch_auto_snes_to_ds_report", _mock_batch_report)

    assert (
        main(
            [
                "batch-auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--manifest",
                str(tmp_path / "fixtures.json"),
                "--dry-run",
                "--out-report",
                str(report_path),
            ]
        )
        == 1
    )
    assert json.loads(report_path.read_text(encoding="utf-8"))["status"] == "error"
    assert capsys.readouterr().out.strip() == str(report_path)


def test_main_batch_auto_snes_to_ds_returns_error_for_invalid_manifest(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _mock_batch_report(
        *,
        manifest_path: Path,
        profile: object,
        policy: object,
        include_supporting_only: bool = True,
        template_root: Path = Path("."),
    ) -> BatchAutoReport:
        del manifest_path, profile, policy, include_supporting_only, template_root
        raise SaveconvError("invalid batch input")

    monkeypatch.setattr("saveconv.cli.build_batch_auto_snes_to_ds_report", _mock_batch_report)

    assert (
        main(
            [
                "batch-auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--manifest",
                str(tmp_path / "fixtures.json"),
                "--dry-run",
                "--out-report",
                str(tmp_path / "batch.json"),
            ]
        )
        == 2
    )
    assert "invalid batch input" in capsys.readouterr().err


def test_main_summarize_batch_auto_snes_to_ds_prints_summary(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    report_path = tmp_path / "batch.json"

    def _mock_summary(paths: list[Path]) -> dict[str, object]:
        assert paths == [report_path]
        return {
            "status": "warning",
            "report_count": 1,
            "entry_count": 2,
            "counts": {"entry_status": {"ok": 2}},
            "risk_entries": [],
        }

    monkeypatch.setattr("saveconv.cli.summarize_batch_auto_snes_to_ds_reports", _mock_summary)

    assert main(["summarize-batch-auto-snes-to-ds", str(report_path)]) == 0

    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "warning"
    assert payload["entry_count"] == 2


def test_main_summarize_batch_auto_snes_to_ds_returns_error(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _mock_summary(paths: list[Path]) -> dict[str, object]:
        del paths
        raise SaveconvError("bad batch report")

    monkeypatch.setattr("saveconv.cli.summarize_batch_auto_snes_to_ds_reports", _mock_summary)

    assert main(["summarize-batch-auto-snes-to-ds", str(tmp_path / "missing.json")]) == 2
    assert "bad batch report" in capsys.readouterr().err


def test_main_auto_snes_to_ds_requires_out_without_dry_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    snes_path = tmp_path / "source.srm"
    _write_snes_fixture(snes_path)

    assert main(["auto-snes-to-ds", "--snes", str(snes_path), "--snes-slot", "1"]) == 2
    assert "--out is required unless --dry-run is used" in capsys.readouterr().err


def test_main_auto_snes_to_ds_skips_template_summary_when_report_lacks_template_metadata(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    out_path = tmp_path / "result.sav"
    _write_snes_fixture(snes_path)

    def _mock_prepare(
        args: object,
    ) -> tuple[SnesToDsExecution, Path | None, Path | None, SidecarPaths, SidecarInput]:
        del args
        return (
            _mock_execution(output_bytes=b"abc"),
            out_path,
            None,
            SidecarPaths(mode=SidecarMode.AUTO),
            SidecarInput(),
        )

    monkeypatch.setattr("saveconv.cli._prepare_auto_snes_to_ds_execution", _mock_prepare)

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
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    assert captured.out.strip() == str(out_path)
    assert "selected template:" not in captured.err
    assert (
        "outcome: transferred none; preserved none; blocked none; "
        "resolution resolved; continuation unknown" in captured.err
    )


def test_report_outcome_summary_returns_none_for_non_dict_payload() -> None:
    execution = _mock_execution(output_bytes=None)
    execution = SnesToDsExecution(
        plan=execution.plan,
        report=ConversionReport(
            status=execution.report.status,
            meta=execution.report.meta,
            mapped_fields=execution.report.mapped_fields,
            outcome_summary=cast(Any, "bad"),
        ),
        output_bytes=execution.output_bytes,
        output_format=execution.output_format,
    )

    assert _report_outcome_summary(execution) is None


def test_report_outcome_summary_returns_none_when_report_is_missing() -> None:
    assert _report_outcome_summary(object()) is None


def test_report_outcome_summary_returns_none_for_non_string_status_fields() -> None:
    execution = _mock_execution(output_bytes=None)
    execution = SnesToDsExecution(
        plan=execution.plan,
        report=ConversionReport(
            status=execution.report.status,
            meta=execution.report.meta,
            mapped_fields=execution.report.mapped_fields,
            outcome_summary=cast(
                Any,
                {
                    "transferred": [],
                    "preserved": [],
                    "blocked": [],
                    "resolution_status": [],
                    "continuation_status": 7,
                },
            ),
        ),
        output_bytes=execution.output_bytes,
        output_format=execution.output_format,
    )

    assert _report_outcome_summary(execution) is None


def test_report_outcome_summary_returns_none_for_bad_preservation_posture_shape() -> None:
    execution = _mock_execution(output_bytes=None)
    execution = SnesToDsExecution(
        plan=execution.plan,
        report=ConversionReport(
            status=execution.report.status,
            meta=execution.report.meta,
            mapped_fields=execution.report.mapped_fields,
            outcome_summary=cast(
                Any,
                {
                    "transferred": [],
                    "preserved": [],
                    "blocked": [],
                    "preservation_posture": {
                        "source_absent": [],
                        "unresolved_mapping": "bad",
                        "archive_exhausted": [],
                        "blocked_on_new_evidence": [],
                    },
                    "resolution_status": "resolved",
                    "continuation_status": "unknown",
                },
            ),
        ),
        output_bytes=execution.output_bytes,
        output_format=execution.output_format,
    )

    assert _report_outcome_summary(execution) == (
        "outcome: transferred none; preserved none; blocked none; "
        "resolution resolved; continuation unknown"
    )


def test_main_snes_to_ds_skips_outcome_summary_when_helper_returns_none(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    ds_template_path = tmp_path / "template.sav"
    out_path = tmp_path / "result.sav"
    _write_snes_fixture(snes_path)
    _write_ds_raw_fixture(ds_template_path)

    def _mock_execute_conversion(self: SnesToDsDirection, **_: object) -> SnesToDsExecution:
        del self
        return _mock_execution(output_bytes=b"abc")

    def _no_outcome_summary(execution: object) -> None:
        del execution
        return None

    monkeypatch.setattr(SnesToDsDirection, "execute_conversion", _mock_execute_conversion)
    monkeypatch.setattr("saveconv.cli._report_outcome_summary", _no_outcome_summary)

    assert (
        main(
            [
                "snes-to-ds",
                "--snes-version",
                "usa",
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

    captured = capsys.readouterr()
    assert captured.out.strip() == str(out_path)
    assert captured.err == ""


def test_main_auto_snes_to_ds_skips_outcome_summary_when_helper_returns_none(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    out_path = tmp_path / "result.sav"
    _write_snes_fixture(snes_path)

    def _mock_prepare(
        args: object,
    ) -> tuple[SnesToDsExecution, Path | None, Path | None, SidecarPaths, SidecarInput]:
        del args
        return (
            _mock_execution(output_bytes=b"abc"),
            out_path,
            None,
            SidecarPaths(mode=SidecarMode.AUTO),
            SidecarInput(),
        )

    def _no_outcome_summary(execution: object) -> None:
        del execution
        return None

    monkeypatch.setattr("saveconv.cli._prepare_auto_snes_to_ds_execution", _mock_prepare)
    monkeypatch.setattr("saveconv.cli._report_outcome_summary", _no_outcome_summary)

    assert (
        main(
            [
                "auto-snes-to-ds",
                "--snes-version",
                "usa",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--out",
                str(out_path),
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    assert captured.out.strip() == str(out_path)
    assert captured.err == ""


def test_finalize_execution_output_requires_outside_dry_run() -> None:
    with pytest.raises(SaveconvError, match="--out is required"):
        _finalize_execution_output(
            _mock_execution(output_bytes=b"abc"),
            output_path=None,
            report_path=None,
            dry_run=False,
            sidecar_paths=SidecarPaths(mode=SidecarMode.AUTO),
            sidecar_input=SidecarInput(),
        )


def test_finalize_execution_output_requires_output_bytes() -> None:
    with pytest.raises(SaveconvError, match="did not produce output bytes"):
        _finalize_execution_output(
            _mock_execution(output_bytes=None),
            output_path=Path("result.sav"),
            report_path=None,
            dry_run=False,
            sidecar_paths=SidecarPaths(mode=SidecarMode.AUTO),
            sidecar_input=SidecarInput(),
        )


def test_main_auto_snes_to_ds_returns_error_when_finalize_fails(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    snes_path = tmp_path / "source.srm"
    out_path = tmp_path / "result.sav"
    _write_snes_fixture(snes_path)

    def _prepare_execution(
        _args: object,
    ) -> tuple[SnesToDsExecution, Path, None, SidecarPaths, SidecarInput]:
        return (
            _mock_execution(output_bytes=b"abc"),
            out_path,
            None,
            SidecarPaths(mode=SidecarMode.AUTO),
            SidecarInput(),
        )

    monkeypatch.setattr(
        "saveconv.cli._prepare_auto_snes_to_ds_execution",
        _prepare_execution,
    )

    def _raise_finalize(*_args: object, **_kwargs: object) -> int:
        raise SaveconvError("finalize failed")

    monkeypatch.setattr("saveconv.cli._finalize_execution_output", _raise_finalize)

    assert (
        main(
            [
                "auto-snes-to-ds",
                "--snes-version",
                "usa",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--snes",
                str(snes_path),
                "--snes-slot",
                "1",
                "--out",
                str(out_path),
            ]
        )
        == 2
    )
    assert "error: finalize failed" in capsys.readouterr().err


def test_main_rank_ds_templates_returns_error_for_missing_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing_path = tmp_path / "missing.srm"

    assert main(["rank-ds-templates", "--snes", str(missing_path), "--snes-slot", "1"]) == 2
    assert "error:" in capsys.readouterr().err


def test_main_inspect_ds_raw_returns_error_for_invalid_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    raw_path = tmp_path / "invalid.sav"
    raw_path.write_bytes(b"\x00" * 8)

    assert main(["inspect-ds-raw", str(raw_path)]) == 2
    assert "error:" in capsys.readouterr().err


def test_main_ds_to_snes_report_prints_plan_and_writes_report(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    raw_path = tmp_path / "fixture.sav"
    report_path = tmp_path / "report.json"
    _write_ds_raw_fixture(raw_path)

    assert (
        main(
            [
                "ds-to-snes-report",
                "--ds",
                str(raw_path),
                "--ds-slot",
                "1",
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )

    plan = json.loads(capsys.readouterr().out)
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert plan["meta"]["target_profile"] == "chrono_trigger.snes.report_v1"
    assert plan["owned_field_groups"] == ["names", "resources", "progress"]
    assert {item["group"] for item in plan["blocked_field_groups"]} == {
        "characters",
        "inventory",
    }
    assert report["outcome_summary"]["transferred"] == [
        "names",
        "resources",
        "progress",
    ]
    assert report["outcome_summary"]["blocked"] == ["characters", "inventory"]
    assert report["meta"]["source_file"] == {
        "path": str(raw_path.resolve()),
        "sha256": hashlib.sha256(raw_path.read_bytes()).hexdigest(),
    }
    assert "template_file" not in report["meta"]
    assert "output_file" not in report["meta"]
    assert report["sidecar_recommendation"] is not None
    assert any(
        issue["field_group"] == "characters" and issue["classification"] == "blocked"
        for issue in report["issues"]
    )


def test_main_ds_to_snes_report_without_report_path_and_error_cases(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    raw_path = tmp_path / "fixture.sav"
    bad_report = tmp_path / "bad.json"
    _write_ds_raw_fixture(raw_path)

    assert main(["ds-to-snes-report", "--ds", str(raw_path), "--ds-slot", "1"]) == 0
    plan = json.loads(capsys.readouterr().out)
    assert plan["meta"]["target_profile"] == "chrono_trigger.snes.report_v1"

    assert (
        main(
            [
                "ds-to-snes-report",
                "--ds",
                str(raw_path),
                "--ds-slot",
                "1",
                "--json-report",
                str(raw_path),
            ]
        )
        == 2
    )
    assert "error:" in capsys.readouterr().err

    bad_report.write_text('{"oops": true}\n', encoding="utf-8")
    assert main(["summarize-ds-compare-reports", str(bad_report)]) == 2
    assert "error:" in capsys.readouterr().err


def test_main_ds_to_snes_writes_output_and_report(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    raw_path = tmp_path / "fixture.sav"
    template_path = tmp_path / "template.srm"
    out_path = tmp_path / "out.srm"
    report_path = tmp_path / "report.json"
    _write_ds_raw_fixture(raw_path)
    _write_snes_fixture(template_path)

    assert (
        main(
            [
                "ds-to-snes",
                "--snes-version",
                "usa",
                "--target-profile",
                "chrono_trigger.snes.default",
                "--ds",
                str(raw_path),
                "--ds-slot",
                "1",
                "--snes-template",
                str(template_path),
                "--snes-slot",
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
    assert "outcome: transferred names, resources, party, inventory, progress" in captured.err
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["outcome_summary"]["transferred"] == [
        "names",
        "resources",
        "party",
        "inventory",
        "progress",
    ]
    reparsed = SnesSaveAdapter().extract_ir(SnesSaveAdapter().parse(out_path.read_bytes()), 1)
    assert reparsed.canonical["resources"]["gold"] == 12345
    assert reparsed.canonical["resources"]["save_count"] == 7
    assert reparsed.canonical["party"]["active"] == ["Crono", "Marle", "Lucca"]
    assert reparsed.canonical["progress"]["timer"] == {"seconds": 21600}


def test_main_ds_to_snes_dry_run_and_error_cases(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    raw_path = tmp_path / "fixture.sav"
    template_path = tmp_path / "template.srm"
    report_path = tmp_path / "report.json"
    decisions_path = tmp_path / "decisions.json"
    _write_ds_raw_fixture(raw_path)
    _write_snes_fixture(template_path)
    decisions_path.write_text(
        '{"game": "chrono-trigger", "decisions": []}\n',
        encoding="utf-8",
    )

    assert (
        main(
            [
                "ds-to-snes",
                "--snes-version",
                "usa",
                "--target-profile",
                "chrono_trigger.snes.default",
                "--ds",
                str(raw_path),
                "--ds-slot",
                "1",
                "--snes-template",
                str(template_path),
                "--snes-slot",
                "1",
                "--dry-run",
                "--decisions-file",
                str(decisions_path),
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )
    plan = json.loads(capsys.readouterr().out)
    assert plan["meta"]["target_profile"] == "chrono_trigger.snes.default"

    assert (
        main(
            [
                "ds-to-snes",
                "--snes-version",
                "usa",
                "--target-profile",
                "chrono_trigger.snes.default",
                "--ds",
                str(raw_path),
                "--ds-slot",
                "1",
                "--snes-template",
                str(template_path),
                "--snes-slot",
                "1",
            ]
        )
        == 2
    )
    assert "--out is required unless --dry-run is used" in capsys.readouterr().err

    assert (
        main(
            [
                "ds-to-snes",
                "--snes-version",
                "usa",
                "--target-profile",
                "chrono_trigger.snes.default",
                "--ds",
                str(raw_path),
                "--ds-slot",
                "1",
                "--snes-template",
                str(raw_path),
                "--snes-slot",
                "1",
                "--dry-run",
            ]
        )
        == 2
    )
    assert "error:" in capsys.readouterr().err


def test_main_ds_to_snes_skips_outcome_summary_when_helper_returns_none(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    raw_path = tmp_path / "fixture.sav"
    template_path = tmp_path / "template.srm"
    out_path = tmp_path / "out.srm"
    _write_ds_raw_fixture(raw_path)
    _write_snes_fixture(template_path)

    def _no_outcome_summary(execution: object) -> None:
        del execution
        return None

    monkeypatch.setattr("saveconv.cli._report_outcome_summary", _no_outcome_summary)

    assert (
        main(
            [
                "ds-to-snes",
                "--snes-version",
                "usa",
                "--target-profile",
                "chrono_trigger.snes.default",
                "--ds",
                str(raw_path),
                "--ds-slot",
                "1",
                "--snes-template",
                str(template_path),
                "--snes-slot",
                "1",
                "--out",
                str(out_path),
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    assert captured.out.strip() == str(out_path)
    assert "restoration sidecar:" in captured.err


def test_main_ds_to_snes_returns_error_when_finalize_fails(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    raw_path = tmp_path / "fixture.sav"
    template_path = tmp_path / "template.srm"
    out_path = tmp_path / "out.srm"
    _write_ds_raw_fixture(raw_path)
    _write_snes_fixture(template_path)

    def _raise_finalize(*_args: object, **_kwargs: object) -> int:
        raise SaveconvError("finalize failed")

    monkeypatch.setattr("saveconv.cli._finalize_execution_output", _raise_finalize)

    assert (
        main(
            [
                "ds-to-snes",
                "--target-profile",
                "chrono_trigger.snes.default",
                "--ds",
                str(raw_path),
                "--ds-slot",
                "1",
                "--snes-template",
                str(template_path),
                "--snes-slot",
                "1",
                "--out",
                str(out_path),
            ]
        )
        == 2
    )

    assert "error: finalize failed" in capsys.readouterr().err


def test_main_compare_ds_raw_prints_diff_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before_path = tmp_path / "before.sav"
    after_path = tmp_path / "after.sav"
    _write_ds_raw_fixture(before_path)
    after_path.write_bytes(before_path.read_bytes())
    _mutate_ds_raw_fixture(after_path)

    assert main(["compare-ds-raw", str(before_path), str(after_path)]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["before"]["path"] == str(before_path)
    assert report["after"]["path"] == str(after_path)
    assert report["changed_counts"] == {
        "total": 5,
        "header": 1,
        "checksum": 2,
        "known_field": 2,
        "unknown_slot": 0,
        "tail": 0,
    }
    assert report["header_changed_offsets"] == [0]
    assert report["checksum_changed_offsets"] == [SLOT_BASE, SLOT_BASE + 1]
    assert report["known_field_changed_offsets"] == [
        SLOT_BASE + MONEY_OFFSET,
        SLOT_BASE + MONEY_OFFSET + 1,
    ]
    assert report["unknown_slot_changed_offsets"] == []
    assert report["slot_changes"][0]["changed_local_offsets"] == [
        0,
        1,
        MONEY_OFFSET,
        MONEY_OFFSET + 1,
    ]
    assert report["slot_changes"][0]["checksum_only"] is False
    assert report["slot_changes"][0]["checksum_local_offsets"] == [0, 1]
    assert report["slot_changes"][0]["known_field_local_offsets"] == [
        MONEY_OFFSET,
        MONEY_OFFSET + 1,
    ]
    assert report["slot_changes"][0]["unknown_local_offsets"] == []
    assert report["slot_changes"][1]["changed_local_offsets"] == []
    assert report["slot_changes"][2]["changed_local_offsets"] == []
    assert report["known_field_changes"] == [
        {
            "slot_index": 0,
            "slot_number": 1,
            "field": "resources",
            "before": {
                "gold": 12345,
                "save_count": 7,
                "silver_points": 9,
                "cat_food": 1,
            },
            "after": {
                "gold": 54321,
                "save_count": 7,
                "silver_points": 9,
                "cat_food": 1,
            },
        }
    ]
    assert report["diagnostic_changes"] == []
    assert report["exploration"]["experiment_assessment"] == {
        "status": "contaminated",
        "change_profile": "contaminated",
        "semantic_fields_changed": ["resources"],
        "semantic_value_units_changed": ["resources.gold"],
        "semantic_domains_changed": ["resources"],
        "reasons": ["header bytes changed"],
        "note": "heuristic experiment assessment for fixture triage, not a confirmed save semantic",
    }


def test_main_compare_ds_raw_returns_error_for_invalid_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before_path = tmp_path / "before.sav"
    after_path = tmp_path / "after.sav"
    before_path.write_bytes(b"\x00" * 8)
    after_path.write_bytes(b"\x00" * 8)

    assert main(["compare-ds-raw", str(before_path), str(after_path)]) == 2
    assert "error:" in capsys.readouterr().err


def test_main_summarize_ds_compare_reports_prints_corpus_summary(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first_path = tmp_path / "first.compare.json"
    second_path = tmp_path / "second.compare.json"
    first_path.write_text(
        json.dumps(
            {
                "slot_changes": [
                    {
                        "slot_number": 1,
                        "unknown_local_ranges": [{"start": 4271, "end": 4451}],
                        "watch_window_hits": [{"window_id": "story_hotspot_a", "count": 8}],
                        "status_candidate_family_hits": [
                            {"family_id": "status_exp_candidate", "count": 5}
                        ],
                    }
                ],
                "exploration": {
                    "experiment_assessment": {
                        "status": "clean_candidate",
                        "semantic_value_units_changed": ["progress.world"],
                        "semantic_domains_changed": ["progress"],
                    }
                },
            }
        )
        + "\n",
        encoding="utf-8",
    )
    second_path.write_text(
        json.dumps(
            {
                "slot_changes": [
                    {
                        "slot_number": 1,
                        "unknown_local_ranges": [{"start": 4271, "end": 4451}],
                        "watch_window_hits": [{"window_id": "story_hotspot_a", "count": 1}],
                        "status_candidate_family_hits": [
                            {"family_id": "status_exp_candidate", "count": 2}
                        ],
                    }
                ],
                "exploration": {
                    "experiment_assessment": {
                        "status": "contaminated",
                        "semantic_value_units_changed": ["party"],
                        "semantic_domains_changed": ["party"],
                    }
                },
            }
        )
        + "\n",
        encoding="utf-8",
    )

    assert (
        main(
            [
                "summarize-ds-compare-reports",
                str(first_path),
                str(second_path),
            ]
        )
        == 0
    )

    report = json.loads(capsys.readouterr().out)
    assert report["report_count"] == 2
    assert report["status_counts"] == {"clean_candidate": 1, "contaminated": 1}
    assert report["unknown_local_range_counts"] == [
        {"slot_number": 1, "start": 4271, "end": 4451, "count": 2}
    ]
    assert report["watch_window_hit_counts"] == [
        {"slot_number": 1, "window_id": "story_hotspot_a", "count": 9}
    ]
    assert report["status_candidate_family_hit_counts"] == [
        {"slot_number": 1, "family_id": "status_exp_candidate", "count": 7}
    ]


def test_main_validate_ds_runtime_crosswalk_predicts_slot_mirrors(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    raw_path = tmp_path / "fixture.sav"
    _write_ds_raw_fixture(raw_path)

    assert main(["validate-ds-runtime-crosswalk", str(raw_path), "--ds-slot", "3"]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["mode"] == "predict"
    assert report["status"] == "predicted"
    assert report["slot_number"] == 3
    assert report["summary"]["checked_exact_regions"] == 18
    assert report["summary"]["research_only_regions"] == 3


def test_main_validate_ds_runtime_crosswalk_returns_one_on_mismatch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    raw_path = tmp_path / "fixture.sav"
    ram_path = tmp_path / "memory.bin"
    _write_ds_raw_fixture(raw_path)
    ram_path.write_bytes(bytes(0x745C9))

    assert (
        main(
            [
                "validate-ds-runtime-crosswalk",
                str(raw_path),
                "--ds-slot",
                "3",
                "--ram-dump",
                str(ram_path),
            ]
        )
        == 1
    )

    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "failed"


def test_main_validate_ds_runtime_crosswalk_reports_errors(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["validate-ds-runtime-crosswalk", str(tmp_path / "missing.sav")]) == 2
    assert "error:" in capsys.readouterr().err


def test_main_summarize_ds_inspection_reports_prints_corpus_summary(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "report.inspect.json"
    path.write_text(
        json.dumps(
            {
                "slots": [
                    {
                        "checksum_valid": True,
                        "warnings": [],
                        "progress": {
                            "timer": {"seconds": 1},
                            "world": {"map_id": 464},
                            "position": {"x": 24, "y": 22},
                        },
                        "characters": {"Crono": {"level": 10}},
                        "confidence": {
                            "canonical.progress.timer": "confirmed",
                            "canonical.characters.exp": "confirmed",
                            "canonical.characters.next_level_exp": "confirmed",
                        },
                        "exploration": {
                            "slot_state": "valid",
                            "progress_candidates": {
                                "map_id_candidate": 464,
                                "position_candidate": {"x": 24, "y": 22},
                                "era_indicator_candidate": 2,
                            },
                        },
                    }
                ]
            }
        )
        + "\n",
        encoding="utf-8",
    )

    assert main(["summarize-ds-inspection-reports", str(path)]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["report_count"] == 1
    assert report["slot_state_counts"] == {"valid": 1}
    assert report["canonical_presence_counts"]["canonical.progress.world"] == 1


def test_main_summarize_ds_inspection_reports_returns_error_for_bad_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    bad_path = tmp_path / "bad.inspect.json"
    bad_path.write_text('{"slots": [1]}\n', encoding="utf-8")

    assert main(["summarize-ds-inspection-reports", str(bad_path)]) == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "does not look like a DS inspection report" in captured.err


def test_main_snapshot_ds_raw_writes_default_snapshot(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    raw_path = tmp_path / "fixture.sav"
    _write_ds_raw_fixture(raw_path)

    assert main(["snapshot-ds-raw", str(raw_path)]) == 0

    output_path = Path(capsys.readouterr().out.strip())
    assert output_path == tmp_path / "fixture.inspect.json"
    report = json.loads(output_path.read_text(encoding="utf-8"))
    assert report["path"] == str(raw_path)
    assert report["slots"][0]["exploration"]["slot_state"] == "valid"


def test_main_snapshot_ds_raw_honors_custom_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    raw_path = tmp_path / "fixture.sav"
    output_path = tmp_path / "custom.json"
    _write_ds_raw_fixture(raw_path)

    assert main(["snapshot-ds-raw", str(raw_path), "--out", str(output_path)]) == 0

    assert Path(capsys.readouterr().out.strip()) == output_path
    assert output_path.exists()


def test_main_compare_ds_raw_separates_diagnostic_changes_from_known_fields(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before_path = tmp_path / "before.sav"
    after_path = tmp_path / "after.sav"
    _write_ds_raw_fixture(before_path)
    after_path.write_bytes(before_path.read_bytes())
    _corrupt_ds_slot_checksum(after_path)

    assert main(["compare-ds-raw", str(before_path), str(after_path)]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["known_field_changes"] == []
    assert [change["field"] for change in report["diagnostic_changes"]] == [
        "checksum_valid",
        "confidence",
        "exploration.slot_state",
    ]
    assert report["exploration"]["experiment_assessment"] == {
        "status": "contaminated",
        "change_profile": "diagnostic_only",
        "semantic_fields_changed": [],
        "semantic_value_units_changed": [],
        "semantic_domains_changed": [],
        "reasons": ["diagnostic metadata changed"],
        "note": "heuristic experiment assessment for fixture triage, not a confirmed save semantic",
    }


def test_main_compare_ds_raw_keeps_diagnostic_plus_header_changes_contaminated(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before_path = tmp_path / "before.sav"
    after_path = tmp_path / "after.sav"
    _write_ds_raw_fixture(before_path)
    after_path.write_bytes(before_path.read_bytes())
    _corrupt_ds_slot_checksum(after_path)
    raw = bytearray(after_path.read_bytes())
    raw[0] = 0xAA
    after_path.write_bytes(raw)

    assert main(["compare-ds-raw", str(before_path), str(after_path)]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["known_field_changes"] == []
    assert report["header_changed_offsets"] == [0]
    assert [change["field"] for change in report["diagnostic_changes"]] == [
        "checksum_valid",
        "confidence",
        "exploration.slot_state",
    ]
    assert report["exploration"]["experiment_assessment"] == {
        "status": "contaminated",
        "change_profile": "contaminated",
        "semantic_fields_changed": [],
        "semantic_value_units_changed": [],
        "semantic_domains_changed": [],
        "reasons": ["header bytes changed", "diagnostic metadata changed"],
        "note": "heuristic experiment assessment for fixture triage, not a confirmed save semantic",
    }


def test_main_compare_ds_raw_does_not_classify_identical_files_as_movement_bundle(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before_path = tmp_path / "before.sav"
    after_path = tmp_path / "after.sav"
    _write_ds_raw_fixture(before_path)
    after_path.write_bytes(before_path.read_bytes())

    assert main(["compare-ds-raw", str(before_path), str(after_path)]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["known_field_changes"] == []
    assert report["diagnostic_changes"] == []
    assert report["exploration"]["experiment_assessment"] == {
        "status": "clean_candidate",
        "change_profile": "no_op_baseline",
        "semantic_fields_changed": [],
        "semantic_value_units_changed": [],
        "semantic_domains_changed": [],
        "reasons": [],
        "note": "heuristic experiment assessment for fixture triage, not a confirmed save semantic",
    }


def test_main_compare_ds_raw_reports_tail_and_epoch_changes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before_path = tmp_path / "before.sav"
    after_path = tmp_path / "after.sav"
    _write_ds_raw_fixture(before_path)
    after_path.write_bytes(before_path.read_bytes())
    _mutate_ds_epoch_and_tail_fixture(after_path)

    assert main(["compare-ds-raw", str(before_path), str(after_path)]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["changed_counts"]["tail"] == 2
    assert report["tail_changed_offsets"] == [MIN_FILE_SIZE, MIN_FILE_SIZE + 1]
    assert report["known_field_changes"] == [
        {
            "slot_index": 0,
            "slot_number": 1,
            "field": "epoch_name",
            "before": "Epoch",
            "after": "Skyway",
        }
    ]
    assert report["diagnostic_changes"] == []
    assert report["exploration"]["experiment_assessment"] == {
        "status": "contaminated",
        "change_profile": "contaminated",
        "semantic_fields_changed": ["epoch_name"],
        "semantic_value_units_changed": ["epoch_name"],
        "semantic_domains_changed": ["names"],
        "reasons": ["tail bytes changed"],
        "note": "heuristic experiment assessment for fixture triage, not a confirmed save semantic",
    }


def test_main_compare_ds_raw_marks_clean_candidate_for_isolated_epoch_change(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before_path = tmp_path / "before.sav"
    after_path = tmp_path / "after.sav"
    _write_ds_raw_fixture(before_path)
    after_path.write_bytes(before_path.read_bytes())
    _mutate_ds_epoch_fixture(after_path)

    assert main(["compare-ds-raw", str(before_path), str(after_path)]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["known_field_changes"] == [
        {
            "slot_index": 0,
            "slot_number": 1,
            "field": "epoch_name",
            "before": "Epoch",
            "after": "Skyway",
        }
    ]
    assert report["diagnostic_changes"] == []
    assert report["exploration"]["experiment_assessment"] == {
        "status": "clean_candidate",
        "change_profile": "single_value_probe",
        "semantic_fields_changed": ["epoch_name"],
        "semantic_value_units_changed": ["epoch_name"],
        "semantic_domains_changed": ["names"],
        "reasons": [],
        "note": "heuristic experiment assessment for fixture triage, not a confirmed save semantic",
    }


def test_main_compare_ds_raw_marks_clean_candidate_for_party_only_change(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before_path = tmp_path / "before.sav"
    after_path = tmp_path / "after.sav"
    _write_ds_raw_fixture(before_path)
    after_path.write_bytes(before_path.read_bytes())
    _mutate_ds_party_only_fixture(after_path)

    assert main(["compare-ds-raw", str(before_path), str(after_path)]) == 0

    report = json.loads(capsys.readouterr().out)
    assert [change["field"] for change in report["known_field_changes"]] == [
        "party_active",
        "party_ids",
    ]
    assert report["diagnostic_changes"] == []
    assert report["exploration"]["experiment_assessment"] == {
        "status": "clean_candidate",
        "change_profile": "single_value_probe",
        "semantic_fields_changed": ["party_active", "party_ids"],
        "semantic_value_units_changed": ["party"],
        "semantic_domains_changed": ["party"],
        "reasons": [],
        "note": "heuristic experiment assessment for fixture triage, not a confirmed save semantic",
    }


def test_main_compare_ds_raw_marks_multiple_resource_changes_as_contaminated(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before_path = tmp_path / "before.sav"
    after_path = tmp_path / "after.sav"
    _write_ds_raw_fixture(before_path)
    after_path.write_bytes(before_path.read_bytes())
    _mutate_ds_resources_only_fixture(after_path)

    assert main(["compare-ds-raw", str(before_path), str(after_path)]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["known_field_changes"] == [
        {
            "slot_index": 0,
            "slot_number": 1,
            "field": "resources",
            "before": {
                "gold": 12345,
                "save_count": 7,
                "silver_points": 9,
                "cat_food": 1,
            },
            "after": {
                "gold": 54321,
                "save_count": 8,
                "silver_points": 9,
                "cat_food": 1,
            },
        }
    ]
    assert report["diagnostic_changes"] == []
    assert report["exploration"]["experiment_assessment"] == {
        "status": "contaminated",
        "change_profile": "contaminated",
        "semantic_fields_changed": ["resources"],
        "semantic_value_units_changed": ["resources.gold", "resources.save_count"],
        "semantic_domains_changed": ["resources"],
        "reasons": ["multiple semantic values changed"],
        "note": "heuristic experiment assessment for fixture triage, not a confirmed save semantic",
    }


def test_main_compare_ds_raw_recognizes_confirmed_timer_changes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before_path = tmp_path / "before.sav"
    after_path = tmp_path / "after.sav"
    _write_ds_raw_fixture(before_path)
    after_path.write_bytes(before_path.read_bytes())
    _mutate_ds_timer_only_fixture(after_path)

    assert main(["compare-ds-raw", str(before_path), str(after_path)]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["known_field_changes"] == [
        {
            "slot_index": 0,
            "slot_number": 1,
            "field": "progress.timer",
            "before": {"seconds": 21600},
            "after": {"seconds": 21642},
        }
    ]
    assert report["exploration"]["experiment_assessment"] == {
        "status": "clean_candidate",
        "change_profile": "single_value_probe",
        "semantic_fields_changed": ["progress.timer"],
        "semantic_value_units_changed": ["progress.timer"],
        "semantic_domains_changed": ["progress"],
        "reasons": [],
        "note": "heuristic experiment assessment for fixture triage, not a confirmed save semantic",
    }


def test_main_compare_ds_raw_recognizes_confirmed_map_and_position_changes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before_path = tmp_path / "before.sav"
    after_path = tmp_path / "after.sav"
    _write_ds_raw_fixture(before_path)
    after_path.write_bytes(before_path.read_bytes())
    _mutate_ds_map_and_position_fixture(after_path)

    assert main(["compare-ds-raw", str(before_path), str(after_path)]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["known_field_changes"] == [
        {
            "slot_index": 0,
            "slot_number": 1,
            "field": "progress.position",
            "before": {"x": 24, "y": 22},
            "after": {"x": 53, "y": 29},
        },
        {
            "slot_index": 0,
            "slot_number": 1,
            "field": "progress.world",
            "before": {"map_id": 464},
            "after": {"map_id": 496},
        },
    ]
    assert report["exploration"]["experiment_assessment"] == {
        "status": "clean_candidate",
        "change_profile": "movement_bundle",
        "semantic_fields_changed": ["progress.position", "progress.world"],
        "semantic_value_units_changed": ["progress.position", "progress.world"],
        "semantic_domains_changed": ["progress"],
        "reasons": [],
        "note": "heuristic experiment assessment for fixture triage, not a confirmed save semantic",
    }


def test_main_compare_ds_raw_keeps_multi_progress_plus_unknown_bytes_contaminated(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before_path = tmp_path / "before.sav"
    after_path = tmp_path / "after.sav"
    _write_ds_raw_fixture(before_path)
    after_path.write_bytes(before_path.read_bytes())
    _mutate_ds_timer_map_and_unknown_fixture(after_path)

    assert main(["compare-ds-raw", str(before_path), str(after_path)]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["known_field_changes"] == [
        {
            "slot_index": 0,
            "slot_number": 1,
            "field": "progress.timer",
            "before": {"seconds": 21600},
            "after": {"seconds": 21642},
        },
        {
            "slot_index": 0,
            "slot_number": 1,
            "field": "progress.world",
            "before": {"map_id": 464},
            "after": {"map_id": 496},
        },
    ]
    assert report["exploration"]["experiment_assessment"] == {
        "status": "contaminated",
        "change_profile": "contaminated",
        "semantic_fields_changed": ["progress.timer", "progress.world"],
        "semantic_value_units_changed": ["progress.timer", "progress.world"],
        "semantic_domains_changed": ["progress"],
        "reasons": [
            "unknown slot-region bytes changed",
            "multiple semantic values changed",
        ],
        "note": "heuristic experiment assessment for fixture triage, not a confirmed save semantic",
    }


def test_main_snapshot_ds_raw_returns_error_for_invalid_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    raw_path = tmp_path / "invalid.sav"
    raw_path.write_bytes(b"\x00" * 8)

    assert main(["snapshot-ds-raw", str(raw_path)]) == 2
    assert "error:" in capsys.readouterr().err


def test_main_inspect_snes_raw_prints_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    snes_path = tmp_path / "fixture.srm"
    _write_snes_fixture(snes_path)

    assert main(["inspect-snes-raw", str(snes_path)]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["path"] == str(snes_path)
    assert report["file_size"] == SNES_FILE_SIZE
    assert report["checksum_expected"] == report["checksum_actual"]
    assert report["slots"][0]["resources"] == {
        "gold": 654321,
        "save_count": 9,
        "silver_points": 0,
        "cat_food": 0,
    }
    assert report["slots"][0]["party_ids"] == [0, 1, 2]
    assert report["slots"][0]["party_active"] == ["Crono", "Marle", "Lucca"]
    assert report["slots"][2]["is_empty_slot"] is False
    assert report["slots"][2]["resources"]["gold"] == 222


def test_main_inspect_snes_raw_returns_error_for_invalid_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    snes_path = tmp_path / "invalid.srm"
    snes_path.write_bytes(b"\x00" * 8)

    assert main(["inspect-snes-raw", str(snes_path)]) == 2
    assert "error:" in capsys.readouterr().err


def test_main_snapshot_snes_raw_writes_default_snapshot(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    snes_path = tmp_path / "fixture.srm"
    _write_snes_fixture(snes_path)

    assert main(["snapshot-snes-raw", str(snes_path)]) == 0

    output_path = Path(capsys.readouterr().out.strip())
    assert output_path == tmp_path / "fixture.inspect.json"
    report = json.loads(output_path.read_text(encoding="utf-8"))
    assert report["path"] == str(snes_path)
    assert report["slots"][0]["resources"]["gold"] == 654321


def test_main_snapshot_snes_raw_honors_custom_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    snes_path = tmp_path / "fixture.srm"
    output_path = tmp_path / "custom.json"
    _write_snes_fixture(snes_path)

    assert main(["snapshot-snes-raw", str(snes_path), "--out", str(output_path)]) == 0

    assert Path(capsys.readouterr().out.strip()) == output_path
    assert output_path.exists()


def test_main_snapshot_snes_raw_rejects_output_collision(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    snes_path = tmp_path / "fixture.srm"
    _write_snes_fixture(snes_path)
    before_bytes = snes_path.read_bytes()

    assert main(["snapshot-snes-raw", str(snes_path), "--out", str(snes_path)]) == 2

    captured = capsys.readouterr()
    assert "must not reuse the same path as input" in captured.err
    assert snes_path.read_bytes() == before_bytes


def test_main_snapshot_ds_raw_rejects_output_collision(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    raw_path = tmp_path / "fixture.sav"
    _write_ds_raw_fixture(raw_path)
    before_bytes = raw_path.read_bytes()

    assert main(["snapshot-ds-raw", str(raw_path), "--out", str(raw_path)]) == 2

    captured = capsys.readouterr()
    assert "must not reuse the same path as input" in captured.err
    assert raw_path.read_bytes() == before_bytes


def test_raise_for_existing_alias_rejects_identity_probe_oserror(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    left_path = tmp_path / "left.sav"
    right_path = tmp_path / "right.sav"
    left_path.write_bytes(b"left")
    right_path.write_bytes(b"right")

    def broken_samefile(self: Path, other: Path) -> bool:
        del self, other
        raise OSError("simulated samefile failure")

    def broken_samestat(left: object, right: object) -> bool:
        del left, right
        raise OSError("simulated samestat failure")

    monkeypatch.setattr(Path, "samefile", broken_samefile)
    monkeypatch.setattr("saveconv.cli.os.path.samestat", broken_samestat)

    with pytest.raises(
        SaveconvError,
        match="could not verify whether --out reuses the same path as input",
    ):
        _raise_for_existing_alias(
            left_label="input",
            left_path=left_path,
            right_label="--out",
            right_path=right_path,
        )


def test_raise_for_existing_alias_uses_samestat_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    left_path = tmp_path / "left.sav"
    right_path = tmp_path / "right.sav"
    left_path.write_bytes(b"left")
    right_path.hardlink_to(left_path)

    def broken_samefile(self: Path, other: Path) -> bool:
        del self, other
        raise OSError("simulated samefile failure")

    monkeypatch.setattr(Path, "samefile", broken_samefile)

    with pytest.raises(SaveconvError, match="--out must not reuse the same path as input"):
        _raise_for_existing_alias(
            left_label="input",
            left_path=left_path,
            right_label="--out",
            right_path=right_path,
        )


def test_main_snapshot_snes_raw_returns_error_for_invalid_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    snes_path = tmp_path / "invalid.srm"
    snes_path.write_bytes(b"\x00" * 8)

    assert main(["snapshot-snes-raw", str(snes_path)]) == 2
    assert "error:" in capsys.readouterr().err


def test_main_probe_fixture_reports_hash_and_detected_formats(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    snes_path = tmp_path / "fixture.srm"
    _write_snes_fixture(snes_path)

    assert main(["probe-fixture", str(snes_path)]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["path"] == str(snes_path)
    assert report["size_bytes"] == SNES_FILE_SIZE
    assert report["detected_formats"] == ["snes-raw"]
    assert len(report["sha256"]) == 64


def test_main_index_fixture_corpus_reports_indexed_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ds_path = tmp_path / "fixture.sav"
    snes_path = tmp_path / "fixture.srm"
    _write_ds_raw_fixture(ds_path)
    _write_snes_fixture(snes_path)

    assert main(["index-fixture-corpus", str(tmp_path)]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["candidate_file_count"] == 2
    assert report["indexed_file_count"] == 2
    assert report["format_counts"] == {"snes-raw": 1, "ds-raw": 1, "ds-dsv": 0}


def test_main_index_fixture_corpus_returns_error_for_missing_root(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing_path = tmp_path / "missing"

    assert main(["index-fixture-corpus", str(missing_path)]) == 2
    assert "error:" in capsys.readouterr().err


def test_main_validate_fixture_manifest_reports_matching_local_fixture(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    snes_path = tmp_path / "fixture.srm"
    _write_snes_fixture(snes_path)
    raw_bytes = snes_path.read_bytes()
    manifest_path = tmp_path / "fixtures.manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "version": 1,
                "fixtures": [
                    {
                        "fixture_id": "ct-snes-local-test",
                        "path": snes_path.name,
                        "format": "snes-raw",
                        "wrapper": "raw",
                        "size_bytes": len(raw_bytes),
                        "sha256": hashlib.sha256(raw_bytes).hexdigest(),
                        "origin": {
                            "kind": "generated",
                            "source_url": None,
                            "detail": "pytest local fixture",
                        },
                        "slot_summary": {
                            "slot_count": 3,
                            "occupied_slots": [1, 2, 3],
                        },
                        "proves": ["CLI manifest validation path"],
                        "confidence": "high",
                        "usage": ["regression"],
                        "notes": ["generated during test"],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    assert main(["validate-fixture-manifest", str(manifest_path)]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["fixture_count"] == 1
    assert report["format_counts"] == {"snes-raw": 1, "ds-raw": 0, "ds-dsv": 0}
    assert report["usage_counts"] == {"exploration": 0, "regression": 1}
    assert report["fixtures"][0]["fixture_id"] == "ct-snes-local-test"


def test_main_validate_fixture_manifest_returns_error_for_hash_mismatch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    snes_path = tmp_path / "fixture.srm"
    _write_snes_fixture(snes_path)
    manifest_path = tmp_path / "fixtures.manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "version": 1,
                "fixtures": [
                    {
                        "fixture_id": "ct-snes-local-test",
                        "path": str(snes_path),
                        "format": "snes-raw",
                        "wrapper": "raw",
                        "size_bytes": SNES_FILE_SIZE,
                        "sha256": "0" * 64,
                        "origin": {
                            "kind": "generated",
                            "source_url": None,
                            "detail": "pytest local fixture",
                        },
                        "slot_summary": {
                            "slot_count": 3,
                            "occupied_slots": [1],
                        },
                        "proves": ["CLI manifest validation path"],
                        "confidence": "high",
                        "usage": ["regression"],
                        "notes": ["generated during test"],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    assert main(["validate-fixture-manifest", str(manifest_path)]) == 2
    assert "error:" in capsys.readouterr().err


def test_main_probe_fixture_returns_error_for_missing_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing_path = tmp_path / "missing.sav"

    assert main(["probe-fixture", str(missing_path)]) == 2
    assert "error:" in capsys.readouterr().err


def test_finalize_dry_run_names_why_a_real_write_would_refuse(
    capsys: pytest.CaptureFixture[str],
) -> None:
    execution = _mock_execution(output_bytes=None)
    refusal = PlanIssue(
        field_group="campaign_story",
        field="canonical.progress.story_state",
        classification="blocked",
        severity="error",
        message="campaign source: counter 0xE0 is past the corpus",
        default_action="preserve_target",
    )
    execution = replace(execution, plan=replace(execution.plan, issues=(refusal,)))

    status = _finalize_execution_output(
        execution,
        output_path=None,
        report_path=None,
        dry_run=True,
        sidecar_paths=SidecarPaths(mode=SidecarMode.AUTO),
        sidecar_input=SidecarInput(),
    )

    assert status == 2
    err = capsys.readouterr().err
    assert "a real write would refuse: canonical.progress.story_state: campaign source" in err


def test_error_summary_spells_out_only_the_first_errors() -> None:
    issue = PlanIssue(
        field_group="inventory",
        field="canonical.inventory",
        classification="blocked",
        severity="error",
        message="bad entry",
        default_action="preserve_target",
    )
    plan = replace(_mock_execution(output_bytes=None).plan, issues=(issue,) * 7)

    summary = error_summary(plan)

    assert summary is not None
    assert summary.count("bad entry") == 5 and summary.endswith("and 2 more (see the report)")


def test_json_report_escapes_unencodable_input_text_without_losing_it() -> None:
    payload: dict[str, object] = {"input_text": "\ud800", "valid_text": "日本語"}
    encoded = _json_bytes(payload)
    assert json.loads(encoded.decode("utf-8")) == payload


@pytest.mark.parametrize("dry_run", [False, True])
@pytest.mark.parametrize(
    ("platform", "role", "slot_number", "native_unused"),
    [
        ("DS", "source", 2, False),
        ("DS", "source", 3, True),
        ("DS", "destination", 2, True),
        ("DS", "destination", 3, False),
        ("SNES", "source", 2, False),
        ("SNES", "destination", 3, False),
    ],
)
def test_empty_slot_refusal_names_role_slot_and_recovery(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    platform: str,
    role: str,
    slot_number: int,
    native_unused: bool,
    dry_run: bool,
) -> None:
    from saveconv.games.chrono_trigger.adapters.ds import UNUSED_SLOT_MARKER_BYTES

    ds_path, snes_path = tmp_path / "ds.sav", tmp_path / "snes.srm"
    _write_ds_raw_fixture(ds_path)
    _write_snes_fixture(snes_path)
    empty_path = ds_path if platform == "DS" else snes_path
    slot_size = SLOT_SIZE if platform == "DS" else SNES_SLOT_SIZE
    start = (SLOT_BASE if platform == "DS" else 0) + (slot_number - 1) * slot_size
    raw = bytearray(empty_path.read_bytes())
    empty = bytearray(slot_size)
    if native_unused:
        empty[:4] = bytes.fromhex("98badcfe")
        empty[4:0x24] = UNUSED_SLOT_MARKER_BYTES
        empty[0x24:0x28] = slot_size.to_bytes(4, "little")
    raw[start : start + slot_size] = empty
    empty_path.write_bytes(raw)
    reverse = (platform == "DS") == (role == "source")
    source_flag, template_flag = (
        ("--ds", "--snes-template") if reverse else ("--snes", "--ds-template")
    )
    out_path, report_path = tmp_path / "out.save", tmp_path / "report.json"
    args = [
        "ds-to-snes" if reverse else "snes-to-ds",
        source_flag, str(ds_path if reverse else snes_path),
        template_flag, str(snes_path if reverse else ds_path),
        "--ds-slot", str(slot_number if platform == "DS" else 1),
        "--snes-slot", str(slot_number if platform == "SNES" else 1),
        "--out", str(out_path), "--json-report", str(report_path),
    ]
    assert main(args + (["--dry-run"] if dry_run else [])) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        f"error: selected {platform} {role} slot {slot_number} is empty/unused; "
        "choose a populated slot, or create a save in that slot in the game first\n"
    )
    assert not out_path.exists()
    assert not report_path.exists()


@pytest.mark.parametrize("dry_run", [False, True])
@pytest.mark.parametrize(("reverse", "wrapped"), [(False, False), (False, True), (True, False)])
def test_conversion_report_identifies_exact_input_and_output_artifacts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    reverse: bool,
    wrapped: bool,
    dry_run: bool,
) -> None:
    import jsonschema

    from saveconv.games.chrono_trigger.adapters.ds_dsv import wrap_dsv

    schema = json.loads(Path("schemas/conversion-report.schema.json").read_text(encoding="utf-8"))
    monkeypatch.chdir(tmp_path)
    ds_path, snes_path = Path("DS 名.sav"), Path("SNES 名.srm")
    _write_ds_raw_fixture(ds_path)
    _write_snes_fixture(snes_path)
    if wrapped:
        ds_path.write_bytes(wrap_dsv(ds_path.read_bytes()))
    source_path, template_path = (ds_path, snes_path) if reverse else (snes_path, ds_path)
    source_bytes, template_bytes = source_path.read_bytes(), template_path.read_bytes()
    args = [
        "ds-to-snes" if reverse else "snes-to-ds",
        "--ds" if reverse else "--snes", str(source_path),
        "--snes-template" if reverse else "--ds-template", str(template_path),
        "--ds-slot", "1", "--snes-slot", "1",
        "--target-profile", f"chrono_trigger.{'snes' if reverse else 'ds'}.default",
        "--out", "output.save", "--json-report", "report.json",
    ]
    assert main(args + (["--dry-run"] if dry_run else [])) == 0
    capsys.readouterr()
    report = json.loads(Path("report.json").read_text(encoding="utf-8"))
    jsonschema.validate(report, schema)
    assert report["meta"]["source_file"] == {
        "path": str(source_path.resolve()), "sha256": hashlib.sha256(source_bytes).hexdigest(),
    }
    assert report["meta"]["template_file"] == {
        "path": str(template_path.resolve()), "sha256": hashlib.sha256(template_bytes).hexdigest(),
    }
    if dry_run:
        assert "output_file" not in report["meta"]
        assert not Path("output.save").exists()
    else:
        assert report["meta"]["output_file"] == {
            "path": str(Path("output.save").resolve()),
            "sha256": hashlib.sha256(Path("output.save").read_bytes()).hexdigest(),
        }
    assert source_path.read_bytes() == source_bytes
    assert template_path.read_bytes() == template_bytes


def test_output_provenance_names_replaced_symlink_not_its_old_target(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    previous = tmp_path / "previous.save"
    previous.write_bytes(b"old save")
    output = tmp_path / "output.save"
    output.symlink_to(previous)
    report_path = tmp_path / "report.json"
    assert _finalize_execution_output(
        _mock_execution(output_bytes=b"new save"),
        output_path=output,
        report_path=report_path,
        dry_run=False,
        sidecar_paths=SidecarPaths(mode=SidecarMode.OFF),
        sidecar_input=SidecarInput(),
    ) == 0
    capsys.readouterr()
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["meta"]["output_file"] == {
        "path": str(output), "sha256": hashlib.sha256(b"new save").hexdigest(),
    }
    assert output.read_bytes() == b"new save"
    assert previous.read_bytes() == b"old save"
