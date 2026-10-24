from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import cast

import pytest

from saveconv.core.retroarch import RuntimeControlError, StepResult
from saveconv.core.retroarch_session import Session, SessionError, session_lock
from saveconv.games.chrono_trigger import runtime_harness as harness
from saveconv.games.chrono_trigger.adapters import ds, snes

DS_OBJECT = 0x72088
DS_EVENTS = 0x1C0000
DS_LOCALS = 0x1C0200


def _snes_save(count: int, gold: int = 100, other: int = 0) -> bytes:
    raw = bytearray(snes.FILE_SIZE)
    raw[snes.SAVE_COUNT_OFFSET] = count
    raw[0x5E0] = gold
    raw[snes.SLOT_SIZE + 0x5E0] = other
    for index in range(snes.SLOT_COUNT):
        raw[:] = snes.write_snes_slot_checksum(bytes(raw), index)
    return bytes(raw)


def _ds_save(count: int, gold: int = 100, other: int = 0) -> bytes:
    raw = bytearray(ds.MIN_FILE_SIZE)
    marker_end = ds.FILE_HEADER_MARKER_OFFSET + len(ds.FILE_HEADER_MARKER_BYTES)
    raw[ds.FILE_HEADER_MARKER_OFFSET : marker_end] = ds.FILE_HEADER_MARKER_BYTES
    raw[ds.ds_abs(0, ds.SAVE_COUNT_OFFSET) : ds.ds_abs(0, ds.SAVE_COUNT_OFFSET) + 4] = (
        count.to_bytes(4, "little")
    )
    raw[ds.ds_abs(0, 0xD44)] = gold
    raw[ds.ds_abs(1, 0xD44)] = other
    for index in range(ds.SLOT_COUNT):
        raw[:] = ds.write_ds_slot_checksum(bytes(raw), index)
    return bytes(raw)


def _memory(platform: harness.Platform, save: bytes) -> bytearray:
    """Build the live memory a correct load of slot 1 would expose."""
    slot = platform.slots(save)[0][0]
    memory = bytearray(0x1C0400 if platform.name == "ds" else 0x10400)
    bases = {"object": DS_OBJECT, "events": DS_EVENTS, "locals": DS_LOCALS}
    if platform.name == "ds":
        memory[0x708D4:0x708D8] = (0x2000000 + DS_OBJECT).to_bytes(4, "little")
        memory[DS_OBJECT : DS_OBJECT + 4] = (0x2000000 + DS_EVENTS).to_bytes(4, "little")
        memory[DS_OBJECT + 4 : DS_OBJECT + 8] = (0x2000000 + DS_LOCALS).to_bytes(4, "little")
    for region in platform.regions:
        if region.slot_offset is not None:
            address = region.offset + (bases[region.base] if region.base else 0)
            memory[address : address + region.size] = slot[
                region.slot_offset : region.slot_offset + region.size
            ]
    return memory


@dataclass
class FakeGame:
    memory: bytearray
    save_file: Path | None = None
    written: bytes | None = None
    frame: int = 0
    calls: list[str] = field(default_factory=list[str])

    def status(self, *, timeout: float | None = None) -> str:
        return f"GET_STATUS PAUSED core,game,frame={self.frame}"

    def pause(self) -> None:
        self.calls.append("pause")

    def clear_input(self) -> None:
        self.calls.append("clear")

    def save_files(self) -> None:
        self.calls.append("save_files")
        if self.save_file is not None and self.written is not None:
            self.save_file.write_bytes(self.written)

    def read_memory(self, address: int, size: int) -> bytes:
        return bytes(self.memory[address : address + size])

    def step(self, mask: int, frames: int, *, timeout: float = 30.0) -> StepResult:
        self.frame += frames
        return StepResult(frames, mask, self.status(), 0.1)


def _session(tmp_path: Path, platform: str, save: bytes, name: str = "session") -> Session:
    inputs = tmp_path / "inputs"
    inputs.mkdir(exist_ok=True)
    for file in ("retroarch", "core", "rom"):
        (inputs / file).write_bytes(file.encode())
    (inputs / f"{name}.save").write_bytes(save)
    return harness.new_session(
        tmp_path / name,
        platform=platform,
        port=55000,
        executable=inputs / "retroarch",
        core=inputs / "core",
        rom=inputs / "rom",
        save=inputs / f"{name}.save",
    )


