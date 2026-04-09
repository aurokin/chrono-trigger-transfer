from __future__ import annotations

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    DecisionRequest,
    PatchWrite,
    PlanIssue,
    PlanMeta,
)
from saveconv.core.policies.capability_profiles import CHRONO_TRIGGER_DS_SAFE_V1
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters.ds import (
    CHECKSUM_OFFSET,
    CHECKSUM_SIZE,
    EPOCH_NAME_OFFSET,
    FILE_HEADER_MARKER_BYTES,
    FILE_HEADER_MARKER_OFFSET,
    MIN_FILE_SIZE,
    MONEY_OFFSET,
    NAME_OFFSET,
    NAME_STRIDE,
    NAME_TEXT_LENGTH,
    PARTY_EMPTY_SENTINEL,
    PARTY_OFFSET,
    SAVE_COUNT_OFFSET,
    SLOT_SIZE,
    DsSaveAdapter,
    ds_abs,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.profiled import build_profiled_plan
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter, DsSlotWriterError


def _encode_ds_text(text: str) -> bytes:
    payload = text.encode("shift_jis")
    if len(payload) > NAME_TEXT_LENGTH:
        raise AssertionError("test fixture text exceeds DS text length")
    return payload + b"\x00" * (NAME_TEXT_LENGTH - len(payload))


def _make_slot(
    *,
    epoch_name: str = "Epoch",
    party: tuple[int, int, int] = (0, 1, 2),
    money: int = 0,
    save_count: int = 0,
    names: tuple[str, ...] | None = None,
) -> bytes:
    slot = bytearray(SLOT_SIZE)
    slot[EPOCH_NAME_OFFSET : EPOCH_NAME_OFFSET + NAME_TEXT_LENGTH] = _encode_ds_text(epoch_name)
    slot[MONEY_OFFSET : MONEY_OFFSET + 4] = money.to_bytes(4, "little")
    slot[SAVE_COUNT_OFFSET : SAVE_COUNT_OFFSET + 4] = save_count.to_bytes(4, "little")
    slot[NAME_OFFSET + 10 : NAME_OFFSET + 16] = b"\xAA" * 6
    slot[NAME_OFFSET + NAME_STRIDE + 10 : NAME_OFFSET + NAME_STRIDE + 16] = b"\xBB" * 6
    slot[EPOCH_NAME_OFFSET + 10 : EPOCH_NAME_OFFSET + 16] = b"\xCC" * 6
    slot[PARTY_OFFSET : PARTY_OFFSET + 3] = bytes(party)
    default_names = names or (
        "Crono",
        "Marle",
        "Lucca",
        "Robo",
        "Frog",
        "Ayla",
        "Magus",
    )
    for index, name in enumerate(default_names):
        start = NAME_OFFSET + index * NAME_STRIDE
        slot[start : start + NAME_TEXT_LENGTH] = _encode_ds_text(name)
    return bytes(slot)


def _make_raw_file() -> bytes:
    raw = bytearray(MIN_FILE_SIZE + 4)
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    slots = (
        _make_slot(money=111, save_count=1),
        _make_slot(
            epoch_name="Ship",
            party=(PARTY_EMPTY_SENTINEL, PARTY_EMPTY_SENTINEL, PARTY_EMPTY_SENTINEL),
            money=222,
            save_count=2,
            names=("A", "B", "C", "D", "E", "F", "G"),
        ),
        _make_slot(money=333, save_count=3),
    )
    for index, slot in enumerate(slots):
        start = ds_abs(index, 0)
        raw[start : start + SLOT_SIZE] = slot
    raw[-4:] = b"\xDE\xAD\xBE\xEF"
    out = bytes(raw)
    for slot_index in range(3):
        out = write_ds_slot_checksum(out, slot_index)
    return out


def _make_source_ir() -> ChronoTriggerIr:
    return ChronoTriggerIr(
        meta={
            "game": "chrono-trigger",
            "source": {"format": "snes-raw", "slot": 0, "region": None},
            "parser_version": "v1",
            "checksum_valid": True,
            "warnings": [],
        },
        canonical={
            "names": {
                "characters": {
                    "Crono": "NOVA",
                    "Marle": "MIRA",
                    "Lucca": "LUNA",
                    "Robo": "BOLT",
                    "Frog": "GLEN",
                    "Ayla": "AYLA",
                    "Magus": "JANUS",
                },
                "epoch": "Wings",
            },
            "resources": {
                "gold": 987654,
                "save_count": 44,
                "silver_points": None,
                "cat_food": None,
            },
            "party": {"active": ["Crono", "Marle", "Lucca"]},
            "characters": {
                "Crono": {},
                "Marle": {},
                "Lucca": {},
                "Robo": {},
                "Frog": {},
                "Ayla": {},
                "Magus": {},
            },
            "inventory": {
                "native_items": [],
                "canonical_items": [],
                "mapping_ready": False,
            },
            "progress": {
                "timer": None,
                "world": None,
                "position": None,
                "story_state": None,
            },
        },
        native={
            "source": {
                "format_specific": {},
                "offsets": {},
                "raw_checksum": {"expected": 0, "actual": 0},
            },
            "target_templates": {},
        },
        confidence={
            "canonical.names": "confirmed",
            "canonical.party.active": "provisional",
        },
        opaque={"notes": [], "unknown_regions": []},
    )


def _changed_offsets(before: bytes, after: bytes) -> set[int]:
    return {index for index, (lhs, rhs) in enumerate(zip(before, after, strict=True)) if lhs != rhs}


def test_ds_slot_writer_patches_one_slot_and_preserves_everything_else() -> None:
    raw = _make_raw_file()
    source = _make_source_ir()
    plan = build_profiled_plan(
        source=source,
        source_slot=0,
        target=None,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_SAFE_V1,
        policy=compatible_policy(),
    )

    out = DsSlotWriter().apply_plan(raw, plan)
    reparsed = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(out), 1)
    changed_offsets = _changed_offsets(raw, out)
    target_base = ds_abs(1, 0)
    allowed_offsets: set[int] = {
        target_base + absolute
        for write in plan.writes
        for absolute in range(write.offset, write.offset + write.length)
    }
    allowed_offsets.update(
        target_base + absolute
        for absolute in range(CHECKSUM_OFFSET, CHECKSUM_OFFSET + CHECKSUM_SIZE)
    )

    assert reparsed.canonical["names"]["characters"]["Crono"] == "NOVA"
    assert reparsed.canonical["names"]["characters"]["Marle"] == "MIRA"
    assert reparsed.canonical["names"]["epoch"] == "Wings"
    assert reparsed.canonical["resources"]["gold"] == 987654
    assert reparsed.canonical["resources"]["save_count"] == 44
    assert out[ds_abs(0, 0) : ds_abs(0, 0) + SLOT_SIZE] == raw[
        ds_abs(0, 0) : ds_abs(0, 0) + SLOT_SIZE
    ]
    assert out[ds_abs(2, 0) : ds_abs(2, 0) + SLOT_SIZE] == raw[
        ds_abs(2, 0) : ds_abs(2, 0) + SLOT_SIZE
    ]
    assert out[: ds_abs(0, 0)] == raw[: ds_abs(0, 0)]
    assert out[MIN_FILE_SIZE:] == raw[MIN_FILE_SIZE:]
    assert changed_offsets <= allowed_offsets
    assert out[ds_abs(1, NAME_OFFSET + 10) : ds_abs(1, NAME_OFFSET + 16)] == b"\xAA" * 6
    assert out[
        ds_abs(1, NAME_OFFSET + NAME_STRIDE + 10) : ds_abs(1, NAME_OFFSET + NAME_STRIDE + 16)
    ] == (b"\xBB" * 6)
    assert out[ds_abs(1, EPOCH_NAME_OFFSET + 10) : ds_abs(1, EPOCH_NAME_OFFSET + 16)] == b"\xCC" * 6
    assert out[ds_abs(0, CHECKSUM_OFFSET) : ds_abs(0, CHECKSUM_OFFSET + CHECKSUM_SIZE)] == raw[
        ds_abs(0, CHECKSUM_OFFSET) : ds_abs(0, CHECKSUM_OFFSET + CHECKSUM_SIZE)
    ]
    assert out[ds_abs(2, CHECKSUM_OFFSET) : ds_abs(2, CHECKSUM_OFFSET + CHECKSUM_SIZE)] == raw[
        ds_abs(2, CHECKSUM_OFFSET) : ds_abs(2, CHECKSUM_OFFSET + CHECKSUM_SIZE)
    ]


