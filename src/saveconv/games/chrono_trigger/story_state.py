"""Story records, world-save test and settled-slot hash for story-transport reports.

Defined in docs/research/story-transport-design.md (section 5) from the offsets in
data/story_transport_census.json. The event buffers are index-aligned: SNES slot
``0x603+i`` and DS slot ``0x228+i`` hold event ``i``. Reading a record grants no
write ownership; only the story_history planner writes, and only admitted bits.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from hashlib import sha256
from typing import Final, Literal, NamedTuple

from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.crosswalk import snes_to_ds_item
from saveconv.games.chrono_trigger.inventory_state import inspect_inventory

type StoryFormat = Literal["snes-raw", "ds-raw"]

EVENT_COUNT: Final[int] = 512
# Battle status and scratch, rewritten by every battle before any reader: 0x1EC (last battle
# lost) and 0x1EE (battle-result scratch). Template-owned since change S2
# (docs/research/story-stage2d-plan.md): 0x14C, the Proto Dome Portal touch counter, whose
# only readers (script 0x15C object 13) give a one-time Power Tab once it reaches 0x10.
# Never part of a story record, stored as 0; the template keeps its own byte.
EXCLUDED_EVENTS: Final[frozenset[int]] = frozenset((0x14C, 0x1EC, 0x1EE))
# Field-save latch, song latch and prison countdown: 0 in every census world save.
WORLD_SAVE_ZERO_EVENTS: Final[tuple[int, ...]] = (0x1CF, 0x1ED, 0x197)
WORLD_MAP_IDS: Final[range] = range(0x1F0, 0x200)
# DS world working copies (entrance X*8, Y*8 as u16le) and mode bytes with the values a
# world save may hold; the entrance copies follow the primary tile. 0x2129 has bit 7 set at
# field saves; census world saves hold 0x00 and public-corpus world saves 0x01
# (story_stage2_prereq_findings), so exactly those two values pass.
# 0x2050 holds native world flags: bit 0 refreshes coordinates and bit 1 suppresses
# matcher reset. The native summit world endpoint 25ea7b4e and two fresh reloads qualify
# 0x02 alongside the census 0x00. Keep 0 first: the field -> world writer uses it.
DS_ENTRANCE_OFFSET: Final[int] = 0x2052
DS_MODE_BYTES: Final[tuple[tuple[int, tuple[int, ...]], ...]] = (
    (0x204A, (5,)),
    (0x2050, (0, 2)),
    (0x2129, (0x00, 0x01)),
)
DS_WORLD_SIZE: Final[int] = 4 + len(DS_MODE_BYTES)
# A save-point save holds the save-point object's "standing on me" latch 0x1CF&80, a clear song
# latch and a clear prison countdown (docs/research/story-stage3-plan.md, G3'b).
SAVE_POINT_EVENTS: Final[tuple[tuple[int, int], ...]] = (
    (0x1CF, 0x80),
    (0x1ED, 0x00),
    (0x197, 0x00),
)


class SavePoint(NamedTuple):
    """A field save point: its primary map and tile (the facing is free); per
    ``DS_MODE_BYTES`` offset, the DS mode values a save made on it holds, the first of each
    being the one a native save writes; and ``world_entry``, the world tile whose copies
    (``0x2052..0x2055``, times 8) every native DS save on it holds."""

    name: str
    map_id: int
    x: int
    y: int
    ds_modes: tuple[tuple[int, ...], ...]
    world_entry: tuple[int, int]


class _Layout(NamedTuple):
    events: int
    locations: tuple[int, int, int]
    roster: int
    joined: int
    # [start, end) ranges a re-save alone changes; cleared before the settled hash.
    resave_ranges: tuple[tuple[int, int], ...]


_LAYOUTS: Final[dict[StoryFormat, _Layout]] = {
    "snes-raw": _Layout(
        0x603,
        (0x5F3, 0x5F8, 0x5FD),
        snes.PARTY_OFFSET,
        0x5AF,
        (
            (snes.SAVE_COUNT_OFFSET, snes.SAVE_COUNT_OFFSET + 1),
            (0x5AD, 0x5AE),  # saved RNG, rewritten by every save
            (snes.TIME_OFFSET, snes.TIME_OFFSET + snes.TIME_SIZE),
        ),
    ),
    "ds-raw": _Layout(
        0x228,
        (0x428, 0x42E, 0x434),
        ds.PARTY_OFFSET,
        0xD41,
        (
            (ds.CHECKSUM_OFFSET, ds.CHECKSUM_OFFSET + ds.CHECKSUM_SIZE),
            (ds.SAVE_COUNT_OFFSET, ds.SAVE_COUNT_OFFSET + 4),
            (ds.TIMER_OFFSET, ds.TIMER_OFFSET + 4),
            (ds.TIMER_MIRROR_OFFSET, ds.TIMER_MIRROR_OFFSET + 4),
            # Saved battle RNG-table index (file-format-ds.md), the DS analogue of SNES 0x5AD.
            (0xD57, 0xD58),
        ),
    ),
}
# Slot offset of event 0 on each platform.
EVENTS_OFFSET: Final[dict[StoryFormat, int]] = {
    format_id: layout.events for format_id, layout in _LAYOUTS.items()
}
# Slot offsets of the primary, secondary and tertiary location tuples on each platform.
LOCATION_OFFSETS: Final[dict[StoryFormat, tuple[int, int, int]]] = {
    format_id: layout.locations for format_id, layout in _LAYOUTS.items()
}
# Slot offsets of the nine-byte roster and of the joined mask on each platform.
ROSTER_OFFSET: Final[dict[StoryFormat, int]] = {
    format_id: layout.roster for format_id, layout in _LAYOUTS.items()
}
JOINED_OFFSET: Final[dict[StoryFormat, int]] = {
    format_id: layout.joined for format_id, layout in _LAYOUTS.items()
}
_SLOT_SIZES: Final[dict[StoryFormat, int]] = {"snes-raw": snes.SLOT_SIZE, "ds-raw": ds.SLOT_SIZE}
ROSTER_SIZE: Final[int] = 9
_LOCATION_SIZE: Final[int] = 5
_KEY_SIZE: Final[int] = 3


class Location(NamedTuple):
    """One saved location tuple; field order is the same on both platforms."""

    map_id: int
    x: int
    y: int
    facing: int


class DsWorldState(NamedTuple):
    """DS world working copies and mode bytes (``0x2052..0x2055``, ``0x204A/0x2050/0x2129``)."""

    entrance_x8: int
    entrance_y8: int
    modes: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class StoryRecord:
    """Story-bearing state of one slot, in the slot's own platform encoding.

    ``locations`` are the primary, secondary and tertiary tuples. ``keys`` is the
    key multiset as sorted ``(DS key ID, count)`` pairs; SNES IDs ``0xD0..0xE7``
    map to DS ``0x5001..0x5018``. ``inventory_errors`` lists bag entries the
    decoder rejected (DS-only, duplicate or out-of-range items); while any exist
    the key multiset is incomplete and must not be compared. ``ds_world`` is
    ``None`` on SNES. DS saved locals, minimap, music and bestiary regions are
    not part of the record.
    """

    format_id: StoryFormat
    events: bytes
    locations: tuple[Location, Location, Location]
    roster: bytes
    joined: int
    keys: tuple[tuple[int, int], ...]
    ds_world: DsWorldState | None
    inventory_errors: tuple[str, ...] = ()


def _location(data: bytes) -> Location:
    return Location(int.from_bytes(data[:2], "little"), data[2], data[3], data[4])


def _keys(
    slot: bytes, format_id: StoryFormat
) -> tuple[tuple[tuple[int, int], ...], tuple[str, ...]]:
    inventory = inspect_inventory(slot, format_id)
    pairs: list[tuple[int, int]] = []
    for key in inventory["keys"]:
        item_id = key["item_id"]
        if format_id == "snes-raw":
            shared = snes_to_ds_item(item_id)
            assert shared is not None  # inspect_inventory keeps only crosswalked keys
            item_id = shared.ds_id
        pairs.append((item_id, key["count"]))
    return tuple(sorted(pairs)), tuple(inventory["errors"])


def _ds_world(slot: bytes) -> DsWorldState:
    return DsWorldState(
        int.from_bytes(slot[DS_ENTRANCE_OFFSET : DS_ENTRANCE_OFFSET + 2], "little"),
        int.from_bytes(slot[DS_ENTRANCE_OFFSET + 2 : DS_ENTRANCE_OFFSET + 4], "little"),
        tuple(slot[offset] for offset, _ in DS_MODE_BYTES),
    )


def _check_slot(slot: bytes, format_id: StoryFormat) -> _Layout:
    if len(slot) != _SLOT_SIZES[format_id]:
        size = _SLOT_SIZES[format_id]
        raise ValueError(f"expected {size} bytes for {format_id}, got {len(slot)}")
    return _LAYOUTS[format_id]


def extract_story_record(slot: bytes, format_id: StoryFormat) -> StoryRecord:
    """Read the story record of one decoded slot; excluded events read as 0."""

    layout = _check_slot(slot, format_id)
    events = bytearray(slot[layout.events : layout.events + EVENT_COUNT])
    for index in EXCLUDED_EVENTS:
        events[index] = 0
    primary, secondary, tertiary = (
        _location(slot[offset : offset + _LOCATION_SIZE]) for offset in layout.locations
    )
    keys, inventory_errors = _keys(slot, format_id)
    return StoryRecord(
        format_id=format_id,
        events=bytes(events),
        locations=(primary, secondary, tertiary),
        roster=slot[layout.roster : layout.roster + ROSTER_SIZE],
        joined=slot[layout.joined],
        keys=keys,
        ds_world=_ds_world(slot) if format_id == "ds-raw" else None,
        inventory_errors=inventory_errors,
    )


def settled_slot_sha256(slot: bytes, format_id: StoryFormat) -> str:
    """Hash a whole slot except bytes a re-save alone changes.

    SNES clears save count, timer and ``0x5AD``; DS clears its in-slot checksum,
    save count, timer, timer mirror and the battle RNG index ``0xD57``.
    Grinding, shopping or any story change still changes the hash; a
    re-save-only sibling does not.
    """

    layout = _check_slot(slot, format_id)
    settled = bytearray(slot)
    for start, end in layout.resave_ranges:
        settled[start:end] = bytes(end - start)
    return sha256(settled).hexdigest()


def world_save_problems(
    record: StoryRecord, zero_events: tuple[int, ...] = WORLD_SAVE_ZERO_EVENTS
) -> tuple[str, ...]:
    """Return why a record fails the per-platform world-save test (empty when it passes).
    ``zero_events`` are the events a world save must hold at 0."""

    primary = record.locations[0]
    problems: list[str] = []
    if primary.map_id not in WORLD_MAP_IDS:
        problems.append(f"primary map 0x{primary.map_id:03X} is not a world map (0x1F0..0x1FF)")
    problems.extend(
        f"event 0x{index:03X} is 0x{record.events[index]:02X}, not 0"
        for index in zero_events
        if record.events[index]
    )
    world = record.ds_world
    if world is None:
        return tuple(problems)
    expected = (
        (f"0x{DS_ENTRANCE_OFFSET:X}", world.entrance_x8, (primary.x * 8,)),
        (f"0x{DS_ENTRANCE_OFFSET + 2:X}", world.entrance_y8, (primary.y * 8,)),
        *(
            (f"0x{offset:X}", actual, allowed)
            for (offset, allowed), actual in zip(DS_MODE_BYTES, world.modes, strict=True)
        ),
    )
    problems.extend(
        f"DS {label} is {actual}, not {' or '.join(map(str, allowed))}"
        for label, actual, allowed in expected
        if actual not in allowed
    )
    return tuple(problems)


def save_point_problems(record: StoryRecord, point: SavePoint) -> tuple[str, ...]:
    """Return why a record fails the save-point test of ``point`` (empty when it passes);
    it replaces the world-save test for records on a crossing window's save point."""

    primary = record.locations[0]
    problems: list[str] = []
    if (primary.map_id, primary.x, primary.y) != (point.map_id, point.x, point.y):
        problems.append(
            f"primary 0x{primary.map_id:03X} ({primary.x},{primary.y}) is not {point.name} "
            f"0x{point.map_id:03X} ({point.x},{point.y})"
        )
    problems.extend(
        f"event 0x{index:03X} is 0x{record.events[index]:02X}, not 0x{value:02X}"
        for index, value in SAVE_POINT_EVENTS
        if record.events[index] != value
    )
    if record.ds_world is not None:
        # Allowed values are named in ascending order; ``ds_modes`` lists the native one first.
        problems.extend(
            f"DS 0x{offset:X} is {actual}, not {' or '.join(map(str, sorted(allowed)))}"
            for (offset, _), actual, allowed in zip(
                DS_MODE_BYTES, record.ds_world.modes, point.ds_modes, strict=True
            )
            if actual not in allowed
        )
    return tuple(problems)


