# Slash use after learning — September 30, 2026

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

This bounded CT-023 block passed. Crono's second technique, Slash (DS "Wind
Slash"), was used in an ordinary battle. This was played on native controls on
both platforms, on both direct conversions of the learned-but-unused save and on
both actual game-written returns. Every use cost exactly 2 MP. The damage value
fell inside the range declared before play. Every played checkpoint equals its
originating checkpoint in all decoded Crono/Marle/Lucca fields except current
HP. It also equals them in gold, techniques and the ordinary bag. Every
checkpoint matches the values declared before play. No converter code or write
ownership changed. The [route record](../../data/tech_use_runtime_validation.json)
lists every checkpoint, hash, use and failed attempt. All runtime work used the
[runtime harness](runtime-harness.md) from a shell, without computer use.

## Declared before play

The [static contract](../../data/tech_use_static_evidence.json) was written from
the SNES ROM and hashed before the first session was created. The descriptor,
property, targeting and MP tables, and the Roly Rider record, are byte-identical
in the decoded DS `arm9`.

**Choice.** Both native saves had already crossed Crono's Slash threshold (TP
table `CC26FA`: 5, then 90; the third technique, Lightning, is magic-gated). So
had every converted route of the [Marle block](marle-growth-validation.md). No
learned second technique had been used in battle. Slash is the only second
technique that deals damage. Hypno Wave and Provoke only change status and were
not used. SNES Marle was 2 TP short of Provoke. The first battle of the
SNES-origin schedule was declared to teach it to her, with no new dual.

**Use.** Slash is tech `02` and costs 2 MP (`CC253B`). Its targeting mode is
`0B`: the chosen enemy is always hit. Other enemies may be hit depending on
position, which was not predicted. Its property record selects the magic
formula, magic defense and flags `70`. So it skips the evade roll and cannot
miss. The SNES path gives:

- magnitude = floor(10 × (12 × level + 12 × magic) / 15) = 104 at level 6,
  magic 7;
- defense = Roly Rider magic defense 50 × 5 / 2 = 125;
- damage = floor(104 × 131 / 256) + spread 0–2 = **53–55**, with lightning
  element ×1.

A Roly Rider has 30 HP, so each hit takes it to 0. Its HP decrease equals its
remaining HP. The DS damage code was not traced. Its range is inferred from the
identical tables.

**MP restore.** SNES Crono had 0 MP and DS Crono 2. Each native party rested once
at the 600 A.D. inn before its learned checkpoint. The price was recorded, not
predicted: 10 G on both platforms.

| Origin schedule | Learned (after inn) | Battle 1 (used) | Battle 2 (again) |
|---|---|---|---|
| SNES | Crono EXP 570, TP 107, MP 18/18; Marle 1 technique, countdown 2 | Crono EXP 585, TP 113, MP 16; Marle learns Provoke (countdown 0); +120 G | Crono EXP 600, TP 119, MP 14; +240 G |
| DS | Crono EXP 544, TP 120, MP 18/18; Marle 2 techniques | Crono EXP 559, TP 126, MP 16; +120 G | Crono EXP 574, TP 132, MP 14; +240 G |

Each battle gives 15 EXP and 6 TP to every member. No level or countdown other
than Marle's changes.

## Routes

| Route | Start | Checkpoints (normal save + fresh reload after each) |
|---|---|---|
| Native SNES / native DS | Power Glove block back saves; inn; forest to world (35,30) | Learned; used (battle 1); again (battle 2) |
| Direct SNES → DS / DS → SNES | Native learned save converted into the other platform's learned template | Immediate; used (battle 1) |
| Actual return to SNES / to DS | Each direct route's game-written used save converted back | Immediate; again (battle 2) |

The SNES writer needs all three template slots to be valid. The SNES template
was built from the native SNES learned save in an isolated session. That session
made ordinary saves to slots 2, 3 and 1. The DS template is the native DS
learned save.

