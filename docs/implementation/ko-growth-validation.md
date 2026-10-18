# Knocked-out member and level 7 — September 30, 2026

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

This bounded CT-023 block passed. Marle was knocked out (KO) at the end of an
ordinary battle and the game saved normally afterwards. The party then rested
at an inn, and Crono, Lucca and Marle each grew from level 6 to 7. This was
played on native controls on both platforms, on both direct conversions of the
KO-state save and on both actual game-written returns. Every played checkpoint
matches the values declared before play. Each also equals its originating
checkpoint in all decoded Crono/Marle/Lucca fields, gold, techniques and
ordinary bag, except current HP/MP. Current HP/MP were checked only where
declared. No converter code or write ownership changed. The
[route record](../../data/ko_growth_runtime_validation.json) lists every
checkpoint, hash and failed attempt. All runtime work used the
[runtime harness](runtime-harness.md) from a shell, including `rt route` and
`rt nav` for the forest and inn walks, without computer use.

## Declared before play

The [static contract](../../data/ko_growth_static_evidence.json) was written
before any input in this block. It draws on the SNES ROM and disassembly and on
the decoded DS overlay 3. It starts from the
[Marle block's](marle-growth-validation.md) native post saves.

- **No EXP or TP for a KO'd member.** On SNES, a party slot whose HP reaches 0
  is marked FF in the current-battle identity list (C1B2BE). EXP distribution
  (C1F93E) and TP awards (C1F205) skip that slot. On DS, the zero-HP path marks
  the identity FFFF, and both the EXP routine 0213044C and the TP loop 0212F214
  skip it. The victim's EXP, level, countdown, TP and technique state therefore
  stay unchanged. Gold is still awarded once per battle.
- **The save holds 1 HP, not 0 (SNES).** At battle exit, CFFCD4 raises every
  character HP of 0 to 1 before returning to the field. The in-battle KO flag is
  cleared before the records are copied back. No DS counterpart was found, so
  the DS value was declared unknown.
- **Restoration.** An inn rest at the 600 A.D. Truce Inn leaves every member at
  max HP and MP. The price was not predicted and was recorded on first use.
- **Level 7.** Crono has 148 HP and 20 MP, stats 13/17/12/9/10/7/11, defense 25
  and attack 21. Lucca has 140 HP and 24 MP, stats 3/10/6/10/8/14/17 and defense
  23. Marle has 131 HP and 24 MP, stats 3/10/8/9/8/13/18 and defense 18. Stats
  are listed in the order power, stamina, speed, hit, evade, magic and magic
  defense. On reaching level 7, the countdown reloads to 300 minus the overflow.

The battle rules came from the Marle block: the countdown decides the level,
and a learning battle deducts TP twice. The KO rule was added to them. A small
simulator (`predict.py`, hash in the contract) applies these rules to the
declared starting state. Its only observed input is which member was KO'd in
which battle.

**Amendment before the KO saves.** The Roly Riders hit only Marle. On SNES she
was KO'd in battle 6, after Crono had reached level 7 in battle 4 and Lucca in
battle 5. The declared continuation, "until Crono and Lucca are level 7", would
then have left the conversions no threshold to play. It was amended to "until
all three are level 7". This was done before any `ko` save, conversion or
continuation battle. Marle's level-7 values had been declared from the start.

## Routes

| Route | Start | Checkpoints (normal save + fresh reload after each) |
|---|---|---|
| Native SNES / native DS | Marle-block post saves at world (35,30) | Pre; KO (after the first battle ending with a KO); revived (inn); growth (all three level 7); post (one more battle) |
| Direct SNES → DS / DS → SNES | Native KO save converted into the Marle-block templates | Immediate; revived; growth |
| Actual return to SNES / to DS | Each direct route's game-written growth save converted back | Immediate; post |

Before the SNES pre checkpoint, Marle's field Aura healed Crono and Lucca. No
other healing was used before the inn. Each battle was the Marle block's
north-forest Roly Rider encounter, run as scripted A-attack pulses in Wait mode.
Every battle awarded 120 G, and 15 EXP and 6 TP to each member still standing.
The inn trip crossed Guardia Forest four times on each of the four routes that
visited the inn. No encounter was triggered, so the declared flee was never
used.

| Origin schedule | KO battle | Threshold battles after the inn | Level 7 |
|---|---|---|---|
| SNES | 6 (Marle) | 8 | Crono at battle 4, Lucca at 5, Marle at the eighth threshold battle |
| DS | 8 (Marle) | 7 | Crono at battle 6, Lucca at 7, Marle at the seventh threshold battle |

## Results

- **Predictions.** All 20 pre, KO, revived, growth and post checkpoints match
  the contract ([check](../../data/ko_growth_runtime_validation.json)). The
  checked values are level, EXP, both countdowns, TP, technique counts and gold,
  plus the level-7 values. The checks also cover Marle's 1 HP after the KO and
  full HP/MP after the inn.
- **KO.** In each KO battle Marle gained nothing, while Crono and Lucca gained
  15 EXP and 6 TP. Both KO saves hold Marle at 1 of 120 HP, with MP unchanged. On
  SNES, her record's +02 and +18..+26 bytes equal the pre-KO save, so no KO flag
  was saved. The DS value, declared unknown, was also 1. Both converted KO saves
  loaded with Marle standing at 1 HP.
- **Inn.** The inn cost 10 G on both platforms. Every revived save holds all
  three members at max HP and MP.
- **Route comparisons.** Each direct route's immediate, revived and growth saves
  equal the source platform's native KO, revived and growth saves. Each return's
  post save equals its origin's native post save, and each immediate save equals
  its source. The two native histories are independent and differ in EXP, TP,
  gold and bag.
- **Conversions.** All four pass the offline checker
  ([cases](../../data/ko_growth_transport_cases.json)). Each case pins the
  output SHA-256 of the file that was played, and the checker reproduced all
  four byte for byte. Crono/Marle technique state and the Aura Whirl bit are
  checked as in the Marle block.
- **Reloads.** The [reload manifest](../../data/ko_growth_reload_cases.json) has
  20 normal-save/fresh-reload pairs and 6 initial loads, 26 cases in all. All
  [pass](../../data/ko_growth_reload_validation.json): 260 of 273 regions are
  exact. The 13 DS character regions differ only by the eight reviewed opaque
  triples.

## Failed attempts

- The declared continuation was overtaken by the SNES KO timing and amended
  before play, as described above. The contract's scenario table covered KO
  battles 1–4. The actual KO battles, 6 and 8, were checked with the same rules.
- Native SNES, after the Aura heals: X was pressed while the menu was still
  closing and was ignored. The chained left press moved the party to world
  (34,30). `rt nav` walked it back before any save.
- Native SNES, first revived save: the "600 A.D." banner swallowed X on arrival,
  and the left press moved the party to (49,38). `rt freeze` refused because the
  save count had not advanced. After waiting and walking back to (50,38), the
  save succeeded.
- Native DS: `rt route` from the inn's upper floor (0x75) planned against map
  0x74 and failed. `rt nav` to the stairs exit worked, and `rt route` then left
  the inn.

## Limits

- One KO of one member, with no in-battle revival. Revive items, KOs at game
  over, escapes and scripted battles were not played.
- Neither platform's save ever held 0 HP after an ordinary battle, so an HP-0
  field state, and SNES handling of a converted 0, were not exercised.
- One threshold per member (level 6 to 7) in one encounter. Current HP/MP after
  battles are route-specific and are compared only where declared.
- Session records name four harness commits, made by other agents during the
  run, with identical `src/`. One session records a dirty tree from other
  agents' non-source files.
- Player-state profiles preserve destination progression, location, keys and
  events. No new ownership follows from this block.
- Raw saves, captures, screenshots and helpers remain ignored under `local-data/`.
