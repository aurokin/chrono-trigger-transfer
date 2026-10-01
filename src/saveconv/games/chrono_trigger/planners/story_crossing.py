"""Opt-in story crossing, stage 2a: the Bike Key boundary of the 2300 A.D. window.

Implements docs/research/story-stage2-plan.md, section 2a, for profiles that own
``story_crossing`` on top of ``story_history``. Every save of a hop must be a
2300 A.D. world save at story counter 0x33, 0x34 or 0x37 (W2, W3, W10). A return
also moves the counter and Arris Dome bits (through the story-history event
writes), the Bike Key gain and the three location tuples, plus the DS world
copies, from the source. The roster and joined mask are never written and must
equal the ancestor's. Gameplay acceptance is pending; the story-history planner
rejects the whole conversion on any failure listed here.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import replace
from typing import Final

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanLoss,
    PreservedTargetFeature,
)
from saveconv.games.chrono_trigger.inventory_layout import (
    INVENTORY_ENTRY_SIZE,
    KEY_ITEMS_MAX,
    KEY_ITEMS_OFFSET,
)
from saveconv.games.chrono_trigger.planners.source_inventory import KEY_LOSS_REASON
from saveconv.games.chrono_trigger.story_admission import AdmissionTable
from saveconv.games.chrono_trigger.story_report import differing_events
from saveconv.games.chrono_trigger.story_state import (
    DS_ENTRANCE_OFFSET,
    LOCATION_OFFSETS,
    StoryFormat,
    StoryRecord,
)

CROSSING_GROUP: Final[str] = "story_crossing"
WINDOW_COUNTERS: Final[tuple[int, ...]] = (0x33, 0x34, 0x37)
WINDOW_MAP: Final[int] = 0x1F2
BIKE_KEY_COUNTER: Final[int] = 0x37
# Record keys use DS IDs: the Bike Key is SNES 0xD5, the Seed SNES 0xD4.
BIKE_KEY: Final[int] = 0x5006
SEED: Final[int] = 0x5005
_SNES_BIKE_KEY: Final[int] = 0xD5
_COUNTER: Final[int] = 0x000
_MAGIC_ACCESS: Final[int] = 0x1E0
# DS-only bytes and the value every window world save holds: the script block
# 0x2129..0x2178 (0x2138 = 06, 0x2166 = 07, otherwise 0) and the engine bytes 0x43A/0x43B.
DS_WINDOW_BYTES: Final[dict[int, int]] = {
    **dict.fromkeys((0x43A, 0x43B, *range(0x2129, 0x2179)), 0),
    0x2138: 0x06,
    0x2166: 0x07,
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
CROSSING_STORY_NOTE: Final[str] = (
    "Story is preserved except the admitted story counter, Arris Dome and chest bits and Truce "
    "Inn flags carried from the story sidecar"
)


def stage_warning(event_bytes: int) -> str:
    """The warning a successful stage-2a return carries."""

    return (
        "Experimental story crossing, stage 2a (gameplay acceptance pending): "
        f"{event_bytes} event byte(s) take admitted counter, Arris Dome, chest or Truce Inn "
        "changes made on the other platform; the Bike Key gain and the world-map location "
        "come from the source. Roster, joined mask, inn, fair and other events stay "
        "target-owned."
    )


def _window_failures(labelled: Iterable[tuple[str, StoryRecord]]) -> list[str]:
    """W2: each record is a 2300 A.D. world save at a window counter."""

    reasons: list[str] = []
    for label, record in labelled:
        counter, map_id = record.events[_COUNTER], record.locations[0].map_id
        if counter not in WINDOW_COUNTERS:
            reasons.append(
                f"outside the stage-2a window: {label} counter 0x{counter:02X} "
                "is not a window value"
            )
        if map_id != WINDOW_MAP:
            reasons.append(
                f"outside the stage-2a window: {label} map 0x{map_id:03X} is not 0x{WINDOW_MAP:03X}"
            )
    return reasons


def _ds_window_failures(label: str, slot: bytes) -> list[str]:
    """W3: the DS-only bytes hold the window value."""

    differing = [offset for offset, value in DS_WINDOW_BYTES.items() if slot[offset] != value]
    if not differing:
        return []
    return [
        f"{label} DS-only script block differs from the window value at "
        + ", ".join(f"0x{offset:X}" for offset in sorted(differing))
    ]


def _two_way_failures(label: str, counter: int, keys: Iterable[int]) -> list[str]:
    """W10: the Bike Key is held exactly from counter 0x37 on; the Seed is never held."""

    held = set(keys)
    reasons: list[str] = []
    if SEED in held:
        reasons.append(f"Bike Key and story counter disagree: {label} holds the Seed")
    if (BIKE_KEY in held) != (counter >= BIKE_KEY_COUNTER):
        state = "holds" if BIKE_KEY in held else "lacks"
        reasons.append(
            f"Bike Key and story counter disagree: {label} {state} the Bike Key "
            f"at counter 0x{counter:02X}"
        )
    return reasons


def _key_ids(record: StoryRecord) -> list[int]:
    return [item_id for item_id, _ in record.keys]


def hop_failures(
    source: StoryRecord, source_slot: bytes, template: StoryRecord, template_slot: bytes
) -> list[str]:
    """W2, W3 and W10 on the source and template; anchors and returns both apply them."""

    pairs = (("source", source, source_slot), ("template", template, template_slot))
    reasons = _window_failures((label, record) for label, record, _ in pairs)
    for label, record, slot in pairs:
        if record.format_id == "ds-raw":
            reasons.extend(_ds_window_failures(label, slot))
    for label, record, _ in pairs:
        reasons.extend(_two_way_failures(label, record.events[_COUNTER], _key_ids(record)))
    return reasons


def scope_failure(ancestor: StoryRecord, source: StoryRecord, table: AdmissionTable) -> str | None:
    """D3': roster and joined mask equal the ancestor's; every changed event bit is admitted.
    Keys and locations are checked by W6 and W2."""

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
        if (ancestor.events[index] ^ source.events[index]) & ~table.admitted_bits(index)
    ]
    if events:
        changed.append("story events " + ", ".join(events))
    return "outside stage 2a: " + ", ".join(changed) if changed else None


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
) -> str | None:
    """W6: template keys equal the ancestor's; the source adds at most one Bike Key, and the
    template has room for it."""

    if template.keys != ancestor.keys:
        return "key change not admitted: template keys differ from the ancestor's"
    if source.keys == ancestor.keys:
        return None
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
) -> int | None:
    """The template entry for an accepted Bike Key gain, or None when the source gains no key
    or W6 rejects the gain. Returns compute this once; the loss strip, the W10 output check
    and the key write all use it."""

    if source.keys == ancestor.keys:
        return None
    if key_failure(plan, ancestor, source, template, template_slot) is not None:
        return None
    return _key_position(plan, template, template_slot)


def without_bike_key_loss(
    plan: ConversionPlan, source_format: StoryFormat, key_entry: int | None
) -> ConversionPlan:
    """Drop the single source-inventory loss an accepted Bike Key gain replaces.

    Only a loss equal in every property to the one ``_key_losses`` reports for a Bike Key
    count of 1 is removed; every other loss stays, so the player guard still rejects it.
    Returns only (delta mode) call this, with ``accepted_key_entry``.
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


def return_failures(
    plan: ConversionPlan,
    ancestor: StoryRecord,
    source: StoryRecord,
    template: StoryRecord,
    template_slot: bytes,
    key_entry: int | None,
) -> list[str]:
    """W2 on the ancestor and the counter regression, D7, W5, W6, W8, and W10 on the
    ancestor and the planned output."""

    reasons = _window_failures((("ancestor", ancestor),))
    reasons.extend(_two_way_failures("ancestor", ancestor.events[_COUNTER], _key_ids(ancestor)))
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
    keys = key_failure(plan, ancestor, source, template, template_slot)
    if keys is not None:
        reasons.append(keys)
    if template.locations[0] != ancestor.locations[0]:
        reasons.append("template location differs from the ancestor")
    changed = ancestor.events[_COUNTER] ^ source.events[_COUNTER]
    counter = (template.events[_COUNTER] & ~changed) | (source.events[_COUNTER] & changed)
    gained = [] if key_entry is None else [BIKE_KEY]
    reasons.extend(_two_way_failures("planned output", counter, [*_key_ids(template), *gained]))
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
