"""Opt-in story crossing, stage 3b: boundary crossings inside the crossing window.

Implements one window, labelled 3b (docs/research/story-stage3b-plan.md). It merges the
2300 A.D. window (2a, the Bike Key boundary, docs/research/story-stage2-plan.md, extended by
2b, Robo's join, docs/research/story-stage2b-plan.md) with the window from the End of Time to
Zombor (2e, docs/research/story-stage2e-plan.md: the End of Time save point of 3a, Spekkio's
grant, docs/research/story-stage3-plan.md, and the Medina-to-Zombor world saves of 2c and 2d,
docs/research/story-stage2c-plan.md and docs/research/story-stage2d-plan.md), for profiles
that own ``story_crossing`` on top of ``story_history``. Every save of a hop must resolve, by
its story counter and primary map, to a pair of the window (W2). A save on the window's save
point takes the save-point test, any other window save the world-save test (G3'). A return
also moves the counter and the story bits of its band (through the story-history event
writes; D3' per band) and, on a hop that ends in 2300 A.D., the Bike Key gain. The location is
decided by the kinds of the source and template: when both stand on the save point the
template keeps its location and every field byte; otherwise the three location tuples, plus
the DS world copies, come from the source. From the save point to the world map (field ->
world) the save-point latch 0x1CF is cleared and the DS world mode bytes written (L2 checks
them); from the 2300 A.D. world at 0x3C to the End of Time save point at 0x4C (world ->
field, the arrive hop) the latch is set, and on DS the save point's recorded world copies, its
mode bytes and 0x2138 bit 0 are written (L2' checks them). A return across Spekkio's grant
moves the tech unit with it (``spekkio_unit``). The roster and joined mask must equal the
ancestor's, except on a join hop (ancestor at 0x37, source at 0x3C), which writes the source's
recorded roster layout, the joined mask and, on DS, Robo's name-entry and Extras bits, and on
the arrive hop, which writes the source's recorded End of Time roster. The Tata tail
(docs/research/story-tata-counter-plan.md) admits only a sidecar-backed 5A -> 5D world
return with no other non-excluded event delta and zero optional-history bytes 007/074;
its converted gameplay acceptance is pending. Earlier window gates are recorded separately.
The story-history planner rejects the whole conversion on any failure listed here.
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
    DsWorldState,
    Location,
    SavePoint,
    StoryFormat,
    StoryRecord,
    extract_story_record,
    record_from_regions,
    save_point_problems,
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


class Masks(NamedTuple):
    """D3' per band (stage 3b plan, section 2): the story-class event bits a hop may change.
    A hop whose source stands at or below ``low_last`` takes ``low`` (the 2300 A.D. band), one
    whose ancestor stands at or above ``high_first`` takes ``high`` (the End of Time to Zombor
    band), and a hop across the gap between them takes their union with ``gap``; the
    location-kind bans then leave only the arrive hop."""

    low_last: int
    low: Mapping[int, int]
    high_first: int
    high: Mapping[int, int]
    gap: Mapping[int, int]

    def of_hop(self, before: int, after: int) -> dict[int, int]:
        """The masks of a hop from counter ``before`` to counter ``after``."""

        if after <= self.low_last:
            return dict(self.low)
        if before >= self.high_first:
            return dict(self.high)
        masks: dict[int, int] = {}
        for part in (self.low, self.high, self.gap):
            for index, mask in part.items():
                masks[index] = masks.get(index, 0) | mask
        return masks


class Window(NamedTuple):
    """The story-crossing window.

    ``pairs`` maps each window counter to the map its saves stand on (W2): a world map, or the
    map of ``field``, the save point a save at that counter stands on (G3'). One counter has
    one map, so a record's kind follows from its map. ``story_masks`` are the story-class
    event bits a hop may change, per band (D3'); admitted pickup and history entries are
    global. ``arrive_chests`` are chest bits the table only nominates that the window admits
    on the arrive hop alone (change S3).
    ``ds_bytes`` are, per counter, the DS-only bytes every window save at that counter holds
    (W3; a save-point save is exempt at 0x2129, which its save-point test judges). A source
    at a counter in ``key_gain`` may add one Bike Key (W6). ``pinned`` lists, per counter, the
    story bits W11 fixes, and ``magic`` the magic-access bits W13 (W14 at the End of Time)
    fixes. ``carried`` names the window's story bits for the warning and the plan note.
    """

    stage: Literal["3b"]
    pairs: Mapping[int, int]
    story_masks: Masks
    ds_bytes: Mapping[int, Mapping[int, int]]
    key_gain: range
    pinned: Mapping[int, tuple[Pin, ...]]
    carried: str
    magic: Mapping[int, tuple[Pin, ...]]
    field: SavePoint
    arrive_chests: Mapping[int, int]


# DS 0x2138: bit 0 is set at every End of Time entry (a DS-only opcode of the gate script).
_DS_SCRIPT: Final[int] = 0x2138


def _ds_bytes(script_0x2138: int) -> dict[int, int]:
    """DS-only bytes of a window save: the script block 0x2129..0x2178 (0x2138 per counter,
    0x2166 = 07, otherwise 0) and the engine bytes 0x43A/0x43B."""

    return {
        **dict.fromkeys((0x43A, 0x43B, *range(0x2129, 0x2179)), 0),
        _DS_SCRIPT: script_0x2138,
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
# Entering the Factory sets 0x058&04 at its entrance map; W11 names this ban for any Factory
# bit on a 2300 A.D. world save (stage 3b plan, section 2).
FACTORY_BAN: Final[str] = (
    "entering the Factory (0x058). Convert a world save made before entering it, or use a "
    "default profile"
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
# hold 2/0 there; 0x2129 is 80 natively or 00 (W3 exempts it on save-point saves). Every
# native DS save on it holds the world copies of the R-Series drop (54,24), the last world
# tile before Proto Dome and the gate (stage 3b plan, section 1).
END_OF_TIME: Final[SavePoint] = SavePoint(
    "the End of Time save point", 0x1D0, 24, 22, ((2,), (0,), (0x80, 0x00)), (54, 24)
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
JOIN_COUNTER: Final[int] = 0x3C
ZOMBOR_COUNTER: Final[int] = 0x5A
TATA_COUNTER: Final[int] = 0x5D
# Tata's scene advances only the counter. Gauntlet and chest 50 are separate units.
_TATA_CLEAR: Final[tuple[Pin, ...]] = (Pin(0x007, 0xFF, (0,)), Pin(0x074, 0xFF, (0,)))
# The End of Time arrival (DS 0x2138 bit 0 from here on) and Spekkio's first talk, the counter
# of the End of Time save point before the grant (stage 3b plan, section 1).
END_OF_TIME_ARRIVAL: Final[int] = 0x48
ARRIVE_COUNTER: Final[int] = 0x4C
# The 2300 A.D. band (2a and 2b): Arris Dome 0x0A4/0x0EC, Proto Dome 0x148 and choice and
# battles 0x150, Lab 32 race 0x154.
_MASKS_2300: Final[dict[int, int]] = {
    _COUNTER: 0xFF,
    0x0A4: 0x61,
    0x0EC: 0x61,
    0x148: 0x0F,
    0x150: 0x0F,
    0x154: 0x0F,
}
# The End of Time to Zombor band (2e): the End of Time save point at 0x4C and 0x4D (3a,
# Spekkio's grant: the counter and 0x0E1&02 travel by the event delta; magic access 0x1E0&7F
# is a story mask so that D3' and D5 judge it, but only the tech plan writes it), the Medina
# arrival (0x199&80, 0x19C&20, 0x1A2&01) and 2c, Heckran to Zombor, extended down to Medina at
# 0x4E (2d: Melchior's hut 0x19A&40, the cave entered 0x1A3&02, the observed cave ambushes
# 0x1AE&B7 and the vortex taken 0x1F0&01).
_MASKS_LATE: Final[dict[int, int]] = {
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
}
# The gap from Robo's join to the End of Time save point (stage 3b plan, section 1): the
# Factory entered and Robo's console 0x058&05, the B1 hatch 0x05C&20, Gaspar's first talk
# 0x0A8&40, and the B3 password and the Power Core 0x1D0&03.
_FACTORY: Final[dict[int, int]] = {0x058: 0x05, 0x05C: 0x20, 0x0A8: 0x40, 0x1D0: 0x03}
# Change S3 (stage 3b plan, section 3): the Factory chests a native save holds, 121-123 and 125
# (0x010&2E), 128-131 (0x011&0F) and 147-148 (0x013&18). They stay nominated in the table, so
# stage 1a and the other hops refuse them; only the arrive hop, whose leg crossed the Factory,
# carries them. 124, 126 and 127 (0x010&D0) are set by no save and stay refused.
_ARRIVE_CHESTS: Final[dict[int, int]] = {0x010: 0x2E, 0x011: 0x0F, 0x013: 0x18}
# W11 per band. In 2300 A.D. the Factory and End of Time bits are clear (a Factory bit is the
# Factory ban) and so is every story bit of the later band; magic access has its own pins.
# From the End of Time on, the Factory bits are set and Proto Dome and the race are final.
# The Factory map-init toggles 0x058&18 and the Crane Room toggles 0x05C&0F are clear on every
# save. Every local slot of each band holds these values.
_SCENE_CLEAR: Final[tuple[Pin, ...]] = (Pin(0x058, 0x18, (0x00,)), Pin(0x05C, 0x0F, (0x00,)))
_IN_2300: Final[tuple[Pin, ...]] = (
    Pin(0x058, 0x05, (0x00,), FACTORY_BAN),
    *(Pin(index, mask, (0x00,)) for index, mask in _FACTORY.items() if index != 0x058),
    *(
        Pin(index, mask, (0x00,))
        for index, mask in _MASKS_LATE.items()
        if index not in (_COUNTER, 0x0E1, _MAGIC_ACCESS)
    ),
    *_SCENE_CLEAR,
)
_PAST_FACTORY: Final[tuple[Pin, ...]] = (
    *(Pin(index, mask, (mask,)) for index, mask in _FACTORY.items() if index != 0x0A8),
    Pin(0x148, 0x0F, (0x0F,)),
    Pin(0x154, 0x0F, (0x09,)),
    *_SCENE_CLEAR,
)
_PAST_GASPAR: Final[tuple[Pin, ...]] = (Pin(0x0A8, 0x40, (0x40,)), Pin(0x150, 0x0F, (0x0C,)))
_GRANTED: Final[tuple[Pin, ...]] = (Pin(_MAGIC_ACCESS, 0x41, (0x41,)), Pin(0x0E1, 0x02, (0x02,)))
_NO_MAGIC: Final[tuple[Pin, ...]] = (Pin(_MAGIC_ACCESS, 0x7F, (0x00,)), Pin(0x0E1, 0x02, (0x00,)))
# The 3b window (stage 3b plan, section 2): the 2300 A.D. world pairs, the End of Time save
# point at 0x4C and 0x4D, and the 1000 A.D. and 600 A.D. world pairs from Medina to Zombor.
# Story entries of the later band are entries of this window only, so stage 1a never carries
# them. Magic access is pinned per counter: none before the grant (at every counter, pair or
# not), Crono's grant from 0x4D on (W13/W14). The Bike Key gain is admitted only on hops that
# end in 2300 A.D.
_PAIRS: Final[dict[int, int]] = {
    **dict.fromkeys((0x33, 0x34, BIKE_KEY_COUNTER, JOIN_COUNTER), 0x1F2),
    **dict.fromkeys((ARRIVE_COUNTER, SPEKKIO_COUNTER), END_OF_TIME.map_id),
    MEDINA_COUNTER: 0x1F0,
    0x51: 0x1F0,
    0x57: 0x1F1,
    0x5A: 0x1F1,
    TATA_COUNTER: 0x1F1,
}
WINDOW_3B: Final[Window] = Window(
    stage="3b",
    pairs=_PAIRS,
    story_masks=Masks(JOIN_COUNTER, _MASKS_2300, ARRIVE_COUNTER, _MASKS_LATE, _FACTORY),
    ds_bytes={
        counter: _ds_bytes(0x06 if counter < END_OF_TIME_ARRIVAL else 0x07) for counter in _PAIRS
    },
    key_gain=range(JOIN_COUNTER + 1),
    pinned={
        **dict.fromkeys((0x33, 0x34), (*_BEFORE_BIKE_KEY, *_IN_2300)),
        BIKE_KEY_COUNTER: (*_AFTER_BIKE_KEY, *_IN_2300),
        JOIN_COUNTER: (
            Pin(0x148, 0x0F, (0x0F,)),
            Pin(0x154, 0x0F, (0x09,), RACE_BAN),
            *_IN_2300,
        ),
        **dict.fromkeys((ARRIVE_COUNTER, SPEKKIO_COUNTER), (*_AT_END_OF_TIME, *_PAST_FACTORY)),
        MEDINA_COUNTER: (
            *_zenan(0x00, 0x00, 0x00),
            *_MEDINA,
            Pin(0x1F0, 0x01, (0x00,)),
            *_PAST_GASPAR,
            *_PAST_FACTORY,
        ),
        0x51: (*_zenan(0x00, 0x00, 0x00), *_AFTER_HECKRAN, *_PAST_GASPAR, *_PAST_FACTORY),
        0x57: (*_zenan(0x01, 0x1E, 0x01), *_AFTER_HECKRAN, *_PAST_GASPAR, *_PAST_FACTORY),
        0x5A: (*_zenan(0x01, 0x1E, 0x07), *_AFTER_HECKRAN, *_PAST_GASPAR, *_PAST_FACTORY),
        TATA_COUNTER: (
            *_zenan(0x01, 0x1E, 0x07),
            *_AFTER_HECKRAN,
            *_PAST_GASPAR,
            *_PAST_FACTORY,
            *_TATA_CLEAR,
        ),
    },
    carried="Arris Dome, Proto Dome, Lab 32 race, the Factory, the End of Time arrival, "
    "Spekkio's flag 0x0E1&02, the Medina arrival, Melchior's hut, Heckran Cave, Truce Canyon "
    "pillar, Jerky chain, Zenan Bridge",
    magic={
        **dict.fromkeys(range(SPEKKIO_COUNTER), _NO_MAGIC),
        **dict.fromkeys(range(SPEKKIO_COUNTER, 0x100), _GRANTED),
    },
    field=END_OF_TIME,
    arrive_chests=_ARRIVE_CHESTS,
)
WINDOWS: Final[tuple[Window, ...]] = (WINDOW_3B,)

# The route bans (stage 2d plan, section 4; stage 2c plan, section 2; stage 2b plan, section
# 4; stage 3b plan, section 3): reachable states the window rejects, each named with its
# fallback. The Gold Helm, race and Factory bans are W11 failures; the inn rest, chest 31 and
# the Factory detour are D5 failures on nominated entries. Any other nominated change gets the
# generic text.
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
# The Factory detour (stage 3b plan, section 3): the Crane Room console 0x058&20 (nominated)
# and a crane code 0x058&40 (unlisted), both seen on one DS route only.
FACTORY_DETOUR_BAN: Final[str] = (
    "the Factory Crane Room console or a crane code (0x058&60). Use a default profile, which "
    "keeps the target's story"
)
# Nominated entries whose change is a named route ban, by (event, mask).
_NOMINATED_BANS: Final[dict[tuple[int, int], str]] = {
    (0x004, 0x80): CHEST_31_BAN,
    (0x058, 0x20): FACTORY_DETOUR_BAN,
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
# The bans AK across the gap from Robo's join to the End of Time (stage 3b plan, section 3):
# only the arrive hop from a 2300 A.D. world save at 0x3C to the End of Time save point at
# 0x4C crosses it, and no save between them is a window pair.
JOIN_AND_ARRIVAL_BAN: Final[str] = (
    "Robo's join and the End of Time in one conversion. Convert a 2300 A.D. world save made "
    "after the join (counter 0x3C) first, or use a default profile"
)
ARRIVAL_AND_GRANT_BAN: Final[str] = (
    "reaching the End of Time and Spekkio's grant in one conversion. Convert a save made at "
    "the End of Time save point before the grant (counter 0x4C) first, or use a default profile"
)
WORLD_CROSSING_BAN: Final[str] = (
    "crossing the End of Time on the world map in one conversion. Convert a save made at the "
    "End of Time save point first, or use a default profile"
)
EARLY_END_OF_TIME_BAN: Final[str] = (
    "a save at the End of Time before Spekkio's first talk (counter 0x48 to 0x4B). Talk to "
    "Spekkio, save at the save point, then convert, or use a default profile"
)
FACTORY_SAVE_BAN: Final[str] = (
    "a save inside the Factory (the B1 save point). Convert a save made at the End of Time "
    "save point, or use a default profile"
)
# The Factory maps, from its entrance to the Power Core (0x0E4..0x0EB).
_FACTORY_MAPS: Final[range] = range(0x0E4, 0x0EC)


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
    (0x058, 0x40): FACTORY_DETOUR_BAN,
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


def crossing_story_note(window: Window, *, tata: bool = False) -> str:
    """The preserved-story note of an accepted return in ``window``."""

    if tata:
        return "Story is preserved except Tata's counter 0x000 carried from the story sidecar"
    return (
        f"Story is preserved except the admitted story counter, {window.carried} and chest "
        "bits and Truce Inn flags carried from the story sidecar"
    )


def stage_warning(event_bytes: int, window: Window, *, tata: bool = False) -> str:
    """The warning a successful return carries; it names the window and its route bans."""

    if tata:
        return (
            f"Experimental story crossing, stage {window.stage}, Tata counter tail "
            "(gameplay acceptance pending): only counter 0x000 advances from 0x5A to 0x5D "
            "onto the original 0x5A world save. The source's three location tuples and DS "
            "world copies travel with ordinary player state. Gauntlet and chest history "
            "are not carried; events 0x007 and 0x074 must remain zero. Other story and "
            "opaque bytes keep the template's values. Unchanged 0x5D saves, skipped "
            "boundaries and later progression are not supported."
        )
    return (
        f"Experimental story crossing, stage {window.stage} (gameplay acceptance pending): "
        f"{event_bytes} event byte(s) take admitted counter, {window.carried}, chest or Truce "
        "Inn changes made on the other platform. In 2300 A.D. the Bike Key gain comes from the "
        "source, and a return across Robo's join (counter 0x37 to 0x3C) also takes the roster "
        "and joined mask (on DS also Robo's name-entry and Extras bits). A return from a 2300 "
        "A.D. world save at 0x3C to the End of Time save point at 0x4C takes the source's "
        "location and End of Time roster, sets the save-point latch 0x1CF and, on DS, writes "
        "the save point's world copies, the mode bytes 0x204A, 0x2050 and 0x2129 and 0x2138 "
        "bit 0. Spekkio's grant moves with the tech unit (magic access 0x1E0, tech counts, "
        "masks and TP). A source on the world map gives the world-map location, which may "
        "change the era; one that left the End of Time save point also clears the save-point "
        "latch and, on DS, sets the world mode bytes. When the source and the template stand "
        "on the End of Time save point the template keeps its location and every field byte. "
        "The DS locals, world song 0x2082, area registry, minimap and music history 0x20B6 "
        "keep the template's values, as do, outside those returns, the roster, joined mask, "
        "keys, inn, fair and other events. Not supported in the 3b window: a save inside the "
        "Factory or at the End of Time before Spekkio's first talk, Robo's join and the End of "
        "Time in one conversion, reaching the End of Time and Spekkio's grant in one "
        "conversion, crossing the End of Time on the world map, the Factory Crane Room "
        "console or a crane code, entering the Factory on a 2300 A.D. world save, a Proto "
        "Dome swap between two 0x3C saves, meeting Johnny without racing or winning the race, "
        "the Bike Key and Robo's join in one conversion, Spekkio's grant and leaving the End "
        "of Time in one conversion, leaving the End of Time and reaching 600 A.D. in one "
        "conversion, an End of Time save after Medina, Spekkio's grant or talk with Robo in "
        "the party, a won Spekkio fight, reaching 1000 A.D. through the Bangor Dome gate, "
        "entering Medina without the End of Time pillar, declining the vortex after Heckran, a "
        "Heckran Cave ambush never observed natively, the Proto Dome Power Tab, leaving the "
        "Zenan Bridge captain without taking the Gold Helm, an inn rest, or opening Guardia "
        "Kitchen chest 31; convert a save made before them, or use a default profile."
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
    if window is None or record.locations[0].map_id != window.field.map_id:
        return None
    return window.field


def leaves_save_point(ancestor: StoryRecord, source: StoryRecord) -> bool:
    """The field -> world shape: the ancestor stands on its window's save point and the source
    on a world pair of the same window."""

    window = window_of(ancestor)
    return (
        save_point_of(ancestor) is not None
        and window_of(source) is window
        and save_point_of(source) is None
    )


def arrives_at_save_point(ancestor: StoryRecord, source: StoryRecord) -> bool:
    """The world -> field shape: the ancestor stands on a world pair of its window and the
    source on the same window's save point."""

    window = window_of(ancestor)
    return (
        window is not None
        and save_point_of(ancestor) is None
        and window_of(source) is window
        and save_point_of(source) is not None
    )


def location_owned_events(ancestor: StoryRecord, source: StoryRecord) -> frozenset[int]:
    """The events the location writer owns on a hop: the save-point latch 0x1CF when it changes
    exactly 80 -> 00 on the field -> world shape or exactly 00 -> 80 on the world -> field
    shape. The delta (D3', D4, D5, D7 and its writes) skips them; any other 0x1CF change stays
    a scene-byte change."""

    change = (ancestor.events[_SAVE_LATCH], source.events[_SAVE_LATCH])
    if (leaves_save_point(ancestor, source) and change == (_LATCH_SET, 0x00)) or (
        arrives_at_save_point(ancestor, source) and change == (0x00, _LATCH_SET)
    ):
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
    """The window the in-window records of a hop resolve to; None when no record resolves.
    W2 rejects every record outside it, so one in-window record is enough to name it."""

    return next((window for record in records if (window := window_of(record)) is not None), None)


def _window_failures(labelled: Sequence[tuple[str, StoryRecord]]) -> list[str]:
    """W2: each record resolves to the window (one window since stage 3b, so no hop can mix
    windows any more)."""

    reasons: list[str] = []
    for label, record in labelled:
        if window_of(record) is None:
            counter, map_id = record.events[_COUNTER], record.locations[0].map_id
            reasons.append(
                f"outside the story-crossing windows: {label} counter 0x{counter:02X} "
                f"on map 0x{map_id:03X}"
            )
    return reasons


def _ds_window_failures(label: str, record: StoryRecord, slot: bytes, window: Window) -> list[str]:
    """W3: the DS-only bytes hold the window's value at the record's counter. On a save-point
    record the save-point test judges the DS mode bytes (0x2129 among them) instead."""

    point = save_point_of(record)
    exempt = {offset for offset, _ in DS_MODE_BYTES} if point is not None else set[int]()
    differing = [
        offset
        for offset, value in window.ds_bytes[record.events[_COUNTER]].items()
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


def is_tata_hop(ancestor: StoryRecord, source: StoryRecord) -> bool:
    """The exact counter transition; role, world and event guards still qualify the hop."""

    return (ancestor.events[_COUNTER], source.events[_COUNTER]) == (
        ZOMBOR_COUNTER,
        TATA_COUNTER,
    )


def _tata_failures(labelled: Sequence[tuple[str, StoryRecord, bytes | None]]) -> list[str]:
    """Restrict every use of 5D to the recorded sidecar-backed counter-only world return."""

    counters = {label: record.events[_COUNTER] for label, record, _ in labelled}
    if TATA_COUNTER not in counters.values():
        return []
    expected = {
        "ancestor": ZOMBOR_COUNTER,
        "source": TATA_COUNTER,
        "template": ZOMBOR_COUNTER,
    }
    reasons: list[str] = []
    if counters != expected:
        reasons.append(
            "Tata counter tail requires ancestor 0x5A, source 0x5D and template 0x5A; "
            "supply the matching story sidecar and original world save. Unchanged 0x5D "
            "saves and combined progression are not supported"
        )
    for label, record, _ in labelled:
        problems = world_save_problems(record)
        if record.locations[0].map_id != 0x1F1 or problems:
            reasons.append(
                f"Tata counter tail requires {label} on the 600 A.D. world map 0x1F1"
                + (": " + "; ".join(problems) if problems else "")
            )
        for pin in _TATA_CLEAR:
            reasons.extend(
                _pin_failures(label, record.events, pin, WINDOW_3B, "Tata optional history")
            )
    return reasons


def hop_failures(labelled: Sequence[tuple[str, StoryRecord, bytes | None]]) -> list[str]:
    """W2 on every record of the hop; W3 (DS records with a slot), W11, W13 and, at counters
    up to Robo's join (0x3C), J1-J3 on each in-window record; W10. Anchors pass the source
    and template, returns also the ancestor, whose slot the sidecar does not carry."""

    reasons = [
        *_window_failures([(label, record) for label, record, _ in labelled]),
        *_tata_failures(labelled),
    ]
    for label, record, slot in labelled:
        window = window_of(record)
        if window is None:
            continue
        if slot is not None and record.format_id == "ds-raw":
            reasons.extend(_ds_window_failures(label, record, slot, window))
        reasons.extend(_pinned_failures(label, record.events, window))
        if record.events[_COUNTER] <= JOIN_COUNTER:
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


def arrive_chests(
    window: Window | None, ancestor: StoryRecord, source: StoryRecord
) -> Mapping[int, int]:
    """The chest bits the window admits beyond the table on this hop: its ``arrive_chests``
    on the world -> field shape (the arrive hop; the AK bans judge its counters), none on any
    other hop."""

    if window is None or not arrives_at_save_point(ancestor, source):
        return {}
    return window.arrive_chests


def scope_failure(
    ancestor: StoryRecord, source: StoryRecord, table: AdmissionTable, window: Window
) -> str | None:
    """D3': roster and joined mask equal the ancestor's, except on a join hop, whose party
    the join guards judge, and the roster of the arrive hop, which J9 judges; every changed
    event bit lies in the story masks of the hop's band, in an admitted pickup or history
    entry, or on the arrive hop in a Factory chest (S3). Keys and locations are checked by W6
    and W2."""

    party = not is_join_hop(ancestor, source, window)
    roster = party and not arrives_at_save_point(ancestor, source)
    tata = TATA_COUNTER in (ancestor.events[_COUNTER], source.events[_COUNTER])
    masks = (
        {_COUNTER: 0xFF}
        if tata
        else window.story_masks.of_hop(ancestor.events[_COUNTER], source.events[_COUNTER])
    )
    chests = arrive_chests(window, ancestor, source)
    changed = [
        label
        for label, differs in (
            ("roster", roster and ancestor.roster != source.roster),
            ("joined mask", party and ancestor.joined != source.joined),
        )
        if differs
    ]
    events = [
        f"0x{index:03X}"
        for index in delta_events(ancestor, source)
        if (ancestor.events[index] ^ source.events[index])
        & ~(
            masks.get(index, 0)
            | chests.get(index, 0)
            | (0 if tata else _global_bits(table, index))
        )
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
    to (its ancestor, when the sidecar holds a readable one, source and template): "3b". A
    crossing hop that resolves to no window, which W2 rejects, also names "3b" (before the 3b
    merge, "2b" or "2e"). Other profiles report ``story_stage``."""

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
    return "3b" if window is None else window.stage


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
    """W6: template keys equal the ancestor's; a source at a counter of the window's key gain
    (a hop that ends in 2300 A.D.) adds at most one Bike Key, with room for it in the
    template; any other source, or a hop without one window, adds none."""

    if template.keys != ancestor.keys:
        return "key change not admitted: template keys differ from the ancestor's"
    if source.keys == ancestor.keys:
        return None
    if window is None or source.events[_COUNTER] not in window.key_gain:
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
    Returns only (delta mode) call this, with ``accepted_key_entry``; a hop without a key
    gain has no accepted entry, so nothing is stripped.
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
    location-kind bans LK and AK, and ``join_failures``. W2, W3, W10, W11 and J1-J3 on the
    records are ``hop_failures``; L2 and L2' on the crossed plan are ``leave_failures`` and
    ``arrive_failures``."""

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
    # L1': a source and template on the save point keep the template's location, so its map is
    # the output's; any other source gives its own.
    location = (template if keeps_location(source, template) else source).locations[0]
    output = _planned_output(plan, hop, window)
    reasons.extend(_output_failures(location, output, [*_key_ids(template), *gained], window))
    reasons.extend(_kind_failures(hop, window))
    reasons.extend(_gap_failures(hop, window))
    reasons.extend(join_failures(plan, hop, window))
    return reasons


def keeps_location(source: StoryRecord, template: StoryRecord) -> bool:
    """L1': the template keeps its location (and every field byte) when the source and the
    template stand on the save point; otherwise the location comes from the source."""

    return save_point_of(source) is not None and save_point_of(template) is not None


def _field_to_world(hop: tuple[StoryRecord, StoryRecord, StoryRecord]) -> bool:
    """A return from the save point to the world map: the ancestor and template stand on the
    save point, the source on a world pair of the same window."""

    ancestor, source, template = hop
    return leaves_save_point(ancestor, source) and save_point_of(template) is not None


def is_arrive(hop: tuple[StoryRecord, StoryRecord, StoryRecord]) -> bool:
    """A return from the world map to the save point: the ancestor and template stand on a
    world pair, the source on the save point of the same window (the arrive hop)."""

    ancestor, source, template = hop
    return arrives_at_save_point(ancestor, source) and save_point_of(template) is None


def _kind_failures(
    hop: tuple[StoryRecord, StoryRecord, StoryRecord], window: Window | None
) -> list[str]:
    """LK: on the field -> world shape the leave ban (an ancestor before Spekkio's grant) and
    the era ban (a source past Heckran); and a source on the save point's map from Medina's
    counter on."""

    if window is None:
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


def _gap_failures(
    hop: tuple[StoryRecord, StoryRecord, StoryRecord], window: Window | None
) -> list[str]:
    """AK, across the gap from Robo's join to the End of Time: an arrive hop must start at 0x3C
    and end at 0x4C; a world source may not reach the End of Time's counters from a world save
    before them; and a source inside the Factory, or at the End of Time before Spekkio's first
    talk, is banned by name (neither is a window pair, so W2 also rejects it)."""

    if window is None:
        return []
    ancestor, source, _ = hop
    before, after = ancestor.events[_COUNTER], source.events[_COUNTER]
    map_id = source.locations[0].map_id
    bans: list[str] = []
    if is_arrive(hop):
        if before != JOIN_COUNTER:
            bans.append(JOIN_AND_ARRIVAL_BAN)
        if after != ARRIVE_COUNTER:
            bans.append(ARRIVAL_AND_GRANT_BAN)
    world_source = window_of(source) is window and save_point_of(source) is None
    if save_point_of(ancestor) is None and world_source and before < END_OF_TIME_ARRIVAL <= after:
        bans.append(WORLD_CROSSING_BAN)
    if map_id == window.field.map_id and END_OF_TIME_ARRIVAL <= after < ARRIVE_COUNTER:
        bans.append(EARLY_END_OF_TIME_BAN)
    if map_id in _FACTORY_MAPS:
        bans.append(FACTORY_SAVE_BAN)
    return [_unsupported(window, ban) for ban in bans]


def _crossed_output(plan: ConversionPlan, template_slot: bytes) -> bytes:
    """The template slot with the plan's story and crossing writes applied. L2 and L2' read the
    writes, not the merged events, because the delta skips the latch whether or not the
    location writer writes it. Other planners' writes are left out: every byte L2 and L2'
    judge is either written here (the tuples, latch, roster, DS copies, modes and 0x2138), and
    both slot writers refuse a plan whose writes overlap, or an event byte only the story
    planners own (story history refuses the checkpoint, cat/candy, Silver Points and household
    groups)."""

    slot = bytearray(template_slot)
    for write in plan.writes:
        if write.planner not in STORY_PLANNERS:
            continue
        value = write.value_preview
        if not isinstance(value, int):
            raise ValueError(f"story write {write.field} has no integer value")
        slot[write.offset : write.offset + write.length] = value.to_bytes(write.length, "little")
    return bytes(slot)


def leave_failures(
    plan: ConversionPlan, hop: tuple[StoryRecord, StoryRecord, StoryRecord], template_slot: bytes
) -> list[str]:
    """L2, on the field -> world shape: the crossed output passes the world-save test (the map,
    the latch 0x1CF and, on DS, the world copies and mode bytes) and holds the source's three
    location tuples, the ones L1 judged."""

    if not _field_to_world(hop):
        return []
    output = extract_story_record(_crossed_output(plan, template_slot), hop[2].format_id)
    reasons: list[str] = []
    problems = world_save_problems(output)
    if problems:
        reasons.append("planned output fails the world-save test: " + "; ".join(problems))
    if output.locations != hop[1].locations:
        reasons.append("planned output location differs from the source's")
    return reasons


def tata_output_failures(
    plan: ConversionPlan, hop: tuple[StoryRecord, StoryRecord, StoryRecord], template_slot: bytes
) -> list[str]:
    """Check the actual counter-tail writes before a writer sees them, including world copies."""

    if not is_tata_hop(hop[0], hop[1]):
        return []
    output = extract_story_record(_crossed_output(plan, template_slot), hop[2].format_id)
    reasons = _output_failures(output.locations[0], output.events, _key_ids(output), WINDOW_3B)
    if output.events[_COUNTER] != TATA_COUNTER:
        reasons.append("planned Tata output counter is not 0x5D")
    problems = world_save_problems(output)
    if problems:
        reasons.append("planned Tata output fails the world-save test: " + "; ".join(problems))
    if output.locations != hop[1].locations:
        reasons.append("planned Tata output location differs from the source's")
    return reasons


def _copies(world: DsWorldState) -> tuple[int, int]:
    return world.entrance_x8, world.entrance_y8


def arrive_failures(
    plan: ConversionPlan, hop: tuple[StoryRecord, StoryRecord, StoryRecord], template_slot: bytes
) -> list[str]:
    """L2', on the arrive hop: the crossed output passes the save-point test (the tile, the
    latch 0x1CF and, on DS, the mode bytes) and holds the source's three location tuples and
    roster; on DS output also the save point's recorded world copies and the window's 0x2138.
    A DS source must itself hold those copies: any other value shows a walk-out to the world
    map between Proto Dome and the gate, after which the native copies differ."""

    if not is_arrive(hop):
        return []
    source, template = hop[1], hop[2]
    point = WINDOW_3B.field
    entry = (point.world_entry[0] * 8, point.world_entry[1] * 8)
    slot = _crossed_output(plan, template_slot)
    output = extract_story_record(slot, template.format_id)
    reasons: list[str] = []
    problems = save_point_problems(output, point)
    if problems:
        reasons.append("planned output fails the save-point test: " + "; ".join(problems))
    if output.locations != source.locations:
        reasons.append("planned output location differs from the source's")
    if output.roster != source.roster:
        reasons.append("planned output roster differs from the source's")
    if output.ds_world is not None:
        if _copies(output.ds_world) != entry:
            reasons.append(
                f"planned output DS world copies are not the End of Time's recorded entry {entry}"
            )
        script, written = WINDOW_3B.ds_bytes[ARRIVE_COUNTER][_DS_SCRIPT], slot[_DS_SCRIPT]
        if written != script:
            reasons.append(
                f"planned output DS 0x{_DS_SCRIPT:X} is 0x{written:02X}, not 0x{script:02X}"
            )
    if source.ds_world is not None and _copies(source.ds_world) != entry:
        reasons.append(
            f"source DS world copies are not the End of Time's recorded entry {entry}: the "
            "party left Proto Dome for the world map after 0x45 (a gate round trip before 0x4C)"
        )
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


def _location_writes(
    source: StoryRecord, template_format: StoryFormat, entry: tuple[int, int]
) -> list[PatchWrite]:
    """The three source tuples, plus on DS output the world copies of the world tile
    ``entry``."""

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
        world = "canonical.progress.ds_world"
        x, y = entry
        writes.extend(
            (
                _write(f"{world}.entrance_x8", DS_ENTRANCE_OFFSET, "u16le", x * 8),
                _write(f"{world}.entrance_y8", DS_ENTRANCE_OFFSET + 2, "u16le", y * 8),
            )
        )
    return writes


def _kind_writes(
    template_format: StoryFormat, latch: int, modes: Sequence[int]
) -> list[PatchWrite]:
    """The save-point latch 0x1CF and, on DS output, the mode bytes 0x204A/0x2050/0x2129 of
    the output's kind."""

    writes = [
        _write(
            f"canonical.progress.story_state.events[0x{_SAVE_LATCH:03X}]",
            EVENTS_OFFSET[template_format] + _SAVE_LATCH,
            "u8",
            latch,
        )
    ]
    if template_format == "ds-raw":
        writes.extend(
            _write(f"canonical.progress.ds_world.mode[0x{offset:X}]", offset, "u8", value)
            for (offset, _), value in zip(DS_MODE_BYTES, modes, strict=True)
        )
    return writes


def _leave_writes(template_format: StoryFormat) -> list[PatchWrite]:
    """The field -> world writes besides the location: the save-point latch 0x1CF cleared and,
    on DS output, the world mode bytes 0x204A/0x2050/0x2129 = 5/0/00, the first value a world
    save may hold (``DS_MODE_BYTES``)."""

    return _kind_writes(template_format, 0x00, [allowed[0] for _, allowed in DS_MODE_BYTES])


def _arrive_writes(
    point: SavePoint, template_format: StoryFormat, template_slot: bytes
) -> list[PatchWrite]:
    """The world -> field writes besides the location: the save-point latch 0x1CF set and, on
    DS output, the save point's native mode bytes (2/0/80) and 0x2138 bit 0, which every End
    of Time entry sets."""

    writes = _kind_writes(template_format, _LATCH_SET, [allowed[0] for allowed in point.ds_modes])
    if template_format == "ds-raw":
        writes.append(
            _write(
                f"canonical.progress.ds_script_block[0x{_DS_SCRIPT:X}]",
                _DS_SCRIPT,
                "u8",
                template_slot[_DS_SCRIPT] | 0x01,
            )
        )
    return writes


def _crossing_location_writes(
    source: StoryRecord, template: StoryRecord, template_slot: bytes
) -> list[PatchWrite]:
    """The location writes of an accepted return (L1'): none when the source and template
    stand on the save point; otherwise the source's tuples and DS world copies (of the primary
    tile, or on the arrive hop of the save point's recorded world entry), plus the leave writes
    when the template stands on the save point or the arrive writes when the source does."""

    if keeps_location(source, template):
        return []
    fmt = template.format_id
    point = save_point_of(source)
    if point is not None:
        return [
            *_location_writes(source, fmt, point.world_entry),
            *_arrive_writes(point, fmt, template_slot),
        ]
    primary = source.locations[0]
    writes = _location_writes(source, fmt, (primary.x, primary.y))
    if save_point_of(template) is not None:
        writes.extend(_leave_writes(fmt))
    return writes


def crossing_plan(
    plan: ConversionPlan,
    source: StoryRecord,
    template: StoryRecord,
    key_entry: int | None,
    template_slot: bytes,
) -> ConversionPlan:
    """Add the Bike Key, location and DS world-copy writes of an accepted return. Location
    ownership follows the kinds of the source and template (``_crossing_location_writes``);
    when the template keeps its location, its location notes stay.

    Call only after every check passed: on SNES the Bike Key pair replaces the
    source-inventory writes of its index, which the player guard requires to exist.
    """

    kept = keeps_location(source, template)
    writes = _crossing_location_writes(source, template, template_slot)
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


# Robo's join in 2300 A.D. (docs/research/story-stage2b-plan.md, sections 4 to 7) and the
# End of Time roster of the arrive hop (docs/research/story-stage3b-plan.md, section 3).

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

    def holds(self, roster: bytes) -> bool:
        """Whether ``roster`` is this layout."""

        return sorted(roster[:3]) == sorted(self.active) and bytes(roster[3:]) in self.reserves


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
# The recorded End of Time layouts per platform (J9): every native 0x4C save on both
# platforms holds Crono, Marle and Lucca active with the reserve 82 81 03, as chosen at
# Gaspar's Party screen. A Robo-active layout is admitted only once a native 0x4C save records
# it on both platforms (stage 3b plan, step 0 S0-3).
_CREW_AT_END_OF_TIME: Final[Layout] = Layout(
    frozenset((0x00, 0x01, 0x02)), frozenset((bytes.fromhex("82 81 03 80 80 80"),))
)
END_OF_TIME_LAYOUTS: Final[dict[StoryFormat, tuple[Layout, ...]]] = {
    "snes-raw": (_CREW_AT_END_OF_TIME,),
    "ds-raw": (_CREW_AT_END_OF_TIME,),
}


def _choice(record: StoryRecord) -> int:
    return record.events[_CHOICE_EVENT] & _CHOICE_MASK


def _joined_failure(label: str, record: StoryRecord, joined: bool) -> list[str]:
    """J1 (and J9's joined mask): the joined mask is F8 after Robo's join, E8 before."""

    if record.joined == _JOINED[joined]:
        return []
    return [
        f"joined mask and story counter disagree: {label} joined mask "
        f"0x{record.joined:02X} at counter 0x{record.events[_COUNTER]:02X}"
    ]


def party_failures(label: str, record: StoryRecord) -> list[str]:
    """J1-J3 on one 2300 A.D. record: the joined mask is F8 exactly at counter 0x3C (E8
    before); the Proto Dome choice is Marle or Lucca exactly at 0x3C; the roster is a
    recorded layout, the pre-join one below 0x3C."""

    counter, choice = record.events[_COUNTER], _choice(record)
    joined = counter == JOIN_COUNTER
    reasons = _joined_failure(label, record, joined)
    if (choice in _STAYS_BEHIND) != joined or choice == _CHOICE_MASK:
        reasons.append(
            f"party choice and story counter disagree: {label} 0x150&03 is 0x{choice:02X} at "
            f"counter 0x{counter:02X}"
        )
    layout = JOIN_LAYOUTS[record.format_id].get(choice) if joined else _PRE_JOIN
    roster = record.roster
    if layout is None or not layout.holds(roster):
        state = _CHOICES[choice] if joined else "before the join"
        reasons.append(
            f"roster is not a recorded layout for {_PLATFORMS[record.format_id]} {state}: "
            f"{label} {roster.hex(' ').upper()}"
        )
    return reasons


def end_of_time_party_failures(label: str, record: StoryRecord) -> list[str]:
    """J9 on one record of the arrive hop: the roster is a recorded End of Time layout of its
    platform, and the joined mask is F8."""

    reasons = _joined_failure(label, record, joined=True)
    if not any(layout.holds(record.roster) for layout in END_OF_TIME_LAYOUTS[record.format_id]):
        reasons.append(
            f"roster is not a recorded End of Time layout for "
            f"{_PLATFORMS[record.format_id]}: {label} {record.roster.hex(' ').upper()}"
        )
    return reasons


def is_join_hop(ancestor: StoryRecord, source: StoryRecord, window: Window | None) -> bool:
    """A return in the window whose ancestor stands at 0x37 and whose source at 0x3C: Robo
    joined on the source platform since the ancestor."""

    return (
        window is not None
        and ancestor.events[_COUNTER] == BIKE_KEY_COUNTER
        and source.events[_COUNTER] == JOIN_COUNTER
    )


def _preserved_party_failures(plan: ConversionPlan) -> list[str]:
    """J7 (J7' on the arrive hop): the ordinary party plan preserved the target for
    membership only."""

    return [
        f"party plan preserved the target: {feature.reason}"
        for feature in plan.preserved_target_features
        if feature.field == _PARTY_FIELD and feature.reason != MEMBERSHIP_REASON
    ]


def _join_target_failures(
    plan: ConversionPlan, source: StoryRecord, template: StoryRecord
) -> list[str]:
    """J7, and J8: the target platform has a recorded layout for the source's choice."""

    reasons = _preserved_party_failures(plan)
    choice = _choice(source)
    if choice in _STAYS_BEHIND and choice not in JOIN_LAYOUTS[template.format_id]:
        reasons.append(
            f"no recorded {_PLATFORMS[template.format_id]} roster {_CHOICES[choice]}; "
            "the join cannot be written yet"
        )
    return reasons


def _template_party_failure(ancestor: StoryRecord, template: StoryRecord) -> list[str]:
    """J5: the template's party (roster and joined mask) is the ancestor's."""

    if (template.roster, template.joined) == (ancestor.roster, ancestor.joined):
        return []
    return ["template party differs from the ancestor"]


def _join_failures(
    plan: ConversionPlan, hop: tuple[StoryRecord, StoryRecord, StoryRecord], window: Window
) -> list[str]:
    """The 2300 A.D. party checks of a return: W12 (a join hop starts at 0x37), J5, J6 (no
    reserve or joined change at 0x3C without a join; below 0x3C, J1 and J3 already pin
    both), J7 and J8 on a join hop, and J1-J3 on the planned output."""

    ancestor, source, template = hop
    before, after = ancestor.events[_COUNTER], source.events[_COUNTER]
    reasons: list[str] = []
    if after == JOIN_COUNTER and before < BIKE_KEY_COUNTER:
        reasons.append(_unsupported(window, BIKE_KEY_AND_JOIN_BAN))
    reasons.extend(_template_party_failure(ancestor, template))
    if before == after == JOIN_COUNTER and (
        (ancestor.roster[3:], ancestor.joined) != (source.roster[3:], source.joined)
    ):
        reasons.append(_unsupported(window, SWAP_BAN))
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


def _arrive_party_failures(
    plan: ConversionPlan, hop: tuple[StoryRecord, StoryRecord, StoryRecord]
) -> list[str]:
    """The party checks of the arrive hop: J5, J7', and J9 on the source and on the planned
    output, which takes the source's roster and keeps the template's joined mask."""

    ancestor, source, template = hop
    output = replace(
        template, events=_merged_events(ancestor, source, template), roster=source.roster
    )
    return [
        *_template_party_failure(ancestor, template),
        *_preserved_party_failures(plan),
        *end_of_time_party_failures("source", source),
        *end_of_time_party_failures("planned output", output),
    ]


def join_failures(
    plan: ConversionPlan,
    hop: tuple[StoryRecord, StoryRecord, StoryRecord],
    window: Window | None,
) -> list[str]:
    """The party checks of a return: on a hop that ends in 2300 A.D. those of Robo's join
    (``_join_failures``), on the arrive hop those of the End of Time roster; other hops, and
    hops without one window, have none."""

    if window is None:
        return []
    if hop[1].events[_COUNTER] <= JOIN_COUNTER:
        return _join_failures(plan, hop, window)
    if is_arrive(hop):
        return _arrive_party_failures(plan, hop)
    return []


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


def accepted_arrive(
    plan: ConversionPlan,
    hop: tuple[StoryRecord, StoryRecord, StoryRecord],
    window: Window | None,
) -> bool:
    """Whether the return is an arrive hop whose party J1-J3 (on the template), J5, J7' and
    J9 accept. Returns compute this once; the loss strip and the roster write use it."""

    return (
        window is not None
        and is_arrive(hop)
        and not join_failures(plan, hop, window)
        and not party_failures("template", hop[2])
    )


def _active_names(record: StoryRecord) -> list[str]:
    """The names of the active roster IDs, in order; J3 and J9 admit only named IDs there."""

    return [PARTY_ID_TO_NAME[member] for member in record.roster[:3]]


def _without_membership_loss(
    plan: ConversionPlan, source: StoryRecord, template: StoryRecord, expected: set[str]
) -> ConversionPlan:
    """Drop the one party-membership loss ``guard_party_reordering`` reports for the source's
    and template's active members, and only when the source's members are ``expected``."""

    source_names, template_names = _active_names(source), _active_names(template)
    if set(source_names) != expected:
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
    stays = _STAYS_BEHIND[_choice(source)]
    expected = (set(_active_names(template)) - {stays}) | {_ROBO}
    return _without_membership_loss(plan, source, template, expected)


def without_arrive_loss(
    plan: ConversionPlan, source: StoryRecord, template: StoryRecord, arrive: bool
) -> ConversionPlan:
    """Drop the single party-membership loss an accepted arrive hop replaces (check X).

    As ``without_join_loss``, but the source's members must be the template's with the member
    who stayed behind in Proto Dome (the template's 0x150&03 choice) in for Robo. J5, D2 and
    J3/J9 make the strip exact: the template is the ancestor's recorded join layout and the
    source a recorded End of Time layout. Returns only (delta mode) call this, with
    ``accepted_arrive``.
    """

    stays = _STAYS_BEHIND.get(_choice(template))
    if not arrive or stays is None:
        return plan
    expected = (set(_active_names(template)) - {_ROBO}) | {stays}
    return _without_membership_loss(plan, source, template, expected)


def _check_party_rewrite(
    plan: ConversionPlan, source: StoryRecord, template: StoryRecord, what: str
) -> None:
    """R1 (R1' on the arrive hop): the ordinary party plan wrote nothing, and each newly
    active member's record travels with the guarded character writes."""

    if any(write.planner == "party" for write in plan.writes):
        raise ValueError(f"{what} needs a party plan that wrote nothing")
    fields = {write.field for write in plan.writes}
    if not all(
        {f"canonical.characters.{name}.{field}" for field in CHARACTER_FIELDS} <= fields
        for name in set(_active_names(source)) - set(_active_names(template))
    ):
        raise ValueError(f"{what} needs complete character writes for every new member")


def _roster_writes(source: StoryRecord, target_format: StoryFormat) -> list[PatchWrite]:
    return [
        _write(
            f"canonical.party.roster[{index}]", ROSTER_OFFSET[target_format] + index, "u8", value
        )
        for index, value in enumerate(source.roster)
    ]


def _party_replaced(
    plan: ConversionPlan, stripped: ConversionPlan, writes: Sequence[PatchWrite], carried: str
) -> ConversionPlan:
    """``stripped`` with the party ``writes`` added to ``plan``'s, the party notes dropped and
    one note naming what the story crossing ``carried``."""

    return replace(
        stripped,
        writes=(*plan.writes, *writes),
        issues=tuple(issue for issue in plan.issues if issue.field != _PARTY_FIELD),
        preserved_target_features=(
            *(f for f in plan.preserved_target_features if f.field != _PARTY_FIELD),
            PreservedTargetFeature(
                field="canonical.party.other_state",
                class_="preserve_target",
                reason=f"Party state is preserved except {carried}, carried by the story crossing",
            ),
        ),
    )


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

    _check_party_rewrite(plan, source, template, "Robo's join")
    target_format = template.format_id
    writes = _roster_writes(source, target_format)
    writes.append(
        _write("canonical.party.joined_mask", JOINED_OFFSET[target_format], "u8", source.joined)
    )
    if target_format == "ds-raw":
        writes.extend(
            _write(field, offset, "u8", template_slot[offset] | _ROBO_BIT)
            for field, offset in _DS_JOIN_BYTES
        )
    joined = _party_replaced(
        plan,
        without_join_loss(plan, source, template, join=True),
        writes,
        "Robo's join (roster, joined mask and, on DS, Robo's name-entry and Extras bits)",
    )
    return apply_tech_registry(joined, target=target)


def arrive_plan(plan: ConversionPlan, source: StoryRecord, template: StoryRecord) -> ConversionPlan:
    """Add the End of Time roster to the crossing plan of an accepted arrive hop: strip the
    membership loss and write the source's roster (a recorded End of Time layout, J9). The
    joined mask (F8 on both sides) and the tech registry do not change.

    Call only after ``accepted_arrive`` and every other check passed.
    """

    _check_party_rewrite(plan, source, template, "The End of Time roster")
    return _party_replaced(
        plan,
        without_arrive_loss(plan, source, template, arrive=True),
        _roster_writes(source, template.format_id),
        "the End of Time roster",
    )
