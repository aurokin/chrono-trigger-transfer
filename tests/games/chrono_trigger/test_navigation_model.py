from __future__ import annotations

from dataclasses import replace
from itertools import pairwise

import pytest

from saveconv.games.chrono_trigger.navigation import field, world
from saveconv.games.chrono_trigger.navigation.field import Grid, canon

SLOPES = bytes(66)

# char -> (p1, p2, p3, exit index, chest)
TILES: dict[str, tuple[int, int, int, int | None, bool]] = {
    ".": (0, 0, 1, None, False),
    "#": (0, 0, 0, None, False),
    "2": (0, 0, 2, None, False),
    "3": (0, 0, 3, None, False),
    "=": (0, 0, 4, None, False),
    "E": (0, 0, 1, 0, False),
    "F": (0, 0, 1, 1, False),
    "C": (0, 0, 1, None, True),
    "!": (0, 0x10, 1, None, False),
    "/": (1 << 2, 0, 1 << 3, None, False),  # whole tile uses the alternate part
    "q": (0x18 << 2, 0, 1, None, False),  # left half solid, right half walkable
    "d": (2 << 2, 0, 1, None, False),  # diagonal split: primary part walkable
    "L": (field.LADDER_SHAPE << 2, 0, 1, None, False),
}


def grid_from(rows: list[str], **options: object) -> Grid:
    """A 16x16 map; missing rows and columns are solid."""
    p1, blk = bytearray(0x1000), bytearray(0x1000)
    for row in range(16):
        blk[row * 256 + 0x80 : row * 256 + 0x100] = b"\x80" * 0x80
    for ty, line in enumerate(rows):
        for tx, char in enumerate(line):
            shape, p2, p3, exit_, chest = TILES[char]
            i = ty * 256 + tx
            p1[i], blk[i], blk[i + 0x40] = shape, p2, p3
            if exit_ is not None:
                blk[i + 0x80] = exit_
            if chest:
                blk[i + 0xC0] = 0
    grid = Grid(15, 15, bytes(p1), bytes(blk), SLOPES)
    return replace(grid, **options)  # pyright: ignore[reportArgumentType]


ROOM = [
    "################",
    "#......#.......#",
    "#......#.......#",
    "#..............#",
    "#......#.......#",
    "#......#.......E",
    "################",
]


def test_split_parts_follow_whole_quadrant_and_diagonal_shapes() -> None:
    assert field.split_part(0, 0x0A, 0x10, 0x10, SLOPES) == (2, 0)
    assert field.split_part(1 << 2, 0x0A, 0x10, 0x10, SLOPES) == (1, 0)
    quadrant_cases = {
        0x18: ((0x10, 0x10), (0x90, 0x10)),
        0x19: ((0x10, 0x10), (0x10, 0x90)),
        0x1A: ((0x10, 0x90), (0x90, 0x90)),
        0x1B: ((0x90, 0x90), (0x10, 0x90)),
        0x1C: ((0x90, 0x10), (0x10, 0x10)),
        0x1D: ((0x10, 0x10), (0x90, 0x10)),
    }
    for shape, (alternate, primary) in quadrant_cases.items():
        assert field.split_part(shape << 2, 0x0A, *alternate, SLOPES) == (1, 0), hex(shape)
        assert field.split_part(shape << 2, 0x0A, *primary, SLOPES) == (2, 0), hex(shape)
    assert field.split_part(0x30 << 2, 0x0A, 0x10, 0x10, SLOPES) == (2, 0)
    # Diagonal: slope 0 has shift 1 and inverts x; slope 1 has no x term (shift 256).
    slopes = bytearray(66)
    slopes[0] = 0x81
    slopes[1], slopes[45] = 0x00, 0x80
    assert field.split_part(2 << 2, 0x2A, 0x00, 0x00, bytes(slopes)) == (1, 0x20)
    assert field.split_part(2 << 2, 0x2A, 0xFE, 0xFC, bytes(slopes)) == (2, 0)
    assert field.split_part(3 << 2, 0x0A, 0x40, 0x00, bytes(slopes)) == (1, 0)


