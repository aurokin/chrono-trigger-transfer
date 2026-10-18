# Research Evidence

These notes explain how mappings were investigated. For what works now, start
with [project status](../overview/project-status.md) and the
[mapping matrix](../overview/mapping-matrix.md). The [roadmap](../overview/roadmap.md)
and [task board](../../plans/task-board.yaml) set priorities; this directory
contains no separate active work queue.

## Reusable evidence

| Read when you need… | Record | Boundary |
|---|---|---|
| Exact Tata `5A → 5D` return guards and receiving gate | [Tata counter-tail plan](story-tata-counter-plan.md) | Paired native controls support the implemented table-version-11 tail; converted gameplay remains pending |
| RAM-to-save comparison anchors | [DS runtime RAM crosswalk](ds-runtime-ram-crosswalk.md) | Recorded exact-copy regions after a normal load; not a whole-slot mirror |
| Source-side corroboration | [SNES ROM cross-reference](snes-rom-cross-ref.md) | Links current inventory, character and location evidence |
| Named RAM search seeds | [Action Replay code findings](action-replay-codes.md) | Historical US-code labels; ROM/runtime findings take precedence |
| Early overlay addresses and unsuccessful searches | [NDS ROM investigation](nds-rom-analysis.md) | Historical findings; later character and story evidence supersedes its discovery questions |
| Stage 1a story-history plan and admission traces | [Stage 1 plan](story-stage1-plan.md) | Reviewed plan for chest bits and Truce Inn NPC flags; not implemented |
| Story/event transport census and proposed design | [Story transport design](story-transport-design.md) | Offline census of 13 matched native boundaries and a reviewed proposal; no story transport is implemented |
| Story census from Arris Dome to the Denadoro Silver Earring, DS-only block derivability, and the next stage-2 window | [Story census: extension to Denadoro](../archive/story-census-denadoro.md) | Offline census of 9 more matched native boundaries; one derived DS bit, nothing implemented |
| Meanings of DS-only bytes lost across SNES legs, and whether to carry them | [DS-only state](ds-only-state.md) | Static and save evidence from one chain; recommends an OR merge, nothing implemented |
| Stage-2 prerequisite: what the undecoded SNES/DS tails and DS `0x2138`/`0x2166` are, and whether story transport must carry them | [Story stage 2 prerequisites](../archive/story-stage2-prereqs.md) | Static decode plus native saves; per-region verdicts, nothing implemented |
| Stage-2 story plan: stage 2a (Bike Key boundary) entries, guards, code and gate, and stage 2b (Robo, Factory) open items | [Story stage 2 plan](story-stage2-plan.md) | Offline plan with both-ROM traces and whole-slot simulations; nothing implemented |
| Stage-2c story plan: Heckran → Zenan Bridge → Zombor across the 1000 → 600 A.D. era change, the window-list guards, the `0x1EC` exclusion and its gate | [Story stage 2c plan](story-stage2c-plan.md) | Offline plan with both-ROM traces and whole-slot simulations; change S0 and the 2c window are implemented (unadvertised); its gameplay gate, which follows the 2a gate, has not run |
| Stage-2b story plan: Robo's join (`0x37 → 0x3C`) in the extended 2300 A.D. window, pinned per-platform roster layouts, exact party-loss stripping, DS join bytes from the traced routines, and its gate | [Story stage 2b plan](story-stage2b-plan.md) | Offline plan with both-ROM traces and dry-run plans; gate step 0 recorded the same-choice rosters on both platforms; implemented in the story-crossing profiles (gameplay gate not run); the Factory stays excluded |
| Stage-2d feasibility and plan: the story gap from Robo's join (`0x3C`) to Heckran (`0x51`), what Spekkio changes in magic access `0x1E0` and the tech plan, a window extending 2c down to `0x4E` world saves, and the smallest stage-3 step (the Spekkio hop at the End of Time save point) | [Story stage 2d plan](story-stage2d-plan.md) | Change S2 (`0x14C` template-owned) and the 2d window (`0x4E` on the 1000 A.D. map) are implemented; no native `0x4E` world save exists yet, so step 0 and the gameplay gate have not run |
| Stage-3 feasibility and plan: which save-point (field) bytes regenerate on load, why only same-save-point hops are safe, and stage 3a, the Spekkio hop (`0x4C → 0x4D`) at the End of Time save point with the Spekkio unit, the `de1e3d1` override and the DS `0x2138` rule | [Story stage 3 plan](story-stage3-plan.md) | The DS field-state probe P0 passed; stage 3a is implemented in the story-crossing profiles (admission table version 8), unplayed; the rest of its gate needs a DS `0x4C` End of Time save aligned with B7p2 |
| Stage-2e plan: whether a save-point template can become a world save (End of Time → Medina), why the reverse cannot arise yet, the minimal merged window (3a + 2d) with its field→world rule, and its gate | [Story stage 2e plan](story-stage2e-plan.md) | Offline plan with same-lineage native diffs, 304 DS locals boots and an in-process prototype (50/50 recorded crossing cases unchanged); implemented in the story-crossing profiles (admission table version 9), step 0 passed; its gameplay legs have not run |
| Stage-3b census and plan: the `0x3C → 0x4C` gap (Factory, R-Series, Proto Dome rejoin, gate, End of Time before Spekkio), why only the Factory B1 and End of Time save points hold saves, and the minimal merged window (2b + 2e) with its world → save-point "arrive" rule, admission table version 10 and its gate | [Story stage 3b plan](story-stage3b-plan.md) | Offline plan, revised after review: same-lineage native diffs, live captures and an in-process prototype with per-band story masks and the Factory chests (S3). 56/56 recorded crossing cases and 81/81 replayed gate controls unchanged; both played arrive hops pass. The DS boot S0-0 passed with no fallback; implemented in the story-crossing profiles (admission table version 10, reports name stage 3b); its gameplay legs have not run |
| Whether the default profiles' tech transfer can give or remove Spekkio's magic (`0x1E0`) against the template's story, its recorded reach and a proposed guard | [Magic access in the default profiles](magic-access-default-risk.md) | Code facts, an offline scan of 136 transport cases (none affected) and four harness sessions (magic shown before Spekkio; DS revisit restores removed magic); fix proposed, not implemented |
| The origin of an old progression hypothesis | [DS/Steam gate alignment](ds-steam-gate-alignment.md) | Historical correlation; DS `0x0D41` now has joined-mask evidence |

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
  outer decryption and unresolved inner structures. Steam conversion is outside
  the active SNES ↔ DS product.
- [Deferred extensions](../future/phases-and-architecture.md) states the boundary
  for other platforms, games, savestates and blank-save synthesis.

## Promotion boundary

A research lead is not permission to write a field. Promotion requires
independent semantic evidence, explicit planner/profile ownership, focused
preservation checks and gameplay validation where interpretation affects play.
Use the [controlled research methods](../implementation/reverse-engineering-plan.md)
and [open-question catalog](../implementation/open-questions-and-experiments.md).

Keep raw saves, ROMs, extracted binaries, emulator states, tools, scripts and
reference checkouts under ignored `local-data/`. Commit curated findings,
hashes and provenance. Historical local paths describe evidence inputs; they
are not dependencies available in a clean checkout.
