"""Read collision planes and leader positions from a live SNES or DS session; press input.

SNES addresses are WRAM offsets (7E0000 = 0, 7F0000 = 0x10000). The DS port keeps the
SNES tile-plane buffers with the same 256-byte rows at 0x1D1000 (7E3000) and 0x1D5000
(7E7000), and mirrors SNES low WRAM 7E0000 + a at 0x1DE000 + a. Its copy of the map word
7E0100 goes stale: waking upstairs in the 600 A.D. Truce inn (0x75) left it on 0x74 and
taking the inn's stairs left its tuple at (14, 28). DS map and tuple therefore come from
the game object's location, as ``rt where`` reads them.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from saveconv.core.retroarch_session import Session, step
from saveconv.games.chrono_trigger.navigation.field import Grid
from saveconv.games.chrono_trigger.navigation.field import render as render_field
from saveconv.games.chrono_trigger.navigation.rom import NavigationError
from saveconv.games.chrono_trigger.navigation.world import (
    BLOCKS_SIZE,
    HEIGHT,
    PROPS_SIZE,
    WIDTH,
    World,
)
from saveconv.games.chrono_trigger.navigation.world import render as render_world
from saveconv.games.chrono_trigger.runtime_harness import DS_POINTER_WINDOW

READ_CHUNK = 2048
WORLD_MAPS = range(0x1F0, 0x1F8)

Position = tuple[int, int, int, int]  # map, x, y, walk level


@dataclass(frozen=True)
class Layout:
    map_word: int  # map id word, the location tuple (tile x, y) follows; DS: object offset
    tile_rows: int  # 7E3000 rows: P1 at +0xC0
    block_rows: int  # 7E7000 rows: P2 +0, P3 +0x40, exit +0x80, chest +0xC0
    masks: int  # width/height masks ($1D1E/$1D1F)
    world_blocks: int
    world_props: int
    world_xy: int  # leader pixel x word; y word follows 2 bytes later
    world_trigger: int  # matched world exit ($1B32), 0xFFFF when none
    speed: int  # field walking units per frame
    location_base: int | None = None  # pointer that ``map_word`` is relative to


SNES = Layout(0x100, 0x3000, 0x7000, 0x1D1E, 0x5800, 0x7000, 0x283, 0x1B32, 0x10)
DS = Layout(
    0x18, 0x1D1000, 0x1D5000, 0x75BF6, 0x1D3800, 0x1D5000, 0x1DE283, 0x1DFB32, 0x20, 0x708D4
)

SNES_LEADER_SLOT = 0x197  # party object slots at 0x197/0x199/0x19B
SNES_OBJECT_X, SNES_OBJECT_Y = 0x1800, 0x1880
SNES_WALK_LEVEL = 0x155
SNES_OBJECT_COUNT = 0x12000  # 7F2000
DS_PARTY_SLOT = 0x7213A  # actor = slot / 2
DS_ACTORS, DS_ACTOR_SIZE, DS_ACTOR_XY = 0x745DC, 0x58, 0x26
DS_BATTLE_ACTIVE = 0x119A7A
DS_WALK_LEVEL_POINTER = 0x773B4
DS_WALK_LEVEL_OFFSET = 0x2E155


@dataclass
class Driver:
    """One session's live reads plus logged, frame-exact input."""

    session: Session
    slopes: bytes
    log: list[str] = field(default_factory=list[str])
    world_rom_verified: bool = field(default=False, init=False, repr=False)

    @property
    def ds(self) -> bool:
        return self.session.platform == "ds"

    @property
    def layout(self) -> Layout:
        return DS if self.ds else SNES

    def read(self, address: int, size: int) -> bytes:
        client = self.session.client()
        return b"".join(
            client.read_memory(address + offset, min(READ_CHUNK, size - offset))
            for offset in range(0, size, READ_CHUNK)
        )

    def word(self, address: int) -> int:
        return int.from_bytes(self.read(address, 2), "little")

    def require_navigation(self) -> None:
        """Refuse active DS battles; retained enemy records also exist outside battle."""
        if self.ds and self.read(DS_BATTLE_ACTIVE, 1)[0] == 1:
            raise NavigationError("DS battle is active; navigation refused")

    def press(self, token: str) -> None:
        """Step one token. DS input lands a frame late, so a neutral frame completes moves."""
        self.require_navigation()
        step(self.session, token)
        self.log.append(token)
        if self.ds and not token.startswith("none"):
            self.require_navigation()
            step(self.session, "none:1")
            self.log.append("none:1")

    def _location(self) -> int:
        """Address of the map id word: SNES 7E0100, DS the game object's location."""
        base = self.layout.location_base
        if base is None:
            return self.layout.map_word
        raw_pointer = self.read(base, 4)
        if len(raw_pointer) != 4:
            raise NavigationError("DS location pointer read is incomplete")
        pointer = int.from_bytes(raw_pointer, "little")
        # Map and arrival coordinates share a four-byte location record.
        if (
            pointer not in DS_POINTER_WINDOW
            or pointer + self.layout.map_word + 4 > DS_POINTER_WINDOW.stop
        ):
            raise NavigationError("DS location pointer spans outside main RAM")
        return pointer - DS_POINTER_WINDOW.start + self.layout.map_word

    def map_id(self) -> int:
        return self.word(self._location()) & 0x1FF

    def arrival_tile(self) -> tuple[int, int]:
        """The live location tuple the game records on map changes."""
        tile = self.read(self._location() + 2, 2)
        return tile[0], tile[1]

    def state(self) -> Position:
        x, y = self._leader()
        return self.map_id(), x, y, self._level()

    def _leader(self) -> tuple[int, int]:
        if self.ds:
            actor = self.read(DS_PARTY_SLOT, 1)[0] // 2
            raw = self.read(DS_ACTORS + DS_ACTOR_SIZE * actor + DS_ACTOR_XY, 4)
            return int.from_bytes(raw[:2], "little"), int.from_bytes(raw[2:], "little")
        slot = self.read(SNES_LEADER_SLOT, 1)[0]
        return self.word(SNES_OBJECT_X + slot), self.word(SNES_OBJECT_Y + slot)

    def _level(self) -> int:
        if not self.ds:
            return self.read(SNES_WALK_LEVEL, 1)[0]
        # USA ARM9 getter 0202A46C reads this retained level, including on bridges.
        raw_pointer = self.read(DS_WALK_LEVEL_POINTER, 4)
        if len(raw_pointer) != 4:
            raise NavigationError("DS walk level pointer read is incomplete")
        pointer = int.from_bytes(raw_pointer, "little")
        address = pointer + DS_WALK_LEVEL_OFFSET
        if (
            pointer not in DS_POINTER_WINDOW
            or pointer % 4
            or address not in DS_POINTER_WINDOW
        ):
            raise NavigationError("DS walk level pointer is outside aligned main RAM")
        raw_level = self.read(address - DS_POINTER_WINDOW.start, 1)
        if len(raw_level) != 1:
            raise NavigationError("DS walk level read is incomplete")
        return raw_level[0]

    def grid(self) -> Grid:
        layout = self.layout
        mask_x, mask_y = self.read(layout.masks, 2)
        if self.ds:
            mask_x, mask_y = mask_x or 0x3F, mask_y or 0x3F
        size = (mask_y + 1) * 256
        rows = self.read(layout.tile_rows, size)
        blocks = bytearray(self.read(layout.block_rows, size))
        p1 = bytearray(size)
        for row in range(0, size, 256):
            p1[row : row + 64] = rows[row + 0xC0 : row + 0x100]
            if self.ds:  # the DS chest plane goes stale after transitions: model no chests
                blocks[row + 0xC0 : row + 0x100] = b"\x80" * 0x40
        objects = () if self.ds else self._objects()
        return Grid(
            mask_x, mask_y, bytes(p1), bytes(blocks), self.slopes, objects, speed=layout.speed
        )

    def _objects(self) -> tuple[tuple[int, int], ...]:
        """Solid, drawn, active non-party objects (C09923)."""
        count = min(self.read(SNES_OBJECT_COUNT, 1)[0], 0x3F)
        party = {self.read(SNES_LEADER_SLOT + 2 * i, 1)[0] for i in range(3)}
        drawn, status, solid, xs, ys = (
            self.read(address, 0x100)
            for address in (0xF00, 0x1100, 0x1B00, SNES_OBJECT_X, SNES_OBJECT_Y)
        )
        leader = self._leader()
        # An object at the leader's exact position (seen: a hidden follower in 0x1D)
        # cannot be solid to it, or the leader could never move.
        return tuple(
            position
            for k in range(2, 2 * count + 1, 2)
            if drawn[k] and not status[k] & 0x80 and k not in party and solid[k + 1] & 1
            if (position := (xs[k] | xs[k + 1] << 8, ys[k] | ys[k + 1] << 8)) != leader
        )

    def world(self) -> World:
        layout = self.layout
        return World(
            self.read(layout.world_blocks, BLOCKS_SIZE), self.read(layout.world_props, PROPS_SIZE)
        )

    def world_position(self) -> tuple[int, int, int]:
        """Map id and leader pixel position on a world map."""
        xy = self.layout.world_xy
        return self.map_id(), self.word(xy), self.word(xy + 2)

    def world_position_valid(self, x: int, y: int) -> bool:
        """The world leader record fills in some frames after arrival.

        SNES checks it against the live tuple; the DS tuple only refreshes on map
        changes, so DS requires a position on the 8 px grid.
        """
        if not (0 < x < WIDTH * 8 and 0 < y < HEIGHT * 8):
            return False
        if self.ds:
            return x % 8 == 0 and y % 8 == 0
        return self.arrival_tile() == (x >> 3, y >> 3)


def show(driver: Driver, window: tuple[int, int, int, int] | None = None) -> str:
    """ASCII collision map of the current field or world map with the leader as '@'."""
    m, x, y, level = driver.state()
    if m in WORLD_MAPS:
        _, px, py = driver.world_position()
        tile = (px >> 3, py >> 3)
        header = f"world map {m:#x} leader world tile {tile}; a step fails if the target's"
        header += " upper or upper-left tile is '#'"
        return header + "\n" + render_world(driver.world(), tile)
    grid = driver.grid()
    tile = (x >> 8, y >> 8)
    header = f"map {m:#x} size {grid.width}x{grid.height} leader tile {tile} level {level}"
    return header + "\n" + render_field(grid, {tile: "@"}, level, window)
