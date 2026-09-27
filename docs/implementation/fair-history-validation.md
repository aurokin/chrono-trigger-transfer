# Fair and trial history

September 27, 2026. CT-021 is in progress. Independent US SNES and DS ROM
traces establish the shared resources and direct jury rules below. They do not
establish safe campaign transport or authorize additional event writes.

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
values above 200. Both conversion directions preserve target
values and say why. Cat Food is not DS-exclusive and no longer receives a
false DS-only loss/sidecar recommendation.

Silver Points belong to fair reward/spending history. Cat Food interacts with
cat count (`53`), prize/house flags (`5D/5E`) and random updates on fair entry.
Confirming a counter is not sufficient to transfer that history coherently.
Neither field is newly writable or removed from checkpoint fingerprints.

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

These findings identify dependencies rather than grant write ownership. Native
trial, parcel interaction, capacity and repeat/reload behavior remain open, as do
other campaign consumers and special sequences.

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

A DS lunch attempt stopped at a bounded navigation limit without reaching the
interaction. It produced no new ordinary save or producer observation; compared
events, inventory, keys, gold, roster, characters and names remained unchanged
from its verified input reload. Its route and performance observations are linked
from the native-control record. Lunch, currency, Telepod and trial gameplay remain
unverified. All task-owned emulator and caffeinate processes were stopped.

## Remaining acceptance

Expand the native controls to the remaining fair choices, currency and Telepod
dependencies. Actual trial observations and closure of the remaining indirect
dependencies are still required before proposing transfer ownership. Any proposed
coupled write needs independent boundary
review and converted continuation in both directions.

This work adds read mappings and corrects reports; it does not admit a new
post-Marle checkpoint, broaden a fingerprint, or claim trial transport works.
