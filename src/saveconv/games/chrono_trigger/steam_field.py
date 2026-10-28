"""Script-proven field normalization with independent story/cycle admission.

Only Ocean Palace entrance and Lavos save-point locals have complete rules here.
Their coordinate getters overwrite these words before the save-point consumers;
Lavos also refreshes its three active-party IDs. Other differing locals refuse.
See data/steam_fix.json for paired script sites and data/steam_gates.json for admission.
"""

from saveconv.games.chrono_trigger.steam_layout import SteamField

OWNERSHIP = "steam_field_experimental"
# DS and Steam position the same save-point object on different tiles.
POINTS = {0x194: ((10, 23), (9, 23)), 0x1DA: ((11, 60), (11, 59))}
LOCAL_WORDS = {0x194: (9, 10), 0x1DA: (7, 8, 9, 10, 11)}
# STEAM-VAL's C3 teleporter and fresh reload clear DS word 6 (9F/F4 -> 0)
# while Steam retains it. Its value stays destination-local; no write owns it.
PORT_LOCAL_WORDS = {0x194: (6,)}


def local_fields(format_id: str, indices: tuple[int, ...]) -> tuple[SteamField, ...]:
    start = 0x28 if format_id == "ds-raw" else 1
    return tuple(
        SteamField(f"native.locals.{i}", start + 2 * i, 2, "u16le", "data/steam_fix.json")
        for i in indices
    )


def field_map(data: bytes, format_id: str) -> int | None:
    events, location = (0x228, 0x428) if format_id == "ds-raw" else (0x201, 0x401)
    return (
        int.from_bytes(data[location : location + 2], "little")
        if data[events + 0x1CF] & 0x80
        else None
    )


def require_matching_locals(slot: bytes, steam: bytes) -> None:
    """Compare every unowned byte; exceptions require the same proven field map."""
    if not slot[0x3F7] & 0x80:
        return
    mapped = field_map(slot, "ds-raw")
    indices = (
        LOCAL_WORDS.get(mapped, ()) + PORT_LOCAL_WORDS.get(mapped, ())
        if mapped is not None and mapped == field_map(steam, "steam")
        else ()
    )
    owned = {2 * i + j for i in indices for j in range(2)}
    if any(slot[0x28 + i] != steam[1 + i] for i in range(512) if i not in owned):
        raise ValueError("Field-save locals differ; their transport is not owned")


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
        else {
            7: data[roster],
            8: data[roster + 1],
            9: data[roster + 2],
            10: x,
            11: y,
        }
    )
    return {
        "native.locations.0.x": x,
        "native.locations.0.y": y,
        **{f"native.locals.{i}": value for i, value in words.items()},
    }
