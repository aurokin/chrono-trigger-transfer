# NDS ROM Static Analysis — Historical Investigation

> This note retains earlier search methods, addresses, and dead ends. Its
> discovery priorities and claims about missing ARM9 bindings are historical.
> HP/MP, EXP, growth baselines, and battle fields now have newer evidence in
> [character validation](../implementation/character-fidelity-validation.md).
> Learned-tech, TP, and magic-gate bindings are recorded in the
> [static evidence manifest](../../data/character_runtime_static_evidence.json);
> the old `0x1F`-byte tech description below is not the complete mask layout.
> Use the [mapping matrix](../overview/mapping-matrix.md) for write ownership and
> the [implementation plan](../implementation/implementation-plan.md) for active work.

This is the highest-leverage non-manual research stream. One careful session
can resolve MP, EXP, era/world semantics, story/event flags, and several
still-unexplained byte-pair questions in a single pass.

## Scope

Statically reverse-engineer the DS save serialize/deserialize code in the
ARM9 binary of the NDS ROM this repo already owns, then use that code to
derive the full DS save layout for every field family currently classified
as `unknown` or `candidate`.

## Current Status

Stream 1 is now past pure ARM9 anchor hunting.

A first decompressed-overlay pass under `local-data/rom-analysis/nds/` has
already produced direct references into the AR-derived save-backed RAM band:

- `overlay_9.bin.decomp`
  - `FUN_02122C80` reads `0x02073214`
  - `FUN_021232E4` reads `0x020731F9`, reads `0x0207450E..0x02074510`, and
    writes one logical `0x7D`-byte region spanning `0x0207450E..0x0207458A`
  - `FUN_02132FEC` also reads `0x020731F9`
- `overlay_12.bin.decomp`
  - `FUN_021216E0` reads `0x0207321C`
  - `FUN_02122898` reads `0x02073214`
  - `FUN_0214FD18` reads `0x020731FC` and `0x020745C8`, gating six menu
    option ids through bits `0x01..0x20` and remapping missing ones to
    fallback id `0x5D`
- full overlay sweep additions
  - `overlay_6.bin.decomp` (`cEnding`)
    - `FUN_02122EAC` and `FUN_021233F4` both re-copy the same `0x7D` block
      rooted at `0x0207450E` and write `0x02073219` as a literal `1`
    - `FUN_021247FC` and `FUN_02124B38` write `0x0207321C`
    - `FUN_02124B38` also clears `0x02073219` back to `0`
  - `overlay_16.bin.decomp` (`cFieldMenu`, `cWorldMenu`)
    - `FUN_02198698` and `FUN_0219C588` write `0x0207321C`
    - `FUN_0219CFEC` both reads and writes `0x020745C8`, setting bits `0x01`,
      `0x02`, and `0x08`
  - `overlay_0.bin.decomp` (`cFieldMenuAccess`)
    - `FUN_020FD8AC` writes `0x0207321C`

This changes the next-pass priority:

- `overlay_9.bin.decomp` is now the best current Stream 1 binding target
- `overlay_6.bin.decomp` is now the best new write-side target because it
  pairs `0x0207450E` block handling with literal-`1` `0x02073219` updates
- `overlay_16.bin.decomp` is now the best `0x020745C8` ownership target and
  currently supplies the only recovered writer in the full imported overlay set
- `overlay_12.bin.decomp` remains the best companion target for slot-state and
  save-menu consumers
- raw compressed overlays should no longer be treated as evidence
- the ARM9 revisit still does not expose a credible save-commit routine for
  these anchors; the currently productive branch is still overlay-first
- a first runtime cross-check path now exists through the melonDS 1.1 AppImage
  GDB stub, but title-screen samples must be treated carefully because they
  can still be pre-slot-load UI state rather than live save-backed data

## New Cross-Check

The first runtime-plus-corpus bridge is now usable and partly confirmed by a
normal post-load melonDS DS cartridge-save sample.

Starting point:

- `0x020731FC` is already bound to DS `money` at `slot+0x0D44`
- `0x020731FC - 0x0207291C = 0x08E0`
- that implies a provisional bridge from recovered `ram_band_local` offsets to
  slot-local offsets through:
  - `slot_local ~= 0x0464 + ram_band_local`

Useful provisional consequences from current recovered anchors:

| RAM anchor | `ram_band_local` | Provisional slot-local candidate | Current signal |
|---|---:|---:|---|
| `0x020731F9` | `+0x08DD` | `+0x0D41` | early fixtures differ from advanced saves |
| `0x0207450E` | `+0x1BF2` | `+0x2056` | early fixtures are zero-heavy, advanced saves are populated |
| `0x020745C8` | `+0x1CAC` | `+0x2110` | early fixtures are `0x00`, advanced / NG+ fixtures saturate to `0xFF` |

