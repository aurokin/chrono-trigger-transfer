# RetroArch Runtime Validation

This document records the reusable emulator-control contract derived from local
RetroArch probing. It intentionally does not include ROMs, saves, cores,
binaries, screenshots, memory dumps, or generated traces.

For offline reproduction of frozen SNES and DS reload comparisons, use the
[common reload checker](runtime-reload-validation.md). Keep controller/process
observations separate from its byte-comparison results.

## Boundary

- Keep runtime payloads under ignored `local-data/` paths.
- Do not stage emulator binaries, libretro cores, ROMs, saves, savestates,
  screenshots, logs, memory dumps, or cloned reference repos.
- Commit only derived runtime contracts, command behavior, hashes/provenance
  metadata, and analysis notes that do not contain raw game payloads.

## Current Runtime Contract

The local RetroArch runtime uses an isolated config and launches one managed
RetroArch app instance with the melonDS DS core. The useful automation surface is
RetroArch's network command interface, not OS keyboard input.

Confirmed commands:

- `PING` replies with command availability.
- `GET_STATUS` reports play state, core, content basename, CRC32, and frame.
- `SET_INPUT_PORT 0 <mask>` and `CLEAR_INPUT_PORT 0` drive RetroPad input.
- `GET_INPUT_PORT 0` reports the agent input override state.
- `READ_CORE_MEMORY <offset> <bytes>` reads the exposed core memory window.
- `SAVE_FILES` flushes save files.
- `SCREENSHOT` writes a game-frame PNG through RetroArch.

The melonDS DS memory view exposed through `READ_CORE_MEMORY` is a flat 4 MiB
window from `0x000000` through `0x3fffff`. DS bus addresses such as
`0x02000000` are rejected by this command path.

Do not use savestates for cartridge-save validation. Savestates can restore
emulator state without proving that melonDS DS accepted the `.srm` file.

The current validation path should use only simple controller input: D-pad, A,
B, Start, and Select. Touch/R3 input is not part of the save-porting validation
workflow.

With a recognized cartridge save, the repeatable title-menu sequence is:

```sh
ractl.sh press start
ractl.sh press a
```

If only `New Game` appears, first verify that the valid `.srm` is present in the
melonDS DS core-specific save directory. In this runtime, melonDS DS reads the
core-specific path:

```text
local-data/runtime-probe/retroarch/saves/melonDS DS/chrono-trigger.srm
```

Copying the same valid 64 KiB raw DS save into the generic save root is not
enough; the core-specific file must also have valid slot checksums.

The original local wrapper focused RetroArch before input. Later isolated rescue
sessions used dedicated command ports and a normal-speed FASTMOTION wakeup
workaround; see [the recorded runtime qualification](rescue-progression-evidence.md#runtime-control-qualification).
Neither focus nor `caffeinate` alone guarantees progress. Observe game frames
and state rather than treating elapsed input delays as proof of movement.

The managed runtime should start muted:

```ini
audio_mute_enable = "true"
audio_mixer_mute_enable = "true"
audio_volume = "0.000000"
```

## Snapshot Workflow

A useful runtime snapshot should capture:

- RetroArch version.
- `GET_STATUS`.
- `GET_INPUT_PORT 0`.
- `SAVE_FILES` plus save hashes.
- Small representative memory windows.
- An internal `SCREENSHOT` output path.

Full memory dumps should remain ignored local artifacts. Promote only derived
findings such as address models, stable offset mappings, and checksum/hash
metadata.

## Linux Runner Direction

The unused Linux server is a good fit for batch validation once a sequence is
command-driven. It does not need Computer Use if it can run RetroArch or another
libretro frontend with:

- an isolated ignored runtime tree,
- muted audio,
- a command interface,
- internal screenshots,
- save flushing,
- core memory reads.

The Mac remains useful for visual debugging and discovering sequences. The Linux
runner should handle repeatable probes, memory/save diffing, and regression
runs. If the Linux host is headless, run the frontend under a virtual display or
another graphics setup compatible with the melonDS DS OpenGL requirement, then
copy back only derived results.
