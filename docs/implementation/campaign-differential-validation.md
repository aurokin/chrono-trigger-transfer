> Historical record: `campaign_experimental` profiles were retired on November 15, 2026; the campaign profiles supersede them.

# Campaign story transport: T1 differential

Updated October 23, 2026. Milestones M2 to M4 in [project-completion.md](../../plans/project-completion.md);
tier T1 in [process.md](../../plans/process.md).

## What was checked

[`data/sample_corpus.json`](../../data/sample_corpus.json) lists 51 paired native
points (`03`–`D6`): 34 world pairs, 15 field pairs and two mixed-kind pairs, plus
70 unpaired SNES saves and 19 public DS slots (70 DS entries in all). All twelve
M15 additions pass T1, including the reload-qualified `D6` pair below.
Each pair comes from two independent playthroughs.

[`test_campaign_differential.py`](../../tests/games/chrono_trigger/test_campaign_differential.py)
runs the `campaign_experimental` profiles through the real conversion pipeline:

- every world pair in both directions, onto the earliest and the latest native
  template of the other platform (136 world conversions);
- the output must carry the source's events (excluded events aside), location
  tuples, roster, joined mask and keys, and pass the world-save test;
- on DS output, derived bytes `0xD5A 0xD5B 0x20AE 0x2138 0x2166` must equal native
  exactly; movie byte `0x20AC` must equal native OR template, and native exactly on
  the first-cycle early template;
- round trips SNES → DS → SNES and DS → SNES → DS restore the story record, the
  ordinary item multiset and every character record;
- the native pairs' own event differences must match the recorded
  [differential](../../data/campaign_differential.json).