Current evidence behind those candidates:

- a post-load runtime sample confirms `slot+0x0D44 -> 0x020731FC` for money
  with `u32le` value `6274`
- the same sample confirms exact-copy character/status, inventory, and name
  regions under the bridge rooted at `slot+0x0464 -> 0x0207291C`
- the same sample does **not** confirm a verbatim extras / unlock copy:
  `slot+0x2110 = 0xFF` while runtime `0x020745C8 = 0x07`
- controlled early fixtures and the Reddit raw save have `slot+0x2110 = 0x00`
- high-completion, NG+, and extras-heavy public saves currently cluster at
  `slot+0x2110 = 0xFF`
- empty placeholder slots in the Reddit save show `slot+0x2110 = 0x2E`, which
  means blank-slot garbage must not be confused with real progression state
- controlled early fixtures have a zero-heavy prefix at `slot+0x2056`, while
  advanced public saves show stable nonzero patterns there

Important boundary:

- this is still an inference from one confirmed money anchor plus recovered
  `ram_band_local` offsets
- the melonDS title-screen runtime samples did not yet show `money` or the
  `0x020745C8` byte populated in RAM, which strongly suggests that screen is a
  pre-load consumer state and not yet the right point for final RAM-to-slot
  confirmation
- these candidates are now strong enough to guide further corpus diffs and
  runtime checks, but not yet strong enough for repo-owned field promotion

## Questions Closed By This Stream If Successful

- MP location was resolved by [runtime checks](../implementation/runtime-mapping-corrections.md); investigate consumers only when needed to explain gameplay behavior.
- EXP `+0x1C` and next-level countdown `+0x3A` are mapped; see [character validation](../implementation/character-fidelity-validation.md).
- Base/current accuracy, evasion, and combat caches are mapped; validate their behavior after cross-version equipment and level changes.
- What encoding and bit width does the era/world indicator use?
- Where do DS story/event flags live and what are their widths?
- What is the meaning of the adjacent metadata at `0x0D5C` and `0x0D70`?
- What are the exact DS name-buffer termination and padding rules?

## Primary Input

- `local-data/roms/Chrono Trigger (USA) (En,Fr) [NDS].nds` (already on disk,
  gitignored, and the same ROM the DS saves in our corpus were produced
  against).

## Supporting Inputs

- [data/confirmed_ds_offsets.json](../../data/confirmed_ds_offsets.json)
  as ground truth for anchoring the disassembly.
- [docs/reference/file-format-ds.md](../reference/file-format-ds.md)
  for the current DS format model.
- [docs/research/action-replay-codes.md](action-replay-codes.md)
  for named RAM anchors recovered from public US-region AR listings.
- [docs/implementation/reverse-engineering-scoreboard.md](../implementation/reverse-engineering-scoreboard.md)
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

## Recommended Execution Order

Treat Stream 1 as three short deliverable-oriented passes rather than one long
open-ended reverse-engineering session.

### Pass A: Reproducible setup and serializer discovery

Objective:
- get a reproducible unpacked ROM workspace
- identify the outer save routine and at least one internal serializer helper

Required outputs:
- `local-data/rom-analysis/nds/notes/setup.md`
- `local-data/rom-analysis/nds/notes/save-routine-candidates.md`
- bookmarked Ghidra locations for slot-base math, slot stride, and SRAM writes

Success condition:
- one candidate save-entry function is identified with strong evidence

### Pass B: Bind known anchors first

Objective:
- use already-known save semantics and AR anchor addresses to bind concrete
  slot-local offsets before chasing unknown fields

Required outputs:
- `local-data/rom-analysis/nds/notes/anchor-bindings.md`
- one table of `(named effect, RAM source, destination slot-local offset,
  copy width, Ghidra address)`

Success condition:
- at least three of these families are concretely bound:
  - money
  - character block
  - one inventory category or inventory super-block
  - tech flags
  - bestiary
  - extra modes

Current foothold:

- bestiary / extras-adjacent save-band ranges now have direct recovered
  overlay-9 read/write provenance
- the public AR widths for extras and bestiary now look like named slices
  inside one larger recovered block rooted at `0x0207450E`
- ending overlay code now reuses that same larger block and pairs it with
  `0x02073219` literal-`1` writes
- slot-local `+0x2800` math is now visible in decompressed overlay code
- slot-state bytes near `0x020731F9`, `0x020731FC`, `0x02073214`, and
  `0x0207321C` now have direct recovered read sites
