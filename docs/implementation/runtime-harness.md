# Runtime harness

[Evidence guide](evidence-guide.md) · [Runtime control contract](retroarch-runtime-validation.md) · [Reload checker](runtime-reload-validation.md)

The harness runs owned, isolated RetroArch sessions for gameplay evidence from an
ordinary shell. It replaces the per-experiment launch, boot, capture, save and
reload scripts that earlier blocks copied into ignored directories. It needs no
computer use: input goes through RetroArch's command port, and screenshots are
PNG files that an agent or reviewer can open directly. An agent with computer use
may watch the window, but it must not type into it; every keyboard hotkey is
unbound.

The harness records what happened. It does not decide whether a scenario passed.
Route inputs, expectations and acceptance remain each experiment's responsibility.

## Requirements

- macOS with `caffeinate`, and the qualified RetroArch build and cores recorded in
  [runtime validation](retroarch-runtime-validation.md#isolated-corrected-frontend).
  The build must support `--start-paused`, or the frame counter is meaningless.
- A ROM and raw save under ignored `local-data/`. Sessions also belong under
  `local-data/runtime-probe/<experiment>/`.
- One free UDP port per live session. Each session owns its port exclusively.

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
| `new` | Creates a new directory: generated config, content link, core save copied from `--save`, immutable `input.save`, empty action log, and input/tool hashes with the harness commit. Refuses an existing directory. |
| `launch` | Refuses a busy port, a live record or changed executable/core/ROM hashes. Starts RetroArch plus `caffeinate -w`, then waits for `PAUSED` at frame 0. |
| `boot` | Presses the platform's recorded title/load sequence and captures memory. Fails unless names, gold and inventory (and SNES save count) equal the selected slot of `input.save`. `--boot-tokens "..."` substitutes another sequence, for example a recorded route's exact title inputs. |
| `press` | Holds each `BUTTONS:FRAMES` token for exactly that many core frames. `shot` takes a screenshot. Buttons are `a b x y l r up down left right start select`; combine with `+`, and use `none` to wait. |
| `shot` | Writes one new complete PNG, renamed with a sequence prefix so shots taken within the same second never overwrite each other, and prints its path. |
| `read` | Reads core memory, taking a hex address and a size of at most 2,048 bytes (a 4,096-byte DS read was never answered). It does not change state. |
| `where` | Reads the map ID, saved location tuple, field position (tiles, field maps only) and live world position (world tiles, world maps only). DS world coordinates come from live pixel values at `01DEE04`/`01DEE08`, which matched saved tuples in two processes. |
| `replay` | Steps the completed frame-exact steps of an action log (a harness `actions.jsonl` or an earlier step log), starting at `--first`, for `--count` steps, with screenshots after indexes in `--shot-range A:B`. Failed and non-step records are skipped. |
| `capture` | Writes every platform region to `captures/LABEL/`, with addresses and hashes. DS pointers are resolved live and checked against main RAM. |
| `freeze` | Flushes the save. Keeps a copy only if the selected slot's checksum is valid, its save count advanced by exactly one since the previous freeze (or since the input), the other slots are unchanged, and the file is stable. |
| `compare` | Compares a capture with a save slot using the offline reload checker, with no expected differences. |
| `reload` | Stops the parent and starts a child session from the frozen bytes. The child records its parent, then launches and boots (also accepting `--boot-tokens`). |
| `stop` / `reap` | `stop` flushes cartridge saves, then terminates only a process whose command line names this session's config, then verifies that caffeinate and the port were released. `reap` retires the record of a process that has already exited and states why. |
| `status` | Reports ownership, whether the process is alive and whether the port is free, and adds the emulator status while it runs. |

Exit status is 0 for success and 1 for a failed command or precondition. A 2
means a comparison ran but found differences.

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

## Evidence guarantees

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
