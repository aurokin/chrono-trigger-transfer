# DS-only history across a SNES leg (M8)

October 17, 2026; updated October 20. Milestone M8 in [project-completion.md](../../plans/project-completion.md).
Code: [`planners/ds_history.py`](../../src/saveconv/games/chrono_trigger/planners/ds_history.py).
Background: [DS-only state research](../research/ds-only-state.md).

## Rule

The DS keeps history the SNES save has no room for. Until now a DS → SNES → DS trip reset it
to the return template's. Now:

- **DS → SNES** captures the source's bytes of each region in the restoration sidecar
  (`canonical.ds_history.<region>`), under every profile.
- **SNES → DS** restores captured state when the sidecar binds (same game, platforms,
  exported slot and lineage) and the profile owns `ds_history` (every DS profile).
  History OR-merges within the captured cycle; cycle-reset regions replace another
  cycle's template bytes. The bound capture's marker overrides campaign initialization.

| Region | Slot range | Merge |
|---|---|---|
| Minimap discovery | `0xD8A..0x2049` | OR within the same cycle; captured bytes across template cycles |
| Visited-area registry | `0x209C..0x20AB` | OR within the same cycle; captured bytes across template cycles |
| Extras unlocks, movies (incl. the derived join bytes `0x20AC`/`0x20AE`) | `0x20AC..0x20B1` | OR |
| Music-request history | `0x20B2..0x20BA` | OR |
| Tech-list registry | `0x20BB..0x20C9` | OR into the derived registry |
| Item registry | `0x20CA..0x20F5` | OR |
| Endings seen, Extras mask | `0x20F6..0x20F8` | OR |
| Bestiary | `0x20F9..0x2128` | OR |
| DS-only event bits (DS dungeon chests `0x021..0x02B`, `0x1FA&09`, `0x1FB`) | events | OR, except `0x1FB` restored exactly |

## DS-only progress (restored exactly)

Progress in DS-only content goes up and down, so admitted captures replace it instead
of ORing it. A bound capture with a marker can restore onto a different-cycle template;
the output adopts the source's captured cycle. A region the source never used is not
captured, so a DS destination keeps its own, as it keeps its own DS-only items.

| Region | Slot bytes | Notes |
|---|---|---|
| Arena of the Ages monster | `0x217C..0x21E7`, `0x21EC..0x21EF` | Species, form, state, wins and losses, nine stat records, training item, abilities, pending prize, training start and end, status message. `0x21E8` is the play-time mirror the converter already writes |
| Arena script bytes | `0x2134..0x2136`, `0x2137&0C` | Egg choice or form, Arena flags, rank, once-flags |
| DS-only areas | `0x2133`, `0x2139..0x215A`, `0x2167` | Stage counter, and flags and counters on the DS-only maps (probably the Lost Sanctum and the Dimensional Vortex) |

Arena training start and end count play-time seconds, so they move by the play time spent
on SNES (the final restored output timer minus the captured one). Scalar clock
restoration runs first, so a saturated SNES clock does not move training times
on an immediate return or on repeated round trips. The script block's other bytes are
unused, scratch or derived (`0x2138`, `0x2166`, and the Blackbird stash `0x216D..0x2178`)
and keep their current rules. `0x2056..0x205D` mirrors a world-map struct that only
scripted warps change; nothing reads it after load, so it stays the template's.

## Why OR is safe

A static scan of the DS ROM found every writer to these regions. In play each one only sets
bits: one-bit setters of the form `(x & ~m) | m`, the bestiary's fixed-mask ORs, and the
minimap's record ORs. The music history is filled with `FF` at the ending, which also only
adds bits. Loading and saving copy the regions unchanged, and no save copies another
save's regions.

The exception is a new cycle: the New Game+ start (ARM9 `0x02029C28`) clears the minimap
and resets the area registry and DS-only progress. The clear-data save does not reset them.
The other history regions carry over. M13 observed `0x1FB=45` at the first game-clear save
and exactly `45` at each New Game+ start (`4F → 45`, clearing bits `0A`).

A **bound sidecar with captured `0x1FB`** supplies the source's own cycle evidence:
the planned marker becomes the captured full byte, including clearing template bits.
Compare its `&45` with the original template's `&45`. Equal cycles keep the usual
history OR and progress replacement. Different cycles restore each captured
`CLEARED_PER_CYCLE` region (minimap, area registry, Arena and DS-area progress) by
replacement, including captured zero bytes; restoration reasons explicitly say the
output adopted the captured cycle. Arena timestamps still use the restored output clock.
This comparison distinguishes first-cycle from marked saves; it is not a unique cycle
number. Native SNES New Game+ resets the play clock; since November 20, 2026 a
first-cycle capture still binds to such a return, and the capture's own latch (the
sidecar story's origin) leaves out the cycle-reset regions and DS-only events whatever
its marker ([New Game+ return](m43-ngplus-return-validation.md)).

