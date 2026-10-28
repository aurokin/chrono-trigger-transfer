"""Provisional DS-corresponding Steam story observations and sampled write boundaries.

The CLI planners gate sampled field saves, qualified worlds and bounded cycle
states independently of these byte boundaries. Archive correlation does not
establish every event's native consumer. PRISON2 establishes the prison/Factory
residual masks through both games' scripts (data/steam_prison2.json); their values
remain source-owned history. Historical profile and ownership IDs stay stable
for existing reports and restoration sidecars.
"""

from saveconv.games.chrono_trigger.steam_layout import SteamField
from saveconv.games.chrono_trigger.steam_masks import EXTENDED_MASKS
from saveconv.games.chrono_trigger.steam_vehicles import VEHICLE_FIELDS
from saveconv.games.chrono_trigger.steam_vehicles import observations as vehicle_observations
from saveconv.games.chrono_trigger.story_state import EXCLUDED_EVENTS

STORY_PROFILE = "chrono_trigger.steam.early_story_experimental"
STORY_OWNERSHIP = "steam_early_story_experimental"
STORY_EVIDENCE = "data/steam_integration.json#ownership"
# Exact DS slot offsets and packed Steam offsets. Only these loader fields are owned.
LOAD_FIELDS = {
    "mode": (0x204A, 0x1E0C, 1),
    "vehicle_state": (0x204C, 0x1E0E, 1),
    "previous_vehicle_state": (0x204D, 0x1E0F, 1),
    "world_flags": (0x2050, 0x1E12, 1),
    "entrance_x8": (0x2052, 0x1E13, 2),
    "entrance_y8": (0x2054, 0x1E15, 2),
    "epoch_flags": (0x2064, 0x1E24, 1),
    "dactyl_flags": (0x2070, 0x1E2E, 1),
    **{
        name.replace(".", "_"): field
        for name, field in VEHICLE_FIELDS.items()
        if name not in ("state", "previous_state", "epoch.flags", "dactyl.flags")
    },
}


def story_fields(delta: int) -> tuple[SteamField, ...]:
    """Enumerate story bytes; resource/tech aliases keep their existing fields."""
    return (
        *(
            SteamField(f"native.events.{i}", 0x201 + i, 1, "u8le", STORY_EVIDENCE)
            for i in range(512)
            if i not in EXCLUDED_EVENTS | {0x52, 0x5F, 0x1E0}
        ),
        *(
            SteamField(
                f"native.load_state.{name}",
                offset + delta,
                size,
                f"u{size * 8}le",
                STORY_EVIDENCE,
            )
            for name, (_, offset, size) in LOAD_FIELDS.items()
        ),
        *(
            SteamField(
                f"native.extended_script.{i}",
                0x1E66 + delta + i,
                1,
                "u8le",
                STORY_EVIDENCE,
                mask=mask,
            )
            for i, mask in EXTENDED_MASKS.items()
        ),
    )


def story_observations(data: bytes, delta: int, roster: int) -> dict[str, object]:
    """Read the aligned story families without claiming general write support."""
    return {
        "counter": data[0x201],
        "events": list(data[0x201:0x401]),
        # Native same-counter organ action changes only FF&10; the rest of FF
        # includes independent dungeon switches and remains provisional.
        "cathedral_organ_passage_open": bool(data[0x300] & 0x10),
        "extended_script": list(data[0x1E66 + delta : 0x1EB6 + delta]),
        "era_mask": data[0x1E75 + delta],
        "reveal_mask": data[0x1EA3 + delta],
        "new_game_plus": bool(data[0x3D0] & 0x10),
        "roster": list(data[roster : roster + 9]),
        "joined_mask": data[roster + 9],
        "vehicles_provisional": vehicle_observations(data, delta),
        "load_state": {
            name: int.from_bytes(data[offset + delta : offset + delta + size], "little")
            for name, (_, offset, size) in LOAD_FIELDS.items()
        },
    }


def port_return_fields(delta: int) -> tuple[SteamField, ...]:
    """Sidecar-only Steam bits, never source values from a DS conversion."""
    return tuple(
        SteamField(
            f"native.steam_port.extended_{index}",
            0x1E66 + delta + index,
            1,
            "u8le",
            STORY_EVIDENCE,
            mask=mask,
        )
        for index, mask in ((0, 0x04), (2, 0x01), (5, 0x07))
    )
