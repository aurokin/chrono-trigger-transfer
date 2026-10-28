"""Reviewed script ownership: port state, Arena and unknown bits stay local.

Evidence: steam_early.json, steam_late_story.json and steam_extras.json in data/.
Mutable shared quest state is source-exact under masks, never history OR-merging.
"""

EXTENDED_MASKS = {
    0: 0x81,
    10: 0xFF,
    14: 0x80,
    15: 0xFF,
    16: 0x7F,
    17: 0xFF,
    18: 0xF8,
    19: 0xFB,
    20: 0xFF,
    21: 0xDF,
    22: 0xFF,
    23: 0xFF,
    24: 0xFF,
    25: 0xFC,
    26: 0xB8,
    27: 0xFF,
    28: 0xFF,
    29: 0x83,
    30: 0xFF,
    31: 0xFD,
    32: 0xFF,
    33: 0x3F,
    34: 0x07,
    35: 0x0F,
    36: 0x07,
    40: 0xFF,
    42: 0x1F,
    46: 0x01,
    47: 0x03,
    48: 0x3E,
    49: 0x01,
    61: 0xFF,
    62: 0x82,
    68: 0xFF,
    69: 0xFF,
    70: 0xFF,
    71: 0xFF,
    72: 0xFF,
    73: 0xFF,
    74: 0xFF,
    75: 0xFF,
    76: 0xFF,
    77: 0xFF,
    78: 0xFF,
    79: 0xFF,
}
PORT_OWNERSHIP = "steam_port_return_experimental"
STEAM_LATE_MASK = 0x07


def merge_mask(source: int, target: int, mask: int) -> int:
    return (source & mask) | (target & ~mask & 0xFF)


def require_port_state(ds_slot: bytes, steam: bytes, delta: int) -> None:
    """Preserve observed FD05 boolean locally; FD06/07 remain unqualified.

    C3 native conversions in steam_val.json use FD05=1 in both directions.
    It has no DS counterpart: no shared write owns it, and the bound Steam
    return retains its captured value under unchanged completion counters.
    """
    if (
        any(ds_slot[0x212B:0x212F])
        or steam[0x1E68 + delta] not in (0, 1)
        or any(steam[0x1E69 + delta : 0x1E6B + delta])
    ):
        raise ValueError("Unqualified port-specific extended bytes 2..5")
    if steam[0x1E6B + delta] & ~STEAM_LATE_MASK:
        raise ValueError("Unknown Steam late port-state bits")
