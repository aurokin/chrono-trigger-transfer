> Historical record: `source_inventory` profiles were retired on November 15, 2026; the campaign profiles supersede them.

# DS-origin switch chain: six switches with the restoration sidecar — September 30, 2026

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md) · [Six-switch chain from SNES](switch-chain-validation.md)

This bounded block passed. It mirrors the [SNES-origin switch chain](switch-chain-validation.md)
but starts on DS. One save made six consecutive conversions,
DS → SNES → DS → SNES → DS → SNES → DS, so the legs were played on SNES, DS,
SNES, DS, SNES and DS. Each conversion read the previous leg's game-written,
frozen save. Each leg then made a normal save, a short play segment and a second
normal save, each reloaded in a fresh process.

The native DS save has full-width names, so this chain also exercised the
[restoration sidecar](sidecar-roundtrip-validation.md) over several hops. No
player state drifted across a conversion. Every DS → SNES hop wrote a sidecar,
and every SNES → DS hop read the preceding sidecar and restored all eight names
byte for byte. The only misses against the declared ledger were 16 HP of battle
damage to Lucca on two DS legs. No converter code or write ownership changed.
The [route record](../../data/ds_switch_chain_runtime_validation.json) lists
every leg, hash, sidecar, drift result and failed attempt. All runtime work used
the [runtime harness](runtime-harness.md) from a shell.

## Declared before play

The [static contract](../../data/ds_switch_chain_static_evidence.json) was
written before any conversion. The `declarations.log` in the block directory
records its hash and each leg's declaration, which was made before that leg's
segment.

- **Start and templates.** The start is the native DS 2300 A.D. world save
  (save count 17). It is the same file as the earlier blocks' DS template, and it
  is also this chain's DS template. The SNES template is the earlier blocks'
  all-slot template, copied unchanged.
- **Conversions.** Each conversion uses `uv run ct-convert` with the
  `source_inventory` profiles and the default `--sidecar auto`. The previous
  frozen save is copied into `conversions/`. Any sidecar the previous conversion
  wrote is copied beside it, where default discovery looks.
- **Sidecar expectation.** The DS names are full-width (`Ｃｒｏｎｏ` … `Ｍａｇｕｓ`,
  `Ｅｐｏｃｈ`). A dry run of the first hop showed eight captures, so no in-game
  rename was needed. Each DS → SNES hop (1, 3, 5) should write a sidecar with
  exactly those eight captures and no losses. Each SNES → DS hop (2, 4, 6) should
  bind that sidecar, restore all eight fields, capture nothing and write no
  sidecar. Gold, save count and time stay within SNES limits, and the bag holds
  no DS-only items.
- **Invariants after every leg.** The ledger is the same as the SNES-origin
  chain's. It covers seven character records, techniques, gold, save count, bag
  counts and keys. Names are ASCII on SNES legs and the native full-width text on
  DS legs.
- **DS-only state.** Every SNES → DS output takes unowned bytes from the DS
  template. DS-only slot bytes that a DS leg changes should therefore return to
  the template value at the next SNES → DS conversion. The sidecar does not cover
  them.
- **Segments.** Every leg fights the three-Crater and Meat Eater encounter in
  Lab 16 west. It gives +64 EXP and +4 TP to each active member, +48 EXP to the
  reserve Frog, +165 G and an Ether. Each leg also makes one purchase or item use:

| Leg | Played on | Segment |
|---|---|---|
| 1 | SNES | Encounter (Marle 5 → 6); buy a Tonic |
| 2 | DS | Encounter (Crono and Lucca 6 → 7); Ether on Crono |
| 3 | SNES | Encounter (Marle learns Aura, then Aura Whirl); Tonic on Lucca |
| 4 | DS | Encounter (Marle 6 → 7; Lucca learns Hypno Wave); buy a Potion |
| 5 | SNES | Encounter; Ether on Lucca |
| 6 | DS | Encounter (Crono 7 → 8; reserve Frog 7 → 8); Ether on Marle |

  Technique learning follows the
  [Marle-growth `tp_learning` rule](../../data/marle_growth_static_evidence.json),
  including its second subtraction of the award. The rule predicted Marle's
  countdown as 50 − 3 − 4 = 43. Frog's reserve countdown was declared as the full
  table value, without deducting the overflow, as the SNES-origin chain observed.
- **Time.** Whole seconds must be carried exactly. DS → SNES writes the frame
  byte as 0, and SNES → DS drops the frames.

## Results

- **No transport drift.** Each of the six conversions equals its source in
  every ledger field. Names and the Epoch name match each platform's declared
  text. Each immediate save equals its conversion, except that the save count
  is one higher.
- **Running ledger.** Legs 1, 2, 3 and 5 match their declarations exactly. On
  legs 4 and 6 (DS), Lucca took 16 HP of damage, falling from 138 to 122 and then
  to 106. Lucca was also hit on leg 2, but she levelled up there, so her HP was
  not predicted.
