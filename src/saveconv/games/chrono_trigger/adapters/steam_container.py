"""Experimental Steam outer container; no payload or converter write ownership.

Cipher tables are derived in memory from the owner's pinned executable. They
are never bundled or included in representations. Framing is a logical-length
footer with opaque alignment bytes, not an established integrity check.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

STEAM_BUILD_ID = "11890051"
EXECUTABLE_SHA256 = "8fe9d75e4cdc279645c5bc932fc163fd67147255fc0c673ac45bbf0a6d2e00d7"
# Executable offsets of the cipher material; the bytes themselves are never bundled.
_HEADER_MASK_OFFSET = 0x3992C4
_S_OFFSET = 0x39AB38
_P_OFFSET = 0x39BB38
_SEED_OFFSET = 0x3992E8
_MASK = 0xFFFFFFFF


def _round(tables: list[int], value: int) -> int:
    return (((tables[18 + (value >> 24)] + tables[274 + ((value >> 16) & 255)])
             ^ tables[530 + ((value >> 8) & 255)]) + tables[786 + (value & 255)]) & _MASK


def _block(tables: list[int], left: int, right: int, *, encrypt: bool) -> tuple[int, int]:
    indices = range(16) if encrypt else range(17, 1, -1)
    for index in indices:
        left ^= tables[index]
        left, right = (_round(tables, left) ^ right), left
    first, second = (17, 16) if encrypt else (0, 1)
    return right ^ tables[first], left ^ tables[second]


def _derive_tables(executable: bytes) -> list[int]:
    tables = [int.from_bytes(executable[i:i + 4], "little")
              for i in range(_P_OFFSET, _P_OFFSET + 72, 4)]
    tables.extend(int.from_bytes(executable[i:i + 4], "little")
                  for i in range(_S_OFFSET, _S_OFFSET + 4096, 4))
    seed = executable[_SEED_OFFSET:_SEED_OFFSET + 8]
    for index in range(18):
        offset = (index * 4) % 8
        tables[index] ^= int.from_bytes(seed[offset:offset + 4], "big")
    left = right = 0
    for index in range(0, len(tables), 2):
        left, right = _block(tables, left, right, encrypt=True)
        tables[index:index + 2] = (left, right)
    return tables


def _xor(left: bytes, right: bytes) -> bytes:
    return bytes(a ^ b for a, b in zip(left, right, strict=True))


@dataclass(frozen=True)
class SteamContainer:
    """Logical bytes plus preserved outer header and opaque alignment bytes.

    Same-length edits can retain padding, but native integrity acceptance must
    be established separately. No meaning or write ownership is granted here.
    """

    payload: bytes
    padding: bytes
    header: bytes


@dataclass(frozen=True, repr=False, eq=False)
class SteamCipher:
    """In-memory, executable-derived cipher. Do not serialize this object."""

    _tables: list[int] = field(repr=False)
    _header_mask: bytes = field(repr=False)

    @classmethod
    def from_executable(cls, path: Path) -> SteamCipher:
        executable = path.read_bytes()
        if hashlib.sha256(executable).hexdigest() != EXECUTABLE_SHA256:
            raise ValueError(
                f"Unsupported Chrono Trigger executable; expected Steam build {STEAM_BUILD_ID} "
                f"(SHA-256 {EXECUTABLE_SHA256}). Unknown builds have not been proven compatible."
            )
        mask = executable[_HEADER_MASK_OFFSET:_HEADER_MASK_OFFSET + 8]
        return cls(_derive_tables(executable), mask)

    def decrypt_unframed(self, raw: bytes) -> bytes:
        """Transform full blocks and preserve an incomplete tail verbatim.

        This reproduces the reference transform without checking framing. Use
        decrypt() for slots/meta, or decode_common() for versioned common.bin.
        """
        if len(raw) < 8:
            raise ValueError("Steam container needs an eight-byte header")
        return self._transform(raw[8:], raw[:8], encrypt=False)

    def encrypt_unframed(self, body: bytes, *, header: bytes) -> bytes:
        """Inverse transform only; it does not establish valid game framing."""
        if len(header) != 8:
            raise ValueError("Steam container header must be eight bytes")
        return header + self._transform(body, header, encrypt=True)

    def _transform(self, body: bytes, header: bytes, *, encrypt: bool) -> bytes:
        chain = _xor(header, self._header_mask)
        output = bytearray()
        end = len(body) - len(body) % 8
        for offset in range(0, end, 8):
            original = body[offset:offset + 8]
            block = _xor(original, chain) if encrypt else original
            left, right = _block(self._tables, int.from_bytes(block[:4], "big"),
                                 int.from_bytes(block[4:], "big"), encrypt=encrypt)
            transformed = left.to_bytes(4, "big") + right.to_bytes(4, "big")
            output.extend(transformed if encrypt else _xor(transformed, chain))
            chain = transformed if encrypt else original
        output.extend(body[end:])
        return bytes(output)

    def decrypt(self, raw: bytes) -> SteamContainer:
        """Decrypt slots/meta and verify footer bounds and alignment length.

        Padding bytes vary in the archive; their values remain opaque. CBC and
        a plausible footer do not authenticate a file or establish game loading.
        """
        if len(raw) < 16 or len(raw) % 8:
            raise ValueError("Framed Steam container needs a header and aligned nonempty body")
        body = self.decrypt_unframed(raw)
        length = int.from_bytes(body[-4:], "little")
        if length > len(body) - 4:
            raise ValueError("Steam logical-length footer exceeds body bounds")
        padding = body[length:-4]
        if len(padding) != -(length + 4) % 8:
            raise ValueError("Steam padding length does not match logical-length footer")
        return SteamContainer(body[:length], padding, raw[:8])

    def encrypt(self, container: SteamContainer) -> bytes:
        """Rebuild a framed container, preserving caller-supplied opaque bytes."""
        if len(container.padding) != -(len(container.payload) + 4) % 8:
            raise ValueError("Steam padding length does not match logical payload")
        body = container.payload + container.padding + len(container.payload).to_bytes(4, "little")
        return self.encrypt_unframed(body, header=container.header)
