# Fair and trial history

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

Started September 27, 2026; includes subsequent native food-cap and population
controls. CT-021 was closed under M9 (October 17, 2026): the campaign profiles
carry this history with the whole event buffer
([character parity](character-parity-validation.md#fair-and-household-history-ct-021)).
Independent US SNES and DS ROM traces establish the shared resources and direct
jury rules below; on their own they authorize no event writes.

The curated [evidence record](../../data/fair_history_evidence.json) contains
source hashes, script/function coordinates, interpreter bindings and limits.
Full extracted scripts, decoded text, saves and captures remain ignored local
data. Earlier reports containing null SNES resource values predate this adapter
correction; their historical snapshots remain unchanged.

## Shared resources

| Resource | Event byte | SNES slot | DS slot | Confirmed mechanics |
|---|---|---|---|---|
| Silver Points | `52` | `655` | `27A` | Gato grants 15; exchange spends 10 for 50G |
| Cat Food | `5F` | `662` | `287` | Repeat Bekkler prizes grant 2, 10 or 25 |

Offsets are hexadecimal. These are single-byte values; normal reward paths
cap them at 200. Adapters expose raw bytes; this read mapping does not validate
values above 200. The `*.default` profiles in both directions preserve target
values and say why. Cat Food is not DS-exclusive and no longer receives a
false DS-only loss/sidecar recommendation.

Silver Points belong to fair reward/spending history. Cat Food interacts with
cat count (`53`), prize/house flags (`5D/5E`) and random updates on fair entry.
Confirming a counter is not sufficient to transfer that history coherently.
The separate [Silver Points profile](silver-points-transport-validation.md)
now owns only `52` between reviewed early-fair world-save families. Its separate
balance fingerprint does not change existing checkpoint or cat/candy masks.
Cat Food remains preserved.

The [bounded prize analysis](../../data/household_fair_update_evidence.json)
checks three reward branches against both interpreters. For supplied food and
character locals, first rewards set the relevant prize flag; repeats add 2, 10
or 25 food, comparing before addition to cap at 200. A special second-reward
branch instead sets `5E&01` without adding food. The 1,441,792 paired evaluations
compare only `5D/5E/5F`; an independent review checked 7,620 boundary cases.
Caller setup, omitted dialogue/animation effects and native reward execution
remain separate proof obligations. These are arithmetic results, not native
capacity controls or a complete household transfer contract.

## Direct trial dependencies

All seven juror predicates agree between the independently inspected scripts.
Here, `&` tests a bit and all event offsets/masks are hexadecimal. Each row
describes when that juror votes guilty.

| Juror object | Guilty condition |
|---|---|
| 17 | `50&04` or `55&01` |
| 18 | `54&02`; otherwise innocent if `54&01`; otherwise random byte ≤128 |
| 19 | `55&20` |
| 20 | `50&02` or `55&02` |
| 21 | `50&02` or `55&40` |
| 22 | `54&04` |
| 23 | `50&01` |

The tally counts **guilty** votes, is stored in event `51`, and produces a guilty
verdict at four or more. A unanimous vote has additional handling. Consequently,
equal chapter counters or equal `55` bytes do not prove equivalent trial state,
and a verdict alone is a poor test of an individual fair choice.

`54` records the cat-return interaction (`01`), interaction with the girl while
the cat is absent (`02`), and eating the lunch (`04`). The inspected cat-return
path does not clear `02`; when both cat bits are set, the guilty branch wins.
`55` records attempted Pendant sale (`01`), Pendant pickup before checking Marle
(`02`), checking Marle first (`04`), candy scene pending (`08`), testimony flow
(`10`), dragging Marle during the candy wait (`20`), initial refusal to return
the Pendant (`40`), and exhibit access (`80`). Some are upstream scene state
rather than direct juror inputs; none is justified as disposable scratch.

The Courtroom additionally reads `55&10` and phase byte `59` for scene flow.
`57&04` selects a special multi-scene route; its clear branch runs the ordinary
trial. It should not be described as the ordinary trial-entry flag. Trial answers
in `50`, the random vote, external flashbacks and downstream consequences prevent
treating the fair choice byte as the whole trial contract.
The static walk checked 65,536 input combinations against the SNES predicates;
that is a script evaluation, not a gameplay test.

## Flashbacks and prison rewards

The [downstream audit](../../data/trial_prison_evidence.json) independently follows
the shared trial phases and first prison reward rules. Phase `59` carries replay
state between the Courtroom and fair maps. The Pendant replay sets and then
clears `54&10`, separately from the low three jury facts. The attempted-sale
replay enters map `05`, whose ordinary initialization can update cat count `53`
and Cat Food `5F` and consume random values under `5D&80`. That initialization
has no trial-phase exemption. The exact scheduling and random-state effects
remain unverified in gameplay.

Ordinary trial completion sets `59=10`, chapter `2D`, and proceeds through the
prison office to the cell. The guilty tally in `51` affects prison dialogue and
an Ether parcel:

| Guilty votes | Scripted Ether award attempts |
|---|---|
| 0 | 6 |
| 1 | 3 |
| 2 | 2 |
| 3 | 1 |
| 4–7 | Parcel hidden |

The parcel has its own collected flag, `19B&80`, and additional interaction
guards (`local08==2` and routing through `190&04`). Collection sets the flag
before calling the normal inventory routine; static command walks do not prove
the bag delta when inventory is full. The five Mid Tonic/DS Mid-Potion attempts
from guard loot use a separate flag, `198&02`, and are not the jury parcel.

These static findings identify dependencies rather than grant write ownership.
The native trial and first-parcel controls below now cover ordinary awards and
repeat behavior after reload. Capacity, other campaign consumers and special
sequences remain open.

### Bounded household update

The [follow-up household audit](../../data/household_fair_update_evidence.json)
compares the identical 206-byte initialization block in both games and checks
the arithmetic against their interpreters. With `5D&80` clear, this block skips
its two random draws and count update, then stores unchanged food. This does
not mean the rest of the fair map consumes no random values.

With the flag set, the first random byte supplies a 0–3 consumption amount.
Food is reduced only if enough remains to cover that amount. A threshold is
selected from the initial count: 2 for count zero, otherwise ten times counts
1–15. A second random byte controls count loss when food is zero and contributes
to the threshold for gaining a cat. The threshold addition and food comparison
are **16-bit operations**, although the persistent food/count fields are bytes.

A bounded bytecode walk agrees with the arithmetic formula across 3,293,184
modeled combinations with zero upper local bytes. These are static checks, not
gameplay runs. The inspected SNES map initializer clears its local buffer before
running scene initialization. A subsequent DS trace also confirms a 512-byte
clear before object dispatch on the ordinary map-entry path. Intervening DS
callbacks are not exhaustively audited, so the trace alone does not prove every
byte remains zero until the first opcode. Two native fair-map captures corroborate
zero upper bytes in the four participating words, with the household gate disabled.
Count 16 and larger also lack a threshold assignment in this table.
Do not generalize the simplified formula to arbitrary interrupted or reloaded
scene state. The native controls below subsequently establish selected prizes,
food capacity and one DS population transition. Paired population behavior and
flashback scheduling remain open; this static audit grants no new write ownership.

## Telepod state

`56&01` enables Crono's demonstration after Lucca's setup, which also removes
the Pendant. It is cleared later in the departure sequence at chapter `0C`.
`56&02` records a successful demonstration and changes repeat dialogue.
Neither is a direct juror input, but both have persistent gameplay consumers.
They remain preserved and bound along with the relevant scene and key state.

## Native controls

Separate native New Games produced ordinary pre-fair saves on both platforms:
chapter `03`, world `1F0` at `(55,35)`, 400G, zero Silver Points and zero Cat Food.
Their complete 512-byte event buffers match. The SNES run used normal naming
menus but left Crono blank and Lucca with leading spaces plus `ca`; the DS run
retained default names. These are fair-history controls, not identical whole
saves or default-name validation fixtures.

The [native-control record](../../data/fair_history_native_controls.json) links
immutable saves and captures. Checking Marle before pickup on DS changed only
event `55` from `00` to `04`. At chapter `06`, all four routes had one Pendant and
event `54=60`. Comparing the two orders, their event buffers differ only at `55`:

| Native route | After Pendant pickup | After Marle joins and normal save/reload |
|---|---|---|
| SNES: Pendant first | `55=12` | `55=1A` |
| SNES: check Marle first, replayed from the same native baseline | `55=04` | `55=0C` |
| DS: check Marle first | `55=04` | `55=0C` |
| DS: Pendant first, replayed from the same native baseline | `55=12` | `55=1A` |

The join sets pending candy bit `08`; all four ordinary saves are chapter `08`
at world `1F0`, `(53,29)`, with 400G and save count 2. The two DS branches differ
only at `55` across all 512 event bytes. Both SNES/DS route pairs have identical
event buffers at pickup and after joining. The SNES check-first interaction
also isolates `55:00→04`; pickup then changes only `54:50→60`.
SNES Pendant-first naming input changed Marle to `Aarle`; the new check-first
branch retains Marle's default name. The original Crono/Lucca naming differences
persist, so these are not whole-save equivalence fixtures.

The [native reload manifest](../../data/fair_history_reload_cases.json) and
[results](../../data/fair_history_reload_validation.json) use the common offline
checker: six cases and 53 exact, nonoverlapping regions within those cases.
SNES baseline reload matches all ten captured regions. DS baseline
reload matches events, inventory including keys, roster/joined state, gold,
character names, and the mapped primary/secondary location tuples. Its eight
character-byte differences remain excluded from exact checks. An earlier linear
location comparison reported 13 differences because it compared unlike save/RAM
layouts; these are not evidence of changed location state. The baseline capture
does not reach the third tuple, and padding is unclaimed. The runner does not
certify gameplay or fresh-process provenance on its own.

Both joined SNES saves match all ten regions. Each joined DS save adds a
separate capture of the third location tuple; all three meaningful five-byte
tuples match their traced save fields. Eight character-byte differences remain
excluded in each DS case. The second DS run showed slow status-counter advancement; longer input waits
completed the route without configuration changes. The later
[timing investigation](retroarch-runtime-validation.md#frame-bounded-native-input)
established that the default counter includes paused redraws and does not measure
game FPS. Fast-forward-OFF frame stepping now provides bounded controller input;
the earlier slowdown was not reproduced.

The earlier DS lunch attempt stopped without a producer observation. A later
[expanded native-control run](../../data/fair_milestone_native_controls.json)
resolved the route and exercised lunch, Gato and the currency exchange on both
platforms. Lunch changes only `54:00→04`; the complete post-lunch event buffers
match. Gato changes `52:00→0F` and `1EE:00→08`, with separate battle-related
character changes. The extra event bit remains uninterpreted. Exchanging ten
points changes `52:0F→05` and gold from 400 to 450.

The SNES run returned the cat, setting `54:04→05` without the absent-cat bit.
The DS run instead spoke to the girl without the cat, setting `54:04→06`.
These producer histories were subsequently continued through the native trials
and first prison parcels recorded below. The cat-return condition uses the cat's own x coordinate greater
than 37 decimal (`25` hex). A second cat interaction clears follow state, and DS
also clears it when candy starts; the corresponding SNES candy function lacks
that call. These script details guide navigation and do not grant write ownership.

Both lunch/currency histories have ordinary saves and fresh-process reloads.
The [expanded reload manifest](../../data/fair_milestone_reload_cases.json) checks
all ten captured SNES regions exactly. DS checks eight regions exactly, including
all three meaningful location tuples, and compares its complete 672-byte character
capture against eight explicit, previously observed opaque differences. Those
triples match the original native baseline; the other 664 bytes match exactly.
The character result is `observed_differences`, not equality or a blanket exception.
The SNES cat return and clean candy wait also survive a separate ordinary
pre-Telepod save and fresh-process reload, exact across all ten regions.

The routes deliberately contrast candy choices. SNES waits without leaving;
DS leaves twice and triggers the second complaint. Both clear pending `55&08`,
leaving `55=84` on SNES and `55=B4` on DS. Both then perform Crono's successful
Telepod demonstration: setup sets `54&08`, activation sets `56&01` and removes
the Pendant, and the demonstration sets `56&02`. Departure clears `56&01` and
advances the chapter to `0C`. The DS capture reaches those flags before Pendant
restoration, so the chapter/flag combination alone is not a complete boundary.
Both routes recover the Pendant and reach 600 AD through native gameplay.

Their full event buffers differ only at the intended cat/candy bytes before
departure. The arrival captures additionally differ at `5B&01`. Independent
map `71` script traces find matching producers and clearers in both games;
different scene phases are a possible explanation, not established causality.
This observation does not justify masking the bit or admitting a checkpoint.

The canyon routes are not identical resource controls. SNES avoids optional
pickups and the lower encounter; DS opens the Power Glove and Potion chests,
uses the Potion, and enters the lower encounter. Captures retain these incidental
changes separately from the fair-choice comparisons.

SNES reaches world `1F1(55,27)`, normally saves at chapter `0C` with 510G,
5 Silver Points and `54=0D`, `55=84`, `56=02`, then reloads in a fresh process.
All ten mapped regions match. Across this expanded run, four save/reload cases
pass **38 exact regions and one explicitly recorded observed-difference region**.
DS reaches the lower canyon battle's results screen, then its frontend stops
responding. Targeted activation does not recover it. Its final 600 AD world
save/reload is **not completed**; the durable DS checkpoint remains the earlier
fair-controls save. Later DS observations are frozen captures, not proof of
persistence. The optional local/script-buffer reload comparison was not reached.

The later [early campaign run](../../data/early_arc_native_controls.json) recovers
the missing DS 600 AD normal save and fresh reload. It avoids the old run's
optional canyon chests and lower fight, so it is a distinct native continuation.
Its full local buffer now matches the serialized buffer exactly. Separate
SNES and DS branches verify initial Pendant refusal (`55:04→44`), later joining
(`4C`), and attempted sale (`5D`) through normal saves and fresh reloads.
All five paired, settled event buffers match across their complete 512 bytes.
Both retain 400G and the Pendant. The sale flags change only after the final
dialogue is dismissed. SNES reload is exact across ten regions; DS has nine
exact regions and eight explicit character-byte differences in its tenth region.
The earlier failed run remains qualified above; its captures are not replaced.

Separate SNES and DS controls speak to the girl without the cat, then return it.
The only event-buffer change at the completed return is `54:02→03`: returning
the cat preserves the earlier absent-cat flag. Both paired 512-byte event buffers
match at the absent and returned boundaries. SNES reload matches ten regions; DS
matches nine and retains eight explicit character differences in its tenth region.
The traced juror predicate gives the
absent-cat bit priority, but this branch has not reached the trial.

Both campaign runs have reached Lucca's recruitment. Their complete event
buffers differ only at the deliberate cat/candy bytes `54/55`; their other save
regions are not asserted equivalent. Both platforms have additionally recruited Frog, completed the church-organ
animation, and saved/reloaded their native checkpoints.
Its later Headquarters save has eight exact regions and two fixture-specific
observed-difference regions: third-location cache coordinates/facing refresh to
the loaded position, and the traced save-point occupancy bit clears at the
loaded off-tile position. These native observations do not widen write ownership.

DS also verifies returning the cat before any absent-cat interaction, then
revisiting the girl without an escort. Event `54=01` remains unchanged. The cat
still stands beyond the coordinate threshold; this observation alone cannot
distinguish that threshold from the traced existing-flag branch.

The post-organ buffers have four additional differences at `166/168/16A/16C`.
The [inn evidence](../../data/early_arc_native_controls.json) traces their byte
stores and return-path reads in both games. Two native DS inn visits produce
different matching map/X/Y/facing values. The consumer reads the map as a local
word after a byte-only copy and has a pending-transition gate; those conditions
remain part of the proof. This is positive producer/consumer evidence, not a
complete audit of all users or permission to clear neighboring bytes.

Separate Gato controls confirm another ordinary 15-point award and normal
save/fresh reload on each platform; DS also completes a paid inn rest. These
attempts stopped after one victory. The later
[native currency controls](../../data/fair_resources_native_controls.json)
reach 200 on both platforms, complete an extra successful soda award at the cap,
spend 10 for 50G, and verify both saved balances in fresh processes.

The [household controls](../../data/fair_household_native_controls.json) add
independent first/repeat 10- and 40-point prizes on both platforms. First wins
set the Crono prize bits; repeats award two and ten food respectively. Normal
pre-cat saves retain 90 points, 12 food and both prize bits after fresh reload.
Both platforms also win the first cat and repeat 80-point prize. First wins
set `5D:80` with additional count `53` unchanged; repeats add 25 food before
the separate exterior consumption. Won-cat presence and bowl displays are
recorded, then normal saves freshly reload at SNES 32 / DS 23 food. Earlier
failed attempts and controller corrections remain in the evidence.

Separate pre-cat branches now establish native food capacity on both platforms.
Starting at 12 food, 19 repeat 40-point wins reach 200; the last award clamps
`192 → 200`. A twentieth successful win leaves `200 → 200`. Each platform
earns 48 ordinary Gato rewards and spends 800 points, with continuous recorded
balances `90 + 720 - 800 = 10`. The cat gate stays clear, so exterior entries
retain food and additional population remains zero. Across all 40 prize pairs,
the full event buffers change only the fee and food. Inventory, characters,
techs, names, party and gold remain exact; DS keys also remain exact. Location,
time and scene locals may change normally and are outside this equality claim.

Both first-cap and extra-award saves pass fresh-process reload checks. SNES has
ten exact mapped regions; DS has ten exact regions and only its eight previously
established character-byte differences. DS retains visible success dialogue for
both final wins. SNES final wins are supported by all 22 correct responses and
the pinned success-path sequence, without a retained success-dialogue screenshot.
These observations establish native capacity, not household write ownership.

A separate bounded branch from each untouched first-cap save attempted the
first cat prize before testing population. SNES lost that minigame and stopped
without retrying; it never reached an enabled population update. DS won and its
first exterior entry changed additional count `53: 0 → 1` and food `200 → 97`.
The captured update locals corroborate consumption of two food and a growth
cost of 101 (`2 + 99`); the original first random byte was not captured. A normal
save and fresh reload retain count one and 97 food, with only the established
eight DS character differences. The combined household reload manifest now
passes 21 cases. This single positive DS transition does not establish paired
population behavior, population 16, endings or converted household acceptance.
Later native pairing and converted-household blocks are recorded in
[household native pairing](household-native-pairing-validation.md) and
[household transport](household-transport-validation.md).

## Remaining acceptance

Household growth and indirect story dependencies were not closed per family;
the campaign profiles carry these event bytes whole (M9). The
[native trial record](../../data/native_trial_controls.json) now confirms all
seven votes on both platforms: SNES has one guilty vote and gains three Ether;
DS has three guilty votes and gains one Ether. Both deny a repeated parcel grant
after a normal save and fresh reload. The DS theft selection was first derived
from its measured flags and script path. A frame-exact re-execution of the native
inputs later captured the menu and the affirmative choice on screen.

Pre-parcel reloads retain explicit location-cache differences; DS also changes
two script locals. Post-parcel standard regions match, with DS's eight opaque
character differences still recorded. None of these observations adds a generic
normalization mask.

The separate [cat/candy profiles](cat-candy-transport-validation.md) transport two
coupled masks between exact post-Marle references. Both converted continuations
and the actual SNES → DS → SNES return pass through the trial, first parcel
and repeat after reload. The separate Silver Points contract has its own
currency guards and acceptance evidence. Broader fair history, household
effects and arbitrary post-Marle saves remain outside these capabilities.
