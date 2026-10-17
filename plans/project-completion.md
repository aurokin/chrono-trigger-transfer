# Completion milestones

Updated October 17, 2026. [Process](process.md) · [Handoff](handoff.md) ·
[Status](../docs/overview/project-status.md) · [Task board](task-board.yaml)

The target is ordinary SNES ↔ DS continuation of the shared campaign, from the
opening through the ending, in both directions. The project is done when every
box below is checked. [process.md](process.md) defines the tiers (T0–T3) and
the budgets. NG+, alternate endings and DS-exclusive gameplay are covered by
M8 policy, not by full gameplay acceptance.

## Milestones

- [x] **M1 Consolidate.** All agent branches merged or retired; per-scene protocol
  replaced by [process.md](process.md); dated handoffs archived. (October 16)
- [ ] **M2 Sample corpus.** `data/sample_corpus.json` manifest with paired native
  SNES/DS world saves at ≥12 story points spread across the campaign, plus
  unpaired late saves. *Progress (Oct 16):* manifest written with 39 pairs
  (27 world pairs) from `03` to `6C`; 82 unpaired SNES saves (42 counters, `08`–`D6`,
  public and native) and 19 public DS slots (`08`–`D6`). *Status (Oct 17):* the count is
  met (17 paired points), the spread is not: pairs end at `6C`, because no first-cycle
  native DS saves past `6C` exist publicly. Nothing depends on it any more (M4 settled the
  late DS bytes from the ROM); closing it needs native DS play or a decision to accept the
  unpaired late coverage.
- [x] **M3 Differential harness (T1).** `test_campaign_differential.py` converts
  every corpus world pair both ways and checks the result against the native
  counterpart; see [the record](../docs/implementation/campaign-differential-validation.md).
  (October 16)
- [x] **M4 Campaign story transport, world saves.** One planner that carries the
  whole event buffer, locations, roster/joined mask and keys from the source,
  derives DS world/era bytes, and keeps excluded, scene and DS-only bytes
  template-owned or sidecar-restored. Exposed as `*.campaign_experimental`
  profiles. T1 green on every world-save sample in both directions.
  *Progress (Oct 16):* implemented (`planners/campaign_story.py`); T1 passes on
  all 27 world pairs through `6C`; supported through `D6` on public DS evidence and
  late T2. *Done (Oct 17):* no first-cycle native DS world saves past `6C` exist publicly,
  so the late DS bytes were settled from the DS ROM instead: every derived bit now follows
  its writer's exact condition, which reproduces all 58 native DS corpus saves, and the DS
  game keeps those bytes when it saves ([record](../docs/implementation/campaign-differential-validation.md#derived-ds-bytes)).
- [x] **M5 Load smoke (T2).** Automated boot/load/field-control/save/fresh-reload
  over the corpus for both directions, via the runtime harness. No manual play.
  *Progress (Oct 16):* `scripts/campaign_smoke.py` passes all 34 paired cases (17
  points `03`–`6C`) and all 60 late cases (15 points `6F`–`D5`: SNES → DS, then the
  DS game's own save → SNES). *Done (Oct 17):* six native late DS sources (`7E`–`D6`,
  public New Game+ saves) convert to SNES and pass; four late points pass again under the
  exact DS byte rules.
- [x] **M6 Save-point and field saves.** Extend M4 to End of Time and field save
  kinds (DS world copies, `0x1CF` latch, modes). *Progress (Oct 16):* implemented
  with a ROM-derived entrance table; T1 10/10 native field pairs; T2 11/12 paired and
  42/47 late (all failures explained). Leaving an area ignores the copies (T3,
  `D2`/`1A9`). Save-point tiles are identical on both ROMs; the remaining load
  differences are native behaviour. (October 17)
- [x] **M7 Retire per-step planners.** Replace the story-crossing windows and the
  Tata/summit/Medal return contracts with M4. Keep their recorded cases as
  regression tests. *Done (Oct 17):* `test_campaign_legacy_cases.py` converts all
  100 available legacy inputs under the campaign profiles; the story-history and
  story-crossing planners, profiles and tests are deleted and their transport
  manifests archived under `data/archive/`.
- [x] **M8 DS-only policy.** Explicit preserve/derive/restore rule for every
  DS-only region (`0x2138` era mask, `0x2166`, registries, Extras, Arena,
  DS-exclusive dungeons), each with a sidecar round-trip test. *Progress (Oct 16):*
  DS-only event bits identified from both ROMs and kept template-owned; DS join and
  era bytes derived; save count clamped. *(Oct 17):* DS-only items and gear are left
  off SNES (gear unequipped, stats recomputed from ROM formulas), reported and
  sidecar-restored on return. DS-only history (minimap, registries, Extras bits, DS-only
  events) travels in the sidecar and merges back by OR
  ([record](../docs/implementation/ds-history-validation.md)). *Done (Oct 17):* the Arena
  of the Ages monster and the DS-only areas' script bytes are restored exactly within one
  cycle; every other DS-only byte has a stated rule (derived, scratch or template).
- [x] **M9 Character and household families.** Close the remaining
  [character matrix](../data/character_behavior_matrix.json) and CT-021 items
  using T1 diffs across the corpus first; T3 only for unexplained residuals.
  *Done (Oct 17):* both ROMs apply identical rules to character state
  ([rules](../data/character_rules.json)); all 179 corpus conversions carry the true state
  and obey the target's formulas; the tech flags byte now travels with the techs; fair and
  household history rides in the carried event buffer
  ([record](../docs/implementation/character-parity-validation.md)). The Blackbird stash is
  translated (T1/T2); recovering the gear in play is not played (no unexplained residual).
- [x] **M10 Release (CT-024).** Default-profile decision, operator guide,
  declared versions/cores, independent reproduction of the advertised scope.
  *Done (Oct 17):* campaign is the default (user decision); the operator guide covers it;
  versions and cores are declared (`data/declared_versions.json`); an independent session
  reproduced the advertised scope from the docs alone (every documented command worked;
  its doc and behaviour findings are fixed). The release check reproduces 74 frozen campaign
  cases. Publishing a release is the user's call.

## Evidence already earned

Older validation records stay valid and are not replayed:

- Story transport through Zombor (`5A`), Tata return (`5D`) in both orders,
  guarded summit (`60`) and Hero Medal (`66`) returns.
- Native world saves on both platforms at `5D`, `60`, `66`, `69` and `6C`; SNES-only
  native saves at `6D`–`7B` (prehistory, Ayla, Kino). These join the M2 corpus.
- Character, inventory, household and sidecar blocks listed in
  [project status](../docs/overview/project-status.md).
