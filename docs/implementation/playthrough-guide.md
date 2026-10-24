# Playing converted saves (T3)

How agents play the questions in [playthroughs.md](../../plans/playthroughs.md), learned on
M11 and M12 #3 (October 17, 2026). The [runtime harness](runtime-harness.md) is the
emulator interface; `scripts/play.py` adds battle, dialogue and save helpers. Agents play
any part of the game, battles included.

## Setup

```sh
rt() { uv run python -m saveconv.games.chrono_trigger.runtime_cli "$@"; }
L=local-data
RA="$L/runtime-probe/early-arc-20260928/runtime-reliability/candidate-v2/RetroArch-reliability.app/Contents/MacOS/RetroArch"
SNES_ROM="$L/roms/chrono-trigger/snes/Chrono Trigger (USA) [SNES].sfc"
DS_ROM="$L/roms/chrono-trigger/ds/Chrono Trigger (USA) (En,Fr) [NDS].nds"
SNES_CORE=$L/tools/retroarch/cores/snes9x_libretro.dylib
DS_CORE=$L/tools/retroarch/cores/melondsds_libretro.dylib
```

- **Templates.** Convert onto slot 1 of the earliest native templates, which hold no later
  story: DS `$L/runtime-probe/fair-history-20260927/ds-runtime/native-pre-fair.sav`, SNES
  `$L/runtime-probe/fair-history-20260927/snes-runtime/baseline.srm`. Use the default
  (campaign) profile: `uv run ct-convert snes-to-ds --snes SRC --snes-slot N --ds-template
  T --ds-slot 1 --out OUT`.
- **Sessions.** One directory per run under
  `local-data/runtime-probe/t3-story-20261017/<question>/`, one free UDP port each (agents
  get their range). DS sessions need `--nav-rom "$SNES_ROM"` for navigation:

  ```sh
  rt new $S --platform ds --port P --retroarch "$RA" --core $DS_CORE --rom "$DS_ROM" \
    --save OUT --nav-rom "$SNES_ROM"
  rt launch $S && rt boot $S
  ```

- **Boot** loads slot 1 and checks it against the input. `passed: false` with only
  `characters` differing is the eight DS character bytes the game zeroes on every load.
  Never run `boot` twice: it presses the title inputs again in the game. To play a native
  save's other slot, copy that slot into slot 1 first (`ds.extract_slots`,
  `ds.write_ds_slot_checksum`; `snes.write_snes_checksums`).

## Playing

| Need | Command |
|---|---|
| See | `rt shot $S` and open the PNG (DS: game on top, touch screen below) |
| Where am I | `rt where $S` (map, tuple, field tile, world tile; the DS world tile lags a few frames) |
| Walk | `rt nav $S X Y` (field tiles; on world maps 8 px world tiles), `rt route $S 0xMAP` across exits, `rt grid $S` |
| Fight | `uv run python scripts/play.py fight $S` (both platforms watch the battle flag; check the result and shot) |
| Dialogue | `uv run python scripts/play.py talk $S --presses N` (A picks the highlighted choice) |
| Inputs | `rt press $S up:16 a:6 none:60 shot` (frames per token; DS tokens a:6, SNES a:2) |
| Memory | `rt read $S ADDR N` (hex); events start at DS `1C0000` and SNES `10000` (7F:0000), the story counter is event 0; `rt capture $S LABEL` writes every region |
| Save | stand on the world map or a save point, `uv run python scripts/play.py save $S LABEL` |
| Reload | `rt reload $S LABEL $S-reload` (fresh process from the frozen save) |
| Stop | `rt stop $S`; use `rt status $S` to confirm the owned process stopped and its port is free |

- `nav` stops with `stopped` when a battle, dialogue or cutscene takes over: fight or talk,
  then walk again. `unreachable` is usually right (the target is cut off, as the 1000 A.D.
  castle side is from Truce: go through Guardia Forest).
- `route` enters world locations by itself on SNES everywhere and on DS worlds `1F0`,
  `1F1`, `1F2`. Elsewhere on DS, walk with `nav` and enter by hand; the world exit table is
  `saveconv.games.chrono_trigger.navigation.rom.world_exits(rom, world)`.
- Time gates and scripted transitions are not exits: walk into the gate.
- Look for the native evidence first: earlier sessions under `local-data/runtime-probe/`
  hold native captures and saves along many routes (for example
  `early-arc-20260928/ds-runtime/*.json` captures carry the live location of each step).

## Checks

1. The converted save boots on the target with every region exact (DS character bytes
   aside).
2. Play to the question's stopping point. Note anything that differs from the native game:
   a missing NPC or item, a different dialogue branch, a scene that replays or never
   triggers, a soft lock. When something looks wrong, run the native source on its own
   platform with the same inputs as a control before calling it a defect.
3. Save in game, freeze, and convert the frozen save back to the source platform (onto the
   source save itself). Compare its story record (`extract_story_record`) with native
   saves at the same point when the corpus has them: locations, roster, joined mask, keys
   and events. Route-dependent events (`0x004`, fair history `0x50..0x5F`, inn bytes
   `0x166..0x16C`) differ between native playthroughs too; name each difference you accept
   and why.
4. Write `result.json` in the question's directory: source, direction, sessions, what was
   played, the checks and their outcome, wall time.

Agents do not edit tracked files, stage or commit; the lead records results in
`data/playthrough_results.json`.
