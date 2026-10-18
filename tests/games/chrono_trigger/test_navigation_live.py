from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import cast

import pytest

from saveconv.core.retroarch import StepResult
from saveconv.core.retroarch_session import BUTTONS, Session
from saveconv.games.chrono_trigger import runtime_harness as harness
from saveconv.games.chrono_trigger.navigation import live, walk
from saveconv.games.chrono_trigger.navigation import route as route_module
from saveconv.games.chrono_trigger.navigation.field import Grid, canon
from saveconv.games.chrono_trigger.navigation.rom import SCRIPT_EXIT, Exit, NavigationError, Planes
from saveconv.games.chrono_trigger.navigation.world import BLOCKS_SIZE, PROPS_SIZE
from saveconv.games.chrono_trigger.navigation.world_live import WorldExitSnapshot

SLOPES = bytes(66)
TILES = {".": 1, "#": 0, "E": 1, "F": 1, "D": 0}


def grid_from(rows: list[str], speed: int = 0x10) -> Grid:
    """16x16 map: '.' floor, '#' wall, 'E'/'F' exits 0/1, 'D' a closed door (a wall)."""
    p1, blk = bytearray(0x1000), bytearray(0x1000)
    for row in range(16):
        blk[row * 256 + 0x80 : row * 256 + 0x100] = b"\x80" * 0x80
    for ty, line in enumerate(rows):
        for tx, char in enumerate(line):
            blk[ty * 256 + tx + 0x40] = TILES[char]
            if char in "EF":
                blk[ty * 256 + tx + 0x80] = "EF".index(char)
    return Grid(15, 15, bytes(p1), bytes(blk), SLOPES, speed=speed)


def opened(grid: Grid, tile: tuple[int, int]) -> Grid:
    blk = bytearray(grid.blk)
    blk[tile[1] * 256 + tile[0] + 0x40] = 1
    return replace(grid, blk=bytes(blk))


ROOM = [
    "################",
    "#......#.......#",
    "#......#.......#",
    "#..............#",
    "#......#.......#",
    "#......#.......E",
    "################",
]
HALL = ["################", "#.............E#", "################"]
DEST = ["################", "#..............#", "#..............#", "################"]
DOOR = ["################", "#....D........E#", "################"]
SEALED = ["#####", "#...#", "#####"]
WORLD = 0x1F0
DS_GAME = 0x100000  # the fake DS game object (pointer at 0x708D4); location at +0x18
DS_LEVEL_BASE = 0x1B0000


@dataclass
class FakeEmu:
    """A paused core whose leader moves by the collision model itself."""

    ds: bool
    grids: dict[int, Grid]
    field_exits: dict[tuple[int, int], tuple[int, int, int]] = field(
        default_factory=dict[tuple[int, int], tuple[int, int, int]]
    )
    world_exits: dict[tuple[int, int], tuple[int, int, int]] = field(
        default_factory=dict[tuple[int, int], tuple[int, int, int]]
    )
    world_flags: tuple[bool, ...] | None = None
    world_matches: dict[tuple[int, int], int] = field(default_factory=dict[tuple[int, int], int])
    doors: set[tuple[int, int]] = field(default_factory=set[tuple[int, int]])
    hooks: list[Callable[[FakeEmu], None]] = field(
        default_factory=list[Callable[["FakeEmu"], None]]
    )
    memory: bytearray = field(default_factory=lambda: bytearray(0x1E0000))
    frame: int = 0
    frozen: bool = False
    accept_a: bool = True
    world_fade: int = 6  # frames from A to the field map
    pending: tuple[int, int, int] | None = None
    delay: int = 0
    world_frames: int = 0
    last_frames: int = 0
    dropped: int = 0  # walking frames the game swallows (input lag the model misses)
    world_planes: tuple[bytes, bytes] = (bytes(BLOCKS_SIZE), bytes(PROPS_SIZE))
    opening: tuple[int, int] | None = None

    def __post_init__(self) -> None:
        if self.ds:
            self.put(0x708D4, (0x2000000 + DS_GAME).to_bytes(4, "little"))
            self.put(live.DS_WALK_LEVEL_POINTER, (0x2000000 + DS_LEVEL_BASE).to_bytes(4, "little"))
            self.put(DS_LEVEL_BASE + live.DS_WALK_LEVEL_OFFSET, b"\x01")

    @property
    def layout(self) -> live.Layout:
        return live.DS if self.ds else live.SNES

    def status(self, *, timeout: float | None = None) -> str:
        return f"GET_STATUS PAUSED core,game,frame={self.frame}"

    def read_memory(self, address: int, size: int) -> bytes:
        assert size <= 2048
        return bytes(self.memory[address : address + size])

    def put(self, address: int, data: bytes) -> None:
        self.memory[address : address + len(data)] = data

    def word(self, address: int) -> int:
        return int.from_bytes(self.memory[address : address + 2], "little")

    @property
    def map_address(self) -> int:
        return DS_GAME + 0x18 if self.ds else live.SNES.map_word

    @property
    def map_id(self) -> int:
        return self.word(self.map_address)

    def enter(self, map_id: int, tx: int, ty: int) -> None:
        self.put(self.map_address, map_id.to_bytes(2, "little") + bytes([tx, ty]))
        if map_id >= WORLD:  # the world buffers share memory with the field planes
            self.put(self.layout.world_blocks, self.world_planes[0])
            self.put(self.layout.world_props, self.world_planes[1])
            self.put(self.layout.world_xy, (tx * 8).to_bytes(2, "little"))
            self.put(self.layout.world_xy + 2, (ty * 8).to_bytes(2, "little"))
            self.put(self.layout.world_trigger, b"\xff\xff")
            return
        self.write_grid(self.grids[map_id])
        self.place(*canon(tx, ty))
        self.put(live.SNES_WALK_LEVEL, b"\x01")

    def write_grid(self, grid: Grid) -> None:
        self.put(self.layout.masks, bytes([grid.mask_x, grid.mask_y]))
        for row in range(16):
            base = row * 256
            self.put(self.layout.tile_rows + base + 0xC0, grid.p1[base : base + 64])
            self.put(self.layout.block_rows + base, grid.blk[base : base + 256])

    def place(self, x: int, y: int) -> None:
        address = live.DS_ACTORS + live.DS_ACTOR_XY if self.ds else live.SNES_OBJECT_X
        self.put(address, x.to_bytes(2, "little"))
        address = address + 2 if self.ds else live.SNES_OBJECT_Y
        self.put(address, y.to_bytes(2, "little"))

    def position(self) -> tuple[int, int]:
        if self.ds:
            base = live.DS_ACTORS + live.DS_ACTOR_XY
            return self.word(base), self.word(base + 2)
        return self.word(live.SNES_OBJECT_X), self.word(live.SNES_OBJECT_Y)

    def step(self, mask: int, frames: int, *, timeout: float = 30.0) -> StepResult:
        self.frame += frames
        self.last_frames = frames
        self.world_frames = 0
        dx = (1 if mask & BUTTONS["right"] else 0) - (1 if mask & BUTTONS["left"] else 0)
        dy = (1 if mask & BUTTONS["down"] else 0) - (1 if mask & BUTTONS["up"] else 0)
        for _ in range(frames):
            self.tick(mask, dx, dy)
        if self.opening is not None:  # the door event runs after the push
            self.grids[self.map_id] = opened(self.grids[self.map_id], self.opening)
            self.write_grid(self.grids[self.map_id])
            self.opening = None
        for hook in self.hooks:
            hook(self)
        return StepResult(frames, mask, self.status(), 0.0)

    def tick(self, mask: int, dx: int, dy: int) -> None:
        if self.pending is not None:
            self.delay -= 1
            if self.delay <= 0:
                self.enter(*self.pending)
                self.pending = None
            return
        if self.map_id >= WORLD:
            self.world_tick(mask, dx, dy)
        elif not self.frozen and (dx or dy):
            self.field_tick(dx, dy)

    def field_tick(self, dx: int, dy: int) -> None:
        if self.dropped:
            self.dropped -= 1
            return
        grid = self.grids[self.map_id]
        x, y = self.position()
        moved = grid.frame(x, y, dx, dy, 1)
        if moved is None:
            self.push((x >> 8) + dx, (y >> 8) + dy)
            return
        self.place(moved[0], moved[1])
        index = grid.exit_at(moved[0] >> 8, moved[1] >> 8)
        if index is not None:
            self.pending, self.delay = self.field_exits[(self.map_id, index)], 6

    def push(self, tx: int, ty: int) -> None:
        """A door opens when the leader walks into it."""
        if (tx, ty) in self.doors:
            self.doors.discard((tx, ty))
            self.opening = (tx, ty)

    def world_tile(self) -> tuple[int, int]:
        return self.word(self.layout.world_xy) >> 3, self.word(self.layout.world_xy + 2) >> 3

    def world_tick(self, mask: int, dx: int, dy: int) -> None:
        tile = self.world_tile()
        if mask & BUTTONS["a"] and self.accept_a and self.word(self.layout.world_trigger) != 0xFFFF:
            self.pending, self.delay = self.world_exits[tile], self.world_fade
            return
        if self.frozen or not (dx or dy):
            return
        self.world_frames += 1
        if self.world_frames % 8:
            return
        tile = (tile[0] + dx, tile[1] + dy)
        self.put(self.map_address + 2, bytes(tile))
        self.put(self.layout.world_xy, (tile[0] * 8).to_bytes(2, "little"))
        self.put(self.layout.world_xy + 2, (tile[1] * 8).to_bytes(2, "little"))
        trigger = self.world_matches.get(tile, 0) if tile in self.world_exits else 0xFFFF
        self.put(self.layout.world_trigger, trigger.to_bytes(2, "little"))


