# Conversion Strategy

This file is the core implementation recommendation.

## Recommended current strategy

Use **SNES IR + DS template slot patching**.

### Inputs
- SNES raw save (`.srm` or raw `.sav`)
- source SNES slot index (`0..2`)
- DS template save (raw `.sav` or `.dsv`)
- target DS slot index (`0..2`)

### Output
- DS save of the same wrapper type as the input template, unless the CLI explicitly asks for raw output.

## Pipeline

### Step 1 — parse and validate SNES
- file size / slot count checks
- checksum validation
- decode the chosen SNES slot into IR

### Step 2 — parse and normalize DS template
- if `.dsv`, unwrap to raw
- validate header marker
- extract target slot view
- keep a full copy of the original raw bytes for later byte-preservation assertions

### Step 3 — build an explicit patch plan
The patch plan should list exactly which DS fields will be written and which fields are preserved, dropped, assumed, or require user choice.
That planner detail should stay machine-readable, but the primary user-facing
result should collapse back down into one `outcome_summary` that says what
transferred, what stayed preserved, what remains blocked, and whether the
continuation still looks believable. That summary should also say whether the
plan is resolved for execution or still waiting on operator decisions.

For the shipped default migration path, the patch plan should include the
currently owned DS write surface:
- character names
- Epoch name
- money
- save count
- active party
- confirmed character status fields
- template-aware inventory merge
- confirmed timer fields

Everything else should remain `preserve_target` or `blocked`, depending on the
mismatch policy outcome and current validation boundaries.

### Step 4 — apply patch plan to exactly one target slot
Patch only the chosen target slot inside the DS template.

### Step 5 — recompute that slot checksum
Do not touch other slot checksums unless those slots changed.

### Step 6 — rewrap if needed
If the input DS file was `.dsv`, wrap the updated raw bytes back into a `.dsv`.

### Step 7 — run byte-preservation assertions
Assert:
- non-target slots unchanged
- unknown header bytes unchanged
- unknown tail bytes unchanged

## Why template-first is the right default

The DS save has:
- known owned bytes,
- likely shared/global bytes,
- DS-only extra-content state,
- unknown/unmapped regions.

A template-first approach preserves all of that while still enabling useful migration.

## Initial mapping policy

## 1. Money / gold
Map SNES gold directly into DS `Money` with range clamp to DS editor’s observed bounds.

### Recommended rule
- read SNES gold as unsigned integer
- clamp to `[0, 9_999_999]`
- write DS local offset `0x0D44`

## 2. Save count
Map SNES save count to DS local offset `0x0D48`.

### Recommended rule
- widen to DS `u32`
- preserve numeric value if possible
- clamp only if a UI/storage limit is observed in testing

## 3. Active party
Map SNES active party to DS party slots at:
- `0x0D38`
- `0x0D39`
- `0x0D3A`

### Verified roster order
The DS editor proves these are the party bytes, and the current public/local raw-save corpus now corroborates the playable roster order:

```text
0 Crono
1 Marle
2 Lucca
3 Robo
4 Frog
5 Ayla
6 Magus
0x80 empty padding marker
```

### Shipping rule
Default party writes only reorder the same unique active members in the decoded target.
Membership changes preserve the target and report loss, avoiding duplicate
reserve or unavailable characters. Default profiles preserve reserve slots and joined flags.
The opt-in [Cathedral profiles](../implementation/cathedral-checkpoint-validation.md)
write the recorded coherent roster/joined state only after strict native-state
and complete coupled player-state checks.

## 4. Character names
Map the 7 playable character names from SNES name storage into the 7 DS character-name buffers.

### Recommended rule
- decode SNES 6-byte custom names to Unicode
- encode to Shift_JIS
- reject encoded names longer than the 10-byte field
- zero-pad remaining bytes in the 10-byte field
- leave the unused bytes in the 16-byte name stride alone unless a stronger source later says they are safe to zero

## 5. Epoch name
Map the 8th SNES name slot to DS local offset `0x0D08`, text length 10.


## Cross-version mismatch policy

The planner must classify every candidate field using the mismatch policy from `../implementation/mismatch-policy.md`.

