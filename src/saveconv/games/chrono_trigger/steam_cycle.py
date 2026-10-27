"""Conservative first-cycle guard for the internal Steam experiment.

Archive NG+ markers correlate with DS but have no qualified Steam cycle-start
consumer. Any nonzero event 0x1FB is refused, including ending bits outside 0x45.
The clear-save generation and ending counters are independent and non-unique;
they never authorize a new-cycle transition. N1/N2 in steam_integration.json
must qualify the reset, equipment/roster processing and both native counters.
"""


def require_first_cycle(data: bytes, format_id: str, delta: int = 0) -> None:
    """Reject any observed cycle/NG+ marker, including the independent script latch."""
    events, script = (0x228, 0x2129) if format_id == "ds-raw" else (0x201, 0x1E66 + delta)
    if data[events + 0x1CF] & 0x10 or data[events + 0x1FB] or data[script] & 1:
        raise ValueError("Steam experiment requires first-cycle event and extended-script state")


def initial_ng_plus_candidate(data: bytes, roster: int, delta: int = 0) -> bool:
    """A consistent initial Steam marker tuple, never permission to convert.

    N1/N2 must establish native counters, reset, roster/gear and second-cycle
    descent before this predicate can become a capability. Counts are not IDs.
    """
    return (
        data[0x3D0] & 0x10 == 0x10
        and data[0x3FC] == 0x45
        and data[0x1E66 + delta] == 1
        and data[0x1E6B + delta] == 0
        and 1 <= data[roster + 14] <= 99
        and 1 <= data[roster + 18] <= 99
    )
