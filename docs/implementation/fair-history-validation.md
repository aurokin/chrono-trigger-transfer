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

The Courtroom additionally reads `55&10`, `57&04`, and phase byte `59` for scene
flow. Trial answers in `50`, the random vote, external flashbacks and downstream
consequences prevent treating the fair choice byte as the whole trial contract.
The static walk checked 65,536 input combinations against the SNES predicates;
that is a script evaluation, not a gameplay test.

## Telepod state

`56&01` enables Crono's demonstration after Lucca's setup, which also removes
the Pendant. It is cleared later in the departure sequence at chapter `0C`.
`56&02` records a successful demonstration and changes repeat dialogue.
Neither is a direct juror input, but both have persistent gameplay consumers.
They remain preserved and bound along with the relevant scene and key state.

## Remaining acceptance

Native controls must distinguish deliberate fair choices, record all event/key
and resource changes, and survive normal save and fresh-process reload. Actual
trial observations and the external/downstream dependency audit are still
required before proposing transfer ownership. Any proposed coupled write needs
independent boundary review and converted continuation in both directions.

This work adds read mappings and corrects reports; it does not admit a new
post-Marle checkpoint, broaden a fingerprint, or claim trial transport works.
