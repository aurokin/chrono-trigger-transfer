# Reverse-Engineering Scoreboard

This note is the Phase 0 output for the reverse-engineering program.

It turns the current archive and validation notes into one working scoreboard:

- what is already confirmed
- what remains only a candidate
- what is still unknown
- which artifacts are active evidence versus supporting context

This file is intentionally execution-oriented. It should be easier to use as a
day-to-day tracker than the broader archive notes under `local-data/`.

Use [archive-corpus-summary.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/archive-corpus-summary.md)
as the aggregate readout for corpus-level local-data tooling output.

## Status Legend

- `confirmed`: strong enough for repo-owned documentation and current behavior
- `candidate`: plausible mapping or boundary exists, but evidence is still too weak for promotion
- `unknown`: no candidate is strong enough to guide writes or implementation

Separate rule:

- `confirmed` here does not automatically mean write-safe
- some fields are confirmed on read but still preserve-target on write

## Field-Family Scoreboard

| Family | State | Current boundary | Primary evidence | Next action |
|---|---|---|---|---|
| DS `char_id` in status block | `confirmed` | Stable read-side sanity marker only; not write-owned | `status-block-validation.md`, `ct-011-ct-012-corpus-matrix.md` | Keep as parse validation only |
| DS HP / level / base-current stats / equipment | `confirmed` | Owned by current default SNES -> DS profile | `status-block-validation.md`, `ds-stat-block-analysis.md` | No reverse-engineering needed beyond regression coverage |
| DS current MP field | `unknown` | No viable field candidate in current corpus | `status-block-validation.md`, `status-mp-archive-pass.md`, `ct-011-mp-candidate-hunt.md` | Controlled `status-mp` fixture or runtime probing |
| DS EXP field at `+0x1C` | `candidate` | Plausible field, but frozen as preserve-target for the current shipping scope | `status-block-validation.md`, `status-exp-archive-pass.md`, `ct-011-ct-012-corpus-matrix.md`, `ds-stat-block-analysis.md` | Revisit only with a controlled fixture or a stronger DS level-curve model |
| DS stat-adjacent bytes `+0x16/+0x17` and `+0x48/+0x49` | `candidate` | Strongly related, not semantically closed, not write-owned | `status-block-validation.md`, `ct-011-ct-012-corpus-matrix.md`, `ds-stat-block-analysis.md` | Controlled status fixture focused on one stat-changing action |
| DS timer at `0x0D4C` and mirror at `0x21E8` | `confirmed` | Read-safe and write-owned today | `progress-validation.md`, `ds-location-analysis.md` | No new reverse-engineering needed unless reverse mode needs mirror policy |
| DS map/location at `0x0428` | `confirmed` | Read-safe, preserve-target on writes | `progress-validation.md`, `ds-location-analysis.md` | Keep preserved until era/story semantics are split cleanly |
| DS packed position at `0x042A` | `confirmed` | Read-safe, preserve-target on writes | `progress-validation.md`, `ds-location-analysis.md` | Keep preserved until safe-spawn/write rules are justified |
| DS era/world candidate at `0x204A` | `candidate` | Informative but unstable; map `474` still spans era `2` and `3` | `progress-validation.md`, `ct-011-ct-012-corpus-matrix.md`, `ds-location-analysis.md` | Cleaner progression fixtures with map and story held steadier |
| DS story/event-heavy regions | `candidate` | Hotspot regions narrowed, semantics still unmapped; AR mining plus decompressed overlay work now attribute several save-band anchors (`0x020731F9`, `0x020731FC`, `0x02073214`, `0x02073219`, `0x0207321C`, a larger recovered `0x0207450E..0x0207458A` block, and `0x020745C8`). Current strongest direct update leads are ending and field/world-menu flows: `0x02073219` now looks like a boolean ending/unlock latch candidate, while `0x020745C8` now has one recovered field/world-menu writer and one recovered save-menu consumer that gates six option ids through bits `0x01..0x20`, with no additional exact refs after the full 19-overlay import sweep. A new provisional slot-local bridge from the confirmed money anchor now points at `0x020731F9 -> slot+0x0D41`, `0x0207450E -> slot+0x2056`, and `0x020745C8 -> slot+0x2110`; Capstone-backed recovery now splits the inferred `slot+0x2056..0x20D2` block into `2 + 4 + 9 + 15 + 44 + 3 + 48` byte families, and the clearest late-only staged-save changes now land inside the final inferred bestiary-side segment at `slot+0x20A4..0x20A7`, but there are still no direct story setters | `ct-012-story-hotspots.md`, `ds-binary-diff-summary.md`, `progress-map-vs-story-archive-pass.md`, `progress-map-vs-story-controlled-fixture.md`, `docs/research/action-replay-codes.md`, `docs/research/nds-rom-analysis.md` | Capture the first controlled `progress-map-vs-story` pairs |
| DS adjacent metadata near party/resource region | `candidate` | Timer solved; `0x0D5C` / `0x0D70` and tail changes still unresolved | `open-questions-and-experiments.md`, existing contaminated pairs | Controlled `party-region-metadata` fixture family |
| DS name-buffer payload width | `confirmed` | Current code safely writes visible 10-byte Shift_JIS payload only | `mapping-matrix.md`, `open-questions-and-experiments.md` | Keep current boundary until full stride semantics are closed |
| DS name-buffer termination/padding/tail bytes | `candidate` | Tail bytes preserved; semantics not fully proven | `open-questions-and-experiments.md` | Controlled `names-padding` fixture family |
| DS bytes outside visible slot region | `candidate` | Preserve exactly; little semantic closure beyond known timer mirror | `open-questions-and-experiments.md` | Only investigate when a concrete hypothesis exists |
| DS-only systems for reverse mode | `candidate` | Representability classes are documented, the minimal reverse writer exists for the MVP surface only, and reverse reports now call out blocked/lossy non-owned groups more explicitly | `future/ds-to-snes-plan.md`, `mapping-matrix.md`, `reverse-representability.md` | Keep reverse work on the current MVP scope until wider semantics are justified |

