# Conversion Strategy

This file describes the implemented template-first conversion strategy. The
[mapping matrix](mapping-matrix.md) records exact ownership and its limits.

## Recommended current strategy

Both directions parse the source into the shared IR and patch one destination
template slot through an explicit plan. The forward pipeline below produces DS
saves; `ds-to-snes` applies the same boundaries through the SNES writer.
Neither default direction transports general story/location state.

### Inputs
- SNES raw save (`.srm` or raw `.sav`)
- source SNES slot (CLI `1..3`; internal index `0..2`)
- DS template save (raw `.sav` or `.dsv`)
- target DS slot (CLI `1..3`; internal index `0..2`)

### Output
- DS save matching the template's wrapper type unless an explicit raw/DSV output format is requested.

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
- active-party reordering within the same unique members
- confirmed character status fields
- guarded coupled learned-tech, TP, and magic-access state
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

## Implemented mapping policy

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
The corpus establishes the active roster order; independent SNES and DS code
traces also establish inactive IDs and retained native positions:

```text
0 Crono
1 Marle
2 Lucca
3 Robo
4 Frog
5 Ayla
6 Magus
0x80..0x86 inactive Crono..Magus, retaining the low character ID
```

`0x80` must not be treated as an interchangeable empty marker for every
inactive entry. Values `0x87..0xFF` remain unsupported. See
[roster evidence](../../data/story_roster_static_evidence.json) and
[DS rescue evidence](../../data/ds_rescue_scene_evidence.json).

### Shipping rule
Default party writes only reorder the same unique active members in the decoded target.
Membership changes preserve the target and report loss, avoiding duplicate
reserve or unavailable characters. Writes use only the target's active native
positions and leave inactive bytes untouched. Sparse parties require matching
native-position metadata; unknown high-bit IDs prevent ordinary party writes.
Default profiles preserve reserve slots and joined flags.
The opt-in [Cathedral profiles](../implementation/cathedral-checkpoint-validation.md)
write the recorded coherent roster/joined state only after strict native-state
and complete coupled player-state checks.

## 4. Character names
Map the 7 playable character names from SNES name storage into the 7 DS character-name buffers.

### Implemented rule
- decode SNES 6-byte custom names to Unicode
- encode to Shift_JIS
- encode canonical empty as five ASCII spaces; DS name decoding normalizes only entirely ASCII-space names back to empty
- preserve the individual target name with an explicit loss if Shift_JIS encoding fails or exceeds 10 bytes; other representable names may still transfer
- zero-pad remaining bytes in the 10-byte field
- leave the unused bytes in the 16-byte name stride alone unless a stronger source later says they are safe to zero

## 5. Epoch name
Map the 8th SNES name slot to DS local offset `0x0D08`, text length 10.
It uses the same per-name preservation rule. Reverse conversion maps only
fullwidth ASCII and ideographic spaces to their narrow forms, records that as a
derived assumption, and writes at most five supported SNES glyphs. Encoding or
length failure preserves that individual target name with explicit loss.
Incomplete or unconfirmed source names do not produce name writes. Experimental
history profiles require all names, so a preserved name blocks their output.

## 6. Inventory and characters

The shared item crosswalk and direction-specific planners are implemented.
Default forward ordinary inventory merges with the template; default reverse
ordinary inventory replaces shared counts while preserving template keys and
opaque IDs. Both formats already exclude equipped copies from the bag, so
equipment is transferred separately without subtracting it from bag counts.

Opt-in `source_inventory` and experimental history profiles require exact shared
source ordinary counts, remove items absent from the source, and reject uncertain
raw inventory. Key-item bytes remain from the template, with source differences
reported. See the [inventory contract](../implementation/inventory-merge-design.md)
for category boundaries, validation, and loss handling.

Character planners transfer the confirmed level, EXP/countdowns, current/base/
effective HP, MP, growth baselines, base/current stats, equipment, and guarded
tech state. Unknown flags remain preserved. Mapping and bounded gameplay evidence
are recorded in [character validation](../implementation/character-fidelity-validation.md)
and the [mapping matrix](mapping-matrix.md).


## Cross-version mismatch policy

The planner classifies candidate fields using the
[mismatch policy](../implementation/mismatch-policy.md).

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
profile. Default location/story writes remain blocked. Opt-in
[Cathedral](../implementation/cathedral-checkpoint-validation.md) and
[rescue](../implementation/rescue-progression-evidence.md) profiles own only
their fingerprint-bound transitions, matched pickups, coherent roster/joined
state and tested coordinates. The separate
[cat/candy experiment](../implementation/cat-candy-transport-validation.md)
owns two same-stage event masks and does not advance the checkpoint. Separate
[Silver Points profiles](../implementation/silver-points-transport-validation.md)
own the balance byte between reviewed early-fair world-save families while
preserving trial choices and household state. General
location/story compatibility remains unresolved.

### Default location and broader progression remain preserved
DS map and packed position can be read, but cross-version story/era consistency
outside the exact reviewed families remains unresolved. The experimental exceptions
do not authorize arbitrary coordinates, maps, rosters, or whole event buffers.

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
| Active party | confirmed IDs/native positions | confirmed IDs/native positions | same-member reorder only |
| Ordinary inventory | shared crosswalk confirmed | shared crosswalk confirmed | direction/profile-specific policy |
| Key inventory | shared crosswalk confirmed | shared crosswalk confirmed | preserved from template |
| Equipment | high | runtime-corroborated subset | yes |
| Character stats, HP/MP, level | high | runtime-corroborated subset | yes |
| Story flags | Cathedral counter/organ and three pickup flags confirmed; others unowned | Same bounded evidence | no |
| Map position | Confirmed layout; broader semantics unresolved | Confirmed layout; broader semantics unresolved | no |
| Timer | medium | corroborated | yes |

## Required verification before enabling more fields

### Inventory
The shared crosswalk, categories, and strict ordinary transport are implemented.
Remaining work is broader regional/runtime validation and explicit treatment of
DS-only items and key-item/event coupling. Do not infer portable meaning for
unknown IDs or opaque entry bytes.

### Stats
The confirmed field map and current/base/effective distinctions are implemented
and have bounded battle, learning, and level-up evidence. Broaden gameplay
coverage across equipment effects and states; unknown status bits remain unowned.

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

### Implemented DS → SNES boundary
`ds-to-snes` writes an accepted plan into one SNES template slot;
`ds-to-snes-report` provides planning separately. Reports identify DS-only losses,
preserved destination state, and sidecar recommendations. A sidecar recommendation
does not mean that the lost state was restored in SNES or a sidecar was written.
See [reverse representability](../implementation/reverse-representability.md).

## Recommended preflight UX

Before applying writes, build and show a structured preflight summary:
- transferred groups
- preserved groups
- blocked groups
- continuation posture
- diagnostics on demand for exact writes, losses, assumptions, and decisions

The writer should only run after the ambiguity set is empty or resolved by policy.
