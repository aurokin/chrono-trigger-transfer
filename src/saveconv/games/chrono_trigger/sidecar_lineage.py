"""Monotonic progress markers that tie a restoration sidecar to one save lineage."""

from __future__ import annotations

from typing import cast

from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.ir import CharacterCanonicalDict, ChronoTriggerIr


def lineage_markers(ir: ChronoTriggerIr) -> dict[str, int]:
    """Return decoded counters that normal play never lowers.

    Play time, save count and each character's total EXP only grow while a save
    is played on. Markers the slot does not decode are omitted; a return trip
    that cannot decode an exported marker is treated as unrelated.
    """

    canonical = ir.canonical
    timer = canonical["progress"]["timer"]
    candidates: dict[str, object] = {
        "canonical.progress.timer": None if timer is None else timer.get("seconds"),
        "canonical.resources.save_count": canonical["resources"]["save_count"],
    }
    characters = cast(dict[str, CharacterCanonicalDict], canonical["characters"])
    for name in CHARACTER_NAMES:
        candidates[f"canonical.characters.{name}.exp"] = characters[name].get("exp")
    markers: dict[str, int] = {}
    for key, value in candidates.items():
        if isinstance(value, int) and not isinstance(value, bool):
            markers[key] = value
    return markers
