# Native Tata controls — October 7, 2026

[Evidence guide](evidence-guide.md) · [Runtime record](../../data/native_tata_runtime_validation.json) · [Reload cases](../../data/native_tata_reload_cases.json) · [Reload results](../../data/native_tata_reload_validation.json)

Independent native SNES and DS controls play the Tata entrance scene from counter `5A` through `5D`, return to the world, make one ordinary save and reload it in a fresh process. Both controls are stopped. Four hash-bound offline cases pass: original load and final reload for each platform. These controls establish native behavior; they grant no conversion admission or new write ownership.

## Frozen saves and reloads

| Platform | Original source SHA256 | Final ordinary save SHA256 | Count / counter | Full reload contract |
|---|---|---|---|---|
| SNES | `d1f03bbd2e4cfc7d3d43371dce90d6be32b3c0f630c9197e93585047616bae20` | `2a5ae43871089855358f189261d88d368d691b1ec62ceba07d403dd8f6391995` | 28 → 29 / `5A → 5D` | 10 persisted regions exact; no differences |
| DS | `543e28216277fbeca1d17c434f3c97738015982217a5faa9f4ebc28f5e67cec6` | `9c54c413b04af90ebcebcd1405cf8c0fa6734c14795b87d6c6b25fe8080fc81e` | 28 → 29 / `5A → 5D` | 11 mapped regions exact except the same eight predeclared opaque character triples |

Both final saves have primary `(1F1,53,73,1)`, secondary `(091,20,31,0)` and tertiary `(091,19,30,0)`. Selected checksums are valid. Frozen metadata, original immutable inputs, child parent records and stopped working hashes establish source ancestry. The world-save predicate passes on each complete frozen raw slot; DS entrance copies are `(424,584)` and modes are `(5,0,0)`. A capture overlay that retains uncaptured source world bytes is not proof of complete live world-mode state.

DS character-relative offsets `07,1A,1B,5E,5F,67,7A,7B` change from the original declared saved bytes to zero at both boots. The curated manifest requires those exact saved/runtime triples, including unchanged saved values. No location, local or event exceptions are added. The raw runtime CLI reload returned exit 2 because it reports these known cleanup bytes as unexpected; explicit reviewed comparison passed before further inputs and stop. No retry or widened mask was used.

## Scene observations and resources

Operator screenshot and battle-state review supplies the visual observations below. Independent review checks hash-bound raw regions, settled resources, complete frozen saves and fresh reloads. Issued or queued commands alone do not prove execution.

On both platforms, pre-scene, first Tata dialogue and warning captures still hold `5A`; the first settled ordinary field capture after the two scene fights holds `5D`. SNES frames are 4892/5164/6642/11920; DS frames are 3528/3770/5768/8108. The scene result includes battles and rewards. It is not a battle-free dialogue comparison.

| Settled control result | SNES | DS |
|---|---|---|
| Approach encounters | One Goblin/Bellbird battle | None |
| Scene fights | First Goblin, then Ogan/transformed active target | First Goblin, then Ogan/transformed active target |
| Active EXP / TP gained, each | 182 / 12 | 64 / 4 |
| Gold gained | 520 | 160 |
| Inventory change | Heal +1; no item consumption | Shelter 3 → 2 before approach; no other item change |
| Reserve Robo/Frog EXP gained, each | 136 | 48 |
| Executed Lucca Fire | 23 → 21 MP | 34 → 32 MP |

Keys, roster/joined mask, names, gear and all 44 tech bytes remain unchanged. No new technique, member, Silver Earring, Gauntlet visit or chest 50 pickup occurs. SNES Crono/Lucca reach level 15 through the approach rewards; DS has no level change. Both return routes complete without an additional battle.

The full 512 source-to-frozen event bytes differ only at `000:5A → 5D` and existing battle scratch `1EE:41 → 10`. Events `007`, `074` and `1CF` stay zero; the other 510 event bytes are exact. This raw comparison does not hide changes through a projected story record. Unselected slots stay unchanged; DS bytes outside the selected slot are exact. SNES changes its required selected-slot trailing checksum bytes.

## Attempts and timing qualifications

