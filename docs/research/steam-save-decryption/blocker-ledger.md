# Steam Save Blocker Ledger

Historical archive evidence; this stream is deferred. Start with the
[Steam research summary](README.md) for its current boundary and the
[restart protocol](plan.md) only if this work is selected again. Local paths,
“current” observations and proposed next steps below refer to the recorded
pass, not a fresh check of this machine.

This ledger records the end of the earlier archive-first pass. It records the
remaining blockers after continuing past the low-risk archive work instead of
stopping on the first unresolved question.

Blockers are grouped using the categories defined in
[plan.md](plan.md).

## Archive-Only Blockers

### `common.bin` remains underdetermined

What is known:

- the same outer decrypt path works on `common.bin`
- the decrypted payload is only 34 bytes long
- there is no second archived sample, clean text anchor, or obvious JSON-like
  framing

Why it remains blocked:

- one tiny sample is not enough to distinguish shared gameplay state from
  support metadata
- there is no live-save comparison yet

Current safe posture:

- keep `common.bin` classified as a decrypted but semantically unresolved
  shared sidecar

### `meta.bin` is only partially classified

What is known:

- after outer decryption it begins with a JSON-like `slotInfos` payload
- the readable prefix is long enough to parse as metadata
- trailing non-JSON bytes still remain

Why it remains blocked:

- the slot-to-file mapping inside the archived corpus is still not proven
- the trailing bytes have not been tied to a checksum, counter, or footer rule

Current safe posture:

- treat `meta.bin` as metadata-sidecar evidence, not as solved container
  semantics

## Semantic Blockers

### The `7 * 0x58` record table is structural, not yet semantic

What is now strong:

- there is a fixed seven-record table at `0x0433` with stride `0x58`
- six record positions have fully stable tail dwords across the 44-slot archive
- the table shape is consistent with repeated entity records

Why it remains blocked:

- no field inside the table is yet mapped to a confirmed DS or SNES field
- the record order is not yet proven against party order or roster order
- record `6` changes differently enough that its exact role is still open

Current safe posture:

- use "candidate character-like entity table" as the working label
- do not promote field ownership from this table yet

### The packed region at `0x0B10` is not semantically closed

What is now strong:

- the region resolves into an 8-byte vector plus packed words
- the vector is dominated by low ids and `0x80`-prefixed values
- adjacent words behave like compact masks/counters rather than text spillover

Why it remains blocked:

- active-party vs recruitment vs availability semantics are not separated yet
- the two progression-sensitive words in the middle remain unclassified

Current safe posture:

- use "roster/availability-adjacent packed region" as the working label
- avoid calling individual bytes party ids or recruitment flags without live
  corroboration

### Localized outlier handling still needs a clean contract

What is known:

- `X12_dreamsepilogue.bin` stores the vehicle-name slot as multibyte localized
  text
- that shift contaminates nearby packed-word interpretation if it is not
  excluded explicitly

Why it remains blocked:

- the exact Steam text encoding contract for the full name table is not yet
  documented

Current safe posture:

- keep `X12_dreamsepilogue.bin` as an explicit outlier when validating packed
  structures near `0x0B10`

## Live-Save Blockers

### No live Steam save set was acquired during the recorded pass

What was checked:

- the Proton prefix exists at
  `/home/auro/.var/app/com.valvesoftware.Steam/.local/share/Steam/steamapps/compatdata/613830/`
- likely Windows search roots inside that prefix exist but are still empty:
  - `pfx/drive_c/users/steamuser/Documents`
  - `pfx/drive_c/users/steamuser/Saved Games`
  - `pfx/drive_c/users/steamuser/AppData/Local`
  - `pfx/drive_c/users/steamuser/AppData/LocalLow`
  - `pfx/drive_c/users/steamuser/AppData/Roaming`
- no `save_*.bin`, `meta.bin`, `common.bin`, or `key.save_*` files are present
  anywhere under the current Proton prefix or Steam userdata tree

Why it remains blocked:

- the game has never been saved locally on this machine
- without a live save, the true on-disk save path remains inferential

Current safe posture:

- treat the Proton prefix as the confirmed environment root
- treat the exact save-file folder as unresolved pending the first local save

### `key.save_%02d` behavior is still unobserved

What is known:

- the executable references `key.save_%02d`
- the archived save corpus does not include those files
- the local machine does not currently have any live save files

Why it remains blocked:

- there is no generated save set to inspect
- no save-write path has been observed dynamically yet

Current safe posture:

- keep `key.save_%02d` as an explicit live-save blocker, not an archive-only
  mystery

## Highest-Yield Restart Point

When this stream resumes, the best next step is still:

1. generate one real local Steam save
2. snapshot every emitted file in the live save folder
3. check whether the live save reproduces the `7 * 0x58` record table and the
   `0x0B10` packed region exactly as seen in the archive
4. resolve whether `key.save_%02d` is emitted at all

Until that happens, the archive-only work is no longer blocked on outer
decryption. It is blocked on semantic confirmation.
