"""Safe SNES target-slot writer for minimal DS-to-SNES conversion plans."""

from __future__ import annotations

from itertools import pairwise

from saveconv.core.errors import SaveconvError
from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite, error_summary
from saveconv.games.chrono_trigger.adapters.snes import (
    NAME_ENTRY_SIZE,
    SLOT_SIZE,
    TIME_SIZE,
    decode_snes_name,
    encode_snes_name,
    encode_timer_seconds,
    extract_slots,
    is_empty_slot,
    validate_file_size,
    validate_slot_index,
    validate_snes_checksums,
    write_snes_slot_checksum,
)
from saveconv.games.chrono_trigger.writers.file_writes import validate_file_write


class SnesSlotWriterError(SaveconvError):
    """Raised when an SNES target-slot patch plan is invalid or unsafe to apply."""


class SnesSlotWriter:
    """Apply explicit plan writes to exactly one SNES target slot."""

    format_id = "snes-raw"

    def validate_template(self, raw_bytes: bytes, *, target_slot: int) -> None:
        """Reject malformed or unsafe SNES templates before any patch is attempted."""

        try:
            validate_file_size(raw_bytes)
            validate_slot_index(target_slot)
        except SaveconvError as exc:
            raise SnesSlotWriterError("invalid SNES target template") from exc
        # Only the target slot must hold a valid save; unused or invalid slots stay
        # byte-identical, as the DS writer leaves them.
        if is_empty_slot(extract_slots(raw_bytes)[target_slot].data):
            raise SnesSlotWriterError(
                f"selected SNES destination slot {target_slot + 1} is empty/unused; "
                "choose a populated slot, or create a save in that slot in the game first"
            )
        checksum_status = validate_snes_checksums(raw_bytes)
        if checksum_status.expected[target_slot] != checksum_status.actual[target_slot]:
            raise SnesSlotWriterError("SNES target slot must be checksum-valid")

    def apply_plan(self, raw_bytes: bytes, plan: ConversionPlan) -> bytes:
        """Patch one SNES slot using only explicit plan writes, then refresh its checksum."""

        self._validate_plan(plan)
        target_slot = plan.meta.target_slot
        assert target_slot is not None
        self.validate_template(raw_bytes, target_slot=target_slot)

        out = bytearray(raw_bytes)
        slot_base = target_slot * SLOT_SIZE
        for write in plan.writes:
            start = (slot_base if write.space == "slot" else 0) + write.offset
            if write.space == "file" and raw_bytes[start] != 0:
                continue
            current = bytes(out[start : start + write.length])
            # A name field that already reads as the planned text keeps its bytes: SNES has
            # two blanks (0xEF and 0xFF) that read the same, and re-encoding would rewrite a
            # returning save's original spelling.
            if (
                write.encoding in {"snes_text", "snes_jp_text"}
                and decode_snes_name(
                    current, version=("japan" if write.encoding == "snes_jp_text" else "usa")
                )
                == write.value_preview
            ):
                continue
            out[start : start + write.length] = self._encode_write(write)
        return write_snes_slot_checksum(bytes(out), target_slot)

    def _validate_plan(self, plan: ConversionPlan) -> None:
        if plan.meta.target_format != self.format_id:
            raise SnesSlotWriterError(
                f"SNES slot writer requires target format {self.format_id!r}, "
                f"got {plan.meta.target_format!r}"
            )
        if plan.meta.target_slot is None:
            raise SnesSlotWriterError("SNES slot writer requires plan.meta.target_slot")
        if plan.decision_requests:
            raise SnesSlotWriterError("cannot apply unresolved conversion plan")
        errors = error_summary(plan)
        if errors is not None:
            message = f"cannot apply conversion plan with error-level issues: {errors}"
            raise SnesSlotWriterError(message)
        for write in plan.writes:
            if write.space == "file":
                try:
                    validate_file_write(write, plan)
                except ValueError as exc:
                    raise SnesSlotWriterError(str(exc)) from exc
            else:
                self._validate_write(write)
        self._validate_non_overlapping_writes(plan.writes)

    def _validate_write(self, write: PatchWrite) -> None:
        if write.space != "slot":
            raise SnesSlotWriterError(
                f"unsupported write space for SNES slot writer: {write.space!r}"
            )
        if write.offset < 0 or write.length <= 0 or write.offset + write.length > SLOT_SIZE:
            raise SnesSlotWriterError(
                "SNES slot write is out of bounds: "
                f"offset=0x{write.offset:X}, length=0x{write.length:X}"
            )
        if write.encoding not in {
            "snes_text",
            "snes_jp_text",
            "u8",
            "u16le",
            "u24le",
            "snes_timer",
        }:
            raise SnesSlotWriterError(f"unsupported SNES slot write encoding: {write.encoding!r}")

    def _encode_write(self, write: PatchWrite) -> bytes:
        if write.encoding in {"snes_text", "snes_jp_text"}:
            return self._encode_snes_text_write(write)
        if write.encoding == "u8":
            return self._encode_u8_write(write)
        if write.encoding == "u16le":
            return self._encode_u16le_write(write)
        if write.encoding == "u24le":
            return self._encode_u24le_write(write)
        return self._encode_snes_timer_write(write)

    def _encode_snes_text_write(self, write: PatchWrite) -> bytes:
        value = write.value_preview
        if not isinstance(value, str):
            raise SnesSlotWriterError(
                f"SNES snes_text write requires string value for {write.field!r}"
            )
        if write.length != NAME_ENTRY_SIZE:
            raise SnesSlotWriterError(
                f"SNES snes_text write must have length {NAME_ENTRY_SIZE} for "
                f"{write.field!r}, got {write.length}"
            )
        try:
            return encode_snes_name(
                value,
                length=write.length,
                version=("japan" if write.encoding == "snes_jp_text" else "usa"),
            )
        except SaveconvError as exc:
            raise SnesSlotWriterError(str(exc)) from exc

    def _encode_u8_write(self, write: PatchWrite) -> bytes:
        value = write.value_preview
        if type(value) is not int:
            raise SnesSlotWriterError(f"SNES u8 write requires integer value for {write.field!r}")
        if not 0 <= value <= 0xFF:
            raise SnesSlotWriterError(f"SNES u8 write is out of range for {write.field!r}: {value}")
        if write.length != 1:
            raise SnesSlotWriterError(
                f"SNES u8 write must have length 1 for {write.field!r}, got {write.length}"
            )
        return bytes((value,))

    def _encode_u16le_write(self, write: PatchWrite) -> bytes:
        value = write.value_preview
        if type(value) is not int:
            raise SnesSlotWriterError(
                f"SNES u16le write requires integer value for {write.field!r}"
            )
        if not 0 <= value <= 0xFFFF:
            raise SnesSlotWriterError(
                f"SNES u16le write is out of range for {write.field!r}: {value}"
            )
        if write.length != 2:
            raise SnesSlotWriterError(
                f"SNES u16le write must have length 2 for {write.field!r}, got {write.length}"
            )
        return value.to_bytes(2, "little")

    def _encode_u24le_write(self, write: PatchWrite) -> bytes:
        value = write.value_preview
        if type(value) is not int:
            raise SnesSlotWriterError(
                f"SNES u24le write requires integer value for {write.field!r}"
            )
        if not 0 <= value <= 0xFFFFFF:
            raise SnesSlotWriterError(
                f"SNES u24le write is out of range for {write.field!r}: {value}"
            )
        if write.length != 3:
            raise SnesSlotWriterError(
                f"SNES u24le write must have length 3 for {write.field!r}, got {write.length}"
            )
        return value.to_bytes(3, "little")

    def _encode_snes_timer_write(self, write: PatchWrite) -> bytes:
        value = write.value_preview
        if type(value) is not int:
            raise SnesSlotWriterError(
                f"SNES snes_timer write requires integer value for {write.field!r}"
            )
        if write.length != TIME_SIZE:
            raise SnesSlotWriterError(
                f"SNES snes_timer write must have length {TIME_SIZE} for "
                f"{write.field!r}, got {write.length}"
            )
        try:
            return encode_timer_seconds(value)
        except SaveconvError as exc:
            raise SnesSlotWriterError(str(exc)) from exc

    def _validate_non_overlapping_writes(self, writes: tuple[PatchWrite, ...]) -> None:
        ordered = sorted(
            writes, key=lambda item: (item.space, item.offset, item.length, item.field)
        )
        for previous, current in pairwise(ordered):
            if previous.space == current.space and _overlaps_range(
                previous.offset, previous.length, current.offset, current.length
            ):
                raise SnesSlotWriterError(
                    "conversion plan contains overlapping slot writes: "
                    f"{previous.field!r} overlaps {current.field!r}"
                )


def _overlaps_range(offset: int, length: int, other_start: int, other_length: int) -> bool:
    end = offset + length
    other_end = other_start + other_length
    return offset < other_end and other_start < end