- SNES initial enemy assumptions and an unreachable navigation result were corrected from initialized battle records. Premature win/field labels precede settled rewards and are excluded from final reward claims. The old-target helper was interrupted after refusals; its wrapper exit zero is not a successful driver result. The pending four-frame input reconciles in subsequent counters.
- After Fire, the old Ogan record can retain nonzero HP while active target 7 is defeated. DS screenshot 0023 still displays the Ogan label despite target 7/header `71`; an earlier operator Goblin-name comment was corrected. Extra dumped DS record 11 is outside the established valid 0–10 range and is not a combatant.
- DS `after-world-heal` is preconfirmation. The confirmed Shelter capture restores only active party HP/MP and consumes one stock item. Scene reward captures commit EXP/Gold before HP/MP/TP settle; the first `5D` and final frozen state provide settled resources.
- DS `final-world-before-save` at frame 8797 is misnamed field state, retained and excluded. An obstacle required replanning; the true world capture is `true-final-world-before-save` at frame 9158. No save was attempted at the premature capture.
- Live SNES post-battle character caches can decode as spurious attack/effective HP. The ordinary save rebuilds nine such bytes; fresh reload admits no exceptions. DS residual slot changes include existing loader cleanup, count/checksum/time/RNG and world/route fields. Residual families are qualified in the independent review, not asserted to have exhaustive byte-level semantic closure.

## Prospective receiving checks and limits

October 8 follow-up: the [counter-tail plan](../research/story-tata-counter-plan.md)
is implemented with admission table version 11. [Both actual return orders](story-tata-transport-validation.md)
now pass the three reachable consumers; the original `086` predicate was still
pending when the Tata counter return was retired on October 17, 2026 and replaced
by the campaign profiles. The requirements below preserve the earlier native-control
handoff as history. These native controls themselves add no write ownership.

The paired static consumer audit identifies four direct predicates whose outcomes change between `5A` and `5D`: Tata entrance non-repeat, the Sandorino inn owner clue, and the two Zenan Bridge music branches. These are prospective receiving checks. Native control completion does not show that a converted `5D` save executes them correctly.

| Consumer | Bounded follow-up |
|---|---|
| Denadoro entrance `091`, script `22` | Cross the observed Tata trigger after exact immediate save/reload; verify no scene repetition and ordinary exit |
| Sandorino Inn `08A`, script `B7` | Talk to the owner without payment/rest and record his Denadoro clue |
| Zenan Bridge `086`, script `1D1` | Observe the post-`5D` music branch and ordinary exit |
| Zenan Bridge `087`, script `1D2` | Exercise the sibling map separately |

The decoder census covers 489 SNES scripts and 645 DS scripts, with 43 and 25 spans reporting errors respectively. DS map labels reuse matched SNES script IDs. Indirect aliases, copied locals, legacy counter shadow, dynamic world bytecode and engine/control-flow coverage remain limits; static absence is not exhaustive consumer closure. Both script and engine findings retain their source/decoder hashes in the ignored audit map.

A prospective counter tail must require exact ancestor `5A` / source `5D` / template `5A`, with every primary map `1F1`; only event `000` may change among non-excluded events. Whole bytes `007` and `074` must be zero on ancestor, source, template and output. The tail must suppress globally admitted pickup/history scope rather than merely add `5D` to a pair/table. Existing keys, roster, magic and loss-free player guards remain required. Learned-tech membership is absent from StoryRecord ancestry; current guards do not prove it unchanged. No sidecar schema growth is proposed. “Counter-only” describes new story ownership: source locations/copies and ordinary player writes remain coupled. Both actual sidecar-backed return directions and three reachable receiving consumers are now recorded in the linked transport result; the original four-consumer gate was left pending at `086`. The hash-bound design review records these requirements without extending profile support.

All sessions record creation Git metadata for clean checkout `0ef497b`; executable, core, ROM, config and helper hashes are bound separately. Visual observations remain attributed to operator review. Completed input logs are preserved without claiming every queued attack executed or that a full exact replay was performed. Raw saves, screenshots, RAM, action logs and ROM-derived listings remain ignored; only hashes and derived findings are curated.