def test_passes_applies_levels_bridges_chests_and_bounds() -> None:
    grid = grid_from(["=23.C"])
    y = 0x80
    assert grid.passes(0x80, y, 1) == 1 and grid.passes(0x80, y, 3) is None  # bridge
    assert grid.passes(0x180, y, 1) is None and grid.passes(0x180, y, 2) == 2
    assert grid.passes(0x180, y, 3) == 2  # stairs level joins both floors
    assert grid.passes(0x280, y, 1) == 3 and grid.passes(0x380, y, 2) is None
    assert grid.passes(0x480, y, 1) == 1 and grid.passes(0x480, y, 1, True) is None
    assert grid.passes(-1, y, 1) is None and grid.passes(0x1000, y, 1) is None
    assert grid.probe(0x480, y, 1) == 2 and grid.probe(0x1000, y, 1) == 2
    assert grid.probe(0x380, y, 2) == 1 and grid.probe(0x380, y, 1) == 0
    assert grid.level_at(0x80, y, 2) == 2 and grid.level_at(0x280, y, 1) == 3
    opened = replace(grid, doors=frozenset({(5, 0)}))
    assert opened.passes(0x580, y, 2) == 2 and opened.probe(0x580, y, 2) == 0


def test_straight_walking_moves_one_speed_per_frame() -> None:
    grid = grid_from(ROOM)
    x, y = canon(2, 3)
    assert grid.frame(x, y, 1, 0, 1) == (x + 0x10, y, 1)
    assert grid.frame(x, y, 0, 1, 1) == (x, y + 0x10, 1)
    assert grid.frame(x, y, 1, 1, 1) == (x + 0x10, y + 0x10, 1)
    assert replace(grid, speed=0x20).frame(x, y, -1, 0, 1) == (x - 0x20, y, 1)


def test_clipping_a_corner_slides_around_it() -> None:
    grid = grid_from(ROOM)
    # The box top (y - 0x70) is in row 2 while the centre is in row 3: the wall at
    # (7, 2) catches the top corner walking right, and the game slides the leader down.
    x, y = 6 * 256 + 0x80, 3 * 256 + 0x50
    assert grid.frame(x, y, 1, 0, 1) == (x, y + 0x10, 1)
    # The mirror case: walking up with the left corner under wall (7, 2) slides right.
    x, y = 8 * 256 + 0x60, 3 * 256 + 0x70
    assert grid.frame(x, y, 0, -1, 1) == (x + 0x10, y - 0x10, 1)


def test_a_slide_stops_where_the_tile_below_turns_solid() -> None:
    # Tile (2, 1) is walkable above sy 0x64 and solid below it (a diagonal split).
    grid = grid_from(["####", "..d.", "...."])
    slopes = bytearray(66)
    slopes[22] = 0x18
    grid = replace(grid, slopes=bytes(slopes))
    assert grid.frame(0x190, 0x158, 1, 0, 1) is None


def test_walls_chests_and_objects_block() -> None:
    grid = grid_from(ROOM)
    x, y = 0x170, canon(1, 3)[1]  # the box's left edge touches the wall column
    assert grid.frame(x, y, -1, 0, 1) is None
    assert grid.frame(x, y, -1, -1, 1) is None
    chest = grid_from(["#####", "#.C.#", "#####"])
    assert chest.frame(*canon(1, 1), 1, 0, 1) is None
    blocker = replace(grid, objects=((x + 0x100, y), (x, y + 0xC0)))
    assert blocker.frame(x, y, 1, 0, 1) is None
    assert blocker.frame(x, y, 1, 1, 1) is None
    assert blocker.frame(x, y, 0, 1, 1) is None


def test_every_accepted_frame_moves_with_or_across_the_pressed_direction() -> None:
    rows = [
        "................",
        ".#..C...#..q....",
        "...#......##....",
        "..2223.......!..",
        "..2..3..=.......",
        ".......###.....E",
        "...#/.....#.....",
        "................",
    ]
    grids = [
        grid_from(rows),
        grid_from(rows, doors=frozenset({(8, 1)}), objects=((0x480, 0x5B8),)),
        grid_from(rows, speed=0x20),
    ]
    accepted = 0
    for grid in grids:
        for ty in range(8):
            for tx in range(16):
                for sx in range(0x00, 0x100, 0x30):
                    for sy in range(0x00, 0x100, 0x30):
                        for dx, dy in field.DIRS:
                            for level in (1, 2, 3):
                                x, y = tx * 256 + sx, ty * 256 + sy
                                moved = grid.frame(x, y, dx, dy, level)
                                if moved is None:
                                    continue
                                accepted += 1
                                mx, my = moved[0] - x, moved[1] - y
                                assert (mx, my) != (0, 0)
                                assert mx * dx >= 0 and my * dy >= 0
                                assert max(abs(mx), abs(my)) <= grid.speed
                                assert grid.passes(moved[0], moved[1], level) == moved[2]
    assert accepted > 1000


