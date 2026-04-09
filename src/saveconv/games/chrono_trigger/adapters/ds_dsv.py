"""DeSmuME `.dsv` wrapper adapter for Chrono Trigger DS raw saves."""

from __future__ import annotations

from dataclasses import dataclass
from struct import pack, unpack_from
from typing import Final, Literal

from saveconv.core.errors import SaveconvError

DSV_COOKIE: Final[bytes] = b"|-DESMUME SAVE-|"
DSV_FOOTER_FIELD_COUNT: Final[int] = 6
DSV_FOOTER_SIZE: Final[int] = DSV_FOOTER_FIELD_COUNT * 4 + len(DSV_COOKIE)
DSV_VERSION_NUMBER: Final[int] = 0

DsDsvCandidateKind = Literal[
    "not_dsv",
    "valid_dsv",
    "raw_false_positive",
    "ambiguous_dsv_candidate",
]


class DsDsvAdapterError(SaveconvError):
    """Raised when `.dsv` wrapper parsing or rewrapping fails."""


@dataclass(frozen=True, slots=True)
class DsDsvFooter:
    """Parsed DeSmuME footer fields plus preserved wrapper-specific bytes."""

    actually_written_size: int
    padded_size: int
    save_type: int
    address_size: int
    save_size: int
    version_number: int
    extra_bytes: bytes


@dataclass(frozen=True, slots=True)
class DsDsvFile:
    """Parsed `.dsv` wrapper plus normalized raw save bytes."""

    wrapped_bytes: bytes
    raw_bytes: bytes
    footer: DsDsvFooter


def is_dsv_file(raw_bytes: bytes) -> bool:
    """Return whether ``raw_bytes`` ends with the DeSmuME footer cookie."""

    return len(raw_bytes) >= DSV_FOOTER_SIZE and raw_bytes.endswith(DSV_COOKIE)


def fallback_actually_written_size(raw_save_bytes: bytes) -> int:
    """Return the conservative fallback for `actually_written_size`."""

    return len(raw_save_bytes)


def parse_dsv_footer(raw_bytes: bytes) -> DsDsvFooter:
    """Parse the footer and preserved wrapper bytes from a `.dsv` file."""

    if not is_dsv_file(raw_bytes):
        raise DsDsvAdapterError("not a DeSmuME .dsv file")
    footer_offset = len(raw_bytes) - DSV_FOOTER_SIZE
    fields = unpack_from("<6I", raw_bytes, footer_offset)
    actually_written_size, padded_size, save_type, address_size, save_size, version_number = (
        fields
    )
    if padded_size <= 0 or padded_size > footer_offset:
        raise DsDsvAdapterError("invalid DSV padded_size")
    extra_bytes = raw_bytes[padded_size:footer_offset]
    return DsDsvFooter(
        actually_written_size=actually_written_size,
        padded_size=padded_size,
        save_type=save_type,
        address_size=address_size,
        save_size=save_size,
        version_number=version_number,
        extra_bytes=extra_bytes,
    )


def _footer_fields(raw_bytes: bytes) -> tuple[int, int, int, int, int, int]:
    """Return the raw footer fields from one cookie-terminated candidate."""

    footer_offset = len(raw_bytes) - DSV_FOOTER_SIZE
    return unpack_from("<6I", raw_bytes, footer_offset)


def _looks_like_real_dsv_candidate(raw_bytes: bytes) -> bool:
    """Return whether footer fields look like a plausible `.dsv` wrapper."""

    footer_offset = len(raw_bytes) - DSV_FOOTER_SIZE
    (
        actually_written_size,
        padded_size,
        save_type,
        address_size,
        save_size,
        version_number,
    ) = _footer_fields(raw_bytes)
    return (
        version_number == DSV_VERSION_NUMBER
        and address_size in {0, 1, 2, 4}
        and save_type <= 0xFF
        and 0 <= save_size <= max(footer_offset, 1 << 20)
        and 0 < actually_written_size <= footer_offset
        and padded_size >= 0
    )


def classify_dsv_candidate(raw_bytes: bytes) -> DsDsvCandidateKind:
    """Classify one cookie-terminated buffer as valid, ambiguous, or raw."""

    if not is_dsv_file(raw_bytes):
        return "not_dsv"
    try:
        parse_dsv_footer(raw_bytes)
    except DsDsvAdapterError:
        return (
            "ambiguous_dsv_candidate"
            if _looks_like_real_dsv_candidate(raw_bytes)
            else "raw_false_positive"
        )
    return "valid_dsv"


def unwrap_dsv(raw_bytes: bytes) -> bytes:
    """Return the normalized raw save payload from a `.dsv` wrapper."""

    footer = parse_dsv_footer(raw_bytes)
    return raw_bytes[: footer.padded_size]


def build_dsv_footer_bytes(
    *,
    actually_written_size: int,
    padded_size: int,
    save_type: int,
    address_size: int,
    save_size: int,
    version_number: int,
) -> bytes:
    """Return serialized footer bytes for one `.dsv` file."""

    return pack(
        "<6I16s",
        actually_written_size,
        padded_size,
        save_type,
        address_size,
        save_size,
        version_number,
        DSV_COOKIE,
    )


def wrap_dsv(raw_save_bytes: bytes, *, previous: DsDsvFile | None = None) -> bytes:
    """Return `.dsv` bytes for ``raw_save_bytes``.

    When a previous wrapper is available, preserve its wrapper-specific bytes and
    metadata fields that are not derived from the current raw payload size.
    """

    if previous is None:
        footer = DsDsvFooter(
            actually_written_size=fallback_actually_written_size(raw_save_bytes),
            padded_size=len(raw_save_bytes),
            save_type=0,
            address_size=0,
            save_size=0,
            version_number=DSV_VERSION_NUMBER,
            extra_bytes=b"",
        )
    else:
        footer = DsDsvFooter(
            actually_written_size=fallback_actually_written_size(raw_save_bytes),
            padded_size=len(raw_save_bytes),
            save_type=previous.footer.save_type,
            address_size=previous.footer.address_size,
            save_size=previous.footer.save_size,
            version_number=previous.footer.version_number,
            extra_bytes=previous.footer.extra_bytes,
        )
    return (
        raw_save_bytes
        + footer.extra_bytes
        + build_dsv_footer_bytes(
            actually_written_size=footer.actually_written_size,
            padded_size=footer.padded_size,
            save_type=footer.save_type,
            address_size=footer.address_size,
            save_size=footer.save_size,
            version_number=footer.version_number,
        )
    )


class DsDsvAdapter:
    """Parser/rewrapper for DeSmuME `.dsv` files."""

    format_id = "ds-dsv"

    def parse(self, raw_bytes: bytes) -> DsDsvFile:
        """Parse one `.dsv` file into raw payload plus preserved wrapper metadata."""

        footer = parse_dsv_footer(raw_bytes)
        return DsDsvFile(
            wrapped_bytes=raw_bytes,
            raw_bytes=raw_bytes[: footer.padded_size],
            footer=footer,
        )

    def unwrap(self, raw_bytes: bytes) -> bytes:
        """Return the normalized raw payload from ``raw_bytes``."""

        return unwrap_dsv(raw_bytes)

    def wrap(self, raw_save_bytes: bytes, *, previous: DsDsvFile | None = None) -> bytes:
        """Return a `.dsv` wrapper for ``raw_save_bytes``."""

        return wrap_dsv(raw_save_bytes, previous=previous)