Since October 24, 2026 a first-cycle source captures its `00` marker too (hardening review
P1): before, its event region was all zero and omitted, so a return onto a New Game+
template kept that template's cycle and dropped the captured minimap, area registry,
Arena and DS-area progress (native `D3` onto public `22851`: 1,332, 11, 49 and 30 bytes;
now none). One exception: when the returning save holds the New Game+ latch `0x1CF&10`
under a first-cycle capture, New Game+ began on SNES after the capture, so the latch
decides (the M13 rule below) and the capture merges under the guard. Natively the DS
latch appears only with the cycle bits `45`.

Without a captured marker (sidecars written before October 24), the conservative guard
still compares the inferred zero cycle with the planned/template marker before merging
events. Without a bound sidecar, the template and M13 rule below retain their existing
ownership except the M42 automatic unlock bits described below.

Empirical check: in 332 parent → child pairs from emulator sessions (the slot a session
loaded and the slot the game wrote back), no region lost a bit; every region except the
endings bytes gained some.

## SNES New Game+ onto DS (M13 fix)

Without a bound capture of `0x1FB`, the campaign writes `0x1FB=45` when the source
holds `0x1CF&10` and the DS template does not hold all bits of `0x45` in event `0x1FB`. It also initializes every
cycle-reset region:
minimap all zero; area registry `01002000001000800008040800000000`; Arena and DS-area
owned bytes zero except Arena `0x21DB=02`. Unowned bits and the timer mirror stay under
their existing owners. A marked template keeps its cycle bits and receives no cycle reset; M42 derives
its automatic unlock bits separately. Without the source bit, other marker bits
retain template ownership: its absence proves nothing
(`gamefaqs22851_s1` has `1FB=4F` but `1CF&10` clear). When a bound sidecar captures
the marker, its value wins and suppresses this cycle-start derivation, including the
reset-region initialization. Captured state then restores under the cycle rule above.

ROM: `0x02029CE8..0x02029D00` clears the minimap and calls area init `0x0202CBE4`,
whose table `0x0205511C` sets bits 0,21,44,63,75,82,91. The start clears the script block
at `0x02029CCC..0x02029CDC`; common init calls Arena init `0x0204C6F4`, which clears its
record and sets byte `+5F=02`. The marker store at `0x02029D68` replaces the whole byte.
Every owned start byte matches both native M13 saves (`c3-ds` and `c1-ds3`). Span hashes,
save hashes and the CLI comparison are in [the evidence](../../data/ngplus_cycle_evidence.json).
Private outputs: `local-data/runtime-probe/t3-story-20261017/m13/fix-1fb/`.

The fixed CLI output equals native case 3 in `1FB`, `2129`, minimap and area registry.
Of all 512 events, only `060` differs (`00` versus `01`). The subsequent
`m13/fix-1fb-play/result.json` records successful load, Fair interaction, save and fresh
reload, but a title-menu mismatch, traced below.

### Title New Game+ availability (research only)