Battles were scripted. On Crono's first menu, the script chose Tech, then Slash
(the second list row), then the first living enemy, and confirmed. Every other
menu attacked. SNES menus were found from the pointing hand in screenshots, and
DS menus from battle RAM. After the confirm, the script traced battle HP/MP
every 2 frames and took screenshots every 8 frames.

## Results

- **Predictions.** All 14 checkpoints and all 8 uses match every declared value
  (`prediction-check.json` in the block directory). The checked values are
  levels, EXP, countdowns, TP, technique counts and masks, current and maximum
  MP, and gold deltas. Marle learned Provoke on the SNES-origin routes exactly
  as declared.
- **MP.** Every use cost Crono 2 MP: 18 → 16 on first uses and 16 → 14 on
  second uses. The lower value is in each unhealed normal save and fresh
  reload. Marle and Lucca kept 22 MP.
- **Damage.** On all four SNES uses, battle RAM `7EAD89` held 55 at the hit, and
  "55" was shown. All four DS uses showed 53. Both values lie inside 53–55.
  Each platform repeated its own value on every route. The target (slot 3) went
  from 30 HP to 0 and left the battle. No other Roly Rider was hit.
- **Menus and display.** The SNES Tech list shows "Slash" with its 2 MP cost,
  and execution shows the window "Slash attack". The DS list shows "Wind Slash"
  with cost 2 and the help "Slash enemies with wind …". Both converted games
  list it. No DS name banner was captured during the animation.
- **Route comparisons.** Each direct route's immediate and used saves equal the
  source platform's native learned and used saves. Each return's again save
  equals its original platform's native again save. Each immediate save equals
  its source. Current HP is excluded: enemy hits differed by platform (Marle
  took 13 per hit on SNES, 12 on DS).
- **Conversions.** All four pass the offline checker
  ([cases](../../data/tech_use_transport_cases.json)). The checker's outputs
  are byte-identical to the files that were played.
- **Reloads.** The [reload manifest](../../data/tech_use_reload_cases.json) has
  15 normal-save/fresh-reload pairs and 6 initial loads, 21 cases in all. All
  [pass](../../data/tech_use_reload_validation.json): 210 of 220 regions are
  exact. The 10 DS character regions differ only by the eight reviewed opaque
  triples.

## Failed attempts

- `rt route 0x1f1 --tile 35 30` from the SNES inn reported "unreachable". That
  world tile is reached only through Guardia Forest. `rt route 0x77`, then
  `rt nav 18 1`, worked.
- The SNES discovery probe opened the Item list, because the command cursor
  wraps. It was cancelled with B, and no item was used.
- In SNES session `snes-n3`, the Tech list remembered Slash. The script's extra
  "down", A and ten "right" presses left the hand on Fire Whirl with no target.
  Nothing executed, and MP was unchanged. The session was abandoned and the used
  save was reloaded as `snes-n3b`. The script now checks the list hand row and
  the selected tech byte `7E9EE3`.
- In `snes-n3b`, the first run stopped with the Tech list open, because the
  hand detector did not see the list hand. After the fix, the same battle was
  continued.
- The first DS probe read the menu byte before battle RAM was initialised. Its
  inputs landed during the battle intro, with no menu open and HP/MP unchanged.
- In the DS inn's upper room, `rt nav` read map `0x74` while `rt where` read
  `0x75`. Fixed d-pad steps reached the stairs.

## Limits

- One technique against one formation at one level. Each hit overkills a 30-HP
  target, so the damage number is measured separately from the HP change.
- The SNES damage path was followed in an annotated disassembly and in the ROM
  tables. The DS damage code was not traced.
- Slash line geometry is not modelled. Hypno Wave, Provoke use, magic and later
  techniques remain open.
- Current party HP after battle is random and is not compared.
- Player-state profiles preserve destination progression, location, keys and
  events. No new ownership follows from this block.
- Raw saves, captures, screenshots and tools remain ignored under `local-data/`.
