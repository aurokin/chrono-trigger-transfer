# Separate Hero Medal return contract

Retired on October 17, 2026 (M7) with the story-crossing profiles and replaced by
the campaign profiles, which convert its available recorded inputs. Its converted
gameplay gate was still open at retirement.

Implemented October 10, 2026 for the existing story-crossing experimental
profiles. The [paired native controls](../implementation/native-hero-medal-validation.md)
establish the normal saved `60 → 66` award on both platforms. Converted summit
producers and their receiving consumers still need acceptance before this
subsequent family can establish actual converted lineage.

The [machine-readable contract](../../data/hero_medal_return_contract.json)
records the exact roles and open gameplay gates. The planner encodes these
reviewed constants; it does not load repository metadata at runtime.

## Exact family

The implemented experimental return has ancestor `60`, game-written source `66`
and original target template `60`. It is separate from the implemented
[summit return](story-summit-return-contract.md), the Tata tail and the packaged
story window. A counter match alone cannot admit it.

| Role | Primary | Previous | Arrival |
|---|---|---|---|
| Ancestor, original template and sidecar origin | `1F1(49,74,1)` | `097(8,0,1)` | `097(5,27,4)` |
| Played source and planned output | `1F1(51,110,0)` | `098(41,46,0)` | `098(42,44,4)` |

Both normal native saves use these endpoint tuples. The unsaved Tata revisit
changes previous X to 42; that observation does not extend this initial saved
family. Every role must pass the world-save predicate. DS world modes stay
target-owned, with only the existing coupled entrance coordinates transported.

Exactly normalized event `000` changes from `60` to `66`. Every other normalized
event must hold, including the completed summit flags. Entire optional-history
byte `007` must be zero. Excluded `14C`, `1EC` and `1EE` remain target-owned.
Native music, random state, opaque residuals and runtime command bytes establish
no new ownership.

The source must contain exactly one ordinary bag Hero Medal, canonical `B3`
(DS native `301F`), and the target none. Both must retain exactly one ordinary
Bent Sword `50`; neither item may be equipped. Inventory must be unambiguous.
Require source-exact ordinary inventory in the output rather than adding an
award or merging counts. Native controls changed only the Medal bag entry, but
ordinary earned player state must remain supported by the complete loss-free
player guard. Roster, joined mask and stable keys hold across every role.

The readable sidecar must bind the game, opposite direction, both selected
slots and the existing story-crossing experimental profiles. Supported DS
raw/DSV export context follows the summit contract. Sidecar origin
story must equal the original target, ancestor story must agree with it, and
the target's settled slot hash must match its recorded origin. A fork, unknown
format, missing export context or unreadable ancestor refuses the whole plan.
These are metadata and state checks, not proof of gameplay by themselves.

## Planner and refusal checks

Implementation preserves adapter, planner, writer and direction boundaries.
The story planner owns one explicit counter write and the complete existing
three-location unit, including DS entrance coupling where applicable. It
verifies the resolved plan, including writes from other planners: exact source
events and locations, valid world state, unchanged target DS modes and excluded
events, unchanged membership/keys, both item counts and source-exact bag.
Missing, duplicate, overlapping or extra story writes must refuse even when
an unchanged target byte would make the resulting value appear correct.

Focused tests cover both directions and supported wrapper context;
forks and slot/profile mismatches; any additional event delta; each location
tuple mismatch; ambiguous, absent, duplicate or equipped awards; player loss;
missing coupled writes; extra story writes; and corruption of the resolved
output. Synthetic tests establish guard behavior, not converted acceptance.
Reports identified this separate contract and left gameplay pending.

The October 10 isolated implementation passes 3,478 tests with zero skips and
100% statement/branch coverage, lint, type and complexity checks. Diffwarden
reported no actionable findings. A clean installed wheel outside the checkout
passes four synthetic CLI returns: both directions with raw DS data and a
DeSmuME (`.dsv`) prefix. The forward DSV-template case preserves the footer;
reverse conversion reads the raw prefix without validating the wrapper. These
checks do not establish converted gameplay acceptance or independent release
acceptance.

## Gameplay gate

Each converted summit family must first produce an immutable ordinary `60`
save and accepted return lineage. From those receiving saves, ordinary play
must earn one Medal, make a normal `66` world save and pass a fresh-process
reload. Return each game-written source onto its original `60` template with
the matching sidecar. In both return orders, receiving platforms must pass an
immediate normal save/reload and Tata's postaward response with no second
Medal, unchanged sword count and complete preserved player checks.

Native DS character cleanup exceptions remain source-specific evidence; they
cannot become a general output mask. Bent Hilt `66 → 69`, audio, optional routes
and whole-campaign fidelity require separate controls and acceptance.
