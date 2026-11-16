> Historical record: `chrono_trigger.ds.rescue_experimental`, `chrono_trigger.snes.rescue_experimental` was retired on November 15, 2026; the campaign profiles supersede it.

# Cathedral Rescue Progression Evidence

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

The rescue checkpoint has separate opt-in experimental profiles. Independent
[SNES scene evidence](../../data/snes_rescue_scene_evidence.json) and
[DS scene evidence](../../data/ds_rescue_scene_evidence.json) identify matching
script stages, but ROM tracing does not establish successful gameplay transport.
`chrono_trigger.ds.rescue_experimental` and
`chrono_trigger.snes.rescue_experimental` admit only the recorded post-farewell
`1C` references, before Marle rejoins. Both directions pass immediate normal
save/fresh reload and castle, Marle recovery, and battle continuation. The
[acceptance record](../../data/rescue_transport_validation.json) tracks the
completed Cathedral revisit branches. The existing
[Cathedral validation](cathedral-checkpoint-validation.md) covers the earlier
recruitment and organ checkpoint only.

The [treasure audit](../../data/rescue_treasure_evidence.json) found a defect in
that earlier boundary: the original SNES template has two castle chests opened
that remain closed in the DS template. Copying the bag without those pickup
flags changes reward availability. Both ROMs independently identify event
`04&40` as the Queen's Chamber Ether chest and `1E&08` as the Queen's Tower
Potion/Tonic chest. Both corrected DS chests report empty without an award, and
the game-written DS return passes reverse SNES battle/save/fresh reload. A
further audit identifies `1D3&08` as the Guardia Forest Power Tab/Strength Capsule
pickup. Checkpoint plans now carry all three source bits with the bag and stats;
other event bits remain bound and target-owned. The forest correction passed
DS immediate save/fresh reload and tested no-award interactions; its game-written DS return also passed SNES battle/save/fresh reload.

As of September 25, 2026 (local time), normal SNES gameplay completed the
Headquarters puzzle, defeated Yakra, completed the Queen interaction and Frog's
departure/farewell, and saved on the world map before Marle recovery. A fresh
process loaded that normal slot-2 save successfully. This run descends from the
previously validated converted SNES save; it is not an untouched original-save
control. The independent DS control described below was completed subsequently.

[Runtime provenance](../../data/rescue_runtime_progress.json) preserves the earlier
Headquarters save/reload history and records the new save, inspection, screenshot,
and read-only RAM hashes. The normal save sequence is:

| Save | Map (hex) | X/Y | Counter (hex) | Gold | Save count |
|---|---|---|---|---:|---:|
| Headquarters before puzzle | `83` | `(17,41)` | `15` | 2,110 | 11 |
| Headquarters puzzle complete | `83` | `(17,41)` | `15` | 3,670 | 12 |
| Royal Guard Hall before Yakra | `84` | `(3,39)` | `15` | 4,100 | 13 |
| World after rescue/farewell | `1F1` | `(35,26)` | `1C` | 4,700 | 14 |

All four saves are slot 2. The new post-rescue file is `snes-post-rescue.srm`,
SHA-256 `28d0121636232da9aab0b02d58be8ed3c9decd0cf381409ce5574ed3551bdb08`.
Its full roster is `00 02 84 84 01 80 80 80 80`, joined mask `E8`.
The final save screenshot is `ct-rescue-260925-234837.png`; fresh reload is
`ct-rescue-260925-235005.png`. PID `52901` exited before PID `77464` loaded slot 2.
The fresh read-only capture matches the saved-world event-buffer, location,
roster, and joined-mask hashes. Payloads remain under ignored
`local-data/runtime-probe/rescue-transport-20260925/`.

All counters, map IDs, event offsets and masks below are hexadecimal; coordinates
are decimal. Exact ROM hashes, resource hashes, command bytes and interpreter
addresses are recorded in the evidence JSONs.