The original October 16 run passed all 201 checks. The October 20 run first reproduced
47 failures; after its M15 fixes it passed 430 checks with three existing skips.
With all twelve M15 pairs and the stash/vehicle assertions, T1 has
473 passes and three existing skips, including 70 native movie-rule checks. Sources
past `6C` were refused at first; the gate later moved to `D6` (see [Late game](#late-game-counters-past-6c)).

## Findings

- Native SNES and DS saves at the same point differ only in their own route
  history: chests, fair choices, Arris and Factory console routes, the Proto Dome
  choice and scene latches. From `5A` through `6C` every pair differs at the same
  8 indices, all set early. The Tata, summit, Hero Medal, Bent Hilt and Melchior
  transitions add no platform difference.
- The DS join bytes follow the bit-reversed joined mask. `0xD5A` also holds Lucca's
  bit from the opening; `0xD5B` holds Crono's and Marle's. Movie history follows
  the traced scenes below.
- `0x2138` bits 1 and 2 (600 A.D. and 2300 A.D. reached) and `0x2166` bits 0–2
  step at counters `12` and `33`. `0x2138` bit 0 follows the End of Time arrival
  flag `0x0A8&40`. Later eras: see [Derived DS bytes](#derived-ds-bytes).
- SNES bag order is not preserved; the item multiset is. The existing
  source-inventory profile already sorted the bag this way.

## Public SNES saves

Two public SNES collections from fantasyanime.com were added as unpaired corpus
entries: 76 non-empty slots at 42 story counters from `08` through `D6`, the final
battle. 47 are campaign world saves. They pair with DS saves at the same counters
as those arrive (M2). Every unpaired SNES world save up to `6C` converts to DS and
carries its story record; later ones were refused by the counter gate until it moved to `D6`.

One playthrough keeps the prison countdown `0x197` at `01` on all 22 of its
world-map saves from `33` to `D5`. The campaign world-save rule therefore pins only
the save-point and song latches (`0x1CF`, `0x1ED`) and carries `0x197` like any other
event. The story-crossing profiles (retired on October 17, 2026) kept a stricter rule.

## First load smoke (T2)

One converted output was booted on October 16. The source was the native SNES
Melchior world save (`6C`, Save34) and the template was the native DS pre-fair
save (`03`), so the template is 105 story steps behind. The harness session
`local-data/runtime-probe/t2-smoke-20261016/ds-mel6C` used the qualified melonDS
DS core.

- Boot and load succeeded. Events, all three locations, roster/joined mask,
  inventory, gold, names, techs and locals matched RAM exactly after load.
- The character buffer differed only at eight opaque saved bytes that became
  zero. Native DS reloads show the same eight-byte pattern
  ([native DS Hilt](native-bent-hilt-ds-validation.md#fresh-reload-and-actual-scene)).
- The 1000 A.D. world map rendered with the source party, and a left press moved
  the party from world x 87 to 84.

No in-game save or fresh reload was exercised in that first run.

## Load smoke across the corpus (T2)

[`scripts/campaign_smoke.py`](../../scripts/campaign_smoke.py) then ran every distinct
corpus world-save point (17 counters, `03` to `6C`) in both directions onto the
earliest template. All 34 cases pass
([results](../../data/campaign_smoke_results.json)):

- the loaded RAM matches the converted slot in every region (DS: only the eight
  load-zeroed opaque character bytes differ, as on native saves);
- the party moves on the world map;
- the in-game save writes the slot;
- a fresh-process reload matches the saved slot in every region.

On SNES every region is exact at boot and after reload. Story consumers (that a
boss stays defeated, that a door stays open) are not exercised by T2.

## Late game (counters past `6C`)

M15 now supplies passing first-cycle DS pairs at `6F`, `78`, `7B`, `7E`, `88`, `9F`,
`AB`, `BD`, `CF`, `D3`, `D5` and `D6`. Earlier late-game support rests
on three other sources of evidence:

- **The derived DS bytes from the DS ROM** (see [Derived DS bytes](#derived-ds-bytes)):
  every bit's writer and set condition, checked against all native DS saves.
- **DS-only event bits from both ROMs**
  ([data](../../data/ds_only_event_bits.json)). Only the DS-only dungeon chests
  `0x021..0x02B`, the ending and New Game+ marker `0x1FB`, and `0x1FA&09` are
  DS-exclusive. They stay the template's in both directions. Every other bit seen
  only in DS saves has the same setter in the same SNES script.
- **T2 on 15 late public SNES world saves** (`6F` to `D5`). Each one converts to DS,
  boots, moves and saves in game. The DS save the game writes then converts back to
  SNES and passes the same smoke. All 60 cases pass
  ([results](../../data/campaign_smoke_results.json), `late`).

The DS stops counting saves at 99, and late public DS saves hold exactly 99. SNES
counts above 99 now clamp on the way to DS, as a reported loss captured in the
restoration sidecar. The harness freeze accepts a capped count when the slot was
rewritten.

The counter gate (`SUPPORTED_THROUGH`) is now `D6`, the final battle.

## M15 first-cycle pairs (October 20)

The five targets logged at the start were paired with `snes_save37_prehistory` (`6F`),
`snes_save38_ayla` (`78`), `snes_save39_kino` (`7B`), `srm_prehistoric_s3` (`7E`, slot 3)
and `enhasa_maguscastle_s1` (`88`). Counter, primary map/tile, roster and joined mask
match. DS uses slot 1; `7E` uses the preferred `m15-7E-native-reloaded` save and `88`
uses `m15-88-native`. Intermediate checkpoints were excluded.

All five pairs pass: seven original checks each at `6F`, `78`, `7B` and `88`, and
four at `7E` (32/32). DS → SNES and both parameterized round trips pass. Three fixes
settle the initial failures ([outcomes](../../data/m15_corpus_pairs_validation.json)):

- **Movie log `0x20AC`:** OR in movies 3–7 after counters `3C`, `6F`, `87`, `8A`,
  `93`. The DS setter `0202DBB0` only sets bits. Overlay 0's text/transition tables
  lead to the corresponding Robo, Ayla, Magic Cave, Magus and Dactyl scenes
  ([per-bit ROM evidence](../../data/ds_derived_byte_rules.json)). Bits 0–2 remain
  template-owned; `0x20AE` has no new derivation. T1 asserts exact native OR template
  for `0x20AC` alone: a watched-movie log retains later movies already seen on the
  template, including earlier cycles. The early template contributes no later movies,
  so its outputs also equal native exactly. Every other byte retains full equality.
- **End of Time (October 20 scope, extended below):** classify `0x204A`, `0x2050`
  and `0x2052..55` as route residue. Native `7E` retains Mystic Mountains `(49,88)` and modes `3/2`;
  the converter keeps its played rule `(54,24)`, `2/0`. Fresh load copies the saved
  world block, then `020FE728` overwrites the entrance and `02100494` clears the
  modes before dispatch. Atel_0283 has no reader of those bytes; pillars and bucket
  issue explicit map/tile warps ([ROM trace](../../data/ds_end_of_time_route_residue.json)).
  That change kept primary/source tuples, latch `0x2129`, and all other maps exact.
  M12 #7 and #14 already played converted End of Time saves successfully
  ([results](../../data/playthrough_results.json)); no new T2/T3 was run here.
- **Key-list hole at `88`:** keep the template's whole key-list bytes when its
  ordered `(ID,count)` entries, ignoring empty entries, already equal the planned
  list (including DS-only keys). Otherwise rewrite as before. This preserves the
  native empty entry and opaque flags without a sidecar. Focused synthetic tests
  check preservation and rewrites for different order, count or key.

The first three pairs retain the same eight classified `6C` event differences. The
public SNES pairs differ at 50 (`7E`) and 67 (`88`) event indices; their complete
bit-by-bit route classification remains unverified. Late pairs after `88`, new
runtime checks and release-manifest regeneration were outside this change.

### Three more M15 pairs (October 21)

`enhasa_magickingdom_s1` (`9F`, world `1F4` at 79,72),
`enhasa_breaktheseal_s1` (`AB`, world `1F3` at 107,80) and
`srm_ocean_palace_s1` (`BD`, field `194` at 10,23) match their frozen native DS
counter, primary map and tile. The DS `BD` entry is the second, reload-qualified
save. Independent party orders, keys and event histories differ; the complete
event offsets and hashes are in [the record](../../data/m15_corpus_pairs_validation.json).

T1 passes 8/8 checks at `9F` and `AB` and 5/5 at `BD`, including native movie
checks. Initially both `BD` SNES → DS conversions failed exact comparison at
`0x204A/0x2050` and `0x2052..0x2055`: native DS holds modes `2/0` and entrance
`(8,11)`, while the converter writes `3/2` and retains each template's entrance
because map `194` has no derived world entrance.

The [October 21 ROM extension](../../data/ds_field_route_residue.json) establishes
that these six bytes are route residue on **every save-point field map**:
ARM9 `0202EC34` copies the saved world block through `0210173C`, then `0202EC38`
calls `0210F530`. The complete initializer has no conditional branch and always
calls `020FDC98` at `0210F608`. Its straight-line entry calls `020FE728` at
`020FDCCA` to replace active entrance coordinates from the primary tile, and
`02100494` at `020FDCD2` to zero active modes. Neither call has a map- or
saved-mode-dependent bypass; the intervening helper's coordinate-sign branches
rejoin before return. Mode dispatch at `020FDD1E` follows both overwrites. This
covers Ocean Palace `194` as well as End of Time `1D0` in the identified US ROM.

The October 21 rule excluded those six bytes on all save-point field pairs and
retained the `0x2129` assertion and prison outlier. The October 23 extension below
replaces that outlier with a bit-7-only mask; every source location tuple, event,
derived byte and other comparison remains checked. The converter is
unchanged. Converted Ocean Palace saves already loaded, saved, reloaded and
played in M12 #12/#13; no new T2/T3 was run on these three DS sources. This
classification concerns fresh field loads, not arbitrary live transitions or
unexamined ROM versions, and does not require later saves to serialize identical
route bytes.

The rebuilt release manifest remains byte-identical with 90 campaign cases. The
release check reports 1,032 passes, zero failures and eight unavailable cases;
`passed` is true and `complete` is false because those payloads are absent.

### CF, D3 and D5 (October 21)

Reload-qualified DS targets pair with `srm_crono_gone_s1` (`CF`, field `173` at
21,10), `enhasa_thetimeegg_s1` (`D3`, world `1F6` at 145,51) and
`srm_side_quests1_s2` (`D5`, field `1D0` at 24,22). Each SNES entry moved from
unpaired. CF uses `m15-cf-blackbird-cell-reloaded`, D3 uses
`m15-d3-time-egg-pre-award`, and D5 uses `m15-d5-end-of-time-resaved`.
Their fresh-load reports qualify only the eight known character-byte clears;
all other compared regions match. Intermediate checkpoints and D6 were excluded.

T1 passes **7/7 at CF, 10/10 at D3, 7/7 at D5**, including movie and both native
stash round trips. No converter fix or comparison change was needed. The
91/117/97 native event differences include independent route history and the
known Blackbird encoding. Gear, party order, keys, facing and some Epoch parking
positions differ; complete bit-by-bit route classification is still unverified.
[The record](../../data/m15_corpus_pairs_validation.json) retains the values,
hashes and reload-report provenance.

The live CF stash and retained D3/D5 stash translate between events `0BB..0C6`
and DS weapon/accessory storage `216D..2178`; both native stashes round-trip
exactly. Paired conversions now assert source vehicle fields too: both natives
hold Epoch flags `80` at CF and `A0` (wings) at D3/D5. Crono is absent from both
CF/D3 rosters and active in both D5 rosters; conversion carries each source's
roster, joined mask and events. No death/revival inference was added.

The release manifest has 96 cases; the previous 90 outputs are unchanged.
Release check: 1,038 pass, zero fail, eight pre-existing unavailable cases
(`passed=true`, `complete=false`). No new converted-output T2/T3 or gear-recovery
play was run. Full story/bag/character round trips remain world-pair checks;
CF/D5 have the explicit stash round trips. D6 remains outside this batch.

### D6 and M15 completion (October 23)

The twelfth native first-cycle DS target pairs `srm_lavos_s1` with
`s68/frozen/m15-d6-lavos-savepoint-resaved.sav`: `D6`, map `1DA`, tile `(11,60)`.
Its fresh reload qualifies with only the eight known character-byte clears.
The native route required the Black Omen final Queen's post-victory awakening
(the ROM's `D6` setter), then all nine imitation modes and the real Lavos outer
shell to reach the save point. Later DS sessions (`s11`–`s69`), including D6, ran
with melonDS's JIT off.

The pair has 143 native event differences: chest pickups, optional quests,
Black Omen route history, prior scene state and the known Blackbird stash encoding
and gear differences. Both have scene `0CE=6`, secondary `1D3(8,13)` and shell-clear
`0AA&40`; `1A8` is `E9/E3` and `0DD` is `04/00`. These are independent native
histories, carried from each source. The [pair record](../../data/m15_corpus_pairs_validation.json)
keeps the values and route classifications; individual attribution of every public
SNES event bit remains unverified.

The sole extra T1 residual was DS `2129` bit 7 (`80` converted, `00` native).
The [ROM extension](../../data/ds_field_route_residue.json) follows generic setup
`0202EC34 → 0210173C`, `0202EC38 → 0210F530 → 020FDC98`, then the field phase
`0202EFDC → overlay0 020FE12C → 020FE286 → overlay4 021216E0 → 0212183C`.
The unconditional clear at `02121BD4` (`bic #80`), stored at `02121BE0`, precedes
initial script dispatch at `02121CCC` and the field update loop. The prefix's
map/object loops do not depend on the saved bit. The fixed bit-7 consumers are
`0210C5D8/DC` and `021248AA/AE`: an input-wait handshake using companion bit 6.
Indexed script readers also run after initialization. Other scanned loads test
other bits or index other bytes; the record classifies each candidate.

The initializer clears mask `C4`, preserving bit 0. T1 now masks only bit 7 for
save-point field pairs and checks all other bits exactly, with a separate check
that bit 0 follows source `1CF&10` (New Game+). The prison whole-byte exception is
removed. The converter is unchanged. This is static evidence on the identified
US ROM for fresh field loads; no new emulator watchpoint or converted T2/T3 run.

D6 passes 7/7 checks, including both native stash round trips. All T1: **473 pass,
three existing skips**. The manifest now has 98 campaign cases; the previous 96
outputs are unchanged. Release check: **1,040 pass, zero fail, eight unavailable**
(`passed=true`, `complete=false`; existing missing private payloads).

## Derived DS bytes

The DS keeps six bytes the SNES save has no equivalent for, and the campaign must produce
them on DS output: the name-entry mask `0xD5A`/`0xD5B`, the Extras character unlocks
`0x20AE`, the movie bitmap `0x20AC`, the era mask `0x2138` and the menu reveal byte `0x2166`.
They were first derived with per-bit counter bands fitted to native saves. A static analysis
of the DS ROM then found every writer of every bit
([rules](../../data/ds_derived_byte_rules.json)), and the planner now uses the exact
conditions:

| Byte | Rule (counter = event `0x000`; J = joined mask in character-ID order) |
|---|---|
| `0xD5A` | `05`, plus Marle's bit from `08`, Robo, Frog and Magus with their joins, Ayla's from `6F` (named in the meeting) or her join, the Epoch's with `0x0EE&80` |
| `0xD5B` | `01`, plus `02` from `08` |
| `0x20AE` | J bits 0–6 (the join path unlocks each member); bit 7 untraced, the template's |
| `0x20AC` | Template OR movies 3–7 after counters `3C`, `6F`, `87`, `8A`, `93`; bits 0–2 stay the template's |
| `0x2138` | End of Time from `48` or `0x0A8&40`; 600 A.D. from `0C`; 2300 A.D. from `33`; prehistory from `6D` (at `6C` on world `1F3`; a `6C` field save keeps the template's); 12,000 B.C. from `9F` |
| `0x2166` | Bits 0, 1, 3 from `0C`, `33`, `A2` or on worlds `1F1`, `1F2`, `1F4` (the minimap loader; `9F` off `1F4` keeps the template's); bit 2 with `0x199&04` or `0x0A8&40`; bit 4 with `0x0AF&20`; bit 5 with `0x1A3&80` |

- **Native check:** the original October 17 rules were checked on 58 native DS saves.
  The movie rule now passes all 70: 51 first-cycle saves equal native from a blank
  template; all 19 New Game+ saves contain the derived bits and remain unchanged
  when used as their own template. The other original-byte checks are unchanged.
- **What the bands got wrong:** Ayla's and Magus's Extras unlocks were never set; the
  prehistory bit stayed clear on saves just after the Ayla meeting; the Epoch-named bit
  was clear on late saves. 472 emulator-session saves agree with the rules except converter
  outputs from before this change, at exactly those bits.
- **One dynamic confirmation:** two converted inputs at `9F` on world `1F4` held `0x2166 = 07`;
  the DS game's own re-save read `0F`, as the minimap-loader rule predicts.
- **T2:** late SNES world saves at `6F`, `7B`, `AB` and `D5` convert to DS under these rules,
  load, move, save in game and reload, and the DS game's own save returns to SNES and does
  the same: 8 of 8 pass. The DS game kept all six derived bytes when it saved
  ([results](../../data/campaign_smoke_results.json), `exact_ds_bytes`).
- **Assumed, not tested:** that no save exists at the instant between a counter step and the
  scene that sets the bit (each pair is in one script); the SNES side of the shared events
  used (`0x199`, `0x0A8`, `0x0AF`, `0x1A3`, `0x0EE`) has the same setters.

## Save-point field saves (M6)

The campaign now also carries field saves made on a save point (latch `0x1CF&80`).
On DS output it writes the field mode bytes (`3/2/80`, End of Time `2/0/80`) and the
world copies of the area's entrance. Outside the End of Time, known copies are the
tile north of the arrival of the area's exit chain to the world map; script-only
areas can retain route residue.
[`scripts/derive_world_entrances.py`](../../scripts/derive_world_entrances.py) derives
that from the ROM for 268 field maps
(`src/saveconv/data/ds_world_entrances.json`). The End of Time and the Factory use
native recorded values. Script-only areas keep the template's copies, with a warning.

- **T1:** all 15 native field pairs pass in both directions. The six mode/entrance
  route bytes and only `0x2129` bit 7 are excluded by the ROM load paths above;
  bits 0–6 remain exact, including the source New Game+ bit.
- **T2, paired:** 11 of 12 cases pass. Arris Dome DS → SNES loads off the save-point
  tile because the native DS source was itself recorded one tile off it; it loads the
  same way on DS. Both ROMs test the same save-point tile at all 35 shared save points
  ([table](../../data/save_points.json)).
- **T2, late public:** 42 of 47 cases pass at 13 counters from `7E` to `D6`,
  including script-only areas whose copies stay the template's. Of the five that
  don't pass:
  - Ocean Palace: the map's load script makes a change that a native SNES load
    makes identically.
  - Tyranno Lair (`98`): the DS script hides that save point on every load until
    its floor switch is pressed again; SNES keeps it. Native DS behaviour.
  - Three were refused at first. Two were taken during the Blackbird confiscation
    and now pass (see below). One public save has Ayla with eight techs counted but an
    empty tech mask, which is invalid source data.

**T3 question: does the DS use the world copies when the party leaves a field area?**
No, at least for a direct exit. A SNES save at `D2` on map `1A9` was converted to DS
twice: once with the derived entrance (141,50), and once with the copies patched to
(10,10). In both sessions the walk out through the area's exit landed on world `1F6`
at (141,51), the exit table's arrival. So copies kept from the template in
script-only areas do not misplace the party on exit.

A field load copies the primary tuple into the tertiary one and recomputes the
save-point latch; on DS it also rewrites scene locals. A native DS reload shows the
same, so T2 accepts those rewrites for field saves.

## The Blackbird confiscation (M9)

Dalton's confiscation (script `0x10D`, location `0x173`, both ROMs) unequips the party
and stashes its gear in events `0x0BB..0x0C6`; `0x0BA` bit 0 marks the live window
and bit 7 the restore. The two platforms encode the stash differently:

| Party slot k | SNES | DS |
|---|---|---|
| helmet | event `0x0BB+4k` (byte) | event `0x0BB+4k` (u16) |
| armor | event `0x0BC+4k` | event `0x0BD+4k` (u16) |
| weapon | event `0x0BD+4k` | DS-only slot `0x216D+4k` (u16; opcodes 78/74) |
| accessory | event `0x0BE+4k` | DS-only slot `0x216F+4k` (u16) |

Emptied equipment is the per-category placeholder on SNES (`00/5A/7B/94`) and the
category prefix with index 0 on DS (`0000/1000/2000/3000`; both ROMs' party op `0x0A`).
The crosswalk maps both. Whenever the stash has been written, the campaign translates
it in both directions. The stash bytes stay behind after the restore, so a stashed DS-only
item would otherwise block every later save. On SNES it becomes the empty placeholder,
reported and captured in the sidecar; on the return to DS it goes back into the stash while
the SNES stash still holds that piece empty. No save with a DS-only stashed item exists, so
this is covered by synthetic tests only.

- **T1:** public SNES saves from `CF` on (the stash is live or left behind)
  convert to DS and return byte-exact. Native DS `CF`, `D3` and `D5` stash events
  and weapon/accessory blocks also survive the SNES round trip exactly.
- **T2:** both live-window saves (`CF`) load, save and reload on DS, and the DS game's
  own save returns to SNES and does the same.
- **Not played:** recovering the gear on the converted platform (the consumer of the
  stash).

## DS-only items (M8)

A DS save can hold items the SNES version lacks. The DS item tables list 31 DS-only
equippable items (weapons `0x5A..0x64`, armor `0x1021..0x1027`, helmets `0x2019..0x201C`,
accessories `0x3028..0x3030`); weapons `0x56..0x59` and the IDs past each range are unused.
Going to SNES:

- DS-only bag and key items are left out, each reported as a loss and captured in the
  restoration sidecar. On the way back the return plan puts each one in the first free
  entry of its category, unless the destination already holds it.
- DS-only gear is unequipped to the SNES placeholder. The character's current stats,
  attack, defense and max HP are recomputed for the remaining gear, and current HP is
  lowered to the new max. On the way back the gear is re-equipped if the SNES slot is
  still empty, and the DS stats are recomputed with it.
- A DS destination keeps its own DS-only bag and key items. DS-only gear its characters
  wore moves into its bag when the SNES loadout replaces it (after sidecar restoration,
  so re-equipped gear is not duplicated).

The recompute follows the menu routines of both ROMs (SNES `C2916E`, DS `0x0202B5E8`):
base stats plus every item's stat bonus, with speed capped at 16 and other stats at 99;
attack by character (Ayla's from a level table); defense from stamina plus armor and helmet;
max HP with the earring bonuses. Item contributions are in
`src/saveconv/data/equipment_stats.json`. The formula reproduces the stored derived stats of
every character in all 159 corpus saves on both platforms
([test](../../tests/games/chrono_trigger/test_equipment_stats.py)); a wider static check
matched 1696 SNES records and every native DS record, including 96 wearing DS-only gear.

- **T1:** the public GameFAQs DS save `18486` (three save-point field saves, every
  character in DS-only gear, 35 DS-only bag items) converts to SNES under the default
  campaign profile in all three slots. Converted back onto the original DS save, and onto
  a native DS template at `6C`, every character's gear, stats and HP and the whole bag equal
  the original.
- **T2:** slots 1 and 2 of that save, converted to SNES, load, move, save in game and
  reload ([results](../../data/campaign_smoke_results.json), `ds_only_gear`). Saving opens
  the SNES menu, which recomputes every character's stats; the character records the game
  saved equal the converted ones byte for byte.
- **Displaced gear:** a public SNES save at `D6` converted onto that DS save moves the
  18 DS-only pieces its characters wore into the DS bag; the template's DS-only bag items
  all stay.
- **Not covered:** Gold Earring and Third Eye appear in no save; their handling comes
  from the code alone.

## New Game+ saves

Bit `0x10` of event `0x1CF` appears only in New Game+ saves: 15 of the 17 public DS saves with
the DS cycle marker (`0x1FB & 0x45`) hold it (the other two are End of Time saves at `D6`), and
so does the one SNES New Game+ save. No first-cycle save in the corpus holds it. A world save
may now hold that bit. Before, the world-save rule pinned all of `0x1CF` to 0 and
refused New Game+ world saves, while New Game+ field saves already passed. The DS-only cycle
marker `0x1FB` stays the template's (or merges back from a sidecar), so a SNES New Game+ save
converted onto a first-cycle DS template is not marked as a new cycle on DS. Playing the
ending and New Game+ is milestone M13, in progress.

## Not verified

- Story consumers beyond load, movement, save and reload, except those played since:
  the Epoch (M11) and M12 #3 (SNES `21` → DS). The other M12–M15 plays are in progress.
- First-cycle native DS pairs now reach `D6`. No new converted-output runtime
  checks or live watchpoints were run for this M15 completion; the bit-7 proof
  is static on the hash-identified US DS ROM.
- DS-native late sources are public New Game+ saves: six of them (`7E` to `D6`) convert to
  SNES and pass T2 ([results](../../data/campaign_smoke_results.json), `ds_native_late`).
- The Epoch and Dactyl block (SNES `0x803..0x815`) travels with the story since M11
  ([Epoch state](epoch-state-validation.md)) and was flown after a conversion in both
  directions.