## Archive-Only Conclusions

These are the main conclusions the current archive already supports without new
fixtures:

- DS `current_mp` is still `unknown`; the current corpus does not yield a credible field candidate and archive-only hunting is now exhausted.
- DS EXP behaves like a real field, but the current corpus is too noisy for safe ownership; it is now frozen as preserve-target for the current shipping scope.
- DS map and packed position are strong enough for read-side promotion.
- DS era/world remains only a candidate because map `474` still appears with conflicting era values.
- Current public progression pairs are useful for hotspot narrowing, but not clean enough to isolate story/event semantics.
- AR mining narrows the likely save-backed RAM band to `0x0207291C..0x0207455F` and gives Stream 1 named anchors for money, NG+, extras, bestiary, inventory, and the character block.
- The expanded decompressed-overlay sweep now directly attributes several of those anchors in recovered code, especially a larger combined region rooted at `0x0207450E`, literal-`1` ending-driven writes at `0x02073219`, mutable slot-state writes at `0x0207321C`, and a writable feature-bit byte at `0x020745C8` with one recovered field/world-menu writer, but still does not yield direct story/event or era setters.
- A new provisional slot-local bridge derived from the confirmed `money` anchor now makes three late-band candidates materially stronger: `0x020731F9 -> slot+0x0D41`, `0x0207450E -> slot+0x2056`, and `0x020745C8 -> slot+0x2110`. Current corpus behavior at those candidates cleanly separates early fixtures from advanced / NG+ saves, and the recovered `0x0207450E..0x0207458A` branch now resolves into `2 + 4 + 9 + 15 + 44 + 3 + 48` byte subranges with the clearest late-only diffs landing in the final inferred bestiary-side segment, but it still stops short of write-safe semantic promotion.
- The first DS / Steam alignment pass strengthens `slot+0x0D41` specifically:
  DS `0x0D41` and Steam `0x0B18` share the mask-like values `0xC0`,
  `0xE8`, `0xF8`, `0xFC`, and `0xFE`. The Steam byte behaves like a coarse
  story ladder, while DS `0x0D41` is mixed with adjacent bytes `0x0D5C` /
  `0x0D70`, map/era state, and template family. Treat `0x0D41` as a
  candidate template-selection / runtime-probe signal, not as a write-owned
  story field.
