"""Conservative first-cycle guard for the internal Steam experiment.

Archive NG+ markers correlate with DS but have no qualified Steam cycle-start
consumer. Any nonzero event 0x1FB is refused, including ending bits outside 0x45.
Resource upper bytes remain opaque, never inferred to be a cycle counter.
"""


def require_first_cycle(data: bytes, format_id: str, delta: int = 0) -> None:
    """Reject any observed cycle/NG+ marker, including the independent script latch."""
    events, script = (0x228, 0x2129) if format_id == "ds-raw" else (0x201, 0x1E66 + delta)
    if data[events + 0x1CF] & 0x10 or data[events + 0x1FB] or data[script] & 1:
        raise ValueError("Steam experiment requires first-cycle event and extended-script state")
