"""Chain exits across rooms and world maps to reach a destination map.

At each map the live grid is flooded from the leader to learn which exits this room
really reaches (composite maps hold unconnected rooms). A shortest-hop search then runs
over (map, arrival tile) states using the ROM exit tables. Other field rooms are flooded
on the ROM planes as the loader leaves them (doors opened later count as closed); world
maps use the live world grid once visited in this run. Rooms flooded live during the run
take precedence. Nothing is cached across runs, so story changes never go stale.

A ``tile`` on a world map is reached only from an arrival whose world region contains
it, so a tile cut off on the same map (north of Guardia Forest in 600 A.D.) is reached
through the rooms that connect the regions.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field, replace

from saveconv.games.chrono_trigger.navigation.field import (
    INFINITY,
    Grid,
    Tile,
    door_tiles,
    explore,
)
from saveconv.games.chrono_trigger.navigation.live import WORLD_MAPS, Driver, Position
from saveconv.games.chrono_trigger.navigation.rom import (
    SCRIPT_EXIT,
    Exit,
    NavigationError,
    exits,
    rom_planes,
    world_records,
)
from saveconv.games.chrono_trigger.navigation.walk import (
    EXIT_RESULTS,
    FieldWalk,
    WorldEntry,
    describe,
    navigate,
    settle,
    world_nav,
)
from saveconv.games.chrono_trigger.navigation.world import ENTRY_PARITY, World, distances
from saveconv.games.chrono_trigger.navigation.world_live import read_world_exits

HOP_COST = 2000
UNKNOWN_WALK = 300  # frames assumed for a room nobody could flood

State = tuple[int, int, int]  # map, arrival tile x, y
Room = dict[int, int]  # exit index -> walking frames
Hop = tuple[State, int, int]  # arrival state, exit index taken, map it was taken from


def usable(exit_: Exit) -> bool:
    return exit_.enabled and exit_.dest_map != SCRIPT_EXIT


def world_room(exits_: tuple[Exit, ...], world: World, tile: Tile, parity: Tile) -> Room:
    """Enabled world exits reachable from a world tile, costed in frames."""
    distance = distances(world, tile)
    room: Room = {}
    for index, exit_ in enumerate(exits_):
        steps = [
            distance[t] + (0 if (t[0] & 1, t[1] & 1) == parity else 4)
            for t in exit_.tiles()
            if t in distance
        ]
        if steps and usable(exit_):
            room[index] = min(steps) * 8
    return room


def format_chain(chain: list[Hop]) -> list[str]:
    return [f"{source:#x}#{index}->{s[0]:#x}({s[1]},{s[2]})" for s, index, source in chain]


@dataclass
class _Dijkstra:
    router: Router
    doors: bool
    tile: Tile | None
    best: dict[State, int] = field(default_factory=dict[State, int])
    previous: dict[State, tuple[State | None, int]] = field(
        default_factory=dict[State, tuple[State | None, int]]
    )
    heap: list[tuple[int, State]] = field(default_factory=list[tuple[int, State]])

    def run(self, start_map: int, reachable: Room, dest: int) -> list[Hop] | None:
        for index, frames in reachable.items():
            self._offer(None, start_map, index, HOP_COST + frames)
        while self.heap:
            cost, state = heapq.heappop(self.heap)
            if cost > self.best[state]:
                continue
            if state[0] == dest and self.router.reaches(dest, (state[1], state[2]), self.tile):
                return self._chain(state, start_map)
            self._expand(state, cost)
        return None

    def _expand(self, state: State, cost: int) -> None:
        known = self.router.known_room(state[0], (state[1], state[2]), self.doors)
        for index in range(len(self.router.exits(state[0]))):
            if known is None:
                self._offer(state, state[0], index, cost + HOP_COST + UNKNOWN_WALK)
            elif index in known:
                self._offer(state, state[0], index, cost + HOP_COST + known[index])

    def _offer(self, source: State | None, m: int, index: int, cost: int) -> None:
        options = self.router.exits(m)
        if index >= len(options) or not usable(options[index]):
            return
        target = options[index]
        state = (target.dest_map, target.dest_x, target.dest_y)
        if cost < self.best.get(state, INFINITY):
            self.best[state] = cost
            self.previous[state] = (source, index)
            heapq.heappush(self.heap, (cost, state))

    def _chain(self, state: State, start_map: int) -> list[Hop]:
        chain: list[Hop] = []
        current: State | None = state
        while current is not None:
            parent, index = self.previous[current]
            chain.append((current, index, start_map if parent is None else parent[0]))
            current = parent
        return chain[::-1]


@dataclass
class Router:
    driver: Driver
    rom: bytes
    rooms: dict[int, dict[Tile, Room]] = field(default_factory=dict[int, dict[Tile, Room]])
    worlds: dict[int, World] = field(default_factory=dict[int, World])
    _rom_rooms: dict[tuple[int, Tile, bool], Room | None] = field(
        default_factory=dict[tuple[int, Tile, bool], Room | None]
    )
    _exits: dict[int, tuple[Exit, ...]] = field(default_factory=dict[int, tuple[Exit, ...]])

    _world_overlay: tuple[int, tuple[Exit, ...]] | None = None

    @property
    def parity(self) -> Tile:
        return ENTRY_PARITY["ds" if self.driver.ds else "snes"]

    def exits(self, m: int) -> tuple[Exit, ...]:
        if self._world_overlay is not None and self._world_overlay[0] == m:
            return self._world_overlay[1]
        if m not in self._exits:
            self._exits[m] = exits(self.rom, m)
        return self._exits[m]

    def search(
        self,
        start_map: int,
        reachable: Room,
        dest: int,
        doors: bool = False,
        tile: Tile | None = None,
    ) -> list[Hop] | None:
        return _Dijkstra(self, doors, tile).run(start_map, reachable, dest)

    def reaches(self, m: int, start: Tile, tile: Tile | None) -> bool:
        """Whether ``tile`` is walkable from ``start`` on a world map visited in this run.

        Field maps and unvisited world maps are assumed to reach every tile.
        """
        world = self.worlds.get(m)
        return tile is None or world is None or tile in distances(world, start)

    def _at_goal(self, m: int, tile: Tile | None) -> bool:
        if m not in WORLD_MAPS:
            return True
        _, px, py = self.driver.world_position()
        self.worlds[m] = self.driver.world()
        return self.reaches(m, (px >> 3, py >> 3), tile)

    def known_room(self, m: int, arrival: Tile, doors: bool) -> Room | None:
        if m in WORLD_MAPS:
            world = self.worlds.get(m)
            return None if world is None else world_room(self.exits(m), world, arrival, self.parity)
        room = self._explored(m, arrival)
        return room if room is not None else self._rom_room(m, arrival, doors)

    def _explored(self, m: int, arrival: Tile) -> Room | None:
        """The room flooded live from this exact arrival tile earlier in the run."""
        return self.rooms.get(m, {}).get(arrival)

    def _rom_room(self, m: int, arrival: Tile, doors: bool) -> Room | None:
        key = (m, arrival, doors)
        if key not in self._rom_rooms:
            self._rom_rooms[key] = self._flood_rom(m, arrival, doors)
        return self._rom_rooms[key]

    def _flood_rom(self, m: int, arrival: Tile, doors: bool) -> Room | None:
        """Flood the ROM planes from an arrival tile; None (optimistic) if it cannot."""
        try:
            planes = rom_planes(self.rom, m)
        except (IndexError, NavigationError):
            return None
        grid = Grid(planes.mask_x, planes.mask_y, planes.p1, planes.blk, self.driver.slopes)
        if doors:
            grid = replace(grid, doors=door_tiles(grid, set()))
        ax, ay = arrival[0] * 256, arrival[1] * 256
        for x, y in (
            (ax + 0x80, ay + 0x80),
            (ax + 0x80, ay + 0xFF),
            (ax + 0x80, ay + 0x100),
            (ax, ay + 0x80),
            (ax + 0x100, ay + 0x80),
        ):
            level = grid.level_at(x, y, 1)
            if grid.passes(x, y, level) is not None:
                return explore(grid, (x, y, level))
        return None

    def route(
        self, dest: int, *, tile: Tile | None = None, max_hops: int = 12, dry_run: bool = False
    ) -> dict[str, object]:
        """Walk exit by exit to ``dest``, then optionally to ``tile`` inside it."""
        self._world_overlay = None
        self.driver.require_navigation()
        try:
            return self._route(dest, tile, max_hops, dry_run)
        finally:
            self._world_overlay = None

    def _route(
        self, dest: int, tile: Tile | None, max_hops: int, dry_run: bool
    ) -> dict[str, object]:
        # Validate the current world's table before settle can advance neutral frames.
        m = self.driver.map_id()
        if m in WORLD_MAPS and not (m == dest and self._at_goal(m, tile)):
            self._refresh_world(m)
        hops: list[dict[str, object]] = []
        arrival: Tile | None = None
        for _ in range(max_hops + 1):
            position = self.driver.state() if dry_run else settle(self.driver)
            self._world_overlay = None
            if position[0] == dest and self._at_goal(dest, tile):
                return self._arrived(position, tile, dry_run, hops)
            if position[0] in WORLD_MAPS:
                hop, arrival = self._world_hop(position[0], dest, tile, dry_run), None
            else:
                hop, arrival = self._field_hop(position, arrival, dest, tile, dry_run)
            hops.append(hop)
            if hop["result"] != "continue":
                return {"result": hop["result"], "hops": hops, "inputs": self.driver.log}
        return {"result": "max-hops", "hops": hops, "inputs": self.driver.log}

    def _arrived(
        self, position: Position, tile: Tile | None, dry_run: bool, hops: list[dict[str, object]]
    ) -> dict[str, object]:
        summary = {**describe("arrived", position, self.driver), "hops": hops}
        if tile is not None and not dry_run:
            summary["nav"] = navigate(self.driver, tile)
            summary["inputs"] = self.driver.log
        return summary

    def _flood_live(
        self, position: Position, *, dry_run: bool = False
    ) -> tuple[Grid, Position, Room]:
        grid = self.driver.grid()
        reach = explore(grid, position[1:])
        if dry_run:
            _, x, y, level = position
            if not grid.inside(x, y) or grid.passes(x, y, grid.level_at(x, y, level or 1)) is None:
                raise NavigationError("field snapshot is not walkable; dry run cannot settle it")
        elif not reach:  # probably read mid-transition: wait and retry once
            self.driver.press("none:30")
            position = settle(self.driver)
            grid = self.driver.grid()
            reach = explore(grid, position[1:])
        return grid, position, reach

    def _field_chain(
        self,
        position: Position,
        arrival: Tile | None,
        dest: int,
        tile: Tile | None,
        *,
        dry_run: bool = False,
    ) -> tuple[list[Hop] | None, Room]:
        grid, position, reach = self._flood_live(position, dry_run=dry_run)
        m = position[0]
        if reach:  # an empty flood is a bad read; never remember it
            key = arrival or (position[1] >> 8, position[2] >> 8)
            self.rooms.setdefault(m, {})[key] = reach
        chain = self.search(m, reach, dest, tile=tile)
        if chain is None:  # retry assuming suspected closed doors can be pushed open
            opened = replace(grid, doors=door_tiles(grid, set()))
            chain = self.search(m, explore(opened, position[1:]), dest, True, tile)
        return chain, reach

    def _field_hop(
        self,
        position: Position,
        arrival: Tile | None,
        dest: int,
        tile: Tile | None,
        dry_run: bool,
    ) -> tuple[dict[str, object], Tile | None]:
        m = position[0]
        chain, reach = self._field_chain(position, arrival, dest, tile, dry_run=dry_run)
        if chain is None:
            return {"result": "no-route", "map": hex(m), "reachable_exits": sorted(reach)}, None
        index = chain[0][1]
        target = self.exits(m)[index]
        info: dict[str, object] = {
            "map": hex(m),
            "exit": index,
            "rect": [target.x, target.y, target.w, target.h],
            "chain": format_chain(chain),
        }
        if dry_run:
            return {"result": "planned", **info}, None
        walk = FieldWalk(self.driver, (target.x, target.y), size=(target.w, target.h)).run()
        info["nav"] = {key: walk[key] for key in ("result", "map", "tile")}
        if walk["result"] not in EXIT_RESULTS:
            return {"result": "nav-failed", **info}, None
        if self.driver.map_id() != target.dest_map:
            return {"result": "unexpected-map", **info}, None
        return {"result": "continue", **info}, (target.dest_x, target.dest_y)

    def _refresh_world(self, m: int) -> tuple[bytes, ...]:
        """Freeze current native flags for one search; predictions elsewhere stay ROM-owned."""
        self._world_overlay = None
        references = world_records(self.rom, m)
        snapshot = read_world_exits(self.driver, m, references)
        defaults = self.exits(m)
        if len(defaults) != len(snapshot.enabled):
            raise NavigationError("world exit reference and graph counts differ")
        options = tuple(
            replace(exit_, enabled=enabled)
            for exit_, enabled in zip(defaults, snapshot.enabled, strict=True)
        )
        self._world_overlay = m, options
        return references

    def _world_hop(self, m: int, dest: int, tile: Tile | None, dry_run: bool) -> dict[str, object]:
        references = self._refresh_world(m)
        _, px, py = self.driver.world_position()
        world = self.worlds[m] = self.driver.world()
        reach = world_room(self.exits(m), world, (px >> 3, py >> 3), self.parity)
        chain = self.search(m, reach, dest, tile=tile)
        if chain is None:
            return {"result": "no-route", "map": hex(m), "reachable_exits": sorted(reach)}
        index = chain[0][1]
        target = self.exits(m)[index]
        info: dict[str, object] = {
            "map": hex(m),
            "world_exit": index,
            "rect": [target.x, target.y, target.w, target.h],
            "chain": format_chain(chain),
        }
        if dry_run:
            return {"result": "planned", **info}
        walk = world_nav(
            self.driver,
            (target.x, target.y, target.w, target.h),
            enter=True,
            entry=WorldEntry(m, index, references),
        )
        info["nav"] = {key: walk[key] for key in ("result", "map", "tile")}
        if walk["result"] != "map-change":
            return {"result": "nav-failed", **info}
        if self.driver.map_id() != target.dest_map:
            return {"result": "unexpected-map", **info}
        return {"result": "continue", **info}
