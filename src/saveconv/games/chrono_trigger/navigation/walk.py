"""Walk plans with frame-exact d-pad steps, re-planning when the game disagrees.

Every result is a JSON-ready dict whose ``inputs`` list every token pressed, so a walk
can be replayed from the session's action log. Walks stop rather than guess when the
map changes, the leader stops moving (dialogue, battle, cutscene) or no path exists.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from functools import cached_property

from saveconv.games.chrono_trigger.navigation.field import (
    Goals,
    Grid,
    Move,
    Tile,
    door_tiles,
    plan,
    runs,
    simulate,
)
from saveconv.games.chrono_trigger.navigation.live import (
    WORLD_MAPS,
    Driver,
    Position,
)
from saveconv.games.chrono_trigger.navigation.rom import NavigationError
from saveconv.games.chrono_trigger.navigation.world import (
    DIRECTIONS,
    ENTRY_PARITY,
    HEIGHT,
    WIDTH,
    Step,
    World,
    step_runs,
)
from saveconv.games.chrono_trigger.navigation.world import plan as world_plan
from saveconv.games.chrono_trigger.navigation.world_live import read_world_exits

EXIT_RESULTS = frozenset({"exit-taken", "map-change", "teleport"})
STALL_TOLERANCE = 0x20  # raw units a run may end away from its prediction
STOPPED_HINT = "no movement three times: dialogue, battle, cutscene or an unmodelled obstacle"
# SNES battles zero the planes where the leader stands (seen in Truce Canyon 0x70), so a
# failed plan is only trusted while the leader's own spot is still walkable.
CLEARED_HINT = "the collision planes no longer hold the leader's spot: a battle or cutscene"

Leaving = tuple[int, int, int]  # map, x, y the walk is leaving from


def direction(dx: int, dy: int) -> str:
    parts = [DIRECTIONS[(0, dy)]] if dy else []
    if dx:
        parts.append(DIRECTIONS[(dx, 0)])
    return "+".join(parts)


def describe(result: str, position: Position, driver: Driver) -> dict[str, object]:
    m, x, y, level = position
    return {
        "result": result,
        "map": hex(m),
        "tile": [x >> 8, y >> 8],
        "xy": [round(x / 256, 3), round(y / 256, 3)],
        "level": level,
        "inputs": list(driver.log),
    }


@dataclass
class _Settler:
    """Waits until a position is valid, unchanged twice and (after a transition) placed."""

    driver: Driver
    leaving: Leaving | None
    last: Position | None = None
    last_grid: tuple[bytes, bytes] | None = None
    waited: bool = False
    field_world: World | None = None  # world buffers as a field map left them

    def __post_init__(self) -> None:
        if self.leaving is not None and self.leaving[0] not in WORLD_MAPS:
            self.field_world = self.driver.world()

    def poll(self) -> Position | None:
        position, valid = self._read()
        if not (valid and self._moved(position)):
            return self._wait(None)
        if position != self.last:
            return self._wait(position)
        if self.leaving is not None and not self.waited:
            return self._fade_in()
        # The DS map id switches when the exit is taken, while the world position still
        # holds the previous walk for some frames (0x74 -> world read (51, 38), not (50, 38)).
        if self.leaving is not None and not self._on_arrival_tile(position):
            return self._wait(None)
        if position[0] in WORLD_MAPS:
            return position if self._world_loaded() else self._wait(position)
        return position if self._walkable(position) else self._wait(position)

    def _fade_in(self) -> None:
        """The new map's records fill in over several frames after a transition (DS slower)."""
        self.waited = True
        self.last = None
        self.driver.press("none:40" if self.driver.ds else "none:20")

    def _wait(self, last: Position | None) -> None:
        self.last = last
        self.driver.press("none:4")

    def _read(self) -> tuple[Position, bool]:
        position = self.driver.state()
        if position[0] not in WORLD_MAPS:
            x, y = position[1], position[2]
            return position, x < 0x4000 and y < 0x4000 and (x, y) != (0, 0)
        # World pixels scaled so one 8 px world tile is 0x100 like a field tile.
        m, x, y = self.driver.world_position()
        return (m, x << 5, y << 5, 0), self.driver.world_position_valid(x, y)

    def _moved(self, position: Position) -> bool:
        if self.leaving is None or position[0] != self.leaving[0]:
            return True
        return abs(position[1] - self.leaving[1]) + abs(position[2] - self.leaving[2]) > 0x300

    def _on_arrival_tile(self, position: Position) -> bool:
        """Field leaders may rest a tile off the tuple; world positions must equal it."""
        tx, ty = self.driver.arrival_tile()
        slack = 0 if position[0] in WORLD_MAPS else 1
        return abs((position[1] >> 8) - tx) <= slack and abs((position[2] >> 8) - ty) <= slack

    def _world_loaded(self) -> bool:
        """The world buffers still hold the field planes for some frames after the world
        position is placed (DS 0x70 -> world 0x1F1: 16 frames), so wait for them to change."""
        return self.field_world is None or self.driver.world() != self.field_world

    def _walkable(self, position: Position) -> bool:
        """The planes and leader must describe a walkable spot twice in a row."""
        _, x, y, level = position
        grid = self.driver.grid()
        planes = (grid.p1, grid.blk)
        ok = grid.passes(x, y, grid.level_at(x, y, level or 1)) is not None
        same = self.last_grid is None or planes == self.last_grid
        self.last_grid = planes
        return ok and same


