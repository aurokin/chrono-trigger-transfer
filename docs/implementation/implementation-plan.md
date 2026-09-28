# Implementation Plan

## Goal and current boundary

The goal is faithful Chrono Trigger SNES ↔ DS playthrough transport. Both
conversion directions already parse, plan, patch a destination template, and
recompute checksums. Both now support the confirmed character subset and
shared inventory under direction-specific policies, plus coupled learned-tech/TP/magic
state. Default active-party changes only reorder the same unique members;
default story/location and party availability remain template-owned.
Opt-in Cathedral and rescue profiles transport their recorded recruitment/organ
and post-farewell checkpoints with strict fingerprints and complete coupled
player-state writes. General progression transfer remains unsupported.

The [mapping matrix](../overview/mapping-matrix.md) records current ownership.
The [task board](../../plans/task-board.yaml) tracks unfinished work. Earlier
research notes retain historical evidence; they do not define parallel roadmaps.

## Next achievable blocks

The [campaign work plan](../../plans/campaign-transport.md) breaks the remaining
work into reusable reload checks, a campaign evidence map, retained fair history,
the first return through time, broader character behavior and independent release
acceptance. The [campaign map](../../data/campaign_progression_map.json) records
later work packages separately from the location-based template bands.

CT-019 and CT-020 established the reload runner and campaign evidence map.
Independent native controls now cover rescue, Marle recovery, return to 1000 AD,
all seven trial votes and the first prison parcel, including repeat denial after
reload. CT-022 now completes the bounded first-return acceptance block. Opt-in
cat/candy transport exchanges only those choices between exact post-Marle
references; it does not advance progression. Both converted directions and an
actual game-written SNES → DS → SNES round trip pass through the first parcel
and repeat checks. Gameplay exposed and resolved blank-name dialogue bugs.
See the [current acceptance record](cat-candy-transport-validation.md) and
[name-codec evidence](name-codec-validation.md). Broader fair resources,
household behavior and arbitrary campaign transport remain open.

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

The second transition now has opt-in `chrono_trigger.ds.rescue_experimental`
and `chrono_trigger.snes.rescue_experimental` profiles. They accept only the
recorded post-farewell counter-`0x1C` family before Marle rejoins, at world map
`0x01F1`, coordinates `(35,26)`, with roster `00 02 84 84 01 80 80 80 80` and
joined mask `0xE8`. The independent DS original-save control has completed
Yakra, Queen return, farewell, normal save and fresh reload. The SNES reference
is a played converted descendant; its provenance remains distinct.

Rescue ownership is counter `1C`, farewell `A1&20`, Hall latch `F3&08`, conveyor
`FE&08`, puzzle `FF&16`, the three source pickup flags, full roster/joined mask,
and same-map X/Y. Exact reference admission retains the existing fingerprint
masks and complete player-state coupling. Fair/trial history, key items,
secondary location tuples and other opaque state remain target-owned. Neither
pre-farewell `1C` nor post-Marle `21` is an accepted source stage.

All 11 offline cases pass. Both converted directions have passed immediate
normal save/fresh reload before any map transition, then castle reentry without
farewell replay, Marle recovery, ordinary battle, and normal save/fresh reload.
The reverse leg uses the forward conversion's game-written DS save rather than
substituting the native DS control. Both converted Cathedral revisit branches also pass the open passage, conveyor,
Hall-latch reset and empty rescue altar checks, followed by normal save and fresh
reload. See the [rescue validation record](../../data/rescue_transport_validation.json). Do not infer general progression support from these bounded checks.

The completed evidence and recorded limits are in the
[rescue work block](../../plans/rescue-transport.md). Later level-up and
tech-learning checks remain useful character-fidelity targets, without widening
checkpoint admission. CT-014's name/resource/timer and disabled-group invariants
are defined and tested in [partial round-trip invariants](roundtrip-invariants.md).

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
  counts exactly in both directions; Cathedral and rescue profiles require that policy.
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
independent DS scene-consumer traces and strict reference fingerprints,
including the corrected game-written DS return. The Cathedral profiles own
only the recorded counter, organ state, three pickup bits, nine-entry
roster, joined mask, and same-map coordinates. The original-template
return experiment closes CT-016's bounded acceptance. Broaden to other checkpoints
only with new evidence; the rescue profiles add only the separate bounded family
described above. CT-011 and CT-012 remain partial.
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
