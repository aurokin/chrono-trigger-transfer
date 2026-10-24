"""Reject invalid native records and progression before conversion can emit blank state."""

from __future__ import annotations

import pytest

from games.chrono_trigger.planners.story_saves import save
from saveconv.core.errors import SaveconvError
from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_DS_DEFAULT,
    CHRONO_TRIGGER_SNES_DEFAULT,
)
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.directions.ds_to_snes import DsToSnesDirection
from saveconv.games.chrono_trigger.directions.snes_to_ds import SnesToDsDirection
from saveconv.games.chrono_trigger.equipment_stats import derive
from saveconv.games.chrono_trigger.story_state import StoryFormat
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter


def _damaged_record(fault: str) -> bytes:
    raw = bytearray(save("ds-raw", 0).raw)
    base = ds.SLOT_BASE
    if fault == "empty":
        raw[base : base + ds.SLOT_SIZE] = bytes(ds.SLOT_SIZE)
    elif fault == "never_written":
        marker = "フォーマット済みファイルデータ\uff01".encode("shift_jis")
        raw[base + 4 : base + 0x24] = marker
    elif fault == "marker":
        raw[base + 4] ^= 0xFF
    else:
        raw[base + 0x24 : base + 0x28] = bytes(4)
    return ds.write_ds_slot_checksum(bytes(raw), 0)


@pytest.mark.parametrize("fault", ["empty", "never_written", "marker", "length"])
def test_ds_record_native_checks_cover_source_and_template(fault: str) -> None:
    raw = _damaged_record(fault)
    with pytest.raises(SaveconvError, match="selected DS source slot 1"):
        DsToSnesDirection().build_plan_from_bytes(
            source_bytes=raw,
            source_slot=0,
            profile=CHRONO_TRIGGER_SNES_DEFAULT,
            policy=compatible_policy(),
        )
    with pytest.raises(SaveconvError, match="selected DS destination slot 1"):
        DsSlotWriter().validate_template(raw, target_slot=0)


@pytest.mark.parametrize("missing_bytes", [1, ds.SETTINGS_RECORD_SIZE])
def test_ds_file_requires_complete_settings_record(missing_bytes: int) -> None:
    raw = save("ds-raw", 0).raw[:-missing_bytes]
    with pytest.raises(SaveconvError, match="invalid DS save size"):
        ds.DsSaveAdapter().parse(raw)


def test_empty_snes_source_slot_refuses_before_blank_state_is_planned() -> None:
    with pytest.raises(SaveconvError, match="SNES source slot 1 is empty/unused"):
        SnesToDsDirection().build_plan_from_bytes(
            source_bytes=snes.write_snes_checksums(bytes(snes.FILE_SIZE)),
            source_slot=0,
            target_bytes=save("ds-raw", 0).raw,
            target_slot=0,
            profile=CHRONO_TRIGGER_DS_DEFAULT,
            policy=compatible_policy(),
        )


@pytest.mark.parametrize("level", [0, 100, 255])
@pytest.mark.parametrize("source_format", ["ds-raw", "snes-raw"])
def test_invalid_character_level_refuses_before_equipment_stat_derivation(
    level: int, source_format: StoryFormat
) -> None:
    raw = bytearray(save(source_format, 0).raw)
    if source_format == "ds-raw":
        block = ds.SLOT_BASE + ds.STATUS_BLOCK_OFFSET + 5 * ds.STATUS_BLOCK_SIZE
        raw[block + ds.CHAR_LEVEL_OFFSET] = level
        raw[block + ds.CHAR_ACCESSORY_OFFSET : block + ds.CHAR_ACCESSORY_OFFSET + 2] = (
            0x3028
        ).to_bytes(2, "little")
        source = ds.write_ds_slot_checksum(bytes(raw), 0)
        with pytest.raises(SaveconvError, match=f"Ayla level.*1..99; got {level}"):
            DsToSnesDirection().build_plan_from_bytes(
                source_bytes=source,
                source_slot=0,
                profile=CHRONO_TRIGGER_SNES_DEFAULT,
                policy=compatible_policy(),
            )
    else:
        block = snes.CHARACTER_BLOCK_OFFSET + 5 * snes.CHARACTER_BLOCK_SIZE
        raw[block + 0x12] = level
        source = snes.write_snes_checksums(bytes(raw))
        with pytest.raises(SaveconvError, match=f"Ayla level.*1..99; got {level}"):
            SnesToDsDirection().build_plan_from_bytes(
                source_bytes=source,
                source_slot=0,
                target_bytes=save("ds-raw", 0).raw,
                target_slot=0,
                profile=CHRONO_TRIGGER_DS_DEFAULT,
                policy=compatible_policy(),
            )


def test_direct_stat_derivation_rejects_invalid_level_before_reading_inputs() -> None:
    with pytest.raises(SaveconvError, match=r"Ayla level.*1\.\.99; got 255"):
        derive("Ayla", {"level": 255}, "snes")
