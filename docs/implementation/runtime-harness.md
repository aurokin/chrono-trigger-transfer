# Runtime harness

[Playthrough guide](playthrough-guide.md) · [Evidence guide](evidence-guide.md) · [Runtime control contract](retroarch-runtime-validation.md) · [Reload checker](runtime-reload-validation.md)

The harness runs owned, isolated RetroArch sessions for gameplay evidence from an
ordinary shell. It replaces the per-experiment launch, boot, capture, save and
reload scripts that earlier blocks copied into ignored directories. It needs no
computer use: input goes through RetroArch's command port, and screenshots are
PNG files that an agent or reviewer can open directly. An agent with computer use
may watch the window, but it must not type into it; every keyboard hotkey is
unbound.

The harness records what happened. It does not decide whether a scenario passed;
the question being played sets the route and the pass rule. For playing the game
(battles, dialogue, in-game saves), use the [playthrough guide](playthrough-guide.md)
and `scripts/play.py` on top of these commands. Several sessions can run at once,
each in its own directory with its own port.

Commands hold the controlled session's lock. A reload holds both the parent
lock and the new child's lock through launch and boot, so another command cannot
drive the child while its title/load sequence runs. Wait for command completion
before sending dependent input.

New session records identify the checkout containing the loaded harness source,
even when the command runs from another checkout. Installed packages and
untracked source copies record an unknown Git identity. Older records used the
caller's working directory; retain them and document any source-path discrepancy
in the experiment's provenance.

## Requirements