def save_test(
    record: StoryRecord, point: SavePoint | None
) -> tuple[Literal["world-save", "save-point"], tuple[str, ...]]:
    """The test a record takes, named, with its problems: the save-point test of ``point``
    when one is given, else the world-save test."""

    if point is None:
        return "world-save", world_save_problems(record)
    return "save-point", save_point_problems(record, point)


def record_regions(record: StoryRecord) -> dict[str, bytes]:
    """Encode a record as named byte regions for a restoration sidecar."""

    regions = {
        "events": record.events,
        "locations": b"".join(
            location.map_id.to_bytes(2, "little") + bytes(location[1:])
            for location in record.locations
        ),
        "roster": record.roster,
        "joined": bytes((record.joined,)),
        "keys": b"".join(
            item_id.to_bytes(2, "little") + bytes((count,)) for item_id, count in record.keys
        ),
    }
    if record.inventory_errors:
        regions["inventory_errors"] = "\n".join(record.inventory_errors).encode("utf-8")
    if record.ds_world is not None:
        world = record.ds_world
        regions["ds_world"] = (
            world.entrance_x8.to_bytes(2, "little")
            + world.entrance_y8.to_bytes(2, "little")
            + bytes(world.modes)
        )
    return regions


def _region_sizes(format_id: StoryFormat) -> dict[str, int]:
    sizes = {
        "events": EVENT_COUNT,
        "locations": 3 * _LOCATION_SIZE,
        "roster": ROSTER_SIZE,
        "joined": 1,
    }
    if format_id == "ds-raw":
        sizes["ds_world"] = DS_WORLD_SIZE
    return sizes


