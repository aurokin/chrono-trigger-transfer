"""Script-proven field normalization with independent story/cycle admission.

Coordinate getters overwrite the enumerated words before save-point consumers;
Blackbird and Lavos also refresh their three active-party IDs. Blackbird keeps
only bounded confiscation scratch local. Other differing locals refuse.
See data/steam_locals.json for paired script sites and data/steam_gates.json for admission.
"""

from saveconv.games.chrono_trigger.steam_layout import SteamField

OWNERSHIP = "steam_field_experimental"
# DS and Steam position the same save-point object on different tiles.
POINTS = {
    0x095: ((59, 10), (59, 10)),
    0x130: ((7, 16), (7, 16)),
    0x173: ((21, 10), (21, 10)),
    0x17C: ((42, 42), (42, 41)),
    0x189: ((27, 7), (27, 7)),
    0x194: ((10, 23), (9, 23)),
    0x19D: ((13, 6), (13, 6)),
    0x1DA: ((11, 60), (11, 59)),
}
# Each pair is (X destination, Y destination). C3's main loop and save point
# both read X, so its existing rule deliberately regenerates two X words.
COORDINATE_WORDS = {
    0x095: (9, 10),
    0x130: (6, 7),
    0x173: (10, 11),
    0x17C: (9, 10),
    0x189: (9, 10),
    0x19D: (6, 7),
    0x1DA: (10, 11),
}
LOCAL_WORDS = {
    **COORDINATE_WORDS,
    0x173: (7, 8, 9, 10, 11),
    0x194: (9, 10),
    0x1DA: (7, 8, 9, 10, 11),
}
WRITABLE_WORDS = tuple(sorted({i for words in LOCAL_WORDS.values() for i in words}))
# STEAM-VAL's C3 teleporter and fresh reload clear DS word 6 (9F/F4 -> 0)
# while Steam retains it. Its value stays destination-local; no write owns it.
PORT_LOCAL_WORDS = {
    0x173: (*range(12, 19), *range(30, 36), 255),
    0x194: (6,),
}

# Animation switches and facing getters refresh only their low bytes.
PORT_LOCAL_BYTES = {0x173: tuple(2 * i for i in (*range(20, 25), 26))}


def require_blackbird_idle(data: bytes, format_id: str, delta: int = 0) -> None:
    """Bound scratch preservation to completed confiscation at the cell save point.

    Script10D refreshes roster/facing/coordinates; its confiscation temporaries
    are skipped after AF40, and its animation switches are assigned before use.
    Regenerated getter words require the observed zero high bytes.
    Word255 remains destination-local, limited to the observed stationary values.
    No arbitrary field or whole local-bank transport follows from this exception.
    """
    events, locals_start = (0x228, 0x28) if format_id == "ds-raw" else (0x201, 1)
    switch = int.from_bytes(data[locals_start + 510 : locals_start + 512], "little")
    captured = data[events + 0xC7 : events + 0xCA]
    if (
        len(set(captured)) != 3
        or any(member not in range(1, 6) for member in captured)
        or any(data[locals_start + 2 * word + 1] for word in range(7, 12))
        or data[events] != 0xCF
        or not data[events + 0xAF] & 0x40
        or data[events + 0xBA] != 1
        or not data[(0x2137 if format_id == "ds-raw" else 0x1E74 + delta)] & 0x80
        or switch not in (0, 3)
    ):
        raise ValueError("Unqualified Blackbird confiscation/animation/party-switch state")


def local_fields(format_id: str, indices: tuple[int, ...]) -> tuple[SteamField, ...]:
    start = 0x28 if format_id == "ds-raw" else 1
    return tuple(
        SteamField(f"native.locals.{i}", start + 2 * i, 2, "u16le", "data/steam_locals.json")
        for i in indices
    )


def field_map(data: bytes, format_id: str) -> int | None:
    events, location = (0x228, 0x428) if format_id == "ds-raw" else (0x201, 0x401)
    return (
        int.from_bytes(data[location : location + 2], "little")
        if data[events + 0x1CF] & 0x80
        else None
    )


def require_matching_locals(slot: bytes, steam: bytes, steam_delta: int = 0) -> None:
    """Compare unowned bytes, independently of the template's previous map.

    Regenerated words are explicitly replaced using the source map's rule. A
    destination-local exception, in contrast, still requires matching maps.
    """
    mapped = field_map(slot, "ds-raw")
    if mapped is None:
        return
    indices = LOCAL_WORDS.get(mapped, ())
    same_map = mapped == field_map(steam, "steam")
    if mapped == 0x173 and not same_map:
        raise ValueError("Blackbird requires a matching cell save-point template")
    if same_map:
        if mapped == 0x173:
            require_blackbird_idle(slot, "ds-raw")
            require_blackbird_idle(steam, "steam", steam_delta)
        indices += PORT_LOCAL_WORDS.get(mapped, ())
    owned = {2 * i + j for i in indices for j in range(2)}
    if same_map:
        owned.update(PORT_LOCAL_BYTES.get(mapped, ()))
    differing = sorted(
        {i // 2 for i in range(512) if i not in owned and slot[0x28 + i] != steam[1 + i]}
    )
    if differing:
        words = ", ".join(map(str, differing))
        raise ValueError(
            f"Field-save locals differ; their transport is not owned (map {mapped:03X}; "
            f"words {words})"
        )


def normalized_values(
    data: bytes, source_format: str, target_format: str, roster: int
) -> dict[str, int]:
    """Rebase only a proven save-point tile and its regenerated local words.

    A source off its native point is refused: a saved field latch is not proof
    that its primary position is still on the point. Secondary/tertiary tuples
    remain source-owned; the native loader refreshes the tertiary tuple itself.
    """
    mapped = field_map(data, source_format)
    if mapped not in POINTS:
        return {}
    ds_source = source_format == "ds-raw"
    location = 0x428 if ds_source else 0x401
    source_xy = POINTS[mapped][0 if ds_source else 1]
    target_xy = POINTS[mapped][0 if target_format == "ds-raw" else 1]
    if tuple(data[location + 2 : location + 4]) != source_xy:
        raise ValueError("Unqualified late field position outside the native save-point tile")
    x, y = target_xy
    words = (
        {9: x, 10: x}
        if mapped == 0x194
        else dict(zip(COORDINATE_WORDS[mapped], (x, y), strict=True))
    )
    if mapped in (0x173, 0x1DA):
        words.update({7 + i: data[roster + i] for i in range(3)})
    return {
        "native.locations.0.x": x,
        "native.locations.0.y": y,
        **{f"native.locals.{i}": value for i, value in words.items()},
    }