def settle(driver: Driver, *, limit: int = 300, leaving: Leaving | None = None) -> Position:
    """Wait in ``none:4`` steps until the leader is inside the map and stable.

    Transitions briefly report x = 0xFF00 and ignore input. ``leaving`` also waits
    until the map or the position (a same-map exit) changed and the leader stands on
    the arrival tile the game recorded.
    """
    settler = _Settler(driver, leaving)
    for _ in range(limit // 4):
        position = settler.poll()
        if position is not None:
            return position
    return driver.state()


def goal_boxes(target: Tile, adjacent: bool, size: tuple[int, int]) -> Goals:
    tx, ty = target
    if adjacent:  # stand centred in a neighbour tile, then face the target
        sides = ((0, 1), (0, -1), (1, 0), (-1, 0))
        return {(tx - dx, ty - dy): (0x40, 0xC0, 0x70, 0xFF) for dx, dy in sides}
    return {(tx + i, ty + j): (0, 0xFF, 0, 0xFF) for i in range(size[0]) for j in range(size[1])}


@dataclass
class FieldWalk:
    """Walk to a tile or rectangle of the current field map, re-planning on stalls."""

    driver: Driver
    target: Tile
    adjacent: bool = False
    size: tuple[int, int] = (1, 1)
    max_replans: int = 8
    blocked: set[tuple[int, int, int, int]] = field(default_factory=set[tuple[int, int, int, int]])
    failed_doors: set[Tile] = field(default_factory=set[Tile])
    strikes: dict[tuple[int, int, int, int], int] = field(
        default_factory=dict[tuple[int, int, int, int], int]
    )
    frozen: int = 0
    replans: int = 0
    start_map: int = 0

    @cached_property
    def goals(self) -> Goals:
        return goal_boxes(self.target, self.adjacent, self.size)

    def report(self, result: str, position: Position, **extra: object) -> dict[str, object]:
        return {**describe(result, position, self.driver), "replans": self.replans, **extra}

    def run(self, dry_run: bool = False) -> dict[str, object]:
        self.start_map = (self.driver.state() if dry_run else settle(self.driver))[0]
        while self.replans <= self.max_replans:
            grid = self.driver.grid()
            position = self.driver.state()
            if position[0] != self.start_map:
                return self.report("map-change", position)
            planned, moves = self._plan(grid, position)
            if moves is None:
                _, x, y, level = position
                if grid.passes(x, y, grid.level_at(x, y, level or 1)) is None:
                    return self.report("stopped", position, hint=CLEARED_HINT)
                if self._wait_for_objects(grid, position, dry_run=dry_run):
                    continue
                return self.report("unreachable", position)
            if dry_run:
                steps = [f"{direction(dx, dy)}:{n}" for dx, dy, n in runs(moves)]
                return {**self.report("planned", position), "runs": steps}
            outcome = self._execute(planned, position, moves)
            if outcome is not None:
                return outcome
            self.replans += 1
        return self.report("stuck", self.driver.state())

    def _plan(self, grid: Grid, position: Position) -> tuple[Grid, list[Move] | None]:
        """Plan on the live grid, else through suspected closed doors.

        The returned grid is the one planned on, so a door that does not open shows up
        as a stall against its prediction and is excluded after two failed pushes.
        """
        blocked = frozenset(self.blocked)
        moves = plan(grid, position[1:], self.goals, blocked=blocked)
        if moves is None:
            grid = replace(grid, doors=door_tiles(grid, self.failed_doors))
            moves = plan(grid, position[1:], self.goals, blocked=blocked)
        return grid, moves

    def _wait_for_objects(self, grid: Grid, position: Position, *, dry_run: bool = False) -> bool:
        """A path without objects exists: an NPC may block the passage, so wait once."""
        if dry_run or self.replans >= self.max_replans:
            return False
        if plan(replace(grid, objects=()), position[1:], self.goals) is None:
            return False
        self.driver.press("none:45")
        self.blocked.clear()
        self.replans += 1
        return True

    def _execute(
        self, grid: Grid, position: Position, moves: list[Move]
    ) -> dict[str, object] | None:
        now = position
        for dx, dy, frames in runs(moves):
            expected, _, _ = simulate(grid, now[1:], dx, dy, frames, self.goals)
            before = now
            self.driver.press(f"{direction(dx, dy)}:{frames}")
            now = self.driver.state()
            still = now[1:3] == before[1:3] and frames >= 2
            self.frozen = self.frozen + 1 if still else 0
            stop = self._interrupted(grid, now)
            if stop is not None:
                return stop
            # A one-frame DS move (0x20) that never happened, as during the input lock
            # after arrival, is within the tolerance yet must still wait like a stall.
            idle = now[1:3] == before[1:3] and expected[:2] != before[1:3]
            off = max(abs(now[1] - expected[0]), abs(now[2] - expected[1]))
            if idle or off > STALL_TOLERANCE:
                self._stall(grid, now, dx, dy)
                return None
        return self._finish(grid, now)

    def _interrupted(self, grid: Grid, now: Position) -> dict[str, object] | None:
        if self.frozen >= 3:
            return self.report("stopped", now, hint=STOPPED_HINT)
        tile = (now[1] >> 8, now[2] >> 8)
        if now[0] == self.start_map and (tile in self.goals or grid.exit_at(*tile) is None):
            return None
        after = settle(self.driver, leaving=(self.start_map, now[1], now[2]))
        return self.report("map-change" if after[0] != self.start_map else "teleport", after)

    def _stall(self, grid: Grid, now: Position, dx: int, dy: int) -> None:
        """Block a move only after it failed twice; a changed grid (a door) never blocks."""
        self.driver.press("none:30")
        after = self.driver.grid()
        if (after.p1, after.blk) != (grid.p1, grid.blk):
            return
        key = (now[1] >> 8, now[2] >> 8, dx, dy)
        # The first frozen run is usually the input lock after a transition or dialogue.
        strike = 0 if self.frozen == 1 and not self.strikes else 1
        self.strikes[key] = self.strikes.get(key, 0) + strike
        if self.strikes[key] >= 2:
            self.blocked.add(key)
            self.failed_doors.add(((now[1] >> 8) + dx, (now[2] >> 8) + dy))

    def _finish(self, grid: Grid, now: Position) -> dict[str, object] | None:
        tile = (now[1] >> 8, now[2] >> 8)
        if tile not in self.goals:
            return None
        if self.adjacent:
            self.driver.press(f"{direction(self.target[0] - tile[0], self.target[1] - tile[1])}:2")
        if grid.exit_at(*tile) is not None:
            after = settle(self.driver, leaving=(now[0], now[1], now[2]))
            return self.report("exit-taken", after)
        return self.report("arrived", now)


def _follow(driver: Driver, path: list[Step], here: Tile, start_map: int) -> tuple[bool, Tile]:
    """Walk step runs; returns whether the map changed and the last tile reached."""
    for step, count in step_runs(path):
        target = ((here[0] + step[0] * count) % WIDTH, (here[1] + step[1] * count) % HEIGHT)
        driver.press(f"{DIRECTIONS[step]}:{8 * count}")  # world walking: 1 px per frame
        driver.press("none:8")
        m, x, y = driver.world_position()
        if m != start_map:
            return True, here
        here = (x >> 3, y >> 3)
        if here != target:
            break
    return False, here


def walk_world(
    driver: Driver, goal: set[Tile], start_map: int, max_replans: int = 6
) -> tuple[str, Tile]:
    """Walk to any goal world tile: arrived, unreachable, map-change or stuck."""
    here = (0, 0)
    for _ in range(max_replans):
        world = driver.world()
        m, x, y = driver.world_position()
        if m != start_map:
            return "map-change", here
        here = (x >> 3, y >> 3)
        path = world_plan(world, here, goal)
        if path is None:
            return "unreachable", here
        changed, here = _follow(driver, path, here, start_map)
        if changed:
            return "map-change", here
        if here in goal:
            return "arrived", here
    return "stuck", here


def _step_off_and_back(driver: Driver, tile: Tile) -> None:
    world = driver.world()
    for step in DIRECTIONS:
        away = (tile[0] + step[0], tile[1] + step[1])
        if world.step_ok(tile, step) and world.step_ok(away, (-step[0], -step[1])):
            back = DIRECTIONS[(-step[0], -step[1])]
            for token in (f"{DIRECTIONS[step]}:8", "none:8", f"{back}:8", "none:8"):
                driver.press(token)
            return


@dataclass(frozen=True)
class WorldEntry:
    """The admitted native record selected by the route, not any overlapping trigger."""

    world: int
    index: int
    references: tuple[bytes, ...]

    def matched(self, driver: Driver) -> bool:
        snapshot = read_world_exits(driver, self.world, self.references)
        if not 0 <= self.index < len(snapshot.enabled) or not snapshot.enabled[self.index]:
            raise NavigationError("selected world exit is absent or disabled")
        return snapshot.matcher == self.index * snapshot.stride


def _registered(driver: Driver, tile: Tile, entry: WorldEntry) -> bool:
    """Only the selected native byte offset admits a confirmation."""
    driver.press("none:8")
    if entry.matched(driver):
        return True
    _step_off_and_back(driver, tile)
    return entry.matched(driver)


def _confirm(driver: Driver, leaving: Leaving, entry: WorldEntry) -> dict[str, object] | None:
    for attempt in range(3):  # A is ignored until the last step has fully stopped
        driver.press("none:16")
        if driver.map_id() != entry.world:
            return describe("map-change", driver.state(), driver)
        if not entry.matched(driver):
            return None
        driver.press("a:6")
        after = settle(driver, limit=400 if attempt == 0 else 120, leaving=leaving)
        if after[0] != leaving[0]:
            return describe("map-change", after, driver)
    return None


def rect_tiles(driver: Driver, rect: tuple[int, int, int, int]) -> list[Tile]:
    """A rectangle's tiles, the platform's usual trigger parity first."""
    gx, gy, gw, gh = rect
    px, py = ENTRY_PARITY["ds" if driver.ds else "snes"]
    tiles = [(gx + i, gy + j) for i in range(gw) for j in range(gh)]
    return sorted(tiles, key=lambda t: (t[0] & 1 != px) + (t[1] & 1 != py))


def _world_dry_run(driver: Driver, here: Tile, tiles: list[Tile]) -> dict[str, object]:
    path = world_plan(driver.world(), here, set(tiles))
    if path is None:
        return {"result": "unreachable", "tile": list(here)}
    steps = [f"{DIRECTIONS[step]}:{8 * count}" for step, count in step_runs(path)]
    return {"result": "planned", "tile": list(here), "runs": steps}


def world_nav(
    driver: Driver,
    rect: tuple[int, int, int, int],
    *,
    enter: bool,
    dry_run: bool = False,
    entry: WorldEntry | None = None,
) -> dict[str, object]:
    """Walk onto a world rectangle; automatic entry requires a validated selected record.

    Parity orders candidate tiles. Only the actual native matcher permits A, and
    the selected record's identity and enabled flag are rechecked before each A.
    """
    start_map, x, y = driver.world_position()
    if enter:
        if entry is None or entry.world != start_map:
            raise NavigationError("world entry requires the selected source-world record")
        entry.matched(driver)
    tiles = rect_tiles(driver, rect)
    if dry_run:
        return _world_dry_run(driver, (x >> 3, y >> 3), tiles)
    if not enter:
        status, here = walk_world(driver, set(tiles), start_map)
        return {"result": status, "map": hex(start_map), "tile": list(here), "inputs": driver.log}
    assert entry is not None  # entering was admitted above
    for tile in tiles:
        status, _ = walk_world(driver, {tile}, start_map)
        if status == "map-change":
            break
        if status == "arrived" and _registered(driver, tile, entry):
            # Leave from where A is pressed: after a long walk the start tile is
            # already far away, and settle would return before a slow fade ends.
            _, here_x, here_y = driver.world_position()
            entered = _confirm(driver, (start_map, here_x << 5, here_y << 5), entry)
            if entered is not None:
                return entered
    m, x, y = driver.world_position()
    result = "map-change" if m != start_map else "no-entry"
    return {"result": result, "map": hex(m), "tile": [x >> 3, y >> 3], "inputs": driver.log}


def navigate(
    driver: Driver,
    target: Tile,
    *,
    adjacent: bool = False,
    size: tuple[int, int] = (1, 1),
    dry_run: bool = False,
    max_replans: int = 8,
) -> dict[str, object]:
    """Walk to a field tile, or on a world map to a world tile (without entering it)."""
    driver.require_navigation()
    if driver.map_id() in WORLD_MAPS:
        return world_nav(driver, (*target, *size), enter=False, dry_run=dry_run)
    return FieldWalk(driver, target, adjacent, size, max_replans).run(dry_run)
