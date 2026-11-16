# M43 LONG-DS continuous play: through 88

November 15, 2026. **Incomplete; no ending or full-route pass.** Question
`LONG-DS` in [playthroughs](../../plans/playthroughs.md). Conversion base
`8e33727aaea6939a7a8f6455a621fe34f6e33090`; branch
`t3/audit-long-ds-playthrough`. No conversion code changed.

Native SNES `mel6C` was converted once onto earliest DS `fair_pre`, slot 1,
with default campaign/profile/policy and automatic sidecar handling. Play resumes
only its game-written saves. Forward, baseline return and every checkpoint
return exit 0 with no losses. All private saves, reports, sidecars and inputs remain
under `local-data/runtime-probe/audit-20261115/play-long-ds/` in the main checkout.

| Counter | Save SHA-256 prefix | Return exit / losses | Changed return-slot bytes |
|---|---|---|---|
| 6F (first runner) | 55ca84fe | 0 / none | 104 |
| 78 | da113366 | 0 / none | 41 |
| 7B | 41564af7 | 0 / none | 15 |
| 7D | aba980a5 | 0 / none | 175 |
| 7E | 86fab605 | 0 / none | 55 |
| 81 | 9c06872a | 0 / none | 34 |
| 84 | 7577db74 | 0 / none | 59 |
| 87 | 87d93b30 | 0 / none | 50 |
| 88 | 9bc73ad7 | 0 / none | 12 |

Each checkpoint is an in-game save, accepted freeze, fresh-process reload,
and return onto the original SNES source with the original sidecar. Shared
canonical events, all three locations, roster, joined mask and keys match each
returned save. Relay 3 world reloads match every mapped region except the eight
known DS character clears (7,26,27,94,95,103,122,123), checked individually.
The first 7E field reload also clears five scene locals and copies primary(24,22)
into tertiary; native first-save control `native-eot01` reproduced this exactly.
Full hashes and diffs are in the [JSON result](../../data/playthrough_results.json).

Relay 2 completed Ioka's feast, Ayla78, Kino7B, Nizbel, Gate Key recovery,
Ayla's departure7D and the return to End of Time7E. Relay 3 completed Melchior's
Dreamstone repair81, Frog's recruitment/Cyrus flashback84, Magic Cave's flashbacks
and DS animated rock-opening sequence87, then Magus Castle's introduction88.
Relay 3's four audited checkpoints include **one required target (88)** and three
extra boundaries (81,84,87). The latest save is count 43, world1F1(84,59).

Relay 4 resumed the accepted 88 save in `s15`, with the same eight boot clears
and all other mapped regions exact. Both Slash forms (3,200/5,200 HP), fake Flea
and real Flea (4,120 HP) were defeated; Slasher was equipped. Marle was KO'd and
revived once during Slash; all three survived both boss finishes. **No required
target was reached in relay 4.** No intermediate save/freeze, new return conversion
or native checkpoint audit was made. The accepted frozen save remains 88/count43.
Unsaved progress is retained in 5,249 controller steps (126,654 frames) and the
`relay4-stop` capture. The harness accepts the log, but fresh replay/capture
equivalence is **unverified**; it must be checked before relying on that continuation.
No new converter defect is established. Menu/readiness corrections and extra
ordinary encounters are operator variance; full inputs remain private.

Through the last audited checkpoint (88), the eight original source/native event
differences remained unchanged:
004,011,013,051,054,055,058,A4. Meanings of011/013/A4 remain unassigned.
The additional `1D1 & 10` is native Hunting Range route residue, reproduced by
`native-hunt01` entry/wait without battle and retained after save/fresh reload.
Both ROMs' script `8A` contains its writer; exact gameplay meaning remains unassigned.
Relay 3 adds only`1EE = 07` versus native `00` after cave combat. This is already proven
battle-result scratch, excluded by `story_state.EXCLUDED_EVENTS` and documented
in [story transport design](../research/story-transport-design.md). The retained
`native-cave01` attempt escaped a different group and did not reproduce the exact
western fight; it is inconclusive and is not evidence for that classification.
No new unexplained story residual or converter defect is established.

Player stats, gear, names, inventory and tech differences reflect independent
histories and observed play; full diffs remain private. Blank/spaced names came
from the SNES source. Operator variance includes navigation/menu retries, relay2's
refused/double-save branch and Nizbel KO, and relay3's Cursed Woods wipe followed
by replay from accepted81. The failed branch was retained. The retry used magic,
won the woods fight, and escaped two return encounters. Cave Grimlings required
magic after a bounded physical attempt. The DS minimap and animated scene looked
normal; Frog's overnight scene restored all seven HP/MP, checked live.

All owned relay/control sessions, including relay4 s15, are stopped; port 56010 is free. Relay4 T0 exited 0: private 4,631 passed/5 skipped, public 3,322 passed/1,314
skipped; both 100% coverage. Release-check rerun is unnecessary because converter
code is unchanged. 9F and later required targets, final Lavos/credits, New Game+,
Frog magic preparation, castle completion, Arena and bestiary/treasure menus remain
unverified. Private `stop-note.md`/`progress.json` contain exact resume instructions.