- `0x0207321C` and `0x020745C8` now also have direct recovered write sites
- `0x02073219` is no longer well-modeled as a one-way latch:
  ending-overlay work now shows both set-to-`1` and clear-to-`0` paths, which
  makes it a better fit for mutable ending/menu control state
- newly imported overlays `1`, `4`, `5`, `7`, `8`, `10`, `11`, `15`, `17`,
  and `18` produced no additional exact refs to `0x020745C8` or `0x02073219`
- the first provisional slot-local bridge now points at:
  - `0x020731F9 -> slot+0x0D41`
  - `0x0207450E -> slot+0x2056`
  - `0x020745C8 -> slot+0x2110`
- current corpus behavior at those inferred slot offsets is consistent with:
  - `slot+0x0D41` as a progression / state gate byte
  - `slot+0x2056..` as an extras / ending-adjacent block
  - `slot+0x2110` as a saturating unlock-bit byte with early `0x00` vs mature
    `0xFF` states
- inside the inferred `slot+0x2056..0x20D2` block, the staged public ending
  saves now suggest sparse internal hotspots rather than broad whole-block
  churn, especially around:
  - `slot+0x2056..0x205D`
  - `slot+0x206C..0x2070`
  - `slot+0x207A..0x2082`
  - `slot+0x209D..0x20A7`
- Capstone-backed overlay-9 writeback recovery now sharpens that larger block
  into seven concrete internal segments under the same provisional bridge:
  - `slot+0x2056..0x2057` : 2 bytes
  - `slot+0x2058..0x205B` : 4 bytes
  - `slot+0x205C..0x2064` : 9 bytes
  - `slot+0x2065..0x2073` : 15 bytes
  - `slot+0x2074..0x209F` : 44 bytes
  - `slot+0x20A0..0x20A2` : 3 bytes
  - `slot+0x20A3..0x20D2` : 48 bytes
- the late hotspot near `slot+0x20A4..0x20A7` is structurally interesting
  because the AR-labeled bestiary slice would begin at about `slot+0x20A3`
  under the same provisional bridge, so part of the sparse late differentiation
  now lines up with the start of the inferred bestiary / monster-album region
- the staged ending-save sequence now aligns to those segment boundaries:
  the early `18485.s1 -> 18485.s2 -> 18485.s3` jumps mainly hit the leading
  `2 + 4 + 9` bytes, the middle `15`- and `44`-byte segments carry most of the
  intermediate churn, the `3`-byte bridge first moves at `18486.s2`, and the
  clearest late-only bytes land inside the inferred bestiary-side segment at
  `slot+0x20A4..0x20A7`
- in that same staged sequence, `slot+0x2110` saturates too early to explain
  the late differences, while `slot+0x0D41` behaves like a coarser gate than
  the finer-grained `slot+0x2056` substructure
- the first DS / Steam cross-corpus pass now strengthens `slot+0x0D41`:
  DS `0x0D41` shares the mask-like values `0xC0`, `0xE8`, `0xF8`, `0xFC`,
  and `0xFE` with Steam `0x0B18`. See
  [ds-steam-gate-alignment.md](ds-steam-gate-alignment.md).
- the bridge should currently stay narrow:
  do not extend it yet to `0x02073219` or `0x0207321C`, because deeper overlay
  work now shows both bytes behaving like mutable selector/control state rather
  than stable payload mirrored into the late save band

### Pass C: Expand from anchors into unknown families

Objective:
- walk outward from the bound serializer stores to close the remaining
  scoreboard questions

Required outputs:
- `local-data/rom-analysis/nds/notes/derived-ds-layout.md`
- `local-data/rom-analysis/nds/notes/open-questions-disposition.md`

Success condition:
- every current `candidate` or `unknown` family is classified as:
  - derived strongly enough for promotion work
  - derived but still requiring controlled-fixture corroboration
  - not resolvable from static ROM analysis alone

## First Session Checklist

If time is tight, this is the minimum viable first pass:

1. Unpack the US ROM and verify ARM9 decompression state.
2. Load ARM9 at `0x02000000` in Ghidra.
3. Search for:
   - `0x2800`
   - `0x28`
   - `0x020731FC`
   - `0x02073127`
   - `0x0207291C`
4. Bookmark any function that references both save-slot math and SRAM-write
   machinery.
5. Confirm at least one direct path from a known RAM source into a destination
   buffer derived from slot index and slot stride.
6. Write down candidate destination offsets even if the surrounding function is
   not fully understood yet.

If the first session ends without a credible serializer candidate, stop and
record the dead-end search paths before continuing. The goal is to avoid
repeating the same blind triage next time.

## Search Priority

