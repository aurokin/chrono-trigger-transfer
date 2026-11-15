Incomplete: OWNER-2 remains at counter `15`; the Queen rescue and trial/prison route is not completed.

# M43 owner DS → SNES gameplay continuation

PLAY-OWNER-2 continued the predecessor's two game-written saves on Snes9x, using
ports 56002/56003, plus the original DS save on melonDS DS (JIT off), port 56005.
The inherited conversions were made at `8e33727`; this session used harness
`045acd6`. Evidence: [machine-readable report](../../data/m43_owner2_play.json).
Private sessions, screenshots, action logs, saves, sidecars and exact diffs:
`local-data/runtime-probe/audit-20261115/play-owner2/` in the main checkout.

| Menu field | Source | Shown before play | Match |
|---|---|---|---|
| Party | Crono, Frog, Lucca | Same order on both templates | Yes |
| Levels; HP/MP | Crono 3, 23/96, 2/12; Frog 5, 128/128, 17/17; Lucca 3, 30/88, 14/16 | Same | Yes |
| All nine visible stats, EXP/next EXP | Original DS adapter values | Same for all three active characters | Yes; individual values in JSON |
| Four equipment slots | Original DS equipment IDs | Wood Sword/Hide Cap/Hide Tunic/Bandana; BronzeEdge/BronzeHelm/BronzeMail/PowerGlove; Air Gun/Hide Cap/Karate Gi/SightScope | Yes |
| Bag and keys | Tonic, Heal, PowerGlove, Pendant, each ×1 | Same; early bag order differs | Yes, contents |
| Learned singles | Cyclone, Slurp, no Lucca tech | Same; costs shown 2/1 MP | Learned masks match; source costs not independently audited |
| Gold; time | 1035G; 3476 seconds | 1035G; 00:58 after boot/menu time | Gold yes; sub-minute time unverified |
| Options | Native DS battle/message speed 5 | SNES battle/message speed 1 | No; ownership not established here |

Primary play: 10G inn, market Iron Blade and 67 Tonics (quantity-input mistake,
not a converter fault), equipped Iron Blade, Cathedral organ (`FF:00→10`), HQ,
Diablos/Mad Bat victory with Cyclone (`12→10 MP`) and attacks, east skull
(`FF:10→12`), optional battle escapes, HQ save. Secondary: same inn and organ,
two attack victories, east skull, optional escapes, HQ save. No story counter
change occurred. Native owner DS control opened the organ passage and entered
the dungeon normally; this was not an identical-input battle replay.

Fresh reloads and original-sidecar return conversions are recorded per checkpoint
in JSON. Returns exit 0 with no losses. The HQ field reload's tertiary location
changes from the previous entrance tuple to the save-point tuple; other mapped
regions match. Native same-counter event/player residuals are retained explicitly;
several remain **UNEXPLAINED**, so this is not a T1 pass or an M43 completion.
Navigation repeatedly selected blocked stair approaches. Direct input through the
inner stair lane eventually returned both parties to the save point. One own CLI
path search was interrupted; no emulator memory/save patches or states were used.

Not verified: Yakra, Queen rescue, Marle recovery, 1000 A.D. return, trial/prison
`2D`, three story-change checkpoints, inaccessible characters/reserves, full
options and dual/triple lists, source MP costs, native matched-action battles,
returned DS output boots, or full residual classification. No converter defect
was established. T0 passed (exit 0; 100% coverage with and without private data).
No conversion code or tests changed. Resume commands are in private `stop-note.md`.