def _use(monkeypatch: pytest.MonkeyPatch, game: FakeGame) -> None:
    def use(_session: Session) -> FakeGame:
        return game

    def no_sleep(_seconds: float) -> None:
        pass

    monkeypatch.setattr(Session, "client", use)
    monkeypatch.setattr(harness.time, "sleep", no_sleep)


@pytest.mark.parametrize("platform,build", [(harness.SNES, _snes_save), (harness.DS, _ds_save)])
def test_platform_slot_views(platform: harness.Platform, build: Callable[[int], bytes]) -> None:
    save = build(255)
    slots = platform.slots(save)
    assert len(slots) == 3 and all(valid for _data, valid in slots)
    assert platform.save_count(slots[0][0]) == 255
    assert platform.next_save_count(255) == (0 if platform.name == "snes" else 99)


@pytest.mark.parametrize(
    "name,options", [("snes", ""), ("ds", 'melonds_jit_enable = "disabled"\n')]
)
def test_new_session_writes_platform_core_options(
    tmp_path: Path, name: str, options: str
) -> None:
    session = _session(tmp_path, name, _snes_save(1) if name == "snes" else _ds_save(1))
    written = (session.root / "config" / "core-options.cfg").read_text(encoding="utf-8")
    assert written == options
    assert session.record["core_options_sha256"] == hashlib.sha256(options.encode()).hexdigest()


@pytest.mark.parametrize("name,build", [("snes", _snes_save), ("ds", _ds_save)])
def test_boot_steps_captures_and_proves_slot_identity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str, build: Callable[[int], bytes]
) -> None:
    save = build(3)
    platform = harness.PLATFORMS[name]
    session = _session(tmp_path, name, save)
    game = FakeGame(_memory(platform, save))
    _use(monkeypatch, game)
    result = harness.boot(session)
    assert result["passed"] is True and result["capture"] == "boot-0"
    assert set(cast(dict[str, str], result["regions"]).values()) == {"exact"}
    capture = json.loads(
        (session.root / "captures" / "boot-0" / "capture.json").read_text(encoding="utf-8")
    )
    assert capture["frame"] == sum(int(token.split(":")[1]) for token in platform.boot)
    assert len(capture["regions"]) == len(platform.regions)
    with pytest.raises(SessionError, match="already used"):
        harness.capture(session, "boot-0")


