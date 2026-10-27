# Steam item, tech and character tables

October 27, 2026. **Research only; no converter ownership or admission changes.**
[Machine-readable findings](../../data/steam_tables.json) contain the full ID map,
semantic stats, effect references, source hashes, offsets, reproduction commands,
confidence and six proposed native controls. Private extraction tools and inputs:
`local-data/runtime-probe/pending-20261025/swarm-tables/` in the main checkout.

**Equipment coherence:** Steam code `4B8F50/4B93F0/4B9570` establishes the same
normal-domain menu formulas as DS. Copy base stats; apply weapon, armor, helmet
and accessory bonuses in that order, capping each affected stat at 99 (speed 16).
Third Eye then doubles evasion, capped at 99. Defense is stamina plus armor and
helmet defense, capped at 255. Attack, also capped at 255, is
`(5*weapon + 12*power)//9` for Crono/Robo/Frog/Magus,
`2*(weapon + accuracy)//3` for Marle/Lucca, and
`(AylaLevelTerm[level] + 16*power)//9` for Ayla.
Earrings add `baseHP//4` or `baseHP//2`; committed max HP clamps to 1–999,
current HP to 0–max. Independent extraction/formula code reproduces **469/469
characters, all ten derived fields**, across 44 archives and 23 M39A/B checkpoints.
This supports reusing DS derivation when a planner changes gear, while retaining
the [M38B stale-source refusal](../implementation/steam-m38b-validation.md).
Steam uses signed dwords; arbitrary malformed inputs need not match DS byte
wrapping. Base/growth inputs must remain separate from effective values.

**Complete indexed correspondence:** 29 equipment/item/tech table comparisons
establish Steam ID = DS ID for all **347 item rows** (268 named non-dummy,
including named placeholders), with category capacities 111/50/39/59/43/45.
Equipment stats/effects, consumable effects, boost tables and sort lists match
byte-for-byte. Menu properties match after removing DS alignment bytes; prices,
equip masks, bonus indices and elemental parameters retain their indices.
All 347 English item names and 117 tech-name entries match after accounting for
the DS item icon and magic star. JSON records every dummy/empty row and sort
membership. No Steam-only or DS-only row occurs in these tables. **Presence does
not prove obtainability or usable content:** Steam retains Arena-related items.
The integration change is a reviewed identity whitelist, not admission of all
rows. Existing SNES crosswalks and extension sidecars still apply. Special battle
effect references match, but their handlers were not exhaustively traced; even
Wrath Band's localized 80% label differs from its descriptor parameter 90.
Neither value alone establishes the actual counter rate.

**Techs and growth:** all **124 tech descriptors**, 116 named techniques, core
properties, MP costs and effect streams match DS. Combo indices match after
removing one DS padding byte; all 225 requirement bytes match. Steam's widened
EXP (`799250`), TP (`7982D0`), stat-growth (`7993E0`), HP-growth (`799170`) and
MP-growth (`799090`) integers equal DS and SNES entry-for-entry. Code
`4B8EB0/4B9240/4B9640` and `4943D0..494763` confirms countdown subtraction,
level growth, single-tech indices, MSB-first learning and the magic-access gate.
Carry totals, remaining countdowns, masks and access together. Table equality
supports identity; it does not establish all special-effect or gemstone consumers.

**Initialization:** the seven starting HP/MP, stats, growth baselines, levels,
EXP/TP and loadouts match DS's `PS_BIN/PlayerCharaData.bin` and SNES `CC0000`
after gear-ID translation, except the previously established
[Magus countdown](../implementation/steam-unknowns-validation.md): Steam 7,940,
DS/SNES 9,200 at level 37 and total EXP 97,780. The EXP curve is identical.
The bounded active/reserve insertion helpers `583260/583360/5834E0` manipulate
roster/joined state without calling character initialization or progression.
Preserve the source countdown and unrecruited player state; do not synthesize
records from the destination defaults when moving joined bits.

**Unverified:** no new native play or converted-output load/save/fresh-reload,
all acquisition/recruitment scripts, special battle handlers and gemstone mask
recomputation. JSON controls cover gear/effective stats, extension effects,
level/TP boundaries, Magus recruitment, gemstones and malformed cap cases.
No Steam/game/emulator/SSH session ran. No `src/`, `tests/`, handoff, milestone,
CLI/browser or sidecar implementation changed. T0 exits 0: ruff, basedpyright, xenon; private pytest **4,352 passed,
5 skipped**, absent-private **3,045 passed, 1,312 skipped**, both **100%
line/branch coverage**. These checks do not establish the outstanding native behaviors.
