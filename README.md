# Chrono Trigger Save Conversion Spec

## Current Target

- Active delivery target: Chrono Trigger SNES -> Chrono Trigger DS.
- Preferred implementation mode: patch one DS slot inside a known-good template, then recompute only that slot checksum.
- Reverse work and multi-game support stay scaffolded, not enabled by default.

## Current Progress

- Implemented: core contracts/registry scaffold, SNES raw save adapter, DS raw save adapter, DeSmuME `.dsv` wrapper adapter, the direction-neutral Chrono Trigger IR, the first safe field-planner bundle with target capability profiles, the safe DS target-slot patch writer, the mismatch/loss decision plumbing that planners and reports depend on, and the first real SNES -> DS conversion CLI path.
- Validated locally with `uv run pytest -q`, `uv run basedpyright`, and `uv run ruff check src tests`.
- DS adapter work now covers raw `.sav` parsing, IR extraction, real-save validation notes, and `.dsv` unwrap/rewrap support.
- CT-005 is now in place: the shipping default migration profile now owns names, resources, verified active-party bytes, confirmed character/progress work, and template-aware inventory writes when a decoded target template is available. Legacy `chrono_trigger.ds.safe_v1` and `chrono_trigger.ds.safe_v2` ids remain in code as compatibility/debug profile selectors. World/map research remains behind preservation boundaries.
- CT-006 is now in place: the DS slot writer patches exactly one target slot, applies only explicit plan writes, recomputes only that slot checksum, and preserves all other bytes including non-target slots, DS header bytes, and unknown tail bytes.
- CT-005A is now in place: policy-aware plan resolution, decisions-file loading, reusable CLI decision parsing helpers for future conversion commands, prompt-bundle derivation, sidecar manifest scaffolding, and report construction from resolved plans.
- CT-007 is now in place: `ct-convert snes-to-ds` can parse one SNES slot, normalize a raw or `.dsv` DS template, build and resolve the conversion plan, dry-run the plan as JSON, apply the DS writer, rewrap `.dsv` output when needed, and emit a machine-readable report file.
- The CLI still exposes explicit target-profile selection for advanced runs. The operator-facing `auto-snes-to-ds` path defaults to the broad `chrono_trigger.ds.default` migration surface, while manual `snes-to-ds` stays conservative by default with `chrono_trigger.ds.safe_v1`. Legacy `safe_v1` / `safe_v2` ids remain available for compatibility and debugging.
- CT-008 is now in place: byte-diff and regression coverage proves non-target bytes remain unchanged across raw and wrapped conversion outputs, known owned fields re-parse correctly after writes, and wrapper/ambiguity edge cases are covered end to end.
- Stable DS comparison workflow:
  `uv run ct-convert inspect-ds-raw <path>`,
  `uv run ct-convert snapshot-ds-raw <path>`,
  `uv run ct-convert compare-ds-raw before.sav after.sav`,
  `uv run ct-convert summarize-ds-compare-reports path/to/*.compare.json`,
  `uv run ct-convert summarize-ds-inspection-reports path/to/*.inspect.json`.
  The current repo-owned aggregate output from those archive commands now lives
  in [docs/implementation/archive-corpus-summary.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/archive-corpus-summary.md).
- Stable SNES inspection workflow:
  `uv run ct-convert inspect-snes-raw <path>`,
  `uv run ct-convert snapshot-snes-raw <path>`
- Fixture intake workflow is now anchored by:
  `uv run ct-convert probe-fixture <path>` and
  `uv run ct-convert validate-fixture-manifest <manifest.json>`.
  Recursive local inventory is now also available through
  `uv run ct-convert index-fixture-corpus <root>`.
  The manifest validator now treats `slot_summary` as file-backed evidence and rejects extra keys that fall outside the schema contract.
  `probe-fixture` also fails fast on ambiguous cookie-terminated DS inputs instead of guessing raw vs wrapped.
- The read-only DS research CLI still exists alongside the shipping conversion path. Conversion-policy flags now belong to the `snes-to-ds` subcommand rather than the top-level parser.
- Reverse DS -> SNES now has both a real minimal write path and a dry-run path:
  `uv run ct-convert ds-to-snes --ds source.sav --ds-slot 1 --snes-template template.srm --snes-slot 1 --out out.srm`
  and
  `uv run ct-convert ds-to-snes-report --ds source.sav --ds-slot 1`.
  The current owned reverse surface is still limited to names, Epoch name,
  gold, save count, party, and play time. Reverse reports now also emit
  explicit diagnostics for blocked character/inventory ownership and lossy
  DS-only fields that stay out of SNES output.