def test_simulate_stops_at_walls_goals_and_exits() -> None:
    grid = grid_from(ROOM)
    start = (0x170, canon(1, 3)[1], 1)
    end, used, status = field.simulate(grid, start, -1, 0, 8)
    assert (end, used, status) == (start, 0, "blocked")
    end, used, status = field.simulate(grid, start, 1, 0, 4)
    assert (end, used, status) == ((start[0] + 0x40, start[1], 1), 4, "ok")
    goals = {(2, 3): (0, 0xFF, 0, 0xFF)}
    assert field.simulate(grid, start, 1, 0, 64, goals)[2] == "goal"
    near_exit = (*canon(14, 5), 1)
    assert field.simulate(grid, near_exit, 1, 0, 64)[2] == "exit"


def _walk(grid: Grid, start: tuple[int, int, int], moves: list[field.Move]) -> tuple[int, int]:
    point = start
    for dx, dy, frames in moves:
        point, _, _ = field.simulate(grid, point, dx, dy, frames)
    return point[0] >> 8, point[1] >> 8


def test_plan_finds_a_path_around_walls_that_simulation_confirms() -> None:
    grid = grid_from(ROOM)
    start = (*canon(2, 1), 1)
    goals = {(10, 1): (0, 0xFF, 0, 0xFF)}
    moves = field.plan(grid, start, goals)
    assert moves is not None
    assert _walk(grid, start, moves) == (10, 1)
    orthogonal = field.plan(grid, start, goals, diagonal=False)
    assert orthogonal is not None and all(not (dx and dy) for dx, dy, _ in orthogonal)
    merged = field.runs(moves)
    assert sum(n for *_, n in merged) == sum(n for *_, n in moves)
    assert all(a[:2] != b[:2] for a, b in pairwise(merged))


def test_plan_avoids_other_exits_blocked_moves_and_gives_up() -> None:
    grid = grid_from(["#####", "#.E.#", "#####"])
    start = (*canon(1, 1), 1)
    assert field.plan(grid, start, {(3, 1): (0, 0xFF, 0, 0xFF)}) is None
    assert field.plan(grid, start, {(2, 1): (0, 0xFF, 0, 0xFF)}) is not None
    open_room = grid_from(ROOM)
    start = (*canon(1, 1), 1)
    goals = {(5, 1): (0, 0xFF, 0, 0xFF)}
    blocked = frozenset((1, 1, dx, dy) for dx, dy in field.DIRS)
    assert field.plan(open_room, start, goals, blocked=blocked) is None
    assert field.plan(open_room, start, goals, limit=1) is None


def test_suspected_doors_are_found_and_cost_extra() -> None:
    grid = grid_from(["#######", "#..#..#", "#######"])
    assert field.door_tiles(grid, set()) == frozenset({(3, 1)})
    assert field.door_tiles(grid, {(3, 1)}) == frozenset()
    start, goals = (*canon(1, 1), 1), {(5, 1): (0, 0xFF, 0, 0xFF)}
    assert field.plan(grid, start, goals) is None
    moves = field.plan(replace(grid, doors=field.door_tiles(grid, set())), start, goals)
    assert moves is not None and field.runs(moves)[0][:2] == (1, 0)
    assert not grid_from(["#E#", "...", "#.#"]).door_candidate(1, 0, 0, 1)


def test_triggers_cost_extra_but_stay_walkable() -> None:
    grid = grid_from(["#######", "#..!..#", "#.....#", "#######"])
    moves = field.plan(grid, (*canon(1, 1), 1), {(5, 1): (0, 0xFF, 0, 0xFF)})
    assert moves is not None


def test_explore_reports_reachable_exits_with_frames() -> None:
    grid = grid_from(ROOM)
    found = field.explore(grid, (*canon(1, 1), 1))
    assert list(found) == [0] and found[0] > 0
    assert field.explore(grid, (*canon(1, 1), 1), limit=1) == {}
    two = grid_from(["#######", "#E...F#", "#######"])
    assert set(field.explore(two, (*canon(3, 1), 1))) == {0, 1}


