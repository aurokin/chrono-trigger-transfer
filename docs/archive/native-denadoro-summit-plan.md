# Native Denadoro summit protocol

Declared October 8, 2026, before new controller input. This protocol adds no
conversion ownership. It ran; see the
[SNES](../implementation/native-denadoro-summit-snes-validation.md) and
[DS](../implementation/native-denadoro-summit-ds-validation.md) results.
[Execution ledger](../../plans/project-completion.md) ·
[Native Tata controls](../implementation/native-tata-validation.md)

## Start and stop

Use the independently native slot-1 Tata world saves, copied into new isolated
sessions under ignored `local-data/runtime-probe/native-denadoro-summit-20261008/`:

| Platform | Frozen source | SHA256 |
|---|---|---|
| SNES | `local-data/runtime-probe/native-tata-control-20261007/snes-tata-01/frozen/native-tata-5d-world.srm` | `2a5ae43871089855358f189261d88d368d691b1ec62ceba07d403dd8f6391995` |
| DS | `local-data/runtime-probe/native-tata-control-20261007/ds-tata-01/frozen/native-tata-5d-world.sav` | `9c54c413b04af90ebcebcd1405cf8c0fa6734c14795b87d6c6b25fe8080fc81e` |

Both paths and hashes were verified against the retained metadata before input. Both
sources have counter `5D`, world `1F1 (53,73,1)`, count 29, event bytes `007`
and `074` zero. They are native reference controls, not compatible ancestors
for a converted family. Check all source hashes and actual native inventory,
techs and party before input.

The stop is the summit's ordinary Bent Sword award, forced return to world
`1F1`, then one game-written world save and fresh-process reload at counter
`60`. Do not collect the Hero Medal (`66`) or Bent Hilt (`69`) in this block.
Do not infer a successful award from a submitted attack or a projected capture.

## Permitted ordinary play

- Use the already qualified frontend, USA ROMs and cores with frame-exact logged
  native inputs. Read-only RAM, captures and screenshots guide inputs.
- Prepare through ordinary inns, shops or owned consumables if necessary. Record
  each purchase/use/rest and its inventory, resource and HP/MP result. Never
  modify saves, RAM, checksums, ROMs or emulator states to prepare a fixture.
- Ascend through `091 → 08E → 092 → 08F → 093 → 096 → 090`, then inspect the
  onward route to `097`. Route results require explicit arrival/map checks;
  exit status alone does not establish arrival. Currents and event transitions
  need ordinary input and separate observation.
- Skip optional treasure and the Silver Earring current detour. If unavoidable
  history or an accidental pickup occurs, retain it and qualify the actual
  family; do not edit it away. Prior native ascent already shows `074:00 → 03`
  before any Earring pickup, so zero-history ascent is not an expectation.
- Use learned attacks/techs and ordinary healing as needed, with live targets,
  MP and resources checked. Capture battle setup, confirmed rewards and settled
  player state. A failure, party KO or unknown target/menu stops automation for
  review; preserve the failed session and retry from an immutable source under
  a new session name if necessary.

## Prospective state expectations and observation

Static matching scripts identify SNES summit map `097` and matching DS script
`BC`: both versions
set the story counter to `60` and award ordinary weapon `50` (Bent Sword).
The combined-battle sequence sets event `0F3&20`; the forced world return sets
`1F3&10` and targets world `1F1 (53,63)`. These are trace expectations, not
declared complete write masks. Native before/after execution must establish
their actual values and all coupled writes. Bent Sword is an ordinary weapon;
this is not automatically a new key-category item boundary.

The hash-bound static artifact is
`local-data/runtime-probe/denadoro-boundary-audit-20261007/summit-static-producer-consumer-trace.json`,
SHA256 `9c25af7888d2ba6bbfb4e21652ce214597067d07b2f0d0229fc30905008a2588`.
It binds ROM/decoder hashes, selected functions, SNES map/resource bindings and
cross-references with decode limitations. Summit entry uses both counter `60`
and `0F3&20` to remove precompletion objects; actual revisit behavior remains
to be observed. Ascent script `94` sets both `074` directional bits before
starting its battles, so those flags alone do not prove a completed victory.
DS script-to-map binding is not independently proven by this trace; verify the
actual DS arrival and scene in play before making that claim.

Capture the entrance/ascent, first `074` change, summit pre-battle, each settled
battle, award, true world return and pre-save states. Compare full raw 512-byte
events separately from normalized StoryRecord, all 44 tech bytes, all seven
players, ordinary/key inventory, names, roster/joined/magic, all three location
tuples, DS world copies/modes and the entire DS-only script block. Explain all
new event/item/party/travel changes before any planner expansion. Game-earned
EXP/TP/levels/techs and consumptions are expected only when actually observed.

## Reload and receiving gates

Original and endpoint loads require all ten SNES or eleven DS mapped regions
exact. DS may admit only the source-specific eight already declared loader
cleanup triples; compare saved/runtime bytes exactly before continuing. No new
location/event/local masks are presumed. Freeze requires checksum validity,
save count exactly +1 and unchanged unselected slots. Check complete frozen
files for world state and slot/global differences rather than treating partial
capture overlays as full save evidence.

For the declared native DS source, the exact character-relative cleanup
triples are `07:104→0`, `1A:153→0`, `1B:119→0`, `5E:104→0`, `5F:85→0`,
`67:134→0`, `7A:146→0`, `7B:23→0`. Endpoint saved values must be checked
before declaring its reload expectation; do not use these as a general mask.

After the first endpoint reload, exercise a bounded ordinary summit revisit
without another award or boss replay if the traced native consumers permit it.
Capture the inventory/event result and ordinary exit. Stop before any subsequent
producer. If the route is unavailable, record that fact and retain the consumer
gate as pending; do not declare it passed from static predicates alone.

Publish hashes, ancestry, failures, input continuity, native state deltas and
exact reload contracts. The separate transport contract that followed was retired
with the story-crossing profiles on October 17, 2026. Original Tata `086`, eastern
`087`, audible music, later progression and whole-campaign fidelity remain
independent gates.
