from __future__ import annotations

from dataclasses import replace

import pytest

import saveconv.games.chrono_trigger.directions.snes_to_ds as snes_to_ds_module
from games.chrono_trigger.synthetic import ds_slot, initialize_save, snes_slot
from saveconv.core.errors import SaveconvError
from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    DecisionRequest,
    PatchWrite,
    PlanMeta,
)
from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_DS_CAMPAIGN,
    CHRONO_TRIGGER_DS_SAFE_V1,
)
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters.ds import (
    CHECKSUM_OFFSET,
    CHECKSUM_SIZE,
    EPOCH_NAME_OFFSET,
    FILE_HEADER_MARKER_BYTES,
    FILE_HEADER_MARKER_OFFSET,
    MAP_ID_OFFSET,
    MIN_FILE_SIZE,
    MONEY_OFFSET,
    NAME_OFFSET,
    NAME_STRIDE,
    NAME_TEXT_LENGTH,
    PARTY_OFFSET,
    POSITION_WORD_OFFSET,
    SAVE_COUNT_OFFSET,
    SLOT_SIZE,
    DsSaveAdapter,
    ds_abs,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.adapters.ds_dsv import DsDsvAdapter, build_dsv_footer_bytes
from saveconv.games.chrono_trigger.adapters.snes import (
    CHECKSUM_BASE,
    GOLD_OFFSET,
    NAME_AREA_OFFSET,
    NAME_ENTRY_SIZE,
    PLAYER_XY_OFFSET,
    WORLD_OFFSET,
    SnesSaveAdapter,
    write_snes_checksums,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    FILE_SIZE as SNES_FILE_SIZE,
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
    SnesToDsDirection,
    SnesToDsDirectionError,
    available_target_profiles,
    build_changed_ranges,
    get_default_target_profile,
    get_target_profile,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.template_compatibility import (
    ProgressionBand,
    TemplateCompatibility,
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
    party: tuple[int, int, int] = (0, 1, 2),
    names: tuple[str, ...] | None = None,
    map_id: int = 496,
    position: tuple[int, int] = (53, 29),
) -> bytes:
    slot = ds_slot()
    slot[EPOCH_NAME_OFFSET : EPOCH_NAME_OFFSET + NAME_TEXT_LENGTH] = _encode_ds_text(epoch_name)
    slot[PARTY_OFFSET : PARTY_OFFSET + 3] = bytes(party)
    slot[MONEY_OFFSET : MONEY_OFFSET + 4] = money.to_bytes(4, "little")
    slot[SAVE_COUNT_OFFSET : SAVE_COUNT_OFFSET + 4] = save_count.to_bytes(4, "little")
    slot[MAP_ID_OFFSET : MAP_ID_OFFSET + 2] = map_id.to_bytes(2, "little")
    position_word = position[0] | (position[1] << 8)
    slot[POSITION_WORD_OFFSET : POSITION_WORD_OFFSET + 2] = position_word.to_bytes(2, "little")
    default_names = names or ("Crono", "Marle", "Lucca", "Robo", "Frog", "Ayla", "Magus")
    for index, name in enumerate(default_names):
        start = NAME_OFFSET + index * NAME_STRIDE
        slot[start : start + NAME_TEXT_LENGTH] = _encode_ds_text(name)
    return bytes(slot)


def _make_ds_raw_file() -> bytes:
    raw = bytearray(MIN_FILE_SIZE)
    initialize_save(raw, "ds-raw")
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    slots = (
        _make_ds_slot(money=111, save_count=1),
        _make_ds_slot(
            epoch_name="Ship",
            money=222,
            save_count=2,
            names=("A", "B", "C", "D", "E", "F", "G"),
        ),
        _make_ds_slot(money=333, save_count=3),
    )
    for index, slot in enumerate(slots):
        start = ds_abs(index, 0)
        raw[start : start + SLOT_SIZE] = slot
    out = bytes(raw)
    for slot_index in range(3):
        out = write_ds_slot_checksum(out, slot_index)
    return out


def _make_matching_ds_raw_file() -> bytes:
    raw = bytearray(MIN_FILE_SIZE)
    initialize_save(raw, "ds-raw")
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    slots = (
        _make_ds_slot(money=111, save_count=1),
        _make_ds_slot(
            epoch_name="WINGS",
            money=654321,
            save_count=9,
            names=("NOVA", "MIRA", "LUNA", "BOLT", "GLEN", "AYLA", "JANUS"),
        ),
        _make_ds_slot(money=333, save_count=3),
    )
    for index, slot in enumerate(slots):
        start = ds_abs(index, 0)
        raw[start : start + SLOT_SIZE] = slot
    out = bytes(raw)
    for slot_index in range(3):
        out = write_ds_slot_checksum(out, slot_index)
    return out


def _make_late_open_ds_raw_file() -> bytes:
    raw = bytearray(MIN_FILE_SIZE)
    initialize_save(raw, "ds-raw")
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    slots = (
        _make_ds_slot(money=111, save_count=1),
        _make_ds_slot(
            epoch_name="Ship",
            money=222,
            save_count=2,
            names=("A", "B", "C", "D", "E", "F", "G"),
            map_id=464,
            position=(24, 22),
        ),
        _make_ds_slot(money=333, save_count=3),
    )
    for index, slot in enumerate(slots):
        start = ds_abs(index, 0)
        raw[start : start + SLOT_SIZE] = slot
    out = bytes(raw)
    for slot_index in range(3):
        out = write_ds_slot_checksum(out, slot_index)
    return out


def _make_final_approach_ds_raw_file() -> bytes:
    raw = bytearray(MIN_FILE_SIZE)
    initialize_save(raw, "ds-raw")
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    slots = (
        _make_ds_slot(money=111, save_count=1),
        _make_ds_slot(
            epoch_name="Ship",
            money=222,
            save_count=2,
            names=("A", "B", "C", "D", "E", "F", "G"),
            map_id=474,
            position=(11, 60),
        ),
        _make_ds_slot(money=333, save_count=3),
    )
    for index, slot in enumerate(slots):
        start = ds_abs(index, 0)
        raw[start : start + SLOT_SIZE] = slot
    out = bytes(raw)
    for slot_index in range(3):
        out = write_ds_slot_checksum(out, slot_index)
    return out


def _make_unknown_band_ds_raw_file() -> bytes:
    raw = bytearray(MIN_FILE_SIZE)
    initialize_save(raw, "ds-raw")
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    slots = (
        _make_ds_slot(money=111, save_count=1),
        _make_ds_slot(
            epoch_name="Ship",
            money=222,
            save_count=2,
            names=("A", "B", "C", "D", "E", "F", "G"),
            map_id=123,
            position=(9, 9),
        ),
        _make_ds_slot(money=333, save_count=3),
    )
    for index, slot in enumerate(slots):
        start = ds_abs(index, 0)
        raw[start : start + SLOT_SIZE] = slot
    out = bytes(raw)
    for slot_index in range(3):
        out = write_ds_slot_checksum(out, slot_index)
    return out


def _make_snes_slot(
    *,
    gold: int = 0,
    save_count: int = 0,
    party: tuple[int, int, int] = (0, 1, 2),
    names: tuple[bytes, ...] | None = None,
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
    default_names = names or (
        b"\xa0\xae\xb5\xa0\x00\x00",  # Ayla
        b"\xac\xa8\xb1\xa0\x00\x00",  # Mara (arbitrary)
        b"\xab\xb4\xad\xa0\x00\x00",  # Luna
        b"\xa1\xae\xab\xb3\x00\x00",  # Bolt
        b"\xa6\xab\xa4\xad\x00\x00",  # Glen
        b"\xa0\xb8\xab\xa0\x00\x00",  # Ayla
        b"\xa9\xa0\xad\xb4\xb2\x00",  # Janus
        b"\xb6\xa8\xad\xa6\xb2\x00",  # Wings
    )
    for index, name_bytes in enumerate(default_names):
        start = NAME_AREA_OFFSET + index * NAME_ENTRY_SIZE
        slot[start : start + NAME_ENTRY_SIZE] = name_bytes
    return bytes(slot)


def _make_snes_raw_file() -> bytes:
    raw = bytearray(SNES_FILE_SIZE)
    initialize_save(raw, "snes-raw")
    raw[0:SNES_SLOT_SIZE] = _make_snes_slot(
        gold=654321,
        save_count=9,
        party=(0, 1, 2),
        names=(
            b"\xad\xae\xb5\xa0\x00\x00",  # Nova
            b"\xac\xa8\xb1\xa0\x00\x00",  # Mira
            b"\xab\xb4\xad\xa0\x00\x00",  # Luna
            b"\xa1\xae\xab\xb3\x00\x00",  # Bolt
            b"\xa6\xab\xa4\xad\x00\x00",  # Glen
            b"\xa0\xb8\xab\xa0\x00\x00",  # Ayla
            b"\xa9\xa0\xad\xb4\xb2\x00",  # Janus
            b"\xb6\xa8\xad\xa6\xb2\x00",  # Wings
        ),
    )
    raw[SNES_SLOT_SIZE : SNES_SLOT_SIZE * 2] = _make_snes_slot(gold=111, save_count=2)
    raw[SNES_SLOT_SIZE * 2 : SNES_SLOT_SIZE * 3] = _make_snes_slot(gold=222, save_count=3)
    return write_snes_checksums(bytes(raw))


def _make_late_open_snes_raw_file() -> bytes:
    raw = bytearray(SNES_FILE_SIZE)
    initialize_save(raw, "snes-raw")
    raw[0:SNES_SLOT_SIZE] = _make_snes_slot(
        gold=654321,
        save_count=9,
        party=(0, 1, 2),
        map_id=464,
        position=(24, 22),
        names=(
            b"\xad\xae\xb5\xa0\x00\x00",
            b"\xac\xa8\xb1\xa0\x00\x00",
            b"\xab\xb4\xad\xa0\x00\x00",
            b"\xa1\xae\xab\xb3\x00\x00",
            b"\xa6\xab\xa4\xad\x00\x00",
            b"\xa0\xb8\xab\xa0\x00\x00",
            b"\xa9\xa0\xad\xb4\xb2\x00",
            b"\xb6\xa8\xad\xa6\xb2\x00",
        ),
    )
    raw[SNES_SLOT_SIZE : SNES_SLOT_SIZE * 2] = _make_snes_slot(gold=111, save_count=2)
    raw[SNES_SLOT_SIZE * 2 : SNES_SLOT_SIZE * 3] = _make_snes_slot(gold=222, save_count=3)
    return write_snes_checksums(bytes(raw))


def _changed_offsets(before: bytes, after: bytes) -> set[int]:
    return {index for index, (lhs, rhs) in enumerate(zip(before, after, strict=True)) if lhs != rhs}


def _allowed_offsets_from_writes(
    *,
    target_slot: int,
    writes: tuple[PatchWrite, ...],
) -> set[int]:
    target_base = ds_abs(target_slot, 0)
    allowed_offsets: set[int] = {
        target_base + absolute
        for write in writes
        for absolute in range(write.offset, write.offset + write.length)
    }
    allowed_offsets.update(
        target_base + absolute
        for absolute in range(CHECKSUM_OFFSET, CHECKSUM_OFFSET + CHECKSUM_SIZE)
    )
    return allowed_offsets


def test_get_default_target_profile_continues_the_playthrough() -> None:
    assert get_default_target_profile().profile_id == CHRONO_TRIGGER_DS_CAMPAIGN.profile_id


def test_available_target_profiles_excludes_non_ds_targets() -> None:
    assert [profile.profile_id for profile in available_target_profiles()] == [
        "chrono_trigger.ds.default",
        "chrono_trigger.ds.safe_v1",
        "chrono_trigger.ds.safe_v2",
        "chrono_trigger.ds.source_inventory",
        "chrono_trigger.ds.cathedral_experimental",
        "chrono_trigger.ds.rescue_experimental",
        "chrono_trigger.ds.cat_candy_experimental",
        "chrono_trigger.ds.silver_points_experimental",
        "chrono_trigger.ds.household_experimental",
        "chrono_trigger.ds.campaign",
        "chrono_trigger.ds.campaign_experimental",
    ]


def test_get_default_target_profile_raises_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "saveconv.games.chrono_trigger.directions.snes_to_ds.default_profiles",
        lambda: (),
    )

    with pytest.raises(SnesToDsDirectionError, match="unknown default target profile"):
        get_default_target_profile()


def test_get_default_target_profile_skips_nonmatching_profile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    alternate = replace(
        CHRONO_TRIGGER_DS_CAMPAIGN,
        profile_id="chrono_trigger.ds.other",
    )
    monkeypatch.setattr(
        "saveconv.games.chrono_trigger.directions.snes_to_ds.default_profiles",
        lambda: (alternate, CHRONO_TRIGGER_DS_CAMPAIGN),
    )

    assert get_default_target_profile().profile_id == CHRONO_TRIGGER_DS_CAMPAIGN.profile_id


def test_get_target_profile_returns_requested_safe_v2() -> None:
    assert get_target_profile("chrono_trigger.ds.safe_v2").profile_id == "chrono_trigger.ds.safe_v2"


def test_get_target_profile_raises_for_unknown_profile() -> None:
    with pytest.raises(SnesToDsDirectionError, match="unknown target profile"):
        get_target_profile("chrono_trigger.ds.unknown")


def test_build_plan_from_bytes_emits_names_and_resource_writes() -> None:
    direction = SnesToDsDirection()

    plan = direction.build_plan_from_bytes(
        source_bytes=_make_snes_raw_file(),
        source_slot=0,
        target_bytes=_make_ds_raw_file(),
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert plan.meta.source_slot == 0
    assert plan.meta.target_slot == 1
    assert len(plan.writes) == 13
    assert plan.owned_field_groups == ("names", "resources", "party")
    assert plan.writes[0].field == "canonical.names.characters.Crono"
    assert plan.writes[-1].field == "canonical.party.active[2]"


def test_build_plan_type_checks_source_and_target() -> None:
    direction = SnesToDsDirection()
    source_ir = SnesSaveAdapter().extract_ir(SnesSaveAdapter().parse(_make_snes_raw_file()), 0)
    target_ir = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(_make_ds_raw_file()), 0)

    with pytest.raises(TypeError, match="ChronoTriggerIr source"):
        direction.build_plan(
            source=object(),
            source_slot=0,
            target=target_ir,
            target_slot=1,
            profile=CHRONO_TRIGGER_DS_SAFE_V1,
            policy=compatible_policy(),
        )
    with pytest.raises(TypeError, match="ChronoTriggerIr target"):
        direction.build_plan(
            source=source_ir,
            source_slot=0,
            target=object(),
            target_slot=1,
            profile=CHRONO_TRIGGER_DS_SAFE_V1,
            policy=compatible_policy(),
        )


def test_execute_conversion_raw_template_patches_names_and_resources_only() -> None:
    direction = SnesToDsDirection()

    execution = direction.execute_conversion(
        source_bytes=_make_snes_raw_file(),
        source_slot=0,
        target_bytes=_make_ds_raw_file(),
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert execution.output_bytes is not None
    assert execution.output_format == "ds-raw"
    reparsed = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(execution.output_bytes), 1)
    assert reparsed.canonical["names"]["characters"]["Crono"] == "NOVA"
    assert reparsed.canonical["names"]["epoch"] == "WINGS"
    assert reparsed.canonical["resources"]["gold"] == 654321
    assert reparsed.canonical["resources"]["save_count"] == 9
    summary = execution.report.byte_diff_summary
    assert summary is not None
    assert summary["comparison_space"] == "raw"
    assert summary["input_format"] == "ds-raw"
    assert summary["output_format"] == "ds-raw"
    assert summary["before_size"] == MIN_FILE_SIZE
    assert summary["after_size"] == MIN_FILE_SIZE
    assert isinstance(summary["changed_byte_count"], int)
    assert summary["changed_byte_count"] > 0
    assert summary["changed_ranges"]


def test_execute_conversion_raw_template_preserves_non_target_bytes_and_reports_exact_diff() -> (
    None
):
    direction = SnesToDsDirection()
    target_bytes = _make_ds_raw_file()

    execution = direction.execute_conversion(
        source_bytes=_make_snes_raw_file(),
        source_slot=0,
        target_bytes=target_bytes,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert execution.output_bytes is not None
    changed_offsets = _changed_offsets(target_bytes, execution.output_bytes)
    allowed_offsets = _allowed_offsets_from_writes(
        target_slot=1,
        writes=execution.plan.writes,
    )
    summary = execution.report.byte_diff_summary

    assert changed_offsets <= allowed_offsets
    assert execution.output_bytes[: ds_abs(0, 0)] == target_bytes[: ds_abs(0, 0)]
    assert (
        execution.output_bytes[ds_abs(0, 0) : ds_abs(0, 0) + SLOT_SIZE]
        == target_bytes[ds_abs(0, 0) : ds_abs(0, 0) + SLOT_SIZE]
    )
    assert (
        execution.output_bytes[ds_abs(2, 0) : ds_abs(2, 0) + SLOT_SIZE]
        == target_bytes[ds_abs(2, 0) : ds_abs(2, 0) + SLOT_SIZE]
    )
    assert summary is not None
    assert summary["changed_byte_count"] == len(changed_offsets)
    assert summary["changed_ranges"] == list(
        build_changed_ranges(target_bytes, execution.output_bytes)
    )


def test_execute_conversion_dsv_template_preserves_wrapper_by_default() -> None:
    direction = SnesToDsDirection()
    wrapped_template = DsDsvAdapter().wrap(_make_ds_raw_file())

    execution = direction.execute_conversion(
        source_bytes=_make_snes_raw_file(),
        source_slot=0,
        target_bytes=wrapped_template,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert execution.output_bytes is not None
    assert execution.output_format == "ds-dsv"
    reparsed = DsDsvAdapter().parse(execution.output_bytes)
    assert reparsed.raw_bytes != _make_ds_raw_file()
    assert execution.report.byte_diff_summary is not None
    assert execution.report.meta.target_format == "ds-dsv"
    assert execution.report.byte_diff_summary["comparison_space"] == "wrapped"
    assert execution.report.byte_diff_summary["input_format"] == "ds-dsv"
    assert execution.report.byte_diff_summary["output_format"] == "ds-dsv"


def test_execute_conversion_dsv_template_preserves_non_target_and_wrapper_bytes() -> None:
    direction = SnesToDsDirection()
    wrapped_template = (
        _make_ds_raw_file()
        + b"\xaa\xbb\xcc\xdd"
        + build_dsv_footer_bytes(
            actually_written_size=MIN_FILE_SIZE,
            padded_size=MIN_FILE_SIZE,
            save_type=7,
            address_size=2,
            save_size=65536,
            version_number=0,
        )
    )

    execution = direction.execute_conversion(
        source_bytes=_make_snes_raw_file(),
        source_slot=0,
        target_bytes=wrapped_template,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert execution.output_bytes is not None
    wrapped_before = DsDsvAdapter().parse(wrapped_template)
    wrapped_after = DsDsvAdapter().parse(execution.output_bytes)
    changed_offsets = _changed_offsets(wrapped_template, execution.output_bytes)
    allowed_offsets = _allowed_offsets_from_writes(
        target_slot=1,
        writes=execution.plan.writes,
    )
    summary = execution.report.byte_diff_summary

    assert wrapped_after.footer == wrapped_before.footer
    assert wrapped_after.raw_bytes[: ds_abs(0, 0)] == wrapped_before.raw_bytes[: ds_abs(0, 0)]
    assert (
        wrapped_after.raw_bytes[ds_abs(0, 0) : ds_abs(0, 0) + SLOT_SIZE]
        == (wrapped_before.raw_bytes[ds_abs(0, 0) : ds_abs(0, 0) + SLOT_SIZE])
    )
    assert (
        wrapped_after.raw_bytes[ds_abs(2, 0) : ds_abs(2, 0) + SLOT_SIZE]
        == (wrapped_before.raw_bytes[ds_abs(2, 0) : ds_abs(2, 0) + SLOT_SIZE])
    )
    assert (
        wrapped_after.wrapped_bytes[MIN_FILE_SIZE:]
        == (wrapped_before.wrapped_bytes[MIN_FILE_SIZE:])
    )
    assert {offset for offset in changed_offsets if offset < MIN_FILE_SIZE} <= allowed_offsets
    assert summary is not None
    assert summary["changed_byte_count"] == len(changed_offsets)
    assert summary["changed_ranges"] == list(
        build_changed_ranges(wrapped_template, execution.output_bytes)
    )


def test_execute_conversion_can_force_raw_output_from_dsv_template() -> None:
    direction = SnesToDsDirection()

    execution = direction.execute_conversion(
        source_bytes=_make_snes_raw_file(),
        source_slot=0,
        target_bytes=DsDsvAdapter().wrap(_make_ds_raw_file()),
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
        output_wrapper="raw",
    )

    assert execution.output_bytes is not None
    assert execution.output_format == "ds-raw"
    assert not execution.output_bytes.endswith(b"|-DESMUME SAVE-|")
    assert execution.report.byte_diff_summary is not None
    assert execution.report.meta.target_format == "ds-raw"
    assert execution.report.byte_diff_summary["comparison_space"] == "artifact"


def test_execute_conversion_can_force_dsv_output_from_raw_template() -> None:
    direction = SnesToDsDirection()

    execution = direction.execute_conversion(
        source_bytes=_make_snes_raw_file(),
        source_slot=0,
        target_bytes=_make_ds_raw_file(),
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
        output_wrapper="dsv",
    )

    assert execution.output_bytes is not None
    assert execution.output_format == "ds-dsv"
    reparsed = DsDsvAdapter().parse(execution.output_bytes)
    converted = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(reparsed.raw_bytes), 1)
    assert converted.canonical["resources"]["gold"] == 654321
    assert execution.report.byte_diff_summary is not None
    assert execution.report.meta.target_format == "ds-dsv"
    assert execution.report.byte_diff_summary["comparison_space"] == "artifact"
    before_size = execution.report.byte_diff_summary["before_size"]
    assert isinstance(before_size, int)
    assert before_size == MIN_FILE_SIZE
    assert execution.report.byte_diff_summary["output_format"] == "ds-dsv"


def test_execute_conversion_dry_run_returns_report_and_no_output() -> None:
    direction = SnesToDsDirection()

    execution = direction.execute_conversion(
        source_bytes=_make_snes_raw_file(),
        source_slot=0,
        target_bytes=_make_ds_raw_file(),
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
        dry_run=True,
    )

    assert execution.output_bytes is None
    assert execution.output_format == "ds-raw"
    assert execution.plan.writes
    assert execution.report.meta.target_format == "ds-raw"
    assert execution.report.byte_diff_summary is None


def test_execute_conversion_dry_run_reports_forced_dsv_output_format() -> None:
    direction = SnesToDsDirection()

    execution = direction.execute_conversion(
        source_bytes=_make_snes_raw_file(),
        source_slot=0,
        target_bytes=_make_ds_raw_file(),
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
        output_wrapper="dsv",
        dry_run=True,
    )

    assert execution.output_bytes is None
    assert execution.output_format == "ds-dsv"
    assert execution.report.meta.target_format == "ds-dsv"
    assert execution.report.byte_diff_summary is None


def test_execute_conversion_dry_run_rejects_invalid_ds_template() -> None:
    direction = SnesToDsDirection()
    raw = bytearray(_make_ds_raw_file())
    raw[ds_abs(1, MONEY_OFFSET)] ^= 0x01

    with pytest.raises(SaveconvError, match="checksum-valid"):
        direction.execute_conversion(
            source_bytes=_make_snes_raw_file(),
            source_slot=0,
            target_bytes=bytes(raw),
            target_slot=1,
            profile=CHRONO_TRIGGER_DS_SAFE_V1,
            policy=compatible_policy(),
            dry_run=True,
        )


def test_execute_conversion_raw_template_noop_reports_zero_changed_bytes() -> None:
    direction = SnesToDsDirection()
    target_bytes = _make_matching_ds_raw_file()

    execution = direction.execute_conversion(
        source_bytes=_make_snes_raw_file(),
        source_slot=0,
        target_bytes=target_bytes,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert execution.output_bytes == target_bytes
    assert execution.report.byte_diff_summary is not None
    assert execution.report.byte_diff_summary["changed_byte_count"] == 0
    assert execution.report.byte_diff_summary["changed_ranges"] == []


def test_changed_ranges_returns_empty_tuple_for_identical_bytes() -> None:
    assert build_changed_ranges(b"\x01\x02", b"\x01\x02") == ()


def test_execute_conversion_rejects_invalid_source_checksum() -> None:
    direction = SnesToDsDirection()
    raw = bytearray(_make_snes_raw_file())
    raw[CHECKSUM_BASE] ^= 0xFF

    with pytest.raises(SnesToDsDirectionError, match="source slot checksum is invalid"):
        direction.execute_conversion(
            source_bytes=bytes(raw),
            source_slot=0,
            target_bytes=_make_ds_raw_file(),
            target_slot=1,
            profile=CHRONO_TRIGGER_DS_SAFE_V1,
            policy=compatible_policy(),
        )


def test_execute_conversion_rejects_out_of_range_source_slot() -> None:
    direction = SnesToDsDirection()

    with pytest.raises(SaveconvError, match="slot index out of range"):
        direction.execute_conversion(
            source_bytes=_make_snes_raw_file(),
            source_slot=99,
            target_bytes=_make_ds_raw_file(),
            target_slot=1,
            profile=CHRONO_TRIGGER_DS_SAFE_V1,
            policy=compatible_policy(),
        )


def test_execute_conversion_treats_invalid_dsv_cookie_tail_as_raw_template() -> None:
    direction = SnesToDsDirection()
    raw_template = _make_ds_raw_file() + b"\xaa|-DESMUME SAVE-|"

    execution = direction.execute_conversion(
        source_bytes=_make_snes_raw_file(),
        source_slot=0,
        target_bytes=raw_template,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert execution.output_bytes is not None
    assert execution.output_format == "ds-raw"


def test_execute_conversion_rejects_invalid_dsv_cookie_tail_with_dsv_hint() -> None:
    direction = SnesToDsDirection()
    raw_template = _make_ds_raw_file() + b"\xaa|-DESMUME SAVE-|"

    with pytest.raises(SaveconvError, match=r"malformed DeSmuME \.dsv template"):
        direction.execute_conversion(
            source_bytes=_make_snes_raw_file(),
            source_slot=0,
            target_bytes=raw_template,
            target_slot=1,
            profile=CHRONO_TRIGGER_DS_SAFE_V1,
            policy=compatible_policy(),
            input_wrapper_hint="ds-dsv",
        )


def test_execute_conversion_treats_long_cookie_terminated_raw_tail_as_raw_template() -> None:
    direction = SnesToDsDirection()
    raw_template = _make_ds_raw_file() + (b"\xaa" * 24) + b"|-DESMUME SAVE-|"

    execution = direction.execute_conversion(
        source_bytes=_make_snes_raw_file(),
        source_slot=0,
        target_bytes=raw_template,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert execution.output_bytes is not None
    assert execution.output_format == "ds-raw"


def test_execute_conversion_rejects_malformed_dsv_template() -> None:
    direction = SnesToDsDirection()
    wrapped_template = bytearray(DsDsvAdapter().wrap(_make_ds_raw_file()))
    wrapped_template[-36:-32] = (0xFFFFFFFF).to_bytes(4, "little")

    with pytest.raises(SaveconvError, match=r"ambiguous DS template"):
        direction.execute_conversion(
            source_bytes=_make_snes_raw_file(),
            source_slot=0,
            target_bytes=bytes(wrapped_template),
            target_slot=1,
            profile=CHRONO_TRIGGER_DS_SAFE_V1,
            policy=compatible_policy(),
        )


def test_execute_conversion_rejects_zero_padded_size_dsv_template() -> None:
    direction = SnesToDsDirection()
    wrapped_template = bytearray(DsDsvAdapter().wrap(_make_ds_raw_file()))
    wrapped_template[-36:-32] = (0).to_bytes(4, "little")

    with pytest.raises(SaveconvError, match=r"ambiguous DS template"):
        direction.execute_conversion(
            source_bytes=_make_snes_raw_file(),
            source_slot=0,
            target_bytes=bytes(wrapped_template),
            target_slot=1,
            profile=CHRONO_TRIGGER_DS_SAFE_V1,
            policy=compatible_policy(),
        )


def test_execute_conversion_rejects_structured_invalid_footer_tail_without_hint() -> None:
    direction = SnesToDsDirection()
    raw_template = _make_ds_raw_file() + build_dsv_footer_bytes(
        actually_written_size=MIN_FILE_SIZE,
        padded_size=0xFFFFFFFF,
        save_type=7,
        address_size=2,
        save_size=65536,
        version_number=0,
    )

    with pytest.raises(SaveconvError, match=r"ambiguous DS template"):
        direction.execute_conversion(
            source_bytes=_make_snes_raw_file(),
            source_slot=0,
            target_bytes=raw_template,
            target_slot=1,
            profile=CHRONO_TRIGGER_DS_SAFE_V1,
            policy=compatible_policy(),
        )


def test_execute_conversion_treats_structured_invalid_footer_tail_as_raw_with_hint() -> None:
    direction = SnesToDsDirection()
    raw_template = _make_ds_raw_file() + build_dsv_footer_bytes(
        actually_written_size=MIN_FILE_SIZE,
        padded_size=0xFFFFFFFF,
        save_type=7,
        address_size=2,
        save_size=65536,
        version_number=0,
    )

    execution = direction.execute_conversion(
        source_bytes=_make_snes_raw_file(),
        source_slot=0,
        target_bytes=raw_template,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
        input_wrapper_hint="ds-raw",
    )

    assert execution.output_bytes is not None
    assert execution.output_format == "ds-raw"


def test_execute_conversion_rejects_structured_invalid_footer_tail_as_dsv_with_hint() -> None:
    direction = SnesToDsDirection()
    raw_template = _make_ds_raw_file() + build_dsv_footer_bytes(
        actually_written_size=MIN_FILE_SIZE,
        padded_size=0xFFFFFFFF,
        save_type=7,
        address_size=2,
        save_size=65536,
        version_number=0,
    )

    with pytest.raises(SaveconvError, match=r"malformed DeSmuME \.dsv template"):
        direction.execute_conversion(
            source_bytes=_make_snes_raw_file(),
            source_slot=0,
            target_bytes=raw_template,
            target_slot=1,
            profile=CHRONO_TRIGGER_DS_SAFE_V1,
            policy=compatible_policy(),
            input_wrapper_hint="ds-dsv",
        )


def test_execute_conversion_preserves_noop_wrapped_output_bytes() -> None:
    direction = SnesToDsDirection()
    raw_template = _make_matching_ds_raw_file()
    wrapped_template = (
        raw_template
        + b"\xaa\xbb"
        + build_dsv_footer_bytes(
            actually_written_size=len(raw_template) - 16,
            padded_size=len(raw_template),
            save_type=7,
            address_size=2,
            save_size=len(raw_template),
            version_number=0,
        )
    )

    execution = direction.execute_conversion(
        source_bytes=_make_snes_raw_file(),
        source_slot=0,
        target_bytes=wrapped_template,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert execution.output_format == "ds-dsv"
    assert execution.output_bytes == wrapped_template
    assert execution.report.byte_diff_summary is not None
    assert execution.report.byte_diff_summary["changed_byte_count"] == 0


def test_execute_conversion_rejects_unresolved_plan_before_writer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    direction = SnesToDsDirection()
    unresolved_plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        decision_requests=(
            DecisionRequest(
                decision_id="party.choice",
                field="canonical.party.active",
                reason="ambiguous",
                options=({"id": "preserve"}, {"id": "drop"}),
            ),
        ),
    )

    def _mock_build_plan(**_: object) -> ConversionPlan:
        return unresolved_plan

    monkeypatch.setattr(direction, "build_plan", _mock_build_plan)

    with pytest.raises(Exception, match="unresolved conversion plan"):
        direction.execute_conversion(
            source_bytes=_make_snes_raw_file(),
            source_slot=0,
            target_bytes=_make_ds_raw_file(),
            target_slot=1,
            profile=CHRONO_TRIGGER_DS_SAFE_V1,
            policy=replace(compatible_policy(), interactive=True),
        )


def test_protocol_execute_requires_explicit_slots() -> None:
    direction = SnesToDsDirection()

    with pytest.raises(SnesToDsDirectionError, match="explicit source and target slots"):
        direction.execute(
            source_bytes=_make_snes_raw_file(),
            source_slot=None,
            target_bytes=_make_ds_raw_file(),
            target_slot=1,
            profile=CHRONO_TRIGGER_DS_SAFE_V1,
            policy=compatible_policy(),
        )


def test_protocol_execute_returns_raw_output_and_report() -> None:
    direction = SnesToDsDirection()

    output_bytes, report = direction.execute(
        source_bytes=_make_snes_raw_file(),
        source_slot=0,
        target_bytes=_make_ds_raw_file(),
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert isinstance(output_bytes, bytes)
    assert report.meta.target_slot == 1
    assert report.byte_diff_summary is not None
    assert report.template_compatibility is not None
    assert report.template_compatibility["classification"] == "risky"
    assert report.template_band_validation is not None
    assert report.template_band_validation["classification"] == "matches_template"
    assert report.template_band_validation["output_band"]["band_id"] == "early_present"
    assert report.runtime_crosswalk_validation is not None
    assert report.runtime_crosswalk_validation["mode"] == "predict"
    assert report.runtime_crosswalk_validation["status"] == "predicted"
    assert report.runtime_crosswalk_validation["slot_number"] == 2
    assert report.runtime_crosswalk_validation["summary"] == {
        "checked_exact_regions": 18,
        "passed": None,
        "failed": None,
        "research_only_regions": 3,
        "slot_count": 3,
    }


def test_execute_conversion_reports_risky_template_band_match() -> None:
    direction = SnesToDsDirection()

    execution = direction.execute_conversion(
        source_bytes=_make_late_open_snes_raw_file(),
        source_slot=0,
        target_bytes=_make_late_open_ds_raw_file(),
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
        dry_run=True,
    )

    assert execution.report.template_compatibility is not None
    assert execution.report.template_compatibility["classification"] == "risky"


def test_execute_conversion_reports_risky_related_template_band_match() -> None:
    direction = SnesToDsDirection()

    execution = direction.execute_conversion(
        source_bytes=_make_late_open_snes_raw_file(),
        source_slot=0,
        target_bytes=_make_final_approach_ds_raw_file(),
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
        dry_run=True,
    )

    assert execution.report.template_compatibility is not None
    assert execution.report.template_compatibility["classification"] == "risky"


def test_execute_conversion_reports_template_band_validation_for_matching_band() -> None:
    direction = SnesToDsDirection()

    execution = direction.execute_conversion(
        source_bytes=_make_late_open_snes_raw_file(),
        source_slot=0,
        target_bytes=_make_late_open_ds_raw_file(),
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert execution.report.template_band_validation is not None
    assert execution.report.template_band_validation["classification"] == "matches_template"
    assert (
        execution.report.template_band_validation["selected_template_band"]["band_id"]
        == "late_open_hub"
    )
    assert execution.report.template_band_validation["output_band"]["band_id"] == "late_open_hub"


def test_execute_conversion_keeps_incompatible_template_blocked_after_matching_output_validation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    direction = SnesToDsDirection()

    def _incompatible_source_output(*_args: object, **_kwargs: object) -> TemplateCompatibility:
        late_open_band = ProgressionBand(
            band_id="late_open_hub",
            label="End of Time / Late-Open Hub",
            confidence="strong",
            map_id=464,
            position={"x": 24, "y": 22},
            reasons=("forced incompatible compatibility for regression coverage",),
        )
        return TemplateCompatibility(
            classification="incompatible",
            score=20,
            source_band=late_open_band,
            target_band=late_open_band,
            reasons=("forced incompatible compatibility for regression coverage",),
        )

    monkeypatch.setattr(
        "saveconv.games.chrono_trigger.directions.snes_to_ds.score_template_compatibility",
        _incompatible_source_output,
    )

    execution = direction.execute_conversion(
        source_bytes=_make_late_open_snes_raw_file(),
        source_slot=0,
        target_bytes=_make_late_open_ds_raw_file(),
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    template_band_validation = execution.report.template_band_validation
    assert template_band_validation is not None
    assert template_band_validation["classification"] == "matches_template"
    assert template_band_validation["source_output_classification"] == "incompatible"
    outcome_summary = execution.report.outcome_summary
    assert outcome_summary is not None
    assert outcome_summary["continuation_status"] == "blocked"


def test_execute_conversion_reports_unknown_template_band_when_selected_template_band_unknown() -> (
    None
):
    direction = SnesToDsDirection()

    execution = direction.execute_conversion(
        source_bytes=_make_late_open_snes_raw_file(),
        source_slot=0,
        target_bytes=_make_unknown_band_ds_raw_file(),
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert execution.report.template_band_validation is not None
    assert execution.report.template_band_validation["classification"] == "unknown"
    assert (
        execution.report.template_band_validation["selected_template_band"]["band_id"] == "unknown"
    )


def test_execute_conversion_reports_shifted_template_band_validation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    direction = SnesToDsDirection()

    def _emit_shifted_output(_self: DsSlotWriter, _template: bytes, _plan: object) -> bytes:
        return _make_final_approach_ds_raw_file()

    monkeypatch.setattr(DsSlotWriter, "apply_plan", _emit_shifted_output)

    execution = direction.execute_conversion(
        source_bytes=_make_late_open_snes_raw_file(),
        source_slot=0,
        target_bytes=_make_late_open_ds_raw_file(),
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert execution.report.template_band_validation is not None
    assert execution.report.template_band_validation["classification"] == "shifted"
    assert execution.report.template_band_validation["source_output_classification"] == "risky"
    assert execution.report.template_band_validation["output_band"]["band_id"] == "final_approach"


def test_execute_conversion_reports_unknown_template_band_validation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    direction = SnesToDsDirection()

    def _emit_unknown_output(_self: DsSlotWriter, _template: bytes, _plan: object) -> bytes:
        return _make_unknown_band_ds_raw_file()

    monkeypatch.setattr(DsSlotWriter, "apply_plan", _emit_unknown_output)

    execution = direction.execute_conversion(
        source_bytes=_make_late_open_snes_raw_file(),
        source_slot=0,
        target_bytes=_make_late_open_ds_raw_file(),
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert execution.report.template_band_validation is not None
    assert execution.report.template_band_validation["classification"] == "unknown"
    assert execution.report.template_band_validation["output_band"]["band_id"] == "unknown"


def test_execute_conversion_normalizes_non_target_output_band_to_unknown(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    direction = SnesToDsDirection()
    original_infer = snes_to_ds_module.infer_progression_band

    def _infer_with_source_only_output(ir: ChronoTriggerIr) -> ProgressionBand:
        band = original_infer(ir)
        if getattr(ir, "meta", {}).get("source", {}).get("format") == "ds-raw":
            return ProgressionBand(
                band_id="prehistoric_arc",
                label="Prehistoric Arc",
                confidence="weak",
                map_id=499,
                position={"x": 10, "y": 10},
                reasons=("forced source-only band for output normalization test",),
            )
        return band

    monkeypatch.setattr(snes_to_ds_module, "infer_progression_band", _infer_with_source_only_output)

    execution = direction.execute_conversion(
        source_bytes=_make_late_open_snes_raw_file(),
        source_slot=0,
        target_bytes=_make_late_open_ds_raw_file(),
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert execution.report.template_band_validation is not None
    assert execution.report.template_band_validation["classification"] == "shifted"
    assert execution.report.template_band_validation["output_band"]["band_id"] == "unknown"


def test_execute_conversion_reports_template_band_without_extra_reason_when_compatible(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    direction = SnesToDsDirection()

    def _compatible_source_output(*_args: object, **_kwargs: object) -> TemplateCompatibility:
        early_band = ProgressionBand(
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
            source_band=early_band,
            target_band=early_band,
            reasons=("same trusted progression band",),
        )

    monkeypatch.setattr(
        "saveconv.games.chrono_trigger.directions.snes_to_ds.score_template_compatibility",
        _compatible_source_output,
    )

    execution = direction.execute_conversion(
        source_bytes=_make_snes_raw_file(),
        source_slot=0,
        target_bytes=_make_ds_raw_file(),
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert execution.report.template_band_validation is not None
    assert execution.report.template_band_validation["classification"] == "matches_template"
    assert execution.report.template_band_validation["source_output_classification"] == "compatible"
    assert execution.report.template_band_validation["reasons"] == [
        "output progression band remains aligned with the selected template band"
    ]


def test_rank_templates_returns_late_open_source_band_and_honors_top() -> None:
    direction = SnesToDsDirection()

    ranking = direction.rank_templates(
        source_bytes=_make_late_open_snes_raw_file(),
        source_slot=0,
        include_supporting_only=False,
        top=2,
    )

    assert ranking.source_band.band_id == "late_open_hub"
    assert ranking.source_party == ("Crono", "Marle", "Lucca")
    assert len(ranking.ranked_candidates) == 2
    assert ranking.ranked_candidates[0].rank == 1
    assert ranking.ranked_candidates[1].rank == 2
    assert ranking.ranked_candidates[0].candidate.band_id == "late_open_hub"


def test_conversion_preserves_target_fair_resources_with_confirmed_source_values() -> None:
    source = bytearray(_make_snes_raw_file())
    source[0x655] = 15
    source[0x662] = 200
    target = bytearray(_make_ds_raw_file())
    target[ds_abs(1, 0x27A)] = 75
    target[ds_abs(1, 0x287)] = 2
    execution = SnesToDsDirection().execute_conversion(
        source_bytes=write_snes_checksums(bytes(source)),
        source_slot=0,
        target_bytes=write_ds_slot_checksum(bytes(target), 1),
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    assert execution.output_bytes is not None
    assert execution.output_bytes[ds_abs(1, 0x27A)] == 75
    assert execution.output_bytes[ds_abs(1, 0x287)] == 2
    assert all(
        not (write.offset <= offset < write.offset + write.length)
        for write in execution.plan.writes
        for offset in (0x27A, 0x287)
    )
    issues = [issue for issue in execution.plan.issues if issue.field_group == "resources"]
    assert {issue.field for issue in issues} == {
        "canonical.resources.silver_points",
        "canonical.resources.cat_food",
    }
    assert all(issue.default_action == "preserve_target" for issue in issues)
    assert all("not write-owned" in issue.message for issue in issues)
