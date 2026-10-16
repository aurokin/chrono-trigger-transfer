# Roadmap

Updated October 15, 2026. [Current status](project-status.md) · [Task board](../../plans/task-board.yaml)

The goal is faithful shared-campaign SNES ↔ DS continuation, with explicit
handling of platform differences. We are building confidence in bounded scenarios
first, then expanding the campaign one independently supported boundary at a time.
There is no defensible whole-project completion date yet: later story dependencies
may need many scene-specific contracts.

The [completion execution ledger](../../plans/project-completion.md) tracks the
full scoped work. Paired native summit producers and consumers are complete
within their recorded scope. The active transport block is the
[separate guarded summit return](../research/story-summit-return-contract.md):
earn a normal `60` save from each actual converted Tata family, return it onto
its original `5D` template, and qualify the receiving consumers in both orders.

Later native controls have also reached the SNES festival/Ayla story-78 world
checkpoint, Kino story-7B consumer and two post-load forest battles, including
the southern world exit, with normal Saves38/39/40/41 and strict fresh reloads
([evidence](../implementation/native-prehistory-ayla-snes-validation.md)). Fresh
Save41 play reaches paired cave map 11D through an observed mound interaction;
post-arrival control and a new normal save remain open. Its DS
festival/Ayla counterpart, Gate Key recovery, repair and both
converted prehistoric routes remain open. The native DS route has separately
reached paired story6F after both introductory scripted battles; its normal
Save36 and fresh reload remain open
([evidence](../implementation/native-melchior-postload-ds-validation.md)).
Native controls do not close the active summit transport gate.

## Next work blocks

| Priority | Deliverable | Acceptance before calling the block complete |
|---|---|---|
| 1 — Character behavior, CT-023 | A scenario reachable from the current native saves: a later threshold, a knocked-out member, a third character's equipment exchange, or tech use after conversion (Marle's first threshold and technique and the Power Glove exchange are done) | Native controls, both conversions, actual game-written returns, normal saves and fresh reloads for the declared behavior |
| 2 — Remaining fair/household boundary, CT-021 | Native pairing, count 3, the empty bowl and cat loss are observed, and converted households are accepted for the recorded families. Remaining: first prizes, the Clone exchange, population 16 and endings | Paired native controls and traced consumers; any new ownership needs guarded plans and converted acceptance. Preserve fields if evidence is insufficient |
| 3 — Independent limited release, CT-024 | A reproducible set of advertised scenarios with exact support/exclusion statements | Independent saves, declared game/core versions, clean installation, clear loss reports and output/recovery checks |

The first row is a recommended next experiment, not an already executed protocol.
It follows the completed early-party and permanent-strength blocks. Choose its
exact behavior, native starting saves and stopping point before running it.
Both native campaigns reached the Silver Earring, and the HP-accessory block is
complete on native controls, both direct conversions and both actual returns
([validation](../implementation/hp-accessory-validation.md)). The Gold Earring,
other wearers and near-cap bases remain open. New runtime
work uses the [runtime harness](../implementation/runtime-harness.md). The
[character behavior matrix](../../data/character_behavior_matrix.json) retains
all eleven families and their individual acceptance requirements; a small scenario
must not silently close an entire family.
Near-cap accessory behavior needs its own scenario unless explicitly included
in the accessory protocol.

Subsequent character blocks cover other permanent boosts and caps, other party
members and later growth, equipment effects/exchanges, technique availability,
participant changes and MP modifiers. Order them by available native controls
and dependencies. The low-stat strength result does not settle the differing
SNES/DS strength-item cap gates.

Fair work starts beyond the already completed native Silver Points and Cat Food
cap observations. Cat Food, cat count, clone/prize state and ending consumers
remain separate questions. Do not repeat completed cap grinds merely because an
old plan lists them as prerequisites.

## Campaign expansion

The [campaign evidence map](../../data/campaign_progression_map.json) separates
observed early scenarios from proposed research packages. Its ordering is a
research dependency sketch, not a verified walkthrough or automatic classifier.

1. Preserve the completed early history, escape and 2300 A.D. arrival scenarios.
   Default profiles keep events template-owned; experimental story-crossing
   profiles carry the recorded boundaries through Zombor at counter `5A`.