Use this order. It favors easiest-to-recognize signatures first.

1. Money at `0x020731FC`
   Reason: small, named, and likely written as a direct word store.
2. Tech flags at `0x02073127` for `0x1F` bytes
   Reason: distinctive bounded memcpy.
3. Character block at `0x0207291C` with `0x60` stride
   Reason: can bind the whole status family quickly.
4. Bestiary at `0x0207455B` for `0x25` bytes
   Reason: distinctive bounded memcpy in a different region.
5. Extra modes at `0x0207450E` for `0x72` bytes
   Reason: another distinctive bounded block near the end of the save-backed band.
6. Inventory bases starting at `0x02072BC4`
   Reason: more verbose to untangle, but high value once the save routine is found.
7. NG+ at `0x02073219`
   Reason: useful semantic check once the serializer path is already located.

Priority adjustment after the decompressed-overlay pass:

1. `FUN_021232E4` in `overlay_9.bin.decomp`
   Reason: first recovered function with direct reads and writes inside
   `0x0207450E..0x0207455C`.
2. `FUN_02122EAC` and `FUN_021233F4` in `overlay_6.bin.decomp`
   Reason: both reuse the same `0x7D` block rooted at `0x0207450E` and write
   `0x02073219` as a literal `1`.
3. `FUN_0219CFEC` in `overlay_16.bin.decomp`
   Reason: first recovered function that both reads and writes `0x020745C8`,
   and the only recovered writer in the full imported overlay set so far.
4. `FUN_02122C80` and `FUN_02132FEC` in `overlay_9.bin.decomp`
   Reason: direct reads from `0x02073214` and `0x020731F9`.
5. `FUN_0214FD18` in `overlay_12.bin.decomp`
   Reason: direct reads from `0x020731FC` and `0x020745C8`, plus the first
   recovered consumer-side mapping from `0x020745C8` bits to menu option ids.
6. ARM9 startup/backup branch (`FUN_02000800`, `FUN_02000BCC`)
   Reason: still relevant for serializer entry and backup plumbing, but no
   longer the only productive branch.

## Evidence Capture Format

For every derived field or block, record the same five things:

- Ghidra function name or temporary label
- instruction address
- RAM source address or source-struct provenance
- destination slot-local offset and width
- confidence note

Example row shape:

| Family | Ghidra addr | Source | Destination | Width | Confidence | Notes |
|---|---|---|---|---|---|---|
| Money | `FUN_xxxxxxxx+0xYY` | `0x020731FC` | `slot+0x0D44` | `u32` | high | direct store, matches current parser |

Using one uniform table format matters because Phase 4 promotion will be much
faster if the evidence is already normalized.

## Promotion Batches

Do not wait for the full layout to be solved before promoting anything.

Recommended promotion order:

1. Corroboration batch
   - money
   - save count if derived
   - currently confirmed status block fields
   - currently confirmed timer/map/position fields
   Goal: prove the serializer path and strengthen existing truth.
2. High-value unknown batch
   - MP
   - EXP disposition
   - stat-adjacent unknown pairs
   Goal: close CT-011.
3. Progression batch
   - era/world field
   - story/event-heavy regions
   - adjacent metadata like `0x0D5C` / `0x0D70`
   Goal: improve CT-012 and template-compatibility reasoning.

This sequencing keeps the first ROM-analysis pass useful even if the
story/event surface remains messy.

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
5. Use the AR anchor set as source-address searches, especially:
   - `0x02073127` (`0x1F`-byte techs-learned block)
   - `0x020731FC` (money)
   - `0x02073219` (NG+ flag)
   - `0x0207450E` (`0x72`-byte extra-modes block)
   - `0x0207455B` (`0x25`-byte bestiary block)
   - `0x0207291C` (`0x60`-stride character block)
   - `0x02072BC4` and following category bases (inventory)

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
- Arena, Dimensional Vortex and Lost Sanctum state have no SNES analogue.
  Cat Food does have an SNES counterpart at slot `0x662`; the earlier DS-only
  claim is superseded by the [fair-history audit](../implementation/fair-history-validation.md).
  Its target value remains preserved until household-state coupling is established.
- DS Enhanced may use an in-memory compressed or encrypted intermediate
  form. If so, the serialize routine will not be a clean memcpy and Phase 3
  will need to decode the transform before field offsets are meaningful.

## Definition Of Done

This stream is complete when every open question listed above has either:

- a ROM-derived offset plus a passing promotion gate, or
- an explicit "not resolvable from static ROM analysis alone" note with a
  follow-up pointer to Stream 2, Stream 3, Stream 4, or to a controlled
  fixture family.