def _session(tmp_path: Path, platform: str) -> Session:
    tmp_path.mkdir(parents=True, exist_ok=True)
    for name in ("retroarch", "core", "rom", "save"):
        (tmp_path / name).write_bytes(name.encode())
    return harness.new_session(
        tmp_path / "session",
        platform=platform,
        port=55000,
        executable=tmp_path / "retroarch",
        core=tmp_path / "core",
        rom=tmp_path / "rom",
        save=tmp_path / "save",
    )


def _driver(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, emu: FakeEmu
) -> tuple[live.Driver, Session]:
    session = _session(tmp_path, "ds" if emu.ds else "snes")

    def use(_session: Session) -> FakeEmu:
        return emu

    def snapshot(
        _driver: live.Driver, world: int, _references: tuple[bytes, ...]
    ) -> WorldExitSnapshot:
        if emu.map_id != world:
            raise NavigationError("world snapshot changed map")
        flags = emu.world_flags
        if flags is None:
            flags = tuple(exit_.enabled for exit_ in EXITS[world])
        return WorldExitSnapshot(flags, emu.word(emu.layout.world_trigger), 8 if emu.ds else 7)

    monkeypatch.setattr(Session, "client", use)
    monkeypatch.setattr(walk, "read_world_exits", snapshot)
    monkeypatch.setattr(route_module, "read_world_exits", snapshot)
    return live.Driver(session, SLOPES), session


def _emu(rows: list[str], ds: bool = False, start: tuple[int, int] = (1, 1)) -> FakeEmu:
    emu = FakeEmu(ds, {0x10: grid_from(rows, 0x20 if ds else 0x10)})
    emu.enter(0x10, *start)
    return emu


def test_direction_tokens_combine_vertical_then_horizontal() -> None:
    assert [walk.direction(0, -1), walk.direction(1, 1), walk.direction(-1, 0)] == [
        "up",
        "down+right",
        "left",
    ]


@pytest.mark.parametrize("ds", [False, True])
def test_nav_walks_to_the_goal_with_logged_frame_exact_steps(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ds: bool
) -> None:
    emu = _emu(ROOM, ds)
    driver, session = _driver(tmp_path, monkeypatch, emu)
    result = walk.navigate(driver, (10, 1))
    assert result["result"] == "arrived" and result["tile"] == [10, 1]
    assert result["map"] == "0x10" and result["level"] == 1
    rows = [json.loads(line) for line in session.actions.read_text(encoding="utf-8").splitlines()]
    logged = [row["token"] for row in rows if row["event"] == "step"]
    assert logged == result["inputs"]
    assert ("none:1" in logged) is ds


def test_a_run_that_ends_short_of_the_goal_is_replanned(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _emu(ROOM)
    emu.dropped = 1
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = walk.navigate(driver, (5, 1))
    assert result["result"] == "arrived" and result["replans"] == 1


def test_dry_run_plans_without_pressing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    emu = _emu(ROOM)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = walk.navigate(driver, (10, 1), dry_run=True)
    assert result["result"] == "planned" and result["runs"] and emu.frame == 0


@pytest.mark.parametrize("command", ["nav", "route"])
@pytest.mark.parametrize("dry_run", [False, True])
def test_ds_navigation_refuses_active_battle_before_input_even_at_goal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str, dry_run: bool
) -> None:
    emu = _emu(ROOM, ds=True)
    emu.put(live.DS_BATTLE_ACTIVE, b"\x01")
    driver, session = _driver(tmp_path, monkeypatch, emu)
    actions = session.actions.read_bytes()
    with pytest.raises(NavigationError, match="DS battle is active"):
        if command == "nav":
            walk.navigate(driver, (1, 1), dry_run=dry_run)
        else:
            route_module.Router(driver, b"").route(0x10, dry_run=dry_run)
    assert emu.frame == 0 and driver.log == []
    assert session.actions.read_bytes() == actions


