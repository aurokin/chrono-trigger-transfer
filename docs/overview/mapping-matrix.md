# Mapping Matrix

This is the detailed ownership reference. Start with [project status](project-status.md)
for progress and [conversion strategy](conversion-strategy.md) for architecture.
Implemented mapping is not a guarantee of faithful in-game transport. Offsets are slot-local; character-relative offsets use SNES
base `0x200 + i*0x50` and DS base `0x045C + i*0x60` for the seven playable characters.

SNES HP/MP/EXP offsets below agree with the
[SNES adapter](../../src/saveconv/games/chrono_trigger/adapters/snes.py) and
[SNES offset data](../../data/confirmed_snes_offsets.json). DS owned offsets agree
with the [DS adapter](../../src/saveconv/games/chrono_trigger/adapters/ds.py) and
[character planner](../../src/saveconv/games/chrono_trigger/planners/characters.py).

Validated versions are USA SNES / Japanese Super Famicom, USA/European DS (revision 0, English/French)
and Japanese DS (revision 0, Japanese/English).
The [M32 record](../implementation/european-ds-validation.md) carries the USA DS
ROM evidence to EU by matching hashes and adds native corpus/load/play checks.
The [M33 record](../implementation/japanese-ds-validation.md) maps relocated JP
ROM spans and adds native Japanese/English corpus, load and play checks. Japanese
Super Famicom is qualified by [M36](../implementation/japanese-sfc-validation.md);
other revisions and ROM hacks remain unverified. The DS template
owns language: slot `0x2208` (restored by JP on load) and settings `+0x2C`.

SNES encoding uses `--snes-version usa` or `japan`; omission selects the sole
readable name encoding, otherwise announces a USA assumption. Japanese SFC non-ASCII names keep USA/EU DS target names with reported
loss and sidecar restoration. `--ds-version japan` enables same-language transfer.
Both name writers retain equal fallback spellings byte-for-byte and permit bound
sidecar originals to return into a different template. No new save offsets are owned.

## Bounded Steam boundary

The same positional player command handles DS ↔ Steam with `--steam-exe`.
Steam remains CLI-only with separate internal profiles and admission gates on
both saves. It is no longer just the original forward experiment: reverse,
restoration files and bounded late/NG+/Arena cases now ship. See the
[gate matrix](../implementation/steam-gates-validation.md),
[world saves](../implementation/steam-world-validation.md) and
[late scope](../implementation/steam-late2-validation.md) for exact boundaries.
Other slots and folder companions remain unchanged. Online Cloud reconciliation
and native Windows/Deck imports remain unverified.

## Legend

- **Implemented** — mapped by current code and supported by repository evidence;
  this does not mean a transferred playthrough was independently game-verified
- **Provisional** — likely correct, but needs one or more fixture checks
- **Blocked** — insufficient mapping to ship safely

## SNES → DS field matrix

