"""Story-transport admission table and per-change admission verdicts.

The table (``saveconv/data/story_admission_table.json``) lists event index, bit
mask, merge type, class, admission state and the values native census saves
held under that mask. Census evidence only nominates an entry. Version 2 (stage
1a, docs/research/story-stage1-plan.md) admits ten chest bits and the four Truce
Inn NPC flags ``0x144&04/08/10/20``; the inferred prison bytes ``0x190``,
``0x191`` and ``0x199`` stay held. Version 3 (stage 2a,
docs/research/story-stage2-plan.md) also admits the story counter ``0x000`` and
the Arris Dome masks ``0x0A4&01/20/40`` and ``0x0EC&01/20/40``. Version 4 (stage
2c, docs/research/story-stage2c-plan.md) adds the counter values ``0x51``,
``0x57`` and ``0x5A`` and the bitfields ``0x0A6&01``, ``0x0A9&1E``, ``0x19A&01``
and ``0x19A&06``. Version 5 (stage 2b, docs/research/story-stage2b-plan.md) adds
the counter value ``0x3C``, the value entries ``0x148&0F``, ``0x150&03`` and
``0x154&0F`` and the bitfields ``0x150&04`` and ``0x150&08``. Version 6 (change
S1 of the same plan) admits chest 119, ``0x00F&80``, for every story profile. Version 7
(stage 2d, docs/research/story-stage2d-plan.md) adds the counter value ``0x4E`` and the
story bitfields ``0x19A&40`` (Melchior's hut), ``0x1A3&02`` (Heckran Cave entered),
``0x1AE&01/02/04/10/20/80`` (Heckran Cave ambushes) and ``0x1F0&01`` (the vortex after
Heckran); ``0x1AE&08`` and ``0x1AE&40``, never observed, are nominated. They are story
entries, not history, so only the 2d window writes them. Version 8 (stage 3a,
docs/research/story-stage3-plan.md) adds the counter values ``0x4C`` and ``0x4D``, the story
bitfield ``0x0E1&02`` (Spekkio's grant done) and the story value ``0x1E0&7F`` (magic
access, observed ``0x00`` and ``0x47``), which only the tech plan writes; Robo's Spekkio talk
``0x0E2&01`` is nominated. Version 9 (stage 2e, docs/research/story-stage2e-plan.md) adds the
story bitfields ``0x199&80``, ``0x19C&20`` and ``0x1A2&01`` (the Medina arrival); ``0x1CF&80``
stays a scene byte the event delta never writes, and its method names the story-crossing
location writer as its only writer. Version 10 (stage 3b, docs/research/story-stage3b-plan.md)
admits the Factory and End of Time arrival bits ``0x058&05`` (story value, observed ``0x00``,
``0x04`` and ``0x05``; it replaces the nominated ``0x058&25``), ``0x05C&20``, ``0x0A8&40``,
``0x1D0&01`` and ``0x1D0&02`` (story bitfields); nominates the Crane Room console
``0x058&20``; and lists the toggles ``0x058&18`` and ``0x05C&0F`` as scene bytes. The Factory
chests stay nominated here: change S3 admits them in the 3b window's arrive hop only.
The table holds admission and evidence only. The per-window story planners that wrote admitted
entries were retired on 2026-10-17 in favour of the campaign story; the table now feeds only the
story report's join and delta.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from typing import Final, Literal, cast

type EntryClass = Literal["story", "history", "pickup", "scene"]
type Merge = Literal["value", "bitfield"]
type Admission = Literal["admitted", "nominated", "held", "never"]
# Ordered from writable to least writable; a change takes its worst entry's verdict.
type ChangeVerdict = Literal[
    "admitted", "nominated", "value_not_observed", "held", "scene", "unlisted"
]

_CLASSES: Final[dict[str, EntryClass]] = {
    "story": "story",
    "history": "history",
    "pickup": "pickup",
    "scene": "scene",
}
_MERGES: Final[dict[str, Merge]] = {"value": "value", "bitfield": "bitfield"}
_ADMISSIONS: Final[dict[str, Admission]] = {
    "admitted": "admitted",
    "nominated": "nominated",
    "held": "held",
    "never": "never",
}
_SEVERITY: Final[tuple[ChangeVerdict, ...]] = (
    "admitted",
    "nominated",
    "value_not_observed",
    "held",
    "scene",
    "unlisted",
)


@dataclass(frozen=True, slots=True)
class AdmissionEntry:
    """One admission-table row: the bits ``mask`` of event ``index``."""

    index: int
    mask: int
    merge: Merge
    entry_class: EntryClass
    admission: Admission
    observed: frozenset[int]

    def verdict(self, value: int) -> tuple[ChangeVerdict, str]:
        """Judge writing ``value`` (masked here) under this entry."""

        label = f"0x{self.index:03X}&{self.mask:02X}"
        if self.admission == "never":
            return "scene", f"{label} is a scene byte and is never written"
        if self.admission == "held":
            return "held", f"{label} stays unadmitted (inferred from convergence only)"
        if value & self.mask not in self.observed:
            return "value_not_observed", (
                f"{label} value 0x{value & self.mask:02X} was never observed natively"
            )
        if self.admission == "nominated":
            return "nominated", f"{label} is nominated only; not admitted for writing"
        return "admitted", f"{label} is admitted"


@dataclass(frozen=True, slots=True)
class AdmissionTable:
    """Parsed admission table; entries for one index may split its bits."""

    version: int
    entries: tuple[AdmissionEntry, ...]

    def covering(self, index: int, bits: int) -> tuple[AdmissionEntry, ...]:
        """Return entries for ``index`` whose mask overlaps ``bits``."""

        return tuple(entry for entry in self.entries if entry.index == index and entry.mask & bits)

    def change_verdict(self, index: int, before: int, after: int) -> tuple[ChangeVerdict, str]:
        """Judge changing event ``index`` from ``before`` to ``after``.

        Every changed bit must fall under an entry, and each overlapping entry must
        accept the new value; the least writable outcome wins.
        """

        changed = before ^ after
        entries = self.covering(index, changed)
        covered = 0
        for entry in entries:
            covered |= entry.mask
        if changed & ~covered:
            return "unlisted", f"0x{index:03X} bits 0x{changed & ~covered:02X} have no entry"
        verdicts = [entry.verdict(after) for entry in entries]
        return max(verdicts, key=lambda item: _SEVERITY.index(item[0]))

    def is_nominated_history(self, index: int, bits: int) -> bool:
        """Whether ``bits`` of ``index`` lie wholly in history or pickup entries that are
        admitted or nominated (not held). This is wider than admitted history."""

        covered = 0
        for entry in self.covering(index, bits):
            if entry.entry_class in ("history", "pickup") and entry.admission != "held":
                covered |= entry.mask
        return bits & ~covered == 0

    def admitted_bits(self, index: int, merge: Merge | None = None) -> int:
        """Return the union of admitted masks at event ``index`` (0 when none is admitted),
        limited to entries of one ``merge`` type when given."""

        bits = 0
        for entry in self.entries:
            if (
                entry.index == index
                and entry.admission == "admitted"
                and merge in (None, entry.merge)
            ):
                bits |= entry.mask
        return bits

    def pickups(self) -> tuple[AdmissionEntry, ...]:
        """Return the pickup entries used by the join recency check."""

        return tuple(entry for entry in self.entries if entry.entry_class == "pickup")


def _hex(raw: Mapping[str, object], key: str) -> int:
    value = raw.get(key)
    if not isinstance(value, str):
        raise ValueError(f"admission entry {key} must be a hex string")
    return int(value, 16)


def _choice[T: str](raw: Mapping[str, object], key: str, options: Mapping[str, T]) -> T:
    value = raw.get(key)
    if not isinstance(value, str) or value not in options:
        raise ValueError(f"admission entry {key} must be one of {sorted(options)}")
    return options[value]


def _entry(raw: object) -> AdmissionEntry:
    if not isinstance(raw, dict):
        raise ValueError("admission entry must be an object")
    entry = cast(dict[str, object], raw)
    observed = entry.get("observed")
    if not isinstance(observed, list):
        raise ValueError("admission entry observed must be a list")
    mask = _hex(entry, "mask")
    return AdmissionEntry(
        index=_hex(entry, "index"),
        mask=mask,
        merge=_choice(entry, "merge", _MERGES),
        entry_class=_choice(entry, "class", _CLASSES),
        admission=_choice(entry, "admission", _ADMISSIONS),
        observed=frozenset(
            _hex({"observed": value}, "observed") & mask for value in cast(list[object], observed)
        ),
    )


def parse_admission_table(payload: object) -> AdmissionTable:
    """Validate an admission-table document."""

    if not isinstance(payload, dict):
        raise ValueError("admission table must be an object")
    table = cast(dict[str, object], payload)
    version, entries = table.get("version"), table.get("entries")
    if type(version) is not int or not isinstance(entries, list):
        raise ValueError("admission table needs an integer version and an entries list")
    return AdmissionTable(
        version=version,
        entries=tuple(_entry(item) for item in cast(list[object], entries)),
    )


@cache
def load_admission_table() -> AdmissionTable:
    """Load the packaged admission table."""

    data_path = files("saveconv.data").joinpath("story_admission_table.json")
    return parse_admission_table(json.loads(data_path.read_text(encoding="utf-8")))
