"""Derive the DS world-entrance table for campaign field saves from the SNES (USA) ROM.

A DS field save holds, in 0x2052..0x2055, the world tile the party entered the area from,
times 8; the SNES stores no such field. On every native DS field save in the corpus that
tile is one north of the arrival tile of the area's exit to the world map. This script
follows field exits breadth-first from each field map to the first world map, takes that
exit's arrival and writes the tile above it. Maps with no exit chain to a world map get no
entry; the recorded table in the output covers the End of Time and the Factory from native
DS saves.

    uv run python scripts/derive_world_entrances.py "local-data/roms/.../Chrono Trigger (USA).sfc"
"""

from __future__ import annotations

import argparse
import json
from collections import deque
from pathlib import Path

from saveconv.games.chrono_trigger.navigation.rom import exits, load_rom

_OUT = Path(__file__).resolve().parents[1] / "src/saveconv/data/ds_world_entrances.json"
_WORLD = range(0x1F0, 0x200)
# Native DS field saves whose areas have no exit chain to a world map
# (data/sample_corpus.json: eot_magic, factory_b1, factory_grind).
_RECORDED = {"0x1D0": [54, 24], "0x0E5": [115, 36]}


def _entrance(rom: bytes, start: int) -> list[int] | None:
    seen = {start}
    queue = deque([start])
    while queue:
        location = queue.popleft()
        for exit_ in exits(rom, location):
            if exit_.dest_map in _WORLD:
                return [exit_.dest_x, exit_.dest_y - 1]
            if exit_.dest_map < _WORLD.start and exit_.dest_map not in seen:
                seen.add(exit_.dest_map)
                queue.append(exit_.dest_map)
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    rom = load_rom(parser.parse_args().rom)
    derived: dict[str, list[int]] = {}
    for location in range(_WORLD.start):
        entrance = _entrance(rom, location)
        if entrance is not None:
            derived[f"0x{location:03X}"] = entrance
    document = {
        "version": 1,
        "source": "scripts/derive_world_entrances.py over the SNES (USA) ROM exit tables",
        "rule": "DS field-save world copies 0x2052..0x2055 = entrance tile x 8; the entrance "
        "is the tile north of the arrival of the area's first exit chain to a world map",
        "recorded": _RECORDED,
        "derived": derived,
    }
    _OUT.write_text(json.dumps(document, indent=1) + "\n", encoding="utf-8")
    print(f"{len(derived)} derived entrances written to {_OUT}")


if __name__ == "__main__":
    main()
