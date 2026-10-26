"""Safe DS target-slot writer for Chrono Trigger conversion plans."""

from __future__ import annotations

from itertools import pairwise

from saveconv.core.errors import SaveconvError
from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite, error_summary
from saveconv.games.chrono_trigger.adapters.ds import (
    CHECKSUM_OFFSET,
    CHECKSUM_SIZE,
    SLOT_SIZE,
    ds_abs,
    extract_slots,
    validate_ds_checksums,
    validate_file_size,
    validate_header_marker,
    validate_slot_index,
    validate_slot_record,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.adapters.ds_settings import (
    TITLE_GATE_OFFSET,
    validate_settings_record,
    write_settings_checksum,
)
from saveconv.games.chrono_trigger.ds_names import decode_name, encode_name
from saveconv.games.chrono_trigger.writers.file_writes import validate_file_write


class DsSlotWriterError(SaveconvError):
    """Raised when a DS target-slot patch plan is invalid or unsafe to apply."""


class DsSlotWriter:
    """Apply explicit plan writes to exactly one DS target slot."""

    format_id = "ds-raw"

    def validate_template(self, raw_bytes: bytes, *, target_slot: int) -> None:
        """Reject malformed or unsafe DS templates before any patch is attempted."""

        try:
            validate_file_size(raw_bytes)
            validate_header_marker(raw_bytes)
        except SaveconvError as exc:
            raise DsSlotWriterError(f"invalid DS target template: {exc}") from exc
        try:
            validate_slot_index(target_slot)
        except SaveconvError as exc:
            raise DsSlotWriterError("DS slot writer target_slot is out of range") from exc
        validate_slot_record(
            extract_slots(raw_bytes)[target_slot].data, role="destination", slot_index=target_slot
        )
        checksum_status = validate_ds_checksums(raw_bytes)
        if checksum_status.expected[target_slot] != checksum_status.actual[target_slot]:
            raise DsSlotWriterError("selected DS target slot must be checksum-valid")

    def apply_plan(self, raw_bytes: bytes, plan: ConversionPlan) -> bytes:
        """Patch one DS slot using only explicit plan writes, then refresh its checksum."""

        self._validate_plan(plan)
        target_slot = plan.meta.target_slot
        assert target_slot is not None
        self.validate_template(raw_bytes, target_slot=target_slot)

        has_file_writes = any(write.space == "file" for write in plan.writes)
        if has_file_writes:
            validate_settings_record(raw_bytes)
        retained = {feature.field for feature in plan.preserved_target_features}
        out = bytearray(raw_bytes)
        slot_base = ds_abs(target_slot, 0)
        for write in plan.writes:
            encoded = self._encode_write(write)
            start = (slot_base if write.space == "slot" else 0) + write.offset
            if write.space == "file" and raw_bytes[start] != 0:
                continue
            # A retained-name write enables sidecar restoration. Until its value changes,
            # preserve the native bytes, including padding; ordinary name writes still
            # enforce the DS blank-name safety encoding.
            if (write.encoding == "ds_name" and write.field in retained
                    and decode_name(bytes(out[start:start + write.length])) == write.value_preview):
                continue
            out[start : start + write.length] = encoded
        result = write_ds_slot_checksum(bytes(out), target_slot)
        return (
            write_settings_checksum(result)
            if result[TITLE_GATE_OFFSET] != raw_bytes[TITLE_GATE_OFFSET]
            else result
        )

    def _validate_plan(self, plan: ConversionPlan) -> None:
        if plan.meta.target_format != self.format_id:
            raise DsSlotWriterError(
                f"DS slot writer requires target format {self.format_id!r}, "
                f"got {plan.meta.target_format!r}"
            )
        if plan.meta.target_slot is None:
            raise DsSlotWriterError("DS slot writer requires plan.meta.target_slot")
        if plan.decision_requests:
            raise DsSlotWriterError("cannot apply unresolved conversion plan")
        errors = error_summary(plan)
        if errors is not None:
            message = f"cannot apply conversion plan with error-level issues: {errors}"
            raise DsSlotWriterError(message)
        for write in plan.writes:
            if write.space == "file":
                try:
                    validate_file_write(write, plan)
                except ValueError as exc:
                    raise DsSlotWriterError(str(exc)) from exc
            else:
                self._validate_write(write)
        self._validate_non_overlapping_writes(plan.writes)

    def _validate_write(self, write: PatchWrite) -> None:
        if write.space != "slot":
            raise DsSlotWriterError(f"unsupported write space for DS slot writer: {write.space!r}")
        if write.offset < 0 or write.length <= 0 or write.offset + write.length > SLOT_SIZE:
            raise DsSlotWriterError(
                "DS slot write is out of bounds: "
                f"offset=0x{write.offset:X}, length=0x{write.length:X}"
            )
        if _overlaps_range(
            write.offset,
            write.length,
            CHECKSUM_OFFSET,
            CHECKSUM_SIZE,
        ):
            raise DsSlotWriterError(
                "conversion plans must not write the DS checksum field directly"
            )
        if write.encoding not in {"shift_jis", "ds_name", "u8", "u16le", "u32le"}:
            raise DsSlotWriterError(f"unsupported DS slot write encoding: {write.encoding!r}")

    def _encode_write(self, write: PatchWrite) -> bytes:
        if write.encoding in {"shift_jis", "ds_name"}:
            return self._encode_shift_jis_write(write)
        if write.encoding == "u8":
            return self._encode_u8_write(write)
        if write.encoding == "u16le":
            return self._encode_u16le_write(write)
        assert write.encoding == "u32le"
        return self._encode_u32le_write(write)

    def _encode_shift_jis_write(self, write: PatchWrite) -> bytes:
        value = write.value_preview
        if not isinstance(value, str):
            raise DsSlotWriterError(f"DS shift_jis write requires string value for {write.field!r}")
        # A zero-length name truncates dialogue at its expansion token. Keep
        # canonical empty names visually blank without writing an empty string.
        if write.encoding == "ds_name" and not value:
            value = "     "
        encoded = encode_name(value) if write.encoding == "ds_name" else value.encode("shift_jis")
        if len(encoded) > write.length:
            raise DsSlotWriterError(
                f"DS text write exceeds field length for {write.field!r}: "
                f"{len(encoded)} > {write.length}"
            )
        return encoded + b"\x00" * (write.length - len(encoded))

    def _encode_u8_write(self, write: PatchWrite) -> bytes:
        value = write.value_preview
        if type(value) is not int:
            raise DsSlotWriterError(f"DS u8 write requires integer value for {write.field!r}")
        if not 0 <= value <= 0xFF:
            raise DsSlotWriterError(f"DS u8 write is out of range for {write.field!r}: {value}")
        if write.length != 1:
            raise DsSlotWriterError(
                f"DS u8 write must have length 1 for {write.field!r}, got {write.length}"
            )
        return bytes((value,))

    def _encode_u16le_write(self, write: PatchWrite) -> bytes:
        value = write.value_preview
        if type(value) is not int:
            raise DsSlotWriterError(f"DS u16le write requires integer value for {write.field!r}")
        if not 0 <= value <= 0xFFFF:
            raise DsSlotWriterError(f"DS u16le write is out of range for {write.field!r}: {value}")
        if write.length != 2:
            raise DsSlotWriterError(
                f"DS u16le write must have length 2 for {write.field!r}, got {write.length}"
            )
        return value.to_bytes(2, "little")

    def _encode_u32le_write(self, write: PatchWrite) -> bytes:
        value = write.value_preview
        if type(value) is not int:
            raise DsSlotWriterError(f"DS u32le write requires integer value for {write.field!r}")
        if not 0 <= value <= 0xFFFFFFFF:
            raise DsSlotWriterError(f"DS u32le write is out of range for {write.field!r}: {value}")
        if write.length != 4:
            raise DsSlotWriterError(
                f"DS u32le write must have length 4 for {write.field!r}, got {write.length}"
            )
        return value.to_bytes(4, "little")

    def _validate_non_overlapping_writes(self, writes: tuple[PatchWrite, ...]) -> None:
        """Reject conflicting writes that touch the same slot-local byte range."""

        ordered = sorted(
            writes, key=lambda item: (item.space, item.offset, item.length, item.field)
        )
        for previous, current in pairwise(ordered):
            if previous.space == current.space and _overlaps_range(
                previous.offset, previous.length, current.offset, current.length
            ):
                raise DsSlotWriterError(
                    "conversion plan contains overlapping slot writes: "
                    f"{previous.field!r} overlaps {current.field!r}"
                )


def _overlaps_range(offset: int, length: int, other_start: int, other_length: int) -> bool:
    """Return whether two half-open byte ranges overlap."""

    end = offset + length
    other_end = other_start + other_length
    return offset < other_end and other_start < end