def test_ds_slot_writer_is_noop_for_plan_without_writes() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=1,
        )
    )

    out = DsSlotWriter().apply_plan(raw, plan)

    assert out == raw


def test_ds_slot_writer_rejects_unresolved_plan() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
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
                options=({"id": "preserve"},),
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "unresolved" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_wrong_target_format() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="snes-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=1,
        )
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "target format" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_missing_target_slot() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=None,
        )
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "target_slot" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_out_of_range_target_slot() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=99,
        )
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "out of range" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_error_level_plan_issues() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        issues=(
            PlanIssue(
                field_group="names",
                classification="blocked",
                severity="error",
                message="fatal",
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "error-level issues" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_checksum_invalid_target_slot_template() -> None:
    raw = bytearray(_make_raw_file())
    raw[ds_abs(1, MONEY_OFFSET)] ^= 0x01
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=1,
        )
    )

    try:
        DsSlotWriter().apply_plan(bytes(raw), plan)
    except DsSlotWriterError as exc:
        assert "checksum" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_checksum_invalid_non_target_slot_template() -> None:
    raw = bytearray(_make_raw_file())
    raw[ds_abs(0, MONEY_OFFSET)] ^= 0x01
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=1,
        )
    )

    try:
        DsSlotWriter().apply_plan(bytes(raw), plan)
    except DsSlotWriterError as exc:
        assert "checksum-valid" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_checksum_writes_in_plan() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="native.source.raw_checksum",
                offset=CHECKSUM_OFFSET,
                length=4,
                encoding="u32le",
                planner="checksum",
                value_preview=123,
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "checksum" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_unsupported_write_space() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="file",
                field="canonical.resources.gold",
                offset=MONEY_OFFSET,
                length=4,
                encoding="u32le",
                planner="resources",
                value_preview=123,
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "write space" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_overlapping_writes() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.names.epoch",
                offset=EPOCH_NAME_OFFSET,
                length=10,
                encoding="shift_jis",
                planner="names",
                value_preview="Epoch",
            ),
            PatchWrite(
                space="slot",
                field="canonical.names.epoch.partial",
                offset=EPOCH_NAME_OFFSET + 5,
                length=4,
                encoding="shift_jis",
                planner="names",
                value_preview="Wing",
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "overlapping" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_out_of_bounds_write() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.names.epoch",
                offset=SLOT_SIZE - 2,
                length=4,
                encoding="shift_jis",
                planner="names",
                value_preview="AB",
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "out of bounds" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_unsupported_encoding() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.resources.gold",
                offset=MONEY_OFFSET,
                length=4,
                encoding="u16le",
                planner="resources",
                value_preview=123,
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "encoding" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_overlong_shift_jis_text() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.names.epoch",
                offset=EPOCH_NAME_OFFSET,
                length=4,
                encoding="shift_jis",
                planner="names",
                value_preview="TOO-LONG",
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "exceeds field length" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_non_string_shift_jis_value() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.names.epoch",
                offset=EPOCH_NAME_OFFSET,
                length=10,
                encoding="shift_jis",
                planner="names",
                value_preview=123,
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "requires string" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_non_integer_u32_value() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.resources.gold",
                offset=MONEY_OFFSET,
                length=4,
                encoding="u32le",
                planner="resources",
                value_preview="123",
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "requires integer" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_boolean_u32_value() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.resources.gold",
                offset=MONEY_OFFSET,
                length=4,
                encoding="u32le",
                planner="resources",
                value_preview=True,
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "requires integer" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_out_of_range_u32_value() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.resources.gold",
                offset=MONEY_OFFSET,
                length=4,
                encoding="u32le",
                planner="resources",
                value_preview=-1,
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "out of range" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_wrong_u32_length() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.resources.gold",
                offset=MONEY_OFFSET,
                length=2,
                encoding="u32le",
                planner="resources",
                value_preview=1,
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "length 4" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_invalid_template_header() -> None:
    raw = bytearray(_make_raw_file())
    raw[FILE_HEADER_MARKER_OFFSET] = 0
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=CHRONO_TRIGGER_DS_SAFE_V1.profile_id,
            source_slot=0,
            target_slot=1,
        )
    )

    try:
        DsSlotWriter().apply_plan(bytes(raw), plan)
    except DsSlotWriterError as exc:
        assert "invalid DS target template" in str(exc)
    else:
        raise AssertionError("expected header validation failure")