- Heuristic reverse-engineering hints are kept under the `exploration` section in DS JSON output. They are useful for fixture triage, not confirmed save semantics.
- Provisional decoded fields can still appear outside `exploration`; use the paired `confidence` values when interpreting names or party output from DS inspection reports.
- `inspect-ds-raw` now also exposes the confirmed DS status-block subset in `canonical.characters`, while leaving EXP and bytes `0x16/0x17` under `exploration.character_status_blocks` until CT-011 closes.
- `inspect-ds-raw` now also exposes confirmed DS timer seconds in `canonical.progress.timer`, and exposes DS map/packed-position reads in `canonical.progress.world` and `canonical.progress.position` on checksum-valid slots. The `exploration.progress_candidates` block still mirrors the raw candidate report for timer mirror, map, position, and era research.
- CT-009 is now closed: the expanded public/local DS raw corpus corroborates the full active-party roster order `0 = Crono`, `1 = Marle`, `2 = Lucca`, `3 = Robo`, `4 = Frog`, `5 = Ayla`, `6 = Magus`, with `0x80` as the empty padding marker. The machine-readable source of truth lives in [verified_party_ids.json](/home/auro/code/chrono_trigger_transfer/data/verified_party_ids.json).
- DS real-save validation is now documented in [docs/implementation/real-save-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/real-save-validation.md). Remaining unresolved DS semantics are adjacent metadata near the party region plus later item, status, and progress tickets.
- CT-011 and CT-012 validation now have dedicated tracking notes in [docs/implementation/status-block-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/status-block-validation.md) and [docs/implementation/progress-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/progress-validation.md) so future profile widening can be evidence-driven instead of speculative.
- The inventory merge contract is captured in [docs/implementation/inventory-merge-design.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/inventory-merge-design.md), and the current default migration profile now implements that merge for the six DS category arrays.
- The current product gap is no longer basic player-state transfer. It is
  progression compatibility. The next user-value push is documented in
  [docs/implementation/playable-migration-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/playable-migration-plan.md):
  use progression-band-aware DS templates and compatibility scoring so the
  converter can produce DS saves that are actually continue-able before full
  story/event ownership is solved.
- `snes-to-ds` reports now include a `template_compatibility` summary. The
  current implementation now uses a machine-readable progression-band model in
  [data/progression_band_model.json](/home/auro/code/chrono_trigger_transfer/data/progression_band_model.json),
  including source-side SNES chapter bands and current DS template anchors, so
  runs with `--json-report` can tell you whether a template looks compatible,
  risky, or clearly mismatched before any bytes are written. Plain `--dry-run`
  still prints the resolved plan JSON only.
- Those source-side SNES bands are portability/planning signals derived from the
  local chapter corpus. They improve template choice and migration reasoning,
  but they do not by themselves widen write ownership for world/era/story bytes.
- Portability priorities are now tracked explicitly in
  [data/portability_matrix.json](/home/auro/code/chrono_trigger_transfer/data/portability_matrix.json),
  so coarse progression bands, safe spawn semantics, era/world, and story/event
  ownership are ranked by user value and bidirectional reuse instead of being
  left as an undifferentiated “remaining research” bucket.
- Public SNES raw fixture archives are now available for regression hardening, and the repo now has a matching SNES inspection/snapshot workflow plus a validated local public-fixture manifest.
- The broader Claude-derived SNES archive now also has a shortlist-backed local regression corpus spanning early, mid, late, endgame, and one mixed valid/invalid-slot edge case.
- Public DS save samples now include a small validated local corpus: the Deth Guild direct `.sav`, the Reddit / Google Drive raw save, and multiple raw saves extracted from GameFAQs Action Replay containers.
- CI is now an explicit deliverable for the current quality bar, and operator/provenance docs exist for the shipped SNES -> DS path.
- Next planned work is now captured in [docs/implementation/next-phase-program.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/next-phase-program.md). The current follow-on pass is now more portability-focused: use the existing SNES and DS corpora to build a shared progression-band model, safe-spawn semantics, and end-to-end “playable migration” validation before spending more effort on blind story-byte hunting.
- The concrete next implementation phase is now captured in
  [docs/implementation/template-selection-and-playable-validation-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/template-selection-and-playable-validation-plan.md):
  build a curated DS template set, rank candidate templates for one SNES slot,
  and validate "playable but template-dependent" outputs end to end.
- The first curated DS template pool for that work now lives in
  [data/ds_template_catalog.json](/home/auro/code/chrono_trigger_transfer/data/ds_template_catalog.json)
  with a human-readable summary in
  [docs/implementation/template-catalog.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/template-catalog.md).
- The CLI can now rank curated DS templates for one SNES slot with
  `uv run ct-convert rank-ds-templates --snes source.srm --snes-slot 1`, and
  can auto-pick the best curated template with `uv run ct-convert auto-snes-to-ds ...`.
  Auto-selected runs now record both `template_compatibility` and
  `template_selection` in the JSON report path. Real write reports now also
  include `playable_output_validation`, which reparses the emitted DS slot and
  checks whether it still lands in the selected template band.
- The operator-facing default path is now `auto-snes-to-ds`. Successful manual
  and auto conversions now also emit a concise grouped outcome summary covering
  transferred state, preserved state, blocked groups, and current continuation
  posture.
