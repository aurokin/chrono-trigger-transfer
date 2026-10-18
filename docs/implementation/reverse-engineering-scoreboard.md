# Reverse-Engineering Scoreboard

Use the [mapping matrix](../overview/mapping-matrix.md) for implemented fields,
the [task board](../../plans/task-board.yaml) for work status, and the
[roadmap](../overview/roadmap.md) for priorities. This page separates
current evidence from older archive hypotheses; it is not another task queue.

## Current evidence boundaries

| Family | Confirmed scope | Remaining boundary | Evidence |
|---|---|---|---|
| Characters, HP/MP, EXP, growth, stats and equipment | Both directions own the verified subset with representability guards; early-party and permanent-strength blocks include native, direct and actual-return gameplay | All broad behavior families remain open; other boosts, accessories, caps and characters need wider evidence | [Character validation](character-fidelity-validation.md), [behavior matrix](../../data/character_behavior_matrix.json) |
| Shared techs, TP and magic access | Coupled transfer with count/mask/TP and loadout guards in both directions | Unrelated bits remain preserved; tested encounters do not establish every later technique | [Character validation](character-fidelity-validation.md) |
| Ordinary inventory | Opt-in source-exact transport rejects unsupported or malformed entries; repeated consumption, purchase, conversion and reload checks pass | Keys stay tied to template progression; pickup availability requires separate event evidence | [Inventory contract](inventory-merge-design.md), [repeatable transport](../../plans/archive/repeatable-transport.md) |
| Story and party availability | Independent scene traces and save/reload controls support separate Cathedral and post-farewell rescue profiles, including mapped castle and forest pickups | Both converted rescue continuation branches pass; general story transport remains unimplemented | [Cathedral validation](cathedral-checkpoint-validation.md), [rescue evidence](rescue-progression-evidence.md) |
| Map, coordinates and location history | Primary fields have serializer/loader evidence; Cathedral and rescue profiles write only same-map X/Y for exact references | Defaults preserve location; secondary/third tuples remain unowned; DS `0x204A` is not a verified era | [Progress validation](progress-validation.md), [location evidence](../../data/location_static_evidence.json) |
| Names | Visible fields transfer within the verified encoding/capacity boundary; unrepresentable names are reported | DS tail/padding bytes stay preserved | [Mapping matrix](../overview/mapping-matrix.md), [open questions](open-questions-and-experiments.md) |
| Timer and resources | Gold, save count and time transfer; DS timer mirror is written; DS-only resources are explicit in reverse reports | No implication that adjacent resource or metadata bytes are owned | [Progress validation](progress-validation.md), [reverse representability](reverse-representability.md) |
| Fair resources and household history | Bounded cat/candy history and Silver Points profiles; native cap controls and recorded converted continuations | Defaults preserve fair resources; remaining cat/candy return order, paired household population and ending behavior remain open | [Fair-history validation](fair-history-validation.md), [Silver Points validation](silver-points-transport-validation.md) |
| Late-game DS metadata and DS-only systems | Archive and executable analysis identify candidate regions for ending/unlock, extras and bestiary data | Candidates do not authorize writes or prove progression compatibility | [DS ROM analysis](../research/nds-rom-analysis.md), [archive summary](archive-corpus-summary.md) |

A confirmed interpretation is not automatically a write contract. Profiles must
own the field explicitly, and runtime evidence applies only to the recorded
inputs and tested continuation. Unknown bytes remain preserved.

## Retained archive findings

The archive MP hypothesis was superseded: the old level/level-copy pair was
max/current MP. EXP and remaining EXP were subsequently confirmed using corrected
fields, battles and ROM consumers. Those discovery tasks are complete; their
older notes must not direct new writes. See
[runtime corrections](runtime-mapping-corrections.md).

The early progression archive narrowed hotspots but could not isolate story
semantics. Later controlled Cathedral and rescue traces provide direct event
setters and consumers. In particular, DS `0x0D41` now has joined-mask evidence;
the older Steam alignment's coarse story-ladder interpretation does not replace
that mapping. Secondary location history and other metadata still require
specific evidence rather than another broad archive sweep.

Steam corpus decryption is available as supporting research; inner layout
mapping remains incomplete and Steam conversion is out of scope. See
[Steam research](../research/steam-save-decryption/blocker-ledger.md).

For historical corpus membership, provenance, tooling and candidate regions,
use the [archive summary](archive-corpus-summary.md) and its local report paths.
Raw saves, emulator states,
ROMs and extracted binaries remain ignored under `local-data/`.
