# Action Replay DS Code Findings — Historical

This completed US-code survey retains its original labels and search seeds.
Those labels are not field semantics: the old six-character and `0x1F`-byte
tech descriptions below are incomplete, and the NG+ label does not establish a
save field. Current character/tech evidence is in
[character validation](../implementation/character-fidelity-validation.md);
DS `0x0D41` has joined-mask evidence in
[progress validation](../implementation/progress-validation.md). “Stream 1”
below refers to the historical [NDS investigation](nds-rom-analysis.md), not
an active parallel work queue. The [research index](README.md) provides navigation.

This stream is now past the planning stage. The initial public-code pass is
complete enough to be useful, and its current value is narrower than the
original hope.

It did **not** surface named story/event setters or era/world toggles for
Chrono Trigger DS. It **did** surface a compact, named save-backed RAM band
that gives Stream 1 concrete anchor addresses for the ARM9 disassembly pass.

## Current Status

- Phase 1 named-code collection: complete
- Phase 2 address bucketing: complete
- Phase 3 Stream 1 handoff: complete
- Story/event semantics from AR codes alone: evidence-poor

This stream remains supporting evidence only. It cannot promote fields into
repo-owned truth without the existing ROM-analysis or controlled-fixture gate.

## Corpus Used

The current local working set lives under `local-data/rom-analysis/ar-codes/`:

- `raw/gamefaqs-mega-list.md`
- `raw/actionreplay-codes-blogspot.md`
- `notes/named-codes.md`
- `notes/address-buckets.md`
- `notes/stream1-handoff.md`

The mined corpus is US-region only:

- Game ID: `YQUE 0B43DC74`
- main sources: GameFAQs mega-list thread, actionreplay-codes.blogspot.com,
  almarsguides.com mirrors, and chaptercheats mirrors

## What This Stream Actually Closed

### 1. The likely save-backed RAM band is narrow

The named save-backed AR codes cluster tightly in:

- `0x0207291C..0x0207455F`

That is about `0x1C44` bytes of live RAM, which is the right order of
magnitude for the meaningful per-slot DS payload we already inspect in raw
saves.

### 2. The named anchor set is useful for Stream 1

These addresses now give the ROM-analysis pass high-value source anchors:

| Named effect | RAM address | Width / shape | Why it matters |
|---|---|---|---|
| Character block base | `0x0207291C` | `0x60` stride × 6 PCs | Can bind the save-side status block copy |
| Inventory super-block | `0x02072BC4` onward | contiguous categories | Can bind inventory-region copies |
| Techs-learned flags | `0x02073127` | `0x1F` bytes | Distinctive memcpy signature |
| Money | `0x020731FC` | `u32` | Distinctive direct store candidate |
| NG+ flag | `0x02073219` | `u8` | Distinctive single-byte store candidate |
| Extra Modes bitmap | `0x0207450E` | `0x72` bytes | Distinctive memcpy signature |
| Monster Album / bestiary | `0x0207455B` | `0x25` bytes | Distinctive memcpy signature |

The character, inventory, and extras anchors are more useful than generic byte
hunting because they come with named effects and bounded widths.

### 3. Story/event AR coverage is weak for this title

The mined public DS AR corpus did **not** turn up named codes for:

- story/event flag setters
- era/world changers
- character-join unlock bits
- key-item grants beyond broad inventory fills

That means this stream should no longer be treated as a likely path to closing
CT-012 story semantics by itself.

## Save-Backed Versus Ephemeral Regions

The useful named codes split into two broad groups:

### Save-backed

- `0x020729xx..0x020745xx`
- character stats
- equipment
- inventory
- money
- NG+
- tech flags
- extra modes
- bestiary

### Clearly ephemeral or engine-patch regions

- `0x021Cxxxx`
  UI scratch, cat food, silver points, save-anywhere toggles
- `0x0211xxxx..0x0213xxxx`
  combat registers and code patches
