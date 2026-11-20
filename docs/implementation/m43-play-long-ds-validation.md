# M43 LONG-DS: continuous converted play through D5 (D6 reached unsaved)

November 20, 2026. **Incomplete: D6 checkpoint, ending and New Game+ unverified.**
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
helper stops and rejected premature freezes are operator variance. Arena and treasure menus remain unverified.
Owned sessions are stopped and assigned ports free. Relay 5 T0 passed (exit 0):
4,631 tests with private data and 3,322 without, with 100% coverage in both.
The two publication candidates passed the leak scan; earlier relay checks remain
historical.
Private `progress.json` and `stop-note.md` identify the latest durable save and resume.

## Relay 6

D4 resumed from save 80 in a fresh owned session, with eight known character
clears and all other mapped regions exact. The party crossed Death Peak and
defeated all three Lavos Spawns without KOs. Every confirmed attack targeted
the mouth. The three boss wins were frozen at the first reached save point as
counts 82, 84 and 86. Automatic navigation fell from the windy ledge once.
The native waypoints crossed it on the next approach.

The party aligned the third shell at (16,15), climbed the ledge, and rescued
Crono with the Time Egg and Doppel Doll. The game returned directly to the
End of Time. D5 was frozen at 1D0 (24,22), count 87, SHA-256 prefix
`8719855b`. Fresh reload reproduced the known character clears and native
tertiary copy of the primary location. The original-sidecar return exited 0
with zero losses and 261 changed slot bytes versus D3. Shared story and
common player fields matched after the documented stash and name crosswalks.
The return sidecar captures DS-only 1FB. The new native event differences
are an optional Vedic Blade chest and active-party dialogue selection.
The old Factory route bit still differs after both saves open the middle cave.

## Relay 7

Relay 6's live session still held an unsaved Mega Mutant win. Relay 7 left the
Omen and saved it on the world map (count 90). The party was about five levels
below the native M15 party at the same point (35/36/39 against 40/39/44) and
lost two Omen hallway fights. Twelve Geno Dome conveyor passes, the native
method, raised the levels to Crono 46, Marle 44, Robo 44 and Magus 48. Reserve
members gained experience too. The save count reached the DS cap of 99 during
these passes. Later saves were frozen under the harness rule for capped saves.

In the Black Omen the lineage beat the Giga Mutant, the Terra Mutant and the
Elder Lavos Spawn (head only), plus the guard groups. Each boss win was frozen at
the next save point: 145 (2,23) or 1C2 (3,9). Neither save point is
visible until its room's guard battle is won. In DS scripts 0x186 and 0x197,
event 0x5A bit 0x02 (145) and bit 0x04 (1C2) shows the save point and removes
the guards. Native M15 also saved there only after those fights. This is game
behavior, not a converter difference.

The Queen Zeal chain has no save between its three fights. The native M15
Marle/Crono/Robo policy, unchanged apart from session guards and two
substitutions (below), beat Queen Zeal (1C3, 12000) and the Mammon Machine
(1A6, 18000) twice. The first run lost to the final Queen (6B, 20000) with her head at 2332 HP.
The second run beat her. The counter changed from D5 to D6 on the 6B re-entry, and
scene 0CE went from 3 to 6, matching native. Shell modes 1-9 were then cleared.
The party was wiped in mode 10 at shell HP 3168 because the mode-9 controller
carried on into mode 10 and fought it with the wrong party. No save is possible
in this chain, so D6 was observed but is not durable. The latest durable save
is D5 at 1C2 (3,9), with Marle, Crono and Robo, SHA-256 prefix `f0ffbb12`.

The native policy needed two substitutions. Cure Wind (Marle+Robo) is not learned
in this lineage, so Robo's Heal Beam was used instead. Athenian Waters (3) were
scarce, so Marle's Arise was added as a fallback revive. Guessed cause for Cure
Wind: Robo learned Heal Beam while Marle was out of the party, so the pair tech
was never added. This was not verified. Other losses were operator variance
from controller limits: item-cursor timing on the scrolling battle list, MP
starvation, and fleeing too long. Each was recovered by reloading the latest
game-written save; nothing was reconverted. No wrong dialogue, missing or extra
key item, repeated scene or corruption was seen. The four Nu items shown at 13B matched
the native ROM listing.

All owned sessions are stopped and ports are free. The D6 save inside Lavos,
inner Lavos, the ending and New Game+ remain pending. The private
`stop-note.md` gives exact resume steps and the tool fixes for mode 10.
