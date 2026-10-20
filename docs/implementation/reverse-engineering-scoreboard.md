# Reverse-Engineering Scoreboard

Use the [mapping matrix](../overview/mapping-matrix.md) for implemented fields and
the [milestones](../../plans/project-completion.md) for status. This page separates
current evidence from older archive hypotheses; it is not another task queue.
Updated October 17, 2026.

## Current evidence boundaries

| Family | Confirmed scope | Remaining boundary | Evidence |
|---|---|---|---|
| Characters, HP/MP, EXP, growth, stats and equipment | Both directions own the verified subset with representability guards; both ROMs apply identical rules to character state and all corpus conversions carry the true state (M9) | Gold Earring and Third Eye stat handling rests on ROM code only | [Character parity](character-parity-validation.md), [character validation](character-fidelity-validation.md) |
| Shared techs, TP and magic access | Coupled transfer with count/mask/TP and loadout guards; the tech flags byte travels with the techs (M9) | `*.default` keeps the template's tech unit when magic access differs | [Character validation](character-fidelity-validation.md), [magic access](../research/magic-access-default-risk.md) |
| Ordinary inventory and keys | Source-exact or merged ordinary counts per profile; the campaign profiles carry keys from the source | DS-only consumable/key indices are bounded by their native tables (last `2A`/`2C`) | [Inventory contract](inventory-merge-design.md) |
| Story, party availability and locations | The campaign profiles carry the event buffer, locations, roster, joined mask and keys of world and save-point saves through `D6` (T1/T2); DS world/era bytes follow their DS ROM writers | Play after a conversion (M12–M15); late DS bytes rest on ROM writers and New Game+ saves, not first-cycle saves | [Campaign validation](campaign-differential-validation.md) |
| Epoch | SNES `0x803..0x815` decoded and carried both ways; flown after conversion (M11) | — | [Epoch state](epoch-state-validation.md) |
| Names | Visible fields transfer within the verified encoding/capacity boundary; unrepresentable names are reported and sidecar-restored | DS tail/padding bytes stay preserved | [Mapping matrix](../overview/mapping-matrix.md) |
| Timer and resources | Gold, save count and time transfer; DS timer mirror is written; DS-only resources are explicit in reverse reports | No implication that adjacent resource or metadata bytes are owned | [Progress validation](progress-validation.md), [reverse representability](reverse-representability.md) |
| Fair resources and household history | Carried with the event buffer by the campaign profiles; bounded cat/candy, Silver Points and household profiles for recorded families | Ending behavior (M13) | [Fair-history validation](fair-history-validation.md), [character parity](character-parity-validation.md#fair-and-household-history-ct-021) |
| DS-only systems | Every DS-only byte has a stated rule (derived, template or sidecar-restored); history OR-merges back (M8) | DS-only content played after a round trip (M14) | [DS-only history](ds-history-validation.md) |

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
mapping remains incomplete, and the PC release is later work. See
[Steam research](../research/steam-save-decryption/blocker-ledger.md).

For historical corpus membership, provenance, tooling and candidate regions,
use the [archive summary](archive-corpus-summary.md) and its local report paths.
Raw saves, emulator states,
ROMs and extracted binaries remain ignored under `local-data/`.