| Stage | Confirmed script behavior | Transport consequence |
|---|---|---|
| Headquarters puzzle, map `83` | Event `FF` bit `04` opens the onward north door. Bit `02` controls other puzzle tiles; bit `08` can reset on initialization. The normal completed-puzzle save has `FF=16`, including `02`, `04`, and the prior organ bit `10`. | Preserve distinct puzzle bits; do not infer completion from the chapter counter. |
| Headquarters stair conveyor | Independently traced DS reload logic restores the east southward conveyor when `FE&18=08`; values `10` or `18` select the west layout. The SNES normal route retained `FE=08`. | The west bit must remain bound. Setting the east bit without accounting for the west bit does not select the east layout. |
| Royal Guard Hall, map `84` | The direct save-point menu path sets `F3` bit `08`; initialization uses it to suppress encounter objects. Headquarters initialization clears it. Native SNES pre-Yakra has `F3=08`, while the DS main-menu save has `00`. | This Hall encounter latch is distinct from a boss-defeated flag. The rescue candidate copies the actual source bit. |
| Yakra battle, map `C6` | The postbattle sequence sets event `1ED` to `01`. The SNES consumer identifies it as a keep-current-song latch. | This is not a boss-defeated flag. Winning the battle and completing the Queen interaction are separate stages. |
| Queen interaction | Sets counter `1B` and warps to castle map `78`, X/Y `(31,30)`. | Bind the completed interaction and its location state together. |
| Throne-room departure | Clears event `1ED`, sets counter `1C`, removes Frog from the active party and marks his roster entry inactive. | Counter, full roster and party availability must remain coherent. |
| Southern castle farewell | Sets `A1` bit `20` without advancing counter `1C`; initialization uses it to hide Frog after the farewell. Native `A1` changes `03 → 23` before world save. | A counter-`1C` checkpoint must distinguish before/after farewell; preserve other `A1` bits. |
| Marle recovery, map `7A` | Adds Marle, clears event `A1` bit `04`, and sets counter `21`. | This is a later checkpoint with different membership and event state; `1C` and `21` are not interchangeable. |

Both games retain character identity in inactive roster bytes: `80..86` are
valid inactive entries, including within the first three active slots. A vacated
Frog slot can contain `84`, rather than `80`. DS active-member lookup scans all
three slots instead of stopping at an inactive entry. Canonical active membership
must exclude these entries while native roster bytes remain available for
preservation. Inactive membership does not imply that the historical joined bit
should be cleared. SNES `D4` leaves inactive `84` in the vacated active slot and
inserts active `04` in the reserve area; the following `D1` finds that active
entry and marks it `84` too. The resulting **two inactive `84` entries** are
now observed in the post-rescue normal save and fresh reload. Do not replace
either with `80` or deduplicate them. The southern farewell does not perform
another roster removal. Independent DS traces corroborate the inactive-ID and
farewell semantics; the subsequent native DS save/reload retains the same roster.

The stage captures distinguish the transient audio latch from persistent story
progress: `snes-yakra-won` is still counter `15`; `snes-castle-arrival` has counter
`1B` with `1ED=01`; `snes-frog-departed` has counter `1C` with `1ED=00` and the
double-`84` roster. `snes-rescue-world` adds `A1=23` without another counter or
roster change. These snapshots do not establish ownership of every changed byte.

On September 26, a separate continuation from the fresh-reloaded SNES rescue
save re-entered the castle without replaying the rescue or farewell, recovered
Marle, and saved normally on the world map. Counter `21`, roster
`00 02 01 84 81 80 80 80 80`, joined `E8`, 4,700 gold and save count 15 survived
a fresh-process gameplay reload. The saved and reloaded event buffer, location,
roster and joined bytes match exactly. The normal menu showed Marle at level 7,
HP 109 and MP 20. No battle had been performed when that save was frozen; it does not
establish converted-save continuation or make `21` an accepted rescue source.

A subsequent native branch won two normal Guardia Forest encounters and
revisited Sanctuary, Headquarters, Hall and Command. The organ and north
passages remained open. Headquarters cleared `F3&08`, while `FE=08` restored
the east conveyor: walking south descended the stair, and repeated north input
could not ascend it. Command had no Yakra or Queen and no rescue/reward replay.
Events and inventory were byte-identical from Headquarters entry through
Command. The party saved at world `(25,35)`, counter `21`, gold 4,894 and save
count 16; a fresh process reloaded matching events, roster, joined state,
location and inventory. This remains a native control, separate from converted
rescue acceptance.

## Independent DS checkpoint and admission