- **Growth and techniques.** All five level-ups matched the declared countdown,
  maximum HP and MP, stats, attack and defense.
  - Marle learned Aura on SNES with countdown 43. Aura Whirl set dual group 0
    bit 80.
  - Lucca learned Hypno Wave on DS with countdown 0.
  - Frog's reserve countdown became 400.
- **Sidecar across hops.**
  - Conversions 1, 3 and 5 each wrote `legN.srm.saveconv.sidecar.json` with
    eight captures and no losses. Its lineage holds the source's seconds, save
    count and EXP.
  - Conversions 2, 4 and 6 each discovered the copied sidecar and reported it
    `applied`, with eight `restored` entries. They captured nothing and wrote no
    sidecar. Each hop read only the preceding conversion's sidecar.
- **Names.** Every DS conversion and all six DS checkpoints hold name and Epoch
  bytes identical to the native DS save. Every SNES save holds the ASCII names.
- **DS-only state lost as declared.**
  - Each DS leg changed several unlabelled DS bytes outside the ledger: 0x124A,
    0x20A1, 0x20B5, 0x20FD and 0x2104. Byte 0x20FD lies next to the monster
    encyclopedia byte 0x20FA, but its meaning was not checked.
  - Leg 4's shop visit also changed 0x0D7C and 0x20BD.
  - Every one of these bytes was back at its template value after the next
    SNES → DS conversion. Leg 6's changes remain in the final save.
- **Time.** Whole seconds were exact at every conversion, and the clock never
  went backward. It ran from 7986 s to 8808 s, and the 12 played increments sum
  to the difference. Conversions 2, 4 and 6 dropped 47, 25 and 24 SNES frames
  (about 1.6 s).
- **Save count.** It rose from 17 to 29: one per game save. Each conversion
  carried it unchanged.
- **Expected template losses.**
  - Bag order alternated between the DS layout and the SNES template's key slots
    filled in DS order.
  - Event byte `0x1EE` went from `C1` to `17` on every leg and reverted at every
    conversion.
  - Every conversion restarted the party at (27,55).
- **Determinism.** Conversion 1 and its immediate save are byte-identical to
  the [2300 A.D. arrival](future-arrival-validation.md) block's direct DS → SNES
  output and immediate save. Re-running conversions 2, 4 and 6 with
  `--sidecar-in` reproduced the played bytes.
- **Checks.** All six conversions pass the offline checker
  ([cases](../../data/ds_switch_chain_transport_cases.json)). All six are
  byte-exact against the played files. The SNES → DS cases declare the previous
  conversion's sidecar, which the checker binds as `--sidecar-in` does; without
  it, those outputs differ only in the names, the Epoch name and the checksum. The
  [reload manifest](../../data/ds_switch_chain_reload_cases.json) has 12 fresh
  reloads and 6 initial loads. All
  [pass](../../data/ds_switch_chain_reload_validation.json): 180 of 189 regions
  are exact. Nine DS character regions differ only by the eight reviewed triples,
  copied from the SNES-origin chain.

Battle Mode was Wait throughout. On SNES the settings bytes confirm it. On DS
the Config screen in the leg 6 final reload confirms it; that session stopped
without saving.

Every conversion ran at commit `a1b96bf`. The leg 6 play sessions recorded
`bbfef4c`, which changed only data and research documents.

## Failed attempts

- Conversion 1: a zsh subscript error stopped `convert.sh` after the output was
  written. The script was fixed, and the check ran on the same output.
- Leg 1: the replayed shop route ended with the merchant's line still open. An
  A press closed it.
- Leg 2: the battle teardown stopped on a level-up message, and one more A press
  finished it. The first save right after `rt route` did not open the menu. Its
  presses moved the party one tile, and `rt freeze` refused the save. A separate
  X press then made the save. Later saves waited 60 frames after the route.
- Leg 6: the first X press showed only the field status display. A second press
  opened the menu.
- Legs 3 and 5: the first A press on the item did not open the target window.
  A second press did.

## Limits

- This covers one save family and one segment type at the 2300 A.D. arrival.
  The six switches ran in one order, starting on DS.
- Only name and Epoch captures were exercised. Sidecar restoration of DS gold,
  save count and time, and played-value precedence after a rename, were not
  played.
- DS-only slot bytes were lost at every round trip in this block. Their meanings
  are not established here. Since M8 the DS-only history regions travel in the
  sidecar and merge back ([DS-only history](ds-history-validation.md)); this chain
  was not replayed.
- Player-state profiles only. Events, location, keys and availability revert
  to the template at every conversion.
- Damage, drop probability and the reserve EXP and countdown rules are
  observations, not traced code.
- Raw saves, sidecars, captures and screenshots remain ignored under
  `local-data/`.
