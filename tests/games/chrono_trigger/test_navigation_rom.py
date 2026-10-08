from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from saveconv.games.chrono_trigger.navigation import rom
from saveconv.games.chrono_trigger.navigation.rom import Exit, NavigationError


def _put(image: bytearray, address: int, data: bytes) -> None:
    image[address - rom.ROM_BASE : address - rom.ROM_BASE + len(data)] = data


def _word(value: int) -> bytes:
    return value.to_bytes(2, "little")


def _stored(data: bytes) -> bytes:
    """LZ-encode ``data`` as literal-only groups (the output is padded to 8 bytes)."""
    padded = data + bytes(-len(data) % 8)
    groups = b"".join(b"\x00" + padded[i : i + 8] for i in range(0, len(padded), 8))
    return _word(len(groups)) + groups + b"\x00"


def _image() -> bytearray:
    image = bytearray(0x400000)
    # Field exits: location 5 has a horizontal and a vertical record; 7 has one.
    for location, pointer in {5: 0x1000, 6: 0x100E, 7: 0x1100, 8: 0x1107, 9: 0x1107}.items():
        _put(image, rom.FIELD_EXITS + 2 * location, _word(pointer))
    _put(image, 0xE51000, bytes([3, 4, 0x02, 0x34, 0x01, 7, 8, 9, 10, 0x81, 0x1F, 0x00, 1, 2]))
    _put(image, 0xE51100, bytes([2, 3, 0x01, 0x10, 0x00, 5, 6]))
    # World 0x1F1 has two exits in a compressed list; 0x1F2's list is absent.
    _put(image, rom.WORLD_DESCRIPTORS + 2, _word(0x2000))
    _put(image, 0xC62015, b"\x03")
    _put(image, rom.WORLD_DESCRIPTORS + 4, _word(0x2100))
    _put(image, 0xC62115, b"\x80")
    _put(image, rom.WORLD_BLOBS + 9, (0xC70000).to_bytes(3, "little"))
    records = bytes([2, 0x85, 6, 0, 0x78, 0x00, 10, 11, 3, 4, 0, 0xFF, 0x01, 9, 0])
    _put(image, 0xC70000, _stored(records))
    # Map blob 2 (16 x 32 tiles, three layers) serves locations 7 and 9.
    for location in (7, 9):
        _put(image, rom.MAP_INDEX + location * 14, _word(2))
    _put(image, rom.MAP_BLOBS + 6, (0xD00000).to_bytes(3, "little"))
    properties = bytes([0x05, 0x10, 0x01, 0x80, 0x00, 0x01, 0x00, 0x80, 0x00, 0x02, 0xFF])
    _put(image, 0xD00000, _stored(bytes([0x04, 0x80, 0, 0, 0, 0]) + bytes(1024) + properties))
    # Map blob 3 (16 x 16 tiles, two layers, one 256-tile run) serves location 11.
    _put(image, rom.MAP_INDEX + 11 * 14, _word(3))
    _put(image, rom.MAP_BLOBS + 9, (0xD10000).to_bytes(3, "little"))
    _put(image, 0xD10000, _stored(bytes(6 + 512) + bytes([0x80, 0x00, 0x03, 0x00])))
    # Treasure: 7 redirects to 8, which holds a chest at (4, 5); 9 redirects to itself.
    for location, pointer in {7: 0x100, 8: 0x104, 9: 0x108, 10: 0x10C}.items():
        _put(image, rom.TREASURE_INDEX + 2 * location, _word(pointer))
    _put(image, 0xF50100, bytes([0, 0, 8, 0, 4, 5, 1, 0, 0, 0, 9, 0]))
    _put(image, rom.SLOPE_TABLES, bytes(range(66)))
    return image


