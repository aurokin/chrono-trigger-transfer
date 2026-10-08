from __future__ import annotations

import hashlib
from collections.abc import Callable
from pathlib import Path
from typing import cast

import pytest

from saveconv.core.retroarch import RetroArchClient, RuntimeControlError
from saveconv.core.retroarch_session import Session
from saveconv.games.chrono_trigger.navigation import world_live
from saveconv.games.chrono_trigger.navigation.live import Driver
from saveconv.games.chrono_trigger.navigation.rom import NavigationError
from saveconv.games.chrono_trigger.navigation.world_live import WorldExitSnapshot, read_world_exits

WORLD = 0x1F1
SNES_TABLE, SNES_COUNT, SNES_MATCHER = 0x7E00, 0x1B38, 0x1B32
HIGH, LOW, WRITER = 0x02100000, 0x02120000, 0x020E0000
DS_TABLE, DS_COUNT, DS_MATCHER = 0x105E00, 0x121B38, 0x121B32
PAUSED = "GET_STATUS PAUSED test,game,crc32=0,frame=120"


def _references(count: int) -> tuple[bytes, ...]:
    # Vary every identity byte, including bits discarded by the geometry decoder.
    return tuple(bytes((i, 0xC0 | i, i ^ 0x5B, i, 0xC1, 3 * i, 255 - i)) for i in range(count))


def _native(records: tuple[bytes, ...]) -> bytes:
    return b"".join(r[:4] + bytes((r[4] & 1, r[4] & 0xFE)) + r[5:] for r in records)


class _Memory:
    def __init__(self) -> None:
        self.data = bytearray(0x400000)
        self.reads: list[tuple[int, int]] = []
        self.occurrences: dict[int, int] = {}
        self.hook: Callable[[int, int], None] | None = None
        self.statuses = [PAUSED, PAUSED]
        self.short_at: int | None = None

    def put(self, address: int, value: int, size: int = 4) -> None:
        self.data[address : address + size] = value.to_bytes(size, "little")

    def read_memory(self, address: int, size: int) -> bytes:
        self.reads.append((address, size))
        occurrence = self.occurrences.get(address, 0) + 1
        self.occurrences[address] = occurrence
        if self.hook is not None:
            self.hook(address, occurrence)
        if address == self.short_at:
            return b""
        return bytes(self.data[address : address + size])

    def status(self) -> str:
        return self.statuses.pop(0)


Factory = Callable[[bool, tuple[bytes, ...]], tuple[Driver, _Memory]]


@pytest.fixture
def factory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Factory:
    content = tmp_path / "game.nds"
    content.write_bytes(b"synthetic qualified ROM")
    monkeypatch.setattr(
        world_live, "DS_ROM_SHA256", hashlib.sha256(content.read_bytes()).hexdigest()
    )

    def make(is_ds: bool, references: tuple[bytes, ...]) -> tuple[Driver, _Memory]:
        memory = _Memory()
        session = Session(
            tmp_path, {"platform": "ds" if is_ds else "snes", "content": content.name}
        )

        def client(_session: Session) -> RetroArchClient:
            return cast(RetroArchClient, memory)

        monkeypatch.setattr(Session, "client", client)
        driver = Driver(session, bytes(66))
        if is_ds:
            for address, pointer in [
                (world_live.DS_HIGH_POINTER, HIGH),
                (world_live.DS_LOW_POINTER, LOW),
                (world_live.DS_WRITER_POINTER, WRITER),
                (0x708D4, 0x02080000),
            ]:
                memory.put(address, pointer)
            memory.put(0x80018, WORLD, 2)
            records = _native(references) + world_live.DS_EXTRA_RECORD
            table, count, matcher = DS_TABLE, DS_COUNT, DS_MATCHER
            native_count = len(references) + 1
        else:
            memory.put(0x100, WORLD, 2)
            records = b"".join(references)
            table, count, matcher = SNES_TABLE, SNES_COUNT, SNES_MATCHER
            native_count = len(references)
        memory.data[table : table + len(records)] = records
        memory.put(count, native_count, 1)
        memory.put(matcher, 0xFFFF, 2)
        return driver, memory

    return make


