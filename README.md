# Chrono Trigger Save Conversion Spec Folder

This folder is a handoff package for a coding agent building **Chrono Trigger save conversion**, with **Chrono Trigger SNES → Chrono Trigger DS** as the only active shipping target.

The pack now does two things at once:
- it keeps the first deliverable tightly scoped to Chrono Trigger SNES → DS,
- and it explicitly defines seams for later **Chrono Trigger DS → SNES** work and later **other-game adapters**.

## What this folder is for

Build a safe, testable converter that can move a Chrono Trigger save **from SNES-era SRAM into a DS save slot** without corrupting the DS file or wiping DS-only content.

At the architecture level, the implementation should also be able to grow into:
- **Chrono Trigger DS → SNES**,
- other Chrono Trigger target families,
- other game-specific converters that reuse the same core patch-planning, validation, diffing, and reporting machinery.

## Most important conclusion

A full “rewrite the entire DS save from scratch” approach is **not** the right first move.

The DS side is only **partially mapped** from public sources:
- the visible slot layout is known,
- the per-slot checksum rule is known,
- several high-value offsets are known,
- item category block ranges are known,
- but major parts of story/state/stat data remain unmapped or only loosely understood.

Because of that, the safest v1 is:

> **template-first conversion**  
> Read a valid DS save template, replace only confirmed transferable fields inside one chosen slot, recompute that slot checksum, and preserve all other bytes verbatim.

That design keeps DS-only content and opaque regions intact while still letting the converter become useful early.

The same design choice also helps future reverse work:
- **SNES → DS** can patch a DS template slot,
- **DS → SNES** can later patch an SNES template slot or synthesize a slot only where the format is fully owned.

## Recommended MVP

Input:
1. a raw SNES `.srm` / `.sav` file,
2. a raw DS `.sav` file or a DeSmuME `.dsv` file,
3. a source slot index (SNES 0..2),
4. a target slot index (DS 0..2).

Output:
- a DS save with the chosen slot patched in a controlled way.

### Fields that are strong candidates for v1
- active party (after one verification pass on DS ID ordering),
- character names,
- Epoch name,
- money / gold,
- save count.

### Fields that should stay out of v1 until mapped better
- story flags,
- map / location / coordinates,
- DS-only extra-content state,
- most character stats on DS,
- inventory/equipment until a reliable SNES↔DS item-ID crosswalk exists.

## Architecture stance

The implementation should be organized into **small, testable units** with these boundaries:
- **format adapters** parse and serialize native save blobs,
- a **Chrono Trigger canonical IR** holds game-level meaning,
- **field planners** decide what can safely map per field group,
- **target writers** only apply explicit patch plans,
- **core utilities** handle checksums, wrappers, byte diffs, validation, and reports.

That shape makes it practical to add:
- a second direction (**DS → SNES**) without rewriting the parser layer,
- a second game without mixing unrelated item tables, field offsets, or checksum logic into the Chrono Trigger modules.


## Feature mismatch stance

When one version has data the other does not, the converter should not improvise silently.

The default policy is:
- make a documented assumption only when it is low-risk,
- warn whenever data will be changed, clamped, truncated, skipped, downgraded, or dropped,
- preserve target-only/template-only state when preservation is safer than invention,
- require a user decision when the mapping is materially ambiguous.

This is formalized in:
- `12-feature-mismatch-and-loss-policy.md`
- `schemas/conversion-policy.schema.json`
- `schemas/conversion-decision-bundle.schema.json`

## Folder map

- `00-scope-and-goals.md` — product scope and non-goals
- `01-research-summary.md` — deep-research conclusions and confidence levels
- `02-file-format-snes.md` — normative SNES format notes
- `03-file-format-ds.md` — normative DS format notes
- `04-canonical-ir.md` — direction-neutral Chrono Trigger internal representation
- `05-conversion-strategy.md` — recommended SNES→DS pipeline
- `06-mapping-matrix.md` — what maps now vs later
- `07-implementation-plan.md` — coding-agent work order and repository shape
- `08-test-plan.md` — test and fixture strategy
- `09-open-questions-and-experiments.md` — blocked or deferred reverse-engineering work
- `10-future-phases-architecture.md` — explicit reverse- and multi-game-ready architecture guidance
- `12-mismatch-and-lossiness-policy.md` — rules for assumptions, warnings, user choice, and sidecars when formats differ
- `sources.md` — source register with URLs
- `agent-task-board.yaml` — machine-readable task list
- `schemas/chrono-trigger-ir.schema.json` — JSON Schema for the direction-neutral Chrono Trigger IR
- `schemas/conversion-plan.schema.json` — JSON Schema for explicit patch/write plans
- `schemas/conversion-policy.schema.json` — JSON Schema for strict/compatible/permissive conversion policy
- `schemas/conversion-decision-bundle.schema.json` — JSON Schema for user/agent-supplied ambiguity resolutions
- `data/confirmed_snes_offsets.json` — machine-readable confirmed SNES offsets
- `data/confirmed_ds_offsets.json` — machine-readable confirmed DS offsets
- `data/snes_name_table_subset.json` — machine-readable subset of the SNES save-name text table
- `data/conversion_decisions_example.json` — example non-interactive decisions file for ambiguous mappings
- `appendices/snes-name-encoding.md` — practical SNES name-decoding notes
- `appendices/pseudocode.md` — checksum and wrapper pseudocode

## Hand-off guidance for the coding agent

Start with:
1. core interfaces,
2. format adapters,
3. validators,
4. checksum and wrapper roundtrips,
5. patch-plan generation,
6. template-first writer.

Only then start turning on new field mappings.

If a field is not backed by a source in this folder, treat it as **unknown**, not “probably okay”.

If a future phase needs DS → SNES, do **not** fork the codebase or build a second pipeline. Add a second direction module that reuses:
- the same Chrono Trigger canonical IR,
- the same field-planner contracts,
- a different target capability profile,
- a different target writer.


## Mismatch-handling rule

When a feature exists in one format but not the other, use this decision order:
- auto-map exact or derived values
- keep safe target-only defaults and report them
- warn on lossy drops or forced transformations
- ask the user only when multiple plausible outputs exist
- block unsafe/unresearched writes rather than guessing

For future DS -> SNES support, the preferred design is to optionally emit a sidecar that preserves DS-only source meaning that cannot fit inside an SNES save slot.