The title gate is **file-level on both platforms**, outside the selected slot. The
October 19 trace originally added no converter write. The October 25 opt-in
`--unlock-new-game-plus` now grants a narrow `title_unlock` file write and the DS
settings checksum update; default conversions still preserve both gates.
[Operator contract](operator-guide.md#optional-title-new-game-unlock). Raising DS clear count `0xD54`
would not enable the title option. Endings and event `060` retain their existing rules.
ROM spans, hashes, native observations and the 58-save DS corpus check are in
[title evidence](../../data/ngplus_title_evidence.json).

DS title startup (overlay 7 `02122448..021225B8`) reads the file header, then settings
record 4 at absolute `0x7828`, length `0x7D8`; it does not scan adventure slots. After
length, checksum, type and version checks, settings byte `+0x31` (absolute `0x7859`)
selects menu mode 2 when nonzero. Loader `0202DA2C` also copies it to game object
`+0x1191` (`02073219`); title `02124BC0` promotes mode 2 when that byte is `01`.
Menu builder `02127578` includes option 2, New Game+, in mode 2. The last-slot cursor
at settings `+0x34` is separate. Slot `0xD54..0xD55` is a u16 clear count; neither
it, the endings log nor event `060` is read by this gate path.

Native M13 DS clear-data and New Game+ files have global gate `01`; the template
and converted output have `00`. All 58 corpus observations have valid settings
checksums: 39 first-cycle rows have gate `00`, 19 New Game+ rows have `01`.
SNES title readers `C2E7F9`, `C2E75D` and `C2E66D` instead test global SRAM
`$30:7FE2` (raw `0x1FE2`) for nonzero; `$30:7FE0` supplies the slot cursor separately.
Native case 2 changes only `0x1FE2: 00→FF` after the ending, relative to its frozen
pre-Lavos SRAM. New Game+ init `FFFBB9` writes event `1CF=10`, so that source bit
proves at least one clear, without identifying an ending or an exact DS count.

The existing reverse `outputs/c1-ngplus-back.srm` carries `1CF&10` but preserves
global gate `00`, so its SNES title also lacks New Game+. Re-converting case 2 into
`m13/fix-title/converted.sav` preserves every byte outside the selected DS slot and
equals the prior played output exactly. No new boot was run: the converter is
unchanged, and existing `fix-1fb-play` title screenshots show the missing option
against the native control. The optional flag supplies the explicit ownership
extension; these earlier observations describe conversions with the flag omitted.

### Event 060 (research only)

This is a shared startup/title control byte, with a platform difference at New Game+
start. SNES init `C295BB` clears the events; script `17` explicitly writes `060=00` at
`+DA`. DS common init `02029BBC` clears it, then the New Game+ dispatcher `0202FCCC`
writes `01`; the load dispatcher `0202FD2C` also writes `01` when the current map is 0.
Both ROMs read it in load script `17` (SNES `+3C`, DS `+37`) and title/attract scripts
`45`/`46` (SNES `+50`, DS `+4C`). It is not DS-only content or campaign route progress.
A future qualified startup/title derivation should own the target value; forcing `01`
throughout New Game+ is not justified. This fix leaves its existing source transport;
later gameplay effects were not tested. Listings are under the private output directory.

## Evidence

- **Unit and direction tests:**
  - [`test_ds_history.py`](../../tests/games/chrono_trigger/planners/test_ds_history.py)
    covers capture, merge into the template and planned writes, exact marker restoration,
    replacement across template cycles and the legacy no-marker guard.
  - [`test_sidecar_roundtrip.py`](../../tests/games/chrono_trigger/directions/test_sidecar_roundtrip.py)
    sends a bestiary bit through a serialized sidecar and back.
  - [`test_ngplus_cycle.py`](../../tests/games/chrono_trigger/test_ngplus_cycle.py)
    checks every cycle-start region against both native M13 saves; synthetic campaign
    and history tests cover preservation, both latch states, M13/capture precedence and
    same-cycle merging. The native `gamefaqs22851_s1 → fair_pre SNES → fair_pre DS`
    regression checks every owned cycle-reset byte against the original DS slot.
- **Historical pre-fix public save round trip:** the GameFAQs DS save `18486` (a New Game+
  cycle save) went to
  SNES and back onto a first-cycle native DS template at `6C`. Every region except the
  minimap and area registry equals the original ORed with the template. The minimap and area
  registry stayed the template's under the original template-marker guard. The M13
  planned-marker guard still lost this state when the SNES latch was clear; M17 round 2
  replaces that decision with bound source-cycle evidence. Onto a same-cycle template
  (GameFAQs `18484` slot 1, also New Game+), the minimap and area registry merged: 642 and 23
  bits came back.

- **M17 round 2 native cross-template return:** `gamefaqs22851_s1 → fair_pre SNES →
  fair_pre DS`, no intervening play, now restores marker `4F` and every captured minimap,
  area-registry, Arena and DS-area byte exactly. Previously 1,529/13/49/31 owned bytes
  differed respectively, with species `3→0` and area stage `2→0`. The original-template
  control remains exact. Probe outputs: `local-data/runtime-probe/m17-fixes2/`.
- **Arena round trip:** the GameFAQs DS save `22851` slot 1 holds a monster mid-training
  (start 113747, end 114347, play time 113770). Sent to SNES and back onto `18490` slot 3
  (same cycle, no monster), every Arena and DS-area byte equals the source's, the training
  times included.
- **How the regions were found:** a static analysis of the DS serializer, the Arena code
  (overlay 13, map `0x29B`) and every DS script (a decoder that aligns 99.8% of script
  bytes), checked against 736 distinct DS slots and 350 emulator parent → child pairs.

## Not covered

- No new gameplay was run for these M17 fixes; earlier M14 gameplay evidence remains
  in `data/playthrough_results.json`.
- The meaning of individual Lost Sanctum and Vortex bytes is not decoded; they are restored
  as a unit.
- `0x2137` bit 7 (Blackbird confiscation active) stays the template's; the DS game set it
  itself on load in both Blackbird smoke sessions.
- M13 crossed the ending and New Game+ on both platforms. Case 1 and native case 3
  agree in all 512 New Game+ events; case 2 exposed the missing DS marker after the
  SNES leg. The original DS sidecar refused that leg after SNES New Game+ reset the
  timer until November 20, 2026; it now binds and matches native case 3's DS-only state
  ([New Game+ return](m43-ngplus-return-validation.md)). Later converted New Game+
  progression remains unplayed.
  Evidence: `local-data/runtime-probe/t3-story-20261017/m13/result.json`.

## M42 first-trip gate derivation (November 15, 2026)

Without a bound marker capture, campaign SNES → DS sets `1FB&0A` to `0A`
when the source holds shared Black Omen emergence flag `0CC&02`, otherwise zero.
Other marker bits retain the template/M13 rule; a bound capture still wins exactly.
This changes automatic gate availability, not DS chest or quest completion.
The native corpus agrees at every point. A played converted D3 control changes
`1FB:00→0A` during the emergence scene without advancing the story counter,
which rules out a counter-D5 threshold. See [M42 evidence](m42-dsgates-validation.md).
The exact DS engine setter sites remain unlocated; this is runtime and corpus
qualification, not a completed static classification of every DS-only bit.