Allowed per-field outcomes:
- `exact`
- `derived`
- `defaulted`
- `preserve_target`
- `lossy`
- `ambiguous`
- `blocked`

### Default recommendation
Use policy profile `compatible` unless the caller explicitly requested `strict` or `permissive`.

### Required planning behavior
For each field group, the plan generator must emit not only writes but also:
- assumptions made automatically,
- losses or downgrades,
- target-only features preserved from the template,
- `decision_requests` for ambiguous mappings,
- blocked reasons for fields not yet safe to map.

### Important implementation rule
If a field is materially ambiguous and there is no documented low-risk default, the converter must not silently pick one. It must either:
- emit `ambiguous`, or
- skip the field with a clear warning, depending on the selected policy.

## Remaining default-path exclusions

These exclusions now describe the remaining blocked surface for the shipped
default migration path. Confirmed character-status fields, timer mirroring, and
template-aware inventory writes are already part of the default DS migration
profile. Default location/story writes remain blocked; the opt-in Cathedral
profiles own only the fingerprint-bound counter, organ state, and tested same-map
coordinates. General location/story compatibility remains unresolved.

### Do not map location / world / coordinates yet
DS map and packed position can be read, but cross-version story/era consistency
and safe write ownership remain unresolved.

### Do not map unresolved character fields yet
The current default migration profile writes the confirmed subset of DS
character fields including EXP/next-level distance, HP/MP, growth baselines,
base/current stats, shared equipment, and guarded coupled tech/TP/magic state.
Unknown character flags remain preserved. [Character validation](../implementation/character-fidelity-validation.md)
supersedes the earlier EXP and HP-mirror interpretations.

## Patch ownership table

| Field | SNES source confidence | DS target confidence | Written by current default? |
|---|---|---|---|
| Gold | high | high | yes |
| Save count | high | high | yes |
| Character names | high | high | yes |
| Epoch name | high | high | yes |
| Active party | high | high | yes |
| Inventory | high | medium-low | yes |
| Equipment | high | runtime-corroborated subset | yes |
| Character stats, HP/MP, level | high | runtime-corroborated subset | yes |
| Story flags | Cathedral counter/organ confirmed; others unknown | Same bounded evidence | no |
| Map position | Confirmed layout; broader semantics unresolved | Confirmed layout; broader semantics unresolved | no |
| Timer | medium | corroborated | yes |

## Required verification before enabling more fields

### Inventory
Need:
- DS item dictionaries,
- renamed-item normalization,
- category placement rules,
- evidence that all relevant IDs are stable.

### Stats
Need:
- DS block field map,
- controlled-save diff confirmation,
- safe handling for temporary buffs/current-vs-base values.

### Story progress
Need:
- DS story/event flag map,
- understanding of DS-only flags,
- safe rules for NG+/postgame/extras.

## Failure modes to prevent

- writing to the wrong DS slot
- recalculating the wrong checksum scope
- zeroing unknown name-stride bytes without proof
- carrying SNES assumptions into DS-only fields
- discarding DS tail data
- silently treating `.dsv` footer bytes as part of the raw game payload



## Mismatch and lossiness handling

The conversion strategy must explicitly classify every non-trivial mapping as one of:
- `exact`
- `derived`
- `defaulted`
- `preserve_target`
- `lossy`
- `ambiguous`
- `blocked`

### Rules
- **exact / derived**: apply automatically
- **defaulted**: keep the target template default and report it
- **preserve_target**: keep the target/template bytes unchanged and report the preserved feature
- **lossy**: warn and optionally write a sidecar
- **ambiguous**: ask the user in interactive mode, or follow the configured unattended policy
- **blocked**: preserve bytes and refuse to guess

### Important example for future DS -> SNES
When DS-only state cannot fit into SNES, the output should be:
- a valid SNES save, and
- optionally a sidecar containing the dropped DS-only meaning and the resolution decisions used during conversion.

That design preserves portability while keeping future reverse expansion possible.

## Recommended preflight UX

Before applying writes, build and show a structured preflight summary:
- transferred groups
- preserved groups
- blocked groups
- continuation posture
- diagnostics on demand for exact writes, losses, assumptions, and decisions

The writer should only run after the ambiguity set is empty or resolved by policy.
