"""Serializer-backed packed vehicle correspondence with bounded Epoch admission.

DS alignment differs: Steam 1E1F is the selector, 1E20 is Epoch X. Storage and
sampled engine consumers are established (data/steam_extras.json). Bounded D5
Epoch consumers passed natively (data/steam_archive_native.json); transitions
and active Dactyl consumers remain unverified.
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
    """Decode the thirteen packed fields without inferring missing state."""
    return {
        name: int.from_bytes(data[offset + delta : offset + delta + size], "little")
        for name, (_, offset, size) in VEHICLE_FIELDS.items()
    }


def require_supported(values: dict[str, int], map_id: int) -> None:
    """Bound storage-backed Epoch continuation; transitions and Dactyl stay refused.

    State 2 need not have aboard bit 40: native field saves disprove that rule.
    Only present/wings/aboard/member-count flags and shared location IDs qualify.
    """
    if values["state"] not in (0, 2) or values["previous_state"] not in (0, 2):
        raise ValueError(
            "Vehicle transition or Dactyl state is not owned "
            f"(state {values['state']}; previous {values['previous_state']})"
        )
    if values["selector"] not in (0, 2) or values["epoch.flags"] & ~0xE3:
        raise ValueError(
            "Vehicle selector or Epoch transition flags are not owned "
            f"(selector {values['selector']}; flags {values['epoch.flags']:02X}; "
            f"unowned mask {values['epoch.flags'] & ~0xE3:02X})"
        )
    if values["dactyl.flags"] not in (0, 0x80) or values["unused.flags"]:
        raise ValueError("Vehicle Dactyl/unused flags are not owned")
    if values["unused.x"] or values["unused.y"]:
        raise ValueError("Vehicle unused record is not owned")
    active = values["state"] == 2 or values["selector"] == 2
    present = bool(values["epoch.flags"] & 0x80)
    if active and (not present or values["selector"] != 2):
        raise ValueError("Vehicle active Epoch requires presence and selector 2")
    if values["epoch.flags"] and not present:
        raise ValueError("Vehicle Epoch flags lack presence")
    if present and (
        map_id > 0x1FF or values["epoch.location"] not in (*range(0x1F0, 0x200), 0x1D9, 0x10D0)
    ):
        raise ValueError("Vehicle location outside the established shared map domain")