The original DS pre-recruitment save was played through recruitment, the organ,
Headquarters puzzle, Yakra, Queen return and Frog's farewell without a converted
baseline. The normal slot-1 save at world `(35,26)` has counter `1C`, `A1=23`,
`FE=08`, `FF=16`, full roster `00 02 84 84 01 80 80 80 80`, and joined `E8`.
Its SHA-256 is
`4d802120bfc870577c434661abcee0907c7b38bfc7b4803cf3b54cbac5f79ece`.
A fresh process returned to gameplay; all 512 event bytes match the save.
The pre-reload live roster cache was stale, while the serialized file and
fresh-reloaded roster agree. Do not treat that old cache as current party state.

The [full comparison](../../data/rescue_checkpoint_comparison.json) found only
the known cross-platform pickup/history differences and Hall latch. The native
DS main-menu save retained `F3=00`, unlike the SNES reference's `08`; the planner
copies the actual source latch. Both native bags pass complete coupled planning.
Fair currency, trial choices and other retained history remain target-owned,
so this is partial progression transport.

The rescue profiles require their own exact source references and the original
pre-Frog target templates. They write counter `1C`, farewell `A1&20`, Hall
`F3&08`, conveyor `FE&08`, puzzle `FF&16`, three source pickup flags, the full
roster/joined mask, and same-map X/Y `(35,26)`. They retain all fingerprint masks
and complete coupled player-state requirements. Other stages and unknown
location/event/opaque differences reject; no whole event-buffer copy is allowed.

An independent boundary review found no additional required write in the native
comparison. Preserved target secondary location/facing remains the most uncertain
assumption. Both converted outputs now pass immediate normal save/fresh reload
before any movement or map transition. The reverse input is the actual
game-written DS return, with its explicitly observed fingerprint.

## Runtime-control qualification

The earlier claim that a `caffeinate` assertion alone stabilized the controller
is superseded: stalls also occurred while that assertion remained active.
The [task-local workaround record](../../data/retroarch_runtime_workaround.json)
documents the normal-speed FASTMOTION wakeup path (`fastforward_ratio=1.0`) and
its separate display-sleep mitigation. The runtime operator observed continued
gameplay from `04:38:19` through `05:49:17` UTC on September 26, with no further
CUA window wake after `04:38:13`. Occasional UDP/screenshot latency remained.
This bounded result is not a general RetroArch fix or proof of exact pacing;
no persistent system power settings were changed.

## Converted continuation acceptance

The [runtime record](../../data/rescue_transport_validation.json) identifies
production outputs, immutable normal saves, hashes, and separate branch reports.
Both directions first saved and fresh-reloaded on the overworld before moving.
The SNES reload matches all six captured regions. The DS reload matches all 512
event bytes, inventory, keys, roster/joined, gold, names and the mapped primary
and secondary location tuples. Eight opaque character-byte differences remain
recorded explicitly. The earlier thirteen location-cache differences came from
comparing unlike save/RAM layouts; the [corrected reload checks](runtime-reload-validation.md)
use the serializer's field mapping. The third tuple and padding were not checked.

Separate copies re-entered and exited the castle without replaying the farewell,
recovered Marle once (`1C→21`), completed an ordinary forest battle, saved and
fresh-reloaded. DS earned 74G and a Potion; SNES earned 120G. Four healing items
were consumed in each branch, including one inferred battle Tonic on SNES.
These later `21` saves are validation outputs, not newly admitted source families.

The Cathedral branches separately exercise the open organ passage, Headquarters
Hall-latch reset, completed conveyor, Royal Guard Hall and empty Command altar.
Both branches saved normally and passed fresh-process gameplay reload. The only
event change across each Cathedral trip was `F3:08→00`; inventory, keys/roster
and character state stayed unchanged. Equal story counters
alone do not establish equivalent progression. All unowned event, key and opaque
state stays bound; the rescue profiles do not copy the whole event buffer or
transport general location (the campaign profiles do).

The DS exit audit independently found the overworld destination handler at
`0x02103970` regenerating secondary history, and the field initializer at
`0x02100884` replacing the third tuple from the destination primary tuple.
The castle-specific command record and complete legacy/runtime bridge order
remain unverified. This positive producer evidence reinforces the immediate
save/fresh-reload requirement; it does not prove that every earlier consumer
ignores old history. See the DS exit section of
[location evidence](../../data/location_static_evidence.json).
