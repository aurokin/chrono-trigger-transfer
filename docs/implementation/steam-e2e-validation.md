# Installed Steam CLI acceptance — STEAM-E2E

October 28, 2026. Tested master `7b8fb7115180b7939341d3ac8c813bb654adada5`
from a fresh wheel/venv on herb, pinned build 11890051, Steam OFFLINE and Cloud ON
by explicit task override. **Acceptance is blocked by the played Arena return.**
[Derived evidence](../../data/steam_e2e.json) owns commands, hashes, stage results,
exact proposed documentation text and exclusions. Private evidence:
`local-data/runtime-probe/pending-20261025/steam-e2e/` and herb
`~/workspace/ct-m37/e2e-20261028/`. No conversion code or operator/design files changed.

1. **P1: played Arena return cannot write its output.** The installed wheel exports
   the saved-training DS source, Steam loads/saves/fresh-loads it, then the documented
   `steam-to-ds --sidecar-in arena-export.saveconv.sidecar.json` exits 2:
   `Export does not reproduce the source's planned shared values`. Both dry-run and
   real write fail; no returned save is published. Unchanged exact-recovery dry-run passes.
   Diagnosis: `directions/steam.py` captures a new played sidecar after restoration;
   `capture_played_return` replays the ordinary direction, which omits the seven
   restored consumables. Its normalized comparison differs in exactly 21 item/count
   bytes at `0B20–0B3A`. The underlying diagnostic restoration preserves the monster
   state and 346-second remaining duration; it is **not** a CLI acceptance workaround.
2. **P2: documented SNES → DS → Steam route encounters its first-hop sidecar.**
   An otherwise admitted second-hop DS source beside its SNES/DS sidecar exits 2:
   `Sidecar requires an internal DS/Steam conversion`. Copying only the intermediate
   DS save to a fresh source pathname allows the Steam hop while retaining both
   hop-specific sidecars. The record includes an unambiguous valid-name reproduction.
3. **P3: stale runtime scope warning.** Successful CF and Arena exports still say
   “sampled fields, qualified worlds, C3 and NG+ only”; the README describes CF/Arena.
   The guide's Cloud-OFF/client-exit recipe also cannot be followed literally under
   this task's Cloud-ON/no-client-restart override. Online import remains unqualified.

Early `03`, mid `6C`, late `D3`, CF and active NG+ journeys cover explicit manual-slot
imports, native Steam saves/fresh loads, bound DS returns, native DS saves/fresh
loads and played Steam returns. Consumers include Mother's 200 G allowance, Gato's
15-point victory, Melchior's Masamune dialogue, the North Cape clue and Blackbird
exterior/hint/duct transitions. DS raw comparison failures are retained: eight
established character clears, plus the previously classified CF facing, tertiary
location and scratch-local refreshes. Every other compared region is exact.
Six folder exports preserve every unselected file/companion; sidecars stay outside.
Unknown executable, Resume filename, unsupported source/template and live-folder
output refusals return 2. Exact stage completion is recorded separately in JSON.

The 27-file original prefix restored hash-exactly (`5378581e…ef7ff2f`); Steam
PID98468 stayed alive, OFFLINE, Cloud ON. All eleven owned DS sessions, the game
and the owned input daemon stopped. T0 passed: 4,623/5 with private data and
3,314/1,314 without (passed/skipped), both 100% line/branch coverage, plus lint,
types and complexity. Cleanup evidence is in the JSON. The initial userdata cache
was not separately snapshotted; the final cache is retained privately and retired
to the prior documented empty baseline, so only prefix restoration is hash-proven. A mise path lookup unexpectedly pruned older tools; its private incident record names the
versions. No further mise calls or host-tool installation/recovery were attempted.

Not established: Arena's blocked DS/final Steam stages, title NG+ initialization
(the completed-source probe refused mismatched `1DA` locals 13/15/255), every story
route, online Cloud reconciliation, Windows/Deck native acceptance, or whole-Steam-RAM
parity. Earlier milestone evidence is not substituted
for a fresh installed-CLI stage. Nothing was pushed, tagged, published or deployed.
