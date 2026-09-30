# RetroArch Runtime Validation

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

This document records the reusable emulator-control contract derived from local
RetroArch probing. It intentionally does not include ROMs, saves, cores,
binaries, screenshots, memory dumps, or generated traces.

For offline reproduction of frozen SNES and DS reload comparisons, use the
[common reload checker](runtime-reload-validation.md). Keep controller/process
observations separate from its byte-comparison results.

For new gameplay runs, use the [runtime harness](runtime-harness.md). It applies
this contract with generated isolated configs, recorded input and checked
freezes and reloads. For a manual run, start with the [qualified isolated frontend](#isolated-corrected-frontend)
and its exact launch/configuration requirements, then follow the
[frame-bounded input protocol](#frame-bounded-native-input). The earlier wrapper
and baseline-binary findings below remain historical constraints; they do not
describe every build or an active emulator session.

## Boundary

- Keep runtime payloads under ignored `local-data/` paths.
- Do not stage emulator binaries, libretro cores, ROMs, saves, savestates,
  screenshots, logs, memory dumps, or cloned reference repos.
- Commit only derived runtime contracts, command behavior, hashes/provenance
  metadata, and analysis notes that do not contain raw game payloads.

## Shared command contract and original DS setup

The original DS probe used an isolated config and one managed
RetroArch app instance with the melonDS DS core. Later qualified runs use separate
owned SNES and DS processes. The automation surface is
RetroArch's network command interface, not OS keyboard input.

Confirmed commands:

- `PING` replies with command availability.
- `GET_STATUS` reports play state, core, content basename, CRC32, and a counter.
  The default counter includes paused redraws; it is not an emulated-frame count.
- `SET_PAUSE ON` pauses explicitly; `STEP_FRAME N` requests a bounded core run.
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

## Frame-bounded native input

The September 27 investigation verified this protocol with RetroArch agent binary
SHA-256 `e0a19338a576bbedbfc175bd7bad41017bcf10d6a89906c10fcde7a1e81a127f`
and melonDS DS core
`74ba0dcd5f79a8ae9f91f091d53145dc09e72e1dc298721f763ea1df073d43a2`.
The [timing evidence](../../data/runtime_input_timing_evidence.json) records the
local report, inputs and limits. Newer source supports options absent from the
installed binary; do not assume `--start-paused` is available.

Use an owned process, port and ignored directory. Start with fast forward OFF,
or disable the single activation recorded for that process. Do not guess its
state by toggling repeatedly. Send commands sequentially:

1. `SET_PAUSE ON`; require the `SET_PAUSE PAUSED` reply.
2. `SET_INPUT_PORT 0 MASK`; require its acknowledgement.
3. `STEP_FRAME N`; require its acknowledgement.
4. Poll `GET_STATUS` until the state is `PAUSED`, with a bounded timeout.
5. `CLEAR_INPUT_PORT 0`; require its acknowledgement.

The step reply acknowledges the request, not completion. Keep input asserted
until PAUSED. Mask `0` advances without input; right is `128`, left `64`, A `256`,
B `1`, and X `512`. For example, mask `128` with `STEP_FRAME 30` holds right for
30 requested core frames. Use short steps near interactions. On a timeout or
command failure, explicitly pause and clear input before investigating.

The shared [Python client](../../src/saveconv/core/retroarch.py) implements that
sequence for port zero. Use it only against a task-owned local process with fast
forward already OFF:

```python
from saveconv.core.retroarch import RetroArchClient

client = RetroArchClient(port=55375)  # Select the port owned by this runtime task.
result = client.step(mask=128, frames=30, timeout=10)
```

The client requires exact command acknowledgements, then a fresh
`GET_STATUS PAUSED ...` reply before clearing input and returning success.
`SET_PAUSE PAUSED` is not a status reply. It uses a separate connected UDP socket
for each exchange, bounds requests and completion polling, and never retries a
frame request whose execution is uncertain. Failure triggers independent bounded
pause/clear attempts and reports any unacknowledged cleanup. The completion
timeout starts after the step acknowledgement; setup and cleanup have their own
command timeouts.

The protocol has no request IDs or fast-forward query. Keep one runtime owner,
record its fast-forward state, and do not share the command port with other
clients concurrently. The returned status counter is preserved as diagnostic
text; the client does not interpret it as elapsed core frames or prove that the
intended cartridge save was loaded. Capture gameplay and normal reload evidence
separately.

With capped fast forward active, the installed runloop can return through its
frame-limit sleep path before decrementing the step countdown. Stepping can
therefore exceed the requested interval. Installed disassembly confirms this
ordering. With fast forward OFF, repeated 60/120-frame trials completed in about
1.07/2.00 seconds, opposite 30-frame inputs produced visible movement, and 3,600
requested frames advanced the visible menu clock from 00:10 to 00:11. This is
coarse gameplay corroboration, not a cycle-level timing proof.

The prior slow status-counter behavior was not reproduced with either tested
configuration. No causal vsync or frameskip remedy was established. These
observations supersede interpreting the default status counter as game FPS.
They do not establish converted-save correctness.

Require fresh screenshot artifacts for visual claims. Preserve normal saves and
fresh-process reload evidence separately from navigation attempts. At completion,
clear input, stop only the owned runtime, wait for exit, and verify the owned
caffeinate process and command port are released.

### Native-run responsiveness limit

The later [fair milestone record](../../data/fair_milestone_native_controls.json)
includes a DS control timeout during lower-canyon battle results on macOS 27.0.
A two-second stack sample found the main thread waiting in the AppKit event loop;
it did not demonstrate a core deadlock. Installed observer disassembly shows that
fast-forward-OFF on macOS 15+ omits one explicit run-loop wakeup, consistent with
an event/display wakeup hypothesis. The trigger remains unproven. Targeted
activation did not recover control, and the final normal save/reload was not
completed. The earlier slow-counter observation remains a separate unresolved
incident.

Bound command waits and record missing acknowledgements. If pause or input-clear
commands cannot be acknowledged, do not claim they succeeded. Preserve the last
verified normal save and failure evidence, then stop only the owned runtime.
Successful short frame-step trials do not establish unattended long-run reliability.

### Isolated corrected frontend

The September 28 [build comparison](../../data/runtime_control_reliability_evidence.json)
qualifies a separate local frontend for fast-forward-OFF native runs. It does not
replace the shared installation or establish prevention of the historical stall.
Both baseline and candidates were built from source commit
`159dac03a846d3b119402fe021c2f91e4b24e2d7` in ignored directories.

Command-enabled Cocoa self-wake alone doubled observed speed to about 120 fps.
Enabling the existing VRR limiter restored pacing but exposed the countdown
early-return bug described above. The qualified candidate combines that wakeup
with moving the unchanged frame countdown before the limiter's possible return.
Its binary SHA-256 is
`31936a0bfc3a2b35343331b6b1567e06af2e6c305a05c2f5dc2d83796dc8bab4`.

This build requires `--start-paused` to activate the core-frame counter and
**exactly one** `vrr_runloop_enable = "true"` entry in the private config. Appending
that entry after an existing false value did not activate pacing. Without the
launch flag, the status counter still reports video callbacks. Record the actual
executable hash, command line and effective config for each process.

With these settings, DS requests of 1, 60, 120 and 600 frames advanced exactly
those counts; 600 took about 10.1 seconds. A ten-second pause advanced no frames.
A deliberately short completion deadline triggered acknowledged pause and input
clear, and later steps succeeded. Ordinary DS save loading and movement were
observed. A separate SNES fresh reload also completed exactly 600 frames in
10.07 seconds and matched all ten captured save/RAM regions.

Keep fast forward OFF. Commands sent while paused did not actually enable it,
so the attempted fast-forward test supplies no FF-on qualification. Minimized
window behavior and prevention of the original intermittent stall remain
unverified. Adopt only in owned isolated runs at an ordinary-save restart;
continue collecting gameplay and fresh-process reload evidence separately.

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

A future Linux runner could support batch validation once a sequence is
command-driven. No Linux runner is qualified by this report. Such a runner
would need RetroArch or another libretro frontend with:

- an isolated ignored runtime tree,
- muted audio,
- a command interface,
- internal screenshots,
- save flushing,
- core memory reads.

The Mac remains useful for visual debugging and discovering sequences. A Linux
runner would need its own control, pacing, save/reload and core qualification
before running acceptance experiments. If the host is headless, run under a virtual display or
another graphics setup compatible with the melonDS DS OpenGL requirement, then
copy back only derived results.
