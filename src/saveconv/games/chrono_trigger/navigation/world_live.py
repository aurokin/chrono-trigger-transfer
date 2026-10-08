"""Read qualified current-world exit flags without advancing the emulator.

The caller holds the session controller lock. SNES records use the qualified ROM
references directly. DS USA worlds 1F0, 1F1 and 1F2 have qualified native identities;
native script and extra records are validated without admitting them to routing.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import TYPE_CHECKING

from saveconv.core.retroarch import RuntimeControlError
from saveconv.core.retroarch_session import frame_counter
from saveconv.games.chrono_trigger.navigation.rom import WORLD_MAPS, NavigationError

if TYPE_CHECKING:
    from saveconv.games.chrono_trigger.navigation.live import Driver

DS_ROM_SHA256 = "46df8e729e5f0d67ad382ff208d803efd88154a16b39e820d318bb1a1e7549d5"
DS_BASE = 0x02000000
DS_MEMORY_SIZE = 0x400000
DS_HIGH_POINTER = 0x7B518
DS_LOW_POINTER = 0x7B520
DS_WRITER_POINTER = 0x773B4
# EventTable_0001.dat: first 74 identities match expanded SNES world 1F1.
# Native extra 74 loads map 028E; its name/access are unqualified. Byte 7 is arrival Y.
# Resource SHA256 e8e27e99627f68ee334a055b7cd4d18fcdfe517180eb9c08aff2b8cde8ef1d6f.
DS_EXTRA_RECORD = bytes((0x39, 0x0D, 0x5B, 0x8E, 0x02, 0x00, 0x11, 0x00))


@dataclass(frozen=True)
class _DsWorld:
    shared_count: int
    extras: tuple[bytes, ...]
    overrides: tuple[tuple[int, bytes], ...] = ()


# Separate resource/native qualifications: data/ds_world_exit_native_validation.json.
# World 1F0's script sentinel differs from SNES; all overrides and extras are
# identity-validation only, regardless of their current enabled bit or matcher.
DS_WORLDS = {
    0x1F0: _DsWorld(
        80, (bytes.fromhex("1e105c5302000c12"),), ((0, bytes.fromhex("16194dff03020002")),)
    ),
    0x1F1: _DsWorld(74, (DS_EXTRA_RECORD,)),
    0x1F2: _DsWorld(
        20,
        tuple(
            bytes.fromhex(record)
            for record in (
                "46295c9502000c12",
                "47295c9502000c12",
                "462a5c9502000c12",
                "472a5c9502000c12",
            )
        ),
    ),
}


@dataclass(frozen=True)
class _References:
    native: tuple[bytes, ...]
    routable: tuple[bool, ...]


@dataclass(frozen=True)
class WorldExitSnapshot:
    """One paused, stable native table; flags cover only the admitted references."""

    enabled: tuple[bool, ...]
    matcher: int
    stride: int


@dataclass(frozen=True)
class _Table:
    count: int
    records: int
    matcher: int
    stride: int
    pointers: tuple[int, ...] = ()


def _read(driver: Driver, address: int, size: int) -> bytes:
    limit = DS_MEMORY_SIZE if driver.ds else 0x20000
    if address < 0 or size < 0 or address + size > limit:
        raise NavigationError("world exit read span is outside core memory")
    data = driver.read(address, size)
    if len(data) != size:
        raise NavigationError("world exit memory read is incomplete")
    return data


def _pointer(driver: Driver, address: int) -> int:
    pointer = int.from_bytes(_read(driver, address, 4), "little")
    if not DS_BASE <= pointer < DS_BASE + DS_MEMORY_SIZE:
        raise NavigationError("world exit pointer is outside DS main memory")
    return pointer


def _table(driver: Driver, count: int) -> _Table:
    if not driver.ds:
        return _Table(0x1B38, 0x7E00, 0x1B32, 7)
    high, low, writer = (
        _pointer(driver, address)
        for address in (DS_HIGH_POINTER, DS_LOW_POINTER, DS_WRITER_POINTER)
    )
    records = high + 0x5E00
    if any(
        writer + 0x20000 + ((records + 8 * index) & 0xFFFF) != records + 8 * index
        for index in range(count)
    ):
        raise NavigationError("DS world exit writer aliases do not match the native table")
    return _Table(
        low + 0x1B38 - DS_BASE, records - DS_BASE, low + 0x1B32 - DS_BASE, 8, (high, low, writer)
    )


def _references(driver: Driver, world: int, records: tuple[bytes, ...]) -> _References:
    if world not in WORLD_MAPS or len(records) > 255 or any(len(r) != 7 for r in records):
        raise NavigationError("invalid world exit references")
    if not driver.ds:
        return _References(records, (True,) * len(records))
    contract = DS_WORLDS.get(world)
    if contract is None or len(records) != contract.shared_count:
        raise NavigationError(
            "DS live world exits require a qualified USA world and shared reference count"
        )
    if not driver.world_rom_verified:
        if hashlib.sha256(driver.session.content.read_bytes()).hexdigest() != DS_ROM_SHA256:
            raise NavigationError("live world exits require the Chrono Trigger (USA) DS ROM")
        driver.world_rom_verified = True
    native = [r[:4] + bytes((r[4] & 1, r[4] & 0xFE)) + r[5:] for r in records]
    routable = [True] * len(records)
    for index, identity in contract.overrides:
        native[index] = identity
        routable[index] = False
    return _References(tuple(native) + contract.extras, tuple(routable))


def _state(driver: Driver) -> tuple[str, int, int]:
    status = driver.session.client().status()
    if not status.startswith("GET_STATUS PAUSED "):
        raise NavigationError("world exit snapshot requires a paused emulator")
    return status, frame_counter(status), driver.map_id()


def _capture(driver: Driver, references: tuple[bytes, ...]) -> tuple[_Table, bytes, int]:
    table = _table(driver, len(references))
    count = _read(driver, table.count, 1)[0]
    if count != len(references):
        raise NavigationError("native world exit count differs from the qualified references")
    records = _read(driver, table.records, count * table.stride)
    for index, reference in enumerate(references):
        record = records[index * table.stride : (index + 1) * table.stride]
        if (record[0] & 0x7F, record[1:]) != (reference[0] & 0x7F, reference[1:]):
            raise NavigationError(f"native world exit identity differs at record {index}")
    matcher = int.from_bytes(_read(driver, table.matcher, 2), "little")
    if matcher != 0xFFFF and (matcher % table.stride or matcher >= count * table.stride):
        raise NavigationError("native world exit matcher is outside the record table")
    return table, records, matcher


def read_world_exits(
    driver: Driver, world: int, references: tuple[bytes, ...]
) -> WorldExitSnapshot:
    """Refuse unqualified or changing tables; never send input or infer flags from story."""
    try:
        native = _references(driver, world, references)
        before = _state(driver)
        if before[2] != world:
            raise NavigationError("current world differs from the requested exit snapshot")
        first = _capture(driver, native.native)
        second = _capture(driver, native.native)
        after = _state(driver)
        if before != after or first != second:
            raise NavigationError("world exit snapshot changed while reading")
        table, records, matcher = first
        return WorldExitSnapshot(
            tuple(
                allowed and bool(records[index * table.stride] & 0x80)
                for index, allowed in enumerate(native.routable)
            ),
            matcher,
            table.stride,
        )
    except (OSError, RuntimeControlError) as error:
        raise NavigationError(f"world exit snapshot unavailable: {error}") from error
