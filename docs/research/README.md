# Research Evidence

This directory retains static, statistical, and cross-version investigations.
The [implementation plan](../implementation/implementation-plan.md) and
[task board](../../plans/task-board.yaml) define active work; these notes do not
create a separate execution sequence.

The [runtime experiment](../implementation/runtime-mapping-corrections.md)
corrected the old HP/MP/level and accuracy/evasion interpretation. DS MP and
those formerly unexplained byte pairs are no longer discovery questions.
[Character validation](../implementation/character-fidelity-validation.md) now
establishes EXP, next-level distance, growth baselines, and combat fields.
New [static tech evidence](../../data/character_runtime_static_evidence.json)
binds shared learned-tech masks, TP fields, and the magic-access gate. Consult
the mapping matrix for current write ownership; coherent story/era/location
transfer remains unresolved. Historical calculations based on the old level
field must be re-evaluated.

## Evidence streams

- [DS ROM analysis](nds-rom-analysis.md): ARM9/overlay leads and unresolved consumers.
- [SNES ROM cross-reference](snes-rom-cross-ref.md): source-side corroboration.
- [Statistical corpus](statistical-corpus.md): candidate patterns and limitations.
- [Action Replay codes](action-replay-codes.md): named runtime anchors.
- [DS runtime RAM crosswalk](ds-runtime-ram-crosswalk.md): RAM-to-save hypotheses.
- [DS/Steam gate alignment](ds-steam-gate-alignment.md): cross-version progression leads.
- [Steam save decryption](steam-save-decryption/README.md): recovered archive
  decryption and remaining inner-layout questions. This does not enable Steam
  as a shipping format.

## Promotion boundary

Research findings remain hypotheses until reproduced against a controlled
fixture or verified ROM path. Grant write ownership only with independent
expected values, focused tests, documented limits, and gameplay checks where
interpretation affects play. Use the
[controlled research methods](../implementation/reverse-engineering-plan.md).

Keep scripts, ROMs, extracted binaries, tool binaries, saves, dumps, and cloned
reference repositories under ignored `local-data/`. Commit curated findings,
hashes, and provenance. Record dead ends and the assumptions they tested;
more raw files alone do not demonstrate progress.

Tool setup and version notes belong in each stream. Existing save inspectors,
comparers, and corpus indexers should be reused when they answer the question.