@pytest.mark.parametrize("is_ds", [False, True])
def test_native_flags_override_defaults_and_matcher_has_native_stride(
    factory: Factory, is_ds: bool
) -> None:
    references = _references(74 if is_ds else 3)
    driver, memory = factory(is_ds, references)
    table, matcher, stride = (DS_TABLE, DS_MATCHER, 8) if is_ds else (SNES_TABLE, SNES_MATCHER, 7)
    memory.data[table + stride] |= 0x80
    memory.data[table + 2 * stride] |= 0x80
    memory.put(matcher, 2 * stride, 2)
    snapshot = read_world_exits(driver, WORLD, references)
    assert snapshot == WorldExitSnapshot(
        (False, True, True) + (False,) * (len(references) - 3), 2 * stride, stride
    )
    assert driver.log == []
    assert memory.occurrences[table] == memory.occurrences[matcher] == 2


def test_ds_only_extra_is_validated_but_not_admitted_even_when_enabled(factory: Factory) -> None:
    driver, memory = factory(True, _references(74))
    memory.data[DS_TABLE + 74 * 8] |= 0x80
    memory.put(DS_MATCHER, 74 * 8, 2)
    snapshot = read_world_exits(driver, WORLD, _references(74))
    assert len(snapshot.enabled) == 74 and not any(snapshot.enabled)
    assert snapshot.matcher == 592


@pytest.mark.parametrize("is_ds", [False, True])
@pytest.mark.parametrize("byte,mask", [(0, 1), (1, 0x80), (2, 1), (3, 1), (4, 2), (5, 2), (6, 1)])
def test_unknown_identity_bit_corruption_refuses_input(
    factory: Factory, is_ds: bool, byte: int, mask: int
) -> None:
    refs = _references(74 if is_ds else 3)
    driver, memory = factory(is_ds, refs)
    table = DS_TABLE if is_ds else SNES_TABLE
    memory.data[table + byte] ^= mask
    with pytest.raises(NavigationError, match="identity"):
        read_world_exits(driver, WORLD, refs)
    assert driver.log == []


@pytest.mark.parametrize("byte", [0, 1, 2, 3, 4, 5, 6, 7])
def test_every_extra_record_byte_and_ds_arrival_y_are_guarded(factory: Factory, byte: int) -> None:
    driver, memory = factory(True, _references(74))
    memory.data[DS_TABLE + 74 * 8 + byte] ^= 1
    with pytest.raises(NavigationError, match="record 74"):
        read_world_exits(driver, WORLD, _references(74))


def test_ds_mapped_arrival_y_corruption_is_not_an_opaque_exception(factory: Factory) -> None:
    driver, memory = factory(True, _references(74))
    memory.data[DS_TABLE + 7] ^= 1
    with pytest.raises(NavigationError, match="identity"):
        read_world_exits(driver, WORLD, _references(74))


@pytest.mark.parametrize("is_ds", [False, True])
def test_count_mismatch_stops_before_table_read(factory: Factory, is_ds: bool) -> None:
    refs = _references(74 if is_ds else 3)
    driver, memory = factory(is_ds, refs)
    table, count = (DS_TABLE, DS_COUNT) if is_ds else (SNES_TABLE, SNES_COUNT)
    memory.put(count, 74 if is_ds else 2, 1)
    with pytest.raises(NavigationError, match="count"):
        read_world_exits(driver, WORLD, refs)
    assert all(address != table for address, _ in memory.reads)


@pytest.mark.parametrize(
    "pointer", [world_live.DS_HIGH_POINTER, world_live.DS_LOW_POINTER, world_live.DS_WRITER_POINTER]
)
@pytest.mark.parametrize("value", [0, 0x01FFFFFF, 0x02400000])
def test_each_pointer_must_be_in_ds_main_memory(factory: Factory, pointer: int, value: int) -> None:
    driver, memory = factory(True, _references(74))
    memory.put(pointer, value)
    with pytest.raises(NavigationError, match="pointer"):
        read_world_exits(driver, WORLD, _references(74))
    assert all(address != DS_TABLE for address, _ in memory.reads)


