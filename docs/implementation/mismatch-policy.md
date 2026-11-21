# Mismatch Policy

This document defines feature mismatch, loss, default and decision handling.
The [operator guide](operator-guide.md) describes command options; the
[mapping matrix](../overview/mapping-matrix.md) defines current field ownership.

Invalid character levels outside the native range 1..99 refuse conversion before
equipment-derived stats are computed.

## Core Rule

Never silently invent meaning.

Each field-group planner must end every non-trivial mapping in one explicit outcome:

1. `exact`
2. `derived`
3. `preserve_target`
4. `defaulted`
5. `lossy`
6. `ambiguous`
7. `blocked`

## Outcome Rules

### `exact`

- Confirmed semantic mapping.
- Apply automatically.
- Record in the conversion plan with no prompt.

### `derived`

- Deterministic transform with a documented rule.
- Apply automatically.
- Record the derivation rule and whether it is reversible.

### `defaulted`

- Target has a safe documented default and the source has no direct value.
- Apply automatically.
- Record whether the value came from the template, policy, or a deterministic derivation.

### `preserve_target`

- Source has no safe equivalent and preserving target/template bytes is safer than invention.
- Keep target bytes unchanged.
- Report the preserved target-only feature explicitly. Campaign reports remove
  player-plan preservation notes for carried story, world, keys, Silver Points
  and Cat Food. Their excluded-event notes name only the three untouched bytes;
  derived DS movie, join and cycle state is not reported as preserved.

### `lossy`

