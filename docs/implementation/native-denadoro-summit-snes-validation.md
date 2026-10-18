# Native SNES Denadoro summit validation

The native SNES control completed both summit battles, received the ordinary
broken Masamune, made one world save at counter `60`, and passed a strict fresh
load. The later [native summit revisit](native-denadoro-summit-snes-consumer-validation.md)
passed its bounded consumer checks. The summit return contract was retired on
October 17, 2026; the campaign profiles carry counter `60`.

The [curated record](../../data/native_denadoro_summit_snes_validation.json)
binds the ignored captures, journals, independent combined-battle review and
endpoint audits. It follows the [producer protocol](../archive/native-denadoro-summit-plan.md);
the [DS producer report](native-denadoro-summit-ds-validation.md) records the other
native control. Payloads remain under ignored
`local-data/runtime-probe/native-denadoro-summit-20261008/`.

| Boundary | Retained observation |
|---|---|
| Native source | `2a5ae438…1995`; counter `5D`, count 29 |
| First phase | Native IDs `97/98`, slots 9/10, max 1000; reward 400 EXP/4 TP/400 G; post-reward Mune dialogue at 57031 |
| Combined phase | Native ID `99`, slot 6, max 3600; initialized 58563; reward 500 EXP/10 TP/1500 G; true field 77483 |
| Award message | Frame 80459: broken Masamune message; counter still `5D`, item50 absent |
| Actual award writes | Frame 80523: counter `5D → 60`, ordinary weapon `50` count0→1 |
| World transition | Frame 81491: primary `1F1 (53,63,1)`, still transitioning |
| Grounded landing | Frames 81795/81915: actual world `(49,74)`, independently viewed twice |
| Normal save | Frame 82373: `5e0e9b35…42f3`, count 30, selected checksum valid |
| Frozen tuples | `1F1 (49,74,1)`; `097 (8,0,1)`; `097 (5,27,4)` |
| Fresh child | Frame 604: all ten mapped regions exact, zero exceptions; grounded world `(49,74)` |

The first-phase result is `audit/snes-boss-agent-phase1-result.json`, SHA
`27a81a41700805ef42a7e86e4ab1a95998e4ed3ec0b53708ab76e6777db381ef`.
Its reward and field observations distinguish victory from retained enemy caches.
The combined result is `audit/snes-boss-agent-phase2-fight-result.json`, SHA
`83cd3579b10113894e6ebd448e53e50c7e05703825b88e7d927daa1b1ed81436`;
the curated record also binds its independent review and artifact ledger.

Combined effective damage accounts for 3600 HP: physical 1285, Fire 2023 and Slash 292.
Thirteen physical confirmations include a final displayed 182 against 4 remaining HP;
only 4 is counted. Twelve Fire casts debit 24 MP and five Slash casts debit 10 MP.
Each Slash interrupt has an observed dissipation message and charge transition;
retained charge `0A` alone is ambiguous. Thirteen Aura effects debit 13 MP.
Two below 100 HP pauses required explicit review; the general guard stayed 100.
Aura 14 was manually confirmed under separate review but never debited MP or
restored HP before victory. Its effect and cancellation cause are unproven.
No item was used during the combined battle or endpoint continuation.

From source to frozen endpoint, raw 512 event deltas are `000:5D→60`,
`074:00→03`, `0F3:00→20`, `1EE:10→08`, and `1F3:00→10`.
Normalized StoryRecord excludes `1EE`; the raw capture retains it. Whole `007`
remains zero. Ascent sets `074` before battles, so those bits alone do not prove
victory. All 44 tech bytes, names, roster/joined state and key items held.
Raw bag changes are weapon 50 absent→1, C6 count 3→5 from earlier earned rewards,
and C8 count 5→3 from two earlier Shelters. The award itself changes only weapon 50.

The frozen file records C16 HP259/277 MP26/38, M15 HP44/228 MP24/40 and
L16 HP250/265 MP12/42. Gold is 5291. Earlier live projections had anomalous
name/maxHP caches and inherited uncaptured fields; they do not establish saved
resources, checksum or timer. The actual frozen file governs those facts.

The save menu, slot 1 and overwrite Yes were each viewed before confirmation.
Count 29→30 proves one game-written save. Unselected slots and all bytes outside
the selected slot **and its known checksum** held. Physical offsets `1FF0/1FF1`
store the selected-slot checksum outside its `0A00` data: `7740→F116`, both
independently recomputed. The earlier generic “unassigned globals” description
is superseded by the bound checksum qualification; its original audit remains.

Retained failures include premature award-message 80335 and settled-world 81611
labels. X at 81611 was ignored during flight and caused no menu/save. Root reviewed
two grounded screenshots and fresh raw 81915 before another menu attempt.
The first frozen audit failed solely because the parent was still running;
the new post-stop audit passed its declared conditions. A wrong module import
and `Region.length` declaration error stopped before dependent runtime calls.
The first command's yielded metadata was omitted from its printed result;
completed artifacts and paired journal steps were verified before continuation.

The reload declaration required ten exact SNES regions, with no DS cleanup
exceptions. Locals are captured separately and have no saved-region mapping.
After fresh boot 604, only reads, screenshot and stop occurred. Parent, child and
caffeinate processes exited; port 55402 was free and frozen/working hashes held.
The ledger has 3131 exact paired steps through 82373 with no continuity findings.

The root verified 269 artifact bindings and six loaded-module hashes before
later shipping integration. These are historical bindings; rerunning an old
audit against the subsequently changed source does not replace that evidence.
The later [native `097` no-repeat consumer](native-denadoro-summit-snes-consumer-validation.md)
is recorded separately. Summit transport admission, converted lineage, audible
playback, full replay or whole-campaign acceptance does not follow from this producer report.
