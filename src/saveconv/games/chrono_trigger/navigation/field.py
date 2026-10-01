"""Field-map collision model and planners (US SNES rules; the DS keeps the same planes).

Positions are raw units: 256 per 16 px tile. The leader box spans x-0x70..x+0x70 and
y-0x70..y; each walking frame probes its leading corners (C08AB5..C08E20) and the centre
must pass (C09C5C). Per tile ``i = ty * 256 + tx`` the planes hold:

- ``p1[i]`` (7E30C0): bits 2-7 split shape; whole tile, diagonal (tables C09BF5) or quadrant.
  Shape 0x1E marks ladders (Truce Canyon 0x70 column 8): the DS climbs them at the SNES
  walking speed 0x10 instead of its own 0x20, measured live; the SNES keeps 0x10.
- ``blk[i]`` (7E7000): P2; bit 4 touch trigger, bits 0-3 conveyor (not modelled).
- ``blk[i + 0x40]`` (7E7040): P3; walk level in bits 0-1 (0 solid, 1/2 floors, 3 joins
  both) and bridge bit 2 for the primary part, bits 3-4 and 5 for the alternate part.
- ``blk[i + 0x80]`` (7E7080): exit index, bit 7 set when none.
- ``blk[i + 0xC0]`` (7E70C0): chest index; bit 7 clear is a hard block for probes.
"""

from __future__ import annotations

import heapq
from collections.abc import Callable
from dataclasses import dataclass, field

HALF = 0x70
CANON_X, CANON_Y = 0x80, 0xB8  # where a leader standing on a tile usually rests
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))
PLAN_LIMIT = 60000
DOOR_COST = 25
TRIGGER_COST = 2
INFINITY = 1 << 30
LADDER_SHAPE = 0x1E
LADDER_SPEED = 0x10

Tile = tuple[int, int]
Point = tuple[int, int, int]  # x, y, walk level
Move = tuple[int, int, int]  # dx, dy, frames
Goals = dict[Tile, tuple[int, int, int, int]]  # tile -> accepted sub-tile box x0, x1, y0, y1
Cell = tuple[int, int, int]

_QUADRANTS: dict[int, Callable[[int, int], bool]] = {
    0x18: lambda sx, _sy: sx < 0x80,
    0x19: lambda _sx, sy: sy < 0x80,
    0x1A: lambda sx, sy: sx < 0x80 <= sy,
    0x1B: lambda sx, sy: sx >= 0x80 and sy >= 0x80,
    0x1C: lambda sx, sy: sy < 0x80 <= sx,
    0x1D: lambda sx, sy: sx < 0x80 and sy < 0x80,
}


def _diagonal_alternate(shape: int, sx: int, sy: int, slopes: bytes) -> bool:
    control = slopes[shape]
    shift = control & 0x7F or 256
    value = sx >> shift if shift < 16 else 0
    if control & 0x80:
        value ^= 0xFF
    return bool((slopes[44 + shape] ^ ((slopes[22 + shape] + value - (sy >> 2)) & 0xFF)) & 0x80)


def _alternate(shape: int, sx: int, sy: int, slopes: bytes) -> bool:
    if shape < 2:
        return shape == 1
    if shape < 0x18:
        return _diagonal_alternate(shape - 2, sx, sy, slopes)
    rule = _QUADRANTS.get(shape)
    return rule is not None and rule(sx, sy)


def split_part(p1: int, p3: int, sx: int, sy: int, slopes: bytes) -> tuple[int, int]:
    """Walk level and bridge flag of the sub-tile point (sx, sy), as C09AD3 computes them."""
    if _alternate(p1 >> 2, sx, sy, slopes):
        return (p3 >> 3) & 3, p3 & 0x20
    return p3 & 3, p3 & 4


def level_after(walk: int, bridge: int, previous: int) -> int:
    """The level the game holds after the centre stands on a part (C09D54)."""
    return previous if bridge or walk == 0 else walk


def canon(tx: int, ty: int) -> tuple[int, int]:
    return tx * 256 + CANON_X, ty * 256 + CANON_Y


