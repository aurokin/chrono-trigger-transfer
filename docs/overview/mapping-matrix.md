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

SNES encoding is explicit (`--snes-version usa|japan`); omission assumes USA with
a warning. Japanese SFC non-ASCII names keep USA/EU DS target names with reported
loss and sidecar restoration. `--ds-version japan` enables same-language transfer.
Both name writers retain equal fallback spellings byte-for-byte and permit bound
sidecar originals to return into a different template. No new save offsets are owned.

## Experimental Steam boundary

Steam remains outside the registered CLI/browser profiles. The internal
[M38C early DS → Steam experiment](../implementation/steam-m38c-validation.md)
owns enumerated player/story/loader fields under a separate marker, only at
first-cycle counters `03..21`, with shared items, coherent gear/stats and bounded
names. Save-point inputs additionally require identical unowned locals; native
acceptance covers one world-save Cathedral continuation only. Local variables,
excluded event scratch, Arena script bytes, gaps and resource upper bytes remain
template-owned. Other slots and meta/common are never written by the direction.
General story/item identities, vehicles, late/NG+, reverse transport and Steam
sidecars remain provisional or unimplemented; the JSON record gives each limit.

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
| Weapons inventory | `0x000 + 0x100` flat arrays | `0x06FC`, 111 × 4B | Implemented | Identity crosswalk; template-aware merge implemented in the default migration profile |
| Armor inventory | same flat arrays | `0x08B8`, 50 × 4B | Implemented | Crosswalk confirmed; template-aware merge implemented in the default migration profile |
| Helmet inventory | same flat arrays | `0x0980`, 39 × 4B | Implemented | Crosswalk confirmed; template-aware merge implemented in the default migration profile |
| Accessories inventory | same flat arrays | `0x0A1C`, 59 × 4B | Implemented | Crosswalk confirmed; template-aware merge implemented in the default migration profile |
| Consumable items | IDs `0xBD..0xCF` in flat arrays | `0x0B08`, 43 × 4B; shared IDs `0x4001..0x4013` | Implemented | Default merge; opt-in exact source ordinary counts |
| Key items | IDs `0xD0..0xE7` in flat arrays | `0x0BB4`, 45 × 4B; shared IDs `0x5001..0x5018` | Implemented preservation | Includes barter materials; Pendant `D6` maps to `5007`; target key bytes preserved, except under the campaign profiles, which carry the source's key items; an equivalent ordered DS list keeps its holes and flags |
| Play time | `0x5E3` (6 clock counters + overflow flag) | `0x0D4C` (u32le seconds) | Implemented | DS mirror at `0x21E8`; sub-second precision lost; SNES caps at `99:59:59` |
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

Default forward ordinary inventory merging retains items absent from the source;
the campaign profiles use exact source ordinary
counts in both directions. These profiles retain template key items; the campaign profiles carry the source's. Tech state transfers as one coupled unit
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
- target slot ordinary inventory arrays through template-aware merge; key items and each entry's opaque fourth byte remain preserved
- coupled learned-tech counts/masks, TP totals/countdowns, and magic access when all character loadouts are representable
- target slot timer + mirror

Operator-facing reports should summarize that owned surface through
`outcome_summary.transferred`. The lower-level `mapped_fields` array is still
useful for debugging exact planner output, but it is no longer the first
surface users should read.

Compatibility profile IDs (the forward command defaults to the campaign profile):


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

