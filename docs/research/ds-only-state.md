# DS-only state lost across SNES legs

[Research index](README.md) · [DS-origin switch chain](../implementation/ds-switch-chain-validation.md) · [Findings data](../../data/ds_only_state_findings.json)

Status: research finding, September 30, 2026, first made offline: chain saves
plus static analysis of the pinned US DS ROM (ARM9 and overlays 0, 9, 12, 16
and 18). The SNES ROM's enemy-name table names the bestiary identities. The
data file records offsets, values, hashes and 33 verified instruction or table
spans. It holds no payloads. Later the same day the tech-list registry was
implemented as an SNES → DS planner write and checked in game
([update](#tech-list-update)). The other regions had no write owner until the
October 17 update below.

**Update, October 17, 2026:** the recommendation below is implemented for every history
region, plus the Extras unlock and endings bits and the DS-only event bits; a static scan
confirmed the regions are only ever ORed in play, except that a New Game+ cycle clears the
minimap and area registry. See [DS-only history](../implementation/ds-history-validation.md).

**Update, November 21, 2026:** an SNES source in New Game+ now adds what every DS ending sets (`0x20AF&80`, `0x20B0&7F`, the music list) and the clear count; the endings bits stay template-owned ([finished-game Extras](../implementation/m43-ngplus-return-validation.md#finished-game-extras)).

## Answers first

In the [DS-origin chain](../implementation/ds-switch-chain-validation.md),
each DS leg changed DS-only slot bytes that the next SNES → DS conversion reset
to the template value. Every one of them now has a meaning:

| Slot byte | Change | Meaning | Class |
|---|---|---|---|
| `0x124A` | `00 → F0` every DS leg | Minimap discovery: map `0xD4` (Lab 16 west), record 101, column 4, rows 4–7 | Safe history |
| `0x20A1` | `10 → 50` (`→ 70` on leg 4) | Visited-area registry: bit 46 is map `0xD4`, bit 45 is map `0xD2` (leg 4's shop area) | Safe history |
| `0x20B5` | `00 → 02` every DS leg | Music-request history bit 25, which is request ID 51 | Safe history |
| `0x20FD` | `00 → 80` every DS leg | Bestiary: identity 39, Meat Eater | Coupled history; carry by OR |
| `0x2104` | `00 → 08` every DS leg | Bestiary: identity 91, Crater | Coupled history; carry by OR |
| `0x20BD` | `01 → 03` leg 4 | Tech-list registry bit 17: Lucca's Hypno Wave, learned on leg 4 | Coupled; derivable from learned techs |
| `0x0D7C` | `01 → 13` leg 4 | Last script-requested shop ID (`0x13`, Trann Dome merchant) | Transient; do not carry |

The chain record attributed leg 4's `0x20BD` to the shop visit. It is actually
the tech learned on that leg. The only other DS-leg changes outside the slot
are in a file-global block: bytes `0x7828/0x7829` (its checksum),
`0x7998` and `0x799C`. Their meaning is unknown, and they are outside slot
transport.

<a id="tech-list-update"></a>**Update, September 30, 2026: tech list confirmed, fixed and verified in game.**
The registry is the title-screen Extras **Dojo** list, which loads one save
file. Entry numbers are registry bits plus one, and "Techs learned" is
floor(100 × bits / 120).

- **Before.** Booting the previous conversion 6 showed Aura (009), Hypnowave
  (018) and Aura Whirl (dual 057) as `???`, at 5%. The in-game Techs menu still
  listed all three. A native save with those bits
  (`ko-growth-20260930/inputs/ds-native-start.sav`, 11 bits) named them, at 9%.
- **No self-repair.** The gap survived opening the Techs menu, a world-map save
  and a fresh reload. Leg 6's own battles and save had not restored it either.
  Statically, the setter's other callers are the learn and join paths, plus
  five overlay 9 calls for bits 111–115 gated on item-registry entries
  (probably the Rock triples; inferred). A newly learned tech re-registers that
  character's singles or that dual group.
- **Fix.** Whenever SNES → DS conversion transports tech state, it now ORs the
  derived bits into the template's registry (`planners/tech_registry.py`).
  Across the 23 native DS census saves, the derived set equals the stored
  registry.
- **After.** The branch's converter reconverted leg 6 (output SHA-256
  `7c3226ca…`, equal to the repinned case). That output names all three at 7%,
  which is the native rule for its 9 bits.

Screenshot paths and hashes are in the findings file under
`tech_list_runtime_check`. The sessions are under ignored
`local-data/runtime-probe/ds-techlist-20260930/`.

**Recommendation.** Extend the sidecar for the history bitsets with a monotone
OR, and derive the tech-list registry from the transported tech masks. Do not
carry the shop ID or the file-global block. The guard and its limits are
[below](#recommendation).

## How each byte was identified

The serializer at `0x0202CCA0` builds the slot from the game object
(`0x02072088`). Each byte was mapped back to its game-object field, and then
that field's producer and consumer were traced. Bits are `1 << (i & 7)` in
byte `i >> 3` unless stated otherwise.

- **Minimap (`0x124A`).** The serializer bulk-copies `game+0x11B6` to slot
  `0xD8A` for `0x12C0` bytes. The overlay 16 record selector counts records
  through its per-map table at `0x0219EFB4`. Rerunning that count gives map
  `0x77` → record 48, the binding already
  [recorded](../../data/post_marle_minimap_evidence.json), and map `0xD4` →
  record 101 at slot `0x1246`. `0x124A` is column 4 of that record. The leg 2
  and leg 6 final saves hold map `0xD4` in their secondary and tertiary
  location tuples after the Lab 16 encounter. The name Lab 16 west comes from
  the route, not from a ROM name table.
- **Area registry (`0x20A1`).** The serializer copies 16 bytes from
  `game+0x2476` to slot `0x209C`. The overlay 16 map-setup routine
  (`cFieldMenu`/`cWorldMenu`) scans a 121-row (bit, map) table at
  `0x0219E6E0`. When a row's map is the current map and its bit is clear, it
  calls setter `0x0202CC50`. Three rows have extra gates. Bit 46 is map
  `0xD4` and bit 45 is map `0xD2`. A menu consumer enumerates the bits per era
  using ranges `0, 21, 44, 63, 75, 82, 91, 98`. New-game init sets exactly the
  first bit of each range. Showing it as a per-era area list is inferred.
- **Music history (`0x20B5`).** This is byte 3 of the
  [9-byte request history](../../data/post_marle_history_bitsets.json). Table
  index 25 holds request ID 51. `0xD58` holds 51 at the leg 2 and leg 6 final
  saves, which agrees that this route requested track 51. The song title is
  not identified.
- **Bestiary (`0x20FD`, `0x2104`).** These are bytes 4 and 11 of the bitset
  at `game+0x24D3` (slot `0x20F9`): bit 39 and bit 91. The dispatcher sends
  both identities to the ordinary one-bit setter. In the SNES enemy-name
  table at ROM `0x0C6500`, with 11 bytes per entry, index 39 is Meat Eater and
  index 91 is Crater. Every leg's encounter was three Craters and a Meat
  Eater. It is still open whether registration happens on encounter or on
  defeat.
- **Tech-list registry (`0x20BD`).** The structured copy's 15-byte field at
  `game+0x2495` (slot `0x20BB`) has setter `0x0202DE24`. The learned-tech
  setters (`0x0202C6F0..0x0202C798`) tail-call producers with these rules:
  - Single tech bit `j` of character `c`, counted from the MSB, sets bit
    `8c + j`, but only if the character is joined.
  - Dual group `g` sets bits `56 + 3g + j`.
  - Triple group `g` sets bit `101 + g`.
  - Joining a party member also registers that member's techs and four
    equipped items.

  Bit 17 is Lucca's second tech, Hypno Wave, which she learned on leg 4. The
  template's registry matches exactly what this rule gives for its joined
  members. The readers sit in overlay 9 (the `cOmake*` Extras screens) and were
  located by call site only.
- **Shop ID (`0x0D7C`).** The serializer copies a `0x22`-byte menu/config
  block from `game+0x1194` to slot `0xD5C`. The overlay 0 menu-request handler
  stores request type 7's argument byte at `+0x20` and selects menu mode
  `0xC`. Mode `0xC`'s object (overlay 12) copies that byte once at init and
  uses it to index 40-byte item rows at `0x02157664`. Row `0x13` lists Tonic
  and Potion. Leg 4 bought a Potion from the Trann Dome merchant.
- **File-global block.** The ARM9 backup table lists a fifth block at
  `0x7828`. It is `0x7D8` bytes long, has its own byte-sum checksum and is
  signed 「クロノトリガー秘密のセーブデータ」. In each DS leg's final save
  (not its immediate save), `0x7998` went `000FD42C → 000FD458` and `0x799C`
  went `02270CE4 → 02270C54`. The second value looks like a main-RAM address.
  Across 346 local DS files only five value pairs occur. That suggests a
  session or environment value rather than player history, but this is
  inferred.

## Classification

- **Safe history: minimap, area registry, music history.** These have no SNES
  equivalent. Each bit is keyed by a fixed ROM-table index (map, area or
  request), so a SNES leg cannot change what a captured bit means.
- **Coupled history: the bestiary.** Enemies met on SNES legs ought to appear,
  but the SNES records nothing to derive them from. Carrying the captured bits
  is still safe and strictly better than today. The same unrecoverable gap
  applies to the safe history sets above: maps explored and music heard on
  SNES legs go unrecorded. It is a missed update, never a contradiction.
- **Coupled and derivable: the tech-list registry.** The converter already
  transports learned techs, but nothing updates this registry, and the chain
  left it inconsistent:
  - Marle learned Aura and Aura Whirl on SNES leg 3. Conversion 4 and every
    later DS save hold those learned bits, but registry bits 8 and 56 are
    clear.
  - Conversion 6 cleared Hypno Wave's registry bit while Lucca still knows the
    tech.

  The game's own producer rule recomputes these bits from the output's
  learned masks and joined mask.
- **Transient: the shop ID.** It is rewritten before every read. Losing it
  has no effect.
- **Unknown: the file-global block.** Slot transport keeps the template file's
  global bytes by design. It is not a sidecar candidate.

Not covered here: scene locals, event `0x1EE`, location tuples, `D57/D58` and
the world working copies. The DS legs changed these too, but they belong to
story, location or scene ownership. The 44-byte item registry
(`0x20CA..0x20F5`) did not change in this chain. It is probably coupled to
items gained on SNES legs in the same way as the tech registry (inferred).

## Recommendation

Extend the sidecar, but not through the current restoration path.
`apply_sidecar_restoration` never adds a write: it only replaces the values of
writes the plan already owns. None of these regions has an owning write, so
they need a new planner-owned write family, a DS history merge, with its own
capability profile and report entries.

| Region | Slot range | Return-trip value |
|---|---|---|
| Minimap discovery | `0xD8A..0x2049` | template OR captured |
| Area registry | `0x209C..0x20AB` | template OR captured |
| Music-request history | `0x20B2..0x20BA` | template OR captured |
| Tech-list registry | `0x20BB..0x20C9` | template OR captured OR derived from output tech state |
| Bestiary | `0x20F9..0x2128` | template OR captured |

Guard:

- **When it applies.** SNES → DS only, and only when the sidecar binds
  through the existing game, platform, exported-slot and lineage checks.
  Without a bound sidecar, behaviour stays as it is now. The exception is the
  tech-registry derivation, which needs no sidecar.
- **Capture.** At DS → SNES, capture the raw region bytes from the DS source.
  No played-value check is needed on return, because every key is a fixed
  ROM-table index and the SNES leg cannot write these bytes.
- **Merge.** Use OR, never replacement. OR keeps everything the template
  contributes today and adds the player's own bits, so the set only grows.
  Replacing the bytes would drop newer bits when the template is a later save
  of the same playthrough.
- **Precondition for the minimap.** Before owning the whole minimap buffer,
  confirm statically that every writer to `game+0x11B6..0x2475` only ORs bits.
  Only the map `0x77` record path is traced.
- **Leave alone.** The structured copy's unlabelled scalars (`0x20AC..0x20B1`,
  `0x20F6..0x20F8`), the shop ID, scene locals, location and the file-global
  block stay template-owned.

A no-code alternative already exists: use the latest DS save of the same
playthrough as the SNES → DS template. Unowned bytes come from the template,
so every bitset carries. The chain deliberately reused the native start. The
tech-registry inconsistency remains either way.

## Limits

- One chain and one route: 2300 A.D., Lab 16 west and the Trann Dome
  merchant. Each changed bit rests on one leg type.
- The map names are inferred from the route and the location tuples. The
  title of request 51 and the timing of bestiary registration are not
  established.
- No setter has exhaustive caller coverage. The overlay 9 registry readers are
  located by call site only.
- This research merged and played back no history bitset; only the tech-list
  derivation was implemented and checked in game. The merge landed on
  October 17, 2026 ([DS-only history](../implementation/ds-history-validation.md));
  playing DS-only content after a round trip is milestone M14.
- The builder, `local-data/runtime-probe/ds-only-state-20260930/build_findings.py`,
  and its disassembly helpers stay under ignored `local-data/`. They need the
  local ROMs. The builder's hand-written text predates the tech-list update,
  which was edited into the tracked findings file directly
  (`tech_list_runtime_check`, `scope`, `limits`).
