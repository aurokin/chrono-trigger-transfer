# Implementation Plan

## Goal and current boundary

The goal is faithful Chrono Trigger SNES ↔ DS playthrough transport. Both
conversion directions already parse, plan, patch a destination template, and
recompute checksums. Both now support the confirmed character subset and
shared inventory under direction-specific policies, plus coupled learned-tech/TP/magic
state. Active-party changes are restricted to reordering the same unique members.
Neither direction transports story progression or party availability.

The [mapping matrix](../overview/mapping-matrix.md) records current ownership.
The [task board](../../plans/task-board.yaml) tracks unfinished work. Earlier
research notes retain historical evidence; they do not define parallel roadmaps.

## Established baseline and next acceptance target

The [runtime experiment](runtime-mapping-corrections.md) demonstrated forward
loading, an in-game DS save, reverse conversion, and a returned SNES load with
the corrected clock. It also exposed level/EXP and combat-cache mismatches
that survived the in-game save. Subsequent [controlled battles and ROM analysis](character-fidelity-validation.md)
resolved EXP, next-level distance, base/effective HP, growth baselines, and combat
stats. Converted-character battles and a returned SNES level-up have now been
observed; general cross-platform story progression remains unsupported.

The [converted gameplay experiment](converted-gameplay-validation.md) records
DS battles, Cyclone use, a learned-tech transition, normal DS save/reload, reverse
conversion, a returned SNES battle/level-up, and a normal SNES save followed by
successful fresh-process reload. All bounded runtime stages are complete. This
is partial acceptance of the broader goal: Cathedral access used an
explicit manual DS position fixture, and the return used an independently
advanced SNES checkpoint. Neither general story transport nor an uninterrupted
converter-only playthrough round trip has been established.

Choose one known-good SNES save and a DS template at a corresponding story point.
Record the source/template hashes, slots, game versions, emulator/core versions,
conversion profile, reports, and expected differences. Keep payloads under
ignored `local-data/` and commit only derived findings and provenance.

1. Load both untouched saves and record party, level, HP/MP, EXP, equipment,
   inventory/key items, learned techs, location, and the next story event.
2. Convert SNES → DS. Review transferred/preserved state and inspect the byte diff.
3. Load the converted DS save. Compare the visible state with expectations,
   complete a battle, advance the chosen event, save in-game, and reload.
4. Convert that in-game DS save back into the original SNES template. Account
   explicitly for fields that reverse conversion preserves instead of transfers.
5. Load the returned SNES save, inspect the same state, battle, save, and reload.
6. Record each observed success or failure in the
   [runtime validation notes](retroarch-runtime-validation.md). A successful
   limited-field round trip is evidence for that fixture, not universal transport.

A same-parser reparse or a matching progression band cannot satisfy these runtime
steps. Do not label unobserved gameplay as verified. If the experiment cannot
reach a step, record the blocker and retain the last reproducible state.

## Prioritize fixes from the experiment

- **Character fidelity:** exercise transferred EXP, growth baselines, HP, and
  combat stats through later level-ups and equipment changes; verify transferred
  techs/TP and magic access through learning and dual/triple use. Consult
  [character validation](character-fidelity-validation.md). The earlier
  [status](status-block-validation.md), [MP](status-mp-archive-pass.md), and
  [EXP](status-exp-archive-pass.md) archive notes retain superseded interpretations.
- **Inventory fidelity:** current merging retains template-only items. Define and
  verify source-faithful handling of shared items and key items before changing
  the [merge contract](inventory-merge-design.md). Reverse ordinary-item
  replacement is implemented; validate its retained key-item/story boundary.
- **Progression fidelity:** identify coupled story/event flags, map/era/position,
  and party availability around the chosen event. Template ranking is a fallback
  selection aid, not progression transfer. Equal story counters do not establish
  checkpoint equivalence. Start with
  [progress validation](progress-validation.md) and
  [controlled-fixture design](progress-map-vs-story-controlled-fixture.md).
- **Reverse coverage:** extend the existing DS → SNES planner and writer as
  fields become verified. Keep DS-only losses explicit; see
  [reverse representability](reverse-representability.md).

The [Cathedral checkpoint probe](cathedral-checkpoint-validation.md) now isolates
recruitment counter/roster/joined state from battle scratch. Next, trace DS scene
consumers and define explicit checkpoint guards before promoting production
story writes. The DS `0x204A` read width is corrected to u8; its interpretation
as an era is still unconfirmed.

Promote one evidence-backed field family at a time, with a focused behavioral
regression and a runtime check when game interpretation matters. Retain failed
hypotheses and raw evidence locally so they do not need to be rediscovered.

## Keep these implementation boundaries

- `src/saveconv/core/` owns conversion plans, policy resolution, reports, and byte
  utilities; `games/chrono_trigger/` owns this game's meanings and offsets.
- Adapters parse into the typed IR without inventing values for unknown fields.
- Field-group planners produce explicit writes, preserves, losses, and issues.
- Capability profiles declare ownership; writers apply only resolved plan writes.
- Direction modules orchestrate parsing, planning, policy, writing, and reporting.
- Patch one destination slot, preserve non-target/opaque bytes, and preserve
  wrapper metadata. Do not widen ownership simply because a value looks plausible.

Refactor only where these boundaries obstruct a concrete conversion or experiment.
Avoid new game/plugin abstractions until Chrono Trigger transport works.

## Verification

For code changes, run the focused tests plus the repository checks:

```sh
uv run ruff check src tests docs
uv run basedpyright
uv run pytest -q
```

Tests should prove meaningful mapping behavior, rejection of unsafe plans,
checksum correctness, and preservation of bytes outside owned writes. Runtime
claims additionally need the observed acceptance steps above. Keep those two
forms of evidence distinct in reports and documentation.
