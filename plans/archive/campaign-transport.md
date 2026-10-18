# Campaign transport work plan

> **Superseded October 16, 2026** by [process.md](../process.md). This per-scene
> protocol is kept because existing validation records cite it. Do not use it
> for new work.

Updated October 8, 2026. This is the work-block index and reusable acceptance
protocol for the inspected US SNES and DS games. Start with the
[current status](../../docs/overview/project-status.md) for results and limits, or the
[roadmap](../../docs/overview/roadmap.md) for priority and future direction.
The [task board](../task-board.yaml) is the task-status ledger.

## Work-block index

| Task | State | Deliverable and record |
|---|---|---|
| CT-019 — Reproducible reload checks | Complete | [Offline comparison runner](../../docs/implementation/runtime-reload-validation.md) checks frozen captures and explicit differences; it does not replay gameplay |
| CT-020 — Campaign evidence map | Map reconciled through narrow Tata return | [Evidence map](../../data/campaign_progression_map.json) separates observed transport, native-only references and proposed later packages |
| CT-021 — Retained fair history | Complete (campaign) | [Fair and household evidence](../../docs/implementation/fair-history-validation.md); the campaign carries the whole event buffer and both scripts match ([M9](../../docs/implementation/character-parity-validation.md#fair-and-household-history-ct-021)); bounded cat/candy, Silver Points and recorded household families are accepted in play |
| CT-022 — First return through time | Complete for recorded families | [Cat/candy acceptance](../../docs/implementation/cat-candy-transport-validation.md) covers return travel, trial and first parcel; both actual return orders are played |
| CT-023 — Character behavior | Complete (T1) | [Eleven-family matrix](../../data/character_behavior_matrix.json) closed by ROM parity and the corpus state check ([record](../../docs/implementation/character-parity-validation.md)) |
| CT-024 — Independent limited release | Open | Independent reproduction of advertised scenarios, declared versions and explicit exclusions; packaging checks alone do not close acceptance |
| CT-025 — Complexity gate | Complete | Report, adapter and planner responsibilities were separated; complexity limits are enforced in CI |

CT-011 and CT-012 remain umbrella fidelity tasks. Completing one block does not
close either umbrella or authorize broader story writes. Campaign-map labels
are research groupings, not runtime classifiers or accepted checkpoint families.

The naturally acquired Silver Earring scenario is complete on native controls,
both direct conversions and both actual returns. The recorded Spekkio grant
also has native controls and both converted returns with actual spell use.
Neither is an unexecuted prerequisite. CT-023 continues with other wearers,
later growth, controlled equipment exchanges and locked-versus-unlocked
TP-learning or participant contrasts. Gold Earring, caps and rock techniques
need separate ordinary prerequisites and behavior contracts. CT-021 continues
beyond its completed population, empty-bowl and cat-loss observations to the remaining
prize and ending dependencies. The roadmap owns the full priority order and
later campaign packages.

The [nine-hop story chain](../../docs/implementation/story-chain-validation.md)
continues one SNES-first family through Zombor with immutable game-written
sources. This completes the interrupted chain, while preserving its failed
attempts and replay qualifications. The separate [Tata counter-tail block](../../docs/implementation/story-tata-transport-validation.md)
now includes paired native controls and both actual returns, accepted for three
reachable receiving consumers. The original `086` predicate remains pending;
later Denadoro history needs its own ownership evidence. Native campaigns reaching
the Silver Earring do not establish that later story transport. Likewise, native
prison escape and player-state play from arrival templates do not close escape
event ownership. The [current-world routing result](../../docs/implementation/live-world-navigation-validation.md)
qualifies the preserved returned world `1F1` saves; it does not establish audio,
unvisited-world dynamic closure or the missing bridge predicate.

Select the next bounded scenario from the remaining criteria in the matrix and
declare its inputs and stopping point before play. Keep completed narrow checks
out of the active queue; retain their reports as controls. A whole-project claim
still needs later campaign contracts, contrasting histories, all required
character behavior and independent repeated-switch completion through an ending.

## Completed execution protocols

These preserve how bounded work was planned. Their linked result reports state
what actually passed and what was excluded; the protocols are not active queues.

| Protocol | Outcome record |
|---|---|
| [Repeated ordinary inventory](repeatable-transport.md) | [Item use, purchase, depletion and actual returns](../../docs/implementation/repeatable-transport-validation.md) |
| [Rescue and farewell](rescue-transport.md) | [Guarded checkpoint and converted continuation](../../docs/implementation/rescue-progression-evidence.md) |
| [Early-party techniques and swords](early-party-transport.md) | [Learning/use, equipment and four actual returns](../../docs/implementation/early-party-runtime-validation.md) |
| [Permanent strength and growth](character-boost-transport.md) | [Native siblings, two thresholds and both actual returns](../../docs/implementation/character-boost-validation.md) |

Other results, superseded hypotheses and machine-readable evidence are indexed
in the [evidence guide](../../docs/implementation/evidence-guide.md).

## Gate for every new progression family

Declare the starting state, stopping state, expected behavior and exclusions
before running a block. Every proposed ownership extension needs:

1. **Independent evidence.** Record game/core versions, hashes, selected slots
   and complete source/template ancestry. Use ordinary native controls and
   independent producers/consumers to distinguish game behavior from conversion
   artifacts. Label prepared fixtures and converted descendants explicitly.
2. **A coupled state contract.** Identify affected player, inventory, key, event,
   party and location state together. Unknown retained bytes stay bound or cause
   rejection. Equal chapter counters or similar maps are insufficient.
3. **A guarded plan.** Require declared writes only, valid selected-slot
   checksums, untouched inputs/other slots/unowned bytes and rejection of
   incompatible histories. Record representability losses explicitly; a warning
   cannot stand in for a coherent progression boundary.
4. **Persistence before continuation.** Save normally and reload in a fresh
   process immediately after import, before travel can replace caches. Then
   exercise the relevant story, battle, equipment or pickup behavior and repeat
   normal-save/fresh-reload checks.
5. **Actual return ancestry.** Use the game-written converted result for the
   return leg. Independently converted native sources provide additional controls,
   not substitutes for an actual return. Record which platform orders were played.
6. **Reviewable results.** Keep failed attempts, incidental changes and missing
   observations. Compare against independently justified expectations; never
   derive new normalization masks from a failing candidate. Publish achieved
   scope and remaining limits, then update the status ledger.

Use the [qualified isolated runtime procedure](../../docs/implementation/retroarch-runtime-validation.md)
and the [fixture provenance workflow](../../docs/implementation/fixture-provenance.md).
Keep raw saves, ROMs, screenshots, runtime captures and tools under ignored
`local-data/`. Stop only task-owned processes and verify cleanup at completion.
Offline byte checks, static traces and gameplay observations establish different
facts; retain them separately.

Split larger packages into recruitment, key acquisition, vehicle or branch
experiments. Do not copy an entire event buffer to get through a milestone.
A limited release claims only independently reproduced scenarios; shared-campaign
completion additionally requires repeated switches through an ending and
contrasting optional histories. See the [roadmap's completion gates](../../docs/overview/roadmap.md#what-trustworthy-and-complete-means).