- macOS with `caffeinate`, and the qualified RetroArch build and cores recorded in
  [runtime validation](retroarch-runtime-validation.md#isolated-corrected-frontend).
  The build must support `--start-paused`, or the frame counter is meaningless.
- A ROM and raw save under ignored `local-data/`. Sessions also belong under
  `local-data/runtime-probe/<experiment>/`.
- One free UDP port per live session. Each session owns its port exclusively.
- DS sessions run melonDS DS with its JIT off (`melonds_jit_enable = "disabled"` in
  `config/core-options.cfg`, hashed in `session.json`). With the JIT on, the same converted
  save and 161 inputs froze at the Epoch's "Get off" (M12 #14); with it off they
  disembarked as on SNES. Sessions created before October 19 ran with the JIT on.

Run the commands from the repository root. In zsh, define a function; a string
variable is not split into words:

```sh
rt() { uv run python -m saveconv.games.chrono_trigger.runtime_cli "$@"; }
```

## Workflow

```sh
rt new local-data/runtime-probe/<exp>/ds-native --platform ds --port 55393 \
  --retroarch <RetroArch executable> --core <melondsds_libretro.dylib> \
  --rom <game.nds> --save <raw.sav>
rt launch local-data/runtime-probe/<exp>/ds-native   # paused at frame 0
rt boot local-data/runtime-probe/<exp>/ds-native     # title → load → identity check
rt press local-data/runtime-probe/<exp>/ds-native x:8 none:120 shot
rt capture local-data/runtime-probe/<exp>/ds-native before-save
rt freeze local-data/runtime-probe/<exp>/ds-native world-save --slot 1
rt reload local-data/runtime-probe/<exp>/ds-native world-save \
  local-data/runtime-probe/<exp>/ds-native-reload     # stops parent, new process
rt stop local-data/runtime-probe/<exp>/ds-native-reload
```

| Command | Effect |
|---|---|
| `new` | Creates a new directory: generated config, content link, core save copied from `--save`, immutable `input.save`, empty action log, and input/tool hashes with the harness commit. Refuses an existing directory. `--nav-rom` records the SNES (USA) ROM that navigation decodes as `nav_rom` in `session.json`; reloads inherit it. |
| `launch` | Refuses a busy port, a live record or changed executable/core/ROM hashes. Starts RetroArch plus `caffeinate -w`, then waits for `PAUSED` at frame 0. |
| `boot` | Presses the platform's recorded title/load sequence and captures memory. Fails unless names, gold and inventory (and SNES save count) equal the selected slot of `input.save`. `--boot-tokens "..."` substitutes another sequence, for example a recorded route's exact title inputs. On DS, when the default sequence leaves the slot unloaded, boot answers a late "Load this file?" prompt (Left, A) and checks again; some late files open it after the default Yes input. |
| `press` | Holds each `BUTTONS:FRAMES` token for exactly that many core frames. `shot` takes a screenshot. Buttons are `a b x y l r up down left right start select`; combine with `+`, and use `none` to wait. |
| `shot` | Writes one new complete PNG, renamed with a sequence prefix so shots taken within the same second never overwrite each other, and prints its path. |
| `read` | Reads core memory, taking a hex address and a size of at most 2,048 bytes (a 4,096-byte DS read was never answered). It does not change state. |
| `where` | Reads the map ID, saved location tuple, field position (tiles, field maps only) and live world position (world tiles, world maps only). DS world coordinates come from `01DE283`/`01DE285`, the mirror of the SNES world-exit matcher's `$0283`/`$0285`. They tracked walks on world 0x1F1 (toolkit `ds-world600` save) and 0x1F0 (household save; see [household pairing](household-native-pairing-validation.md)), where the member record at `01DEE04` read before was 0. The value fills in some frames after arrival and is exact only on the 8 px grid; a raw 0/0 prints `world_xy: null`. |
| `replay` | Steps the completed frame-exact steps of an action log (a harness `actions.jsonl` or an earlier step log), starting at `--first`, for `--count` steps, with screenshots after indexes in `--shot-range A:B`. Failed and non-step records are skipped. |
| `capture` | Writes every platform region to `captures/LABEL/`, with addresses and hashes. DS pointers are resolved live; the full object, event and local spans must fit main RAM before dependent reads. |
| `freeze` | Flushes the save. Keeps a copy only if the selected slot's checksum is valid, its save count advanced by exactly one since the previous freeze (or since the input), the other slots are unchanged, and the file is stable. |
| `compare` | Compares a capture with a save slot using the offline reload checker, with no expected differences. |
| `reload` | Stops the parent and starts a child session from the frozen bytes. The child records its parent, then launches and boots (also accepting `--boot-tokens`). |
| `stop` / `reap` | `stop` flushes cartridge saves, then terminates only a process whose command line names this session's config, then verifies that caffeinate and the port were released. `reap` retires the record of a process that has already exited and states why. |
| `status` | Reports ownership, whether the process is alive and whether the port is free, and adds the emulator status while it runs. |
| `nav` / `route` / `grid` | Walk on live collision data; see [Navigation](#navigation). |

Exit status is 0 for success and 1 for a failed command or precondition. A 2
means a comparison ran but found differences.

## Navigation

DS `nav` and `route` refuse an active battle, including dry runs and requests
already at their destination. They check the battle flag before each input and
stop further input if a battle begins during a walk. SNES still uses the
collision and stalled-movement checks; its battle flag is unconfirmed.

Inspect the JSON `result` before continuing with dependent inputs: a command can
finish normally with `nav-failed`, `stopped` or `no-route` instead of reaching
the requested destination. `where` follows the active party leader on both
platforms; an inactive DS actor can otherwise read `(255,255)`.

`nav`, `route` and `grid` plan on the game's own collision planes and walk with
ordinary frame-exact d-pad steps, logged like `press`. They read memory only.
The DS game-object pointer must be a complete four-byte read, and the full map
and arrival-coordinate record must fit main RAM before navigation dereferences it.
DS field state reads the retained walk level through the native USA getter's
pointer (`*[020773B4] + 2E155`), with alignment, main-RAM bounds and exact-read
checks. It does not infer the current level from the tile under the leader.
This getter finding does not validate the navigation model's DS speed, input
timing, object filtering or slope handling; those still need measured gameplay
evidence. See [Native DS walk level](ds-native-walk-level-validation.md).
Each needs the SNES (USA) ROM, verified by hash: `--rom PATH`, else `nav_rom` in
`session.json`, else an SNES session's own ROM. DS sessions therefore need
`--rom` or `new --nav-rom`. Exit tables, map planes and slope tables are decoded
from it on demand and never written anywhere.

```sh
rt grid $S [--window X0 Y0 X1 Y1]      # ASCII: '.' walkable, '#' solid, '+' partly, 'E' exit, '@' leader
rt nav $S 10 21 [--rect 1 2] [--adjacent] [--dry-run] [--max-replans 8]
rt route $S 0x47 [--tile 3 10] [--dry-run] [--max-hops 12]
```

`nav --dry-run` and `route --dry-run` use the current snapshot without pressing
input or advancing frames, including neutral waits for objects or transitions.
They may report no path while an object blocks it; routing refuses an unwalkable
snapshot instead of waiting for it to settle.

- **Coordinates** are ROM tiles: the tile holding the leader's centre, as in the
  exit tables (`where` field_xy floored). On world maps they are 8 px world tiles
  (`where` world_xy), and `nav` walks without entering.
- **`nav`** plans a hybrid A* over the corner-probe and slide rules, holds each
  direction for the predicted frames, then re-reads the position. A run that ends
  off its prediction, or a move that never started (the DS input lock after
  arrival), waits 30 frames and re-plans. A move that fails twice on an
  unchanged grid is blocked. If no path exists, it tries suspected closed doors:
  one-tile walls between walkable tiles, which open when walked into. If a path
  exists only without objects, it waits 45 frames for NPCs. `--adjacent` stands
  beside the tile and faces it; press A yourself. Results: `arrived`,
  `exit-taken`, `map-change`, `teleport`, `stopped` (no movement three times, or
  planes no longer walkable under the leader: dialogue, battle or cutscene),
  `unreachable`, `stuck` or `planned`. SNES battles zero the planes, so a failed
  plan there is `stopped`, not `unreachable`.
- **`route`** floods the live grid to find the exits this room reaches, then runs
  a shortest-hop search over (map, arrival tile). Other rooms are flooded on ROM
  planes as loaded, and world maps on the live world grid once visited. It walks
  one exit per hop. On the current world it validates the native exit table
  against ROM identities, reads live enabled flags and freezes them for the search.
  It walks the selected 2x2 exit and presses A only when the native matcher equals
  that record's byte offset (`7*index` SNES, `8*index` DS). Table identity, the
  enabled flag and the matcher are rechecked immediately before every A.
  A room flooded live is reused only for the same
  arrival tile. `--tile` walks like `nav`, in world tiles on a world map. A world
  `--tile` counts as reached only from an arrival whose world region holds it, so
  600 A.D. world (35, 30), cut off north of Guardia Forest, is reached through
  0x77. It stops with `no-route`, `nav-failed`, `unexpected-map` or `max-hops`,
  and caches nothing across runs. After a transition onto a world map it waits
  until the world position equals the arrival tuple and the world buffers no
  longer hold the field planes (DS: 16 frames later).

Current-world exit reads require a paused, stable frame/map and two identical
complete native table captures; invalid tables stop navigation before entry.
SNES tables must exactly match the qualified ROM except enabled bit `80`.
DS automatic world entry is qualified for the USA ROM's worlds `1F0`, `1F1` and
`1F2` ([native identities](../../data/ds_world_exit_native_validation.json)). The
native tables include 80, 74 and 20 shared records respectively; DS-only extras
and the `1F0` script-sentinel override are checked for identity but excluded from
the routing graph. Other DS worlds refuse automatic entry; world walking and routes
already at their goal remain available. Unvisited worlds retain conservative ROM predictions, so a route
through an unvisited world can still miss an entrance enabled by live scripts.
No story value is used to infer flags, and no save or game memory is patched.

| Data | SNES (WRAM offset) | DS (main RAM) |
|---|---|---|
| Map id, live tuple | `0100`, `0102` | game object (pointer `708D4`) + `18`/`1A`, as `where`; the `1DE100` mirror goes stale |
| Planes: P1 at row +C0; P2, P3, exit, chest at +00/+40/+80/+C0 | `3000`, `7000` rows of 256 | `1D1000`, `1D5000` |
| Width/height masks | `1D1E` | `75BF6` (0 read as 3F) |
| Leader | slot `0197`, x/y `1800`/`1880` + slot | actor = `7213A` / 2, x/y `745DC` + 58·actor + 26/28 |
| Walk level | `0155` | `*[020773B4] + 2E155`, the native USA getter |
| Solid objects | count `12000`, `0F00`, `1100` bit 7, `1B01` bit 0 | not modelled |
| World blocks, properties | `5800`, `7000` | `1D3800`, `1D5000` |
| World leader pixels | `0283`/`0285` | `1DE283`/`1DE285` |
| Native exit count / table / matcher | `1B38` / `7E00` / `1B32` | low + `1B38` / high + `5E00` / low + `1B32`; high/low/writer pointers at core `7B518`/`7B520`/`773B4` |
| Walk speed per frame | 0x10 | 0x20, input lands one frame late; 0x10 on ladders (P1 shape 0x1E) |

Validated on September 30. On SNES (office save), `nav` crossed 0x1D,
including its double door. `route` went 0x1D → 0x48 → 0x48 (same-map stairs) →
0x47 cells, then back to 0x1D with `--tile`. On DS (toolkit `ds-world600`
save), `route` from world 0x1F1
entered 0x77 and walked to a tile, then went 0x77 → 0x1F1 → 0x78. The
research toolkit this code came from also reported runs in 0x0C, 0x0D, 0x0E,
0x1C and world 0x1F0; they were not rerun with this code. Later on September 30
(tech-use and accessory start saves, both platforms): `route 0x1F1 --tile 35 30`
from the canyon went 0x70 → 0x1F1 → 0x77 → 0x1F1 (35, 30); DS woke upstairs in
the Truce inn (0x75, mirror on 0x74) and routed 0x75 → 0x74 → 0x1F1;
`route 0x70 --tile 17 16` climbed the Truce Canyon rope ladder with no re-plans
after the canyon ambush had stopped the first walk. Offline, the decoders matched all 1,042 toolkit exits and
its plane rebuilds, and route search reproduced its chains. The unit tests check
a transcription of the game's movement rules against synthetic grids and a fake
emulator that moves by the same model; they do not replay recorded game behavior.

Limits:

- Conveyors, jumps and event transitions (time gates, the Denadoro ladder, the
  Heckran drop) are not modelled or in the exit tables. Ladders are modelled
  only by the DS speed cap on P1 shape 0x1E, measured on the 0x70 rope ladder;
  81 maps hold that shape and the others are unchecked. Near
  a ladder top the DS also pulls the leader toward the ladder's centre; that is
  not modelled.
- Diagonal slides are not transcribed; diagonals are used only when no probe is
  blocked.
- World exits disabled by story are listed as the ROM default. Some DS rooms
  still show a fade after `route` returns.
- DS objects and chests are not modelled, so DS NPCs cost re-plans. SNES
  ignores an object at the leader's exact position, a hidden follower seen in
  0x1D.
- Locked doors are tried twice, then excluded.
- On SNES the live flood treats solid NPCs as walls, so an NPC standing in a
  corridor can make `route` treat the room's far exits as unreachable. Wait or
  walk around it with `nav`, then rerun `route`.

October 8 [live world-exit qualification](live-world-navigation-validation.md)
exercises western `087` entry and ordinary return from the preserved SNES and DS
USA world `1F1` saves. The selected native matcher, raw table identity and enabled
flags are now checked together; the stated DS-world and lookahead limits remain.

## Replaying a recorded route

The emulator is deterministic for identical per-frame input. When a save matches
a recorded native save in all state the route reads, replaying that route's
frame-exact steps with the same boot inputs reproduces it. `rt replay` does
this for any harness or earlier step log. Its September 29 check replayed a
recorded DS armor exchange and produced identical characters, inventory and gold. The September 29
cat/candy DS return did this and matched all 38 native checkpoints. The same technique later captured two screens missing from original runs:
the DS theft menu and the SNES Cyclone announcement. Check each recorded
capture point rather than assuming a replay stayed aligned. An
in-game save that the route attempted but the game did not perform is refused
by `freeze`. Wall-clock-timed inputs from older logs cannot be replayed exactly.

`step` writes a `step-start` record before sending each input and a `step`
record once the core has advanced. A process killed in between used to leave
the core ahead of the log: one October 1 route lost a 10-frame step that way, and
its replay ended in the wrong room. `rt replay` now fills such a gap from the
unmatched `step-start` when the gap equals its frames, and otherwise refuses with
"unlogged advance of N frames" instead of replaying out of sync. Logs written
before this change carry no `step-start`, so a gap in them stops the replay;
insert the missing step by hand only after confirming it reproduces the recorded
save.

## Evidence guarantees

- **Sessions are evidence.** Keep every session directory: its saves, frozen
  copies, captures, screenshots, `actions.jsonl`, logs and `session.json` are
  what later analysis and retesting use instead of replaying the game. Never
  delete one, including a session whose launch was refused or whose run was
  abandoned; retry under a new session name and record why.
- **One session per process.** Every command that reaches an emulator first
  checks that the session's own recorded process is alive and is its RetroArch
  (`require_own_process`). Ports are reused over time, so without this a
  session whose launch was refused could drive another session's game while
  logging the inputs to itself, as happened once on October 1. `reload` also
  refuses a busy port before creating the child session.
- **Isolation.** Every directory setting points inside the session, and bundled
  asset extraction, history and playlists are disabled. Pacing settings are
  pinned to the September 28–29 qualified values. Hotkeys are unbound: fast
  forward, states, reset, rewind and quit. Configs are never saved on exit.
- **Provenance.** `session.json` records the executable, core, ROM, input save
  and config hashes, the parent lineage and the harness commit. Every step is
  appended to `actions.jsonl`: its token, mask, frames, the counter before and
  after, and any error. Each freeze keeps a copy of that log. Process records are
  appended to `logs/processes.jsonl` when stopped or reaped, including the save
  hash after exit.
- **Actual saves.** `SAVE_FILES` acknowledgement is never taken as proof. Freeze
  requires a save-count advance written by the game.
- **Fresh reloads.** `reload` always starts a new process in a new directory
  from the frozen bytes. It never reuses the parent's save path.
- **No automatic excuses.** Comparisons report every difference. DS boots
  normally show the eight known opaque character-byte differences (offsets 7, 26,
  27, 94, 95, 103, 122 and 123). The harness reports them rather than accepting
  them. Declare expected differences in a reviewed manifest, as the
  [reload checker](runtime-reload-validation.md) requires.

## Limits

- `boot` uses the title screen's default load cursor. The identity check proves
  which slot loaded; other slots need their own recorded sequence.
- `freeze` expects the selected slot's save count to advance by exactly one per
  frozen checkpoint. Freeze after each in-game save you want to keep.
- Recorded region maps cover the fields used by earlier reload manifests. DS
  keys and both platforms' locals have no save mapping and are captured only.
- In-game menu routes are experiment inputs, not harness features. The DS
  600 A.D. world-map save used in qualification is
  `x:8 none:120 down:6 right:6 none:12 right:6 a:6 none:120 a:6 none:120 left:6 none:6 a:6 none:240`.
  The SNES equivalent is
  `x:2 none:60 left:2 none:2 a:2 none:60 a:2 none:30 a:2 none:180 b:2 none:30 b:2 none:90`.
  Confirm each with a screenshot before relying on it elsewhere.
- Tests cover the control logic with fakes. Real-process behavior rests on the
  recorded qualification below; requalify after changing the RetroArch build,
  cores or pinned settings.

## Qualification — September 29, 2026

The [qualification record](../../data/runtime_harness_qualification.json) lists
its hashes and results. Each platform's session was booted from a copy of the
previous block's world-map save. Each then made an ordinary world-menu save, froze
it and reloaded it in a fresh session.

- Requested steps advanced exactly the requested core frames at about 59 fps.
- Boot identity passed. SNES captures matched all ten mapped regions. DS matched
  every mapped region except the eight known character bytes, which had the same
  values as in the frozen character-boost manifest.
- Freeze accepted the save-count advances (DS 14 → 15, SNES 16 → 17) and refused
  a second freeze made without a new in-game save.
- SIGTERM left each game-written save byte-identical, and every stop released
  its process, caffeinate and port.
- A deliberately concurrent command was refused by the session lock.
- After commit `52826f1`, both frozen saves booted again with a clean harness
  revision, with the same results.

Two defects were found and fixed during qualification. A launched `caffeinate`
had inherited the caller's stdout, which blocked shell pipelines. Freezing
before any logged action also failed.

**Shared-state incident.** Before the generated config disabled asset
extraction, one smoke run with a minimal config extracted RetroArch's bundled
assets into the shared `~/Library/Application Support/RetroArch`. About 10,900
files in `assets`, `autoconfig`, `database`, `info`, `overlays` and `shaders`
were rewritten. The source `assets.zip` is byte-identical to the one in the
installed RetroArch 1.22.2, so the contents are the installed app's own bundle
and only modification times changed. User configuration, saves, cores and remaps
were not touched. Earlier customization of a bundled file, if any, cannot be
ruled out. The harness now sets `bundle_assets_extract_enable = "false"`. The
harness-configured runs wrote nothing under that directory.

Evidence inspection tools: `uv run python -m saveconv.research_cli --help`
(inspection, snapshots, comparisons and fixture manifests). These are separate
from the player conversion command. Runtime sessions continue to use
`uv run python -m saveconv.games.chrono_trigger.runtime_cli`.
