"""Chrono Trigger direction registry."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from saveconv.core.errors import RegistryError
from saveconv.games.chrono_trigger.directions.ds_to_snes import DsToSnesDirectionSpec
from saveconv.games.chrono_trigger.directions.snes_to_ds import SnesToDsDirectionSpec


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

    def register(self, entry: DirectionRegistration) -> None:
        """Register a direction and reject duplicates."""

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

    registry = DirectionRegistry()
    registry.register(DirectionRegistration(**asdict(SnesToDsDirectionSpec())))
    registry.register(DirectionRegistration(**asdict(DsToSnesDirectionSpec())))
    return registry


DEFAULT_REGISTRY = build_registry()
