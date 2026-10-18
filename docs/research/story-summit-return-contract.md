# Separate summit return contract

Retired on October 17, 2026 (M7) with the story-crossing profiles and replaced by
the campaign profiles, which convert its available recorded inputs.

Implemented October 9, 2026. Converted gameplay acceptance was still pending at
retirement.
The [native SNES producer](../implementation/native-denadoro-summit-snes-validation.md)
and [native DS producer](../implementation/native-denadoro-summit-ds-validation.md)
establish independent summit endpoints. Their completed-room consumers are
recorded separately for [SNES](../implementation/native-denadoro-summit-snes-consumer-validation.md)
and [DS](../implementation/native-denadoro-summit-ds-consumer-validation.md).
Native endpoints cannot stand in for an actual converted return lineage.

## Owned unit and prerequisites

The existing `story_crossing_experimental` profiles dispatch a separate
sidecar-backed ancestor `5D` / played source `60` / original template `5D`
contract. This does not extend the packaged stage-3b window or the Tata tail.
Default profiles retain their existing ownership.

| Normalized event | Ancestor / original template | Played summit source / planned output |
| --- | --- | --- |
| `000` | `5D` | `60` |
| `074` | `00` | `03` |
| `0F3` | `00` | `20` |
| `1F3` | `00` | `10` |

All other normalized event bytes must hold. Entire optional-history byte `007`
must be zero in every role. Excluded events `14C`, `1EC` and `1EE` remain
target-owned; the output is checked for their exact preservation.

The readable sidecar must include its export context. Game, opposite direction,
both selected slot identities and experimental profiles must match the return.
Supported DS raw/DSV wrapper identities are equivalent in that context; unknown
format identities refuse. The original normalized story and settled slot hash
must match the target template, rejecting a fork. These checks bind metadata;
they are not cryptographic proof that a person played the source.

Ancestor and original template use primary `1F1(53,73,1)` or
`1F1(54,74,1)`, with secondary `091(20,31,0)` and tertiary `091(19,30,0)`.
The ancestor's full location triple must match the original template. The
source must have exactly `1F1(49,74,1)`, `097(8,0,1)` and `097(5,27,4)`.
All roles must pass the world-save predicate. DS world modes remain
target-owned; source world copies are transported through the existing location
writer, without copying mode `02` over the receiving template's mode.

Roster, joined mask and stable key bytes must hold across all roles. The source
must have exactly one ordinary bag Bent Sword (`50`), the target none, with
neither having it equipped. Ordinary inventory must be unambiguous. Complete,
loss-free coupled player transfer is required, including guarded technique state.

The planner checks the complete explicit event/location write unit and the
resolved output's events, three locations, world validity, unchanged membership
and keys, source-exact ordinary bag, sword count and excluded-event preservation.
An unchanged target byte cannot conceal a missing required write. Reports label
the separate contract and retain a warning that converted gameplay is pending.

## Gameplay still required

This gate was not completed before retirement. Both actual converted Tata
return families must earn the summit award by ordinary play, make a normal
world save and pass fresh reloads. Those immutable
game-written `60` saves must return onto their original `5D` templates with the
matching sidecars. Each receiving platform must pass immediate save/reload,
completed-room and former-sword non-repeat checks, and ordinary wind return.
Both return orders are required. Synthetic byte tests and native consumers
establish neither converted lineage nor whole-campaign fidelity.

The October 9 power outage ended both unsaved converted ascent sessions before
a summit source save existed. Their captures remain observations, but replay
must start from their immutable normal Tata saves in fresh sessions. No live
memory projection is promoted to a serialized save.
