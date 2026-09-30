"""World-map (0x1F0-0x1F7) collision model and breadth-first planner.

The map is 0x60 x 0x40 blocks of 16 px (row stride 0x60). Block properties are two bytes
per block id, ``props[id * 2 + (ty & 1)]``: high nibble for even x, low for odd. Positions
are 8 px world tiles, the unit of ``rt where`` world_xy. Before each step the game samples
the target's upper-left and upper neighbours and cancels the step if either nibble has
bit 0 or 1 set (C23A56, C239D5, C239C3).
"""

from __future__ import annotations

from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass

WIDTH, HEIGHT = 0xC0, 0x80
DIRECTIONS: dict[tuple[int, int], str] = {
    (1, 0): "right",
    (-1, 0): "left",
    (0, 1): "down",
    (0, -1): "up",
}
# The tile of a 2x2 exit where A usually registers, as (x parity, y parity).
ENTRY_PARITY = {"snes": (1, 1), "ds": (1, 0)}
BLOCKS_SIZE, PROPS_SIZE = 0x1800, 0x200

Tile = tuple[int, int]
Step = tuple[int, int]


@dataclass(frozen=True)
class World:
    blocks: bytes
    props: bytes

    def blocked(self, tx: int, ty: int) -> bool:
        tx, ty = tx % WIDTH, ty % HEIGHT
        value = self.props[self.blocks[(ty >> 1) * 0x60 + (tx >> 1)] * 2 + (ty & 1)]
        nibble = value & 0x0F if tx & 1 else value >> 4
        return bool(nibble & 3)

    def step_ok(self, tile: Tile, step: Step) -> bool:
        nx, ny = tile[0] + step[0], tile[1] + step[1]
        return not (self.blocked(nx - 1, ny - 1) or self.blocked(nx, ny - 1))


def _neighbours(world: World, tile: Tile) -> Iterator[tuple[Tile, Step]]:
    for step in DIRECTIONS:
        if world.step_ok(tile, step):
            yield ((tile[0] + step[0]) % WIDTH, (tile[1] + step[1]) % HEIGHT), step


def plan(world: World, start: Tile, goal: set[Tile]) -> list[Step] | None:
    """Fewest steps from ``start`` to any goal tile, or None."""
    previous: dict[Tile, tuple[Tile, Step]] = {}
    queue = deque([start])
    seen = {start}
    while queue:
        tile = queue.popleft()
        if tile in goal:
            path: list[Step] = []
            while tile in previous:
                tile, step = previous[tile]
                path.append(step)
            return path[::-1]
        for nxt, step in _neighbours(world, tile):
            if nxt not in seen:
                seen.add(nxt)
                previous[nxt] = (tile, step)
                queue.append(nxt)
    return None


def distances(world: World, start: Tile) -> dict[Tile, int]:
    """Step counts from ``start`` to every reachable tile."""
    distance = {start: 0}
    queue = deque([start])
    while queue:
        tile = queue.popleft()
        for nxt, _step in _neighbours(world, tile):
            if nxt not in distance:
                distance[nxt] = distance[tile] + 1
                queue.append(nxt)
    return distance


def step_runs(path: list[Step]) -> list[tuple[Step, int]]:
    merged: list[tuple[Step, int]] = []
    for step in path:
        if merged and merged[-1][0] == step:
            merged[-1] = (step, merged[-1][1] + 1)
        else:
            merged.append((step, 1))
    return merged


def render(world: World, center: Tile, radius: int = 20) -> str:
    """ASCII window around ``center``: '#' blocked sample, '.' clear, '@' the centre."""
    cx, cy = center
    lines: list[str] = []
    for ty in range(cy - radius, cy + radius + 1):
        row = "".join(
            "@" if (tx, ty) == center else "#" if world.blocked(tx, ty) else "."
            for tx in range(cx - 2 * radius, cx + 2 * radius + 1)
        )
        lines.append(f"{ty:4d} {row}")
    return "\n".join(lines)
