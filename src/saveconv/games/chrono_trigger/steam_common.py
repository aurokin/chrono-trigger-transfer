"""Read-only version-15 common.bin globals; no importer or global write ownership."""

from dataclasses import dataclass

from saveconv.games.chrono_trigger.adapters.steam_container import SteamContainer


@dataclass(frozen=True, slots=True)
class SteamCommon:
    container: SteamContainer

    @property
    def new_game_plus_unlocked(self) -> bool:
        return bool(self.container.payload[2])


def slot_filename(internal_index: int) -> str:
    """Manual index 3 and Resume index 20 swap file names (59B4D0)."""
    if not 0 <= internal_index < 21:
        raise ValueError("Steam internal slot must be in 0..20")
    file_index = {3: 20, 20: 3}.get(internal_index, internal_index)
    return f"save_{file_index:02d}.bin"
