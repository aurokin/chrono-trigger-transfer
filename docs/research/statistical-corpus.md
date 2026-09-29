# Statistical Corpus Methods — Deferred Proposal

This retains an unexecuted proposal for ranking unknown DS save regions. It
claims no completed entropy, clustering or fuzzing results. Use it only when a
specific question in the [roadmap](../overview/roadmap.md) benefits from archive
statistics; it is not a parallel active work stream.

The original proposal used 25 checksum-valid DS slots. That is the historical
sample size, not a current corpus inventory. Rebuild the manifest from the
[archive evidence](../implementation/archive-corpus-summary.md) before a run.
Corrected character fields must replace the old level/MP interpretation.

## Useful questions

- Which unknown positions vary with a known field or template family?
- Which positions are stable structure versus per-save state?
- Which candidate regions distinguish coarse progression bands?
- Which bytes are decoded by the current parser versus left opaque?

Statistics narrow search space. They cannot establish event semantics, prove
that a template is story-compatible or grant write ownership.

## Reproducible method

1. Build an `n_slots × 0x2800` byte matrix from checksum-valid slots. Bind every
   row to its file, slot and hash. Capture known-field values from
   `uv run ct-convert inspect-ds-raw ...`, including timer, map, position, party
   and corrected character fields. Keep DS `0x204A` explicitly provisional.
2. Rank byte entropy and u8/u16/u32 variance outside confirmed fields. Record
   stable ranges as well as varying ones; a high score is not a semantic label.
3. Compare mutual information against known values. Check whether apparent
   associations are explained by duplicated, edited or endgame-heavy saves.
4. If useful, cluster byte vectors and compare them to the
   [progression-band model](../../src/saveconv/data/progression_band_model.json).
   Report between-band candidates without calling them story flags.
5. A separate write-and-reparse experiment may mutate a private copy and repair
   its checksum to identify parser dependencies. This tests the parser's own
   behavior, not what the game will accept or what an unknown byte means.

Keep matrices, scripts, notebooks and generated reports under ignored
`local-data/rom-analysis/stats/`. Python array/statistics libraries and optional
plots can support a run; no new product dependency is implied.

## Limits and deliverable

A small, heavily endgame-weighted public corpus produces noisy correlations.
Checksum-valid mutations can still be invalid game states. Report those limits,
input provenance, the reproducible method, ranked candidates and competing
explanations. Hand useful candidates to a controlled native experiment or a
ROM-consumer trace through the
[promotion gate](../implementation/reverse-engineering-plan.md#promotion-gate).

Do not make “exhaust every statistical method” a prerequisite for collecting a
fixture that directly answers the fidelity question.
