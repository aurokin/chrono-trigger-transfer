> Historical record: `source_inventory` profiles were retired on November 15, 2026; the campaign profiles supersede them.

# Early-party runtime validation — September 29, 2026

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

This bounded CT-023 block tests ordinary early-party learning, technique use,
single-character weapon exchange and actual game-written return trips on the
inspected US SNES and DS games. The
[execution plan](../../plans/archive/early-party-transport.md) defines its acceptance
requirements. The broader [character behavior matrix](../../data/character_behavior_matrix.json)
was later closed on ROM parity and T1 (M9, [character parity](character-parity-validation.md)).

The [evidence manifest](../../data/early_party_runtime_validation.json) separates
file conversion checks, runtime observations, native comparisons and independent
reviews. [Conversion cases](../../data/early_party_runtime_transport_cases.json)
bind every source and template. [Reload cases](../../data/early_party_runtime_reload_cases.json)
bind saved bytes to fresh-process RAM captures. Raw saves, screenshots, RAM,
ROMs and tools remain ignored under `local-data/`.

## Method

Each platform has one owner and an isolated instance of the qualified runtime.
Native gameplay uses ordinary controller input, normal saves and read-only
captures, without cheats, savestates, RAM edits or fast forward. Restores are
byte-identical copies of recorded saves; converter outputs have their own
explicit source and template ancestry.

Each direct route begins before the relevant native learning threshold. A
converted file is loaded, saved normally and freshly reloaded before one
ordinary Gato learning battle. After capturing settlement, ordinary lunch
healing aligns the saved boundary with the existing healed native control.
Complete decoded Crono/Marle fields, mapped equipment and the entire technique
state are compared against that route's original platform control.

Actual technique use follows the learning reload. Menu selection, queued tech,
participants, MP deduction and action effects are distinct observations. The
post-use save is made before healing and freshly reloaded. Aura routes also
exchange Crono's sword `02 → 01 → 02`, saving and reloading each endpoint;
ordinary purchases and merchant dialogue are recorded separately from equipping.

Every return conversion uses an actual game-written direct endpoint and the
original native source as its destination template. Cyclone uses the unhealed
post-use endpoint. Aura uses the later gear endpoint, retaining the earlier
unhealed save as separate evidence. Return routes repeat immediate save/reload,
actual use, and unhealed post-use save/reload; Aura returns also exercise the
imported equipment and bag.

The public CLI uses strict `source_inventory` profiles, `--on-lossy fail` and
`--sidecar off`. Conversion checks require every changed byte to be declared,
all 512 target event bytes to remain unchanged, valid selected-slot checksums,
and untouched inputs, other slots and unowned bytes. File agreement is separate
from observing gameplay.

Reload comparisons require exact bytes except for eight independently
established DS character-byte differences. Candidate captures never define new
exceptions. Scene-local and battle-work captures supplement these comparisons;
DS saved scene locals are included in the reload comparisons. SNES transient
local captures and battle work provide action context without a serialization
claim for those transient bytes.

## Results

The bounded block is complete: four direct routes, four actual game-written
return legs and two new native Aura/weapon controls. All eight file conversions
pass. The reload suite passes 34 normal-save/fresh-reload pairs and five
additional initial-load comparisons: 390 exact regions and 17 character regions
with only the eight established DS differences. All owned runtime and
sleep-prevention processes have stopped.

All four direct post-learning saves match their corresponding original-platform
native controls. TP pairs below are Crono/Marle; the Aura threshold also learns
Aura Whirl in the same battle.

| Destination | Learning boundary | TP before | TP after | Next-tech countdown after |
|---|---|---|---|---|
| DS | Cyclone | 4 / 3 | 5 / 4 | 89 / 6 |
| SNES | Cyclone | 4 / 4 | 5 / 5 | 89 / 5 |
| DS | Aura and Aura Whirl | 10 / 9 | 11 / 10 | 83 / 49 |
| SNES | Aura and Aura Whirl | 9 / 9 | 10 / 10 | 84 / 49 |

Cyclone costs Crono two MP. Standalone Aura costs Marle one MP; Aura Whirl
separately costs Crono two and Marle one. Native standalone Aura controls show
positive healing on both platforms, with spent MP retained through unhealed
normal saves and fresh reloads. The new native sword controls and both direct
Aura routes and both Aura returns conserve one copy each of weapons `01` and `02` across both swaps
and their reloads; Crono's attack changes `13 → 11 → 13`.

## Interpretation and limits

Current MP and maximum MP remain separate when a battle raises a character's
level. Enemy attacks can change HP between a healing action and settlement;
unmatched random states do not establish identical damage or healing amounts
across platforms. Derived display/stat bytes can refresh on a later menu, so
settlement, normal-save and reload observations retain their own boundaries.

The SNES Aura return raises Crono from level 3 to 4. His current MP remains
8 while maximum MP rises to 14. Twelve derived character bytes refresh between
settled/world and menu/save captures; exact save/reload agreement is checked
after that refresh. This incidental level-up does not close later-growth tests.

The DS Cyclone return separately verifies imported MP `8/14` at its immediate
save/reload, then records ordinary lunch healing to `12/16` before battle.
Its measured Cyclone cost is `12 → 10`, and the later unhealed save retains
`10/16`. Other routes retain their own explicit casting baselines.

The original converted SNES run did not capture the Cyclone learning
announcement. The learning result rested on the measured count/mask/TP
transition, complete healed native parity, actual Cyclone use and the later
reload. A frame-exact re-execution of the recorded segment from its game-written
immediate save matched all seven original captures. It showed "Got 1 tech
point(s)!" followed by "Crono learns Cyclone!". See
`snes_direct_cyclone_announcement_replay` in the
[runtime record](../../data/early_party_runtime_validation.json).

The direct DS Aura branch retains an initial full-HP target attempt, then a
correctly targeted injured-Marle cast. MP deduction preceded HP application:
the queued target is slot 1, its pending signed healing result is `-47`, and
later HP changes `77 → 79` while that result clears. The intervening 818 frames
contain the confirming button press and then only neutral input. This supports
positive healing with intervening enemy damage; it does not establish 47
effective HP restored, an uncaptured peak of 87, or an exact application frame.
A tighter Aura Whirl capture separately observes `94/79 → 96/87` HP while the
dual action is active, charging Crono two MP and Marle one MP.

The returned SNES Cyclone battle leaves Marle at field HP 1 without a TP gain,
with late battle identity bytes retained as observations. Those bytes do not
independently establish an eligibility transition, and no zero-HP or KO screenshot
was captured. This incidental outcome does not count as a controlled
participant-removal or death/revival experiment.

The inspected SNES native source already has an empty Crono name and leading
spaces in Lucca's name. Their converted display is source ancestry, not a new
name-codec failure.

This block does not establish controlled participant removal or revival,
two-character equipment exchange, accessories, discounted MP costs, permanent
stat boosts, later growth, magic unlocks, later characters, or complete campaign
transport. Player-state conversion continues to preserve destination story,
location, party availability and event history.

The subsequent [permanent strength experiment](character-boost-validation.md)
adds bounded Crono boost and level-growth evidence; it does not extend this
block's claims to other items or characters.