@pytest.mark.parametrize("phase", ["settle", "walk"])
def test_ds_route_stops_input_when_a_battle_starts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, phase: str
) -> None:
    _tables(monkeypatch)
    emu = _emu(ROOM, ds=True)
    before = emu.position()

    def battle(fake: FakeEmu) -> None:
        if phase == "settle" or fake.position() != before:
            fake.put(live.DS_BATTLE_ACTIVE, b"\x01")

    emu.hooks.append(battle)
    driver, session = _driver(tmp_path, monkeypatch, emu)
    with pytest.raises(NavigationError, match="DS battle is active"):
        route_module.Router(driver, b"").route(0x12)
    if phase == "settle":
        assert driver.log == ["none:4"] and emu.position() == before
    else:
        assert emu.position() != before and not driver.log[-1].startswith("none")
    assert emu.frame == sum(int(token.split(":")[1]) for token in driver.log)
    rows = [json.loads(line) for line in session.actions.read_text(encoding="utf-8").splitlines()]
    assert [row["token"] for row in rows if row["event"] == "step"] == driver.log


def test_adjacent_walks_beside_the_target_and_faces_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _emu(ROOM)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = walk.navigate(driver, (5, 1), adjacent=True)
    assert result["result"] == "arrived" and result["tile"] == [4, 1]
    assert driver.log[-1] == "right:2"


def test_walking_into_an_exit_rectangle_takes_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _emu(ROOM)
    emu.grids[0x11] = grid_from(HALL)
    emu.field_exits[(0x10, 0)] = (0x11, 2, 1)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = walk.navigate(driver, (15, 4), size=(1, 2))
    assert result["result"] == "exit-taken" and result["map"] == "0x11"
    assert result["tile"] == [2, 1]


