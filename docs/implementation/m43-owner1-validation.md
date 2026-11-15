Incomplete — M43 OWNER-1 continuation (November 15, 2026)

Played the owner's D4 SNES→DS primary lineage with JIT off; **D5 revival and the side quest remain open**. Initial conversion: `8e33727`; harness/return: `db671e8`. Evidence and the field-by-field menu table: [m43_owner1_play.json](../../data/m43_owner1_play.json). Private sessions and screenshots: `local-data/runtime-probe/audit-20261115/play-owner1/` in the main checkout. Predecessor evidence was merged from `a21e509`.

| Menu fields | Source → shown | Result |
|---|---|---|
| Active party | Marle / Frog / Ayla → same | Match |
| Five selectable characters | All displayed levels, HP/MP, EXP/next EXP, nine current stats and four equipment slots | Match; screenshots 0012–0017 |
| Bag and keys | All 42 source entries, including nine key entries → mapped DS labels and identical counts | Match; screenshots 0001–0011 |
| Gold / time | 79,996 → 79,996; 18:08:49 → 18:09 after elapsed frames | Gold exact; time consistent at minute precision |
| Battle mode | Active → Active | Match; native source inspected |
| Battle/message speed; menu cursor | 1/1, saved cursor → 5/5, cursor off | Mismatch; config transport not qualified |
| Techs / remaining options / reserves | Partial tech screens; five selectable characters; Crono/Magus unavailable | Incomplete; no exhaustive claim |

Primary play: left Black Omen save room `1C2`, won the lift encounter using **Cat Attack** (3 MP) and **Ice Water** (2 MP per participant), traversed the lifts/teleports, then lost an automated attack-only encounter in `13F`. A fresh retry reproduced the lift win, escaped later encounters, reached the two Nus (`13B`), bought one Mid-Potion (32→33, −100 gold), sold one Potion (10→9, +5 gold), and used Nu Escape to reach `1C1`. Boarded the Epoch, warped 12,000 B.C.→1000 A.D., flew to Truce `(53,34)`, landed and saved. Counter stayed **D4**. Gold ended at **81,501**; Marle reached level 45. Secondary lineage entered the lift battle but wiped; it has no new checkpoint or completed story step.

Checkpoint `primary-retry/frozen/omen-exit-d4.sav` SHA-256 `758e97caaf3050c12de254ac47110447b91d1e0c2c0e04e0b3eb743f3ebfdeac` fresh-loaded in `primary-reload`: every region exact except the eight documented character load-zero bytes; field screenshot inspected. Sidecar-assisted return onto the original SNES file exited **0**, **zero losses**, other slots unchanged. Return SHA-256 `1fbfa341148ea2c27190a5143b016dc4447e4acaae8c0d3f9417872f3a6c9e87`; 78 bytes differ from the predecessor's return. Player differences reflect observed combat, level gain, shopping, travel and time; matched native continuation was not replayed.

Findings: three event changes versus native `owner_snes_s1` remain **UNEXPLAINED**: `073:10→11`, `1A7:00→04`, `1CF:80→00`. No converter defect established. Also, `scripts/play.py fight` returns `over` after a party wipe: primary screenshots `0061` (KO) and `0062` (title), plus the secondary KO, demonstrate that battle-flag clearance is not proof of victory. Config differences above are observed mismatches, not established defects. No converter code changed.

Not verified: revival, side-quest reward, triple tech, inn, Gaspar/Spekkio, exhaustive tech costs/options/reserves, secondary audit/shop/story/checkpoint, three primary checkpoints, native matched-action controls, returned-SNES boot, or classification of those event residuals. All owned processes stopped and ports released. Resume commands and the surviving checkpoint are in private `stop-note.md`.

T0 exit **0**: private 4,627 passed / 5 skipped; public 3,318 passed / 1,314 skipped; both 100% coverage. Release check not required for this evidence-only change.
