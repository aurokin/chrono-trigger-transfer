"""Shared Chrono Trigger intermediate-representation types."""

from __future__ import annotations

from dataclasses import dataclass
from typing import NotRequired, TypedDict


class CharacterCanonicalDict(TypedDict, total=False):
    """Serialized canonical character fields."""

    level: int | None
    exp: int | None
    next_level_exp: int | None
    total_tp: int | None
    next_tech_tp: int | None
    tech_flags: int | None
    current_hp: int | None
    max_hp: int | None
    base_max_hp: int | None
    current_mp: int | None
    max_mp: int | None
    stats: dict[str, int | None]
    equipment: dict[str, int | None]


class MetaSourceDict(TypedDict):
    """IR source metadata."""

    format: str
    slot: int | None
    region: str | None


class MetaDict(TypedDict):
    """IR meta section."""

    game: str
    source: MetaSourceDict
    parser_version: str
    checksum_valid: bool | None
    warnings: list[str]


class NamesCharactersDict(TypedDict):
    """Canonical character name map."""

    Crono: str | None
    Marle: str | None
    Lucca: str | None
    Robo: str | None
    Frog: str | None
    Ayla: str | None
    Magus: str | None


class NamesCanonicalDict(TypedDict):
    """Canonical name section."""

    characters: NamesCharactersDict
    epoch: str | None


class ResourcesCanonicalDict(TypedDict):
    """Canonical resource section."""

    gold: int | None
    save_count: int | None
    silver_points: int | None
    cat_food: int | None


class PartyCanonicalDict(TypedDict):
    """Canonical party section."""

    active: list[str]


class CharactersCanonicalDict(TypedDict):
    """Canonical character map."""

    Crono: CharacterCanonicalDict
    Marle: CharacterCanonicalDict
    Lucca: CharacterCanonicalDict
    Robo: CharacterCanonicalDict
    Frog: CharacterCanonicalDict
    Ayla: CharacterCanonicalDict
    Magus: CharacterCanonicalDict


class InventoryCanonicalDict(TypedDict):
    """Canonical inventory section."""

    native_items: list[object]
    canonical_items: list[object]
    mapping_ready: bool


class TechsCanonicalDict(TypedDict):
    """Shared learned-tech state, retaining opaque bits for masked target writes."""

    counts: list[int]
    single_masks: list[int]
    dual_masks: list[int]
    triple_masks: list[int]
    magic_access_mask: int


class PositionDict(TypedDict):
    """Canonical position section."""

    x: int
    y: int


class ProgressCanonicalDict(TypedDict):
    """Canonical progress section."""

    timer: dict[str, object] | None
    world: dict[str, object] | None
    position: PositionDict | None
    story_state: dict[str, object] | None


class CanonicalDict(TypedDict):
    """Canonical IR section."""

    names: NamesCanonicalDict
    resources: ResourcesCanonicalDict
    party: PartyCanonicalDict
    characters: CharactersCanonicalDict
    inventory: InventoryCanonicalDict
    progress: ProgressCanonicalDict
    techs: NotRequired[TechsCanonicalDict]


FormatSpecificDict = dict[str, object]


class NativeSourceDict(TypedDict):
    """Native source section.

    ``format_specific`` stays adapter-defined so the shared IR remains neutral
    across SNES, DS, and future game-specific native metadata.
    """

    format_specific: FormatSpecificDict
    offsets: dict[str, list[int]]
    raw_checksum: dict[str, int]


class NativeDict(TypedDict):
    """Native IR section."""

    source: NativeSourceDict
    target_templates: dict[str, object]


class OpaqueDict(TypedDict):
    """Opaque IR section."""

    notes: list[str]
    unknown_regions: list[object]


class ChronoTriggerIrDict(TypedDict):
    """Serialized Chrono Trigger IR payload."""

    meta: MetaDict
    canonical: CanonicalDict
    native: NativeDict
    confidence: dict[str, str]
    opaque: OpaqueDict


@dataclass(frozen=True, slots=True)
class CharacterCanonical:
    """Canonical character representation used by the Chrono Trigger IR."""

    level: int | None = None
    exp: int | None = None
    next_level_exp: int | None = None
    total_tp: int | None = None
    next_tech_tp: int | None = None
    tech_flags: int | None = None
    current_hp: int | None = None
    max_hp: int | None = None
    base_max_hp: int | None = None
    current_mp: int | None = None
    max_mp: int | None = None
    stats: dict[str, int | None] | None = None
    equipment: dict[str, int | None] | None = None

    def to_dict(self) -> CharacterCanonicalDict:
        """Serialize only fields that are actually known."""

        out: CharacterCanonicalDict = {
            "level": self.level,
            "exp": self.exp,
            "next_level_exp": self.next_level_exp,
            "total_tp": self.total_tp,
            "next_tech_tp": self.next_tech_tp,
            "tech_flags": self.tech_flags,
            "current_hp": self.current_hp,
            "max_hp": self.max_hp,
            "base_max_hp": self.base_max_hp,
            "current_mp": self.current_mp,
            "max_mp": self.max_mp,
        }
        for field in (
            "level",
            "exp",
            "next_level_exp",
            "total_tp",
            "next_tech_tp",
            "tech_flags",
            "current_hp",
            "max_hp",
            "base_max_hp",
            "current_mp",
            "max_mp",
        ):
            if out[field] is None:
                del out[field]
        if self.stats is not None:
            out["stats"] = self.stats
        if self.equipment is not None:
            out["equipment"] = self.equipment
        return out


@dataclass(frozen=True, slots=True)
class ChronoTriggerIr:
    """Direction-neutral Chrono Trigger IR emitted by native adapters."""

    meta: MetaDict
    canonical: CanonicalDict
    native: NativeDict
    confidence: dict[str, str]
    opaque: OpaqueDict

    def to_dict(self) -> ChronoTriggerIrDict:
        """Serialize the IR to a schema-shaped dictionary."""

        return {
            "meta": self.meta,
            "canonical": self.canonical,
            "native": self.native,
            "confidence": self.confidence,
            "opaque": self.opaque,
        }
