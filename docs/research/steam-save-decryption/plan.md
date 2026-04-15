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
