# Steam cleanup validation — CLEAN4

October 28, 2026. Reviewed Steam CLI/I/O, adapters/container, layouts, planners,
directions, writer, exact/played returns and their tests at `7b8fb711`.
[Hash sets, commands and results](../../data/cleanup4_validation.json).
Private probes and logs: main-checkout
`local-data/runtime-probe/pending-20261025/clean4/`. No game or emulator ran.

Changes preserve admission, field ownership, output messages and serialized IDs:

- Abbreviated the reviewed item allowlist into exact contiguous runs; all six
  original sets compare identically, including every gap and placeholder.
- Shared DS tech-array and location offsets between forward planning and reverse
  field enumeration; simplified the final world-counter interval.
- Split the 469-line played-return module into continuation/snapshot validation
  and value restoration. All four extracted functions retain identical executable
  ASTs; names, history, Arena, counters and port-bit policies are unchanged.
- Added canonical `directions/{ds_to_steam,steam_to_ds}.py` modules. The former
  `*_experimental` imports re-export the same functions. Retained `steam_early`
  for existing admission/counter-set callers and all persistent experimental IDs
  for report/sidecar compatibility; refreshed misleading internal-only comments.
- Removed the literal serializer-row-count assertion; independent evidence-table
  equality, complete byte coverage, field bounds and no-op tests remain.
- Fixed ten clean-checkout links into ignored provenance by retaining their paths
  as text. Indexed every Steam validation/research record once and clarified the
  historical decryption summary's relationship to the current CLI.

**Equivalence:** all 108 M41-REVIEW historical pairs match before/after: 107 exact
outputs, unowned-byte checks and exact sidecar returns; the same ordinary D6 field
DS template refuses. All 531 Steam tests pass both times; 8,877 observed API/CLI
results and 1,501 retained fixture files match. JSON artifacts normalize only
fixture-root paths; binary bytes remain exact. CLI stdout/stderr prints and
serialized plans/sidecars are included in the probes. Hash methods and per-case
sets are in the JSON; full probe manifests stay private.

**Checks:** Ruff, basedpyright and Xenon pass. Full pytest passes with and without
private data, both at 100% statement/branch coverage. The explicit-private-path
release check is passed and complete: 1,040 pass, zero failed/unavailable (SNES/DS;
Steam is established by the separate replay). Local Markdown paths/fragments in
README, docs and plans, excluding archive directories, have no broken links.

**Not verified:** fresh native load/play/save/reload, online Cloud, Windows/Deck,
external HTTP links or deployment. The prior D6 refusal is retained; no admission
scope or release decision changed. Net source/test change: **−251 lines**; the JSON
records the full commit's line counts including documentation and hash evidence.