def test_render_marks_every_tile_kind() -> None:
    grid = grid_from(["#.2E!=q", "C/3...."])
    text = field.render(grid, {(1, 1): "@"}, 1, (0, 0, 6, 1))
    assert text.splitlines() == ["    0000000", "    0123456", "  0 #.2E!=+", "  1 +@3...."]
    assert len(field.render(grid, {}, 1).splitlines()) == 18


def _world(blocked: set[tuple[int, int]]) -> world.World:
    blocks = bytearray(world.BLOCKS_SIZE)
    for bx, by in blocked:
        blocks[by * 0x60 + bx] = 1
    props = bytearray(world.PROPS_SIZE)
    props[2] = props[3] = 0x33  # block 1: every quarter blocks steps
    return world.World(bytes(blocks), bytes(props))


def test_world_steps_sample_the_targets_upper_neighbours() -> None:
    land = _world({(5, 5)})  # world tiles (10..11, 10..11) are blocked samples
    assert land.blocked(10, 10) and land.blocked(11, 11) and not land.blocked(12, 10)
    assert not land.step_ok((10, 10), (0, 1)) and not land.step_ok((11, 12), (0, -1))
    assert land.step_ok((12, 12), (1, 0))
    one = _world(set())
    odd = world.World(one.blocks, bytes([0x10, 0x02]) + bytes(world.PROPS_SIZE - 2))
    assert odd.blocked(0, 0) and odd.blocked(1, 1)
    assert not odd.blocked(1, 0) and not odd.blocked(0, 1)


def test_world_plan_detours_wraps_and_reports_distances() -> None:
    land = _world({(5, y) for y in range(0, 0x40) if y != 20})
    path = world.plan(land, (8, 12), {(14, 12)})
    assert path is not None and len(path) > 6
    x, y = 8, 12
    for dx, dy in path:
        assert land.step_ok((x, y), (dx, dy))
        x, y = x + dx, y + dy
    assert (x, y) == (14, 12)
    assert world.plan(land, (1, 1), {(0xBF, 1)}) == [(-1, 0), (-1, 0)]
    walled = _world({(x, y) for x in (5, 50) for y in range(0x40)})  # the world wraps
    assert world.plan(walled, (8, 12), {(14, 12)}) is None
    distance = world.distances(land, (8, 12))
    assert distance[(8, 12)] == 0 and distance[(9, 12)] == 1
    assert world.step_runs([(1, 0), (1, 0), (0, 1)]) == [((1, 0), 2), ((0, 1), 1)]


def test_world_render_marks_the_centre() -> None:
    text = world.render(_world({(5, 5)}), (11, 11), radius=1)
    assert text.splitlines() == ["  10 .##..", "  11 .#@..", "  12 ....."]


@pytest.mark.parametrize("speed,frames", [(0x10, 4), (0x20, 2), (0x80, 1)])
def test_lattice_moves_are_four_pixels(speed: int, frames: int) -> None:
    assert field.lattice_frames(replace(grid_from(ROOM), speed=speed)) == frames


def test_moves_that_slide_inside_their_own_cell_are_extended() -> None:
    """Truce Canyon 0x70: entering the one-tile ladder column, a corner slide spent the
    whole move inside the start's 4 px cell, so some start offsets found no path."""
    rows = ["################", "#..............#", "#######.########", "#######.########"]
    rows += ["#..............#", "#..............#", "################"]
    goal = {(7, 1): (0, 0xFF, 0, 0xFF)}
    assert field.plan(grid_from(rows), (0x880, 0x4A0, 1), goal) is not None


def test_ds_climbs_ladders_at_the_snes_speed() -> None:
    """Truce Canyon 0x70 column 8: the DS leader moved 0x10 per frame on the ladder."""
    rows = ["#####", "#E..#", "##L##", "##L##", "#...#", "#####"]
    ds = grid_from(rows, speed=0x20)
    assert ds.frame(*canon(2, 4), 0, -1, 1) == (0x280, 0x498, 1)  # edge still in row 4
    assert ds.frame(0x280, 0x470, 0, -1, 1) == (0x280, 0x460, 1)  # edge enters the ladder
    assert ds.frame(0x280, 0x1F0, 0, 1, 1) == (0x280, 0x200, 1)  # centre enters it
    assert replace(ds, speed=0x10).frame(0x280, 0x470, 0, -1, 1) == (0x280, 0x460, 1)
    start = (*canon(2, 4), 1)
    assert field.plan(ds, start, {(3, 1): (0, 0xFF, 0, 0xFF)}) is not None
    assert 0 in field.explore(ds, start)
