"""Opt-in story crossing, stages 2b and 2e: boundary crossings inside the crossing windows.

Implements the 2300 A.D. window, labelled 2b: docs/research/story-stage2-plan.md (2a, the
Bike Key boundary) extended by docs/research/story-stage2b-plan.md (2b, Robo's join), and
the window from the End of Time to Zombor, labelled 2e: docs/research/story-stage2e-plan.md
merges the End of Time save-point window (3a, Spekkio's grant,
docs/research/story-stage3-plan.md) with the Medina-to-Zombor window (2d,
docs/research/story-stage2c-plan.md extended by docs/research/story-stage2d-plan.md), for
profiles that own ``story_crossing`` on top of ``story_history``. Every save of a hop must
resolve, by its story counter and primary map, to a window of ``WINDOWS``, and all of them
to the same window (W2). A save on a window's save point takes the save-point test, any
other window save the world-save test (G3'). A return also moves the counter and the
window's story bits (through the story-history event writes) and the window's key gain. The
location is decided by the source's kind: a source on the save point keeps the template's
location and every field byte; a source on a world pair moves the three location tuples,
plus the DS world copies, from the source, and when the ancestor and template stand on the
save point (field -> world) also clears the save-point latch 0x1CF and writes the DS world
mode bytes; L2 checks those writes. A return across Spekkio's grant moves the tech unit with
it (``spekkio_unit``). The roster and joined mask must equal the ancestor's, except on a 2b
join hop (ancestor at 0x37, source at 0x3C), which writes the source's recorded roster
layout, the joined mask and, on DS, Robo's name-entry and Extras bits. Gameplay acceptance
is pending; the story-history planner rejects the whole conversion on any failure listed
here.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from contextlib import suppress
from dataclasses import replace
from typing import Final, Literal, NamedTuple

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanLoss,
    PreservedTargetFeature,
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.sidecars.document import SidecarStory, UnreadableSidecarStory
from saveconv.games.chrono_trigger.inventory_layout import (
    INVENTORY_ENTRY_SIZE,
    KEY_ITEMS_MAX,
    KEY_ITEMS_OFFSET,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.party_state import MEMBERSHIP_REASON
from saveconv.games.chrono_trigger.planners.player_state_guard import CHARACTER_FIELDS
from saveconv.games.chrono_trigger.planners.source_inventory import KEY_LOSS_REASON
from saveconv.games.chrono_trigger.planners.spekkio_unit import (
    MAGIC_FIELD,
    SPEKKIO_COUNTER,
    crosses_spekkio,
    output_failures,
)
from saveconv.games.chrono_trigger.planners.tech_registry import apply_tech_registry
from saveconv.games.chrono_trigger.story_admission import AdmissionTable
from saveconv.games.chrono_trigger.story_report import (
    STORY_PLANNERS,
    StoryStage,
    differing_events,
    story_stage,
)
from saveconv.games.chrono_trigger.story_state import (
    DS_ENTRANCE_OFFSET,
    DS_MODE_BYTES,
    EVENTS_OFFSET,
    JOINED_OFFSET,
    LOCATION_OFFSETS,
    ROSTER_OFFSET,
    Location,
    SavePoint,
    StoryFormat,
    StoryRecord,
    extract_story_record,
    record_from_regions,
    world_save_problems,
)
from saveconv.games.chrono_trigger.verified_party import PARTY_ID_TO_NAME

CROSSING_GROUP: Final[str] = "story_crossing"
BIKE_KEY_COUNTER: Final[int] = 0x37
# Record keys use DS IDs: the Bike Key is SNES 0xD5, the Seed SNES 0xD4, the Jerky SNES 0xDB.
BIKE_KEY: Final[int] = 0x5006
SEED: Final[int] = 0x5005
JERKY: Final[int] = 0x500C
# W10: keys no window save holds.
NEVER_HELD: Final[dict[int, str]] = {SEED: "Seed", JERKY: "Jerky"}
_SNES_BIKE_KEY: Final[int] = 0xD5
_COUNTER: Final[int] = 0x000
_MAGIC_ACCESS: Final[int] = 0x1E0
# The save-point latch 0x1CF&80: set on a save-point save, clear on a world save.
_SAVE_LATCH: Final[int] = 0x1CF
_LATCH_SET: Final[int] = 0x80


class Pin(NamedTuple):
    """W11 (W13 for magic access): the bits ``mask`` of ``event`` hold one of ``values``. A
    mismatch is the route ban ``ban`` when one is named, otherwise a counter disagreement,
    which the route ban ``with_ban`` follows when one is named."""

    event: int
    mask: int
    values: tuple[int, ...]
    ban: str | None = None
    with_ban: str | None = None


class Window(NamedTuple):
    """One story-crossing window.

    ``pairs`` maps each window counter to the map its saves stand on (W2): a world map, or the
    map of ``field``, the save point a save at that counter stands on (G3'). One counter has
    one map, so a record's kind follows from its map. A source on the save point keeps the
    template's location. ``story_masks`` are the story-class event bits the window may change
    (D3'); pickup and history entries are global. ``ds_bytes`` are the DS-only bytes every
    window save holds (W3; a save-point save is exempt at 0x2129, which its save-point test
    judges). ``pinned`` lists, per counter, the story bits W11 fixes, and ``magic`` the
    magic-access bits W13 (W14 at the End of Time) fixes. ``carried`` names the window's
    story bits for the warning and the plan note.
    """

    stage: Literal["2b", "2e"]
    pairs: Mapping[int, int]
    story_masks: Mapping[int, int]
    ds_bytes: Mapping[int, int]
    bike_key_gain: bool
    pinned: Mapping[int, tuple[Pin, ...]]
    carried: str
    magic: Mapping[int, tuple[Pin, ...]]
    field: SavePoint | None = None


def _ds_bytes(script_0x2138: int) -> dict[int, int]:
    """DS-only bytes of a window world save: the script block 0x2129..0x2178 (0x2138 per
    window, 0x2166 = 07, otherwise 0) and the engine bytes 0x43A/0x43B."""

    return {
        **dict.fromkeys((0x43A, 0x43B, *range(0x2129, 0x2179)), 0),
        0x2138: script_0x2138,
        0x2166: 0x07,
    }


# The 2b route bans W11 and the join guards name (stage 2b plan, sections 4 and 9).
RACE_BAN: Final[str] = (
    "Johnny's race was won or not run (0x154). Convert a world save made before meeting "
    "Johnny, or use a default profile"
)
BIKE_KEY_AND_JOIN_BAN: Final[str] = (
    "the Bike Key and Robo's join in one conversion. Convert a world save made between them "
    "(counter 0x37) first, then the join, or use a default profile"
)
SWAP_BAN: Final[str] = (
    "a party change between two saves at counter 0x3C (a Proto Dome swap after a carried "
    "join). Convert a world save made before the swap, or use a default profile"
)
# Below 0x3C Proto Dome is untouched; the race is unrun before the Bike Key and may be lost
# (09) at 0x37.
_BEFORE_BIKE_KEY: Final[tuple[Pin, ...]] = (
    Pin(0x148, 0x0F, (0x00,)),
    Pin(0x150, 0x0C, (0x00,)),
    Pin(0x154, 0x0F, (0x00,)),
)
_AFTER_BIKE_KEY: Final[tuple[Pin, ...]] = (
    Pin(0x148, 0x0F, (0x00,)),
    Pin(0x150, 0x0C, (0x00,)),
    Pin(0x154, 0x0F, (0x00, 0x09), RACE_BAN),
)
# The 2300 A.D. window: the Bike Key boundary (2a) through Robo's join at 0x3C (2b). Arris
# Dome 0x0A4/0x0EC, Proto Dome 0x148 and choice and battles 0x150, Lab 32 race 0x154.
WINDOW_2B: Final[Window] = Window(
    stage="2b",
    pairs=dict.fromkeys((0x33, 0x34, 0x37, 0x3C), 0x1F2),
    story_masks={
        _COUNTER: 0xFF,
        0x0A4: 0x61,
        0x0EC: 0x61,
        0x148: 0x0F,
        0x150: 0x0F,
        0x154: 0x0F,
    },
    ds_bytes=_ds_bytes(0x06),
    bike_key_gain=True,
    pinned={
        **dict.fromkeys((0x33, 0x34), _BEFORE_BIKE_KEY),
        0x37: _AFTER_BIKE_KEY,
        0x3C: (Pin(0x148, 0x0F, (0x0F,)), Pin(0x154, 0x0F, (0x09,), RACE_BAN)),
    },
    carried="Arris Dome, Proto Dome, Lab 32 race",
    magic={},
)
# The 2d route bans W11 names (stage 2d plan, section 4). The Bangor Dome ban replaces the
# counter disagreement; the Medina and vortex bans follow it.
BANGOR_BAN: Final[str] = (
    "1000 A.D. was reached through the Bangor Dome gate (0x0A6&02). Convert a world save "
    "made before it, or use a default profile"
)
MEDINA_DOOR_BAN: Final[str] = (
    "Medina was entered without the End of Time pillar (0x199&80). Use a default profile, "
    "which keeps the target's story and location"
)
DECLINED_VORTEX_BAN: Final[str] = (
    "the vortex after Heckran was declined (0x1F0&01). Use a default profile, which keeps "
    "the target's story and location"
)
# Medina: arrival through the End of Time pillar 0x199&80, the Imps' house exit 0x19C&20 and
# the arrival scene 0x1A2&01, all set before any 0x4E world save; no native save holds the
# Bangor Dome gate 0x0A6&02. After Heckran: the cave entered 0x1A3&02 and the vortex taken
# 0x1F0&01. At 0x4E, 0x1A3&02 is either value, so it has no pin.
_MEDINA: Final[tuple[Pin, ...]] = (
    Pin(0x199, 0x80, (0x80,), with_ban=MEDINA_DOOR_BAN),
    Pin(0x19C, 0x20, (0x20,)),
    Pin(0x1A2, 0x01, (0x01,)),
    Pin(0x0A6, 0x02, (0x00,), BANGOR_BAN),
)
_AFTER_HECKRAN: Final[tuple[Pin, ...]] = (
    *_MEDINA,
    Pin(0x1A3, 0x02, (0x02,)),
    Pin(0x1F0, 0x01, (0x01,), with_ban=DECLINED_VORTEX_BAN),
)


def _zenan(pillar: int, jerky: int, bridge: int) -> tuple[Pin, ...]:
    """The 2c pins: Truce Canyon pillar 0x0A6&01, Jerky chain 0x0A9&1E, Gold Helm 0x19A&01
    and bridge battles 0x19A&06."""

    return (Pin(0x0A6, 0x01, (pillar,)), Pin(0x0A9, 0x1E, (jerky,)), Pin(0x19A, 0x07, (bridge,)))


# The End of Time save point: script 0x11B object 13's tile on both ROMs. DS 0x204A/0x2050
# hold 2/0 there; 0x2129 is 00 or 80 (W3 exempts it on save-point saves).
END_OF_TIME: Final[SavePoint] = SavePoint(
    "the End of Time save point", 0x1D0, 24, 22, ((2,), (0,), (0x00, 0x80))
)
# Every save on the End of Time save point: Gaspar's first talk 0x0A8&40 and Proto Dome
# cleared to 0x0C (W14), and nothing of 1000 A.D. or 600 A.D. played yet: every story bit
# the window carries from Medina on is clear (the Medina bits, Melchior's hut and the Zenan
# Bridge 0x19A&47, Heckran Cave 0x1A3&02 and 0x1AE&B7, the vortex 0x1F0&01, the Truce Canyon
# pillar 0x0A6&01 and the Jerky chain 0x0A9&1E; clear on all 64 local End of Time saves).
_AT_END_OF_TIME: Final[tuple[Pin, ...]] = (
    Pin(0x0A8, 0x40, (0x40,)),
    Pin(0x150, 0x0F, (0x0C,)),
    Pin(0x199, 0x80, (0x00,)),
    Pin(0x19C, 0x20, (0x00,)),
    Pin(0x1A2, 0x01, (0x00,)),
    Pin(0x0A6, 0x01, (0x00,)),
    Pin(0x0A9, 0x1E, (0x00,)),
    Pin(0x19A, 0x47, (0x00,)),
    Pin(0x1A3, 0x02, (0x00,)),
    Pin(0x1AE, 0xB7, (0x00,)),
    Pin(0x1F0, 0x01, (0x00,)),
)
MEDINA_COUNTER: Final[int] = 0x4E
_GRANTED: Final[tuple[Pin, ...]] = (Pin(_MAGIC_ACCESS, 0x41, (0x41,)), Pin(0x0E1, 0x02, (0x02,)))
# The window from the End of Time to Zombor (stage 2e plan, section 3): the End of Time save
# point at 0x4C and 0x4D (3a, Spekkio's grant: the counter and 0x0E1&02 travel by the event
# delta; magic access 0x1E0&7F is a story mask so that D3' and D5 judge it, but only the tech
# plan writes it), the Medina arrival (0x199&80, 0x19C&20, 0x1A2&01) and 2c, Heckran to
# Zombor, extended down to Medina at 0x4E (2d: Melchior's hut 0x19A&40, the cave entered
# 0x1A3&02, the observed cave ambushes 0x1AE&B7 and the vortex taken 0x1F0&01, story entries
# of this window only, so stage 1a and other windows never carry them). Magic access is pinned
# per counter: none before the grant, Crono's grant from 0x4D on (W13/W14).
WINDOW_2E: Final[Window] = Window(
    stage="2e",
    pairs={
        **dict.fromkeys((0x4C, SPEKKIO_COUNTER), END_OF_TIME.map_id),
        MEDINA_COUNTER: 0x1F0,
        0x51: 0x1F0,
        0x57: 0x1F1,
        0x5A: 0x1F1,
    },
    story_masks={
        _COUNTER: 0xFF,
        0x0A6: 0x01,
        0x0A9: 0x1E,
        0x0E1: 0x02,
        0x199: 0x80,
        0x19A: 0x47,
        0x19C: 0x20,
        0x1A2: 0x01,
        0x1A3: 0x02,
        0x1AE: 0xB7,
        _MAGIC_ACCESS: 0x7F,
        0x1F0: 0x01,
    },
    ds_bytes=_ds_bytes(0x07),
    bike_key_gain=False,
    pinned={
        **dict.fromkeys((0x4C, SPEKKIO_COUNTER), _AT_END_OF_TIME),
        MEDINA_COUNTER: (*_zenan(0x00, 0x00, 0x00), *_MEDINA, Pin(0x1F0, 0x01, (0x00,))),
        0x51: (*_zenan(0x00, 0x00, 0x00), *_AFTER_HECKRAN),
        0x57: (*_zenan(0x01, 0x1E, 0x01), *_AFTER_HECKRAN),
        0x5A: (*_zenan(0x01, 0x1E, 0x07), *_AFTER_HECKRAN),
    },
    carried="Spekkio's flag 0x0E1&02, the Medina arrival, Melchior's hut, Heckran Cave, "
    "Truce Canyon pillar, Jerky chain, Zenan Bridge",
    magic={
        **dict.fromkeys(range(0x100), _GRANTED),
        0x4C: (Pin(_MAGIC_ACCESS, 0x7F, (0x00,)), Pin(0x0E1, 0x02, (0x00,))),
    },
    field=END_OF_TIME,
)
WINDOWS: Final[tuple[Window, ...]] = (WINDOW_2B, WINDOW_2E)

# The route bans (stage 2d plan, section 4; stage 2c plan, section 2; stage 2b plan, section
# 4): reachable states a window rejects, each named with its fallback. The Gold Helm and race
# bans are W11 failures; the inn rest, chest 31 and the Factory are D5 failures on nominated
# entries. Any other nominated change gets the generic text.
_GOLD_HELM: Final[tuple[int, int]] = (0x19A, 0x01)
GOLD_HELM_BAN: Final[str] = (
    "the Gold Helm was not taken (0x19A&01). Take the helm from the Zenan Bridge captain "
    "before saving, or convert with a default profile (story stays with the target)"
)
_INN_TUPLE: Final[range] = range(0x166, 0x16D)
INN_BAN: Final[str] = (
    "an inn rest (0x166). Convert a world save made before the rest, or use a default profile"
)
CHEST_31_BAN: Final[str] = (
    "chest 31 (0x004&80). Convert a world save made before opening it, or use a default profile"
)
# Entering the Factory sets 0x058&04 at its entrance map; the Factory stays outside 2b.
FACTORY_BAN: Final[str] = (
    "entering the Factory (0x058). Convert a world save made before entering it, or use a "
    "default profile"
)
# The 3a route bans (stage 3 plan, section 3): Robo's grant (0x1E0&08, never played) or his
# talk (0x0E2&01, nominated), and a won Spekkio fight (0x0E1&04..80, prizes not listed). Like
# every route ban they are named in whichever window the change is refused.
ROBO_BAN: Final[str] = (
    "Spekkio's grant or talk with Robo in the party (0x1E0&08, 0x0E2&01). Use a default "
    "profile, which keeps the target's story and techs"
)
FIGHT_BAN: Final[str] = (
    "a won Spekkio fight (0x0E1&FC). Convert a save made before the fight, or use a default profile"
)
# Nominated entries whose change is a named route ban, by (event, mask).
_NOMINATED_BANS: Final[dict[tuple[int, int], str]] = {
    (0x004, 0x80): CHEST_31_BAN,
    (0x058, 0x25): FACTORY_BAN,
    (0x0E2, 0x01): ROBO_BAN,
}
POWER_TAB_BAN: Final[str] = (
    "the Proto Dome Power Tab (0x14A&01). Convert a world save made before collecting it, or "
    "use a default profile"
)
# The location-kind bans LK (stage 2e plan, section 3): a return from the End of Time save
# point to the world map carries only gated compositions. Spekkio's grant and the departure
# were gated separately, never together; no leg leaves the End of Time for 600 A.D. in one
# hop; and an End of Time save after Medina is not a window pair.
LEAVE_BAN: Final[str] = (
    "Spekkio's grant and leaving the End of Time in one conversion. Convert a save made at the "
    "End of Time save point after the grant first, or use a default profile"
)
ERA_BAN: Final[str] = (
    "leaving the End of Time and reaching 600 A.D. in one conversion. Convert a world save "
    "made in 1000 A.D. first, or use a default profile"
)
AFTER_MEDINA_BAN: Final[str] = (
    "a save at the End of Time save point after Medina (counter 0x4E or later). Convert a "
    "world-map save instead, or use a default profile"
)
# The last counter a return from the End of Time save point may reach: Heckran (0x51).
_LEAVE_LIMIT: Final[int] = 0x51


def ambush_ban(mask: int) -> str:
    """The route ban of a Heckran Cave ambush bit ``0x1AE&mask`` no native save holds."""

    return (
        f"0x1AE&{mask:02X} (a Heckran Cave ambush never observed natively). Convert a world "
        "save made before the cave, or use a default profile"
    )


# Route bans on changes the table does not admit (an unlisted bit, or a value no native save
# held), by (event, mask); D5 reports them after the table's own reason.
_CHANGE_BANS: Final[dict[tuple[int, int], str]] = {
    (0x14A, 0x01): POWER_TAB_BAN,
    (0x1AE, 0x08): ambush_ban(0x08),
    (0x1AE, 0x40): ambush_ban(0x40),
    (0x0E1, 0xFC): FIGHT_BAN,
    (_MAGIC_ACCESS, 0x08): ROBO_BAN,
}
_KEY_FEATURE: Final[str] = "canonical.inventory.key_item"
# The (field, message) of each ordinary-plan note that the location writes make obsolete;
# any other note on these fields stays.
_LOCATION_NOTES: Final[frozenset[tuple[str, str]]] = frozenset(
    {
        (
            "canonical.progress.position",
            "position mapping not implemented; preserving target template value",
        ),
        (
            "canonical.progress.world",
            "world/map word still carries unresolved era semantics; preserving target",
        ),
        (
            "canonical.progress.position",
            "reverse SNES planning does not own position writes; keep spawn/location bytes "
            "from the chosen SNES template",
        ),
        (
            "canonical.progress.world",
            "reverse SNES planning does not own map/world writes; keep world/map bytes from "
            "the chosen SNES template until CT-012 evidence is strong enough",
        ),
    }
)
_LENGTHS: Final[dict[str, int]] = {"u8": 1, "u16le": 2}


def _unsupported(window: Window, what: str) -> str:
    """A rejection a crossing profile phrases for users: ``what`` is not supported here."""

    return f"not supported in the {window.stage} window: {what}"


def crossing_story_note(window: Window) -> str:
    """The preserved-story note of an accepted return in ``window``."""

    return (
        f"Story is preserved except the admitted story counter, {window.carried} and chest "
        "bits and Truce Inn flags carried from the story sidecar"
    )


def stage_warning(event_bytes: int, window: Window) -> str:
    """The warning a successful return carries; it names the hop's window and its route
    bans."""

    if window.stage == "2b":
        return (
            "Experimental story crossing, stage 2b (gameplay acceptance pending): "
            f"{event_bytes} event byte(s) take admitted counter, {window.carried}, chest or "
            "Truce Inn changes made on the other platform; the Bike Key gain and the world-map "
            "location come from the source, and a return across Robo's join (counter 0x37 to "
            "0x3C) also takes the roster and joined mask (on DS also Robo's name-entry and "
            "Extras bits). Otherwise the roster and joined mask stay target-owned, as do the "
            "inn, fair and other events. Not supported in the 2b window: entering the Factory, "
            "a Proto Dome swap between two 0x3C saves (a join whose source swapped to "
            "another recorded roster before saving is supported), meeting Johnny without "
            "racing or winning the race, or the Bike Key and Robo's join in one conversion; "
            "convert a world save made before them, or use a default profile."
        )
    return (
        "Experimental story crossing, stage 2e (gameplay acceptance pending): "
        f"{event_bytes} event byte(s) take admitted counter, {window.carried}, chest or Truce "
        "Inn changes made on the other platform; Spekkio's grant moves with the tech unit "
        "(magic access 0x1E0, tech counts, masks and TP). A source on the world map gives the "
        "world-map location, which may change the era; one that left the End of Time save "
        "point also clears the save-point latch 0x1CF and, on DS, sets the world mode bytes "
        "0x204A, 0x2050 and 0x2129. A source on the End of Time save point keeps the "
        "template's location and every field byte. The DS locals, world song 0x2082, area "
        "registry, minimap and music history 0x20B6 keep the template's values, as do the "
        "roster, joined mask, keys, inn, fair and other events. Not supported in the 2e "
        "window: a field save other than the End of Time save point, Spekkio's grant and "
        "leaving the End of Time in one conversion, leaving the End of Time and reaching 600 "
        "A.D. in one conversion, an End of Time save after Medina, Spekkio's grant or talk "
        "with Robo in the party, a won Spekkio fight, reaching 1000 A.D. through the Bangor "
        "Dome gate, entering Medina without the End of Time pillar, declining the vortex after "
        "Heckran, a Heckran Cave ambush never observed natively, the Proto Dome Power Tab, "
        "leaving the Zenan Bridge captain without taking the Gold Helm, an inn rest, or "
        "opening Guardia Kitchen chest 31; convert a save made before them, or use a default "
        "profile."
    )


def window_of(record: StoryRecord) -> Window | None:
    """The window in which the record's counter and primary map form a pair, if any."""

    counter, map_id = record.events[_COUNTER], record.locations[0].map_id
    return next((window for window in WINDOWS if window.pairs.get(counter) == map_id), None)


def save_point_of(record: StoryRecord) -> SavePoint | None:
    """G3': the save point the record stands on, when its counter and map form a pair of a
    window with one and the map is the save point's. The save-point test then replaces the
    world-save test for the record on a crossing profile; any other record, including one on
    the save point's map at a counter that forms no pair there, takes the world-save test."""

    window = window_of(record)
    point = None if window is None else window.field
    return point if point is not None and record.locations[0].map_id == point.map_id else None


def leaves_save_point(ancestor: StoryRecord, source: StoryRecord) -> bool:
    """The field -> world shape: the ancestor stands on its window's save point and the source
    on a world pair of the same window."""

    window = window_of(ancestor)
    return (
        save_point_of(ancestor) is not None
        and window_of(source) is window
        and save_point_of(source) is None
    )


def location_owned_events(ancestor: StoryRecord, source: StoryRecord) -> frozenset[int]:
    """The events the location writer owns on a hop: the save-point latch 0x1CF on the field
    -> world shape when it changes exactly 80 -> 00. The delta (D3', D4, D5, D7 and its
    writes) skips them; any other 0x1CF change stays a scene-byte change."""

    change = (ancestor.events[_SAVE_LATCH], source.events[_SAVE_LATCH])
    if leaves_save_point(ancestor, source) and change == (_LATCH_SET, 0x00):
        return frozenset((_SAVE_LATCH,))
    return frozenset()


def delta_events(ancestor: StoryRecord, source: StoryRecord) -> list[int]:
    """The events a crossing return's delta judges and writes: those that differ between the
    ancestor and the source, less the location-owned ones."""

    owned = location_owned_events(ancestor, source)
    return [index for index in differing_events(ancestor, source) if index not in owned]


def tech_owns_magic(window: Window | None) -> bool:
    """Whether only the tech plan writes 0x1E0 in ``window``: the window spans Spekkio's grant,
    so the event delta skips it and the planned output reads it from the tech plan."""

    return window is not None and min(window.pairs) < SPEKKIO_COUNTER <= max(window.pairs)


def crosses_grant(hop: tuple[StoryRecord, StoryRecord, StoryRecord], window: Window | None) -> bool:
    """A return across Spekkio's grant: all three records resolve to ``window``, the ancestor
    below 0x4D and the source at or above it. W5' then replaces W5 (``spekkio_unit``)."""

    ancestor, source, _ = hop
    return (
        window is not None
        and all(window_of(record) is window for record in hop)
        and crosses_spekkio(ancestor, source)
    )


def same_save_point(left: StoryRecord, right: StoryRecord) -> bool:
    """A1': both records stand on one window's save point. Their primaries are then compared on
    map and tile only, because the facing is template-owned."""

    point = save_point_of(left)
    return point is not None and save_point_of(right) is point


def _same_place(left: StoryRecord, right: StoryRecord) -> bool:
    """Whether two records stand at the same primary location (A1' on a save point)."""

    if same_save_point(left, right):
        return left.locations[0][:3] == right.locations[0][:3]
    return left.locations[0] == right.locations[0]


def hop_window(records: Iterable[StoryRecord]) -> Window | None:
    """The one window every in-window record of a hop resolves to; None when no record
    resolves or the records resolve to different windows (W2 then rejects the hop)."""

    windows = [window for record in records if (window := window_of(record)) is not None]
    if windows and all(window is windows[0] for window in windows):
        return windows[0]
    return None


def _window_failures(labelled: Sequence[tuple[str, StoryRecord]]) -> list[str]:
    """W2: each record resolves to a window, and all of them to the same one."""

    reasons: list[str] = []
    resolved: list[tuple[str, Window]] = []
    for label, record in labelled:
        window = window_of(record)
        if window is None:
            counter, map_id = record.events[_COUNTER], record.locations[0].map_id
            reasons.append(
                f"outside the story-crossing windows: {label} counter 0x{counter:02X} "
                f"on map 0x{map_id:03X}"
            )
        else:
            resolved.append((label, window))
    if any(window is not resolved[0][1] for _, window in resolved):
        first = resolved[0][1]
        reasons.append(
            "crosses story-crossing windows: "
            + ", ".join(
                f"{label} {window.stage}"
                for number, (label, window) in enumerate(resolved)
                if number == 0 or window is not first
            )
        )
    return reasons


def _ds_window_failures(label: str, record: StoryRecord, slot: bytes, window: Window) -> list[str]:
    """W3: the DS-only bytes hold the value of the record's window. On a save-point record the
    save-point test judges the DS mode bytes (0x2129 among them) instead."""

    point = save_point_of(record)
    exempt = {offset for offset, _ in DS_MODE_BYTES} if point is not None else set[int]()
    differing = [
        offset
        for offset, value in window.ds_bytes.items()
        if offset not in exempt and slot[offset] != value
    ]
    if not differing:
        return []
    return [
        f"{label} DS-only script block differs from the {window.stage} window value at "
        + ", ".join(f"0x{offset:X}" for offset in sorted(differing))
    ]


def _pin_failures(label: str, events: bytes, pin: Pin, window: Window, subject: str) -> list[str]:
    """One W11 or W13 pin on ``events``: nothing, its route ban, or the disagreement of
    ``subject`` with the counter, followed by its ``with_ban``."""

    actual = events[pin.event] & pin.mask
    if actual in pin.values:
        return []
    value = pin.values[0]
    helm_index, helm = _GOLD_HELM
    if pin.ban is not None:
        return [_unsupported(window, pin.ban)]
    if pin.event == helm_index and value & helm and actual == value & ~helm:
        return [_unsupported(window, GOLD_HELM_BAN)]
    disagreement = (
        f"{subject} disagree: {label} 0x{pin.event:03X}&{pin.mask:02X} is 0x{actual:02X} at "
        f"counter 0x{events[_COUNTER]:02X}, not "
        + " or ".join(f"0x{allowed:02X}" for allowed in pin.values)
    )
    if pin.with_ban is None:
        return [disagreement]
    return [disagreement, _unsupported(window, pin.with_ban)]


def _pinned_failures(label: str, events: bytes, window: Window) -> list[str]:
    """W11: the story bits the window pins at the counter of ``events``; W13 (W14): the
    magic access it pins there."""

    counter = events[_COUNTER]
    pins = [
        *((pin, "story bits and counter") for pin in window.pinned.get(counter, ())),
        *((pin, "magic access and story counter") for pin in window.magic.get(counter, ())),
    ]
    return [
        reason
        for pin, subject in pins
        for reason in _pin_failures(label, events, pin, window, subject)
    ]


def _magic_members(value: int) -> str:
    """The members whose bit ``1 << character`` the magic-access byte holds, Crono to Frog;
    Spekkio sets 0x40 together with Crono's bit, so it names no one."""

    members = [PARTY_ID_TO_NAME[member] for member in range(5) if value >> member & 1]
    return ", ".join(members) or "none"


def magic_failures(source: StoryRecord, template: StoryRecord) -> list[str]:
    """W5a, on anchors and returns: name a difference in the low magic-access bits of the
    source and template, for which the tech plan keeps the template's whole tech unit; the
    player guard and W5 still reject it as they do."""

    held, kept = source.events[_MAGIC_ACCESS], template.events[_MAGIC_ACCESS]
    if not (held ^ kept) & 0x7F:
        return []
    return [
        f"magic access differs: source 0x{held:02X} ({_magic_members(held)}), template "
        f"0x{kept:02X} ({_magic_members(kept)}); the parties met Spekkio differently or a leg "
        "revisited him. Convert with a default profile, which keeps the target's techs"
    ]


def _two_way_failures(label: str, counter: int, keys: Iterable[int]) -> list[str]:
    """W10: the Bike Key is held exactly from counter 0x37 on; the Seed and the Jerky are
    never held."""

    held = set(keys)
    reasons = [
        f"Bike Key and story counter disagree: {label} holds the {name}"
        for key, name in NEVER_HELD.items()
        if key in held
    ]
    if (BIKE_KEY in held) != (counter >= BIKE_KEY_COUNTER):
        state = "holds" if BIKE_KEY in held else "lacks"
        reasons.append(
            f"Bike Key and story counter disagree: {label} {state} the Bike Key "
            f"at counter 0x{counter:02X}"
        )
    return reasons


def _key_ids(record: StoryRecord) -> list[int]:
    return [item_id for item_id, _ in record.keys]


def hop_failures(labelled: Sequence[tuple[str, StoryRecord, bytes | None]]) -> list[str]:
    """W2 on every record of the hop; W3 (DS records with a slot), W11, W13 and, in the 2b
    window, J1-J3 against each in-window record's own window; W10. Anchors pass the source
    and template, returns also the ancestor, whose slot the sidecar does not carry."""

    reasons = _window_failures([(label, record) for label, record, _ in labelled])
    for label, record, slot in labelled:
        window = window_of(record)
        if window is None:
            continue
        if slot is not None and record.format_id == "ds-raw":
            reasons.extend(_ds_window_failures(label, record, slot, window))
        reasons.extend(_pinned_failures(label, record.events, window))
        if window is WINDOW_2B:
            reasons.extend(party_failures(label, record))
    for label, record, _ in labelled:
        reasons.extend(_two_way_failures(label, record.events[_COUNTER], _key_ids(record)))
    return reasons


def _global_bits(table: AdmissionTable, index: int) -> int:
    """Admitted pickup and history bits at ``index``; every window may change them."""

    bits = 0
    for entry in table.covering(index, 0xFF):
        if entry.admission == "admitted" and entry.entry_class in ("pickup", "history"):
            bits |= entry.mask
    return bits


def scope_failure(
    ancestor: StoryRecord, source: StoryRecord, table: AdmissionTable, window: Window
) -> str | None:
    """D3': roster and joined mask equal the ancestor's, except on a join hop, whose party
    the join guards judge; every changed event bit lies in the window's story masks or in an
    admitted pickup or history entry. Keys and locations are checked by W6 and W2."""

    party = not is_join_hop(ancestor, source, window)
    changed = [
        label
        for label, differs in (
            ("roster", party and ancestor.roster != source.roster),
            ("joined mask", party and ancestor.joined != source.joined),
        )
        if differs
    ]
    events = [
        f"0x{index:03X}"
        for index in delta_events(ancestor, source)
        if (ancestor.events[index] ^ source.events[index])
        & ~(window.story_masks.get(index, 0) | _global_bits(table, index))
    ]
    if events:
        changed.append("story events " + ", ".join(events))
    return _unsupported(window, ", ".join(changed)) if changed else None


def nominated_failures(
    window: Window, table: AdmissionTable, index: int, changed: int
) -> list[str]:
    """D5 on a crossing profile, for a change whose worst entry is only nominated: every
    nominated entry the change touches, each as the route ban it is or the generic text,
    with the fallback. The inn tuple is one ban."""

    if index in _INN_TUPLE:
        return [_unsupported(window, INN_BAN)]
    return [
        _unsupported(
            window,
            _NOMINATED_BANS.get(
                (index, entry.mask),
                f"0x{index:03X}&{entry.mask:02X} (nominated only). Convert a world save made "
                "before this change, or use a default profile",
            ),
        )
        for entry in table.covering(index, changed)
        if entry.admission == "nominated"
    ]


def change_bans(window: Window, index: int, changed: int) -> list[str]:
    """D5 on a crossing profile, for a change the table does not admit: the route bans among
    the changed bits, reported after the table's reason."""

    return [
        _unsupported(window, ban)
        for (event, mask), ban in _CHANGE_BANS.items()
        if event == index and mask & changed
    ]


def report_stage(
    profile: CapabilityProfile,
    *,
    source_slot: bytes,
    source_format: StoryFormat,
    template_slot: bytes,
    template_format: StoryFormat,
    baseline: SidecarStory | UnreadableSidecarStory | None,
) -> StoryStage:
    """The ``stage`` a story report names. Crossing profiles name the window the hop resolves
    to (its ancestor, when the sidecar holds a readable one, source and template): "2b" or
    "2e". A crossing hop without one window, which W2 rejects, names "2e" (it named "2d"
    before the merge). Other profiles report ``story_stage``."""

    if not profile.can_write(CROSSING_GROUP):
        return story_stage(profile)
    records = [
        extract_story_record(source_slot, source_format),
        extract_story_record(template_slot, template_format),
    ]
    if isinstance(baseline, SidecarStory):
        with suppress(ValueError):
            records.append(record_from_regions(baseline.ancestor, source_format))
    window = hop_window(records)
    return "2e" if window is None else window.stage


def report_location_owned(
    profile: CapabilityProfile,
    *,
    source_slot: bytes,
    source_format: StoryFormat,
    baseline: SidecarStory | UnreadableSidecarStory | None,
) -> frozenset[int]:
    """The events the story report's delta leaves to the location writer, as the planner
    does: on crossing profiles with a readable ancestor, ``location_owned_events``."""

    if profile.can_write(CROSSING_GROUP) and isinstance(baseline, SidecarStory):
        with suppress(ValueError):
            ancestor = record_from_regions(baseline.ancestor, source_format)
            return location_owned_events(ancestor, extract_story_record(source_slot, source_format))
    return frozenset()


def report_save_points(
    profile: CapabilityProfile,
    *,
    source_slot: bytes,
    source_format: StoryFormat,
    template_slot: bytes,
    template_format: StoryFormat,
) -> tuple[SavePoint | None, SavePoint | None]:
    """The save points whose test the story report applies to the source and template in
    place of the world-save test, as the planner does: on crossing profiles, the save point
    each record stands on (``save_point_of``)."""

    if not profile.can_write(CROSSING_GROUP):
        return None, None
    return (
        save_point_of(extract_story_record(source_slot, source_format)),
        save_point_of(extract_story_record(template_slot, template_format)),
    )


def _key_entry(index: int) -> int:
    """Slot offset of DS key-item entry ``index``."""

    return KEY_ITEMS_OFFSET + index * INVENTORY_ENTRY_SIZE


def _key_position(plan: ConversionPlan, template: StoryRecord, template_slot: bytes) -> int | None:
    """Entry for a Bike Key: the DS entry after the last key (None when the list is full or
    has a hole), or the lowest SNES bag index whose planned source-inventory ID is 0."""

    if template.format_id == "ds-raw":
        # An entry is used when its ID (u16) or count is set; the opaque fourth byte stays.
        used = [
            any(template_slot[_key_entry(index) : _key_entry(index) + 3])
            for index in range(KEY_ITEMS_MAX)
        ]
        if all(used):
            return None
        first = used.index(False)
        # How the game treats a hole in the key list is unverified: fail closed.
        return None if any(used[first:]) else first
    planned = {w.field: w.value_preview for w in plan.writes if w.planner == "inventory"}
    return next(
        (
            index
            for index in range(256)
            if planned.get(f"canonical.inventory.native_items[{index}].snes_id") == 0
        ),
        None,
    )


def key_failure(
    plan: ConversionPlan,
    ancestor: StoryRecord,
    source: StoryRecord,
    template: StoryRecord,
    template_slot: bytes,
    window: Window | None,
) -> str | None:
    """W6: template keys equal the ancestor's; the source adds the window's key gain (2a: at
    most one Bike Key, with room for it in the template; 2d, or no single window: none)."""

    if template.keys != ancestor.keys:
        return "key change not admitted: template keys differ from the ancestor's"
    if source.keys == ancestor.keys:
        return None
    if window is None or not window.bike_key_gain:
        return (
            f"key change not admitted: source keys {_describe(source.keys)} are not the "
            f"ancestor's {_describe(ancestor.keys)}"
        )
    if source.keys != tuple(sorted((*ancestor.keys, (BIKE_KEY, 1)))):
        return (
            f"key change not admitted: source keys {_describe(source.keys)} are not the "
            f"ancestor's {_describe(ancestor.keys)} plus one Bike Key"
        )
    if _key_position(plan, template, template_slot) is None:
        return (
            "key change not admitted: no free key position for the Bike Key "
            "(a full or holed DS key list, or a full SNES bag)"
        )
    return None


def _describe(keys: Sequence[tuple[int, int]]) -> str:
    return "[" + ", ".join(f"0x{item_id:X}x{count}" for item_id, count in keys) + "]"


def accepted_key_entry(
    plan: ConversionPlan,
    ancestor: StoryRecord,
    source: StoryRecord,
    template: StoryRecord,
    template_slot: bytes,
    window: Window | None,
) -> int | None:
    """The template entry for an accepted Bike Key gain, or None when the source gains no key
    or W6 rejects the gain. Returns compute this once; the loss strip, the W10 output check
    and the key write all use it."""

    if source.keys == ancestor.keys:
        return None
    if key_failure(plan, ancestor, source, template, template_slot, window) is not None:
        return None
    return _key_position(plan, template, template_slot)


def without_bike_key_loss(
    plan: ConversionPlan, source_format: StoryFormat, key_entry: int | None
) -> ConversionPlan:
    """Drop the single source-inventory loss an accepted Bike Key gain replaces.

    Only a loss equal in every property to the one ``_key_losses`` reports for a Bike Key
    count of 1 is removed; every other loss stays, so the player guard still rejects it.
    Returns only (delta mode) call this, with ``accepted_key_entry``; a window without a
    key gain has no accepted entry, so nothing is stripped.
    """

    if key_entry is None:
        return plan
    key_id = BIKE_KEY if source_format == "ds-raw" else _SNES_BIKE_KEY
    stripped = PlanLoss(
        field=f"{_KEY_FEATURE}[0x{key_id:X}]",
        class_="lossy",
        reason=KEY_LOSS_REASON,
        source_value=1,
        written_value=0,
        severity="warning",
    )
    return replace(plan, losses=tuple(loss for loss in plan.losses if loss != stripped))


def _merged_events(ancestor: StoryRecord, source: StoryRecord, template: StoryRecord) -> bytes:
    """The planned output's events: ``(template & ~c) | (source & c)`` with
    ``c = ancestor ^ source`` at every index."""

    return bytes(
        (left & ~(before ^ after)) | (after & (before ^ after))
        for before, after, left in zip(ancestor.events, source.events, template.events, strict=True)
    )


def _output_failures(
    location: Location, output: bytes, keys: Sequence[int], window: Window | None
) -> list[str]:
    """W10 on the planned output; with one hop window also L1 (the output's counter and the
    primary map at ``location``, the written or kept one, form a window pair), W11 and W13."""

    counter = output[_COUNTER]
    reasons = _two_way_failures("planned output", counter, keys)
    if window is None:
        return reasons
    map_id = location.map_id
    if window.pairs.get(counter) != map_id:
        reasons.append(
            f"planned output counter 0x{counter:02X} on map 0x{map_id:03X} is not a pair of "
            f"the {window.stage} window"
        )
    reasons.extend(_pinned_failures("planned output", output, window))
    return reasons


def _magic_write_failures(
    plan: ConversionPlan,
    hop: tuple[StoryRecord, StoryRecord, StoryRecord],
    template_slot: bytes,
    window: Window | None,
) -> list[str]:
    """W5: the tech planner writes (source & 0x7F) | (template & 0x80) to event 0x1E0, and no
    record of the hop differs there. A return across Spekkio's grant replaces it with the
    planned-output part of W5' and M1 (``spekkio_unit.output_failures``)."""

    if crosses_grant(hop, window):
        return output_failures(plan, hop, template_slot)
    ancestor, source, template = hop
    magic = template.events[_MAGIC_ACCESS]
    planned_magic = [write.value_preview for write in plan.writes if write.field == MAGIC_FIELD]
    if {ancestor.events[_MAGIC_ACCESS], source.events[_MAGIC_ACCESS]} != {magic} or (
        planned_magic != [magic]
    ):
        return ["magic access 0x1E0 must agree with the tech plan"]
    return []


def _planned_output(
    plan: ConversionPlan, hop: tuple[StoryRecord, StoryRecord, StoryRecord], window: Window | None
) -> bytes:
    """The planned output's events. Where the tech plan alone writes 0x1E0, the output holds
    its write, or the template's byte when it writes none."""

    ancestor, source, template = hop
    output = bytearray(_merged_events(ancestor, source, template))
    if tech_owns_magic(window):
        planned = [write.value_preview for write in plan.writes if write.field == MAGIC_FIELD]
        output[_MAGIC_ACCESS] = next(
            (value for value in planned if isinstance(value, int)), template.events[_MAGIC_ACCESS]
        )
    return bytes(output)


def return_failures(
    plan: ConversionPlan,
    hop: tuple[StoryRecord, StoryRecord, StoryRecord],
    template_slot: bytes,
    key_entry: int | None,
    window: Window | None,
) -> list[str]:
    """The counter regression, D7, W5 (W5' and M1 across Spekkio's grant), W6, W8, W10, L1,
    W11 and W13 on the planned output of ``hop`` (ancestor, source, template), the
    location-kind bans LK, and in the 2b window ``join_failures``. W2, W3, W10, W11 and J1-J3
    on the records are ``hop_failures``; L2 on the crossed plan is ``leave_failures``."""

    ancestor, source, template = hop
    reasons: list[str] = []
    before, after = ancestor.events[_COUNTER], source.events[_COUNTER]
    if after < before:
        reasons.append(f"story counter fell from 0x{before:02X} to 0x{after:02X}")
    disagree = [
        f"0x{index:03X}&{bits:02X}"
        for index in delta_events(ancestor, source)
        if (
            bits := (template.events[index] ^ ancestor.events[index])
            & (ancestor.events[index] ^ source.events[index])
        )
    ]
    if disagree:
        reasons.append("template and ancestor disagree at " + ", ".join(disagree))
    reasons.extend(_magic_write_failures(plan, hop, template_slot, window))
    keys = key_failure(plan, ancestor, source, template, template_slot, window)
    if keys is not None:
        reasons.append(keys)
    if not _same_place(template, ancestor):
        reasons.append("template location differs from the ancestor")
    gained = [] if key_entry is None else [BIKE_KEY]
    # L1': a source on the save point keeps the template's location, so its map is the
    # output's; any other source gives its own.
    kept = save_point_of(source) is not None
    location = (template if kept else source).locations[0]
    output = _planned_output(plan, hop, window)
    reasons.extend(_output_failures(location, output, [*_key_ids(template), *gained], window))
    reasons.extend(_kind_failures(hop, window))
    reasons.extend(join_failures(plan, hop, window))
    return reasons


def _field_to_world(hop: tuple[StoryRecord, StoryRecord, StoryRecord]) -> bool:
    """A return from the save point to the world map: the ancestor and template stand on the
    save point, the source on a world pair of the same window."""

    ancestor, source, template = hop
    return leaves_save_point(ancestor, source) and save_point_of(template) is not None


def _kind_failures(
    hop: tuple[StoryRecord, StoryRecord, StoryRecord], window: Window | None
) -> list[str]:
    """LK, in a window with a save point: on the field -> world shape the leave ban (an
    ancestor before Spekkio's grant) and the era ban (a source past Heckran); and a source on
    the save point's map from Medina's counter on."""

    if window is None or window.field is None:
        return []
    ancestor, source, _ = hop
    after = source.events[_COUNTER]
    reasons: list[str] = []
    if _field_to_world(hop):
        if ancestor.events[_COUNTER] < SPEKKIO_COUNTER:
            reasons.append(_unsupported(window, LEAVE_BAN))
        if after > _LEAVE_LIMIT:
            reasons.append(_unsupported(window, ERA_BAN))
    if source.locations[0].map_id == window.field.map_id and after >= MEDINA_COUNTER:
        reasons.append(_unsupported(window, AFTER_MEDINA_BAN))
    return reasons


def leave_failures(
    plan: ConversionPlan, hop: tuple[StoryRecord, StoryRecord, StoryRecord], template_slot: bytes
) -> list[str]:
    """L2, on the field -> world shape: the template slot with the crossed plan's story and
    crossing writes applied passes the world-save test (the map, the latch 0x1CF and, on DS,
    the world copies and mode bytes) and holds the source's three location tuples, the ones
    L1 judged. It reads the writes, not the merged events, because the delta skips the latch
    whether or not the location writer clears it."""

    if not _field_to_world(hop):
        return []
    slot = bytearray(template_slot)
    for write in plan.writes:
        if write.planner not in STORY_PLANNERS:
            continue
        value = write.value_preview
        if not isinstance(value, int):
            raise ValueError(f"story write {write.field} has no integer value")
        slot[write.offset : write.offset + write.length] = value.to_bytes(write.length, "little")
    output = extract_story_record(bytes(slot), hop[2].format_id)
    reasons: list[str] = []
    problems = world_save_problems(output)
    if problems:
        reasons.append("planned output fails the world-save test: " + "; ".join(problems))
    if output.locations != hop[1].locations:
        reasons.append("planned output location differs from the source's")
    return reasons


def _write(field: str, offset: int, encoding: str, value: int) -> PatchWrite:
    return PatchWrite("slot", field, offset, _LENGTHS[encoding], encoding, CROSSING_GROUP, value)


def _bike_key_writes(template_format: StoryFormat, index: int) -> tuple[PatchWrite, PatchWrite]:
    if template_format == "ds-raw":
        offset = _key_entry(index)
        field = f"{_KEY_FEATURE}[{index}]"
        return (
            _write(f"{field}.ds_id", offset, "u16le", BIKE_KEY),
            _write(f"{field}.count", offset + 2, "u8", 1),
        )
    field = f"canonical.inventory.native_items[{index}]"
    return (
        _write(f"{field}.snes_id", index, "u8", _SNES_BIKE_KEY),
        _write(f"{field}.count", 0x100 + index, "u8", 1),
    )


def _location_writes(source: StoryRecord, template_format: StoryFormat) -> list[PatchWrite]:
    """The three source tuples, plus the DS world copies of the primary tile on DS output."""

    writes: list[PatchWrite] = []
    for number, (offset, location) in enumerate(
        zip(LOCATION_OFFSETS[template_format], source.locations, strict=True)
    ):
        field = f"canonical.progress.locations[{number}]"
        writes.extend(
            (
                _write(f"{field}.map_id", offset, "u16le", location.map_id),
                _write(f"{field}.x", offset + 2, "u8", location.x),
                _write(f"{field}.y", offset + 3, "u8", location.y),
                _write(f"{field}.facing", offset + 4, "u8", location.facing),
            )
        )
    if template_format == "ds-raw":
        primary = source.locations[0]
        world = "canonical.progress.ds_world"
        writes.extend(
            (
                _write(f"{world}.entrance_x8", DS_ENTRANCE_OFFSET, "u16le", primary.x * 8),
                _write(f"{world}.entrance_y8", DS_ENTRANCE_OFFSET + 2, "u16le", primary.y * 8),
            )
        )
    return writes


def _leave_writes(template_format: StoryFormat) -> list[PatchWrite]:
    """The field -> world writes besides the location: the save-point latch 0x1CF cleared and,
    on DS output, the world mode bytes 0x204A/0x2050/0x2129 = 5/0/00, the first value a world
    save may hold (``DS_MODE_BYTES``)."""

    writes = [
        _write(
            f"canonical.progress.story_state.events[0x{_SAVE_LATCH:03X}]",
            EVENTS_OFFSET[template_format] + _SAVE_LATCH,
            "u8",
            0x00,
        )
    ]
    if template_format == "ds-raw":
        writes.extend(
            _write(f"canonical.progress.ds_world.mode[0x{offset:X}]", offset, "u8", allowed[0])
            for offset, allowed in DS_MODE_BYTES
        )
    return writes


def crossing_plan(
    plan: ConversionPlan,
    source: StoryRecord,
    template: StoryRecord,
    key_entry: int | None,
) -> ConversionPlan:
    """Add the Bike Key, location and DS world-copy writes of an accepted return. Location
    ownership follows the source's kind: a source on the save point writes no location (the
    template stands at the same save point, so its location notes stay); a source on a world
    pair gives its tuples and DS world copies, and when the template stands on the save point
    (field -> world) also the cleared latch 0x1CF and the DS world mode bytes.

    Call only after every check passed: on SNES the Bike Key pair replaces the
    source-inventory writes of its index, which the player guard requires to exist.
    """

    kept = save_point_of(source) is not None
    writes = [] if kept else _location_writes(source, template.format_id)
    if not kept and save_point_of(template) is not None:
        writes.extend(_leave_writes(template.format_id))
    notes = frozenset[tuple[str, str]]() if kept else _LOCATION_NOTES
    features = [
        feature
        for feature in plan.preserved_target_features
        if (feature.field, feature.reason) not in notes
    ]
    replaced: set[str] = set()
    if key_entry is not None:
        key_writes = _bike_key_writes(template.format_id, key_entry)
        replaced = {write.field for write in key_writes}
        writes.extend(key_writes)
        features = [feature for feature in features if feature.field != _KEY_FEATURE]
        features.append(
            PreservedTargetFeature(
                field=f"{_KEY_FEATURE}.other_keys",
                class_="preserve_target",
                reason="Key items are preserved except the Bike Key gained on the other "
                "platform, carried by the story crossing",
            )
        )
    stripped = without_bike_key_loss(plan, source.format_id, key_entry)
    return replace(
        stripped,
        owned_field_groups=(*plan.owned_field_groups, CROSSING_GROUP),
        writes=(
            *(w for w in plan.writes if not (w.planner == "inventory" and w.field in replaced)),
            *writes,
        ),
        issues=tuple(issue for issue in plan.issues if (issue.field, issue.message) not in notes),
        preserved_target_features=tuple(features),
    )


# Robo's join in the 2b window (docs/research/story-stage2b-plan.md, sections 4 to 7).

JOIN_COUNTER: Final[int] = 0x3C
_CHOICE_EVENT: Final[int] = 0x150
_CHOICE_MASK: Final[int] = 0x03
_JOINED: Final[dict[bool, int]] = {False: 0xE8, True: 0xF8}
# 0x150&03 names who stays behind in Proto Dome; that member leaves the active party.
_STAYS_BEHIND: Final[dict[int, str]] = {0x01: "Marle", 0x02: "Lucca"}
_CHOICES: Final[dict[int, str]] = {
    0x00: "without a Proto Dome choice",
    0x01: "with Marle staying",
    0x02: "with Lucca staying",
    0x03: "with both staying",
}
_ROBO: Final[str] = "Robo"
_PLATFORMS: Final[dict[StoryFormat, str]] = {"snes-raw": "SNES", "ds-raw": "DS"}
_PARTY_FIELD: Final[str] = "canonical.party.active"
# DS only: the name-entry mask 0xD5A and the Extras unlock byte 0x20AE gain Robo's bit 3.
_DS_JOIN_BYTES: Final[tuple[tuple[str, int], ...]] = (
    ("canonical.party.ds_name_entry_mask", 0xD5A),
    ("canonical.party.ds_extras_unlock[0]", 0x20AE),
)
_ROBO_BIT: Final[int] = 0x08


class Layout(NamedTuple):
    """A natively recorded roster: positions 0-2 hold ``active`` in any order and positions
    3-8 one of the ``reserves`` the game wrote."""

    active: frozenset[int]
    reserves: frozenset[bytes]


_PRE_JOIN: Final[Layout] = Layout(
    frozenset((0x00, 0x01, 0x02)), frozenset((bytes.fromhex("81 82 80 80 80 80"),))
)
# Marle's reserve order is 82 01 after the join and 01 82 after a Proto Dome swap; a
# join whose source swapped before saving carries either recorded order.
_MARLE_STAYS: Final[Layout] = Layout(
    frozenset((0x00, 0x02, 0x03)),
    frozenset((bytes.fromhex("82 01 80 80 80 80"), bytes.fromhex("01 82 80 80 80 80"))),
)
_LUCCA_STAYS: Final[Layout] = Layout(
    frozenset((0x00, 0x01, 0x03)), frozenset((bytes.fromhex("02 81 80 80 80 80"),))
)
# The recorded join layouts per platform and 0x150&03 choice. Gate step 0
# (data/story_stage2b_native_rosters.json) found same-choice layouts byte-identical on both
# platforms; a choice missing here rejects (J3 on the record, J8 on the join's target).
JOIN_LAYOUTS: Final[dict[StoryFormat, dict[int, Layout]]] = {
    "snes-raw": {0x01: _MARLE_STAYS, 0x02: _LUCCA_STAYS},
    "ds-raw": {0x01: _MARLE_STAYS, 0x02: _LUCCA_STAYS},
}


def _choice(record: StoryRecord) -> int:
    return record.events[_CHOICE_EVENT] & _CHOICE_MASK


def party_failures(label: str, record: StoryRecord) -> list[str]:
    """J1-J3 on one 2b-window record: the joined mask is F8 exactly at counter 0x3C (E8
    before); the Proto Dome choice is Marle or Lucca exactly at 0x3C; the roster is a
    recorded layout, the pre-join one below 0x3C."""

    counter, choice = record.events[_COUNTER], _choice(record)
    joined = counter == JOIN_COUNTER
    reasons: list[str] = []
    if record.joined != _JOINED[joined]:
        reasons.append(
            f"joined mask and story counter disagree: {label} joined mask "
            f"0x{record.joined:02X} at counter 0x{counter:02X}"
        )
    if (choice in _STAYS_BEHIND) != joined or choice == _CHOICE_MASK:
        reasons.append(
            f"party choice and story counter disagree: {label} 0x150&03 is 0x{choice:02X} at "
            f"counter 0x{counter:02X}"
        )
    layout = JOIN_LAYOUTS[record.format_id].get(choice) if joined else _PRE_JOIN
    roster = record.roster
    if (
        layout is None
        or sorted(roster[:3]) != sorted(layout.active)
        or bytes(roster[3:]) not in layout.reserves
    ):
        state = _CHOICES[choice] if joined else "before the join"
        reasons.append(
            f"roster is not a recorded layout for {_PLATFORMS[record.format_id]} {state}: "
            f"{label} {roster.hex(' ').upper()}"
        )
    return reasons


def is_join_hop(ancestor: StoryRecord, source: StoryRecord, window: Window | None) -> bool:
    """A 2b return whose ancestor stands at 0x37 and whose source at 0x3C: Robo joined on
    the source platform since the ancestor."""

    return (
        window is WINDOW_2B
        and ancestor.events[_COUNTER] == BIKE_KEY_COUNTER
        and source.events[_COUNTER] == JOIN_COUNTER
    )


def _join_target_failures(
    plan: ConversionPlan, source: StoryRecord, template: StoryRecord
) -> list[str]:
    """J7: the ordinary party plan preserved the target for membership only. J8: the target
    platform has a recorded layout for the source's choice."""

    reasons = [
        f"party plan preserved the target: {feature.reason}"
        for feature in plan.preserved_target_features
        if feature.field == _PARTY_FIELD and feature.reason != MEMBERSHIP_REASON
    ]
    choice = _choice(source)
    if choice in _STAYS_BEHIND and choice not in JOIN_LAYOUTS[template.format_id]:
        reasons.append(
            f"no recorded {_PLATFORMS[template.format_id]} roster {_CHOICES[choice]}; "
            "the join cannot be written yet"
        )
    return reasons


def join_failures(
    plan: ConversionPlan,
    hop: tuple[StoryRecord, StoryRecord, StoryRecord],
    window: Window | None,
) -> list[str]:
    """The 2b party checks of a return: W12 (a join hop starts at 0x37), J5 (the template's
    party is the ancestor's), J6 (no reserve or joined change at 0x3C without a join; below
    0x3C, J1 and J3 already pin both), J7 and J8 on a join hop, and J1-J3 on the planned
    output. Other windows have none."""

    if window is not WINDOW_2B:
        return []
    ancestor, source, template = hop
    before, after = ancestor.events[_COUNTER], source.events[_COUNTER]
    reasons: list[str] = []
    if after == JOIN_COUNTER and before < BIKE_KEY_COUNTER:
        reasons.append(_unsupported(WINDOW_2B, BIKE_KEY_AND_JOIN_BAN))
    if (template.roster, template.joined) != (ancestor.roster, ancestor.joined):
        reasons.append("template party differs from the ancestor")
    if before == after == JOIN_COUNTER and (
        (ancestor.roster[3:], ancestor.joined) != (source.roster[3:], source.joined)
    ):
        reasons.append(_unsupported(WINDOW_2B, SWAP_BAN))
    join = is_join_hop(ancestor, source, window)
    if join:
        reasons.extend(_join_target_failures(plan, source, template))
    party = source if join else template
    output = replace(
        template,
        events=_merged_events(ancestor, source, template),
        roster=party.roster,
        joined=party.joined,
    )
    reasons.extend(party_failures("planned output", output))
    return reasons


def accepted_join(
    plan: ConversionPlan,
    hop: tuple[StoryRecord, StoryRecord, StoryRecord],
    window: Window | None,
) -> bool:
    """Whether the return is a join hop that W12 and J1-J8 accept. Returns compute this once;
    the loss strip and the join writes use it."""

    ancestor, source, template = hop
    labelled = (("ancestor", ancestor), ("source", source), ("template", template))
    return (
        is_join_hop(ancestor, source, window)
        and not join_failures(plan, hop, window)
        and not any(party_failures(label, record) for label, record in labelled)
    )


def _active_names(record: StoryRecord) -> list[str]:
    """The names of the active roster IDs, in order; J3 admits only named IDs there."""

    return [PARTY_ID_TO_NAME[member] for member in record.roster[:3]]


def without_join_loss(
    plan: ConversionPlan, source: StoryRecord, template: StoryRecord, join: bool
) -> ConversionPlan:
    """Drop the single party-membership loss an accepted join replaces.

    Only a loss equal in every property to the one ``guard_party_reordering`` reports for
    the source's and template's active members is removed, and only when the source's
    members are the template's with Robo in for the member who stayed behind. Every other
    loss stays, so the player guard still rejects it. Returns only (delta mode) call this,
    with ``accepted_join``.
    """

    if not join:
        return plan
    source_names, template_names = _active_names(source), _active_names(template)
    stays = _STAYS_BEHIND[_choice(source)]
    if set(source_names) != (set(template_names) - {stays}) | {_ROBO}:
        return plan
    losses = list(plan.losses)
    with suppress(ValueError):
        losses.remove(
            PlanLoss(
                field=_PARTY_FIELD,
                class_="lossy",
                reason=MEMBERSHIP_REASON,
                source_value=source_names,
                written_value=template_names,
                severity=None,
            )
        )
    return replace(plan, losses=tuple(losses))


def join_plan(
    plan: ConversionPlan,
    source: StoryRecord,
    template: StoryRecord,
    template_slot: bytes,
    target: ChronoTriggerIr,
) -> ConversionPlan:
    """Add Robo's join to the crossing plan of an accepted join hop: strip the membership
    loss, write the source's roster (a recorded layout on both platforms, J3 and J8) and
    joined mask and, on DS output, Robo's name-entry and Extras bits; then re-derive the DS
    tech registry from the written joined mask.

    Call only after ``accepted_join`` and every other check passed.
    """

    fields = {write.field for write in plan.writes}
    if any(write.planner == "party" for write in plan.writes):
        raise ValueError("Robo's join needs a party plan that wrote nothing")
    # R1: each newly active member's record travels with the guarded character writes.
    if not all(
        {f"canonical.characters.{name}.{field}" for field in CHARACTER_FIELDS} <= fields
        for name in set(_active_names(source)) - set(_active_names(template))
    ):
        raise ValueError("Robo's join needs complete character writes for every new member")
    target_format = template.format_id
    writes = [
        _write(
            f"canonical.party.roster[{index}]", ROSTER_OFFSET[target_format] + index, "u8", value
        )
        for index, value in enumerate(source.roster)
    ]
    writes.append(
        _write("canonical.party.joined_mask", JOINED_OFFSET[target_format], "u8", source.joined)
    )
    if target_format == "ds-raw":
        writes.extend(
            _write(field, offset, "u8", template_slot[offset] | _ROBO_BIT)
            for field, offset in _DS_JOIN_BYTES
        )
    stripped = without_join_loss(plan, source, template, join=True)
    joined = replace(
        stripped,
        writes=(*plan.writes, *writes),
        issues=tuple(issue for issue in plan.issues if issue.field != _PARTY_FIELD),
        preserved_target_features=(
            *(f for f in plan.preserved_target_features if f.field != _PARTY_FIELD),
            PreservedTargetFeature(
                field="canonical.party.other_state",
                class_="preserve_target",
                reason="Party state is preserved except Robo's join (roster, joined mask and, "
                "on DS, Robo's name-entry and Extras bits), carried by the story crossing",
            ),
        ),
    )
    return apply_tech_registry(joined, target=target)