def test_boot_rejects_a_different_loaded_game(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    save = _snes_save(3)
    session = _session(tmp_path, "snes", save)
    _use(monkeypatch, FakeGame(_memory(harness.SNES, _snes_save(3, gold=7))))
    with pytest.raises(SessionError, match="does not match slot 1: gold"):
        harness.boot(session)


@dataclass
class LatePromptGame(FakeGame):
    """A DS game that loads the slot only once inputs run past the default boot."""

    loaded: bytearray = field(default_factory=bytearray)

    def step(self, mask: int, frames: int, *, timeout: float = 30.0) -> StepResult:
        if self.frame >= sum(int(token.split(":")[1]) for token in harness.DS.boot):
            self.memory[:] = self.loaded
        return super().step(mask, frames, timeout=timeout)


def test_ds_boot_answers_a_late_load_prompt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    save = _ds_save(3)
    session = _session(tmp_path, "ds", save)
    unloaded = _memory(harness.DS, _ds_save(3, gold=7))
    game = LatePromptGame(unloaded, loaded=_memory(harness.DS, save))
    _use(monkeypatch, game)
    result = harness.boot(session)
    assert result["passed"] is True and result["capture"] == "boot-1"
    boot_frames = sum(int(token.split(":")[1]) for token in harness.DS.boot)
    confirm_frames = sum(int(token.split(":")[1]) for token in harness.DS.load_confirm)
    assert game.frame == boot_frames + confirm_frames


def test_recorded_boot_inputs_get_no_load_prompt_retry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    save = _ds_save(3)
    session = _session(tmp_path, "ds", save)
    _use(monkeypatch, FakeGame(_memory(harness.DS, _ds_save(3, gold=7))))
    with pytest.raises(SessionError, match="does not match slot 1: gold"):
        harness.boot(session, 1, ("none:7", "a:2"))
    assert not (session.root / "captures" / "boot-1").exists()


def test_compare_reports_differences_without_excusing_them(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    save = _ds_save(3)
    session = _session(tmp_path, "ds", save)
    memory = _memory(harness.DS, save)
    memory[0x72914] = 9
    _use(monkeypatch, FakeGame(memory))
    harness.capture(session, "live")
    report = harness.compare(session, "live", session.root / "input.save", 1)
    assert report["passed"] is False
    regions = {r["name"]: r for r in cast(list[dict[str, object]], report["regions"])}
    assert "keys" not in regions
    assert regions["characters"]["actual_differences"] == [{"offset": 0, "saved": 0, "runtime": 9}]
    assert list((session.root / "comparisons").glob("live-vs-*-slot1.json"))


def test_capture_rejects_ds_pointers_outside_main_ram(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = _session(tmp_path, "ds", _ds_save(3))
    _use(monkeypatch, FakeGame(bytearray(0x80000)))
    with pytest.raises(RuntimeControlError, match="outside main RAM"):
        harness.capture(session, "bad")


@pytest.mark.parametrize(
    "pointer_address,value",
    [(0x708D4, 0x23FFFF0), (DS_OBJECT, 0x23FFF00), (DS_OBJECT + 4, 0x23FFF00)],
)
def test_capture_refuses_crossing_ds_pointer_spans_before_dependent_reads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pointer_address: int, value: int
) -> None:
    save = _ds_save(3)
    memory = _memory(harness.DS, save)
    memory.extend(bytes(0x400000 - len(memory)))
    memory[pointer_address : pointer_address + 4] = value.to_bytes(4, "little")
    game = FakeGame(memory)
    reads: list[tuple[int, int]] = []

    def read(address: int, size: int) -> bytes:
        reads.append((address, size))
        return bytes(memory[address : address + size])

    monkeypatch.setattr(game, "read_memory", read)
    _use(monkeypatch, game)
    session = _session(tmp_path, "ds", save)
    with pytest.raises(RuntimeControlError, match="spans outside main RAM"):
        harness.capture(session, "bad-span")
    assert not any(address >= value - 0x2000000 for address, _size in reads)
    assert not (session.root / "captures" / "bad-span").exists()


def test_capture_accepts_ds_region_ending_at_ram_boundary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    save = _ds_save(3)
    memory = _memory(harness.DS, save)
    memory.extend(bytes(0x400000 - len(memory)))
    memory[DS_OBJECT : DS_OBJECT + 4] = (0x2400000 - 512).to_bytes(4, "little")
    memory[-512:] = bytes([0xA5]) * 512
    _use(monkeypatch, FakeGame(memory))
    session = _session(tmp_path, "ds", save)
    harness.capture(session, "last-span")
    assert (session.root / "captures" / "last-span" / "events.bin").read_bytes() == memory[-512:]


def test_where_refuses_ds_location_span_crossing_ram_boundary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    memory = bytearray(0x708D8)
    memory[0x708D4:0x708D8] = (0x23FFFF0).to_bytes(4, "little")
    _use(monkeypatch, FakeGame(memory))
    session = _session(tmp_path, "ds", _ds_save(3))
    with pytest.raises(RuntimeControlError, match="spans outside main RAM"):
        harness.where(session)


def test_freeze_keeps_only_a_new_game_write_of_the_selected_slot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = _session(tmp_path, "snes", _snes_save(254))
    game = FakeGame(bytearray(), save_file=session.save_file, written=_snes_save(255))
    _use(monkeypatch, game)
    first = harness.freeze(session, "first", 1)
    assert first["save_count"] == 255 and first["baseline"] == "input"
    assert game.calls == ["pause", "clear", "save_files"]
    assert Path(cast(str, first["inputs"])).is_file()
    with pytest.raises(SessionError, match="already used"):
        harness.freeze(session, "first", 1)
    with pytest.raises(SessionError, match="has not saved this slot"):
        harness.freeze(session, "stale", 1)
    game.written = _snes_save(0, gold=5)
    second = harness.freeze(session, "second", 1)
    assert second["baseline"] == "first" and second["save_count"] == 0
    game.written = _snes_save(1, other=9)
    with pytest.raises(SessionError, match=r"other slots changed: \[2\]"):
        harness.freeze(session, "third", 1)


def test_freeze_at_the_ds_save_count_cap_requires_a_rewritten_slot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = _session(tmp_path, "ds", _ds_save(99))
    game = FakeGame(bytearray(), save_file=session.save_file, written=_ds_save(99))
    _use(monkeypatch, game)
    with pytest.raises(SessionError, match="has not saved this slot"):
        harness.freeze(session, "unchanged", 1)
    game.written = _ds_save(99, gold=5)
    assert harness.freeze(session, "rewritten", 1)["save_count"] == 99


def test_freeze_rejects_invalid_or_unsettled_saves(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = _session(tmp_path, "ds", _ds_save(1))
    corrupt = bytearray(_ds_save(2))
    corrupt[ds.ds_abs(0, 0x100)] ^= 0xFF
    game = FakeGame(bytearray(), save_file=session.save_file, written=bytes(corrupt))
    _use(monkeypatch, game)
    with pytest.raises(SessionError, match="checksum is invalid"):
        harness.freeze(session, "corrupt", 1)

    def keep_writing(_seconds: float) -> None:
        session.save_file.write_bytes(_ds_save(9))

    monkeypatch.setattr(harness.time, "sleep", keep_writing)
    with pytest.raises(SessionError, match="still changing"):
        harness.freeze(session, "moving", 1)


def test_reload_starts_a_child_session_from_the_frozen_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    parent = _session(tmp_path, "snes", _snes_save(1))
    game = FakeGame(bytearray(), save_file=parent.save_file, written=_snes_save(2))
    _use(monkeypatch, game)
    frozen = harness.freeze(parent, "saved", 1)
    events: list[str] = []
    running: dict[str, object] = {"record": {"pid": 1}}

    def state(_session: Session) -> dict[str, object]:
        return running

    def stop(session: Session) -> None:
        events.append(f"stop {session.root.name}")

    def launch(session: Session) -> None:
        with pytest.raises(SessionError, match="another controller"), session_lock(session):
            pass
        events.append(f"launch {session.root.name}")

    def boot(session: Session, slot: int, _tokens: tuple[str, ...] | None) -> dict[str, object]:
        with pytest.raises(SessionError, match="another controller"), session_lock(session):
            pass
        return {"capture": "boot-0", "slot": slot, "passed": True}

    monkeypatch.setattr(harness, "process_state", state)
    monkeypatch.setattr(harness, "stop", stop)
    monkeypatch.setattr(harness, "launch", launch)
    monkeypatch.setattr(harness, "boot", boot)
    port_free = [True]

    def free(_port: int) -> bool:
        return port_free[0]

    monkeypatch.setattr(harness, "port_is_free", free)
    result = harness.reload(parent, "saved", tmp_path / "child", 1)
    assert events == ["stop session", "launch child"]
    assert result["session"] == str((tmp_path / "child").resolve())
    child = harness.load(tmp_path / "child")
    with session_lock(child):
        pass
    assert child.save_file.read_bytes() == _snes_save(2)
    assert child.record["parent"] == {
        "session": str(parent.root),
        "frozen": "saved",
        "sha256": frozen["sha256"],
    }
    assert "nav_rom" not in child.record
    running["record"] = None
    parent.record["nav_rom"] = str(tmp_path / "snes.sfc")
    harness.reload(parent, "saved", tmp_path / "child-2", 1)
    assert events[-1] == "launch child-2"
    assert harness.load(tmp_path / "child-2").record["nav_rom"] == str(tmp_path / "snes.sfc")
    # Another process holding the port refuses before any child directory exists.
    port_free[0] = False
    with pytest.raises(SessionError, match="no session created"):
        harness.reload(parent, "saved", tmp_path / "child-busy", 1)
    assert not (tmp_path / "child-busy").exists()
    (parent.root / "frozen" / "saved.srm").write_bytes(b"tampered")
    with pytest.raises(SessionError, match="no longer matches"):
        harness.reload(parent, "saved", tmp_path / "child-3", 1)


def test_reload_releases_child_lock_after_boot_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    parent = _session(tmp_path, "snes", _snes_save(1))
    game = FakeGame(bytearray(), save_file=parent.save_file, written=_snes_save(2))
    _use(monkeypatch, game)
    harness.freeze(parent, "saved", 1)

    def state(_session: Session) -> dict[str, object]:
        return {"record": None}

    def free(_port: int) -> bool:
        return True

    def launch(_session: Session) -> None:
        pass

    def fail_boot(
        session: Session, _slot: int, _tokens: tuple[str, ...] | None
    ) -> dict[str, object]:
        with pytest.raises(SessionError, match="another controller"), session_lock(session):
            pass
        raise SessionError("boot identity check failed")

    monkeypatch.setattr(harness, "process_state", state)
    monkeypatch.setattr(harness, "port_is_free", free)
    monkeypatch.setattr(harness, "launch", launch)
    monkeypatch.setattr(harness, "boot", fail_boot)
    with pytest.raises(SessionError, match="boot identity check failed"):
        harness.reload(parent, "saved", tmp_path / "child", 1)
    with session_lock(harness.load(tmp_path / "child")):
        pass


def test_load_rejects_unknown_platforms(tmp_path: Path) -> None:
    session = _session(tmp_path, "snes", _snes_save(1))
    record = json.loads((session.root / "session.json").read_text(encoding="utf-8"))
    (session.root / "session.json").write_text(
        json.dumps({**record, "platform": "gba"}), encoding="utf-8"
    )
    with pytest.raises(SessionError, match="unsupported platform"):
        harness.load(session.root)


def test_boot_can_replay_recorded_title_inputs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    save = _snes_save(3)
    session = _session(tmp_path, "snes", save)
    _use(monkeypatch, FakeGame(_memory(harness.SNES, save)))
    harness.boot(session, 1, ("none:7", "a:2"))
    capture = json.loads(
        (session.root / "captures" / "boot-0" / "capture.json").read_text(encoding="utf-8")
    )
    assert capture["frame"] == 9


@pytest.mark.parametrize("name,build", [("snes", _snes_save), ("ds", _ds_save)])
def test_where_reads_map_tuple_and_field_position(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str, build: Callable[[int], bytes]
) -> None:
    platform = harness.PLATFORMS[name]
    memory = _memory(platform, build(1))
    if name == "snes":
        memory[0x100:0x106] = bytes([0xF1, 0x01, 35, 36, 1, 0])
        memory[0x197] = 4
        memory[0x1804:0x1806] = (19 * 256 + 128).to_bytes(2, "little")
        memory[0x1884:0x1886] = (46 * 256).to_bytes(2, "little")
    else:
        memory[DS_OBJECT + 0x18 : DS_OBJECT + 0x1D] = bytes([0x77, 0x00, 19, 45, 0])
        memory[0x7213A] = 2
        memory[0x745DC + 0x58 + 0x26 : 0x745DC + 0x58 + 0x2A] = bytes([128, 19, 0, 46])
        memory.extend(bytes(0x1DEE10 - len(memory)))
        memory[0x1DE283:0x1DE287] = (46 * 8 | 37 * 8 << 16).to_bytes(4, "little")
        memory[0x1DEE04:0x1DEE06] = b"\x00\x00"  # the moving member record is not read
    session = _session(tmp_path, name, build(1))
    _use(monkeypatch, FakeGame(memory))
    result = harness.where(session)
    assert result["field_xy"] == [19.5, 46.0]
    assert result["world_xy"] == ([35.0, 36.0] if name == "snes" else [46.0, 37.0])
    assert result["map"] == ("0x1f1" if name == "snes" else "0x77")
    assert result["tuple"] == ([35, 36, 1, 0] if name == "snes" else [19, 45, 0])
    if name == "ds":  # not filled in yet (just after arrival) or on a field map
        memory[0x1DE283:0x1DE287] = bytes(4)
        assert harness.where(session)["world_xy"] is None


@pytest.mark.parametrize("actor", [0, 3])
def test_where_follows_ds_leader_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, actor: int
) -> None:
    save = _ds_save(1)
    memory = _memory(harness.DS, save)
    memory.extend(bytes(0x1DEE10 - len(memory)))
    memory[DS_OBJECT + 0x18 : DS_OBJECT + 0x1D] = bytes([0x77, 0x00, 19, 45, 0])
    memory[0x7213A] = 2
    memory[0x745DC + 0x58 + 0x26 : 0x745DC + 0x58 + 0x2A] = bytes([0, 255, 0, 255])
    leader_xy = 0x745DC + 0x58 * actor + 0x26
    memory[leader_xy : leader_xy + 4] = bytes([128, 8, 255, 5])
    memory[0x1DE283:0x1DE287] = (46 * 8 | 37 * 8 << 16).to_bytes(4, "little")
    session = _session(tmp_path, "ds", save)
    _use(monkeypatch, FakeGame(memory))

    before = harness.where(session)
    assert before["field_xy"] == [255.0, 255.0]
    memory[0x7213A] = 2 * actor
    after = harness.where(session)
    assert after["field_xy"] == [8.5, 5 + 255 / 256]
    assert after["map"] == before["map"] == "0x77"
    assert after["tuple"] == before["tuple"] == [19, 45, 0]
    assert after["world_xy"] == before["world_xy"] == [46.0, 37.0]