@dataclass
class Grid:
    mask_x: int
    mask_y: int
    p1: bytes
    blk: bytes
    slopes: bytes
    objects: tuple[tuple[int, int], ...] = ()  # solid non-party objects
    doors: frozenset[Tile] = frozenset()  # planning only: suspected doors treated as open
    speed: int = 0x10  # units per walking frame (SNES 0x10, DS 0x20)
    slide: int = 0x10  # corner slide per frame
    _memo: dict[tuple[int, int], tuple[int, int]] = field(
        default_factory=dict[tuple[int, int], tuple[int, int]], init=False, repr=False
    )

    @property
    def width(self) -> int:
        return self.mask_x + 1

    @property
    def height(self) -> int:
        return self.mask_y + 1

    def idx(self, x: int, y: int) -> int:
        return ((y >> 8) & self.mask_y) * 256 + ((x >> 8) & self.mask_x)

    def exit_at(self, tx: int, ty: int) -> int | None:
        value = self.blk[(ty & self.mask_y) * 256 + (tx & self.mask_x) + 0x80]
        return None if value & 0x80 else value

    def trigger_at(self, tx: int, ty: int) -> bool:
        return bool(self.blk[(ty & self.mask_y) * 256 + (tx & self.mask_x)] & 0x10)

    def part(self, x: int, y: int) -> tuple[int, int]:
        hit = self._memo.get((x, y))
        if hit is None:
            i = self.idx(x, y)
            hit = split_part(self.p1[i], self.blk[i + 0x40], x & 0xFF, y & 0xFF, self.slopes)
            self._memo[(x, y)] = hit
        return hit

    def inside(self, x: int, y: int) -> bool:
        return x >= 0 and y >= 0 and (x >> 8) <= self.mask_x and (y >> 8) <= self.mask_y

    def door(self, x: int, y: int) -> bool:
        return (x >> 8, y >> 8) in self.doors

    def hard_block(self, x: int, y: int) -> bool:
        return not self.blk[self.idx(x, y) + 0xC0] & 0x80

    def passes(self, x: int, y: int, level: int, probe: bool = False) -> int | None:
        """Return the level after entering the point, or None when it is blocked."""
        if not self.inside(x, y):
            return None
        if self.door(x, y):
            return level
        if probe and self.hard_block(x, y):
            return None
        walk, bridge = self.part(x, y)
        if bridge:
            return level if level != 3 else None
        if walk == 0:
            return None
        return walk if 3 in (walk, level) or walk == level else None

    def probe(self, x: int, y: int, level: int) -> int:
        """C08A9E: 0 passable, 1 blocked, 2 hard block (outside or chest)."""
        if self.door(x, y):
            return 0
        if not self.inside(x, y) or self.hard_block(x, y):
            return 2
        return 0 if self.passes(x, y, level) is not None else 1

    def object_hit(self, px: int, py: int) -> bool:
        return any(abs(ox - px) < 0xE0 and abs(oy - py) < 0xE0 for ox, oy in self.objects)

    def apply(self, x: int, y: int, level: int) -> Point | None:
        new = self.passes(x, y, level)
        return None if new is None else (x, y, new)

    def frame(self, x: int, y: int, dx: int, dy: int, level: int) -> Point | None:
        """One walking frame with d-pad (dx, dy), including the game's corner slides.

        Diagonal moves are accepted only when no probe is blocked; the game's diagonal
        slide handlers were not transcribed.
        """
        if dx and dy:
            return self._diagonal(x, y, dx, dy, level)
        if dx:
            return self._horizontal(x, y, dx, level)
        return self._vertical(x, y, dy, level)

    def _diagonal(self, x: int, y: int, dx: int, dy: int, level: int) -> Point | None:
        nx, ny = x + dx * self.speed, y + dy * self.speed
        ex = nx + HALF * dx
        ey = ny if dy > 0 else ny - HALF
        corners = ((ex, ny), (ex, ny - HALF), (nx - HALF, ey), (nx + HALF, ey))
        if any(self.probe(px, py, level) for px, py in corners):
            return None
        if self.object_hit(ex, ny - 0x40) or self.object_hit(nx, ey):
            return None
        return self.apply(nx, ny, level)

    def _horizontal(self, x: int, y: int, dx: int, level: int) -> Point | None:
        nx = x + dx * self.speed
        edge = nx + HALF * dx
        if self.object_hit(edge, y - 0x40):
            return None
        bottom = self.probe(edge, y, level)
        if bottom == 2:
            return None
        back = edge - dx * self.speed
        if bottom == 0:
            return self._top_corner(x, y, nx, edge, back, level)
        return self._bottom_corner(x, y, nx, edge, back, level)

    def _top_corner(
        self, x: int, y: int, nx: int, edge: int, back: int, level: int
    ) -> Point | None:
        """Bottom corner clear: walk on, or slide down past a blocked top corner."""
        if self.probe(edge, y - HALF, level) == 0:
            return self.apply(nx, y, level)
        down = y + self.slide
        if self.probe(edge, down, level):
            return None
        if self.probe(edge, down - HALF, level) == 0:
            return self.apply(nx, down, level)
        return None if self.probe(back, down, level) else self.apply(x, down, level)

    def _bottom_corner(
        self, x: int, y: int, nx: int, edge: int, back: int, level: int
    ) -> Point | None:
        """Bottom corner blocked: slide up when the top corner is clear."""
        if self.probe(edge, y - HALF, level):
            return None
        up = y - self.slide
        if self.probe(edge, up, level) == 0:
            return None if self.probe(edge, up - HALF, level) else self.apply(nx, up, level)
        return None if self.probe(back, up - HALF, level) else self.apply(x, up, level)

    def step_speed(self, x: int, y: int, dx: int, dy: int) -> int:
        """Units per frame of a step: a vertical step whose centre or leading edge would
        enter a ladder tile is capped at LADDER_SPEED (DS, measured in 0x70)."""
        if dx or self.speed <= LADDER_SPEED:
            return self.speed
        ny = y + dy * self.speed
        edge = ny if dy > 0 else ny - HALF
        shapes = (self.p1[self.idx(x, ny)] >> 2, self.p1[self.idx(x, edge)] >> 2)
        return LADDER_SPEED if LADDER_SHAPE in shapes else self.speed

    def _vertical(self, x: int, y: int, dy: int, level: int) -> Point | None:
        speed = self.step_speed(x, y, 0, dy)
        ny = y + dy * speed
        edge = ny if dy > 0 else ny - HALF
        old = edge - dy * speed
        if self.object_hit(x, edge):
            return None
        left = self.probe(x - HALF, edge, level)
        if left == 0:
            right = self.probe(x + HALF, edge, level)
            if right == 0:
                return self.apply(x, ny, level)
            return None if right == 2 else self._slide(x, y, ny, edge, old, -1, level)
        if left == 2 or self.probe(x + HALF, edge, level):
            return None
        return self._slide(x, y, ny, edge, old, 1, level)

    def _slide(
        self, x: int, y: int, ny: int, edge: int, old: int, side: int, level: int
    ) -> Point | None:
        """One vertical corner is blocked: slide sideways toward ``side``."""
        shift = self.slide * side
        far = x + HALF * side + shift
        if self.probe(x - HALF * side + shift, edge, level) == 0:
            return None if self.probe(far, edge, level) else self.apply(x + shift, ny, level)
        return None if self.probe(far, old, level) else self.apply(x + shift, y, level)

    def level_at(self, x: int, y: int, previous: int) -> int:
        return level_after(*self.part(x, y), previous)

    def standable(self, tx: int, ty: int, level: int) -> bool:
        x, y = canon(tx, ty)
        corners = ((x - HALF, y), (x + HALF, y), (x - HALF, y - HALF), (x + HALF, y - HALF))
        return self.passes(x, y, level) is not None and all(
            self.passes(px, py, level, True) is not None for px, py in corners
        )

    def standable_any(self, tx: int, ty: int) -> bool:
        return any(self.standable(tx, ty, level) for level in (1, 2, 3))

    def door_candidate(self, tx: int, ty: int, dx: int, dy: int) -> bool:
        """A one-tile solid barrier between standable tiles along (dx, dy): maybe a door.

        Closed doors are solid in the planes until the leader pushes into them.
        """
        if self.exit_at(tx, ty) is not None or self.standable_any(tx, ty):
            return False
        return self.standable_any(tx - dx, ty - dy) and self.standable_any(tx + dx, ty + dy)


