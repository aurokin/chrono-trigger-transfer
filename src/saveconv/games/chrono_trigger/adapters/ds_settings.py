"""Native file-level settings record, separate from the three adventure slots."""

from saveconv.games.chrono_trigger.adapters.ds import (
    SETTINGS_RECORD_OFFSET,
    SETTINGS_RECORD_SIZE,
    DsAdapterError,
    validate_file_size,
)

TITLE_GATE_OFFSET = SETTINGS_RECORD_OFFSET + 0x31
SETTINGS_MARKER = "クロノトリガー秘密のセーブデータ".encode("shift_jis")


def validate_settings_record(raw: bytes) -> None:
    """Require the native settings type, length and u16 version before owning a byte.

    The old checksum is deliberately not required for a destination: recomputing it
    after the declared write also handles a locked copy of a native finished record.
    """

    validate_file_size(raw)
    record = raw[SETTINGS_RECORD_OFFSET : SETTINGS_RECORD_OFFSET + SETTINGS_RECORD_SIZE]
    if record[4:0x24] != SETTINGS_MARKER:
        raise DsAdapterError("DS settings record has an invalid native type marker")
    if int.from_bytes(record[0x24:0x28], "little") != SETTINGS_RECORD_SIZE:
        raise DsAdapterError("DS settings record length must be 0x7D8 for --unlock-new-game-plus")
    if int.from_bytes(record[0x28:0x2A], "little") != 0x000B:
        raise DsAdapterError("DS settings record version must be 0x000B for --unlock-new-game-plus")


def settings_checksum(raw: bytes) -> int:
    """Sum the native settings payload, excluding its four-byte checksum."""

    return sum(raw[SETTINGS_RECORD_OFFSET + 4 : SETTINGS_RECORD_OFFSET + SETTINGS_RECORD_SIZE])


def title_unlocked(raw: bytes) -> bool:
    """Only a structurally valid, checksum-valid settings record proves a clear."""

    try:
        validate_settings_record(raw)
    except DsAdapterError:
        return False
    stored = int.from_bytes(raw[SETTINGS_RECORD_OFFSET : SETTINGS_RECORD_OFFSET + 4], "little")
    return stored == settings_checksum(raw) and raw[TITLE_GATE_OFFSET] != 0


def write_settings_checksum(raw: bytes) -> bytes:
    """Refresh only the file-level settings checksum after a declared settings write."""

    out = bytearray(raw)
    out[SETTINGS_RECORD_OFFSET : SETTINGS_RECORD_OFFSET + 4] = settings_checksum(raw).to_bytes(
        4, "little"
    )
    return bytes(out)