- `0x0202Cxxx`
  shop-cost patching
- `0x120Fxxxx`
  arena post-battle counters

This is the main negative result worth preserving: not every popular AR code is
pointing at save-backed state, and the `0x021Cxxxx` family in particular should
not be re-chased as if it were a save block.

## Cross-Check Against Current Save Hotspots

The mined RAM addresses do **not** support a single clean flat
`slot_local = ram_address - R` binding across every named effect.

The current interpretation is:

- the save path is probably not a single flat memcpy
- or it copies several subregions with different bases
- or some saved bytes are synthesized rather than copied directly

That still helps Stream 1: it argues for looking for several bounded memcpys or
small direct stores rather than for one giant struct copy that explains the
entire slot body.

## Provisional Slot-Local Bridge

One narrower bridge is now useful even though a repo-wide flat binding is still
not justified.

Starting from the already-confirmed money anchor:

- recovered RAM source `0x020731FC`
- confirmed DS slot-local destination `slot+0x0D44`
- AR band base `0x0207291C`

This yields:

- `0x020731FC - 0x0207291C = 0x08E0`
- provisional bridge `slot_local ~= 0x0464 + ram_band_local`

Current high-value consequences:

| RAM anchor | `ram_band_local` | Provisional slot-local candidate | Current corpus behavior |
|---|---:|---:|---|
| `0x020731F9` | `+0x08DD` | `+0x0D41` | early fixtures differ from advanced saves |
| `0x0207450E` | `+0x1BF2` | `+0x2056` | early fixtures are zero-heavy, advanced fixtures are populated |
| `0x020745C8` | `+0x1CAC` | `+0x2110` | early fixtures cluster at `0x00`, advanced / NG+ fixtures at `0xFF` |

Runtime update:

- a normal melonDS DS cartridge-save load now confirms the money bridge
  directly: `slot+0x0D44` maps to `0x020731FC` with `u32le` value `6274`
- the same post-load sample confirms the character-band base at
  `slot+0x0464 -> 0x0207291C` for exact-copy regions
- the same post-load sample confirms all currently modeled inventory
  categories and name buffers as exact-copy regions under the same bridge
- the extras / unlock region remains non-verbatim in RAM, including
  `slot+0x2110 = 0xFF` versus `0x020745C8 = 0x07` in the loaded fixture

Important boundary:

- the bridge is now confirmed for observed exact-copy regions such as money,
  character/status blocks, inventory, and name buffers
- it is still not strong enough to promote the extras / unlock bytes into owned
  repo truth because runtime RAM there is transformed rather than a flat copy

## Stream 1 Handoff

The current highest-value ROM-analysis searches are:

1. Search for a `0x1F`-byte copy sourced from `0x02073127`.
2. Search for a direct store sourced from `0x020731FC`.
3. Search for a byte store sourced from `0x02073219`.
4. Search for a `0x25`-byte copy sourced from `0x0207455B`.
5. Search for a `0x72`-byte copy sourced from `0x0207450E`.
6. Search for a `0x240`-byte or six-iteration `0x60`-stride character-block
   copy sourced from `0x0207291C`.
7. Search for one large or several per-category inventory copies sourced from
   `0x02072BC4`, `0x02072D80`, `0x02072E38`, `0x02072EE4`, `0x02072FC0`, and
   `0x0207307C`.

The local handoff note already records the reasoning behind those searches:

- `local-data/rom-analysis/ar-codes/notes/stream1-handoff.md`

## Stream 1 Corroboration

The first decompressed-overlay pass has now confirmed that these AR anchors are
not just speculative search seeds.

Recovered overlay-backed references currently include:

| Anchor | Current recovered use | Source |
|---|---|---|
| `0x020731F9` | read, bit-tested | `overlay_9.bin.decomp` `FUN_021232E4`, `FUN_02132FEC` |
| `0x020731FC` | read | `overlay_12.bin.decomp` `FUN_0214FD18`; `overlay_13.bin.decomp` additional rear/wireless-menu consumers |
| `0x02073214` | read | `overlay_9.bin.decomp` `FUN_02122C80`; `overlay_12.bin.decomp` `FUN_02122898` and others; full-sweep consumers also exist in overlays `0`, `2`, `3`, `13`, `14`, and `16` |
| `0x02073219` | write literal `1` in ending-only paths | `overlay_6.bin.decomp` `FUN_02122EAC`, `FUN_021233F4` |
| `0x0207321C` | read and write | `overlay_12.bin.decomp` `FUN_021216E0` reads; `overlay_0.bin.decomp` `FUN_020FD8AC`, `overlay_6.bin.decomp` `FUN_021247FC` / `FUN_02124B38`, and `overlay_16.bin.decomp` `FUN_02198698` / `FUN_0219C588` write |
| `0x0207450E..0x0207458A` | direct read/write block plus update-path reads | `overlay_9.bin.decomp` `FUN_021232E4`; `overlay_6.bin.decomp` `FUN_02122EAC`, `FUN_021233F4` |
| `0x020745C8` | read and written as a bitfield-like byte; current recovered writer sets bits `0x01`, `0x02`, and `0x08`, while the save-menu consumer gates six option ids through bits `0x01..0x20` and remaps missing ones to fallback id `0x5D` | `overlay_12.bin.decomp` `FUN_0214FD18` reads; `overlay_16.bin.decomp` `FUN_0219CFEC` reads and sets bits in place |

The overlay pass also recovered repeated `+0x2800` slot-local offset math,
which is the first trustworthy code-side corroboration of the DS slot stride
used by the existing adapter.

Important nuance:

- the public AR labels `Extra Modes bitmap` (`0x72` bytes at `0x0207450E`) and
  `Monster Album / bestiary` (`0x25` bytes at `0x0207455B`) are still useful
  names
- but recovered overlay code now treats them as overlapping slices inside one
  larger contiguous `0x7D`-byte region rooted at `0x0207450E`
- the current Capstone-backed recovery of `FUN_021232E4` now gives the internal
  split of that `0x7D` region as `2 + 4 + 9 + 15 + 44 + 3 + 48` bytes, with
  the final 48-byte segment beginning exactly at the AR-labeled bestiary anchor
  `0x0207455B`
- overlay `6` now shows that this larger region is not merely displayed by
  menu code; it is actively revisited by ending-related logic that also writes
  the nearby byte at `0x02073219`
- both recovered `0x02073219` stores are hardcoded `1`, which now makes that
  byte look more like a boolean ending/unlock latch than a general-purpose
  counter
- within the imported overlays, `FUN_0219CFEC` is the only recovered writer to
  `0x020745C8`, and it sets bits `0x01`, `0x02`, and `0x08` while consulting
  exact progression thresholds / flags
- `FUN_0214FD18` now gives the consumer-side mapping for that same byte:
  option ids `0x1D`, `0x32`, `0x5C`, `0x4C`, `0x54`, and `0x2C` require bits
  `0x01`, `0x02`, `0x04`, `0x08`, `0x10`, and `0x20` respectively, otherwise
  they fall back to id `0x5D`
- after importing and exact-scanning all 19 decompressed overlays, no
  additional exact refs to `0x020745C8` or `0x02073219` have surfaced beyond
  the currently documented sites

## Current Conclusion

Stream 4 is no longer an open-ended web-mining task.

Its useful outputs are now:

- one narrowed save-backed RAM band
- one named anchor set for Stream 1
- one partially corroborated recovered-anchor set from Stream 1 overlay code
- one negative result: public CT DS AR listings are evidence-poor for
  story/event and era semantics

These findings remain supporting inputs to specific ROM or runtime questions.
No further open-ended AR mining is scheduled, and the labels do not independently
authorize field promotion.
