# M43 LONG-DS: continuous converted play through D4 (required targets through D3)

November 16, 2026. **Incomplete: ending and New Game+ unverified.**
Question [LONG-DS](../../plans/playthroughs.md); full evidence index in the
[JSON result](../../data/playthrough_results.json). Branch
`t3/audit-long-ds-playthrough`, conversion base
`8e33727aaea6939a7a8f6455a621fe34f6e33090`. No conversion code changed.

Native SNES `mel6C` was converted once onto earliest DS `fair_pre`, slot 1,
with default campaign/profile/policy and automatic sidecar handling. Game-written
DS saves alone advance this lineage. Every checkpoint return uses the original
SNES source and original conversion sidecar. Private inputs, saves, reports and
sidecars remain in `local-data/runtime-probe/audit-20261115/play-long-ds/`.
Earlier relays qualified 6F/78/7B/7E/88 and intermediate 7D/81/84/87.

| Relay 5 target | Save SHA-256 prefix | Return exit / losses | Changed return-slot bytes |
|---|---|---|---|
| 9F | 80e76344 | 0 / none | 261 |
| AB | 5db881a6 | 0 / none | 20 |
| BD | 1185fb64 | 0 / none | 236 |
| CF | b731cab0 | 0 / none | 251 |
| D3 | 1f3ff1a9 | 0 / none | 243 |

Each target has an in-game save, freeze, fresh-process reload, original-sidecar
return and native comparison. Common player fields, normalized equipment, techs,
inventory and resources match their returns. Shared story, three locations,
roster, joined mask and keys match, with the platform stash qualification below.
Game-written full-width Ayla normalizes to SNES ASCII; the sidecar captures the
original. Fresh 9F/AB/D3 loads clear only the eight known character offsets
7,26,27,94,95,103,122,123. BD additionally reproduces native local12 clearing and
tertiary-location copying; CF matches native 24-local clearing and tertiary copying.
All other mapped regions are exact.

Relay 5 recovered relay 4’s unsaved Slash/Flea by replaying 126,654 recorded frames:
**all 12 captured region hashes match**, followed immediately by save/freeze 44.
Ozzie, Magus, Nizbel II, Azala/Black Tyrano, Mud Imp/beasts (Imp fled), Giga Gaia and Zeal Dalton fell
on first attempts; all were saved/frozen at their first reached saveable point.
Frog received Water and learned Heal. Ayla, dactyls, Kino, pendant charging and
exile behaved normally. The first Golem’s intended defeat advanced exile without
retry. Sir Krawlie won first attempt with one Crono KO before Cure; save 61 preceded
Shelter recovery. Epoch acquisition and the first-attempt40-point doll game worked.

Ocean ordinary encounters had no KOs. Golem Twins won first attempt after two
opening Crono KOs were revived; all survived, immediately frozen 72. Intended
Lavos defeat, sacrifice, collapse and Last Village followed normally. Blackbird
restored all 12 gear pieces and gold42974 exactly. Ten interior encounters, wing
Turret and King Dalton completed without KOs; Golem Boss fled its first encounter.
Their forced flight chain had no intervening saveable field; the first landing
was frozen 76. Magus joined after explicit refusal. D3/count 77 was frozen before
Time Egg, doll retrieval, Nu or extra Epoch boarding.

Native residuals are classified individually in private checkpoint JSON. AB has
the same 16 event offsets/values as 9F. Eight original source-pair offsets and
Hunting Range residue1D1 remain unchanged. Additional 9F bytes concern skipped
chests, castle NPC/battle/field flags and optional Magic Capsule. BD adds Silver Points
and a skipped one-time Rubble. CF adds confiscated gear/gold, a sacrifice-scene
coordinate residue and an optional Ocean encounter. CF/D3 stash bytes 0BB..0C6
use different platform encodings: all 12 pieces independently match pre-capture
gear and the SNES crosswalk; story identity is exact elsewhere. D3 adds Blackbird
conveyor settings and optional encounter flags at D1/D3/D6/D7; other 24 residuals
are unchanged. Primary ROM producers and game-written lineage support these
classifications; new fresh native UI flag controls were not run. A3’s NPC identity
and AD’s gameplay label remain unassigned. **No new converter defect established.**

After D3, Time Egg and Doppel Doll were acquired and frozen 78. Fifty Hi-Potions,
20 Shelters and the deployed Nu helpers are durable in save 80, world 1F2(78,77),
before Death Peak; active Marle/Ayla/Magus. This intermediate was not fully
audited. DS maps/scenes looked normal; Bestiary displayed Gato and 75 discovered entries. Menu/navigation corrections,
helper stops and rejected premature freezes are operator variance. Required D5/D6,
final Lavos/credits, New Game+ and Arena/treasure menus remain unverified.
Owned sessions are stopped and assigned ports free. Relay 5 T0 passed (exit 0):
4,631 tests with private data and 3,322 without, with 100% coverage in both.
The two publication candidates passed the leak scan; earlier relay checks remain
historical.
Private `progress.json` and `stop-note.md` identify the latest durable save and resume.
