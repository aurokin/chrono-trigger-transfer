from __future__ import annotations

from struct import pack

import pytest

from saveconv.games.chrono_trigger.adapters.ds_dsv import (
    DSV_COOKIE,
    DSV_VERSION_NUMBER,
    DsDsvAdapter,
    DsDsvAdapterError,
    build_dsv_footer_bytes,
    classify_dsv_candidate,
    is_dsv_file,
    unwrap_dsv,
    wrap_dsv,
)


def _make_dsv_fixture(
    raw_save_bytes: bytes,
    *,
    actually_written_size: int | None = None,
    padded_size: int | None = None,
    save_type: int = 7,
    address_size: int = 2,
    save_size: int = 65536,
    version_number: int = DSV_VERSION_NUMBER,
    extra_bytes: bytes = b"\xAA\xBB\xCC\xDD",
) -> bytes:
    raw_length = len(raw_save_bytes)
    effective_padded_size = raw_length if padded_size is None else padded_size
    effective_actually_written_size = (
        raw_length if actually_written_size is None else actually_written_size
    )
    return (
        raw_save_bytes
        + extra_bytes
        + build_dsv_footer_bytes(
            actually_written_size=effective_actually_written_size,
            padded_size=effective_padded_size,
            save_type=save_type,
            address_size=address_size,
            save_size=save_size,
            version_number=version_number,
        )
    )


def test_is_dsv_file_detects_cookie_at_end() -> None:
    raw = b"\x01\x02\x03\x04"
    wrapped = _make_dsv_fixture(raw, extra_bytes=b"")

    assert is_dsv_file(wrapped) is True
    assert is_dsv_file(wrapped[:-1]) is False
    assert is_dsv_file(raw + DSV_COOKIE) is False


def test_classify_dsv_candidate_distinguishes_wrapper_states() -> None:
    raw = bytes(range(32))
    valid = _make_dsv_fixture(raw)
    malformed = bytearray(valid)
    malformed[-36:-32] = (0xFFFFFFFF).to_bytes(4, "little")
    false_positive = raw + (b"\xAA" * 24) + DSV_COOKIE

    assert classify_dsv_candidate(valid) == "valid_dsv"
    assert classify_dsv_candidate(bytes(malformed)) == "ambiguous_dsv_candidate"
    assert classify_dsv_candidate(false_positive) == "raw_false_positive"
    assert classify_dsv_candidate(raw) == "not_dsv"


def test_classify_dsv_candidate_treats_zero_padded_size_as_ambiguous_wrapper() -> None:
    raw = bytes(range(32))
    malformed = bytearray(_make_dsv_fixture(raw))
    malformed[-36:-32] = (0).to_bytes(4, "little")

    assert classify_dsv_candidate(bytes(malformed)) == "ambiguous_dsv_candidate"


def test_unwrap_dsv_returns_raw_prefix() -> None:
    raw = bytes(range(16))
    wrapped = _make_dsv_fixture(raw, extra_bytes=b"\x00\x01\x02")

    assert unwrap_dsv(wrapped) == raw


def test_parse_dsv_preserves_extra_wrapper_bytes_and_footer_fields() -> None:
    raw = bytes(range(32))
    wrapped = _make_dsv_fixture(
        raw,
        actually_written_size=24,
        padded_size=len(raw),
        save_type=9,
        address_size=3,
        save_size=8192,
        version_number=0,
        extra_bytes=b"\xDE\xAD\xBE\xEF",
    )

    parsed = DsDsvAdapter().parse(wrapped)

    assert parsed.raw_bytes == raw
    assert parsed.footer.actually_written_size == 24
    assert parsed.footer.padded_size == len(raw)
    assert parsed.footer.save_type == 9
    assert parsed.footer.address_size == 3
    assert parsed.footer.save_size == 8192
    assert parsed.footer.version_number == 0
    assert parsed.footer.extra_bytes == b"\xDE\xAD\xBE\xEF"


def test_parse_dsv_rejects_invalid_padded_size() -> None:
    raw = bytes(range(16))
    footer = pack("<6I16s", 16, 999, 0, 0, 0, 0, DSV_COOKIE)
    wrapped = raw + footer

    with pytest.raises(DsDsvAdapterError, match="invalid DSV padded_size"):
        DsDsvAdapter().parse(wrapped)


def test_parse_dsv_rejects_missing_cookie() -> None:
    with pytest.raises(DsDsvAdapterError, match=r"not a DeSmuME \.dsv file"):
        DsDsvAdapter().parse(b"\x00" * 64)


def test_wrap_dsv_without_previous_builds_parseable_wrapper() -> None:
    raw = bytes(range(20))

    wrapped = wrap_dsv(raw)
    parsed = DsDsvAdapter().parse(wrapped)

    assert parsed.raw_bytes == raw
    assert parsed.footer.padded_size == len(raw)
    assert parsed.footer.actually_written_size == len(raw)
    assert parsed.footer.extra_bytes == b""


def test_adapter_unwrap_and_wrap_delegate_to_module_helpers() -> None:
    adapter = DsDsvAdapter()
    raw = bytes(range(12))
    wrapped = _make_dsv_fixture(raw, extra_bytes=b"\xAA")
    previous = adapter.parse(wrapped)

    assert adapter.unwrap(wrapped) == raw
    reparsed = adapter.parse(adapter.wrap(raw, previous=previous))
    assert reparsed.raw_bytes == raw
    assert reparsed.footer.extra_bytes == b"\xAA"


def test_wrap_dsv_with_previous_preserves_extra_bytes_and_metadata() -> None:
    original_raw = bytes(range(24))
    previous_wrapped = _make_dsv_fixture(
        original_raw,
        actually_written_size=12,
        save_type=5,
        address_size=4,
        save_size=131072,
        version_number=0,
        extra_bytes=b"\x11\x22\x33",
    )
    previous = DsDsvAdapter().parse(previous_wrapped)
    new_raw = b"\x99" * len(original_raw)

    wrapped = wrap_dsv(new_raw, previous=previous)
    reparsed = DsDsvAdapter().parse(wrapped)

    assert reparsed.raw_bytes == new_raw
    assert reparsed.footer.extra_bytes == b"\x11\x22\x33"
    assert reparsed.footer.save_type == 5
    assert reparsed.footer.address_size == 4
    assert reparsed.footer.save_size == 131072
    assert reparsed.footer.version_number == 0
    assert reparsed.footer.padded_size == len(new_raw)
    assert reparsed.footer.actually_written_size == len(new_raw)
    assert wrapped.startswith(new_raw)


def test_wrap_dsv_ends_with_cookie() -> None:
    assert wrap_dsv(b"\x00" * 8).endswith(DSV_COOKIE)
