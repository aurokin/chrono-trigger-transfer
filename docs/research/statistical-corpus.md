# Stream 3: Statistical Corpus Analysis

The existing DS corpus is called "archive-exhausted" for several field
families, but that claim is based on pairwise compare methodology. Corpus-
level statistical methods have not yet been applied and can still narrow
candidate regions without new fixtures.

This stream runs in parallel with Stream 1 and does not depend on ROM
analysis progress.

## Scope

Apply variance, entropy, mutual-information, and clustering analyses to the
25 checksum-valid DS slots in the current corpus to isolate candidate byte
ranges for unresolved field families.

Also add a write-and-reparse fuzzer that uses our own DS adapter to
establish field decodability from a purely read-side perspective.

## Questions This Stream Can Narrow

- Which byte positions correlate strongly with known fields (timer, level,
  map) and are therefore likely derived from or adjacent to them?
- Which byte positions are low-entropy structural state versus high-entropy
  per-save state?
- Can the corpus be clustered into progression bands in a way that
  isolates bytes differing between bands (candidate story-flag regions)?
- Which still-unexplained byte positions are actually decodable by our own
  parser when mutated?

This stream cannot by itself promote a field to `confirmed`. Its job is to
hand Stream 1 and future controlled-fixture work a narrower search space.

## Inputs

- Checksum-valid DS slot bytes extracted from the active archive working
  set listed in
  [reverse-engineering-scoreboard.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/reverse-engineering-scoreboard.md).
- Per-slot known-field values from running
  `uv run ct-convert inspect-ds-raw ...` and parsing the JSON output.

## Required Tooling

- Python 3 with `numpy`, `scipy`, `pandas`, `scikit-learn`.
- The existing DS adapter and inspector (`uv run ct-convert inspect-ds-raw`).
- Matplotlib or similar for heatmaps (optional; output can be text tables).

## Working Directory

Experimental notebooks and scripts live under
`local-data/rom-analysis/stats/` (gitignored; named for symmetry with the
NDS stream — nothing ROM-specific about it). Promoted summaries flow back
to this file.

## Phase Plan

### Phase 1: Build The Matrix

Goal: an `(n_slots x slot_bytes)` numpy matrix plus a sidecar of known-
field values per slot.

Method:
1. For each checksum-valid slot in the corpus, extract the slot-local
   bytes (0x2800 per slot).
2. For each slot, also record:
   - timer seconds,
   - map ID,
   - packed position,
   - active party composition,
   - per-character level / HP / base stats / equipment (from our existing
     decode),
   - era candidate at `0x204A`.
3. Cache the matrix and sidecar under `local-data/rom-analysis/stats/`.

Exit criteria:
- A single script can regenerate both files from fixture inputs alone.

### Phase 2: Per-Byte Entropy And Variance

Goal: classify every byte position as structural, low-entropy, or high-
entropy per-save state.

Method:
1. Compute Shannon entropy per byte position across the 25 slots.
2. Compute variance of u8, u16le, u32le interpretations per position.
3. Emit a heatmap plus a ranked table of the highest-variance byte
   positions that are not already covered by
   `data/confirmed_ds_offsets.json`.

Expected outputs:
- `local-data/rom-analysis/stats/entropy-heatmap.*`
- `local-data/rom-analysis/stats/high-variance-unknowns.md`

### Phase 3: Mutual Information Against Known Fields

Goal: rank unknown byte positions by how strongly they covary with known
fields.

Method:
1. For each unknown byte position and each known field (level, timer, map,
   era candidate), compute mutual information.
2. Flag positions with high MI to timer (likely timer derivatives), to map
   (likely location state), or to level (likely stat derivatives).
3. Particularly interesting: unknown positions with high MI to the era
   candidate at `0x204A` — those could be co-indexed era state.

Expected outputs:
- `local-data/rom-analysis/stats/mi-ranking.md`

### Phase 4: Progression-Band Clustering

Goal: cluster the 25 slots into progression bands using only their byte
vectors, then identify bytes that best separate bands.

Method:
1. Reduce dimensionality (PCA) to a manageable space.
2. Apply k-means or hierarchical clustering.
3. Compare derived clusters against the known progression-band model in
   [data/progression_band_model.json](/home/auro/code/chrono_trigger_transfer/data/progression_band_model.json).
4. Extract the bytes with highest between-cluster variance relative to
   within-cluster variance — those are candidate story/progression flags.

Expected outputs:
- `local-data/rom-analysis/stats/progression-bands-clusters.md`
- a short "candidate story-flag regions" list ranked by inter-band signal.

### Phase 5: Write-And-Reparse Fuzzing

Goal: identify byte positions the DS adapter actually decodes into
canonical fields, versus positions that are opaque to our parser today.

Method:
1. Start from a known-valid DS save.
2. For each unknown byte position, mutate it to a handful of values,
   recompute the slot checksum, and feed the result through
   `inspect-ds-raw`.
3. Record which canonical fields change, which exploration fields change,
   and which bytes go undetected.
4. Bytes that affect exploration fields but not canonical fields are
   candidates for future read-side adapter promotion.

Expected outputs:
- `local-data/rom-analysis/stats/write-reparse-report.md`

## Risks

- With only 25 slots, MI and clustering have very high noise. Treat
  outputs as candidate ranking, not evidence.
- Public saves skew heavily toward endgame/LV 99, so progression
  clustering may be dominated by one or two bands.
- Fuzzing can produce invalid game states even when checksums validate.
  Findings still require Stream 1 or controlled fixtures before
  promotion.

## Definition Of Done

This stream is complete when:

- entropy, variance, MI, clustering, and fuzzing runs are scripted and
  reproducible from the current corpus,
- a ranked candidate list per open field family is available for Stream 1
  or for future controlled-fixture design, and
- no claim from this stream has crossed the promotion gate on its own —
  all signals are handed to the existing shipping gates.
