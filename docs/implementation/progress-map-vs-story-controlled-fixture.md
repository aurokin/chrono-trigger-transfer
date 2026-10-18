# Progress Map-vs-Story Controlled Fixture

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

This note preserves a reusable controlled-fixture method for CT-012; it is not
the active work queue. Use the [roadmap](../overview/roadmap.md) to choose a new block.
The [current progress evidence](progress-validation.md) now includes native
Cathedral pairs and ROM tracing; use that note for the latest ownership boundary.
Story and location state are now carried by the campaign profiles (M4, October 17,
2026), so this method is history.

It exists because the archive-only pass narrowed useful watch regions but did
not isolate story-only bytes.

Read this together with:

- [progress-map-vs-story-archive-pass.md](progress-map-vs-story-archive-pass.md)
- [reverse-engineering-scoreboard.md](reverse-engineering-scoreboard.md)
- [open-questions-and-experiments.md](open-questions-and-experiments.md)

## Goal

Separate three kinds of DS progression movement that are still conflated in the
public archive:

1. map change without story advancement
2. story advancement with map held as stable as possible
3. broader progression change with party and resources held as stable as practical

## Family ID

Use one local experiment family directory:

- `local-data/saves/chrono-trigger-ds/progress-map-vs-story/`

Keep all raw saves, inspect snapshots, compare artifacts, and local notes for
this family together.

## Priority Pairs

## Pair A: `map-only`

Question:
- which bytes move when the player changes location without advancing story?

Target shape:

- same slot before and after
- same party
- same equipment
- same inventory
- no story trigger completed between saves
- map and/or packed position changed

Preferred capture:

- two adjacent maps or two safe nearby rooms
- save as quickly as possible before and after to minimize timer drift

Expected value:

- narrows location-only bytes
- helps subtract pure map/position churn from later story-heavy pairs

## Pair B: `story-stable-map`

Question:
- which bytes move when one story trigger advances while map/party/resources stay as stable as possible?

Target shape:

- same slot before and after
- same map if possible, or immediate same-scene post-trigger state
- same party if possible
- no intentional inventory/equipment/menu changes
- one known story trigger completed

Expected value:

- best current path to story/event hotspot narrowing
- highest-value pair in this family

## Pair C: `progression-stable-party`

Question:
- which bytes move across a small progression step when party and resources are held as stable as practical?

Target shape:

- same slot before and after
- no intentional party reorder or roster swap
- no intentional shopping or item use
- minimal elapsed time

Expected value:

- helps distinguish broad progression churn from party/resource contamination

## Watch Regions

These slot-local windows should be checked first in every compare artifact:

- `0x0428..0x042C`
  Map word, X/Y bytes and separately preserved facing candidate
- `0x0D00..0x0FFF`
  Original hotspot lead; keep watching, but do not treat as the only candidate
- `0x10AF..0x1163`
  Recurring staged-pair cluster from the archive-only pass
- `0x13FB..0x15E2`
  Recurring staged-pair cluster from the archive-only pass
- `0x1818..0x18AB`
  Recurring staged-pair cluster from the archive-only pass
- `0x204A..0x2138`
  Historical candidate neighborhood; the campaign profiles now treat `0x204A`
  as a save-mode byte, not an era field

## Naming Convention

Use names that encode:

- pair family
- slot number
- capture order
- short semantic label

Examples:

- `ct-ds-progress-map-only-slot1-before-endoftime.sav`
- `ct-ds-progress-map-only-slot1-after-gate-room.sav`
- `ct-ds-progress-map-only-slot1-before-endoftime.inspect.json`
- `ct-ds-progress-map-only-slot1-after-gate-room.inspect.json`
- `ct-ds-progress-map-only-slot1-before-endoftime__vs__after-gate-room.compare.json`

- `ct-ds-progress-story-stable-map-slot1-before-trial-trigger.sav`
- `ct-ds-progress-story-stable-map-slot1-after-trial-trigger.sav`

## Capture Workflow

1. Save the `before` DS raw save into the family directory.
2. Add or update the family `fixtures.manifest.json` entry with:
   `experiment.family = "progress-map-vs-story"`,
   `experiment.role = "before"`, and
   `experiment.focus_domains = ["progress"]`.
3. Run:
   `uv run ct-convert inspect-ds-raw before.sav`
4. Run:
   `uv run ct-convert snapshot-ds-raw before.sav`
5. Make exactly one intended in-game change.
6. Save the `after` DS raw save into the same family directory.
7. Add or update the paired manifest entry with the same
   `experiment.family`, `experiment.role = "after"`, and the same
   `focus_domains`.
8. Run:
   `uv run ct-convert inspect-ds-raw after.sav`
9. Run:
   `uv run ct-convert snapshot-ds-raw after.sav`
10. Run:
   `uv run ct-convert compare-ds-raw before.sav after.sav > pair.compare.json`
11. Run:
   `uv run ct-convert validate-fixture-manifest fixtures.manifest.json`
12. Add a short analysis note beside the pair.

When reviewing `pair.compare.json`, check these fields first:
- `exploration.experiment_assessment.change_profile`
- `slot_changes[*].watch_window_hits`
- `slot_changes[*].status_candidate_family_hits`

For this family, the preferred early outcome is `progression_hotspot_probe` or
an unusually clean `movement_bundle`, not a broad contaminated diff.
Treat `progression_hotspot_probe` narrowly: it should mean one confirmed
progress value moved alongside unknown slot bytes, not a multi-value progress
pair that is already noisy. Unchanged control pairs should now read as
`no_op_baseline`.

## Required Local Notes Per Pair

Each pair should record:

- emulator and region
- exact slot number
- exact in-game action
- what was intentionally held constant
- what contamination still occurred
- which watch regions changed
- whether the pair is clean enough for promotion

## Cleanliness Gate

A pair is good enough to guide promotion only when:

- the same slot is used before and after
- the visible intended variable actually changed
- unrelated semantic churn is minimal and documented
- the compare output does not show obvious accidental party/resource/menu contamination

Reasons to reject a pair as primary evidence:

- party changed when party was not the variable
- shopping, inventory, or equipment changed
- multiple story triggers fired
- the save was made after long uncontrolled elapsed time
- a second map transition or scene transition happened beyond the intended one

## Expected Deliverables

The first successful pass of this family should leave behind:

- one clean `map-only` pair
- one best-effort `story-stable-map` pair
- one best-effort `progression-stable-party` pair
- one local family analysis note summarizing what each pair did or did not prove

## Promotion Rule

Controlled-pair correlation alone does not authorize writes. A proposed field
needs independent producer/consumer evidence and a bounded ownership contract,
in addition to these fixture-quality requirements:

1. the same candidate range moves coherently across at least one clean controlled pair
2. the movement fits the intended semantic change better than timer, party, or resource contamination
3. the finding is written up in repo-owned docs
4. an automated test can represent the promoted boundary honestly

If the family only narrows hotspot ranges but still does not isolate a field,
that still counts as useful progress. Record the negative result and use it to
design the next fixture more tightly.
