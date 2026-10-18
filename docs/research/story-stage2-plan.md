# Story transport stage 2: boundary crossings in the 2300 A.D. window

[Research index](README.md) · [Design](story-transport-design.md#stages) · [Evidence data](../../data/story_stage2_admission_evidence.json) · [Prerequisites](../archive/story-stage2-prereqs.md) · [Stage 1a plan](story-stage1-plan.md) · [Stage 1a gate](../implementation/story-history-validation.md)

Retired on October 17, 2026 (M7): the story-crossing profiles of stage 2a were
replaced by the campaign profiles, which convert every available recorded input.

Status: research and plan, September 30, 2026, revised after the plan
review. Offline only. No emulator was run, no tracked source changed and no
write ownership changed.

- **Script traces** use the decoders under
  `local-data/runtime-probe/ct021-household-static-20260930/`.
- **Whole-slot simulations** run the current converter (`source_inventory`
  profiles), then apply the proposed crossing writes.
- **Scratch tools and the evidence builder** are in
  `local-data/runtime-probe/story-stage2-plan-20260930/`.

## Answers first

- **Stage 2 is split.**
  - **Stage 2a** (implementation-ready) is the Bike Key boundary only. It
    covers counters `0x33 → 0x34 → 0x37` in the Arris Dome span: the Arris
    bits, the rat password, the Bike Key, the location, and the chests of
    that span.
  - **Stage 2b** (held) covers Robo's join (counter `0x3C`, roster
    `E8 → F8`, `0x150`, the DS join bytes) and the Factory. Its open items
    are in [section 3](#3-stage-2b-held-open-items).
- **What 2a admits.** Events are written only under these masks, and the
  writes are limited to the window.
  - **Counter.** `0x000`, as a value, only `33`, `34` and `37`.
  - **Chests.** 109–111 and 208 are already admitted in 1a. No other chest in
    the span has native evidence.
  - **Arris Dome bits.** `0x0A4&01` (food locker), the console toggles
    `0x0A4&20` and `0x0A4&40`, and the rat password `0x0EC&01/20/40`.
  - **Non-event fields.**
    - Key gain: Bike Key only.
    - The three location tuples. Only the primary is validated (on `0x1F2`,
      and on the template equal to the ancestor's); the secondary and tertiary
      hold the last field (`0x0D6` at native window saves) and are copied
      unchecked.
    - The DS world copies, derived from the primary tuple.
  - **Not written by 2a.** The roster and joined mask are never written;
    they must equal the ancestor's.
- **Producer claim, narrowed.** For every admitted 2a mask, each reader and
  writer site matches on both ROMs. The only unmatched sites in the
  involved scripts are writers of `0x0A4&04` and `0x0EC&04`, which are not
  admitted.
- **Losses are stripped exactly.** The crossing removes only the Bike Key
  `_key_losses` entry, and only in delta mode after the crossing is
  accepted. The shared `player_transfer_failure` is untouched.
- **Two-way rule.** The Bike Key is held exactly when the counter is at
  least `0x37`. This is checked on the source, template and planned output.
- **Location.** The "Y 52 vs 51" difference at Robo is route, not platform
  offset: the SNES player stepped down once before re-saving
  ([below](#location-evidence)).
- **Gate (2a).** Each direction plays `33 → 37` in one conversion, then
  switches again. Negative controls are played where reachable: an older
  save, a counter regression, and a Seed save at `0x35`/`0x36`.
- **Profile.** A new opt-in pair, `chrono_trigger.{ds,snes}.story_crossing_experimental`
  (`story_history` + `story_crossing`). 2a ships it; 2b later widens the
  same profile behind its own gate.

## 1. Evidence (shared by 2a and 2b)

Hashes, per-step values, trace sites, simulations and script hashes are in
the [evidence data](../../data/story_stage2_admission_evidence.json).

### Boundaries

| Boundary | Counter | SNES | DS |
|---|---|---|---|
| 2300 A.D. arrival | `33` | `s03` world (27,55) | `d05` world (27,55) |
| After Doan | `34` | `s04` field. A world save at (56,45) exists: story-history N8, slot 1 | `d06`/`d08` field |
| Seed held | `35`/`36` | none | none |
| Bike Key | `37` | `s05` field (save point) | `d09` world (56,45) |
| Robo joined | `3C` | `s06` world (114,52) | `d10` world (114,51) |
| Factory B1 | `3C` | `s07`, `s09` field | `d11`, `d12` field |

On every window save:

- the DS-only script block is `0x2138 = 06`, `0x2166 = 07`, and otherwise 0
  (`0x2129` holds bit 7 at field saves only);
- `0x43A`/`0x43B` are 0;
- SNES `0x803..0x815` is constant;
- event `0x1E0` (magic access) is 0.

### Producers, limited to admitted masks

For each event and mask, all script sites were compared on both ROMs by
script, object function and operation:

- **Admitted masks.** Each of the 48 SNES sites of `0x0A4` and the 44 SNES
  sites of `0x0EC` (all bits) has a DS match. So does every SetStoryline
  site in the window, and every site of the 2b bytes `0x058`, `0x05C`,
  `0x148`, `0x150` and `0x154`. The counter readers are listed separately
  below. The DS has one extra site each for `0x0A4` and `0x0EC`.
- **Unmatched sites.**
  - `0x0A4&04`: the DS has one extra SetEventBit in script `0x7`.
  - `0x0EC&04`: the DS has one extra ClearEventBit in script `0xA3`. The
    SNES holds the same `66 02 EC` bytes inside an undecoded span of `0xA3`,
    so this is probably a decoder artifact.

  Both `&04` masks are held. Neither occurs in the window.
- **Undecoded spans in the involved scripts** (`0x4`, `0x6`, `0x7`, `0x9A`,
  `0x9C`, `0x9D`, `0xA1`–`0xA3`, `0xA6`, `0xB0`, `0x103`, `0x159`, `0x15A`,
  `0x15B`, `0x169` and the Factory scripts):

  | Platform | Undecoded spans |
  |---|---|
  | SNES | `0xA3` `0x6DD..0x733` (obj16 fn3); `0x169` `0x6FD..0x745` (obj9 fn11) and `0x871..0x954` (obj10 fn1/2) |
  | DS | `0xA1` `0x201..0x229` (obj0 fn0); `0x169` `0x82F..0x90D` (obj10 fn1/2) |

  A raw scan of these spans for set, clear and test patterns on the
  admitted masks, and for SetStoryline/IfStorylineLt with in-window values,
  found nothing. The only hit is the `0x0EC&04` bytes above.
- **Bike Key.** Script `0x4` obj15 fn2 does RemoveItem Seed, AddItem Bike
  Key, then SetStoryline `0x37` on both ROMs. The DS item operands were read
  by hand, because the decoder misreads them. The consumers are the
  IfHasItem sites in `0x159` (Lab 32 entrance) on both ROMs.

### Story counter readers

These are the readers whose threshold separates window values: `IfStorylineLt`
or `IfEventMem 0x000` comparing a value in `0x34..0x3D`, plus every
GetStoryline.

| Readers | Both ROMs | Notes |
|---|---|---|
| `0x4` (map `0x0D6`, Arris Dome): IfStorylineLt `34`×17, `35`×2, `36`×10, `37`×15 | identical | The Doan/Guardian/Bike Key scenes. They decide what replays on re-entry; the 2a gate checks them |
| `0x7` (map `0x0DA`): IfStorylineLt `36`×1 | identical | Seed room |
| `0x15B` (map `0x0E2`, Proto Dome): IfStorylineLt `3C`×9, GetStoryline×1 | identical | 2b |
| GetStoryline in `0x14E`, `0x169`, `0x16B`, `0x16C`, `0x16E`, `0x172`, `0x17E`, `0x192`, `0x193` | identical | Value consumed through a local and not followed further |
| DS only: IfStorylineLt `3A` in `0x8` and `0x9`; GetStoryline in `0x11B` | DS only | Mapped through the SNES script-to-map binding, these are maps `0x00B`, `0x052` and `0x1D0` (End of Time). `0x3A` separates `37` from `3C`, so this matters to 2b. The maps are not 2300 A.D. maps and are unreachable before the End of Time (inferred from the route) |

### Whole-slot simulations

Each simulation:

1. converts the native source with the current `source_inventory` profile
   onto the other platform's arrival save;
2. applies the proposed crossing writes (events under the admitted masks,
   keys, three tuples and DS world copies; for 2b also the roster, joined
   mask, DS join bytes and tech registry);
3. diffs every byte of the slot against the native counterpart.

Each remaining difference falls into one of these classes:

- **player state**, owned by the existing planners;
- **story**, written by the crossing;
- **derived**;
- **template-owned**;
- **field**, where the counterpart is a save-point save.

| Case | Story differences left | Other differences (class) |
|---|---|---|
| 2a DS `d09` → SNES (33→37; ancestor `d05`), counterpart `s05`, a field save | `0x0A4` 41/61: the SNES run also opened the left console (route) | <ul><li>Location: field counterpart.</li><li>`0x1CF`, `0x1ED`, `0x1EE`: scene.</li><li>Inventory: positions, including the Bike Key's index.</li><li>Player state: characters, techs, names, gold, time and save count, all route.</li><li>Template-owned: RNG `0x5AD`, song `0x5AE`, battle cursor.</li></ul> |
| 2a SNES N8 → DS (33→34; ancestor `s03`), counterpart `d06`, a field save | `0x00E` A0/E0: the N8 lineage opened 2 of the 3 Lab 16 chests (route) | <ul><li>Location and world copies: field counterpart.</li><li>Template-owned: world mode bytes, `0x2129` bit 7, locals, minimap, registries, bestiary, music, config.</li><li>Player state.</li></ul> |
| 2b SNES `s06` → DS (33→3C), counterpart `d10` | <ul><li>`0x0A4&20` and `0x150` 0D/0E: route.</li><li>Roster `0xD3A..0xD3C`: the party choice.</li><li>Primary Y and world copy: route.</li></ul> | <ul><li>Template-owned: `0xD6F` (04/03), movie `0x20AC` (00/08), item registry, bestiary, area and music history, minimap, locals, music, config.</li><li>Player state.</li></ul> |
| 2b DS `d10` → SNES (33→3C), counterpart `s06` | `0x0A4&20`, `0x150`, roster, and primary Y: all route | Player state, RNG, song, battle cursor |

No difference falls in an unclassified region. The derived DS bytes
(`0xD5A`, `0x20AE`, tech registry) equal the native values in the 2b
SNES → DS case.

- **Names.** The names differences are player-state route. The SNES campaign
  left Crono's name blank, and native DS stores full-width default names.
- **Missing counterpart.** No native SNES world save exists at `0x37`, so 2a
  SNES → DS at the Bike Key has no whole-slot counterpart. The gate covers
  it.

### Location evidence

- **Exit table.** The SNES exit table (bank E5) sends the party from Bangor
  Dome to (27,55), from Arris Dome to (56,45) and from Proto Dome to
  (114,51).
- **Saves at the exit tile.** Every native world save made right after one
  of these exits stands exactly there, on both platforms:
  - `s03`/`d05` at (27,55);
  - `d09` and the SNES N8 save at (56,45);
  - `d10` at (114,51).
- **The SNES Robo save.** `s06` is at (114,52). Its input log shows a first
  save sequence, then one `down:8` step on the world map, then a second save
  sequence. The Y difference is the SNES player's step: route, not a
  platform offset.

**Readers of the secondary and tertiary tuples.** A static trace of both ROMs
found the following. It was not checked at runtime.

- **Storage.**
  - **SNES:** the fourth save region holds the tuples at `$0100`/`$0105`/`$010A`.
  - **DS:** game+`0x18`/`+0x2A`/`+0x30`. The slot pad bytes `0x42D`,
    `0x433` and `0x439` are never read or written.
- **Writers.**
  - **Tertiary.** Field entry rewrites it with the current field's entry
    point: SNES `C00B86`, DS `0x02100884`, and event op DC.
  - **Secondary.** Every location change rewrites it:
    - leaving a field: SNES `C00C9D`, DS overlay 0 `0x02100B9C`;
    - entering a field from the world map: SNES `C21100`/`C22475`, DS
      overlay 2 `0x020FD9DE`.
- **Readers.**
  - **The save routine.**
  - **A tertiary → primary restore after a battle.** It runs in a field only,
    and its trigger value is never written (inferred to be dead).
  - **The DS world map.** A bridge copies the primary and secondary into the
    world RAM copy on entry and back on exit, unchanged.
  - **DS field and menu checks** (overlays 0, 6 and 16). These compare only
    the secondary's *map number*, against maps `0x81`, `0x198`, `0x1B7` and
    `0x1F0`–`0x1F8`. None of these is a 2a value.
  - No reader of the secondary's X, Y or facing, or of any tertiary byte,
    was found.
- **Conclusion.** A copied secondary or tertiary value is never read before
  the first field entry overwrites it. It is only re-saved if the player
  saves again on the world map. So the known DS = SNES + 1 secondary-X
  difference is inert. The assumption most likely to be wrong is that no
  unmodelled DS world code reads it through a register-held pointer.
- **Side finding: the Arris secondary-Y anomaly is explained.** On world →
  field entry, the DS stores X as a 16-bit value, which overwrites the Y
  byte of the world RAM copy with 0. The exit bridge then copies that 0
  back over the secondary Y. So a DS field save entered from the world map
  always holds secondary Y = 0.

### DS-only join bytes (2b)

A static trace (offline, not checked at runtime) identified the four DS-only
bytes that change when Robo joins:

| Slot | What it is | Rule |
|---|---|---|
| `0xD5A..0xD5B` | Name-entry-shown mask; a language change resets every name whose bit is clear | Derive, OR only. Set bit *c* for each newly joined member, plus bit 8 for Crono and bit 9 for Marle. Holds in 28/28 DS saves |
| `0x20AE` | Extras unlock byte 0, set by the join routine `0x0202A70C` | Derive, OR only: `\|= rev(joined) & 0x7F`. Holds in 28/28 |
| `0xD6F` | Last name-entry character | Template-owned; it is overwritten before its only read |
| `0x20AC` | Movie-seen bits (bit 3 is probably the race movie) | Template-owned (Extras) |

The join routine also registers techs, which are re-derived by
`apply_tech_registry`, and equipped items. The item registry stays
template-owned and stale.

## 2. Stage 2a: implementation plan

### Admitted entries (admission table version 3)

| Entry | Merge | Observed | Admission route |
|---|---|---|---|
| `0x000` (mask `0xFF`) | value | 33, 34, 37 in 2a | SetStoryline producers identical on both ROMs, and matched native steps. W2 limits the values |
| `0x00E&20/40/80`, `0x01B&01` | bitfield | | Unchanged from 1a |
| `0x0A4&01` | bitfield | 00, 01 | Script `0xB0` map init on both ROMs; matched |
| `0x0A4&20` | value | 00, 20 | Script `0x6` obj8 toggle on both ROMs (trace route; SNES-only observation) |
| `0x0A4&40` | value | 00, 40 | Script `0x6` obj9 toggle on both ROMs; matched |
| `0x0EC&01`, `&20`, `&40` | bitfield | 00 and the mask | Scripts `0x9A` and `0x9C` on both ROMs; matched `00→61` |
| `0x0EC&10` | value | | Nominated: the memo sets it and catching the rat clears it; never set at a save |
| `0x0A4&04`, `0x0EC&04` | | | Held: unmatched writers |

The 2b entries (`0x00F&80`, `0x010&0E`, `0x148`, `0x150`, `0x154`, `0x058`,
`0x05C`) are added to the table as **nominated**, not admitted. The 1a
profile is unaffected: its D3 scope rejects class-`story` changes.

### Profile

`chrono_trigger.ds.story_crossing_experimental` and
`chrono_trigger.snes.story_crossing_experimental` are the story_history
profiles plus the field group `story_crossing`. The description names stage
2a.

- **Why a new profile.** It keeps the gameplay-validated 1a profiles' ownership
  unchanged, and uses the existing field-group switch.
- **No CLI changes.** The CLI rules C1–C3 and the auto-mode exclusion
  already key on `can_write("story_history")`.

### Guards

All stage-1a guards carry over, with G3 using the corrected world-save test.
D0 accepts sidecars from either story profile. The crossing profile also
applies W2–W4 to anchors.

| # | Mode | Check | Rejection reason |
|---|---|---|---|
| D3′ | delta | Replaces `stage_1_scope`. Changed fields are limited to the counter, admitted events, keys and locations. The roster and joined mask must equal the ancestor's | `outside stage 2a: …` |
| D7 | delta | `template[i] & c == ancestor[i] & c` for every changed event bit | `template and ancestor disagree at 0x…&…` |
| W2 | both | **Window.** The ancestor, source and template counters are in `{0x33, 0x34, 0x37}`, the source counter is not below the ancestor's, and every primary map is `0x1F2` | `outside the stage-2a window: counter 0x… / map 0x…`, or `story counter fell from 0x… to 0x…` |
| W3 | both | **DS-only block.** In every DS slot of the hop, `0x2129..0x2178` equals the window value and `0x43A`/`0x43B` are 0 | `DS-only script block differs from the window value at 0x…` |
| W4 | both | **World-save test.** On DS, `0x2129` is `0x00` or `0x01`, the observed world-save values (fix; implementation review narrowed the planned bit-7 test). Everything else is unchanged | G3 wording |
| W5 | delta | **Magic.** `0x1E0` is equal in the ancestor, source and template, and the tech plan's `canonical.techs.magic_access_mask` write equals the template byte | `magic access 0x1E0 must agree with the tech plan` |
| W6 | delta | **Keys.** Template keys equal the ancestor's. Source keys equal the ancestor's plus at most one Bike Key (`0xD5`/`0x5006`, count 1). A free position exists | `key change not admitted: …` |
| W8 | delta | **Location.** The template primary tuple equals the ancestor's | `template location differs from the ancestor` |
| W10 | both | **Two-way rule.** On the source, the template, the ancestor (delta) and the planned output, holding the Bike Key ⇔ counter ≥ `0x37`. The Seed `D4`/`0x5005` is never held | `Bike Key and story counter disagree: …` |

### Exact loss stripping (delta mode only)

This logic lives in `story_crossing.py`. The shared `player_transfer_failure`
is called unchanged, on a copy of the plan without the stripped entries.

A `PlanLoss` is stripped only when every one of these matches the key gain
W6 just accepted:

| Property | Required value |
|---|---|
| `field` | `canonical.inventory.key_item[0x5006]` (DS source) or `[0xD5]` (SNES source) |
| `class_` | `lossy` |
| `reason` | `key items follow preserved template story state` |
| `source_value` | 1 |
| `written_value` | 0 |
| `severity` | `warning` |

- **Every other loss still rejects.** That includes any other key, a Bike
  Key count of 2, and every party loss. 2a writes no roster, so it never
  strips a party loss.
- **Anchors strip nothing**, so an anchor whose pair differs in the Bike Key
  rejects.
- **Missing keys.** `_key_losses` does not report template keys the source
  lacks; W6 rejects those itself.
- **Preserved feature.** The `canonical.inventory.key_item` preserved feature
  is replaced by a crossing note only when the Bike Key write is planned.

### Writes (`crossing_plan`)

1. **Events.** `(template & ~c) | (source & c)` with `c = ancestor ^ source`.
   For 1a this equals today's OR, because cleared bitfield bits are rejected.
2. **Bike Key.**
   - **DS.** Write `(0x5006 u16, 1)` at the next empty key-region entry
     (from `0xBB4`). The native DS used the next entry, index 2. A full key
     list, or an empty entry followed by a used one (a hole; the game's
     handling is unverified), rejects under W6.
   - **SNES.** Replace the `source_inventory` writes `native_items[i].snes_id`
     and `.count` at the lowest index whose planned `snes_id` is 0 with
     `(0xD5, 1)`, under planner `story_crossing`. The writers reject
     overlapping writes, so the pair is replaced, not added. The native
     SNES used the first hole, which was index 1. Run this only after the
     player guard has passed, because the guard requires every non-key
     index to carry an inventory write.
3. **Location.** Write the 15 tuple bytes from the source. On DS, also write
   `0x2052..0x2055` = primary X×8, Y×8.
4. **Plan bookkeeping.** Add `story_crossing` to `owned_field_groups`, the
   crossing note and the stage warning.

### Files

| File | Change |
|---|---|
| `story_state.py` | `DS_MODE_BYTES` becomes `(offset, allowed values)` with `(0x2129, (0x00, 0x01))`. Export `LOCATION_OFFSETS` per format |
| `data/story_admission_table.json` | Version 3, as above |
| `story_admission.py` | `admitted_bits(index, merge=None)`, so that D6 checks only bitfield entries |
| `planners/story_history.py` | `STORY_PROFILE_SUFFIXES` (D0 and the foreign-return warning). D3 dispatches to `story_crossing` for crossing profiles. Add D7. D6 uses bitfield masks. The value-merge write |
| `planners/story_crossing.py` (new) | Window constants, `crossing_failures`, exact loss stripping, `crossing_plan` |
| `story_report.py` | `StoryStage` adds `"2a"`. `StoryWritePayload` gains `field` and `offset` |
| `directions/snes_to_ds.py`, `ds_to_snes.py` | Report stage `"2a"` for crossing profiles |
| `core/policies/capability_profiles.py` | The two profiles, plus `default_profiles()` |

### Tests

New file `tests/games/chrono_trigger/planners/test_story_crossing.py`, using
the synthetic slot helpers of `test_story_history.py`.

1. **W2.** Each of the ancestor, source and template is rejected at `0x35`,
   `0x36` and `0x3C`. A non-`0x1F2` map is rejected. A regression from `37`
   to `34` is rejected.
2. **W3.** One byte off in the block rejects both the DS source (DS → SNES)
   and the DS template (SNES → DS). Non-zero `0x43A`/`0x43B` reject.
3. **Writes.** A `33 → 37` crossing writes exactly:
   - counter `37`;
   - `0x0A4`, `0x0EC`, `0x00E` and `0x01B`, including a cleared `0x0A4&40`;
   - the Bike Key (DS appended; SNES pair replaced, with no overlap);
   - the three tuples;
   - the DS world copy.

   Every other byte is unchanged.
4. **Loss stripping, key analogue of the 2b party test.** Each of the
   following still rejects with the player-guard message:
   - the Bike Key gain plus a Seed gain;
   - the Bike Key at count 2;
   - the Bike Key gain in anchor mode;
   - a Bike Key loss whose reason text differs;
   - a gold loss alongside a valid Bike Key gain.

   A valid crossing strips exactly one loss.
5. **W6.** A template whose keys differ from the ancestor's, a key the source
   lost, or a non-Bike Key gain each rejects.
6. **W10 synthetic partial crossings.** Each of the following rejects:
   - counter `37` without the Bike Key;
   - the Bike Key at `34`;
   - the Seed at any counter;
   - an output where only the counter moved.
7. **W5.** A `0x1E0` difference rejects, and so does a tech write that
   differs from the template byte.
8. **D6/D7.** Clearing `0x0EC&40` rejects. Clearing the value entry
   `0x0A4&40` passes. A template that differs from the ancestor on a changed
   bit rejects.
9. **Profiles.** The 1a profile rejects a `33 → 37` delta with
   `outside stage 1a`. D0 accepts the other story profile's sidecar.
10. **World-save fix.** In `test_story_transport.py`, DS `0x2129 = 0x01`
    passes, `0x81` fails, and the message test is updated.
11. **Local data** (`test_story_census.py`, skipped when absent):
    - the two 2a whole-slot simulations;
    - `d05→d10` is rejected by the 2a profile (counter `0x3C`, roster);
    - N8 passes W2.

Changes to existing tests: the version-3 admitted set in
`test_packaged_table_admits_exactly_the_stage_1a_bits_as_bitfields`, and the
direction profile lists.

**Docs to update with the code:**

- `docs/overview/mapping-matrix.md`;
- `docs/implementation/operator-guide.md`;
- the design's stage table;
- the `AGENTS.md` project-state line;
- `plans/task-board.yaml`.

### Gameplay gate (2a)

**General rules.**

- Declare every expected write in `declarations.log` before play.
- After each conversion, make an immediate normal save and a fresh reload
  with no movement. The boot check and the reload manifest must pass.
- Pass the sidecar with `--sidecar-in`. Battle Mode is Wait.
- Each return converts the game-written save onto that platform's previous
  save.

**Position check after every crossing hop.**

1. On reload, the party stands at the written primary tile, read from RAM
   and the screenshot. On DS, the world copies match the tile.
2. Walk into Arris Dome and straight out again. The party must land on the
   exit tile (56,45), as natively.
3. Make one more world save. Its tuples must equal a native exit save:
   primary (56,45), and secondary = the Arris Dome exit tuple.

**Inputs** (`local-data/runtime-probe/…`):

| Label | Path | sha256 (prefix) |
|---|---|---|
| S-2300 | `campaign-denadoro-20260930/snes-agent/s03/frozen/future-arrival.srm` #1 | `c553e5592618c52f` |
| S-2300-all | `story-history-20260930/inputs/S-2300-allslots.srm` | `9d41e4a92bcd9d4f` |
| D-2300 | `campaign-denadoro-20260930/ds-agent/d05/frozen/escape-2300.sav` #1 | `5d5b15c484ec3299` |
| S-Marle-all / D-Marle | `story-history-20260930/inputs/` | `9ee4df276ee35f2f` / `09f564d51c75ba6e` |

**Leg A: DS plays `33 → 37` in one conversion.**

1. **Anchor.** S-2300 onto D-2300 with the DS crossing profile. Expect no
   story write and the W1 warning.
2. **DS play.**
   - Lab 16 chests 109–111.
   - Arris Dome: Doan, the food locker (chest 208, the memo), the rat, and
     the **right** console only.
   - The Guardian, the Seed, and the Bike Key.
   - Exit, then world-save at (56,45).
   - **Keep copies.** Keep a copy of a world save made after Doan, before
     the Guardian (`34`), and, if reachable, a copy of a world save while
     the Seed is held (`35`/`36`).
3. **Convert.** DS → SNES onto S-2300-all.
   - **Declared writes:**
     - `0x000` 33→37;
     - `0x00E` 00→E0;
     - `0x01B` 00→01;
     - `0x0A4` 00→41;
     - `0x0EC` 00→61;
     - Bike Key `D5` at the first free index;
     - the tuples.

     Nothing else in the event buffer changes, and the roster is unchanged.
   - **Stripped loss:** exactly `key_item[0x5006]`.
4. **SNES checks.**
   - The position check passes.
   - Arris Dome does not replay Doan or the Guardian, which exercises the
     IfStorylineLt `34..37` readers.
   - Chests 208 and 109–111 are empty.
   - The right passage is open and the left passage is closed.
   - At the Lab 32 entrance, the Bike Key starts Johnny's race. Leave
     before racing, to stay within 2a.

**Leg B: SNES plays `33 → 37` in one conversion.**

1. **Anchor.** D-2300 onto S-2300-all with the SNES crossing profile.
2. **SNES play.** The same route, but open **both** consoles, so that
   `0x0A4&20` travels. Exit and world-save at (56,45).
3. **Convert.** SNES → DS onto D-2300.
   - **Declared writes:**
     - `0x000` 33→37;
     - `0x00E` 00→E0;
     - `0x01B` 00→01;
     - `0x0A4` 00→61;
     - `0x0EC` 00→61;
     - `0x5006` at key entry 2;
     - the tuples;
     - `0x2052..0x2055` = (448, 360).
   - **Stripped loss:** exactly `key_item[0xD5]`.
4. **DS checks.** The same checks as Leg A, plus: both passages are open,
   and Extras is not affected.

**Continuation.** These hops test chaining and the no-change return.

1. From Leg A's SNES save, fight one battle, world-save, and convert
   SNES → DS onto the DS game-written save. Expect an empty story delta.
2. Convert DS → SNES with no play. Expect an empty delta.

At every hop, the output's story record must equal the source's, except the
lineage-owned history `0x051`, `0x054`, `0x055` and the inn tuple.

### Negative controls (2a)

Each control must exit with status 2, write no output, and name its reason.

| # | Control | Inputs | Expected |
|---|---|---|---|
| N1 | Window before | Crossing-profile anchor S-Marle-all onto D-Marle | W2 (counter `0x21`, map `0x1F1`) |
| N2 | Window after (played) | Leg A's SNES save played to Proto Dome and Robo, then a world save; SNES → DS | W2 counter `0x3C` and D3′ roster (2a scope) |
| N3 | Seed held (played) | Leg A's kept Seed save (`35`/`36`), DS → SNES onto S-2300-all with the anchor sidecar | W2 `counter 0x35/0x36 is not a window value` and W10/W6 Seed. If no such world save is reachable, record that the claim held |
| N4 | Older save (played) | After Leg A, convert the kept `34` DS save with Leg A's anchor sidecar, onto a SNES template that has already received the `37` return | D2 fork, because the template is no longer the origin |
| N5 | Counter regression, lineage (played) | The older SNES save S-2300-all, slot 1 (`33`, lower save count, time and EXP), converted SNES → DS with Leg A's return sidecar | C2: the sidecar does not bind, because the lineage markers regressed |
| N6 | Counter regression, story (played; long) | Load that older slot 1 on SNES. Battle and re-save until every lineage marker reaches the export's, then world-save at `33`. Convert SNES → DS onto Leg A's DS source (the origin) | W2 `story counter fell from 0x37 to 0x33` and W6 (Bike Key missing) |
| N7 | DS-only block | A copy of Leg A's DS source with `0x2166 \|= 0x08`, re-checksummed (a synthetic file) | W3 only |
| N8 | Forked template | Leg A's return onto S-2300-all after one extra SNES battle and save | D2 |
| N9 | Field-save source | Leg A's DS Arris Dome save-point save | G3 |
| N10 | Unadmitted chest | Leg A plus Lab 16 East chest 112 | D5 `0x00F&01` nominated |
| N11 | 1a profile on a crossing | Leg A's return with `snes.story_history_experimental` | D3 `outside stage 1a` |
| N12 | Lost sidecar | Leg B's return without `--sidecar-in` | A1, with the anchor's loss not stripped |
| N13 | Partial crossing (synthetic) | Leg A's source with the Bike Key entry zeroed and re-checksummed | W10 |
| N14 | Magic disagreement | Not reachable in the window | Unit test 7 |

## 3. Stage 2b: held, open items

The [stage 2b plan](story-stage2b-plan.md) took these up; its gate passed on
October 2, 2026. The Factory moved to [stage 3b](story-stage3b-plan.md).

2b adds the counter `0x3C`, roster and joined mask (`E8 → F8`), `0x150`,
`0x148`, `0x154`, chest 119, the DS join bytes, and the Factory (`0x058&25`,
`0x05C&20`, chests 121–123). The evidence is in section 1 and in the data
file. Before 2b may be admitted, these must close:

1. **Exact party-loss stripping.**
   - **Which loss.** `guard_party_reordering` (`party_state.py` L81–99)
     emits the same `PlanLoss` field for three reasons:
     - an unconfirmed target party;
     - membership differs or has duplicates;
     - unknown target positions.

     Only the "membership differs" reason may be stripped, and only when its
     `source_value` and `written_value` equal the roster change just
     accepted.
   - **Other party preserve paths.** `party.py` has more: an unconfirmed
     source, more than three members, or an unmapped name. Each of these
     must reject.
   - **Required test.** An unconfirmed target party plus a Robo gain still
     rejects.
2. **Two-way rules.**
   - Joined `F8` ⇔ counter `0x3C`.
   - `0x150&03` ∈ {01, 02} ⇔ joined `F8`.
   - Every active roster ID is in the joined mask.
   - The member named by `0x150&03` is not active.

   Add synthetic controls for each partial crossing: F8 at `37`, `3C` with
   E8, F8 with `0x150&03 = 0`, Marle active with `0x150 = 01`.
3. **Join in both directions, played.** A DS-played join converted
   DS → SNES as well as a SNES-played join converted SNES → DS. The
   whole-slot simulations of both directions are in section 1.
4. **DS join bytes.** Runtime confirmation of the `0xD5A`/`0x20AE`
   derivation. Also identify the script opcodes behind the name-entry and
   movie requests.
5. **DS-only counter readers.** The DS-only `IfStorylineLt 0x3A` in scripts
   `0x8` and `0x9`, and GetStoryline in `0x11B`. Confirm that their maps
   cannot be reached before the End of Time.
6. **Factory.**
   - **Field saves only.** All Factory evidence is from field saves. A world
     save after leaving the Factory may hold `0x058&18`. Those bits are map
   init toggles, set by objects and cleared on entry to each Factory map.
     They are unlisted and would reject.
   - **Native pair needed.** A native world-save pair outside the Factory on
     both platforms is required.
   - **Navigation.** It is not confirmed that the party can walk out of the
     Factory after B2.
   - **Unobserved values.** A won Johnny race (`0x154`) and other route
     values are unobserved, and remain rejected.

## 4. Review findings and where they are addressed

| # | Finding | Where |
|---|---|---|
| 1 | Exact loss stripping | 2a: section 2, exact loss stripping and test 4. 2b: section 3, item 1 |
| 2 | Whole-slot diff | Section 1, whole-slot simulations (2a and 2b, both directions). 2b gate: section 3, item 3 |
| 3 | Producer claim; undecoded spans; counter readers | Section 1: producers and story counter readers |
| 4 | Two-way rules | 2a: W10 and tests 6 and N13. 2b: section 3, item 2 |
| 5 | Location readers; Y 52/51; position checks | Section 1, location evidence. 2a gate position check |
| 6 | Multi-boundary hop; played regression | 2a Legs A and B (`33 → 37`); N5, N6 |
| 7 | Seed save | N3 (played); the wording in section 1 |
| 8 | Factory field-save evidence; `0x058&18` | Section 3, item 6 |

## 5. Risks

1. **The location moves while the template's DS locals stay.** No converted
   play has done this. This is the 2a assumption most likely to be wrong.
   The position check targets it.
2. **SNES key position.** The Bike Key lands after the packed ordinary items,
   not in a hole. The game looks keys up by ID; Leg A checks it.
3. **Route values not yet observed.** A closed-again console, or a
   `0x0EC&10` memo state at a save, are rejected. That is correct, but it
   narrows real use.
4. **Decoder coverage.** Producers come from a decoder with undecoded spans.
   The spans in the involved scripts were raw-scanned only.
5. **Music.** The template song byte stays. It may play the wrong track until
   the next map change (unverified).

## 6. What blocks 2a

Met: the code landed and the 2a gate passed on October 1, 2026
([validation](../implementation/story-crossing-validation.md)).
