# Research Evidence

These notes explain how mappings were investigated. For what works now, start
with [project status](../overview/project-status.md) and the
[mapping matrix](../overview/mapping-matrix.md). The
[milestones](../../plans/project-completion.md) set priorities; this directory
contains no separate work queue.

## Inputs to the campaign planner

| Read when you need… | Record | Boundary |
|---|---|---|
| The boundary census behind whole-buffer story transport, and the stage-0 story report | [Story transport design](story-transport-design.md) | Offline census of 13 matched native boundaries; its staged per-window proposal was superseded by the campaign planner (M4) |
| Meanings of DS-only bytes lost across SNES legs | [DS-only state](ds-only-state.md) | Static and save evidence; its OR-merge recommendation is implemented ([M8 record](../implementation/ds-history-validation.md)) |
| Whether tech transfer can give or remove Spekkio's magic (`0x1E0`) against the template's story | [Magic access in the default profiles](magic-access-default-risk.md) | The guard is implemented: `*.default` keeps the template's tech unit when magic access differs; the campaign re-plans it from the source |

## Reusable evidence

| Read when you need… | Record | Boundary |
|---|---|---|
| RAM-to-save comparison anchors | [DS runtime RAM crosswalk](ds-runtime-ram-crosswalk.md) | Recorded exact-copy regions after a normal load; not a whole-slot mirror |
| Source-side corroboration | [SNES ROM cross-reference](snes-rom-cross-ref.md) | Links current inventory, character and location evidence |
| Named RAM search seeds | [Action Replay code findings](action-replay-codes.md) | Historical US-code labels; ROM/runtime findings take precedence |
| Early overlay addresses and unsuccessful searches | [NDS ROM investigation](nds-rom-analysis.md) | Historical findings; later character and story evidence supersedes its discovery questions |
| Native DS world-exit protocol for worlds `1F0` and `1F2` | [World-exit qualification protocol](ds-world-exit-qualification-plan.md) | Completed; results in the [native record](../implementation/ds-world-exit-native-validation.md) |
| The origin of an old progression hypothesis | [DS/Steam gate alignment](ds-steam-gate-alignment.md) | Historical correlation; DS `0x0D41` now has joined-mask evidence |

## Retired story profiles (history)

The per-step story-history and story-crossing profiles these plans designed were retired
on October 17, 2026, replaced by the campaign profiles. The plans stay here because the
stage-0 story report's admission table and its code cite them.

| Window | Plan |
|---|---|
| Stage 1a: chest bits and Truce Inn NPC flags | [Stage 1 plan](story-stage1-plan.md) |
| Stage 2a: the Bike Key boundary | [Stage 2 plan](story-stage2-plan.md) |
| Stage 2b: Robo's join (`0x37 → 0x3C`) | [Stage 2b plan](story-stage2b-plan.md) |
| Stage 2c: Heckran → Zenan Bridge → Zombor | [Stage 2c plan](story-stage2c-plan.md) |
| Stage 2d: `0x3C` → Heckran, magic at Spekkio, change S2 | [Stage 2d plan](story-stage2d-plan.md) |
| Stage 3a: save-point bytes and the Spekkio hop | [Stage 3 plan](story-stage3-plan.md) |
| Stage 2e: End of Time → Medina | [Stage 2e plan](story-stage2e-plan.md) |
| Stage 3b: the `0x3C → 0x4C` gap | [Stage 3b plan](story-stage3b-plan.md) |
| Tata `5A → 5D` return | [Tata counter-tail plan](story-tata-counter-plan.md) |
| Summit (`60`) and Hero Medal (`66`) returns | [Summit contract](story-summit-return-contract.md), [Medal contract](story-hero-medal-return-contract.md) |

Earlier research for these windows (the stage 2 prerequisites, the census to Denadoro,
the native summit protocol, post-Hilt candidates, summit source names) is in
[docs/archive](../archive/).

Current character interpretation lives in
[character validation](../implementation/character-fidelity-validation.md),
including links to early-party and permanent-strength gameplay. Current
checkpoint evidence lives in [progress validation](../implementation/progress-validation.md),
[Cathedral validation](../implementation/cathedral-checkpoint-validation.md)
and [rescue evidence](../implementation/rescue-progression-evidence.md).
The old HP/MP/level and accuracy/evasion interpretation is superseded by
[runtime corrections](../implementation/runtime-mapping-corrections.md).
Historical calculations using the old level field are not valid mapping evidence.

The [historical non-manual research pass](../implementation/non-manual-research-pass.md)
records an earlier intake/triage checkpoint and its then-current open questions.

## Deferred investigations

- [Statistical corpus methods](statistical-corpus.md) retain a proposal for
  ranking unknown regions. There is no completed statistical result claimed
  here, and an archive-wide sweep is not a prerequisite for controlled fixtures.
- [Steam archive research](steam-save-decryption/README.md) records successful
  outer decryption and unresolved inner structures. The PC release is later work
  ([more versions](../future/phases-and-architecture.md#more-versions-of-this-game)).
- [Deferred extensions](../future/phases-and-architecture.md) states the boundary
  for other platforms, games, savestates and blank-save synthesis.

## Promotion boundary

A research lead is not permission to write a field. Promotion requires
independent semantic evidence, explicit planner/profile ownership, focused
preservation checks and gameplay where interpretation affects play.
Use the [controlled research methods](../implementation/reverse-engineering-plan.md)
and [open-question catalog](../implementation/open-questions-and-experiments.md).

Keep raw saves, ROMs, extracted binaries, emulator states, tools, scripts and
reference checkouts under ignored `local-data/`. Commit curated findings,
hashes and provenance. Historical local paths describe evidence inputs; they
are not dependencies available in a clean checkout.