- JSON reports now put `outcome_summary` ahead of the lower-level planner
  arrays. Treat that summary as the first user-facing result; the lower-level
  planner arrays remain available for diagnostics and tooling.
- Ranked template output now also carries fixture-family metadata and prefers
  distinct families within the same score tier, so the top few candidates are
  less likely to be near-duplicate slots from the same file.
- Ranked template output now also includes `source_party` plus per-candidate
  `party_match` metadata, so operators can see when a higher-ranked template is
  winning because its active party exactly matches or closely overlaps the SNES
  source slot.
- The curated catalog now also carries family-level metadata. In the crowded
  `464` late-open band, ranking uses those cues to prefer broader corroborated
  families like `dethguild` and cleaner three-slot corroboration like
  `18394` over mixed-band or single-slot families when the rest of the score is
  otherwise tied.
- Within the same compatibility tier, ranking now also prefers safer spawn
  anchors over mixed or supporting-only families, so the `474` endgame
  outlier does not sit beside the recurring final-approach anchors as if it
  were equally safe.
- Curated template data now also carries a machine-readable safe-spawn profile
  from [data/safe_spawn_model.json](/home/auro/code/chrono_trigger_transfer/data/safe_spawn_model.json),
  and selected-template reports now preserve `family_id`, `party_match`, and
  `spawn_safety` so operators can see whether a chosen anchor is trusted,
  conditionally safe, and party-compatible. This is still anchor-policy
  metadata, not new write ownership for map, position, era, or story bytes.
- The first protective policy layer is now in place for curated template
  selection. `auto-snes-to-ds` still blocks `incompatible` templates outright,
  and now requires `--allow-untrusted-template` for real writes when the best
  available curated match is only `risky`, `unknown`, `supporting_only`, or
  otherwise only conditionally spawn-safe. Dry-run and report inspection remain
  available without the override.
- `auto-snes-to-ds` now also prints one concise stderr summary for successful
  runs, including the selected template id, family, compatibility class,
  party-match class, spawn-safety level, and whether an override was used.

## Progressive Read Order

1. Read [docs/INDEX.md](/home/auro/code/chrono_trigger_transfer/docs/INDEX.md).
2. Read [docs/overview/conversion-strategy.md](/home/auro/code/chrono_trigger_transfer/docs/overview/conversion-strategy.md), [docs/overview/mapping-matrix.md](/home/auro/code/chrono_trigger_transfer/docs/overview/mapping-matrix.md), and [plans/task-board.yaml](/home/auro/code/chrono_trigger_transfer/plans/task-board.yaml).
3. Read [docs/implementation/implementation-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/implementation-plan.md), [docs/implementation/test-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/test-plan.md), [docs/implementation/mismatch-policy.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/mismatch-policy.md), [docs/implementation/operator-guide.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/operator-guide.md), [docs/implementation/fixture-provenance.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/fixture-provenance.md), [docs/implementation/real-save-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/real-save-validation.md), and [docs/implementation/next-phase-program.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/next-phase-program.md) before changing architecture or write behavior.
4. Read format references only when touching that layer: [docs/reference/file-format-snes.md](/home/auro/code/chrono_trigger_transfer/docs/reference/file-format-snes.md), [docs/reference/file-format-ds.md](/home/auro/code/chrono_trigger_transfer/docs/reference/file-format-ds.md), [docs/reference/canonical-ir.md](/home/auro/code/chrono_trigger_transfer/docs/reference/canonical-ir.md).
5. Read [docs/future/](/home/auro/code/chrono_trigger_transfer/docs/future) only for DS -> SNES or multi-game expansion.

## Repository Layout

- `docs/overview/`: scope, current conversion strategy, and what is intentionally in or out.
- `docs/implementation/`: repo shape, planner/writer rules, test strategy, mismatch policy, and open implementation questions.
- `docs/reference/`: deep format notes, research summary, canonical IR, and source register.
- `docs/future/`: reverse-direction and multi-game architecture notes.
- `docs/appendices/`: name encoding and pseudocode details.
- `plans/`: machine-readable task boards.
- `schemas/`: machine-readable contracts for IR, plans, policy, reports, and decisions.
- `data/`: confirmed offsets and example payloads for decisions and fixture manifests.

## Operating Rules

- Never commit raw saves, ROMs, emulator states, extracted ROM binaries, tool
  binaries, or cloned reference repos. Keep those payloads in ignored
  `local-data/` folders only.
- Track only safe metadata and conclusions: scaffold docs, schemas, hashes,
  provenance, curated research notes, and non-infringing derived findings.
- Treat unconfirmed or partially mapped fields as unknown, not zero/default.
- Keep parser, planner, writer, and wrapper logic separate.
- Writers may apply only explicit plan writes.
- Use capability profiles and mismatch policy instead of ad hoc target checks.
- Preserve opaque bytes unless the spec explicitly grants write ownership.
