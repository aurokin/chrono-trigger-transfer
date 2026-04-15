# Steam Save Decryption Plan

This is the active working plan for Chrono Trigger Steam save analysis.

## Questions To Answer

1. Where exactly does the Steam build store its save set on disk?
2. Which files are required for one valid save slot and which are global, both
   in the archived corpus and in a fresh live save folder?
3. What remains inside the decrypted slot payload: plain structs, compressed
   blocks, serialization framing, checksums, or sub-record tables?
4. What role does `key.save_%02d` play, and under what circumstances does the
   live game emit it?
5. Does the decrypted payload contain a DS-like logical layout, a transformed
   DS layout, or a separate Steam-native structure?
6. Can the format be round-tripped safely enough to support future inspection
   or conversion work?

## Current Closure Before Phase Work

These points are now closed enough to plan around:

- the archived Steam slot corpus is real and usable
- the outer save-file crypto is not a blocker anymore
- `ChronoMod`'s executable-derived key schedule decrypts archived slot files
  and `meta.bin`
- the decrypted slot payload is structured and not random
- `meta.bin` decrypts to metadata with a `slotInfos` JSON-like prefix

Open blockers have moved inward from "how do we decrypt this?" to "what is the
inner save layout and how does the live save folder behave?"

## Autonomous Execution Mode

When running this stream autonomously for a long pass, prefer sustained forward
progress over stopping at the first hard unknown.

Working posture:

- keep a running queue of confirmed findings, candidate findings, and blockers
- finish the current low-risk branch before switching to a harder one
- prefer harvesting three more narrow structural clues over pausing on one deep
  unresolved semantic question
- write down blocker evidence as soon as it is clear, then move to the next
  productive branch
- only consolidate blockers at the end of the pass unless a blocker would make
  the rest of the pass misleading

The objective is to maximize completed evidence collection per session, not to
force premature closure on the hardest open question.

## Blocker Deferral Policy

Default rule:

- defer blockers until the end of the autonomous pass

Do **not** stop the pass just because one of these remains unresolved:

- exact semantics of one candidate byte or small record field
- `common.bin` still lacking a clean text anchor
- `key.save_%02d` still absent from the archived corpus
- one suspected character/progression band failing to map cleanly on the first
  try
- live-save generation being temporarily unavailable while archive-only work
  remains

Instead:

1. record the blocker precisely
2. classify it as `archive-only blocker`, `live-save blocker`, or
   `semantic blocker`
3. continue with the next highest-yield independent task

Only stop early when:

- a missing prerequisite would invalidate the rest of the planned work
- a result appears inconsistent enough that continued analysis would likely
  amplify a bad assumption
- legal, environment, or data-integrity constraints make the next steps unsafe

## Long-Run Autonomous Work Queue

The preferred long autonomous pass order is:

1. Stabilize and extend local tooling.
   Add or improve scripts that make decryption, diffing, and corpus-wide scans
   repeatable.
2. Exhaust archive-only structure extraction.
   Keep mining the decrypted archive for stable offsets, repeated windows,
   metadata sidecars, text regions, and compact id tables.
3. Compare recovered Steam structures against DS and SNES anchors.
   Use existing DS/SNES knowledge to test whether candidate Steam windows look
   character-like, inventory-like, timer-like, or progression-like.
4. Expand documentation while the evidence is fresh.
   Write short field-map and candidate-structure notes as soon as a repeated
   pattern becomes stable enough to survive a second pass.
5. Revisit live-save and executable-specific blockers near the end.
   Only after archive-only work is saturated should the pass swing back to live
   save discovery, `key.save_%02d`, or deeper save-write tracing.
6. Close with one blocker ledger.
   End the pass with a compact list of what remains blocked, what was learned
   anyway, and the next highest-yield restart point.

## Preferred Parallelism Inside The Pass

These branches can proceed independently and should not block one another:

- archive-wide decrypted slot comparisons
- `meta.bin` cleanup and tail classification
- `common.bin` triage
- candidate-band mapping against DS/SNES structures
- executable save-path tracing
- live-save folder discovery

If one branch stalls, switch to another branch instead of ending the session.

## Phase 0: Archive Inventory And Decrypt Baseline

- Record the archived Steam corpus as a first-class evidence set:
  - 44 slot `.bin` files
  - shared `common.bin`
  - shared `meta.bin`
- Preserve per-file sizes, hashes, and decryptability notes for the archive.
- Produce one repo-local note or script path that reproduces decryption against
  the archived corpus.
- Confirm the Windows save-path conventions used by this build under Proton /
  Steam Cloud.
- Produce the first local live save set by creating a new game and saving once.
- Archive the untouched live-save folder under `local-data/` with provenance
  notes.