Operator-facing reports should surface this through
`outcome_summary.preserved` and `outcome_summary.blocked`, then let diagnostics
drill into `preserved_target_features` and `blocked_field_groups` only when
needed.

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
| Location tuples | source | All three tuples. World saves: DS world copies `0x2052..0x2055` = primary × 8, modes `0x204A/0x2050/0x2129` = `5/0/00` (last byte bit 0 follows source `1CF&10`). Save-point field saves: copies = the area's entrance × 8 (`saveconv/data/ds_world_entrances.json`; template's when unknown), modes `3/2/80` (End of Time `2/0/80`). Modes `0x204A/0x2050` and copies `0x2052..0x2055` are route residue on every save-point field map because fresh load overwrites them before dispatch; `0x2129` bit 7 is also route residue (an input-wait latch cleared before field scripts/input); bits 0–6 stay checked and bit 0 follows the source New Game+ bit `1CF&10` ([ROM trace](../../data/ds_field_route_residue.json)) |
| Roster, joined mask | source | The party planner's reorder-only writes are replaced |
| Bag arrangement (ordinary and key items) | source; SNES order → sidecar | DS category/list order carries to SNES; a bound SNES-origin order capture restores surviving ordinary and key items in their original order, then new items in returning DS order, with returning counts, membership and flags; applies to `*.default` too. No capture keeps existing behavior |
| Key items | source | DS template key-list bytes kept when ordered `(ID,count)` entries already equal the plan, ignoring holes; otherwise rewritten in source order (flags byte 0). Without a full-bag sidecar, SNES writes ordinary items in DS category/list order followed by source keys; a full capture restores their interleaving |
| DS join bytes `0xD5A 0xD5B 0x20AE 0x20AC 0x20AD` | derived | From each bit's writer in the DS ROM: names entered with joins (Marle `08`, Ayla `6F`, the Epoch `0x0EE&80`), Extras unlocks with joins; `0x20AE` bit 7 stays the template's. Movie `0x20AC` ORs bits 3–7 after counters `3C`, `6F`, `87`, `8A`, `93`; high byte `0x20AD` ORs bit 0 from shared `EF&10` (first Epoch departure), bit 1 at counter `CF` (Ocean Palace); other bits stay the template's or merge captured history ([M42 census](../implementation/m42-small-validation.md), [rules](../implementation/campaign-differential-validation.md#derived-ds-bytes)) |
| DS script block `0x212A..0x2178`, engine bytes `0x43A/0x43B` | derived | 0 through `A2`, except the era bytes; later sources keep the template's. A bound sidecar restores DS-only area and Arena bytes exactly ([DS-only history](#ds-only-history)) |
| DS era bytes `0x2138 0x2166` | derived | From each bit's writer: era arrivals (`48`/`0x0A8&40`, `0C`, `33`, `6D`, `9F`), worlds reached by the minimap loader, and the scenes behind `0x199&04`, `0x0AF&20`, `0x1A3&80`; other bits 0 ([rules](../implementation/campaign-differential-validation.md#derived-ds-bytes)) |
| Blackbird stash (events `0x0BB..0x0C6`, DS `0x216D..0x2178`) | source, translated | Per-platform encodings mapped item by item once `0x0BA&81` is set; a stashed DS-only item becomes the SNES empty placeholder, a reported, sidecar-captured loss restored on return (to the stash, and to the DS bag when the gear was already given back on SNES) |
| Save count | source, clamped | DS stops at 99; larger SNES counts clamp with a reported, sidecar-captured loss |
| DS-only items and gear | source → sidecar (to SNES); template (to DS) | To SNES: left out of the bag, gear unequipped to the SNES placeholder with derived stats recomputed; each a reported, sidecar-captured loss restored on return. To DS: the template's DS-only bag and key items stay unless a bound source capture replaces a different count; missing captured keys fill a free campaign key entry, and DS-only gear the source's loadout replaces moves into the DS bag (`planners/displaced_gear.py`) |
| DS tech registry | derived | Re-derived from the written joined mask and tech state |
| Epoch and Dactyls (SNES `0x803..0x815`, DS `0x204C`/`0x204D`, `0x205E..0x2073`) | source | Copied field by field; a vehicle's position only while it is present; DS `0x205E` derived from the vehicle state ([Epoch state](../implementation/epoch-state-validation.md)) |
| DS-only history, opaque bytes | template, qualified cycle initialization | Opaque bytes unchanged; campaign initializes the DS cycle-reset regions only under the `1FB` rule above |
| Title New Game+ unlock (both directions) | template by default; opt-in `title_unlock`, file-level | Only `--unlock-new-game-plus` grants ownership: SNES raw `0x1FE2` (`00→FF`), DS absolute `0x7859` (`00→01`, settings `0x7828 + 0x31`) plus its recomputed settings checksum. Source proof: its own valid title gate, selected slot `1CF&10`, or selected DS slot `1FB&45 == 45`. Writers refuse every other file write. Already nonzero gates and adventure clear counts are preserved. No proof: warning, conversion written without the unlock ([operator guide](../implementation/operator-guide.md#optional-title-new-game-unlock), [native evidence](../../data/ngplus_title_evidence.json)) |

Sources must be world saves or field saves made on a save point (`0x1CF&80`), at counters up to `D6`. A campaign world save must hold `0x1ED` at 0 and `0x1CF` at 0 apart from its New Game+ bit `0x10`; the prison countdown `0x197` is route residue and travels with the events. Evidence: [campaign differential](../implementation/campaign-differential-validation.md).

## DS-only history

Minimap discovery, the visited-area, music, tech-list, item and bestiary registries, the
Extras unlock and endings bits and the DS-only event bits have no SNES home. DS → SNES
captures them in the restoration sidecar; SNES → DS ORs a bound capture into the output
(group `ds_history`, every DS profile). DS-only progress (the Arena of the Ages monster and
the DS-only areas' script bytes) is captured the same way and restored exactly, with Arena
training times moved by the play time spent on SNES. The adventure clear count
(`D54..D55`) is captured, including zero, and restored exactly rather than OR-merged;
it neither sets nor clears the file-level New Game+ title gate. The minimap, area registry and
progress return only within one New Game+ cycle. Without a sidecar they stay the
template's, except the campaign's qualified New Game+ cycle initialization above. The
cycle guard reads the planned marker before captured events merge. Rules and evidence:
[DS-only history](../implementation/ds-history-validation.md).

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