- Name-buffer tail semantics and party-region-adjacent metadata still require controlled fixtures rather than more archive speculation.
- The Steam `.bin` archive is no longer blocked on speculative crypto: the
  executable-derived `ChronoMod` key schedule decrypts the archived slot corpus
  and `meta.bin`, so Steam is now a real supporting cross-reference corpus for
  later progression and field-layout comparison. The remaining Steam blocker is
  inner layout mapping, not first-pass decryption.

For the corpus-level command output behind those conclusions, see
[archive-corpus-summary.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/archive-corpus-summary.md).

## Immediate Controlled-Fixture Queue

These are the first fixture families that are still on the critical path after
archive-only triage:

1. `progress-map-vs-story`
   Reason: progression compatibility remains the biggest product blocker.
2. `status-mp`
   Reason: MP is still the largest hard gap inside the DS status block.
3. `names-padding`
   Reason: closes one lingering low-risk write-boundary question cleanly.
4. `party-region-metadata`
   Reason: resolves adjacent unknowns only after higher-value semantic work.

Deferred unless product goals change:

- `status-exp`
  Reason: ownership is no longer on the current critical path after the explicit preserve-target freeze.

## Active Archive Working Set

These are the artifacts that should stay in the active loop for the next pass.

### Active DS fixtures

- `saves/dethguild-ct.sav`
- `saves/reddit-drastic-ct.sav`
- `saves/gbatemp-jp-ct.trimmed.sav`
- `saves/gamefaqs/chrono-trigger.18484.raw.sav`
- `saves/gamefaqs/chrono-trigger.18485.raw.sav`
- `saves/gamefaqs/chrono-trigger.18486.raw.sav`
- `saves/gamefaqs/chrono-trigger.18490.raw.sav`
- `saves/gamefaqs/chrono-trigger.18311.trimmed.sav`
- `saves/gamefaqs/chrono-trigger.18394.trimmed.sav`
- `saves/gamefaqs/chrono-trigger.22851.trimmed.sav`

### Active archive notes

- `archive-usage-plan.md`
- `ct-011-ct-012-corpus-matrix.md`
- `ct-011-mp-candidate-hunt.md`
- `ct-012-story-hotspots.md`
- `ds-stat-block-analysis.md`
- `ds-location-analysis.md`

### Promote-next notes

- `ds-binary-diff-summary.md`

Reason:
- still worth mining for narrower CT-012 hotspot guidance

## Supporting Or Archival Context

These artifacts stay preserved, but should not drive the next experiment pass.

### Supporting only

- raw GameFAQs containers when a trimmed/raw working copy already exists
- `rom-analysis/ar-codes/notes/named-codes.md`
- `rom-analysis/ar-codes/notes/address-buckets.md`
- `rom-analysis/ar-codes/notes/stream1-handoff.md`
- `chrono_trigger_desmume.ds1`
- `chrono_trigger_desmume_flash_extracted.bin`
- Steam save corpus after outer decryption
- `save-inventory.md`
- `tools-and-references.md`
- `phase2-conversion/item-crosswalk.json`

### Archival only

- `phase2-conversion/v2-converter-summary.md`

## Reverse MVP Readiness Snapshot

If the team started DS -> SNES work today, the honest first write surface would
still be:

- character names
- Epoch name
- gold
- save count
- active party
- play time

The following should remain explicitly non-owned until the scoreboard changes:

- DS-only extras and side-content state
- story/event flags
- precise map/position transfer
- unresolved status fields such as MP
- EXP unless a stronger ownership case is made

## Phase 0 Exit Status

Phase 0 is now complete enough to guide work:

- the archive has a smaller active working set
- the live field families are classified as `confirmed`, `candidate`, or `unknown`
- the first controlled-fixture queue is explicit
- the current archive-only conclusions are recorded in one repo-owned place

The next step is Phase 1 archive-only hypothesis testing against the active
working set, followed by controlled fixtures only where the scoreboard still
shows `candidate` or `unknown`.

Phase 1 archive-only status now includes:

- `progress-map-vs-story`: archive pass complete
- `status-mp`: archive pass complete
- `status-exp`: archive pass complete

The next best non-manual work is:

- use `slot+0x0D41` and the early `slot+0x2056` segment fingerprints as
  template-selection research inputs only, preserving the full late block from
  the chosen DS template
- widen reverse dry-run coverage only after report-first MVP usage is stable
- keep refreshing the corpus summary as new inspect and compare reports land
