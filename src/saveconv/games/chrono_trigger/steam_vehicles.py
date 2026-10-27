"""Read-only packed vehicle correspondence from the M38E archive comparison.

DS inserts alignment bytes into this block. Steam 0x1E20 is Epoch X, not
DS 0x205E's selector; the selector candidate is Steam 0x1E1F. Correlation does
not qualify nonzero vehicle consumers or grant these fields writer ownership.
"""

# name -> (DS slot offset, unshifted Steam offset, width)
VEHICLE_FIELDS = {
    "state": (0x204C, 0x1E0E, 1),
    "previous_state": (0x204D, 0x1E0F, 1),
    "selector": (0x205E, 0x1E1F, 1),
    "epoch.x": (0x2060, 0x1E20, 2),
    "epoch.y": (0x2062, 0x1E22, 2),
    "epoch.flags": (0x2064, 0x1E24, 1),
    "unused.x": (0x2066, 0x1E25, 2),
    "unused.y": (0x2068, 0x1E27, 2),
    "unused.flags": (0x206A, 0x1E29, 1),
    "dactyl.x": (0x206C, 0x1E2A, 2),
    "dactyl.y": (0x206E, 0x1E2C, 2),
    "dactyl.flags": (0x2070, 0x1E2E, 1),
    "epoch.location": (0x2072, 0x1E2F, 2),
}


def observations(data: bytes, delta: int) -> dict[str, int]:
    """Decode candidates for inspection, keeping their native values and uncertainty."""
    return {
        name: int.from_bytes(data[offset + delta : offset + delta + size], "little")
        for name, (_, offset, size) in VEHICLE_FIELDS.items()
    }
