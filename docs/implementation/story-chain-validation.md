# Continuous story-switch validation — October 7, 2026

[Evidence guide](evidence-guide.md) · [Runtime record](../../data/story_chain_runtime_validation.json) · [Transport cases](../../data/archive/story_chain_transport_cases.json) · [Reload cases](../../data/story_chain_reload_cases.json) · [Reload results](../../data/story_chain_reload_validation.json)

Status: the story-crossing profiles used here were retired on October 17, 2026 and replaced
by the campaign profiles (M7). This record stands as history.

Nine alternating SNES/DS conversions carry one ordinary-save lineage from the 2300 A.D. arrival through Zombor. The reviewed receiving checks are complete; all nine frozen conversion cases and 50 accepted full-region reload comparisons pass. Supplemental receiving checks are separate unsaved branches; one isolated H8 era-check resave is explicitly excluded from the continuing lineage.

The recorded conversions ran from checkout `539d56d`. No write ownership or profile capability changed. Native gameplay produced the progression, player state and normal saves; the reports compare preserved hashes and bytes.

## Nine hops

| Hop | Direction | Counter | Source / immediate save count | Reviewed receiving behavior |
|---|---|---|---|---|
| H1 | SNES → DS | `33` | 17 / 18 | 2300 A.D. route and accepted control identity; played Arris/Guardian/Bike Key progression. |
| H2 | DS → SNES | `37` | 23 / 24 | Bike Key/Doan/Guardian checks, position persistence; new stopped Lab16 chests 109/110/111 revisit has no rewards. |
| H3 | SNES → DS | `3C` | 28 / 29 | Robo party/status, intact Proto Dome, Rocket Punch and Cure Beam; new stopped battle-Cure supplement closes literal wording. |
| H4 | DS → SNES | `4C` | 34 / 35 | End of Time arrival, closed Medina pillar, pre-grant Spekkio; native grant after a failed lap attempt. |
| H5 | SNES → DS | `4D` | 36 / 37 | Granted Lightning/Ice/Fire menus and practice damage/wipe; separate continuing Medina departure. |
| H6 | DS → SNES | `4E` | 38 / 39 | 1000 A.D. identity, no repeated arrival, post-grant NPCs, actual magic/TP; resumed durable Heckran/vortex leg. |
| H7 | SNES → DS | `51` | 42 / 43 | Fiendish Folk/Present load screen; gate, Medina, persisted cave/vortex, executed magic with resource costs. |
| H8 | DS → SNES | `57` | 45 / 46 | The Hero Appears/Middle Ages, correct 600 A.D. world, no repeated Halt/Jerky, post-delivery NPCs and native era resave. |
| H9 | SNES → DS | `5A` | 47 / 48 | The Hero Appears/Middle Ages, exact retry boot, west-to-east bridge crossing and post-Zombor commander acknowledgment; no extra reward. |

## Final ordinary save and transport

The played SNES source is S8, count 47, SHA256 `c926e4896892419028ab6ca30e04c2a6e93f9d3053ec5867e642f7e17c1344d7`. Native Zombor rewards are 350 EXP / 10 TP per active character and 1,500 Gold; both enemy halves are dead and all active characters survive. Fresh source reload is exact and the source file-select is reviewed.

H9 writes only story counter `57 → 5A` and `19A:01 → 07`, the three source location tuples and DS world copies (248, 520). Its source/output player differences and loss list are empty; unselected slots remain exact. The single Gold Helm is worn by Crono, Hide Cap is returned to the bag, Lucca retains her original helmet and Jerky is absent.

The final DS immediate save is count 48 at `(1F1,31,65,1)`, SHA256 `3acbdb8591fad12eab6187c93442cbabfed68c12f197370a2b15a6aa9bb030c7`. It changes only save count/time from the conversion output. The stopped receiving branch exits at east world position (31,56) without saving; characters, inventory, captured key buffer, Gold and full events remain identical across the bridge/captain check. The final immutable save remains at (31,65).

Every accepted DS boot retains the exact eight reviewed opaque character triples. Savepoint position/local differences are admitted per case as exact triples; unexpected or disappearing differences stop validation. Every return source follows game-written frozen metadata and immutable-input hashes to the prior output. Sidecars match the preceding hop; target templates from H3 onward match the prior source on that platform.

## Attempts and amendments

- Factory R-Series first attempt wiped. A pre-conversion amendment allowed native Factory chests 121–123 and retry training; the later source carried their recorded bits.
- Spekkio laps required a room reset. Practice battle branches and new H2/H3/H7 receiving supplements did not become continuing sources.
- The counter 54 Jerky-held durability save was declared before saving and retained as an intermediate checkpoint. The eventual counter 57 D7 source alone feeds H8. The isolated H8 count 47 era-check save is discarded; actual L8 starts from count 46 immediate.
- Driver/menu/route misses are retained with observed frame and resource effects. L7 settling during battle caused ordinary HP loss. Interrupted L7 chef, L8 wave and H2 target inputs reconcile from subsequent frame counters; selected commands are not treated as executed casts without supporting observations.
- H9 first child boot was rejected after a premature route overlapped an unlocked child reload. The same immutable immediate was loaded in a new exact retry. Failed tokens were not reused and no difference mask widened.
- H2 chests were checked in predeclared geographic order 110 → 109 → 111. Five encounters, item drops and resource costs occurred on that unsaved route; each chest interaction has its own strict before/after invariants. The prematurely labelled West03 field capture is not used for final rewards.

The main `a03adee` harness live battle guard was verified on the H3 supplement: DS navigation and route dry run each refused with exit 1 before sending input. Pre/post paused frame 3899 and input-log SHA256 are identical; the stopped log prefix independently reproduces that hash. The child-reload lock fix was qualified separately; the rejected H9 overlap remains recorded.

## Evidence limits

- H5 proves granted tech menus, accepted magic selections, damage and a practice wipe. Execution of every queued first cast and post-wipe restoration were not independently captured; those stronger claims are not made.
- Original SNES L2c requested a neutral 10-frame input but advanced 4 before the next recorded step, preventing full exact replay. Normal-save ancestry is established independently. The rejected H9 child01 has overlapping input intervals and is excluded from accepted reload comparisons.
- The H6 handoff and H9 manual retry have no parent record. Immutable input path and SHA256 identify each frozen predecessor; these hash-only edges remain explicit.
- H2 supplement session Git metadata records the caller main checkout, while the loaded-module path and declared PYTHONPATH identify the preserved external `539d56d` harness. H9 creation metadata and later main lock-edit commands are also qualified separately. Metadata was not rewritten.
- The original H1/H2 receiving route is byte-identical to accepted stage2a control checkpoints. Reused observations are named explicitly; report assembly did not replay the game. New H2/H3 supplemental branches are separately recorded.

Raw saves, ROMs, captured bytes, screenshots and input/process logs remain ignored under `local-data/`. The curated runtime record names the exact reviewed artifacts, source qualifications, gameplay checks and failure facts. Common offline checkers prove the declared hash-bound comparisons; observed gameplay is reviewed separately.

## Local data loss (October 17, 2026)

The session folder `codex-story-chain-20261007` lived in a Codex task folder that was later
deleted. It was rebuilt from an archive made on the morning of October 7 and from copies
elsewhere in `local-data` (570 of 1,001 recorded files, each matched by SHA-256). The later
resume sessions are lost, so eight reload cases could not run. On October 24 they moved to
[`archive/story_chain_reload_cases_lost.json`](../../data/archive/story_chain_reload_cases_lost.json),
which the release check does not rerun; a scan found no surviving copy of their payloads.
The scenario is retired; the recorded results above stand as history.