def door_tiles(grid: Grid, exclude: set[Tile]) -> frozenset[Tile]:
    return frozenset(
        (tx, ty)
        for ty in range(grid.height)
        for tx in range(grid.width)
        if (tx, ty) not in exclude
        and (grid.door_candidate(tx, ty, 0, 1) or grid.door_candidate(tx, ty, 1, 0))
    )


def _arrival(grid: Grid, x: int, y: int, goals: Goals | None) -> str | None:
    tile = (x >> 8, y >> 8)
    box = None if goals is None else goals.get(tile)
    if box is not None and box[0] <= (x & 0xFF) <= box[1] and box[2] <= (y & 0xFF) <= box[3]:
        return "goal"
    return "exit" if grid.exit_at(*tile) is not None else None


def simulate(
    grid: Grid, point: Point, dx: int, dy: int, frames: int, goals: Goals | None = None
) -> tuple[Point, int, str]:
    """Hold (dx, dy) for up to ``frames`` frames; return the end point, frames used, status.

    Status is ``ok``, ``blocked`` (stopped early), ``goal`` (the centre reached a goal box)
    or ``exit`` (the centre entered a non-goal exit tile, which would leave the map).
    """
    for used in range(frames):
        nxt = grid.frame(*point[:2], dx, dy, point[2])
        if nxt is None or nxt[:2] == point[:2]:
            return point, used, "blocked"
        point = nxt
        status = _arrival(grid, point[0], point[1], goals)
        if status is not None:
            return point, used + 1, status
    return point, frames, "ok"


