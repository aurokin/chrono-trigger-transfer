"""Chrono Trigger direction registry."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from saveconv.core.errors import RegistryError


@dataclass(frozen=True, slots=True)
class DirectionRegistration:
    """Registered direction metadata used by orchestration and CLI dispatch."""

    direction_id: str
    source_format: str
    target_format: str
    default_target_profile: str


class DirectionRegistry:
    """In-memory registry of available direction metadata."""

    def __init__(self) -> None:
        self._entries: dict[str, DirectionRegistration] = {}
        self._frozen = False

    def freeze(self) -> DirectionRegistry:
        """Prevent future registrations and return ``self`` for chaining."""

        self._frozen = True
        return self

    def register(self, entry: DirectionRegistration) -> None:
        """Register a direction and reject duplicates."""

        if self._frozen:
            raise RegistryError("direction registry is read-only")
        if entry.direction_id in self._entries:
            raise RegistryError(f"direction already registered: {entry.direction_id}")
        self._entries[entry.direction_id] = entry

    def get(self, direction_id: str) -> DirectionRegistration:
        """Return one registered direction or raise ``RegistryError``."""

        try:
            return self._entries[direction_id]
        except KeyError as exc:
            raise RegistryError(f"unknown direction: {direction_id}") from exc

    def list_ids(self) -> tuple[str, ...]:
        """Return registered direction identifiers in sorted order."""

        return tuple(sorted(self._entries))


def build_registry() -> DirectionRegistry:
    """Build the default Chrono Trigger direction registry."""

    from saveconv.games.chrono_trigger.directions.ds_to_snes import DsToSnesDirectionSpec
    from saveconv.games.chrono_trigger.directions.snes_to_ds import SnesToDsDirectionSpec

    registry = DirectionRegistry()
    snes_to_ds = SnesToDsDirectionSpec()
    registry.register(
        DirectionRegistration(
            direction_id=snes_to_ds.direction_id,
            source_format=snes_to_ds.source_format,
            target_format=snes_to_ds.target_format,
            default_target_profile=snes_to_ds.default_target_profile,
        )
    )
    ds_to_snes = DsToSnesDirectionSpec()
    registry.register(
        DirectionRegistration(
            direction_id=ds_to_snes.direction_id,
            source_format=ds_to_snes.source_format,
            target_format=ds_to_snes.target_format,
            default_target_profile=ds_to_snes.default_target_profile,
        )
    )
    from saveconv.games.chrono_trigger.planners.steam_to_ds import PROFILE as ds_profile
    from saveconv.games.chrono_trigger.steam_layout import FORMAT_ID
    from saveconv.games.chrono_trigger.steam_story import STORY_PROFILE

    registry.register(
        DirectionRegistration("chrono_trigger.ds_to_steam", "ds-raw", FORMAT_ID, STORY_PROFILE)
    )
    registry.register(
        DirectionRegistration("chrono_trigger.steam_to_ds", FORMAT_ID, "ds-raw", ds_profile)
    )
    return registry


@lru_cache(maxsize=1)
def get_default_registry() -> DirectionRegistry:
    """Return the cached default Chrono Trigger registry.

    The cached registry is frozen so callers cannot mutate shared global state.
    Code that needs a fresh mutable registry should call ``build_registry()``
    directly.
    """

    return build_registry().freeze()