def record_from_regions(regions: Mapping[str, bytes], format_id: StoryFormat) -> StoryRecord:
    """Decode regions written by :func:`record_regions`; raise ``ValueError`` if malformed."""

    sizes = _region_sizes(format_id)
    if set(regions) - {"inventory_errors"} != {*sizes, "keys"}:
        raise ValueError(f"{format_id} story record regions must be {sorted({*sizes, 'keys'})}")
    for name, size in sizes.items():
        if len(regions[name]) != size:
            raise ValueError(f"story record region {name} must be {size} bytes")
    keys = regions["keys"]
    if len(keys) % _KEY_SIZE:
        raise ValueError(f"story record region keys must be a multiple of {_KEY_SIZE} bytes")
    locations = regions["locations"]
    world = regions.get("ds_world")
    primary, secondary, tertiary = (
        _location(locations[offset : offset + _LOCATION_SIZE])
        for offset in range(0, 3 * _LOCATION_SIZE, _LOCATION_SIZE)
    )
    return StoryRecord(
        format_id=format_id,
        events=regions["events"],
        locations=(primary, secondary, tertiary),
        roster=regions["roster"],
        joined=regions["joined"][0],
        keys=tuple(
            (int.from_bytes(keys[offset : offset + 2], "little"), keys[offset + 2])
            for offset in range(0, len(keys), _KEY_SIZE)
        ),
        ds_world=None
        if world is None
        else DsWorldState(
            int.from_bytes(world[:2], "little"),
            int.from_bytes(world[2:4], "little"),
            tuple(world[4:]),
        ),
        inventory_errors=tuple(
            regions.get("inventory_errors", b"").decode("utf-8", "replace").splitlines()
        ),
    )