| Domain | SNES source | DS target | Status | Notes |
|---|---|---|---|---|
| Save count | `0x59C` (1 byte) | `0x0D48` (u32) | Implemented | Direct numeric widening |
| Gold | `0x5E0` (3 bytes) | `0x0D44` (u32) | Implemented | Clamp to DS-safe range if needed |
| Party slot 1 | `0x580` | `0x0D38` | Implemented | Active IDs `00..06`; inactive IDs `80..86` retain identity. Only template active positions are reordered; the campaign profiles write the source's whole roster. |
| Party slot 2 | `0x581` | `0x0D39` | Implemented | Same verified roster ordering as slot 1 |
| Party slot 3 | `0x582` | `0x0D3A` | Implemented | Same verified roster ordering as slot 1 |
| Character names (7) | `0x5B0 + i*6` | `0x0C98 + i*16` | Implemented | Five SNES glyphs plus a terminator / full 16-byte DS record (six native USA/EU positions, five JP positions, Shift_JIS plus French accent codes); preserve individual unrepresentable template names with explicit loss and exact DS sidecar restoration |
| Epoch name | `0x5B0 + 7*6` | `0x0D08` | Implemented | Treat as separate name field on DS |
| Silver Points | `0x655` (u8) | `0x027A` (u8) | Campaign transfer (event buffer); `*.default` preservation | Carried with campaign events; preserved by player-state profiles |
| Cat Food | `0x662` (u8) | `0x0287` (u8) | Campaign transfer (event buffer); `*.default` preservation | Carried with campaign events; preserved by player-state profiles |
| Character level | `+0x12` (u8) | `+0x19` (u8) | Implemented | No level-copy field; prior interpretation overwrote MP |
| Character current HP | `+0x03` (u16le) | `+0x0A` (u16le) | Implemented | Current HP only |
| Character base max HP | `+0x05` (u16le) | `+0x10` (u16le) | Implemented | Growth input before equipment bonuses |
| Character effective max HP | `+0x3F` (u16le) | `+0x08` (u16le) | Implemented | Includes equipment effects; caps current HP |
| Character base stats | 7 u8 at `+0x0B..+0x11` | 7 u8 at `+0x12..+0x18` | Implemented | Includes magic defense |
| Level-growth baselines | `+0x2F,+0x30,+0x32..+0x35` (u8) | `+0x3E..+0x43` (u8) | Implemented | Power, stamina, accuracy, evasion, magic, magic defense |
| Character current stats | 9 u8 at `+0x36..+0x3E` | 9 u8 at `+0x44..+0x4C` | Implemented | Includes magic defense, attack, defense |
| Character equipment | Helmet `+0x27`, armor `+0x28`, weapon `+0x29`, accessory `+0x2A` (u8) | Weapon `+0x32`, armor `+0x34`, helmet `+0x36`, accessory `+0x38` (u16le) | Implemented | Category-prefix crosswalk; source order differs from destination |
| Character experience | `+0x13` (u24le) | `+0x1C` (u32le) | Implemented | Runtime battle/level-up and ROM word access; shared cap 9,999,999 |
| EXP to next level | `+0x2B` (u16le) | `+0x3A` (u16le) | Implemented | Remaining countdown transferred with total EXP and level |
| Character current MP | `+0x07` (u16le) | `+0x0E` (u16le) | Implemented | Corrected from the old level-copy interpretation |
| Character max MP | `+0x09` (u16le) | `+0x0C` (u16le) | Implemented | Corrected from the old level interpretation |
| Weapons inventory | `0x000 + 0x100` flat arrays | `0x06FC`, 111 × 4B | Implemented | Identity crosswalk; source-exact ordinary counts in both shipping modes |
| Armor inventory | same flat arrays | `0x08B8`, 50 × 4B | Implemented | Crosswalk confirmed; source-exact ordinary counts in both shipping modes |
| Helmet inventory | same flat arrays | `0x0980`, 39 × 4B | Implemented | Crosswalk confirmed; source-exact ordinary counts in both shipping modes |
| Accessories inventory | same flat arrays | `0x0A1C`, 59 × 4B | Implemented | Crosswalk confirmed; source-exact ordinary counts in both shipping modes |
| Consumable items | IDs `0xBD..0xCF` in flat arrays | `0x0B08`, 43 × 4B; shared IDs `0x4001..0x4013` | Implemented | Source-exact ordinary counts in both shipping modes |
| Key items | IDs `0xD0..0xE7` in flat arrays | `0x0BB4`, 45 × 4B; shared IDs `0x5001..0x5018` | Implemented preservation | Includes barter materials; Pendant `D6` maps to `5007`; target key bytes preserved, except under the campaign profiles, which carry the source's key items; an equivalent ordered DS list keeps its holes and flags |
| Play time | `0x5E3` (6 clock counters + overflow flag) | `0x0D4C` (u32le seconds) | Implemented | DS mirror at `0x21E8`; sub-second precision lost; SNES caps at `99:59:59`, DS at `99:59:00`; excess seconds captured for restoration ([Vortex validation](../implementation/m42-vortex-validation.md)) |
| Map ID | `0x5F3` (u16le) | `0x0428` (u16le) | Campaign transfer; `*.default` preservation | The campaign profiles copy all three location tuples of a world or save-point source ([campaign story](#campaign-story-default)) |
| Save mode | — | `0x204A` (u8) | Derived (campaign) | A save-mode byte, not an era: 5 world, 3 field; End of Time retains route modes 2 or 3; the campaign profiles write it with the location; adjacent `0x204B` is separate |
| X/Y position | `0x5F5` | `0x042A` packed `X | (Y << 8)` | Campaign transfer; `*.default` preservation | The campaign profiles copy the source's tuples |
| Story counter / event flags | counter `0x603`; event buffer `0x603..0x802` | counter `0x228`; event buffer `0x228..0x427` | Campaign transfer; `*.default` preservation | The campaign profiles carry the whole event buffer except excluded and DS-only bits ([campaign story](#campaign-story-default)) |
| Learned counts | `0x0430`, 7 bytes | `0x0C68`, 7 bytes | Implemented | Counts 0..8 must agree with single masks |
| Single-tech masks | `0x0437`, 7 bytes | `0x0C6F`, 7 bytes | Implemented | Eight MSB-first learned bits per character |
| Dual-tech masks | `0x043E`, 15 bytes | `0x0C76`, 15 bytes | Implemented | Own upper three bits; preserve lower five |
| Triple-tech masks | `0x044D`, 15 bytes | `0x0C85`, 15 bytes | Implemented | Own upper bit; preserve lower seven |
| Magic access | `0x07E3`, 1 byte | `0x0408`, 1 byte | Implemented | Own low seven character bits; preserve bit 7. The tech unit transfers only when source and template grant the same low bits; otherwise the template's unit is kept and reported ([probe](../research/magic-access-default-risk.md)). One exception: the campaign profiles carry magic access with the event buffer and re-plan the unit from the source ([campaign story](#campaign-story-default)) |
| Total TP | character `+0x16` (u24le) | character `+0x20` (u32le) | Implemented | Shared range 0..9,999,999 |
| TP to next tech | character `+0x2D` (u16le) | character `+0x3C` (u16le) | Implemented | Remaining countdown |
| Extras (Dojo) tech list | none | `0x20BB`, 15 bytes | SNES → DS only, with tech transport | Owned by every DS profile with `characters` when it transfers techs: template OR the bits the game's rule derives from the owned masks and joined mask `0x0D41` (re-derived after the campaign story writes it); never cleared ([research](../research/ds-only-state.md)) |

## Validation limits

The “Implemented” label describes code ownership and current mapping evidence.
It is separate from observing the converted values in a running game. The US DS game display exposed errors in the old status map; see
[character fidelity validation](../implementation/character-fidelity-validation.md).
The earlier [status analysis](../implementation/status-block-validation.md) is
superseded for those fields. Consult
[progress validation](../implementation/progress-validation.md), and
[runtime validation](../implementation/retroarch-runtime-validation.md) for the
scope of evidence. Parser agreement alone cannot validate field semantics.

The [early-party runtime block](../implementation/early-party-runtime-validation.md)
adds converted Cyclone/Aura/Aura Whirl learning and use, bounded sword exchanges,
native controls and actual game-written return trips. Its saved post-learning
Crono/Marle fields, mapped equipment and technique state match the corresponding
native controls. The character behavior families were closed later by ROM parity and
the corpus state check ([M9](../implementation/character-parity-validation.md)).

The [permanent strength block](../implementation/character-boost-validation.md)
adds ordinary native Crono boost consumption, boosted/unboosted controls through
levels 3/4, weapon recomputation, both direct conversions and both actual
game-written returns. Its 32 normal-save/fresh-reload pairs cover both control
states and converted routes; boosted checkpoints retain the measured effect.
It adds no field or progression write ownership.

Both shipping modes use exact source ordinary counts in both directions, including
removing consumed items. Keep-destination-story retains template key items; the
campaign profiles carry the source's. Tech state transfers as one coupled unit
only with confirmed valid counts/masks/TP and representable character loadouts.
Opaque flag bits remain unchanged. Default active-party writes require the same unique
members in source and target; membership changes preserve the target with loss.
Inactive IDs `0x80..0x86` retain their native positions and low character identity.
Sparse target parties require matching native position metadata; unsupported
high-bit IDs remain unknown and prevent ordinary party writes.
Under `*.default`, story, location, and party availability follow the template; the
campaign profiles carry them from the source. Equal story counters alone do not
establish a matching checkpoint.

## Current default migration write set

The player-state profile `chrono_trigger.ds.default` owns:

- target slot checksum
- target slot save count
- target slot money
- target slot character-name buffers
- target slot Epoch-name buffer
- target slot active-party positions, only reordering the same unique members and preserving inactive bytes
- target slot character status fields for level, EXP/next-level distance, HP/MP, growth baselines, base/current stats, and equipment
- target slot ordinary inventory arrays through source-exact replacement; key items and each entry's opaque fourth byte remain preserved
- coupled learned-tech counts/masks, TP totals/countdowns, and magic access when all character loadouts are representable
- target slot timer + mirror

The public report root uses `moved`, `kept`, `losses`, `warnings` and `notes`.
The `technical` object retains planner diagnostics, including `outcome_summary`
and `mapped_fields`, for debugging. CLI slot numbers and public report slots are
one-based; technical planner indices can remain zero-based. Internal profile IDs
are ownership contracts, not player-selectable command options.

Default preservation boundaries:
- target slot current-map word (read mapping is confirmed; general travel/event coupling is unowned)
- target slot packed X/Y position (the checkpoint exceptions below do not enable arbitrary coordinates)

## Preserve-only set (`*.default` DS profiles)

The player-state profiles preserve these without attempting semantic edits; the
campaign profiles own several of them ([campaign story](#campaign-story-default)):

- DS header bytes
- other DS slots
- DS-only feature state (Arena, Lost Sanctum, Dimensional Vortex)
- unrelated tech-mask bits and unknown character flags
- key items and party availability/reserve slots
- story/event flags
- current-map word (read mapping confirmed; arbitrary travel/event transitions remain unsupported)
- save-mode byte `0x204A`
- X/Y position (DS field confirmed on read, but not written)
- unknown tail bytes
- `.dsv` footer metadata except what must change to reflect new raw payload size/wrapping

Player reports expose this through root `kept` and `losses`; `technical`
retains `preserved_target_features` and `blocked_field_groups` for diagnosis.

## Retired experiments

The conservative, source-inventory, fingerprint-bound and per-step story profiles
were retired on November 15, 2026. Campaign profiles supersede their write families;
`*.default` remains the player-state-only choice. Historical evidence pages remain.

## Campaign story (default)

`chrono_trigger.ds.campaign` and `chrono_trigger.snes.campaign` (the defaults since
October 17, 2026) extend the player-state profiles with source-exact ordinary inventory
and the `campaign_story` group (`planners/campaign_story.py`).

| State | Owner | Rule |
|---|---|---|
| Event buffer (SNES `0x603`, DS `0x228`, 512 B) | source | Every byte except `0x14C`, `0x1EC`, `0x1EE` and the DS-only bits `0x021..0x02B`, `0x1FA&09`, `0x1FB` (template-owned, except DS `1FB&0A` derives from shared Black Omen emergence `0CC&02` without a bound marker capture ([M42](../implementation/m42-dsgates-validation.md)), and DS `1FB=45` and cycle-start regions when source `1CF&10` is set and template `1FB&45 != 45`; absence of `1CF&10` proves nothing; [M13 rule](../implementation/ds-history-validation.md#snes-new-game-onto-ds-m13-fix), [event evidence](../../data/ds_only_event_bits.json)). Magic access `0x1E0` travels with the tech unit, which follows the story here |
| Location tuples | source | All three tuples. World saves may retain `0x2129&80` after a Vortex exit; SNES has no corresponding saved latch. DS output derives a clear latch on a different tile. World saves: DS world copies `0x2052..0x2055` = primary × 8, modes `0x204A/0x2050/0x2129` = `5/0/00` (last byte bit 0 follows source `1CF&10`). Save-point field saves: copies = the area's entrance × 8 (`saveconv/data/ds_world_entrances.json`; template's when unknown), modes `3/2/80` (End of Time `2/0/80`). Modes `0x204A/0x2050` and copies `0x2052..0x2055` are route residue on every save-point field map because fresh load overwrites them before dispatch; `0x2129` bit 7 is also route residue (an input-wait latch cleared before field scripts/input); bits 0–6 stay checked and bit 0 follows the source New Game+ bit `1CF&10` ([ROM trace](../../data/ds_field_route_residue.json)) |
| Roster, joined mask | source | The party planner's reorder-only writes are replaced |
| Bag arrangement (ordinary and key items) | source; SNES order → sidecar | DS category/list order carries to SNES; a bound SNES-origin order capture restores surviving ordinary and key items in their original order, then new items in returning DS order, with returning counts, membership and flags; applies to `*.default` too. No capture keeps existing behavior |
| Key items | source | DS template key-list bytes kept when ordered `(ID,count)` entries already equal the plan, ignoring holes; otherwise rewritten in source order (flags byte 0). Without a full-bag sidecar, SNES writes ordinary items in DS category/list order followed by source keys; a full capture restores their interleaving |
| DS join bytes `0xD5A 0xD5B 0x20AE 0x20AC 0x20AD` | derived | From each bit's writer in the DS ROM: names entered with joins (Marle `08`, Ayla `6F`, the Epoch `0x0EE&80`), Extras unlocks with joins; `0x20AE` bit 7 stays the template's, and for a New Game+ source (which restarts the joined mask) bits 0–6 too. Movie `0x20AC` ORs bits 3–7 after counters `3C`, `6F`, `87`, `8A`, `93`; high byte `0x20AD` ORs bit 0 from shared `EF&10` (first Epoch departure), bit 1 at counter `CF` (Ocean Palace); other bits stay the template's or merge captured history ([M42 census](../implementation/m42-small-validation.md), [rules](../implementation/campaign-differential-validation.md#derived-ds-bytes)) |
| DS script block `0x212A..0x2178`, engine bytes `0x43A/0x43B` | derived | 0 through `A2`, except the era bytes; later sources keep the template's. A bound sidecar restores DS-only area and Arena bytes exactly ([DS-only history](#ds-only-history)) |
| DS era bytes `0x2138 0x2166` | derived | From each bit's writer: era arrivals (`48`/`0x0A8&40`, `0C`, `33`, `6D`, `9F`), worlds reached by the minimap loader, and the scenes behind `0x199&04`, `0x0AF&20`, `0x1A3&80`; other bits 0 ([rules](../implementation/campaign-differential-validation.md#derived-ds-bytes)) |
| Blackbird stash (events `0x0BB..0x0C6`, DS `0x216D..0x2178`) | source, translated | Per-platform encodings mapped item by item once `0x0BA&81` is set; a stashed DS-only item becomes the SNES empty placeholder, a reported, sidecar-captured loss restored on return (to the stash, and to the DS bag when the gear was already given back on SNES) |
| Save count | source, clamped | DS stops at 99; larger SNES counts clamp with a reported, sidecar-captured loss |
| DS-only items and gear | source → sidecar (to SNES); template (to DS) | To SNES: left out of the bag, gear unequipped to the SNES placeholder with derived stats recomputed; each a reported, sidecar-captured loss restored on return. To DS: the template's DS-only bag and key items stay unless a bound source capture replaces a different count; missing captured keys fill a free campaign key entry, and DS-only gear the source's loadout replaces moves into the DS bag (`planners/displaced_gear.py`) |
| DS tech registry | derived | Re-derived from the written joined mask and tech state |
| Epoch and Dactyls (SNES `0x803..0x815`, DS `0x204C`/`0x204D`, `0x205E..0x2073`) | source | Copied field by field; a vehicle's position only while it is present; DS `0x205E` derived from the vehicle state ([Epoch state](../implementation/epoch-state-validation.md)) |
| DS-only history, opaque bytes | template, qualified cycle initialization | Opaque bytes unchanged; campaign initializes the DS cycle-reset regions only under the `1FB` rule above |
| Title New Game+ unlock (both directions) | template by default; opt-in `title_unlock`, file-level | Only `--unlock-new-game-plus` grants ownership: SNES raw `0x1FE2` (`00→FF`), DS absolute `0x7859` (`00→01`, settings `0x7828 + 0x31`) plus its recomputed settings checksum. Source proof: its own valid title gate, selected slot `1CF&10`, or selected DS slot `1FB&45 == 45`. Writers refuse every other file write. Already nonzero gates are preserved; the adventure clear count follows the DS-only history rule below, not this option. No proof: warning, conversion written without the unlock ([operator guide](../implementation/operator-guide.md#optional-title-new-game-unlock), [native evidence](../../data/ngplus_title_evidence.json)) |

Sources must be world saves or field saves made on a save point (`0x1CF&80`), at counters up to `D6`. A campaign world save must hold `0x1ED` at 0 and `0x1CF` at 0 apart from its New Game+ bit `0x10`; the prison countdown `0x197` is route residue and travels with the events. Evidence: [campaign differential](../implementation/campaign-differential-validation.md).

## DS-only history

Minimap discovery, the visited-area, music, tech-list, item and bestiary registries, the
Extras unlock and endings bits and the DS-only event bits have no SNES home. DS → SNES
captures them in the restoration sidecar; SNES → DS ORs a bound capture into the output
(group `ds_history`, every DS profile). DS-only progress (the Arena of the Ages monster and
the DS-only areas' script bytes) is captured the same way and restored exactly, with Arena
training times moved by the play time spent on SNES. The adventure clear count
(`D54..D55`) is captured, including zero, and restored exactly rather than OR-merged;
it neither sets nor clears the file-level New Game+ title gate. **An SNES source holding the
New Game+ latch `1CF&10` proves a finished game** (every DS profile, with or without a
sidecar, after restoration): the output ORs in what every DS ending sets (`0x20AF&80`,
`0x20B0&7F`, music list `0x20B2..0x20BA` = FF), the main-path movies and joins
(`0x20AC&F8`, `0x20AD&03`, `0x20AE&3F`) and a clear count of at least 1, or the bound
capture's count + 1 when its first-cycle slot had no completion (`1FB&45` clear); the
second-clear bits `0x20B0&80`, `0x20B1&7F` only when two clears are proven. The endings log
`0x20F6..0x20F8`, ending movies `0x20AC&06` and Magus's entry `0x20AE&40` stay the
destination's or the sidecar's; the player summary says so
([New Game+ return](../implementation/m43-ngplus-return-validation.md#finished-game-extras)). The minimap, area registry,
progress and DS-only events return only within one New Game+ cycle. A return that began
New Game+ on SNES after the capture still binds (after a capture taken in New Game+, a
lower play clock shows it); those captures are left out by
name and the campaign writes the New Game+ start values, even onto a marked template
([New Game+ return](../implementation/m43-ngplus-return-validation.md)). Without a sidecar
they stay the template's, except the campaign's qualified New Game+ cycle initialization
above. The cycle guard reads the planned marker before captured events merge. Rules and
evidence: [DS-only history](../implementation/ds-history-validation.md).

## DS → SNES boundary

`ds-to-snes` uses `chrono_trigger.snes.campaign` by default, which adds the
[campaign story](#campaign-story-default). Under `chrono_trigger.snes.default`
it transfers names, Epoch name, money, save count, party, time, and the
confirmed character subset above when representable. DS-only gear is unequipped
to the SNES placeholder, with current stats, attack, defense and max HP recomputed
from the remaining gear (`equipment_stats.py`; current HP is lowered to the new
max), and captured in the restoration sidecar. Other unrepresentable equipment
or EXP preserves the entire destination character. Shared ordinary inventory
replaces destination shared items; key items and unknown IDs remain from the
SNES template. Learned techs, TP, and magic access use the same coupled guards
as forward conversion. Under `snes.default`, story/location and party availability
stay preserved; the opt-in Cathedral and rescue profiles add only their guarded
transitions above. DS-only features are reported as losses and kept in the
restoration sidecar ([DS-only history](#ds-only-history)). `ds-to-snes-report` exposes planning separately.
See [reverse representability](../implementation/reverse-representability.md).

## Further validation

Active-ID and inactive-roster mapping have corpus, independent code traces and
native departure/reload evidence. Broader membership ownership still requires a
checkpoint contract. Name and inventory mappings are implemented; new cases need
focused native evidence rather than repeating their original discovery plans.

The [milestones](../../plans/project-completion.md) order current work. The
[character behavior matrix](../../data/character_behavior_matrix.json) records the
eleven behavior families, closed by M9. [Open questions](../implementation/open-questions-and-experiments.md)
track unresolved semantics; the [mismatch policy](../implementation/mismatch-policy.md)
defines exact, derived, preserved, lost, ambiguous and blocked outcomes.

M42 correction: a bound DS return owns the captured DS-only bag/equipment set;
re-equipped source slots keep the played gear and return captured pieces to the
bag, with capacity losses reported. No-sidecar conversions keep the template's
exclusive set. Campaign location admission checks the primary tuple against the
shared `000–1F7` range; stale secondary/tertiary tuples are refreshed before use; non-native DS timer overflow refuses campaign transfer (player-only profiles clamp). USA naming
keyboard symbols `/ ( ) = - + % #` are supported. See
[M42 validation](../implementation/m42-validation.md) for evidence and open work.

## Shared player preferences (M46)

Campaign and `*.default` both own SNES `590:67,591:FF` / DS
`D7E:67,D7F:FF,D80:03`: speeds, Active/Wait, cursor memories and window background.
Mode and memory enums invert; DS battle-memory selector is derived from its two
negative flags. Button assignments, gauge presentation, SNES sound/extra speed
flag, DS-only preferences and menu state stay destination-owned and are named
in the plan/report. No sidecar overwrites current destination-only preferences.
[Evidence and exclusions](../implementation/m46-options-validation.md).


M42 technique admission carries counts 0–8 independently of single-tech mask
bytes, warning on unusual pairs. Menu/battle mask consumers and learning count
consumers remain independent; no technique data is normalized on export.
DS bag order can change on return even onto the original template: the public
`gamefaqs22851_s1` reproduction changes 28 bag bytes with identical item quantities.
This is a cosmetic known difference; sidecars preserve DS-only quantities, not
full per-category ordering.

An unusual completed count of eight also requires the confirmed native maxed-tech
flag: SNES skips learning through this flag. Both Enhasa slots carry it; a missing,
clear or unconfirmed flag refuses technique transport rather than indexing a next tech.


## Story diagnostics and restoration ancestry


This section retains the stage-0 diagnostics contract for interpreting older evidence.
These diagnostics do not authorize campaign writes.

The internal report under `technical` has a `story` object. With the campaign profiles (the CLI defaults),
`stage` is `campaign` and `writes` lists every campaign-story write that changes a
byte: event, location, roster, joined-mask, DS key-list and DS-derived bytes.
Under `chrono_trigger.ds.default` and `chrono_trigger.snes.default`, story, keys,
roster and location come from the template. Their `story` object is stage 0 of the
[story-transport design](../research/story-transport-design.md#stages): its checks
are report-only, `writes` is `none (stage 0)` and it adds no plan writes. The story
report section does not change those profiles' output bytes.

For campaign story writes, each entry has `field`, slot
`offset`, event `index` (`null` for writes that are not event bytes), and the `template`
and `written` values. Reports written before October 17, 2026 by the
profiles name stages `1a` through `3b`. The checks below are unchanged.

- `world_save`: the per-platform world-save test for source and template. It
  requires a primary map in `0x1F0..0x1FF` and events `0x1CF`, `0x1ED` and
  `0x197` at 0; DS also needs `0x204A=5`, `0x2050=0` or `2`, `0x2129` equal to `0x00`
  or `0x01`, `0x80`, `0x81` (bit 7 can survive a Vortex exit) and
  `0x2052..0x2055` equal to the primary X×8, Y×8. `problems` names each failed
  condition. The join and the delta's record check apply the same test.
- `join`: whether source and template are story-equivalent (first hop). The
  `verdict` follows the design. The two saves must have equal events outside
  *admitted* history and pickup entries. They also need equal roster, joined
  mask, keys and primary tuple, and both must pass the world-save test. The
  template must hold no pickup bit the source lacks. A differing history byte that
  is only nominated therefore makes the pair `not_equivalent` at stage 0.
  `equivalent_modulo_nominated_history` repeats the check with nominated history
  set aside. It is informational only and never authorizes a write. `history`
  lists the differing history bytes a join would carry, each with its admission
  verdict.
- `delta`: computed when a bound sidecar carries a story ancestor
  (`governing_check: delta`).
  - `fork_check` compares the template's settled-slot hash with the recorded
    origin.
  - `story_counter` checks that event `0x000` did not fall.
  - `events` lists each index that differs from the ancestor, with its bits and
    admission verdict.
  - `fields_changed` names roster, keys or location fields that moved.
  - `verdict` is `no_change`, `admissible` or `rejected`, with `reasons`. As
    `verdict_rule` states, it applies the design's general return rule under the
    packaged admission table and no profile or stage scope. Under table version 10
    a stage-2a to 3b change (counter, Arris Dome, Proto Dome, Factory, End of
    Time arrival, Truce Canyon pillar, Jerky chain, Zenan Bridge, Heckran Cave,
    vortex, Spekkio or Medina arrival bits) can read `admissible` even when the
    active profile does not write it. The plan's writes and issues are
    authoritative for what is written.
  - `stage_1_scope` flags what the narrower stage 1 would forbid: a changed
    counter, roster, joined mask, keys or primary map, and non-history events.
    `within_scope` is true when none applies.

  Without an ancestor, `status` is `no_ancestor`. A sidecar story that is
  missing, malformed or undecodable gives `unreadable` and `rejected`; field
  restoration from that sidecar still proceeds.
- A bag the decoder cannot fully read leaves the key multiset unknown, so the
  join and delta report `keys are unknown` instead of comparing keys. This
  covers DS-only, duplicate or out-of-range items.

Admission verdicts come from the
[admission table](../../src/saveconv/data/story_admission_table.json): `admitted`,
`nominated` (census or static evidence only), `value_not_observed`, `held` (the
inferred prison bytes `0x190`, `0x191`, `0x199`), `scene` (never written) or
`unlisted`. Table version 10 has one pickup entry per chest record. It admits the
stage 1a bits (chests 9, 24, 28, 30, 109, 110, 111, 208, 235 and 246 and the
Truce Inn flags `0x144&04/08/10/20`), chest 119 (change S1 of the stage 2b
plan), the stage
2a entries `0x0A4&01`, `0x0A4&20`, `0x0A4&40` and
`0x0EC&01/20/40`, the stage 2b entries `0x148&0F`, `0x150&03`, `0x154&0F`
(values) and `0x150&04`, `0x150&08` (bitfields), the stage 2c bitfields
`0x0A6&01`, `0x0A9&1E`, `0x19A&01` and `0x19A&06`, the stage 2d story bitfields
`0x19A&40` (Melchior's hut), `0x1A3&02` (Heckran Cave entered),
`0x1AE&01/02/04/10/20/80` (Heckran Cave ambushes) and `0x1F0&01` (the vortex
after Heckran), the stage 3a entries
`0x0E1&02` (Spekkio's grant done, a story bitfield) and `0x1E0&7F` (magic
access, a story value observed at `00` and `47`, which only the tech plan
writes), the stage 2e story bitfields `0x199&80`, `0x19C&20` and `0x1A2&01`
(the Medina arrival), the stage 3b Factory and End of Time arrival entries
`0x058&05` (a story value: Factory entered `04`, Robo's console `01`),
`0x05C&20` (the B1 hatch), `0x0A8&40` (Gaspar's first talk) and `0x1D0&01/02`
(the password and the Power Core), and the story counter `0x000` as a value
entry observed at `0x33`, `0x34`, `0x37`, `0x3C`, `0x4C`, `0x4D`, `0x4E`,
`0x51`, `0x57` and `0x5A`. `0x0A4&04` and `0x0EC&04` are held; chest 31
(`0x004&80`), the Factory Crane Room console `0x058&20`, the inn tuple
`0x166..0x16C` and the two ambush bits no native save holds, `0x1AE&08` and
`0x1AE&40`, and Robo's Spekkio talk `0x0E2&01` stay nominated, as do the Factory
chests, which only the retired stage 3b arrive hop carried (change S3). The Factory
map-init toggles `0x058&18` and Crane Room toggles `0x05C&0F` are scene bytes,
never written, and a crane code `0x058&40` is unlisted. Events `0x1EC` (last battle lost) and `0x1EE`
(battle-result scratch) are not part of the story record: they are read as 0,
never compared and never written. Since change S2
([stage 2d plan](../research/story-stage2d-plan.md#event-0x14c-the-proto-dome-portal-counter))
the same holds for `0x14C`, the Proto Dome Portal touch counter: the template
keeps its own count, which only changes how many more touches its one-time
Power Tab needs.
The verdicts only describe what the retired story profiles would have accepted;
the campaign profiles do not consult the table, and the `delta` verdict applies no
stage scope, so an Arris Dome change reads `admissible`.

The SNES/DS writer writes a restoration file only when the conversion captures restorable values
or replaces an older sidecar. Its version 2 `story` object holds the output's story
record (the ancestor), the source's full record (the origin), the origin's
settled-slot hash and the writing `profile_id`. The hash covers the whole slot
except save count and timer, plus SNES `0x5AD` and the DS in-slot checksum, timer
mirror and battle RNG index `0xD57`.

Known limitation for all profiles: ancestor sidecars are not emitted on every
write. A conversion with no restorable captures writes no sidecar, so it leaves no
ancestor. Its return trip then reports only the join, and the delta stays
`no_ancestor`.



## Maintainer tools and removed guide material

The player guide no longer lists evidence-tool subcommands. `saveconv.research_cli`
retains inspection, snapshots, comparisons, crosswalks and fixture manifests;
its help is the executable inventory. Inspection exposes story counter, map,
world/field kind, New Game+, joined/active/reserve party, campaign admission and
ordinary/key/DS-only bag entries. Shared inventory uses SNES IDs for comparison.
Empty/invalid slots have null story/inventory. `exploration` and candidate windows
are heuristic triage, not write ownership or semantic proof.

`transport_validation` is an importable module for version-1 manifests with a
nonempty cases list. Cases specify id, direction, profile, source/template
(path, lowercase SHA-256, one-based slot), and expected ordinary counts indexed
by decimal SNES ID strings. Optional first-two-character tech expectations,
dual-group mask, strength contract and restoration file binding are checked;
ancestry is provenance, not gameplay proof. Paths resolve from the working
folder and raw fixtures remain private. See the actual
[manifest](../../data/default_profile_transport_cases.json),
[round-trip invariants](../implementation/roundtrip-invariants.md) and
[runtime reload validation](../implementation/runtime-reload-validation.md).
The September 30 tech-registry repins remain in their manifests' output revisions.

The release module aggregates transport and reload manifests. A missing payload
is unavailable; `complete` requires every case to pass. Exit status is nonzero
on failure, so exit 0 alone is insufficient. `unchecked_case_fields` and
`provenance_case_fields` distinguish unused fields from merely link-checked
ancestry. The [release scenario catalog](../implementation/release-scenarios.md)
records each manifest's claim; M48 removed retired freezes, not legacy inputs.

Expected byte diffs are selected-slot owned writes plus required checksums;
unselected slots remain exact. DS wrapper/footer remains unchanged unless
explicitly changing format. The optional title unlock owns SNES file `0x1FE2`
or DS `0x7859` plus the DS settings checksum at `0x7828`; other settings remain
unchanged. Native completion proof and settings-record guards are in
[title-unlock evidence](../implementation/title-unlock-validation.md).
Restoration per-entry statuses are `restored`, `played_value_kept`, `not_written`,
`unrepresentable`, or `unsupported_field`. See the
[restoration schema](../../schemas/conversion-sidecar.schema.json),
[DS history rules](../implementation/ds-history-validation.md) and
[partial round-trip rules](../implementation/roundtrip-invariants.md).
