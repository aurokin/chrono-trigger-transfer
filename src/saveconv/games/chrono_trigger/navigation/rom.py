"""Decode navigation tables from the Chrono Trigger (USA) SNES ROM at runtime.

Every address here is specific to the US release (HiROM, no copier header), so
``load_rom`` refuses any other dump. Decoded tables stay in memory; the ROM itself
stays under ignored ``local-data/``.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

US_ROM_SHA256 = "06d1c2b06b716052c5596aaa0c2e5632a027fee1a9a28439e509f813c30829a9"
ROM_BASE = 0xC00000
FIELD_EXITS = 0xE50000  # word start/end pointers per location, then 7-byte records
WORLD_DESCRIPTORS = 0xC6FD00  # word per world map into bank C6; blob index at +0x15
WORLD_BLOBS = 0xC6FFC0  # 3-byte pointers to compressed world exit lists
MAP_INDEX = 0xF60004  # word per location (stride 14): compressed map blob index
MAP_BLOBS = 0xF61E00  # 3-byte pointers to compressed map blobs
TREASURE = 0xF50000
TREASURE_INDEX = 0xF5F000
SLOPE_TABLES = 0xC09BF5  # three 22-byte tables for diagonal tile splits (C09AD3)
WORLD_MAPS = range(0x1F0, 0x1F8)
SCRIPT_EXIT = 0x1FF  # a world exit that runs an overworld script instead of loading a map
MASKS = {16: 0x0F, 32: 0x1F, 48: 0x3F, 64: 0x3F}  # Camera_InitMapBoundsAndMasks (C07399)
PLANE_SIZE = 64 * 256


class NavigationError(RuntimeError):
    """Navigation inputs were unusable, or navigation stopped before further input."""


@dataclass(frozen=True)
class Exit:
    """An exit rectangle in field tiles (world maps: 8 px world tiles) and its arrival."""

    x: int
    y: int
    w: int
    h: int
    dest_map: int
    dest_x: int
    dest_y: int
    enabled: bool = True

    def tiles(self) -> list[tuple[int, int]]:
        return [(self.x + i, self.y + j) for i in range(self.w) for j in range(self.h)]


@dataclass(frozen=True)
class Planes:
    """Collision planes as the map loader leaves them, before any event edits."""

    mask_x: int
    mask_y: int
    p1: bytes
    blk: bytes


def load_rom(path: Path) -> bytes:
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != US_ROM_SHA256:
        raise NavigationError(f"{path} is not the Chrono Trigger (USA) SNES ROM")
    return data


def _byte(rom: bytes, address: int) -> int:
    return rom[address - ROM_BASE]


def _word(rom: bytes, address: int) -> int:
    return _byte(rom, address) | _byte(rom, address + 1) << 8


def _long(rom: bytes, address: int) -> int:
    return _word(rom, address) | _byte(rom, address + 2) << 16


def slope_tables(rom: bytes) -> bytes:
    start = SLOPE_TABLES - ROM_BASE
    return rom[start : start + 66]


class _Lz:
    """Port of the ROM's LZ decompressor (C30557); offsets wrap inside one bank."""

    def __init__(self, rom: bytes, address: int) -> None:
        self.rom = rom
        self.bank = address & 0xFF0000
        self.base = address & 0xFFFF
        self.out = bytearray()
        self.mask, self.shift = 0xFFF, 4

    def byte(self, offset: int) -> int:
        return _byte(self.rom, self.bank | (offset & 0xFFFF))

    def word(self, offset: int) -> int:
        return self.byte(offset) | self.byte(offset + 1) << 8

    def run(self) -> bytes:
        end = self.base + 2 + self.word(self.base)
        if self.byte(end) & 0xC0:  # C3057C selects 11-bit offsets and 5-bit lengths
            self.mask, self.shift = 0x7FF, 3
        cursor, bits = self.base + 2, 8
        while True:
            if cursor != end:
                cursor, bits = self._group(cursor, bits)
                continue
            bits = self.byte(cursor) & 0x3F  # segment trailer (C30644)
            if not bits:
                return bytes(self.out)
            end, cursor = self.word(cursor + 1) + self.base, cursor + 3

    def _group(self, cursor: int, bits: int) -> tuple[int, int]:
        control = self.byte(cursor)
        if control == 0:  # eight literals; the bit budget is unchanged
            self.out += bytes(self.byte(cursor + 1 + i) for i in range(8))
            return cursor + 9, bits
        cursor += 1
        for _ in range(bits):
            cursor = self._reference(cursor) if control & 1 else self._literal(cursor)
            control >>= 1
        return cursor, 8

    def _literal(self, cursor: int) -> int:
        self.out.append(self.byte(cursor))
        return cursor + 1

    def _reference(self, cursor: int) -> int:
        source = len(self.out) - (self.word(cursor) & self.mask)
        for k in range((self.byte(cursor + 1) >> self.shift) + 3):
            self.out.append(self.out[source + k])
        return cursor + 2


def decompress(rom: bytes, address: int) -> bytes:
    return _Lz(rom, address).run()