def _cell(point: Point) -> Cell:
    return point[0] >> 6, point[1] >> 6, point[2]


def lattice_frames(grid: Grid) -> int:
    """Frames per planner move: 0x40 units (4 px) at full walking speed."""
    return max(1, 0x40 // grid.speed)


def _move(grid: Grid, node: Point, dx: int, dy: int, goals: Goals | None) -> tuple[Point, int, str]:
    """One planner move of ``lattice_frames``, doubled when it ends in the node's own 4 px
    cell: a corner slide or a slow ladder can spend a whole move there, and the search
    would drop the result as a costlier copy of the node itself."""
    frames = lattice_frames(grid)
    point, used, status = simulate(grid, node, dx, dy, frames, goals)
    if status == "ok" and _cell(point) == _cell(node):
        point, more, status = simulate(grid, point, dx, dy, frames, goals)
        used += more
    return point, used, status


@dataclass
class _Search:
    """Hybrid A* over exact positions, deduplicated on a 4 px cell grid."""

    grid: Grid
    goals: Goals
    directions: tuple[tuple[int, int], ...]
    blocked: frozenset[tuple[int, int, int, int]]
    best: dict[Cell, int] = field(default_factory=dict[Cell, int])
    previous: dict[Point, tuple[Point, Move]] = field(
        default_factory=dict[Point, tuple[Point, Move]]
    )
    heap: list[tuple[int, int, Point]] = field(default_factory=list[tuple[int, int, Point]])

    def heuristic(self, point: Point) -> int:
        tx, ty = point[0] >> 8, point[1] >> 8
        near_x = min(abs(tx - gx) for gx, _ in self.goals)
        near_y = min(abs(ty - gy) for _, gy in self.goals)
        return max(near_x, near_y) * 16

    def run(self, start: Point, limit: int) -> list[Move] | None:
        self.best[_cell(start)] = 0
        self.heap.append((self.heuristic(start), 0, start))
        expanded = 0
        while self.heap and expanded < limit:
            _, cost, node = heapq.heappop(self.heap)
            if cost > self.best[_cell(node)]:
                continue
            expanded += 1
            found = self._expand(node, cost)
            if found is not None:
                return found
        return None

    def _expand(self, node: Point, cost: int) -> list[Move] | None:
        for dx, dy in self.directions:
            if (node[0] >> 8, node[1] >> 8, dx, dy) in self.blocked:
                continue
            nxt, used, status = _move(self.grid, node, dx, dy, self.goals)
            if used == 0 or status == "exit":
                continue
            if status == "goal":
                return self._path(node, (dx, dy, used))
            self._relax(node, nxt, (dx, dy, used), cost + self._cost(nxt, dx, dy, used))
        return None

    def _cost(self, point: Point, dx: int, dy: int, used: int) -> int:
        tile = (point[0] >> 8, point[1] >> 8)
        cost = used * self.grid.speed // 0x10 + (1 if dx and dy else 0)
        cost += DOOR_COST if tile in self.grid.doors else 0
        return cost + (TRIGGER_COST if self.grid.trigger_at(*tile) else 0)

    def _relax(self, node: Point, nxt: Point, move: Move, cost: int) -> None:
        cell = _cell(nxt)
        if cost < self.best.get(cell, INFINITY):
            self.best[cell] = cost
            self.previous[nxt] = (node, move)
            heapq.heappush(self.heap, (cost + self.heuristic(nxt), cost, nxt))

    def _path(self, node: Point, last: Move) -> list[Move]:
        moves = [last]
        while node in self.previous:
            node, move = self.previous[node]
            moves.append(move)
        return moves[::-1]


def plan(
    grid: Grid,
    start: Point,
    goals: Goals,
    *,
    diagonal: bool = True,
    blocked: frozenset[tuple[int, int, int, int]] = frozenset(),
    limit: int = PLAN_LIMIT,
) -> list[Move] | None:
    """Moves of ``lattice_frames`` each that bring the centre into a goal box, or None.

    Each move goes through ``Grid.frame``, so predicted positions are exact when the
    model is right. Non-goal exit tiles are never entered; ``blocked`` holds
    (tile x, tile y, dx, dy) moves that failed live.
    """
    directions = DIRS if diagonal else DIRS[:4]
    return _Search(grid, goals, directions, blocked).run(start, limit)


def explore(grid: Grid, start: Point, limit: int = PLAN_LIMIT) -> dict[int, int]:
    """Uniform-cost flood from ``start``: {exit index: walking frames} for every exit reached."""
    best = {_cell(start): 0}
    heap = [(0, start)]
    found: dict[int, int] = {}
    expanded = 0
    while heap and expanded < limit:
        cost, node = heapq.heappop(heap)
        if cost > best[_cell(node)]:
            continue
        expanded += 1
        for dx, dy in DIRS:
            nxt, used, status = _move(grid, node, dx, dy, None)
            if used:
                _visit(grid, nxt, cost + used, status == "exit", best, heap, found)
    return found


def _visit(
    grid: Grid,
    point: Point,
    cost: int,
    left: bool,
    best: dict[Cell, int],
    heap: list[tuple[int, Point]],
    found: dict[int, int],
) -> None:
    if left:
        index = grid.exit_at(point[0] >> 8, point[1] >> 8)
        if index is not None and cost < found.get(index, INFINITY):
            found[index] = cost
        return
    cell = _cell(point)
    if cost < best.get(cell, INFINITY):
        best[cell] = cost
        heapq.heappush(heap, (cost, point))


def runs(moves: list[Move]) -> list[Move]:
    """Merge consecutive moves in one direction into (dx, dy, frames) runs."""
    merged: list[Move] = []
    for dx, dy, frames in moves:
        if merged and merged[-1][:2] == (dx, dy):
            merged[-1] = (dx, dy, merged[-1][2] + frames)
        else:
            merged.append((dx, dy, frames))
    return merged


def _tile_char(grid: Grid, tx: int, ty: int, level: int) -> str:
    if grid.exit_at(tx, ty) is not None:
        return "E"
    if grid.trigger_at(tx, ty):
        return "!"
    walk, bridge = grid.part(*canon(tx, ty))
    if bridge:
        return "="
    if walk == 0:
        return "#"
    if not grid.standable(tx, ty, walk):
        return "+"
    return "." if walk == level else str(walk)


def render(
    grid: Grid,
    marks: dict[Tile, str],
    level: int,
    window: tuple[int, int, int, int] | None = None,
) -> str:
    """ASCII map: '.' walkable at ``level``, digits other levels, '#' solid, '+' partly solid,
    '=' bridge, 'E' exit, '!' touch trigger; ``marks`` override tiles."""
    x0, y0, x1, y1 = window or (0, 0, grid.mask_x, grid.mask_y)
    columns = range(x0, x1 + 1)
    lines = [
        "    " + "".join(str(x // 10 % 10) for x in columns),
        "    " + "".join(str(x % 10) for x in columns),
    ]
    for ty in range(y0, y1 + 1):
        row = (marks.get((tx, ty)) or _tile_char(grid, tx, ty, level) for tx in columns)
        lines.append(f"{ty:3d} " + "".join(row))
    return "\n".join(lines)
