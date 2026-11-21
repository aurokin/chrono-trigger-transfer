"""Progress markers and New Game+ cycle evidence that tie a restoration sidecar to one
save lineage.

A New Game+ start sets event ``0x1CF`` bit ``0x10`` on both ROMs (SNES init ``FFFBB9``,
DS ``0x02029DC8``), and every corpus save of a later cycle holds it; no first-cycle save
does. It does not number cycles: a first-cycle export returning with the bit set proves
that a cycle began after the export, and between two New Game+ slots a play clock below
the exported one is taken as a later cycle (owner's decision, November 21, 2026).
Evidence: docs/implementation/m43-ngplus-return-validation.md.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Final, cast

from saveconv.core.sidecars.document import (
    CycleEvidence,
    SidecarStory,
    UnreadableSidecarStory,
    clock_restarted,
)
from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.ir import CharacterCanonicalDict, ChronoTriggerIr
from saveconv.games.chrono_trigger.story_state import EVENT_COUNT, EVENTS_OFFSET, StoryFormat

_LATCH: Final[tuple[int, int]] = (0x1CF, 0x10)
# Every restoration row a new cycle leaves out starts with this phrase; the player summary
# counts them.
NEW_CYCLE_REASON: Final[str] = "captured in another New Game+ cycle"


def lineage_markers(ir: ChronoTriggerIr) -> dict[str, int]:
    """Return decoded progress markers for continuation checks.

    Play time and each character's total EXP only grow while a save is played on.
    The SNES save count wraps; binding accepts a lower count with a nonregressed clock.
    Markers the slot does not decode are omitted; a return trip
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


def slot_new_game_plus(slot: bytes, format_id: StoryFormat) -> bool:
    """Whether a native slot holds the New Game+ latch ``0x1CF&10``."""

    return bool(slot[EVENTS_OFFSET[format_id] + _LATCH[0]] & _LATCH[1])


def record_new_game_plus(record: Mapping[str, bytes]) -> bool | None:
    """The latch of a sidecar story record, or ``None`` when it holds no full event buffer."""

    events = record.get("events")
    if events is None or len(events) != EVENT_COUNT:
        return None
    return bool(events[_LATCH[0]] & _LATCH[1])


def cycle_evidence(
    story: SidecarStory | UnreadableSidecarStory | None,
    returning: bool,
    exported_lineage: Mapping[str, int] | None = None,
    returning_lineage: Mapping[str, int] | None = None,
    *,
    source_format: str = "",
) -> CycleEvidence:
    """Compare the exported slot (the story ancestor) with the returning slot's latch.

    With both lineages (the file's recorded markers and the returning slot's) it also
    says whether the play clock restarted, which planners need for a file written
    during New Game+. Binding fills that in itself.
    """

    exported = record_new_game_plus(story.ancestor) if isinstance(story, SidecarStory) else None
    restarted = (
        exported_lineage is not None
        and returning_lineage is not None
        and clock_restarted(exported_lineage, returning_lineage, source_format=source_format)
    )
    return CycleEvidence(exported=exported, returning=returning, clock_restarted=restarted)


def captured_new_game_plus(story: SidecarStory | UnreadableSidecarStory | None) -> bool | None:
    """The latch of the export's source (the story origin), whose state the sidecar captured."""

    return record_new_game_plus(story.origin) if isinstance(story, SidecarStory) else None