def _field_exit(record: bytes) -> Exit:
    run, vertical = (record[2] & 0x7F) + 1, bool(record[2] & 0x80)
    return Exit(
        record[0],
        record[1],
        1 if vertical else run,
        run if vertical else 1,
        record[3] | (record[4] & 1) << 8,
        record[5],
        record[6],
    )


def field_exits(rom: bytes, location: int) -> tuple[Exit, ...]:
    """Exit records (consumer C09CD3); record order is the exit plane's index."""
    start = _word(rom, FIELD_EXITS + 2 * location)
    end = _word(rom, FIELD_EXITS + 2 * location + 2)
    base = FIELD_EXITS - ROM_BASE
    return tuple(_field_exit(rom[base + a : base + a + 7]) for a in range(start, end, 7))


def _world_exit(record: bytes) -> Exit:
    # One 16 px cell per record, reported as 2x2 world tiles (matcher C232CD).
    return Exit(
        2 * (record[0] & 0x7F),
        2 * (record[1] & 0x3F),
        2,
        2,
        (record[3] | record[4] << 8) & 0x1FF,
        record[5],
        record[6],
        bool(record[0] & 0x80),
    )


def world_records(rom: bytes, world: int) -> tuple[bytes, ...]:
    """Complete seven-byte references for the native world table (C22A44).

    Preserve parameter, facing and coordinate bits that the navigation geometry
    decoder does not use: live records must match everything except the enable bit.
    """
    descriptor = _word(rom, WORLD_DESCRIPTORS + 2 * (world - WORLD_MAPS.start))
    index = _byte(rom, 0xC60000 + descriptor + 0x15)
    if index & 0x80:
        return ()
    data = decompress(rom, _long(rom, WORLD_BLOBS + 3 * index))
    if not data or len(data) < 1 + 7 * data[0]:
        raise NavigationError("ROM world exit list is truncated")
    return tuple(data[1 + 7 * i : 8 + 7 * i] for i in range(data[0]))


def world_exits(rom: bytes, world: int) -> tuple[Exit, ...]:
    """World geometry with ROM-default flags; scripts can switch live flags later."""
    return tuple(_world_exit(record) for record in world_records(rom, world))


def exits(rom: bytes, location: int) -> tuple[Exit, ...]:
    if location in WORLD_MAPS:
        return world_exits(rom, location)
    return field_exits(rom, location)


def _size(code: int) -> int:
    return ((code & 3) + 1) * 16


def _properties(blob: bytes, width: int, height: int) -> tuple[bytearray, bytearray]:
    """Map_BuildTilePropGrid (C0A521): P1 to 7E30C0, P2 to 7E7000, P3 to 7E7040."""
    layers = [(width, height), (_size(blob[0] >> 4), _size(blob[0] >> 6))]
    if blob[1] & 0x80:
        layers.append((_size(blob[1]), _size(blob[1] >> 2)))
    pos = 6 + sum(w * h for w, h in layers)
    p1, blk = bytearray(PLANE_SIZE), bytearray(PLANE_SIZE)
    for row in range(64):  # no exit (C0A66B) and no chest (C0A712) by default
        blk[row * 256 + 0x80 : row * 256 + 0x100] = b"\x80" * 0x80
    tile, total = 0, width * height
    while tile < total:
        head = blob[pos]
        run = (blob[pos + 3] or 256) if head & 0x80 else 1
        record = (head & 0x7F, blob[pos + 1], blob[pos + 2])
        pos += 4 if head & 0x80 else 3
        for _ in range(min(run, total - tile)):
            i = (tile // width) * 256 + tile % width
            p1[i], blk[i], blk[i + 0x40] = record
            tile += 1
    return p1, blk


def _treasure_list(rom: bytes, location: int) -> range:
    """Treasure record offsets; a list starting with a zero word redirects to another."""
    for _ in range(8):
        start = _word(rom, TREASURE_INDEX + 2 * location)
        end = _word(rom, TREASURE_INDEX + 2 * location + 2)
        if start == end or _word(rom, TREASURE + start):
            return range(start, end, 4)
        location = _word(rom, TREASURE + start + 2)
    raise NavigationError("treasure list redirects do not end")


def rom_planes(rom: bytes, location: int) -> Planes:
    """Rebuild a field map's planes as the loader (C0A33B) leaves them.

    Location init scripts may still copy tiles or open doors afterwards; the ROM
    alone cannot reproduce those edits.
    """
    blob = decompress(rom, _long(rom, MAP_BLOBS + 3 * _word(rom, MAP_INDEX + location * 14)))
    width, height = _size(blob[0]), _size(blob[0] >> 2)
    p1, blk = _properties(blob, width, height)
    mask_x, mask_y = MASKS[width], MASKS[height]
    for number, record in enumerate(field_exits(rom, location)):
        for tx, ty in record.tiles():
            blk[(ty & mask_y) * 256 + (tx & mask_x) + 0x80] = number
    for number, offset in enumerate(_treasure_list(rom, location)):
        tx, ty = _byte(rom, TREASURE + offset), _byte(rom, TREASURE + offset + 1)
        blk[(ty & mask_y) * 256 + (tx & mask_x) + 0xC0] = number
    return Planes(mask_x, mask_y, bytes(p1), bytes(blk))
