# Stream 1: NDS ROM Static Analysis

This is the highest-leverage non-manual research stream. One careful session
can resolve MP, EXP, era/world semantics, story/event flags, and several
still-unexplained byte-pair questions in a single pass.

## Scope

Statically reverse-engineer the DS save serialize/deserialize code in the
ARM9 binary of the NDS ROM this repo already owns, then use that code to
derive the full DS save layout for every field family currently classified
as `unknown` or `candidate`.

## Questions Closed By This Stream If Successful

- Where is DS `current_mp` inside the 96-byte character block?
- Is EXP at `+0x1C` the whole field, or paired with a level-progress word?
- What are bytes `+0x16/+0x17` and `+0x48/+0x49` in the character block?
- What encoding and bit width does the era/world indicator use?
- Where do DS story/event flags live and what are their widths?
- What is the meaning of the adjacent metadata at `0x0D5C` and `0x0D70`?
- What are the exact DS name-buffer termination and padding rules?

## Primary Input

- `local-data/roms/Chrono Trigger (USA) (En,Fr) [NDS].nds` (already on disk,
  gitignored, and the same ROM the DS saves in our corpus were produced
  against).

## Supporting Inputs

- [data/confirmed_ds_offsets.json](/home/auro/code/chrono_trigger_transfer/data/confirmed_ds_offsets.json)
  as ground truth for anchoring the disassembly.
- [docs/reference/file-format-ds.md](/home/auro/code/chrono_trigger_transfer/docs/reference/file-format-ds.md)
  for the current DS format model.
- [docs/implementation/reverse-engineering-scoreboard.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/reverse-engineering-scoreboard.md)
  for the open-question list this stream is trying to shrink.

## Required Tooling

- `ndstool` (NDS ROM unpacker) from
  `github.com/devkitPro/ndstool`, or the Python `ndspy` library
  (`pip install ndspy`).
- ARM9 BLZ decompressor (newer `ndstool` handles this, or stand-alone `blz`).
- Ghidra 11.x or newer (free, from the NSA release page). Alternative:
  radare2 with ARM mode, but Ghidra's decompiler is significantly faster for
  unfamiliar ARM9 code.
- Optional: `no$gba` or `melonDS` with a debugger for runtime cross-checking
  of derived offsets — still not "manual playtesting" because the check is
  against save-write state, not gameplay.

## Working Directory

All extracted artifacts live under `local-data/rom-analysis/nds/`
(gitignored). Suggested subfolders:

- `unpacked/` — ndstool output (arm9.bin, arm7.bin, overlays, filesystem)
- `disasm/` — Ghidra project and exported listings
- `strings/` — extracted strings tables for triage
- `notes/` — short working notes per session

Nothing under this path is committed. Promoted findings flow back to this
file and eventually to `data/confirmed_ds_offsets.json`.

## Phase Plan

### Phase 1: Unpack And Triage

Goal: a decompressed ARM9 binary loaded into Ghidra and a string dump
suitable for anchor searches.

Steps:
1. Unpack the ROM with
   `ndstool -x "<rom>.nds" -9 arm9.bin -7 arm7.bin -y overlays -d filesystem`.
2. Decompress ARM9 if BLZ-compressed.
3. Extract strings (`strings -a -n 4` or `ndspy`'s string extractor).
4. Identify anchors in the binary:
   - DS save magic bytes `98 ba dc fe`
   - Shift_JIS format string `フォーマット済みファイルデータ`
   - numeric constants `0x2800` (slot stride) and `0x28` (visible-slot base)
   - slot-count constant `3`
5. Load ARM9 into Ghidra as ARM little-endian at base `0x02000000` for the
   main code region.

Exit criteria:
- Ghidra project is reproducible from the unpacked binary.
- Anchor strings and constants are located and bookmarked.

### Phase 2: Locate The Save Routine

Goal: find the outer function responsible for serializing one save slot into
the DS SRAM image.

Method:
1. From the format-string anchor, cross-reference callers of the routine
   that writes that string. Expect a single "format slot" or "reset slot"
   helper.
2. From the slot-stride constant `0x2800` and the base `0x28`, locate
   functions that compute slot offsets.
3. Find AUXSPI write call sites. DS SRAM write typically goes through one
   of:
   - BIOS SWI 0x3E/0x3F, or
   - direct writes to card SPI registers at `0x040001A0..0x040001A8`.
4. Walk back from those call sites to find the outer save-commit routine.

Exit criteria:
- One function in the ARM9 binary is identified as the slot-serialize entry
  point.
- The function's layout (struct pointer argument, destination buffer, slot
  stride) is matched against the anchor constants.

### Phase 3: Derive The Field Layout

Goal: a concrete offset map for every field the serialize routine writes,
annotated with width and semantic group.

Method:
1. From the save routine, follow every store instruction into the
   destination buffer in order.
2. For each store, record:
   - destination offset (slot-local),
   - width (byte/half/word),
   - source register provenance (what struct field or intermediate).
3. Compare each derived offset against `data/confirmed_ds_offsets.json`.
   Mismatches are either a bug in the existing offsets or a fresh finding.
4. For unnamed struct fields, use surrounding context (adjacent fields,
   names of sibling accessors or debug symbols) to assign a provisional
   semantic group.

Exit criteria:
- A complete derived offset map is written to
  `local-data/rom-analysis/nds/notes/derived-ds-layout.md`.
- Every currently-confirmed DS offset is corroborated or explicitly flagged
  as divergent.
- Every currently-`unknown` field in the scoreboard has either a derived
  offset or an explicit "not present in the serialize routine" note.

### Phase 4: Promotion

Goal: move corroborated findings into shipping truth through the existing
promotion gate.

Method:
1. For each new finding, write a controlled-reproduction test: start from a
   real DS save, assert our parser extracts the value the ROM would have
   stored for that offset, and that writing a new value reparses correctly.
2. Update `data/confirmed_ds_offsets.json`, the relevant validation doc
   under `docs/implementation/`, and the DS adapter code.
3. Update the reverse-engineering scoreboard to move the field from
   `candidate`/`unknown` to `confirmed`.

Exit criteria:
- Each promoted field has a test, a machine-readable offset entry, and a
  validation-note update.
- This research doc lists the ROM-derived evidence, including the Ghidra
  address of the relevant store instruction, for auditability.

## Risks

- The ARM9 binary may reuse one generic struct-copy routine for multiple
  save versions, making individual fields hard to isolate without runtime
  tracing. Mitigation: cross-check derived offsets against our existing
  checksum-valid corpus before promotion.
- DS Enhanced edition writes additional DS-only bookkeeping before or after
  the SNES-equivalent fields. Treat any newly found fields as DS-exclusive
  until cross-reference with Stream 2 proves they map back to SNES.
- Some fields (cat food, arena, dimensional vortex, lost sanctum) have no
  SNES analogue. They should still be recorded but stay in the
  representability table as `lossy` or `blocked` for reverse mode.
- DS Enhanced may use an in-memory compressed or encrypted intermediate
  form. If so, the serialize routine will not be a clean memcpy and Phase 3
  will need to decode the transform before field offsets are meaningful.

## Definition Of Done

This stream is complete when every open question listed above has either:

- a ROM-derived offset plus a passing promotion gate, or
- an explicit "not resolvable from static ROM analysis alone" note with a
  follow-up pointer to Stream 2, Stream 3, Stream 4, or to a controlled
  fixture family.