- Record file sizes, timestamps, and per-file hashes for the live folder,
  including `key.save_%02d` if present.

Exit criteria:

- the archived corpus has a documented decrypt path
- one complete live save-set snapshot exists
- every file in the archived and live save folders is classified as
  slot-specific or shared

## Phase 1: Controlled Save Diffs

- Capture minimal-delta save sets:
  - save immediately after first live save
  - change only party leader name if possible
  - save after a tiny resource delta if possible
  - save into a second slot without other changes
- Diff each file pair independently both before and after decryption, and
  record:
  - bytes changed
  - whether changes cluster by block size
  - whether `key.save_%02d` changes track `save_%02d.bin`
  - whether `common.bin` / `meta.bin` behave like global indexes
  - whether decrypted `meta.bin` mirrors live slot timestamps or occupancy
  - whether decrypted slot payloads expose stable text or obvious record tables

Exit criteria:

- a first inner block-structure hypothesis exists
- we know whether slot edits affect one file or several coordinated files

## Phase 2: Static Analysis

- Trace save/load code in the Steam executable with emphasis on:
  - file open paths for `save_%02d.bin`, `key.save_%02d`, `common.bin`,
    `meta.bin`
  - classes or functions adjacent to `CloudSave`, `SaveMetaDataManager`,
    `BinaryDeserializer`, and `saveLoadEvent`
  - constants and transforms adjacent to save-read / save-write code
- Confirm whether save reads directly reuse the `ChronoMod`-visible crypto path
  or a sibling routine with the same key schedule.
- Compare the save-path logic against
  [ChronoCrypto.cpp](/home/auro/code/chrono_trigger_transfer/local-data/references/ChronoMod/ChronoCrypto.cpp)
  to identify exactly which parts of resource crypto and save crypto are shared
  and which are save-specific.

Exit criteria:

- at least one concrete save-read/write code path is identified
- the post-decrypt integrity/serialization hypothesis is backed by code
  evidence

## Phase 3: Inner Format Recovery

- Attempt minimal tooling to:
  - normalize decrypted slot payloads into stable binary dumps
  - detect compression, serialization framing, checksums, or sub-record tables
  - identify DS-like anchors, text regions, metadata tables, and candidate
    per-character or per-inventory regions
  - parse decrypted `meta.bin` cleanly and classify any trailing binary region
  - determine whether `common.bin` uses the same outer decrypt path and whether
    it contains structured shared state
- Keep experimental scripts under `local-data/` until the format is stable.

Exit criteria:

- either one slot parses into meaningful field groups
- or the blocker is narrowed to one specific post-decrypt structure step

## Phase 4: Cross-Reference Against DS And SNES

- Once inner Steam field groups are recovered, compare them against:
  - DS slot layout and confirmed offsets
  - SNES-owned canonical fields already in the repo
- Use the archived chapter-labeled Steam saves as a progression-side alignment
  aid when comparing field movement across the corpus.
- Promote only field families that cross-verify cleanly.

Exit criteria:

- Steam becomes a usable corroboration corpus
- or the stream is honestly scoped down to archival / future-target value only

## Immediate Next Actions

- Write down the repo-local decryption result for the archived Steam corpus.
- Locate the actual live save folder under the current Steam/Proton setup.
- Create the first local Steam save set and snapshot/hash every file.
- Confirm whether live saves emit `key.save_%02d`.
- Diff the first and second live saves after one minimal gameplay change.
- Start field-mapping the decrypted slot payload against known DS/SNES anchors.

## End-Of-Pass Deliverable Shape

An autonomous pass should try to finish with:

- at least one new reusable local script or workflow
- at least one new repo-owned findings note
- one narrowed candidate structure or field family
- one explicit blocker ledger collected at the end rather than interrupting the
  middle of the pass

## Local Reference Set

- Game install:
  [Chrono Trigger.exe](/home/auro/.var/app/com.valvesoftware.Steam/.local/share/Steam/steamapps/common/Chrono%20Trigger/Chrono%20Trigger.exe)
- Steam modding reference:
  [local-data/references/ChronoMod](/home/auro/code/chrono_trigger_transfer/local-data/references/ChronoMod)
- Existing Chrono Trigger save references:
  [local-data/references/mcred-chrono-trigger-save-editor](/home/auro/code/chrono_trigger_transfer/local-data/references/mcred-chrono-trigger-save-editor)
  and
  [local-data/references/desukuran-sav3edit](/home/auro/code/chrono_trigger_transfer/local-data/references/desukuran-sav3edit)

## Promotion Rules

- Treat every Steam finding as provisional until it cross-checks against either
  controlled save diffs or executable code paths.
- Promote field families one at a time, not as a bulk “Steam solved it” claim.
- Preserve the current shipping default unless a promoted finding changes a
  documented implementation contract.
