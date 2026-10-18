# NDS ROM Static Analysis — Historical Investigation

This retains the earlier overlay investigation, recovered addresses and search
limits. Its then-open character and story questions have newer evidence in
[character validation](../implementation/character-fidelity-validation.md),
[progress validation](../implementation/progress-validation.md) and
[rescue evidence](../implementation/rescue-progression-evidence.md). Learned
tech/TP/magic bindings are in the
[static evidence manifest](../../data/character_runtime_static_evidence.json).
The old `0x1F`-byte tech label is not the complete mask layout.

Use the [mapping matrix](../overview/mapping-matrix.md) for current ownership
and the [roadmap](../overview/roadmap.md) for active work. “Current” and
“next-pass” in the retained observations below describe the investigation at
that time. Repeated phase plans and completed discovery checklists have been
removed; reusable methods live in
[controlled research methods](../implementation/reverse-engineering-plan.md).

## Evidence boundary

The original investigation searched ARM9 and decompressed overlays for serializer,
loader and consumer bindings. It established useful overlay references and
bounded RAM mirrors. It did not establish a complete slot layout, full event
semantics or a uniform RAM-to-save copy.

## Recorded overlay findings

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

## Recorded runtime cross-check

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

## Primary Input

- `local-data/roms/Chrono Trigger (USA) (En,Fr) [NDS].nds` (historical local input;
  ROM identity must be checked against each evidence manifest).

## Supporting Inputs

- [data/confirmed_ds_offsets.json](../../data/confirmed_ds_offsets.json)
  as the confirmed offset register for anchoring the disassembly.
- [docs/reference/file-format-ds.md](../reference/file-format-ds.md)
  for the current DS format model.
- [docs/research/action-replay-codes.md](action-replay-codes.md)
  for named RAM anchors recovered from public US-region AR listings.
- [docs/implementation/reverse-engineering-scoreboard.md](../implementation/reverse-engineering-scoreboard.md)
  for the current field-family evidence boundary.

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

## Additional recovered observations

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
- the early DS / Steam cross-corpus pass found a correlation at `slot+0x0D41`:
  DS `0x0D41` shares the mask-like values `0xC0`, `0xE8`, `0xF8`, `0xFC`,
  and `0xFE` with Steam `0x0B18`. See
  [ds-steam-gate-alignment.md](ds-steam-gate-alignment.md).
- the bridge should currently stay narrow:
  do not extend it yet to `0x02073219` or `0x0207321C`, because deeper overlay
  work now shows both bytes behaving like mutable selector/control state rather
  than stable payload mirrored into the late save band

## Retained search limits

The early ARM9 startup/backup searches (`FUN_02000800`, `FUN_02000BCC`) did not
then establish a serializer for every anchor. Title-screen RAM was not a
substitute for a fully loaded slot. Compressed-overlay bytes were not valid
instruction evidence until decompressed. These constraints explain the move
to overlay consumers and controlled post-load samples.

The later joined-mask evidence supersedes the coarse gate interpretation of
DS `0x0D41`. The extras/unlock region still does not follow a uniform verbatim
RAM mirror. Secondary location state now travels with the campaign profiles;
DS-only systems and ending metadata follow the
[DS-only history](../implementation/ds-history-validation.md) rules.

Cat Food has a shared SNES counterpart; its former DS-only classification was
wrong. The campaign profiles carry it with the event buffer; the `*.default`
profiles preserve it. Separate cat/candy-history and Silver
Points capabilities have their own [evidence](../implementation/fair-history-validation.md).
Do not infer household or ending compatibility from the old overlay survey.

For a new trace, record input hashes, exact instruction addresses, RAM source,
slot-local destination, width and consumer behavior. Confirm semantics with
independent expected values and the normal promotion gate, rather than merely
writing bytes and reparsing them with the same adapter.
