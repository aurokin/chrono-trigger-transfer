# Implementation Plan

## Goal and current boundary

The goal is faithful Chrono Trigger SNES ↔ DS playthrough transport. Both
conversion directions already parse, plan, patch a destination template, and
recompute checksums. Both now support the confirmed character subset and
shared inventory under direction-specific policies, plus coupled learned-tech/TP/magic
state. Default active-party changes only reorder the same unique members;
default story/location and party availability remain template-owned.
Opt-in Cathedral profiles now transport the narrow recorded recruitment/organ
checkpoint with strict native fingerprints and complete coupled player-state
writes. General progression transfer remains unsupported.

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

The earlier [converted gameplay experiment](converted-gameplay-validation.md) records
DS battles, Cyclone use, a learned-tech transition, normal DS save/reload, reverse
conversion, a returned SNES battle/level-up, and a normal SNES save followed by
successful fresh-process reload. All bounded runtime stages are complete. This
is partial acceptance of the broader goal: Cathedral access used an
explicit manual DS position fixture, and the return used an independently
advanced SNES checkpoint. That earlier trajectory established neither general
story transport nor an uninterrupted converter-only playthrough round trip.

The newer Cathedral profiles replace manual checkpoint edits for the supported
save family. Forward pre-organ SNES → original pre-Frog DS output loaded,
opened the organ passage, won a battle, saved, and reloaded. The played DS save
then converted into the **original pre-Frog SNES template** and loaded with the
passage open, without replaying recruitment or the organ. A Gnasher battle,
normal slot-2 save, and fresh-process reload passed; Crono's EXP advanced
`488 → 504`, with HP `44/135` and the three-member party retained on reload.
The actual forward runtime input was byte-identical to the final profile output.
This new trajectory used no manual save patches or savestates. CT-016 is complete
for the recorded checkpoint family; general faithful transport remains unproven.
See [checkpoint validation](cathedral-checkpoint-validation.md) and the
[operator guide](operator-guide.md#opt-in-cathedral-checkpoint-profiles).

CT-017 also passes the bounded [repeated inventory cycle](repeatable-transport-validation.md):
the battle-earned SNES bag loads on DS, normal use and a shop purchase change its
contents, the purchased bag returns to SNES, and complete depletion survives
normal saving, fresh reload, and a final DS return against a template that still
contains the consumed item. The final DS save also reloads in a fresh process.
The shop return uses source-exact inventory profiles with matched post-organ
templates; story and each template's return location remain preserved.

The next large block should establish a second story-transition family beyond
the organ checkpoint. Capture native before/after saves on both platforms,
trace the coupled event and return-location consumers, implement only confirmed
writes, and complete an original-template gameplay round trip. Include a later
level-up and tech-learning transition in that trajectory to exercise the current
character mappings. Do not generalize the existing fingerprints before this
evidence exists. CT-014's name/resource/timer and disabled-group invariants are
now defined and tested in [partial round-trip invariants](roundtrip-invariants.md).
The active evidence and runtime sequence is in the
[rescue work block](../../plans/rescue-transport.md).

For each additional checkpoint family, choose a known-good SNES save and a DS
template at a corresponding story point, then repeat the acceptance sequence.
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
   checkpoint's runtime evidence record. A successful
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
- **Inventory fidelity:** opt-in `source_inventory` profiles replace ordinary bag
  counts exactly in both directions; Cathedral profiles require that policy.
  Raw validation blocks unsupported, malformed, duplicate, or lossy ordinary
  items. The corrected executable-backed crosswalk retains barter materials
  and other keys with template story state. Native item use and repeated
  transfers pass the [completed work block](../../plans/repeatable-transport.md);
  the [inventory contract](inventory-merge-design.md) defines the boundaries.
- **Progression fidelity:** identify coupled story/event flags, map/era/position,
  and party availability around the chosen event. Template ranking is a fallback
  selection aid, not progression transfer. Equal story counters do not establish
  checkpoint equivalence. Start with
  [progress validation](progress-validation.md) and
  [controlled-fixture design](progress-map-vs-story-controlled-fixture.md).
- **Reverse coverage:** extend the existing DS → SNES planner and writer as
  fields become verified. Keep DS-only losses explicit; see
  [reverse representability](reverse-representability.md).

The [Cathedral checkpoint evidence](cathedral-checkpoint-validation.md) now has
independent DS scene-consumer traces and eight strict reference fingerprints,
including the corrected game-written DS return. The experimental profiles own
only the recorded counter, organ state, two castle pickup bits, nine-entry
roster, joined mask, and same-map coordinates. The original-template
return experiment closes CT-016's bounded acceptance. Broaden to other checkpoints
only with new evidence; CT-011 and CT-012 remain partial.
DS `0x204A` is read as u8; its interpretation as an era remains unconfirmed.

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