2. Qualify a narrow `5A` to `5D` Tata transition. The
   [paired native controls](../implementation/native-tata-validation.md) now
   isolate the counter from Gauntlet and treasure history and retain fresh
   world-save reloads. The [counter-tail implementation](../research/story-tata-counter-plan.md)
   enforces exact ancestry/event guards. [Both actual return orders](../implementation/story-tata-transport-validation.md)
   now pass all saved location histories, immediate saves/fresh reloads and the
   three reachable consumers: Tata non-repeat, the owner clue and western `087`.
   Resolve the original `086` predicate before calling the four-consumer gate
   complete. [Live world-exit routing](../implementation/live-world-navigation-validation.md)
   now reads validated current-world flags and checks the selected native matcher;
   both preserved USA world `1F1` saves pass entry and ordinary return. The
   [integrated DS reader](../implementation/ds-world-exit-reader-validation.md)
   also qualifies two native entrances/returns on `1F0` and `1F2`; other
   entrances and unvisited-world lookahead need further qualification.
   Paired native summit award/save/reload controls and the
   [DS completed-summit revisit](../implementation/native-denadoro-summit-ds-consumer-validation.md)
   and [SNES revisit](../implementation/native-denadoro-summit-snes-consumer-validation.md)
   are qualified. The [separate summit return contract](../research/story-summit-return-contract.md)
   is implemented; finish both actual converted orders and their receiving
   consumers. Hero Medal and Bent Hilt remain separate transport families.
3. Investigate the Masamune/prehistoric/Magus, Zeal/Ocean Palace and restored-travel
   packages through matched native before/after controls.
4. Cover contrasting optional quests, treasure and recruitment histories before
   a final approach and ordinary ending trajectory.
5. Replay repeated platform switches across the shared campaign, using actual
   game-written outputs as subsequent inputs. A six-switch chain without story
   progress passes at the 2300 A.D. arrival; switches that carry story progress
   need the staged story transport in
   [the design proposal](../research/story-transport-design.md); stage 1a (chest
   and NPC-flag history) and stage 2a (the Bike Key boundary) passed gameplay;
   stage 2c (Heckran to Zombor) passed with one direction of the Zombor step
   blocked, and its extension back to Medina (2d) passed; stage 2b (Robo's
   join) passed in both directions, stage 3a (Spekkio's grant at the End of
   Time save point) passed, and stage 2e links the End of Time to Medina;
   stage 3b, which carries the Factory and R-Series stretch from Robo's join to
   the End of Time save point in one hop, passed its gameplay gate. Story
   transport now covers the shared campaign from the 2300 A.D. arrival to
   Zombor. A [nine-hop SNES-first story chain](../implementation/story-chain-validation.md)
   now exercises those boundaries consecutively using game-written outputs.
   The opposite starting order and later windows (Denadoro onward, the Masamune
   and beyond) remain unverified.

Each new family needs native producers/consumers, explicit coupled player/key/
event/location ownership, unchanged unowned bytes, immediate save/reload and
relevant gameplay in both directions. Equal counters or a plausible destination
template cannot satisfy that gate. The
[campaign work plan](../../plans/campaign-transport.md#gate-for-every-new-progression-family)
defines the reusable protocol.

## What “trustworthy and complete” means

| Milestone | Release claim | Remaining gate |
|---|---|---|
| Bounded experimental tool — current | Partial fields and exact recorded families, with explicit limits | Keep ownership and evidence claims aligned |
| Trustworthy limited release — open | Independently reproducible advertised scenarios on declared versions | CT-024; scoped character/history evidence adequate for those scenarios |
| Shared-campaign completion — open | Repeated switches from opening through an ending, including contrasting optional histories | Coherent character, inventory, key, party, event and travel transport; no hidden substitution of destination progression |
| Extended systems — separate | NG+, alternative endings and DS-exclusive persistence/restoration | Their own evidence and loss/restoration contracts |

Other games, Steam as a shipping target, a GUI and generalized plugin architecture
are outside the active work. Retained [future notes](../future/phases-and-architecture.md)
and [Steam research](../research/steam-save-decryption/README.md) are deferred inputs.

## How to keep progress reviewable

Use a bounded experiment with a declared start, end and independent expectation.
Publish successes, failed attempts, ancestry and unobserved behavior together.
Update the task board and current status when acceptance changes; preserve dated
reports and raw local evidence. A failed experiment can produce a useful ownership
decision, but must not be relabeled as successful transport.
