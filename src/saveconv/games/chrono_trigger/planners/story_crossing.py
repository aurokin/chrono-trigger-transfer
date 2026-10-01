"""Opt-in story crossing, stages 2a and 2c: boundary crossings inside the crossing windows.

Implements docs/research/story-stage2-plan.md (2a, the Bike Key boundary of the 2300 A.D.
window) and docs/research/story-stage2c-plan.md (2c, Heckran to Zombor across the
1000 A.D. -> 600 A.D. era change) for profiles that own ``story_crossing`` on top of
``story_history``. Every save of a hop must be a world save that resolves, by its story
counter and primary world map, to a window of ``WINDOWS``, and all of them to the same
window (W2). A return also moves the counter and the window's story bits (through the
story-history event writes), the window's key gain and the three location tuples, plus the
DS world copies, from the source. The roster and joined mask are never written and must
equal the ancestor's. Gameplay acceptance is pending; the story-history planner rejects the
whole conversion on any failure listed here.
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
from saveconv.games.chrono_trigger.planners.source_inventory import KEY_LOSS_REASON
from saveconv.games.chrono_trigger.story_admission import AdmissionTable
from saveconv.games.chrono_trigger.story_report import StoryStage, differing_events, story_stage
from saveconv.games.chrono_trigger.story_state import (
    DS_ENTRANCE_OFFSET,
    LOCATION_OFFSETS,
    StoryFormat,
    StoryRecord,
    extract_story_record,
    record_from_regions,
)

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


class Window(NamedTuple):
    """One story-crossing window.

    ``pairs`` maps each window counter to the world map its saves stand on (W2).
    ``story_masks`` are the story-class event bits the window may change (D3'); pickup and
    history entries are global. ``ds_bytes`` are the DS-only bytes every window world save
    holds (W3). ``pinned`` lists, per counter, the ``(event, mask, value)`` story bits W11
    fixes. ``carried`` names the window's story bits for the warning and the plan note.
    """

    stage: Literal["2a", "2c"]
    pairs: Mapping[int, int]
    story_masks: Mapping[int, int]
    ds_bytes: Mapping[int, int]
    bike_key_gain: bool
    pinned: Mapping[int, tuple[tuple[int, int, int], ...]]
    carried: str


def _ds_bytes(script_0x2138: int) -> dict[int, int]:
    """DS-only bytes of a window world save: the script block 0x2129..0x2178 (0x2138 per
    window, 0x2166 = 07, otherwise 0) and the engine bytes 0x43A/0x43B."""

    return {
        **dict.fromkeys((0x43A, 0x43B, *range(0x2129, 0x2179)), 0),
        0x2138: script_0x2138,
        0x2166: 0x07,
    }


WINDOW_2A: Final[Window] = Window(
    stage="2a",
    pairs=dict.fromkeys((0x33, 0x34, 0x37), 0x1F2),
    story_masks={_COUNTER: 0xFF, 0x0A4: 0x61, 0x0EC: 0x61},
    ds_bytes=_ds_bytes(0x06),
    bike_key_gain=True,
    pinned={},
    carried="Arris Dome",
)
# Truce Canyon pillar 0x0A6&01, Jerky chain 0x0A9&1E, Gold Helm 0x19A&01 and bridge 0x19A&06.
WINDOW_2C: Final[Window] = Window(
    stage="2c",
    pairs={0x51: 0x1F0, 0x57: 0x1F1, 0x5A: 0x1F1},
    story_masks={_COUNTER: 0xFF, 0x0A6: 0x01, 0x0A9: 0x1E, 0x19A: 0x07},
    ds_bytes=_ds_bytes(0x07),
    bike_key_gain=False,
    pinned={
        0x51: ((0x0A6, 0x01, 0x00), (0x0A9, 0x1E, 0x00), (0x19A, 0x07, 0x00)),
        0x57: ((0x0A6, 0x01, 0x01), (0x0A9, 0x1E, 0x1E), (0x19A, 0x07, 0x01)),
        0x5A: ((0x0A6, 0x01, 0x01), (0x0A9, 0x1E, 0x1E), (0x19A, 0x07, 0x07)),
    },
    carried="Truce Canyon pillar, Jerky chain, Zenan Bridge",
)
WINDOWS: Final[tuple[Window, ...]] = (WINDOW_2A, WINDOW_2C)

# The route bans (stage 2c plan, section 2): reachable states a window rejects, each named
# with its fallback. The Gold Helm ban is a W11 failure; the inn rest and chest 31 are D5
# failures on nominated entries. Any other nominated change gets the generic text.
_GOLD_HELM: Final[tuple[int, int]] = (0x19A, 0x01)
GOLD_HELM_BAN: Final[str] = (
    "the Gold Helm was not taken (0x19A&01). Take the helm from the Zenan Bridge captain "
    "before saving, or convert with a default profile (story stays with the target)"
)
_INN_TUPLE: Final[range] = range(0x166, 0x16D)
INN_BAN: Final[str] = (
    "an inn rest (0x166). Convert a world save made before the rest, or use a default profile"
)
_CHEST_31: Final[tuple[int, int]] = (0x004, 0x80)
CHEST_31_BAN: Final[str] = (
    "chest 31 (0x004&80). Convert a world save made before opening it, or use a default profile"
)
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
    """The warning a successful return carries; it names the hop's window, and for 2c the
    route bans."""

    if window.stage == "2a":
        return (
            "Experimental story crossing, stage 2a (gameplay acceptance pending): "
            f"{event_bytes} event byte(s) take admitted counter, Arris Dome, chest or Truce "
            "Inn changes made on the other platform; the Bike Key gain and the world-map "
            "location come from the source. Roster, joined mask, inn, fair and other events "
            "stay target-owned."
        )
    return (
        "Experimental story crossing, stage 2c (gameplay acceptance pending): "
        f"{event_bytes} event byte(s) take admitted counter, {window.carried}, chest or Truce "
        "Inn changes made on the other platform; the world-map location, which may change "
        "the era, comes from the source. No key moves. Roster, joined mask, inn, fair and "
        "other events stay target-owned. Not supported in the 2c window: leaving the Zenan "
        "Bridge captain without taking the Gold Helm, an inn rest, or opening Guardia Kitchen "
        "chest 31; convert a world save made before them, or use a default profile."
    )


def window_of(record: StoryRecord) -> Window | None:
    """The window in which the record's counter and primary map form a pair, if any."""

    counter, map_id = record.events[_COUNTER], record.locations[0].map_id
    return next((window for window in WINDOWS if window.pairs.get(counter) == map_id), None)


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


def _ds_window_failures(label: str, slot: bytes, window: Window) -> list[str]:
    """W3: the DS-only bytes hold the value of the record's window."""

    differing = [offset for offset, value in window.ds_bytes.items() if slot[offset] != value]
    if not differing:
        return []
    return [
        f"{label} DS-only script block differs from the {window.stage} window value at "
        + ", ".join(f"0x{offset:X}" for offset in sorted(differing))
    ]


def _pinned_failures(label: str, events: bytes, window: Window) -> list[str]:
    """W11: the story bits the window pins at the counter of ``events``."""

    counter = events[_COUNTER]
    helm_index, helm = _GOLD_HELM
    reasons: list[str] = []
    for index, mask, value in window.pinned.get(counter, ()):
        actual = events[index] & mask
        if actual == value:
            continue
        if index == helm_index and value & helm and actual == value & ~helm:
            reasons.append(_unsupported(window, GOLD_HELM_BAN))
        else:
            reasons.append(
                f"story bits and counter disagree: {label} 0x{index:03X}&{mask:02X} is "
                f"0x{actual:02X} at counter 0x{counter:02X}, not 0x{value:02X}"
            )
    return reasons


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
    """W2 on every record of the hop; W3 (DS records with a slot) and W11 against each
    in-window record's own window; W10. Anchors pass the source and template, returns also
    the ancestor, whose slot the sidecar does not carry."""

    reasons = _window_failures([(label, record) for label, record, _ in labelled])
    for label, record, slot in labelled:
        window = window_of(record)
        if window is None:
            continue
        if slot is not None and record.format_id == "ds-raw":
            reasons.extend(_ds_window_failures(label, slot, window))
        reasons.extend(_pinned_failures(label, record.events, window))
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
    """D3': roster and joined mask equal the ancestor's; every changed event bit lies in the
    window's story masks or in an admitted pickup or history entry. Keys and locations are
    checked by W6 and W2."""

    changed = [
        label
        for label, differs in (
            ("roster", ancestor.roster != source.roster),
            ("joined mask", ancestor.joined != source.joined),
        )
        if differs
    ]
    events = [
        f"0x{index:03X}"
        for index in differing_events(ancestor, source)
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
        _unsupported(window, CHEST_31_BAN)
        if (index, entry.mask) == _CHEST_31
        else _unsupported(
            window,
            f"0x{index:03X}&{entry.mask:02X} (nominated only). Convert a world save made "
            "before this change, or use a default profile",
        )
        for entry in table.covering(index, changed)
        if entry.admission == "nominated"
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
    to (its ancestor, when the sidecar holds a readable one, source and template): "2a" or
    "2c". A crossing hop without one window, which W2 rejects, names "2c", the latest window
    the profiles implement. Other profiles report ``story_stage``."""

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
    return "2c" if window is None else window.stage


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
    most one Bike Key, with room for it in the template; 2c, or no single window: none)."""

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
    source: StoryRecord, output: bytes, keys: Sequence[int], window: Window | None
) -> list[str]:
    """W10 on the planned output; with one hop window also L1 (the output's counter and the
    written primary map form a window pair) and W11."""

    counter = output[_COUNTER]
    reasons = _two_way_failures("planned output", counter, keys)
    if window is None:
        return reasons
    map_id = source.locations[0].map_id
    if window.pairs.get(counter) != map_id:
        reasons.append(
            f"planned output counter 0x{counter:02X} on map 0x{map_id:03X} is not a pair of "
            f"the {window.stage} window"
        )
    reasons.extend(_pinned_failures("planned output", output, window))
    return reasons


def return_failures(
    plan: ConversionPlan,
    hop: tuple[StoryRecord, StoryRecord, StoryRecord],
    template_slot: bytes,
    key_entry: int | None,
    window: Window | None,
) -> list[str]:
    """The counter regression, D7, W5, W6, W8, and W10, L1 and W11 on the planned output of
    ``hop`` (ancestor, source, template). W2, W3, W10 and W11 on the records are
    ``hop_failures``."""

    ancestor, source, template = hop
    reasons: list[str] = []
    before, after = ancestor.events[_COUNTER], source.events[_COUNTER]
    if after < before:
        reasons.append(f"story counter fell from 0x{before:02X} to 0x{after:02X}")
    disagree = [
        f"0x{index:03X}&{bits:02X}"
        for index in differing_events(ancestor, source)
        if (
            bits := (template.events[index] ^ ancestor.events[index])
            & (ancestor.events[index] ^ source.events[index])
        )
    ]
    if disagree:
        reasons.append("template and ancestor disagree at " + ", ".join(disagree))
    # W5: the tech planner writes (source & 0x7F) | (template & 0x80) to event 0x1E0.
    magic = template.events[_MAGIC_ACCESS]
    planned_magic = [
        write.value_preview
        for write in plan.writes
        if write.field == "canonical.techs.magic_access_mask"
    ]
    if {ancestor.events[_MAGIC_ACCESS], source.events[_MAGIC_ACCESS]} != {magic} or (
        planned_magic != [magic]
    ):
        reasons.append("magic access 0x1E0 must agree with the tech plan")
    keys = key_failure(plan, ancestor, source, template, template_slot, window)
    if keys is not None:
        reasons.append(keys)
    if template.locations[0] != ancestor.locations[0]:
        reasons.append("template location differs from the ancestor")
    gained = [] if key_entry is None else [BIKE_KEY]
    output = _merged_events(ancestor, source, template)
    reasons.extend(_output_failures(source, output, [*_key_ids(template), *gained], window))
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


def crossing_plan(
    plan: ConversionPlan, source: StoryRecord, template: StoryRecord, key_entry: int | None
) -> ConversionPlan:
    """Add the Bike Key, location and DS world-copy writes of an accepted return.

    Call only after every check passed: on SNES the Bike Key pair replaces the
    source-inventory writes of its index, which the player guard requires to exist.
    """

    writes = _location_writes(source, template.format_id)
    features = [
        feature
        for feature in plan.preserved_target_features
        if (feature.field, feature.reason) not in _LOCATION_NOTES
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
        issues=tuple(
            issue for issue in plan.issues if (issue.field, issue.message) not in _LOCATION_NOTES
        ),
        preserved_target_features=tuple(features),
    )