def test_writer_alias_is_checked_for_all_records_not_just_first(factory: Factory) -> None:
    driver, memory = factory(True, _references(74))
    # First record aliases correctly, but a 64KiB wrap before the final record breaks it.
    high = 0x02100000 + 0xFFFF - 0x5E00 - 73 * 8
    memory.put(world_live.DS_HIGH_POINTER, high)
    with pytest.raises(NavigationError, match="aliases"):
        read_world_exits(driver, WORLD, _references(74))
    assert all(address != DS_TABLE for address, _ in memory.reads)


def test_independent_writer_base_mismatch_is_refused(factory: Factory) -> None:
    driver, memory = factory(True, _references(74))
    memory.put(world_live.DS_WRITER_POINTER, WRITER + 1)
    with pytest.raises(NavigationError, match="aliases"):
        read_world_exits(driver, WORLD, _references(74))


@pytest.mark.parametrize("span", ["count", "table"])
def test_full_ds_read_span_is_checked_before_invalid_read(factory: Factory, span: str) -> None:
    driver, memory = factory(True, _references(74))
    if span == "count":
        memory.put(world_live.DS_LOW_POINTER, 0x023FF000)
        invalid = 0x3FF000 + 0x1B38
    else:
        high = 0x02400000 - 0x5E00 - 599
        memory.put(world_live.DS_HIGH_POINTER, high)
        memory.put(world_live.DS_WRITER_POINTER, 0x023D0000)
        invalid = 0x400000 - 599
    with pytest.raises(NavigationError, match="span"):
        read_world_exits(driver, WORLD, _references(74))
    assert all(address != invalid for address, _ in memory.reads)


@pytest.mark.parametrize("is_ds", [False, True])
@pytest.mark.parametrize("matcher", [1, 0xFFFE, 0xFFFF - 1])
def test_unaligned_or_out_of_table_matcher_refuses(
    factory: Factory, is_ds: bool, matcher: int
) -> None:
    refs = _references(74 if is_ds else 3)
    driver, memory = factory(is_ds, refs)
    memory.put(DS_MATCHER if is_ds else SNES_MATCHER, matcher, 2)
    with pytest.raises(NavigationError, match="matcher"):
        read_world_exits(driver, WORLD, refs)


@pytest.mark.parametrize("mutation", ["flags", "count", "matcher", "pointer", "world"])
def test_mid_snapshot_mutation_refuses(factory: Factory, mutation: str) -> None:
    refs = _references(74)
    driver, memory = factory(True, refs)

    def hook(address: int, occurrence: int) -> None:
        if address == world_live.DS_HIGH_POINTER and occurrence == 2:
            if mutation == "flags":
                memory.data[DS_TABLE] ^= 0x80
            elif mutation == "count":
                memory.put(DS_COUNT, 74, 1)
            elif mutation == "matcher":
                memory.put(DS_MATCHER, 16, 2)
            elif mutation == "pointer":
                memory.put(world_live.DS_LOW_POINTER, LOW + 1)
                memory.put(DS_COUNT + 1, 75, 1)
                memory.put(DS_MATCHER + 1, 0xFFFF, 2)
            else:
                memory.put(0x80018, 0x1F0, 2)

    memory.hook = hook
    with pytest.raises(NavigationError, match=r"changed|count"):
        read_world_exits(driver, WORLD, refs)
    assert driver.log == []


@pytest.mark.parametrize(
    "statuses",
    [
        ["GET_STATUS PLAYING test,frame=120"],
        [PAUSED, PAUSED.replace("120", "121")],
        ["GET_STATUS PAUSED test,no frame"],
    ],
)
def test_paused_frame_status_is_required_and_stable(factory: Factory, statuses: list[str]) -> None:
    driver, memory = factory(False, _references(3))
    memory.statuses = statuses
    with pytest.raises(NavigationError, match=r"paused|changed|frame"):
        read_world_exits(driver, WORLD, _references(3))