def test_load_rom_accepts_only_the_us_dump(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "game.sfc"
    path.write_bytes(b"not a rom")
    with pytest.raises(NavigationError, match="USA"):
        rom.load_rom(path)
    monkeypatch.setattr(rom, "US_ROM_SHA256", hashlib.sha256(b"not a rom").hexdigest())
    assert rom.load_rom(path) == b"not a rom"


def test_slope_tables_are_read_from_the_rom() -> None:
    assert rom.slope_tables(bytes(_image())) == bytes(range(66))


@pytest.mark.parametrize(
    "trailer,expected",
    [(0x02, b"ABCDEFGHIABCJKLMNOLMNOP"), (0x42, b"ABCDEFGHIABCJKLMNOLMNOLP")],
)
def test_decompress_handles_literals_references_and_segments(trailer: int, expected: bytes) -> None:
    # Group 1: eight literals. Group 2: literal, 3-byte reference 9 back, six literals.
    # Trailer: two-bit next control byte. Group 3: reference 4 back, literal. The first
    # trailer's top bits select 12-bit offsets / 4-bit lengths or 11-bit / 5-bit.
    blob = (
        _word(19)
        + b"\x00ABCDEFGH"
        + b"\x02I\x09\x00JKLMNO"
        + bytes([trailer])
        + _word(28)
        + b"\x01\x04\x10P"
        + b"\x00"
    )
    image = bytearray(0x400000)
    _put(image, 0xC10000, blob)
    assert rom.decompress(bytes(image), 0xC10000) == expected


def test_field_and_world_exits_decode_records() -> None:
    image = bytes(_image())
    assert rom.exits(image, 5) == (
        Exit(3, 4, 3, 1, 0x134, 7, 8),
        Exit(9, 10, 1, 2, 0x1F, 1, 2),
    )
    assert rom.exits(image, 0x1F1) == (
        Exit(10, 12, 2, 2, 0x78, 10, 11, True),
        Exit(6, 8, 2, 2, rom.SCRIPT_EXIT, 9, 0, False),
    )
    assert rom.exits(image, 0x1F2) == ()


def test_raw_world_references_preserve_bits_discarded_by_geometry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = bytes((0x85, 0xC6, 0xA5, 0x7B, 0xC3, 10, 11))

    def decoded(_rom: bytes, _address: int) -> bytes:
        return bytes((1,)) + record

    monkeypatch.setattr(rom, "decompress", decoded)
    image = bytes(_image())
    assert rom.world_records(image, 0x1F1) == (record,)
    assert rom.world_exits(image, 0x1F1) == (Exit(10, 12, 2, 2, 0x17B, 10, 11, True),)
    assert rom.world_records(image, 0x1F2) == ()


@pytest.mark.parametrize("data", [b"", bytes((2,)) + bytes(7)])
def test_raw_world_reference_list_must_include_all_declared_records(
    monkeypatch: pytest.MonkeyPatch, data: bytes
) -> None:
    def decoded(_rom: bytes, _address: int) -> bytes:
        return data

    monkeypatch.setattr(rom, "decompress", decoded)
    with pytest.raises(NavigationError, match="truncated"):
        rom.world_records(bytes(_image()), 0x1F1)


def test_exit_geometry_helpers() -> None:
    exit_ = Exit(3, 4, 2, 1, 0x10, 0, 0)
    assert exit_.tiles() == [(3, 4), (4, 4)]


def test_rom_planes_rebuild_properties_exits_and_chests() -> None:
    planes = rom.rom_planes(bytes(_image()), 7)
    assert (planes.mask_x, planes.mask_y) == (0x0F, 0x1F)
    assert (planes.p1[0], planes.blk[0], planes.blk[0x40]) == (0x05, 0x10, 0x01)
    assert planes.blk[31 * 256 + 15 + 0x40] == 0x02  # the last tile comes from the last run
    assert planes.blk[16 * 256 + 0x40] == 0x01  # a 256-tile run wraps across rows
    assert planes.blk[3 * 256 + 3 + 0x80] == 0 and planes.blk[3 * 256 + 4 + 0x80] == 0x80
    assert planes.blk[5 * 256 + 4 + 0xC0] == 0 and planes.blk[5 * 256 + 5 + 0xC0] == 0x80


def test_rom_planes_without_a_third_layer() -> None:
    planes = rom.rom_planes(bytes(_image()), 11)
    assert (planes.mask_x, planes.mask_y) == (0x0F, 0x0F)
    assert planes.blk[15 * 256 + 15 + 0x40] == 0x03 and planes.blk[16 * 256 + 0x40] == 0


def test_endless_treasure_redirects_are_refused() -> None:
    with pytest.raises(NavigationError, match="redirect"):
        rom.rom_planes(bytes(_image()), 9)