- Source meaning cannot be represented exactly in the target.
- Warn by default.
- Record losses in the report. Planners also record restorable values as
  sidecar captures (see [Sidecar Policy](#sidecar-policy)).
- Allow `strict` mode to fail instead of continuing.

### `ambiguous`

- Multiple plausible target values exist.
- Ask in interactive mode.
- In unattended mode, follow explicit policy or fail.
- Record both the question and the final answer.

### `blocked`

- Mapping is insufficiently proven or unsafe.
- Do not write the field.
- Preserve target bytes.
- Surface the blocked reason in both plan and report.

## Decision Ladder

For every candidate field, planners should resolve in this order:

1. `exact`
2. `derived`
3. `preserve_target`
4. `defaulted`
5. `ambiguous`
6. `lossy`
7. `blocked`

Use `preserve_target` before `defaulted` when a target/template value already exists and preservation is safer than invention.

## Policy Profiles

### `strict`

- No undocumented assumptions.
- No clamping, truncation, or downgrade writes.
- Any lossy write is an error.
- Any unresolved ambiguity is an error.
- Blocked fields stay blocked.

### `compatible`

- Recommended default.
- Allow documented low-risk defaults.
- Allow preserving target-only values.
- Allow narrow deterministic downgrades only when fully reported.
- Require explicit user choice for material ambiguity.
- Skip blocked writes with warnings.

### `permissive`

- Allow documented defaults and deterministic downgrades with warnings.
- Use documented fallbacks for ambiguity when the profile explicitly allows it.
- Skip or warn on blocked writes rather than forcing them through.

## Plan Requirements

Every conversion plan must include:

- `writes`
- `preserve_regions`
- `assumptions`
- `losses`
- `decision_requests`
- `applied_decisions`
- `blocked_field_groups`
- `preserved_target_features`
- `warnings`

The plan must say what will not be written and why, not just what will be written.

User-facing interactive prompts may be rendered from `decision_requests`, but `decision_requests` is the normative serialized field.

## Report Requirements

Every conversion report must include:

- source format and slot
- target format and slot
- outcome summary suitable for operator-facing presentation
- low-level diagnostics for exact mapped fields
- low-level diagnostics for preserved target-only features
- assumptions applied automatically
- dropped, clamped, truncated, downgraded, or skipped source semantics
- unresolved decision requests
- applied user or policy decisions

`outcome_summary` is the primary user-facing contract. Arrays such as
`mapped_fields`, `preserved_target_features`, and `blocked_field_groups`
remain normative machine-readable diagnostics that explain the summary.
`sidecar_recommendation` is a machine-readable hint derived from the plan.
It does not mean a sidecar was written; `sidecar_written` and the `sidecar`
report object record actual sidecar activity.

## Sidecar Policy

A restoration sidecar is a bound record, not a second save. Planners emit
`sidecar_captures` only for values they know how to write back: the source
value and the value actually exported. On a return trip, a Chrono Trigger
restoration step may replace the value of a write the return plan already owns
with the captured source value, only when the returning save still holds the
exported value. A changed played value wins. DS-only bag quantities restore the
captured source count (maximum 99), replacing a different template count. Campaign
key restoration may add explicit ID/count writes into the first free entry of an
otherwise equivalent key list, keeping its holes, flags and other entries intact.
Each outcome is a `sidecar_restorations` plan entry.

Binding also requires lineage: monotonic progress markers recorded from the
exported slot must not have decreased in the returning save. SNES's one-byte save
count wraps: a lower count is allowed when play time has not regressed, including
at the saturated clock. A New Game+ start resets the clock on both platforms and the
SNES save count; when the story ancestor shows a first-cycle export and the returning
slot holds the New Game+ latch `0x1CF&10`, those markers may be lower, EXP may not, and
captures the new cycle resets are left out by name
([evidence](m43-ngplus-return-validation.md)). Ignored discovered sidecars report their reason on stderr
and in JSON. `auto` writes and
reads sidecars. `required` additionally rejects any loss that no capture covers,
an unreadable discovered sidecar, and any unusable explicit one. `off` neither
reads nor writes them. Entry types, DS-only ID/count ranges, native equipment
ranges and exact history hex lengths are checked before restoration. A malformed
discovered payload is ignored with a warning in `auto`; `required` or explicit
input refuses it cleanly. File naming, discovery and binding rules are in the
[operator guide](operator-guide.md#restoration-sidecars):

```text
result.sav
result.sav.saveconv.sidecar.json
```

The report's `sidecar_recommendation` exists only when a plan has captures and
names the sidecar's `entries`; unrestorable losses alone do not recommend one.
Keep original saves for the full source state.

## Chrono Trigger Rules

### SNES -> DS

- DS-only state: derived where a DS ROM writer fixes it (join and era bytes), else
  `preserve_target` from the template, or restored from a bound sidecar; reported.
- Names: usually `derived` through encoding conversion.
- Shared ordinary inventory and confirmed equipment/stats: implemented under
  profile-specific rules, with losses and guards rather than guessed mappings.
- Story/location: carried from the source by the campaign profiles (the defaults);
  target-preserved by the `*.default` profiles; the other experimental profiles own
  only their narrow checkpoint/history changes.

### DS -> SNES

- DS-only items, gear and history (Arena, Lost Sanctum, Dimensional Vortex,
  registries, Extras): `lossy` on SNES and reported. The sidecar keeps them, and a
  return to DS restores them by its rules
  ([DS-only history](ds-history-validation.md)).
- Unrepresentable DS names: preserve each individual target name and report the
  loss. Policy options do not authorize truncation in the name planner. A
  sidecar can restore the DS name on return while the retained name is unchanged.
- Story/progress outside the campaign planner's mapping: `blocked`.

## Working Rule For Agents

- Prefer preserving target bytes over invention.
- Prefer deterministic reporting over silent convenience.
- Prefer blocking an unsafe field over guessing.

### Bound DS item lineage (M42)

On a bound DS → SNES → DS return, the restoration file is authoritative for the
DS-only inventory and equipped item set. Template-only DS bag entries are cleared
before captures are restored; displaced template gear is not added to that set.
Captured bag counts return exactly. Captured equipment returns to an unchanged
empty slot, with DS stats recomputed. If SNES play re-equipped the slot, that played
loadout stays and the captured DS piece goes to the bag. A full bag produces an
explicit loss and restoration failure. Blackbird stash history keeps its existing
confiscation/return rule. With no bound restoration file, the DS template's bag
set stays and displaced exclusive gear moves to the bag, with overflow reported.
This policy concerns item membership/counts; DS-only entry order is not restored.

Campaign transfer refuses a primary location outside the shared range `000–1F7`.
Leave the Arena of the Ages, Lost Sanctum or Dimensional Vortex and save on the
world map or at another save point. Stale secondary/tertiary tuples do not refuse
a shared-map save: SNES refreshes them before acting on them. The DS world copies contain coordinates/modes, not another map
ID. Ordinary player-only profiles retain the template location.

Native DS time caps at `99:59:00` (ARM9 `0202C95C`, `0202CA08`); SNES caps
at `99:59:59`. A DS clock exceeding the SNES limit is not a native-produced clock
and campaign conversion refuses it, leading with the clock cause. Player-only
profiles can clamp such raw values with reported loss and sidecar return. Whole
seconds only are preserved.
DS-only record keeping beyond native new-game initialization is reported as one grouped
loss, even with sidecars disabled. Arena monster/training and DS-area progress have
separate losses only when present. Grouped losses name all required capture fields;
`--sidecar required` checks every one. The DS adventure clear count (`D54`, u16)
returns exactly, including captured zero; it does not change the title unlock. Item losses
include the established English item name and native hexadecimal ID.


Technique counts from 0 through 8 and byte-sized learned masks are independent
saved state. A nonmatching pair is carried unchanged with a character-specific
warning, rather than normalized to a different set of techniques. Counts above
eight still refuse complete campaign transfer because they exceed the learning
sequence. This does not establish that every admitted pair is naturally produced.

An unusual completed count of eight also requires the confirmed native maxed-tech
flag: SNES skips learning through this flag. Both Enhasa slots carry it; a missing,
clear or unconfirmed flag refuses technique transport rather than indexing a next tech.