def test_initial_world_must_match_request(factory: Factory) -> None:
    driver, memory = factory(False, _references(3))
    memory.put(0x100, 0x1F0, 2)
    with pytest.raises(NavigationError, match="current world"):
        read_world_exits(driver, WORLD, _references(3))
    assert memory.occurrences.get(SNES_TABLE, 0) == 0


@pytest.mark.parametrize("references", [(), _references(73)])
def test_ds_unsupported_reference_count_is_not_qualified(
    factory: Factory, references: tuple[bytes, ...]
) -> None:
    driver, memory = factory(True, references)
    with pytest.raises(NavigationError, match="only"):
        read_world_exits(driver, WORLD, references)
    assert memory.reads == []


def test_ds_other_world_is_refused_before_live_reads(factory: Factory) -> None:
    driver, memory = factory(True, _references(74))
    with pytest.raises(NavigationError, match="only"):
        read_world_exits(driver, 0x1F0, _references(74))
    assert memory.reads == []


@pytest.mark.parametrize(
    "world,refs", [(0x10, _references(3)), (WORLD, (b"short",)), (WORLD, (bytes(7),) * 256)]
)
def test_malformed_reference_contract_is_refused(
    factory: Factory, world: int, refs: tuple[bytes, ...]
) -> None:
    driver, memory = factory(False, _references(3))
    with pytest.raises(NavigationError, match="references"):
        read_world_exits(driver, world, refs)
    assert memory.reads == []


def test_empty_snes_table_can_be_read_without_admitting_an_exit(factory: Factory) -> None:
    driver, _ = factory(False, ())
    assert read_world_exits(driver, WORLD, ()) == WorldExitSnapshot((), 0xFFFF, 7)


@pytest.mark.parametrize("is_ds", [False, True])
def test_short_memory_response_is_refused(factory: Factory, is_ds: bool) -> None:
    refs = _references(74 if is_ds else 3)
    driver, memory = factory(is_ds, refs)
    memory.short_at = world_live.DS_HIGH_POINTER if is_ds else SNES_TABLE
    with pytest.raises(NavigationError, match="incomplete"):
        read_world_exits(driver, WORLD, refs)


def test_ds_qualification_hashes_actual_content_not_metadata(factory: Factory) -> None:
    driver, memory = factory(True, _references(74))
    driver.session.record["rom_sha256"] = world_live.DS_ROM_SHA256
    driver.session.content.write_bytes(b"unqualified replacement")
    with pytest.raises(NavigationError, match="USA"):
        read_world_exits(driver, WORLD, _references(74))
    assert not driver.world_rom_verified and memory.reads == []


def test_ds_qualified_content_is_hashed_once_per_driver(
    factory: Factory, monkeypatch: pytest.MonkeyPatch
) -> None:
    driver, memory = factory(True, _references(74))
    read_world_exits(driver, WORLD, _references(74))
    assert driver.world_rom_verified

    def unexpected_read(_path: Path) -> bytes:
        pytest.fail("already-qualified immutable session content was rehashed")

    monkeypatch.setattr(Path, "read_bytes", unexpected_read)
    memory.statuses = [PAUSED, PAUSED]
    assert len(read_world_exits(driver, WORLD, _references(74)).enabled) == 74


def test_unreadable_ds_content_is_a_navigation_error(factory: Factory) -> None:
    driver, memory = factory(True, _references(74))
    driver.session.content.unlink()
    with pytest.raises(NavigationError, match="unavailable"):
        read_world_exits(driver, WORLD, _references(74))
    assert not driver.world_rom_verified and memory.reads == []


def test_transport_failure_is_a_navigation_error(
    factory: Factory, monkeypatch: pytest.MonkeyPatch
) -> None:
    driver, _ = factory(False, _references(3))

    def failed_status(_memory: _Memory) -> str:
        raise RuntimeControlError("no status response")

    monkeypatch.setattr(_Memory, "status", failed_status)
    with pytest.raises(NavigationError, match="unavailable"):
        read_world_exits(driver, WORLD, _references(3))
