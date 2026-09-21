# Reverse Representability

DS -> SNES already has a limited template writer. This table defines which DS
semantic groups are:

- shared with SNES,
- blocked by unresolved mapping,
- inherently lossy because the DS has concepts the SNES does not.

Use this note to keep reverse work honest and to stop spending reverse-
engineering time on fields that can never become exact.

See [runtime mapping corrections](runtime-mapping-corrections.md) for the
corrected HP/MP/level, accuracy/evasion, and SNES equipment map.

## Current Reverse Posture

The current safe starting point for DS -> SNES is:

- source decode and reporting now
- minimal reverse writing for the owned field set now exists
- wider reverse writing only after the next semantic gaps are closed
- reverse reports now emit explicit blocked/lossy diagnostics for the non-owned
  character and inventory surface instead of only naming the blocked groups

That means this table is about representability first, not writer readiness.

## Field-Group Table

| Field group | SNES equivalent | Current evidence | Reverse class now | First reverse-phase disposition |
|---|---|---|---|---|
| Character names | yes | confirmed | `derived` | include in reverse MVP |
| Epoch name | yes | confirmed | `derived` | include in reverse MVP |
| Gold | yes | confirmed | `exact` or `lossy` if clamped | include in reverse MVP |
| Save count | yes | confirmed | `exact` or `lossy` if clamped | include in reverse MVP |
| Active party | yes | confirmed | `exact` | include in reverse MVP |
| Confirmed level / HP / base stats / current stats | yes | confirmed on DS read-side, but outside the current reverse write surface | `blocked` | keep out of first reverse slice |
| Confirmed equipment slots | partial | confirmed on DS read-side, reverse target rules not finished | `blocked` | keep out of first reverse slice |
| Shared inventory categories | partial | forward crosswalk confirmed, reverse write path not defined | `blocked` | keep out until reverse planner + policy are explicit |
| Play time | yes | confirmed on DS read-side | `derived` or `lossy` if clamped | include in reverse-report MVP; still the only owned progress field |
| EXP at `+0x1C` | partial | candidate only, preserve-target on forward writes | `blocked` | keep out of reverse MVP |
| Current/max MP | yes | corrected DS read-side mapping; reverse writes not yet owned | `blocked` | extend only with explicit reverse planner coverage |
| Remaining unmapped status bytes | unknown | preserve-target | `blocked` | investigate only with a concrete hypothesis |
| Map/location | partial | read-safe only | `blocked` | keep out until story/era semantics are closed |
| Packed position | partial | read-safe only | `blocked` | keep out until safe-spawn rules are justified |
| Era/world | partial | candidate only | `blocked` | keep out of reverse MVP |
| Story/event flags | partial but unmapped | blocked | `blocked` | keep out of reverse MVP |
| Arena state | no | DS-only | `lossy` | report and preserve in sidecar when practical |
| Lost Sanctum progress | no | DS-only | `lossy` | report and preserve in sidecar when practical |
| Dimensional Vortex progress | no | DS-only | `lossy` | report and preserve in sidecar when practical |
| Cat Food and other DS-only resources | no clear SNES equivalent | mixed | `lossy` or `blocked` depending on certainty | classify explicitly before reverse writing |
| SNES template bytes with no DS source | target-only | structural | `preserve_target` | keep unchanged in compatible reverse mode |

## Minimal Reverse MVP

The first honest DS -> SNES owned write surface is now:

- character names
- Epoch name
- gold
- save count
- active party
- play time

Everything else should remain blocked, lossy, or preserve-target in the first
reverse planning/reporting slice.

## What This Means For Reverse Engineering

Some reverse work is worth doing now:

- close shared-field decode/report boundaries
- build dry-run report plumbing
- classify DS-only systems as `lossy`, `blocked`, or sidecar-backed

Some reverse work is not worth doing now:

- chasing exact SNES equivalents for DS-only side-content
- pretending map or story state is nearly ready when it is still blocked
- widening the reverse MVP beyond the six confirmed low-risk field groups

## Readiness Rule

DS -> SNES should move in this order:

1. representability table
2. reverse dry-run/report-only planner
3. minimal reverse writer for the owned MVP fields
4. only then consider wider reverse ownership
