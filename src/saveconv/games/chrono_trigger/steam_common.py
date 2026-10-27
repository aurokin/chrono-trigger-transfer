"""Read-only version-15 common.bin globals; no importer or global write ownership."""

from dataclasses import dataclass

from saveconv.games.chrono_trigger.adapters.steam_container import SteamCipher, SteamContainer


@dataclass(frozen=True, slots=True)
class SteamCommon:
    container: SteamContainer

    @property
    def new_game_plus_unlocked(self) -> bool:
        return bool(self.container.payload[2])

    @property
    def last_selected_slot(self) -> int:
        return self.container.payload[3]

    @property
    def ending_gallery_mask(self) -> int:
        return int.from_bytes(self.container.payload[17:21], "big")

    def default_slot(self, menu_mode: int, volatile_index: int) -> int:
        """Mirror 613B22's menu-mode dispatch; common alone is not the default."""
        if menu_mode not in range(6):
            raise ValueError("Unknown Steam save menu mode")
        index = self.last_selected_slot if menu_mode == 1 else volatile_index
        return 0 if menu_mode in (2, 3) or not 0 <= index < 21 else index


def decode_common(raw: bytes, cipher: SteamCipher) -> SteamCommon:
    """Strip the plaintext u16 version before ordinary frame decoding."""
    if raw[:2] != b"\x0f\x00":
        raise ValueError("Unsupported Steam common version; expected 15")
    container = cipher.decrypt(raw[2:])
    if len(container.payload) != 27:
        raise ValueError("Steam common version 15 requires 27 logical bytes")
    return SteamCommon(container)


def slot_filename(internal_index: int) -> str:
    """Manual index 3 and Resume index 20 swap file names (59B4D0)."""
    if not 0 <= internal_index < 21:
        raise ValueError("Steam internal slot must be in 0..20")
    file_index = {3: 20, 20: 3}.get(internal_index, internal_index)
    return f"save_{file_index:02d}.bin"
