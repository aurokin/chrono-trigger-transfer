# Steam Save Decryption Plan

This is the active working plan for Chrono Trigger Steam save analysis.

## Questions To Answer

1. Where exactly does the Steam build store its save set on disk?
2. Which files are required for one valid save slot and which are global?
3. Are `save_%02d.bin` files encrypted, checksummed, serialized, or layered?
4. What role does `key.save_%02d` play?
5. Does the save payload contain a DS-like logical layout, a transformed DS
   layout, or a separate Steam-native structure?
6. Can the format be round-tripped safely enough to support future inspection
   or conversion work?

## Phase 0: Baseline Inventory

- Confirm the Windows save-path conventions used by this build under Proton /
  Steam Cloud.
- Produce the first local save set by creating a new game and saving once.
- Archive the untouched first-save folder under `local-data/` with provenance
  notes.
- Record file sizes, timestamps, and per-file hashes for:
  `save_%02d.bin`, `key.save_%02d`, `common.bin`, `meta.bin`, and any cloud
  metadata neighbors.

Exit criteria:

- one complete local save-set snapshot exists
- every file in the save folder is classified as slot-specific or shared

## Phase 1: Controlled Save Diffs

- Capture minimal-delta save sets:
  - save immediately after first save
  - change only party leader name if possible
  - save after a tiny resource delta if possible
  - save into a second slot without other changes
- Diff each file pair independently and record:
  - bytes changed
  - whether changes cluster by block size
  - whether `key.save_%02d` changes track `save_%02d.bin`
  - whether `common.bin` / `meta.bin` behave like global indexes

Exit criteria:

- a first block-structure hypothesis exists
- we know whether slot edits affect one file or several coordinated files

## Phase 2: Static Analysis

- Trace save/load code in the Steam executable with emphasis on:
  - file open paths for `save_%02d.bin`, `key.save_%02d`, `common.bin`,
    `meta.bin`
  - classes or functions adjacent to `CloudSave`, `SaveMetaDataManager`,
    `BinaryDeserializer`, and `saveLoadEvent`
  - constants and transforms adjacent to save-read / save-write code
- Compare the save-path logic against
  [ChronoCrypto.cpp](/home/auro/code/chrono_trigger_transfer/local-data/references/ChronoMod/ChronoCrypto.cpp)
  to test whether resource crypto and save crypto share a family resemblance.

Exit criteria:

- at least one concrete save-read/write code path is identified
- the strongest crypto/integrity hypothesis is backed by code evidence

## Phase 3: Format Recovery

- Attempt minimal tooling to:
  - strip or validate any outer header
  - test known transforms against `save_%02d.bin`
  - detect compression, serialization framing, or block chaining
  - identify whether decrypted output contains DS-like anchors, text, or
    obvious structured fields
- Keep experimental scripts under `local-data/` until the format is stable.

Exit criteria:

- either one slot decrypts/parses into meaningful structure
- or the blocker is narrowed to one specific missing key/transform step

## Phase 4: Cross-Reference Against DS And SNES

- Once any structured Steam layer is recovered, compare it against:
  - DS slot layout and confirmed offsets
  - SNES-owned canonical fields already in the repo
- Promote only field families that cross-verify cleanly.

Exit criteria:

- Steam becomes a usable corroboration corpus
- or the stream is honestly scoped down to archival / future-target value only

## Immediate Next Actions

- Create the first local Steam save set.
- Locate the actual save folder under the current Steam/Proton setup.
- Snapshot the folder and hash every file.
- Diff the first and second save after one minimal gameplay change.
- Inspect `ChronoMod` crypto routines for reusable helper logic and constants.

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