def test_an_unplanned_exit_on_the_way_is_a_teleport(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _emu(ROOM)
    emu.field_exits[(0x10, 0)] = (0x10, 10, 3)

    def conveyor(fake: FakeEmu) -> None:  # forced movement the model does not know
        if fake.frame > 4 and not fired:
            fired.append(True)
            fake.place(*canon(15, 5))
            fake.pending, fake.delay = (0x10, 10, 3), 6

    fired: list[bool] = []

    emu.hooks.append(conveyor)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = walk.FieldWalk(driver, (5, 1)).run()
    assert result["result"] == "teleport" and result["tile"] == [10, 3]


def test_a_battle_or_cutscene_map_change_stops_the_walk(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _emu(ROOM)
    emu.grids[0x11] = grid_from(DEST)

    def battle(fake: FakeEmu) -> None:
        if fake.frame > 20 and fake.map_id == 0x10:
            fake.enter(0x11, 3, 1)

    emu.hooks.append(battle)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    assert walk.navigate(driver, (10, 1))["result"] == "map-change"


def test_a_leader_that_never_moves_is_reported_stopped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _emu(ROOM)
    emu.frozen = True
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = walk.navigate(driver, (10, 1))
    assert result["result"] == "stopped" and "dialogue" in str(result["hint"])
    emu2 = _emu(ROOM)
    emu2.frozen = True
    driver2, _ = _driver(tmp_path / "second", monkeypatch, emu2)
    assert walk.navigate(driver2, (10, 1), max_replans=0)["result"] == "stuck"


def test_a_stall_followed_by_a_map_change_reports_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _emu(ROOM)
    emu.frozen = True
    emu.grids[0x11] = grid_from(DEST)

    def transition(fake: FakeEmu) -> None:
        if fake.last_frames == 30:  # during the wait after a stall
            fake.enter(0x11, 3, 1)

    emu.hooks.append(transition)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    assert walk.navigate(driver, (10, 1))["result"] == "map-change"


def test_a_one_frame_move_ignored_after_arrival_waits_out_the_input_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DS arrival in 0x70 beside its exit: right:1 taps during the lock never moved."""
    emu = _emu(ROOM, ds=True)
    emu.place(0xEF0, canon(14, 5)[1])
    emu.frozen = True

    def unlock(fake: FakeEmu) -> None:
        if fake.frame > 30:
            fake.frozen = False

    emu.hooks.append(unlock)
    emu.grids[0x11] = grid_from(HALL, 0x20)
    emu.field_exits[(0x10, 0)] = (0x11, 2, 1)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = walk.navigate(driver, (15, 5))
    assert result["result"] == "exit-taken" and "none:30" in driver.log


def test_a_battle_that_clears_the_planes_is_not_reported_unreachable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Truce Canyon's ambush: the party stops and the battle zeroes the collision planes."""
    emu = _emu(ROOM)

    def battle(fake: FakeEmu) -> None:
        if fake.frame > 4 and not fake.frozen:
            fake.frozen = True
            fake.write_grid(Grid(15, 15, bytes(0x1000), bytes(0x1000), SLOPES))

    emu.hooks.append(battle)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = walk.navigate(driver, (10, 1))
    assert result["result"] == "stopped" and result["hint"] == walk.CLEARED_HINT


def test_unreachable_goals_are_reported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    emu = _emu(SEALED)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    assert walk.navigate(driver, (10, 10))["result"] == "unreachable"


def test_a_closed_door_is_pushed_open(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    emu = _emu(DOOR)
    emu.doors.add((5, 1))
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = walk.navigate(driver, (9, 1))
    assert result["result"] == "arrived" and result["replans"] == 1


def test_a_locked_door_is_given_up_after_two_failed_pushes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _emu(DOOR)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = walk.navigate(driver, (9, 1))
    assert result["result"] == "unreachable", result


def _snes_object(emu: FakeEmu, tile: tuple[int, int]) -> None:
    emu.put(live.SNES_OBJECT_COUNT, b"\x02")
    emu.put(live.SNES_LEADER_SLOT, bytes([0, 0, 0x20, 0, 0x22]))
    emu.put(0xF02, b"\x01")
    emu.put(0x1B03, b"\x01")
    x, y = canon(*tile)
    emu.put(live.SNES_OBJECT_X + 2, x.to_bytes(2, "little"))
    emu.put(live.SNES_OBJECT_Y + 2, y.to_bytes(2, "little"))
    emu.put(0xF04, b"\x01")  # object 2 is drawn but not solid


def test_objects_are_solid_and_a_blocked_passage_is_waited_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _emu(HALL)
    _snes_object(emu, (5, 1))
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    assert driver.grid().objects == (canon(5, 1),)
    emu.place(*canon(5, 1))  # an object on the leader's exact spot cannot block it
    assert driver.grid().objects == ()
    emu.place(*canon(1, 1))

    def npc_leaves(fake: FakeEmu) -> None:
        if fake.frame > 4:
            fake.put(0xF02, b"\x00")

    emu.hooks.append(npc_leaves)
    result = walk.navigate(driver, (9, 1))
    assert result["result"] == "arrived" and "none:45" in driver.log
    emu.hooks.clear()
    _snes_object(emu, (11, 1))
    assert walk.navigate(driver, (13, 1), max_replans=0)["result"] == "unreachable"


def test_dry_run_does_not_wait_for_a_blocking_object(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _emu(HALL)
    _snes_object(emu, (5, 1))
    driver, session = _driver(tmp_path, monkeypatch, emu)
    actions, memory = session.actions.read_bytes(), bytes(emu.memory)

    result = walk.navigate(driver, (9, 1), dry_run=True)

    assert result["result"] == "unreachable"
    assert emu.frame == 0 and driver.log == []
    assert session.actions.read_bytes() == actions and bytes(emu.memory) == memory


def test_ds_grid_defaults_masks_and_ignores_chests(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _emu(ROOM, ds=True)
    emu.put(live.DS.masks, b"\x00\x00")
    emu.put(live.DS.block_rows + 0xC0 + 3, b"\x00")
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    grid = driver.grid()
    assert (grid.mask_x, grid.mask_y, grid.speed) == (0x3F, 0x3F, 0x20)
    assert not grid.hard_block(0x380, 0x80) and grid.objects == ()


@pytest.mark.parametrize("level", [0, 1, 2, 3, 0xFE])
def test_ds_state_reads_native_retained_level_independent_of_terrain(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, level: int
) -> None:
    emu = _emu(ROOM, ds=True)
    emu.put(live.DS.block_rows + 256 + 1 + 0x40, b"\x02")
    emu.put(DS_LEVEL_BASE + live.DS_WALK_LEVEL_OFFSET, bytes([level]))
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    assert driver.state()[3] == level
    emu.place(0xFF00, 0xFF00)
    assert driver.state()[3] == level


def test_ds_state_follows_relocated_level_pointer_and_refreshes_each_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _emu(ROOM, ds=True)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    assert driver.state()[3] == 1
    base = 0x180000
    emu.put(live.DS_WALK_LEVEL_POINTER, (0x2000000 + base).to_bytes(4, "little"))
    emu.put(base + live.DS_WALK_LEVEL_OFFSET, b"\x03")
    assert driver.state()[3] == 3
    emu.put(base + live.DS_WALK_LEVEL_OFFSET, b"\x02")
    assert driver.state()[3] == 2


@pytest.mark.parametrize("pointer", [0, 0x1FFFFFF, 0x21B0001, 0x23FFFFC, 0x2400000])
def test_ds_level_refuses_invalid_pointer_without_pointed_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pointer: int
) -> None:
    emu = _emu(ROOM, ds=True)
    emu.put(live.DS_WALK_LEVEL_POINTER, pointer.to_bytes(4, "little"))
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    reads: list[tuple[int, int]] = []
    original = driver.read

    def record(address: int, size: int) -> bytes:
        reads.append((address, size))
        return original(address, size)

    monkeypatch.setattr(driver, "read", record)
    with pytest.raises(NavigationError, match="walk level pointer"):
        driver.state()
    assert reads[-1] == (live.DS_WALK_LEVEL_POINTER, 4)
    assert len(reads) == 5


@pytest.mark.parametrize("short_pointer", [True, False])
def test_ds_level_refuses_incomplete_reads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, short_pointer: bool
) -> None:
    emu = _emu(ROOM, ds=True)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    reads: list[tuple[int, int]] = []
    original = driver.read

    def incomplete(address: int, size: int) -> bytes:
        reads.append((address, size))
        raw = original(address, size)
        target = (
            live.DS_WALK_LEVEL_POINTER
            if short_pointer
            else DS_LEVEL_BASE + live.DS_WALK_LEVEL_OFFSET
        )
        return raw[:-1] if address == target else raw

    monkeypatch.setattr(driver, "read", incomplete)
    with pytest.raises(NavigationError, match=r"walk level.*incomplete"):
        driver.state()
    assert len(reads) == (5 if short_pointer else 6)


def test_ds_map_and_tuple_come_from_the_game_object_not_the_stale_mirror(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Waking upstairs in the Truce inn (0x75) left the 1DE100 mirror on 0x74 (14, 28)."""
    emu = _emu(ROOM, ds=True, start=(3, 3))
    emu.put(0x1DE100, bytes([0x74, 0, 14, 28]))
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    assert driver.map_id() == 0x10 and driver.arrival_tile() == (3, 3)


@pytest.mark.parametrize(
    "raw_pointer",
    [
        b"",
        b"\x00" * 3,
        (0x1FFFFFF).to_bytes(4, "little"),
        (0x2400000).to_bytes(4, "little"),
        (0x23FFFE7).to_bytes(4, "little"),
    ],
)
@pytest.mark.parametrize("read_location", [live.Driver.map_id, live.Driver.arrival_tile])
def test_ds_location_refuses_invalid_pointer_before_dependent_read(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    raw_pointer: bytes,
    read_location: Callable[[live.Driver], object],
) -> None:
    driver, _ = _driver(tmp_path, monkeypatch, _emu(ROOM, ds=True))
    reads: list[tuple[int, int]] = []

    def pointer_only(address: int, size: int) -> bytes:
        reads.append((address, size))
        assert (address, size) == (live.DS.location_base, 4)
        return raw_pointer

    monkeypatch.setattr(driver, "read", pointer_only)
    with pytest.raises(NavigationError, match="location pointer"):
        read_location(driver)
    assert reads == [(live.DS.location_base, 4)]


def test_ds_location_accepts_complete_span_at_ram_end_and_refreshes_pointer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    driver, _ = _driver(tmp_path, monkeypatch, _emu(ROOM, ds=True))
    pointer = harness.DS_POINTER_WINDOW.stop - live.DS.map_word - 4
    reads: list[tuple[int, int]] = []

    def location(address: int, size: int) -> bytes:
        reads.append((address, size))
        if address == live.DS.location_base:
            return pointer.to_bytes(4, "little")
        offset = pointer - harness.DS_POINTER_WINDOW.start + live.DS.map_word
        assert address in (offset, offset + 2)
        return b"\xf1\x01" if address == offset else b"\x1f\x5f"

    monkeypatch.setattr(driver, "read", location)
    assert driver.map_id() == 0x1F1
    assert driver.arrival_tile() == (31, 95)
    pointer = harness.DS_POINTER_WINDOW.start
    assert driver.arrival_tile() == (31, 95)
    assert reads[4:] == [(live.DS.location_base, 4), (live.DS.map_word + 2, 2)]


def test_settle_waits_out_transitions_and_gives_up(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _emu(ROOM)
    emu.place(0xFF00, 0xFF00)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    assert walk.settle(driver, limit=8)[1] == 0xFF00
    emu.place(*canon(3, 3))
    emu.put(live.SNES.map_word + 2, bytes([9, 9]))  # arrival tuple disagrees
    assert walk.settle(driver, limit=40, leaving=(0x11, 0, 0))[1:3] == canon(3, 3)
    blk = bytearray(emu.grids[0x10].blk)
    blk[3 * 256 + 3 + 0x40] = 0
    emu.write_grid(replace(emu.grids[0x10], blk=bytes(blk)))
    assert walk.settle(driver, limit=12)[1:3] == canon(3, 3)


def _world_emu(ds: bool, start: tuple[int, int] = (20, 20)) -> FakeEmu:
    emu = FakeEmu(ds, {0x12: grid_from(DEST, 0x20 if ds else 0x10)})
    emu.world_exits[(31, 20 if ds else 21)] = (0x12, 2, 2)
    emu.enter(WORLD, *start)
    return emu


def test_settle_on_a_world_map_waits_for_the_arrival_tile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DS reached world (50, 38) from 0x74 while the world position still read (51, 38),
    and from 0x70 while the world buffers still held the canyon's planes."""
    emu = _world_emu(True, start=(51, 38))
    emu.put(emu.map_address + 2, bytes([50, 38]))
    emu.put(emu.layout.world_props, b"\x11" * PROPS_SIZE)

    def placed(fake: FakeEmu) -> None:
        if fake.frame > 100:
            fake.put(fake.layout.world_xy, (50 * 8).to_bytes(2, "little"))
        if fake.frame > 140:
            fake.put(fake.layout.world_props, fake.world_planes[1])

    emu.hooks.append(placed)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    assert walk.settle(driver, leaving=(0x74, 0, 0)) == (WORLD, 50 << 8, 38 << 8, 0)
    assert emu.frame > 140


@pytest.mark.parametrize("ds", [False, True])
def test_world_nav_walks_onto_an_exit_and_enters_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ds: bool
) -> None:
    emu = _world_emu(ds)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    assert driver.world_position_valid(160, 160) and not driver.world_position_valid(0, 5)
    result = walk.world_nav(driver, (30, 20, 2, 2), enter=True, entry=walk.WorldEntry(WORLD, 0, ()))
    assert result["result"] == "map-change" and result["map"] == "0x12"
    assert "a:6" in driver.log


def test_world_exit_needs_a_completed_step_to_register(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _world_emu(False, start=(31, 21))
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = walk.world_nav(driver, (30, 20, 2, 2), enter=True, entry=walk.WorldEntry(WORLD, 0, ()))
    assert result["result"] == "map-change"
    assert driver.log[:5] == ["none:8", "right:8", "none:8", "left:8", "none:8"]


def _block_world(emu: FakeEmu, blocks: list[tuple[int, int]]) -> None:
    props, grid = bytearray(PROPS_SIZE), bytearray(BLOCKS_SIZE)
    props[2] = props[3] = 0x33
    for bx, by in blocks:
        grid[by * 0x60 + bx] = 1
    emu.world_planes = (bytes(grid), bytes(props))
    emu.put(emu.layout.world_blocks, emu.world_planes[0])
    emu.put(emu.layout.world_props, emu.world_planes[1])


def test_stepping_off_an_exit_uses_the_first_free_direction(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _world_emu(False, start=(31, 21))
    _block_world(emu, [(16, 10)])  # stepping right from (31, 21) is blocked
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    assert (
        walk.world_nav(driver, (30, 20, 2, 2), enter=True, entry=walk.WorldEntry(WORLD, 0, ()))[
            "result"
        ]
        == "map-change"
    )
    assert driver.log[1:5] == ["left:8", "none:8", "right:8", "none:8"]
    boxed = _world_emu(False, start=(31, 21))
    _block_world(boxed, [(14, 10), (15, 10), (16, 10), (15, 9)])
    driver, _ = _driver(tmp_path / "boxed", monkeypatch, boxed)
    assert (
        walk.world_nav(driver, (30, 20, 2, 2), enter=True, entry=walk.WorldEntry(WORLD, 0, ()))[
            "result"
        ]
        == "no-entry"
    )


def test_a_slow_fade_after_a_long_world_walk_gets_one_confirm(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _world_emu(False, start=(20, 21))
    emu.world_fade = 60
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = walk.world_nav(driver, (30, 20, 2, 2), enter=True, entry=walk.WorldEntry(WORLD, 0, ()))
    assert result["result"] == "map-change" and result["map"] == "0x12"
    assert driver.log.count("a:6") == 1


def test_route_to_a_world_tile_walks_the_world(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _tables(monkeypatch)
    driver, _ = _driver(tmp_path, monkeypatch, _world_emu(False))
    result = route_module.Router(driver, b"").route(WORLD, tile=(24, 22))
    nav = cast(dict[str, object], result["nav"])
    assert result["result"] == "arrived" and nav["result"] == "arrived"
    assert nav["tile"] == [24, 22]


def test_route_to_a_cut_off_world_tile_goes_through_a_connecting_room(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Like world (35, 30) north of Guardia Forest: same map, reached only via a room."""
    _tables(monkeypatch)
    monkeypatch.setitem(EXITS, WORLD, (Exit(30, 20, 2, 2, 0x11, 1, 1),))
    monkeypatch.setitem(EXITS, 0x11, (Exit(14, 1, 1, 1, WORLD, 46, 20),))
    emu = _world_emu(False)
    _block_world(emu, [(bx, by) for bx in (20, 30) for by in range(0x40)])  # x 40-41, 60-61
    emu.world_exits = {(31, 21): (0x11, 1, 1)}
    emu.grids[0x11] = grid_from(HALL)
    emu.field_exits[(0x11, 0)] = (WORLD, 46, 20)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = route_module.Router(driver, b"").route(WORLD, tile=(50, 20))
    hops = cast(list[dict[str, object]], result["hops"])
    assert hops[0]["chain"] == ["0x1f0#0->0x11(1,1)", "0x11#0->0x1f0(46,20)"]
    nav = cast(dict[str, object], result["nav"])
    assert nav["result"] == "arrived" and nav["tile"] == [50, 20]


def test_world_nav_reports_no_entry_when_a_is_ignored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _world_emu(False)
    emu.accept_a = False
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = walk.world_nav(driver, (30, 20, 2, 2), enter=True, entry=walk.WorldEntry(WORLD, 0, ()))
    assert result["result"] == "no-entry"


def test_world_walks_stop_on_map_changes_and_stalls(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _world_emu(False)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    assert walk.navigate(driver, (24, 22))["result"] == "arrived"
    dry = walk.navigate(driver, (26, 22), dry_run=True)
    assert dry == {"result": "planned", "tile": [24, 22], "runs": ["right:16"]}
    emu.frozen = True
    assert walk.walk_world(driver, {(26, 22)}, WORLD)[0] == "stuck"
    emu.frozen = False

    def warp(fake: FakeEmu) -> None:
        fake.enter(0x12, 2, 2)

    emu.hooks.append(warp)
    assert walk.walk_world(driver, {(40, 22)}, WORLD)[0] == "map-change"
    assert walk.walk_world(driver, {(40, 22)}, WORLD)[0] == "map-change"
    emu.hooks.clear()
    emu.enter(WORLD, 20, 20)
    emu.hooks.append(warp)
    result = walk.world_nav(driver, (30, 20, 2, 2), enter=True, entry=walk.WorldEntry(WORLD, 0, ()))
    assert result["result"] == "map-change" and result["map"] == "0x12"


def test_world_unreachable_targets(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    emu = _world_emu(False)
    props = bytearray(PROPS_SIZE)
    props[2] = props[3] = 0x33
    emu.put(live.SNES.world_props, bytes(props))
    blocks = bytearray(BLOCKS_SIZE)
    for by in range(0x40):
        blocks[by * 0x60 + 20] = blocks[by * 0x60 + 30] = 1
    emu.put(live.SNES.world_blocks, bytes(blocks))
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    assert walk.navigate(driver, (50, 20), dry_run=True)["result"] == "unreachable"
    assert walk.world_nav(driver, (50, 20, 1, 1), enter=False)["result"] == "unreachable"


def test_show_renders_field_and_world_maps(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    emu = _emu(ROOM)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    text = live.show(driver, (0, 0, 3, 2))
    assert text.splitlines()[0].startswith("map 0x10 size 16x16 leader tile (1, 1)")
    assert text.splitlines()[4] == "  1 #@.."
    emu.put(live.SNES.world_blocks, bytes(BLOCKS_SIZE))
    emu.put(live.SNES.world_props, bytes(PROPS_SIZE))
    emu.enter(WORLD, 20, 20)
    assert live.show(driver).startswith("world map 0x1f0 leader world tile (20, 20)")


# ----- routing -----

EXITS: dict[int, tuple[Exit, ...]] = {
    0x10: (Exit(15, 5, 1, 1, 0x11, 1, 1),),
    0x11: (Exit(14, 1, 1, 1, 0x12, 2, 2),),
    0x13: (Exit(14, 1, 1, 1, 0x12, 2, 2),),
    WORLD: (
        Exit(30, 20, 2, 2, 0x12, 2, 2),
        Exit(40, 40, 2, 2, SCRIPT_EXIT, 0, 0),
        Exit(50, 50, 2, 2, 0x11, 1, 1, enabled=False),
    ),
}
PLANES = {0x11: HALL, 0x13: DOOR, 0x12: DEST}


def _tables(monkeypatch: pytest.MonkeyPatch) -> None:
    def exits(_rom: bytes, m: int) -> tuple[Exit, ...]:
        return EXITS.get(m, ())

    def planes(_rom: bytes, m: int) -> Planes:
        if m not in PLANES:
            raise IndexError(m)
        grid = grid_from(PLANES[m])
        return Planes(grid.mask_x, grid.mask_y, grid.p1, grid.blk)

    def records(_rom: bytes, world: int) -> tuple[bytes, ...]:
        return tuple(b"reference" for _ in EXITS[world])

    monkeypatch.setattr(route_module, "exits", exits)
    monkeypatch.setattr(route_module, "world_records", records)
    monkeypatch.setattr(route_module, "rom_planes", planes)


def _route_emu() -> FakeEmu:
    emu = _emu(ROOM)
    emu.grids.update({0x11: grid_from(HALL), 0x12: grid_from(DEST), 0x13: grid_from(DOOR)})
    emu.field_exits.update({(0x10, 0): (0x11, 1, 1), (0x11, 0): (0x12, 2, 2)})
    emu.field_exits[(0x13, 0)] = (0x12, 2, 2)
    return emu


def test_route_chains_exits_then_walks_inside_the_destination(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _tables(monkeypatch)
    driver, _ = _driver(tmp_path, monkeypatch, _route_emu())
    router = route_module.Router(driver, b"")
    result = router.route(0x12, tile=(10, 2))
    assert result["result"] == "arrived" and result["map"] == "0x12"
    hops = cast(list[dict[str, object]], result["hops"])
    assert len(hops) == 2
    assert hops[0]["chain"] == ["0x10#0->0x11(1,1)", "0x11#0->0x12(2,2)"]
    nav = cast(dict[str, object], result["nav"])
    assert nav["result"] == "arrived" and nav["tile"] == [10, 2]
    assert router.rooms[0x11] == {(1, 1): router.rooms[0x11][(1, 1)]}


def test_route_dry_run_plans_the_first_hop(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _tables(monkeypatch)
    emu = _route_emu()
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = route_module.Router(driver, b"").route(0x12, dry_run=True)
    assert result["result"] == "planned" and emu.frame == 0
    emu.enter(0x12, 3, 1)
    assert route_module.Router(driver, b"").route(0x12, tile=(5, 1), dry_run=True)["result"] == (
        "arrived"
    )


@pytest.mark.parametrize("ds", [False, True])
@pytest.mark.parametrize("snapshot", ["no-exits", "cleared", "unplaced"])
def test_route_dry_run_never_settles_an_empty_live_flood(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ds: bool, snapshot: str
) -> None:
    _tables(monkeypatch)
    emu = _emu(SEALED, ds)
    if snapshot == "cleared":
        emu.write_grid(Grid(15, 15, bytes(0x1000), bytes(0x1000), SLOPES))
    elif snapshot == "unplaced":
        emu.place(0xFF00, 0xFF00)
    driver, session = _driver(tmp_path, monkeypatch, emu)
    actions, memory = session.actions.read_bytes(), bytes(emu.memory)
    router = route_module.Router(driver, b"")

    if snapshot == "no-exits":
        assert router.route(0x12, dry_run=True)["result"] == "no-route"
    else:
        with pytest.raises(NavigationError, match=r"snapshot.*dry run"):
            router.route(0x12, dry_run=True)

    assert emu.frame == 0 and driver.log == []
    assert session.actions.read_bytes() == actions and bytes(emu.memory) == memory


def test_route_reports_failures(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _tables(monkeypatch)
    emu = _route_emu()
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    assert route_module.Router(driver, b"").route(0x55)["result"] == "no-route"
    assert route_module.Router(driver, b"").route(0x12, max_hops=0)["result"] == "max-hops"
    emu.enter(0x10, 1, 1)
    emu.field_exits[(0x10, 0)] = (0x13, 1, 1)
    assert route_module.Router(driver, b"").route(0x12)["result"] == "unexpected-map"
    emu.enter(0x10, 1, 1)
    emu.frozen = True
    assert route_module.Router(driver, b"").route(0x12)["result"] == "nav-failed"


def test_route_retries_through_suspected_doors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _tables(monkeypatch)
    emu = _route_emu()
    emu.enter(0x13, 1, 1)
    emu.doors.add((5, 1))
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = route_module.Router(driver, b"").route(0x12)
    assert result["result"] == "arrived"
    sealed = _route_emu()
    sealed.grids[0x14] = grid_from(SEALED)
    sealed.enter(0x14, 1, 1)
    driver, _ = _driver(tmp_path / "sealed", monkeypatch, sealed)
    result = route_module.Router(driver, b"").route(0x12)
    assert result["result"] == "no-route" and "none:30" in driver.log


@pytest.mark.parametrize("ds", [False, True])
def test_route_crosses_a_world_map(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ds: bool
) -> None:
    _tables(monkeypatch)
    emu = _world_emu(ds)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    router = route_module.Router(driver, b"")
    assert router.route(0x12, dry_run=True)["result"] == "planned"
    result = router.route(0x12)
    assert result["result"] == "arrived" and WORLD in router.worlds
    assert router.known_room(WORLD, (20, 20), False) == {0: 88 if ds else 96}
    assert router.route(0x11)["result"] == "no-route"


def test_route_world_hop_failures(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _tables(monkeypatch)
    emu = _world_emu(False)
    emu.accept_a = False
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    assert route_module.Router(driver, b"").route(0x12)["result"] == "nav-failed"
    assert route_module.Router(driver, b"").route(0x11)["result"] == "no-route"


def test_route_search_keeps_the_cheapest_arrival(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _tables(monkeypatch)
    extra = {
        0x20: (Exit(1, 1, 1, 1, 0x21, 1, 1), Exit(2, 2, 1, 1, 0x21, 1, 1)),
        0x21: (Exit(3, 3, 1, 1, 0x22, 1, 1), Exit(4, 4, 1, 1, 0x12, 2, 2)),
        0x22: (Exit(1, 1, 1, 1, 0x12, 2, 2), Exit(2, 2, 1, 1, 0x12, 2, 2, enabled=False)),
    }
    monkeypatch.setitem(EXITS, 0x20, extra[0x20])
    monkeypatch.setitem(EXITS, 0x21, extra[0x21])
    monkeypatch.setitem(EXITS, 0x22, extra[0x22])
    driver, _ = _driver(tmp_path, monkeypatch, _route_emu())
    router = route_module.Router(driver, b"")
    router.rooms[0x21] = {(1, 1): {1: 40}}
    for reachable in ({0: 900, 1: 10}, {1: 10, 0: 900}):
        chain = router.search(0x20, reachable, 0x12)
        assert chain is not None
        assert route_module.format_chain(chain) == ["0x20#1->0x21(1,1)", "0x21#1->0x12(2,2)"]
    unknown = router.search(0x21, {0: 5}, 0x12)  # 0x22 has no planes: assumed walkable
    assert unknown is not None and route_module.format_chain(unknown)[-1] == "0x22#0->0x12(2,2)"


def test_known_rooms_prefer_live_floods_then_rom_planes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _tables(monkeypatch)
    driver, _ = _driver(tmp_path, monkeypatch, _route_emu())
    router = route_module.Router(driver, b"")
    router.rooms[0x11] = {(1, 1): {0: 50}}
    assert router.known_room(0x11, (1, 1), False) == {0: 50}
    assert router.known_room(0x11, (13, 1), False) != {0: 50}  # other arrivals use ROM planes
    assert router.known_room(0x11, (6, 1), False) is not None  # ROM flood of the hall
    assert router.known_room(0x11, (6, 1), False) is not None  # cached
    assert router.known_room(0x55, (1, 1), False) is None  # no planes: optimistic
    assert router.known_room(0x12, (0, 0), False) is None  # nowhere to stand
    assert router.known_room(WORLD, (1, 1), False) is None  # world not visited yet
    assert router.known_room(0x11, (6, 1), True) is not None


@pytest.mark.parametrize("ds", [False, True])
def test_route_uses_live_flags_for_both_graph_filters(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ds: bool
) -> None:
    _tables(monkeypatch)
    original = EXITS[WORLD][0]
    monkeypatch.setitem(EXITS, WORLD, (replace(original, enabled=False), EXITS[WORLD][1]))
    emu = _world_emu(ds)
    emu.world_flags = (True, True)  # SCRIPT_EXIT still cannot be used
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    router = route_module.Router(driver, b"")
    assert router.route(0x12, dry_run=True)["result"] == "planned"
    assert emu.frame == 0 and driver.log == []
    assert not router.exits(WORLD)[0].enabled  # ROM defaults remain immutable
    emu.world_flags = (False, True)
    assert router.route(0x12, dry_run=True)["result"] == "no-route"
    assert router.route(SCRIPT_EXIT, dry_run=True)["result"] == "no-route"
    emu.world_flags = (True, True)
    assert router.route(0x12)["result"] == "arrived"
    emu.enter(WORLD, 20, 20)
    emu.world_flags = (False, True)
    assert router.route(0x12, dry_run=True)["result"] == "no-route"
    assert not router.exits(WORLD)[0].enabled


@pytest.mark.parametrize("ds", [False, True])
def test_world_entry_uses_exact_stride_and_tries_an_alternative_tile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ds: bool
) -> None:
    emu = _world_emu(ds, start=(31, 21))
    emu.world_flags = (False, True, True)
    emu.world_exits[(31, 21)] = (0x12, 2, 2)
    emu.world_exits[(31, 20)] = (0x12, 2, 2)
    stride = 8 if ds else 7
    emu.world_matches = {(31, 21): stride, (31, 20): 2 * stride}
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = walk.world_nav(driver, (30, 20, 2, 2), enter=True, entry=walk.WorldEntry(WORLD, 2, ()))
    assert result["result"] == "map-change"
    assert driver.log.count("a:6") == 1
    assert emu.world_tile() == (31, 20)


@pytest.mark.parametrize("matcher", [0xFFFF, 7])
def test_wrong_world_matcher_never_sends_a(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, matcher: int
) -> None:
    emu = _world_emu(False)
    emu.world_matches = {tile: matcher for tile in emu.world_exits}
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = walk.world_nav(driver, (30, 20, 2, 2), enter=True, entry=walk.WorldEntry(WORLD, 0, ()))
    assert result["result"] == "no-entry"
    assert "a:6" not in driver.log


def test_world_entry_needs_an_admitted_source_record_before_input(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _world_emu(False)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    for entry in (None, walk.WorldEntry(0x1F1, 0, ()), walk.WorldEntry(WORLD, 3, ())):
        with pytest.raises(NavigationError):
            walk.world_nav(driver, (30, 20, 2, 2), enter=True, entry=entry)
    assert emu.frame == 0 and driver.log == []


@pytest.mark.parametrize("after_first_a", [False, True])
def test_world_entry_rechecks_enabled_flag_before_every_a(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, after_first_a: bool
) -> None:
    emu = _world_emu(False)
    emu.accept_a = False
    driver, _ = _driver(tmp_path, monkeypatch, emu)

    def disable(fake: FakeEmu) -> None:
        if fake.last_frames == 16 and (not after_first_a or "a:6" in driver.log):
            fake.world_flags = (False, True, False)

    emu.hooks.append(disable)
    with pytest.raises(NavigationError, match="absent or disabled"):
        walk.world_nav(driver, (30, 20, 2, 2), enter=True, entry=walk.WorldEntry(WORLD, 0, ()))
    assert driver.log.count("a:6") == int(after_first_a)


def test_disappearing_matcher_during_final_wait_prevents_a(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _world_emu(False)
    driver, _ = _driver(tmp_path, monkeypatch, emu)

    def unmatch(fake: FakeEmu) -> None:
        if fake.last_frames == 16:
            fake.put(fake.layout.world_trigger, b"\xff\xff")

    emu.hooks.append(unmatch)
    result = walk.world_nav(driver, (30, 20, 2, 2), enter=True, entry=walk.WorldEntry(WORLD, 0, ()))
    assert result["result"] == "no-entry" and "a:6" not in driver.log


def test_world_route_stops_on_unexpected_destination(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _tables(monkeypatch)
    emu = _world_emu(False)
    emu.grids[0x11] = grid_from(HALL)
    emu.world_exits = {(31, 21): (0x11, 1, 1)}
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    result = route_module.Router(driver, b"").route(0x12)
    assert result["result"] == "unexpected-map"
    assert len(cast(list[object], result["hops"])) == 1


def test_invalid_world_snapshot_clears_overlay_without_input(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _tables(monkeypatch)
    emu = _world_emu(False)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    router = route_module.Router(driver, b"")
    monkeypatch.setitem(EXITS, WORLD, (replace(EXITS[WORLD][0], enabled=False),))
    emu.world_flags = (True,)
    assert router.route(0x12, dry_run=True)["result"] == "planned"
    emu.world_flags = (True, False)
    with pytest.raises(NavigationError, match="graph counts differ"):
        router.route(0x12)
    assert not router.exits(WORLD)[0].enabled and emu.frame == 0 and driver.log == []


def test_one_world_search_keeps_one_frozen_graph(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _tables(monkeypatch)
    monkeypatch.setitem(EXITS, WORLD, (replace(EXITS[WORLD][0], enabled=False),))
    emu = _world_emu(False)
    emu.world_flags = (True,)
    driver, _ = _driver(tmp_path, monkeypatch, emu)
    router = route_module.Router(driver, b"")
    search = router.search

    def change_flags(
        start_map: int,
        reachable: route_module.Room,
        dest: int,
        doors: bool = False,
        tile: tuple[int, int] | None = None,
    ) -> list[route_module.Hop] | None:
        emu.world_flags = (False,)
        assert router.exits(WORLD)[0].enabled
        return search(start_map, reachable, dest, doors, tile)

    monkeypatch.setattr(router, "search", change_flags)
    assert router.route(0x12, dry_run=True)["result"] == "planned"
    assert not router.exits(WORLD)[0].enabled
    monkeypatch.setattr(router, "search", search)
    assert router.route(0x12, dry_run=True)["result"] == "no-route"
    assert emu.frame == 0


def test_a_world_map_change_during_final_wait_sends_no_a(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    emu = _world_emu(False)
    driver, _ = _driver(tmp_path, monkeypatch, emu)

    def warp(fake: FakeEmu) -> None:
        if fake.last_frames == 16:
            fake.enter(0x12, 2, 2)

    emu.hooks.append(warp)
    result = walk.world_nav(driver, (30, 20, 2, 2), enter=True, entry=walk.WorldEntry(WORLD, 0, ()))
    assert result["result"] == "map-change" and "a:6" not in driver.log


def test_unqualified_ds_world_contract_keeps_walking_and_goal_routes_but_refuses_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _tables(monkeypatch)
    emu = _world_emu(True)
    driver, _ = _driver(tmp_path, monkeypatch, emu)

    def unsupported(
        _driver: live.Driver, _world: int, _references: tuple[bytes, ...]
    ) -> WorldExitSnapshot:
        raise NavigationError(
            "DS live world exits require a qualified USA world and reference count"
        )

    monkeypatch.setattr(walk, "read_world_exits", unsupported)
    monkeypatch.setattr(route_module, "read_world_exits", unsupported)
    assert walk.navigate(driver, (24, 22))["result"] == "arrived"
    router = route_module.Router(driver, b"")
    assert router.route(WORLD, tile=(26, 22))["result"] == "arrived"
    before = emu.frame, list(driver.log)
    with pytest.raises(NavigationError, match="qualified USA"):
        router.route(0x12)
    assert (emu.frame, driver.log) == before
