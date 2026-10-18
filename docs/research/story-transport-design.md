# Story transport: boundary census and design proposal

[Research index](README.md) · [Mapping matrix](../overview/mapping-matrix.md) · [Census data](../../data/story_transport_census.json)

Status: research proposal, September 30, 2026. Offline only: no emulator was
run, no tracked source changed and no write ownership changed. The census
reads frozen native saves and records hashes and derived byte findings only.
Design B became the per-step story-history and story-crossing profiles (stages
1a–3b), retired on October 17, 2026 and replaced by the campaign profiles, which
carry the source's whole event buffer and are checked against native pairs
([record](../implementation/campaign-differential-validation.md)). The census,
story record and world-save test below still feed the campaign planner and the
stage-0 story report.

## Answers first

- **Census.** 13 matched native SNES/DS boundaries run from the 1000 A.D. fair
  to Arris Dome before the Guardian. 9 more pairs serve as duplicates or
  sanity checks. Across the 13, 76 event bytes differ in total, 0 to 12 per
  pair, at only 14 distinct indices. None is a platform encoding (class a).
  All 14 are route history or scene state (class b): 11 have a traced or
  recorded producer, and 3 are explained only by convergence. None is
  unexplained (class c). Roster, joined mask and keys agree in all 22 pairs.
  Two non-event differences are unexplained. One is the secondary Y at the
  Arris Dome field save. The other is an undecoded tail byte, DS `0x43F`,
  which diverges from its SNES counterpart from the prison office onward.
- **Alignment.** The buffers are index-aligned: SNES slot `0x603+i` holds the
  same event as DS slot `0x228+i`. The 10 transitions between shared
  boundaries change the same bytes to the same values. 5 match outright; the
  other 5 match once route-dependent history and scene bytes are set aside.
  No DS-only event byte appears through Arris Dome. DS-only state lives
  outside the buffer.
- **Recommendation.** Design B, a lineage-bound story delta. It is all or
  nothing and bound to the origin save by a fork check. Four guards come with
  it:
  - an admission table (index, mask, observed values) that native pairs
    nominate and traces or converted play confirm;
  - a first-hop "join" that equalizes history;
  - a per-platform world-save test;
  - value semantics for changed bytes.

  The join needs a story-equivalent save on the other platform, which most
  mid-game users do not have, so stages 1–3 serve New Game or matched starts.
  Design C is not a separate mechanism: it is B's first hop with a weaker base
  (stage 4). Design A cannot serve a real campaign.
  [Section 8](#8-review-follow-ups) records what an independent review
  changed.

## 1. The gap, restated with the census

Every shipped profile keeps events, keys, roster and location with the
template. A return trip therefore drops whatever story the player made on the
other platform. In the [2300 A.D. arrival block](../implementation/future-arrival-validation.md)
the only reverted byte was `0x1EE`. That byte is the proven battle-result
scratch that checkpoint fingerprints already mask, so no progress was lost
there. Real loss begins once the other platform crosses a boundary. The SNES
Arris Dome segment shows the scale. From the pre-Guardian save to the Bike Key
save, the counter moves `34 → 37` and events `0x01B`, `0x0A4`, `0x0EC` and
`0x1ED` change. The Bike Key (`D5` / `0x5006`) is gained and the party ends at
a field save point. A return through today's profiles reverts all of it.

## 2. Census

### Inputs

All saves are normal game-written native saves, decoded with the repository
adapters (`extract_slots` plus the selected-slot checksum). Paths and hashes
are in the census JSON.

| Boundary | Counter | SNES source | DS source | Differing event bytes |
|---|---|---|---|---:|
| Pre-fair 1000 A.D. world | `03` | fair-history baseline | fair-history native-pre-fair | 0 |
| Fair world, check-first order | `08` | fair-history-next | fair-history | 0 |
| Fair world, Silver Points cap | `08` | fair-resources | fair-resources | 6 |
| Lucca recruited, 600 A.D. world | `12` | early-arc | early-arc | 2 |
| Frog + organ, 600 A.D. world | `15` | early-arc | early-arc | 6 |
| Yakra, Queen, farewell, world | `1C` | early-arc | early-arc | 6 |
| Marle recovered, world | `21` | early-arc | early-arc | 6 |
| Returned to 1000 A.D., world | `27` | early-arc | early-arc | 7 |
| Prison cell before parcel | `2D` | early-arc | early-arc | 8 |
| Prison cell after parcel | `2D` | early-arc | early-arc | 9 |
| Prison office before Dragon Tank | `2E` | campaign `snes-01` | campaign `d02` | 12 |
| 2300 A.D. world, Bangor | `33` | campaign `s03` | campaign `d05` | 7 |
| Arris Dome save point, pre-Guardian | `34` | campaign `s04` | campaign `d06` | 7 |

The JSON also keeps the excluded pairs. These are behavior-block inputs and
second saves at the same boundaries; the older converted-descent rescue pair;
the original pre-Frog templates, which are counter-matched but at different
world positions; and a deliberately mismatched organ pair. The census flags
that pair's organ bit `0xFF&10` correctly as a boundary mismatch. Two SNES
boundaries are still unmatched:

- Arris Dome after the Bike Key (`s05`, counter `37`, save point).
- Robo joined (`s06`, counter `3C`). This save is on the 2300 A.D. world map
  at (114,52), with roster `00 03 02 82 01`, joined mask `F8` and the tail
  byte `0x832` changing `01 → 03`. It appeared at the end of this census.

### Every differing event byte at a matched boundary

| Event | Meaning | Class | Evidence |
|---|---|---|---|
| `0x002&02`, `0x004&01` | Two prison-area pickup bits. They are set before the office save on DS and between the two office saves on SNES | b history | Campaign logs record prison chest pickups on both platforms; the bits converge by the next boundary. Which bit belongs to which chest is not traced |
| `0x051` | Trial guilty tally (`01` vs `03`) | b history | [Fair history](../implementation/fair-history-validation.md) |
| `0x054`, `0x055` | Fair cat/lunch and Pendant/candy choices | b history | Fair history |
| `0x166`–`0x16C` (even) | Inn return tuple; the DS run rested at an inn | b history | Identical inn-script bytes on both ROMs ([inn tuple](../../data/early_arc_native_controls.json)) |
| `0x190`, `0x191`, `0x199` | Prison-escape state bits; differ at the office, identical after both runs explored the prison | b history (inferred) | Convergence only; meanings undecoded |
| `0x197` | Prison cell wait countdown | b scene | DS campaign log (counts 3 → 0) |
| `0x1EE` | Battle-result scratch | b scene | [Checkpoint mask provenance](../../data/cathedral_checkpoint_model.json) |

Class a (platform encoding inside the buffer): **0**. Class c (unexplained):
**0**. The three inferred bytes are the weakest classification. They are not
traced, and only their convergence explains the difference.

### Consecutive boundaries on each platform

Net event bytes changed between shared boundaries, excluding `0x1EE`.
Per-save steps are in the JSON.

| Step | SNES | DS |
|---|---:|---:|
| Lucca → organ | 2 | 6 (includes 4 inn-tuple bytes) |
| Organ → rescue | 4 | 4 (on both, `0x1CF` is set at an intermediate field save and cleared again) |
| Rescue → Marle | 1 | 1 |
| Marle → 1000 A.D. | 2 | 2 |
| 1000 A.D. → prison | 7 | 7 |
| Before → after parcel | 2 | 1 |
| Parcel → office | 8 | 10 |
| Office → office after grinding | 5 | 3 |
| Office → 2300 arrival | 9 | 9 |
| 2300 arrival → Arris pre-Guardian | 3 | 3 |
| Arris pre-Guardian → Bike Key (SNES only) | 5 | — |
| Bike Key → Robo joined, 2300 world (SNES only) | 7: counter `37→3C`, `0x00F&80`, `0x148/0x150/0x154` (new, undecoded), `0x1CF` and `0x1ED` cleared | — |

Story steps are small, 1 to 10 bytes. Across the 10 shared transitions the
same bytes change to the same values. Five transitions match outright. In
the other five, the differences are the inn visit, the tally value, chest
timing, the three prison bits and the countdown.

### Offline delta simulation

Each platform's native transition (start → end) was applied to the other
platform's native save at the start boundary, then compared with the other
platform's native save at the end (20 directional applications).

- Taking the played byte (**bytewise**): 11 of 20 reproduce the native
  counterpart exactly. The other 9 differ only in the travelling lineage's own
  history (inn tuple, tally, chests, prison bits) or the countdown.
- Merging changed bits (**bitwise**) produced one value no native save ever
  held: countdown `0x197` became `01`. Counters and tuples need value
  semantics, not bit merges.

### Outside the event buffer

- **Roster, joined mask, keys.** These are equal in all 22 pairs, and keys are
  equal after the `D0..E7 ↔ 5001..5018` mapping. The encodings are the same
  on both platforms.
- **Location tuples.** SNES uses `0x5F3/0x5F8/0x5FD` and DS uses
  `0x428/0x42E/0x434`. Both store primary, secondary and tertiary tuples with
  the same fields: map, X, Y, facing. The secondary X is equal in 15 of 19
  matched rows. In the other 4 rows, DS is SNES + 1: fair exits and Bangor
  Dome. It is therefore not a fixed platform offset. Both platforms derive it
  from the world scroll position plus `0x10`, and the source of the one-tile
  difference is not traced. The primary tile or facing at a save point also
  differs with the route. One difference is unexplained. At the Arris Dome
  field save, SNES secondary Y is `46` and DS is `0`. At that save, DS keeps
  the world entrance at `0x2052..0x2055` as X×8/Y×8 (56, 44).
- **DS world working copies.** At all 16 distinct DS world saves examined,
  `0x2052..0x2055` equals primary X×8, Y×8, with `0x204A=5`, `0x2050=0` and
  `0x2129=0`. At field saves, `0x204A=3` and `0x2052..0x2055` holds the world
  entrance.
- **Undecoded tails that change at story boundaries.** SNES `0x816..0x833`
  (RAM `7E2C7C`, from the save-region table at ROM `3FFA7B`) and DS
  `0x43A..0x45B` both change at the rescue, the return to 1000 A.D. and the
  office. SNES `0x818..0x819` equals DS `0x43E..0x43F` at every matched
  boundary through the prison (`00 01`, then `02 42`, then `00 42`). It
  **diverges from the office on**: DS `0x43F` changes `42 → 01` and SNES
  stays `42`. This is the second unexplained cross-platform difference, with
  the Arris secondary Y. The rest of the tails does not line up, and their
  meaning is unknown.
- **DS-only regions.** These are:
  - saved scene locals `0x28..0x227`. Only one of the 16 distinct DS world
    saves has all-zero locals. The other 15 keep 1 to 14 bytes left over from
    the last scene, with all hashes distinct. World saves do not reset the
    locals;
  - minimap discovery `0xD8A..0x2049`, which changes at almost every boundary;
  - music history and bestiary bitsets around `0x2082..0x2108`;
  - two undecoded bytes, `0x2138` and `0x2166`, which grow at the 2300 arrival.

  The SNES slot ends at `0x833`, so `0x834..0x9FF` is unused.
- **Scene bytes inside the buffer.** These are:
  - `0x0F3&08` (hall latch);
  - `0x197` (countdown);
  - `0x1CF&80`, which is set in field saves, clear in world saves and cleared
    by a native reload;
  - `0x1ED` (song latch);
  - `0x1EE` (battle scratch).

  The inn tuple `0x166..0x16C` holds a location but is classed as history,
  because it is written by an ordinary script and persists. Its merge type is
  value.

  All 17 SNES and 16 DS world saves examined have `0x1CF`, `0x1ED` and
  `0x197` at 0. Every field save has `0x1CF&80` set on both platforms.

### Limits of the census

- The census covers one route from the fair to Arris Dome. It includes no
  recruitment of a new member, no End of Time, no magic unlock, no Epoch and
  no DS-exclusive content.
- The public corpus has 1 late SNES slot against about 20 late DS slots. Its
  "DS-only bits" are a coverage artifact, so the question stays open for late
  content.
- Some meanings are undecoded: `0x05A`, `0x0A2`, `0x0A5`, `0x192`, `0x198`,
  `0x19B`, `0x0A4`, `0x0EC`, `0x01B`, `0x00E` and `0x01F`. Each changes
  identically on both platforms where both were observed. Identical change is
  evidence of alignment, not of meaning.

## 3. Is a same-index event copy sound?

Structurally, yes. The index mapping is exact. Static evidence supports it
independently:

- Identical script bytes address the inn tuple and the `0x52` balance on both
  ROMs.
- The `0x1D3` pickup was traced separately on each ROM.
- Magic access sits at event `0x1E0` on both.

"Event 53" was always index `0x53` in hex (`0x656 − 0x603 = 0x27B − 0x228`).

Semantically, a copy is sound only with four couplings:

1. **History must travel with inventory.** The bag is source-exact, so chest
   bits must also come from the source. The treasure audit found this by
   failure, with duplicate pickups.
2. **Scene bytes must match the location they belong to.** That means
   `0x1CF`, `0x1ED`, `0x197`, `0x0F3&08` and the DS locals, and on DS also
   `0x204A`, `0x2050`, `0x2052..0x2055` and `0x2129`.
3. **Out-of-buffer story must move together.** Roster, joined mask, keys,
   location tuples and possibly the undecoded tails all change at the same
   boundaries.
4. **Counters must move as values.** Bitwise merging fails for counters, as
   the simulation shows.

## 4. Candidate designs

| | A: per-boundary fingerprint profiles | B: lineage-bound story delta | C: whole-buffer copy between boundary-matched saves |
|---|---|---|---|
| Base for the write | Recorded reference families | Ancestor story record stored in the sidecar at export | The destination template |
| What moves | Hand-listed bits per boundary | Only bytes the player changed natively since export | All 512 bytes (plus location, roster, keys) |
| Real-campaign coverage | None outside the recorded files: every census pair differs by 2–12 history bytes, so an exact fingerprint rejects it | Any lineage-bound return whose changed indices are admitted | Any save at a recognized boundary |
| Fork or regression detection | Implicit (exact match) | Yes: the template must still equal the recorded origin | None: an older source silently regresses a newer template |
| Unknown template bytes | Bound | Untouched unless changed by play | Overwritten |
| Platform-only state | Bound | Always the platform's own latest save | Template's, possibly stale against the copied story |

### A: fingerprint-bound per-boundary profiles

- **Guards.** These are today's: exact source and target references,
  complete player-state transfer, named write list.
- **Failure modes.** The approach does not scale. A real player's chests,
  fair choices or inn visits break the fingerprint. Each boundary needs native
  references on both platforms and its own planner code. The user's repeated
  switching is a chain of arbitrary personal saves, so it never matches.
- **Acceptance.** The Cathedral and rescue protocol is repeated per boundary.
  A remains right only for one-off fixtures.

### B: story delta since a common ancestor

- **Guards.**
  - A sidecar binding (existing). It is extended with the full origin story
    record and an origin *settled-slot* hash. That hash covers the whole slot
    except save count, timer and SNES `0x5AD`.
  - Fork check. The template must match the origin settled-slot hash. Grinding,
    shopping or any story change on the origin after export therefore counts
    as a fork. A re-save-only sibling still passes, such as the switch chain's
    all-slots template, which differs only in save count, timer and `0x5AD`.
  - The source descends from the export: its lineage markers and story
    counter do not fall.
  - Both saves pass the per-platform world-save test (section 5).
  - Every changed index is admitted for the stage, by index, bit mask and
    observed values.
  - Exclusive with checkpoint, household, Silver Points and cat/candy
    ownership.
  - Complete, loss-free player-state plan (existing).
- **All or nothing.** If any story guard fails, the whole conversion is
  rejected. The profile never falls back to template-owned story with the
  source's exact bag. That combination recreates the duplicate-pickup defect
  of coupling 1. A user can still choose today's player-state-only profile
  explicitly.
- **Failure modes.**
  - Lost or foreign sidecar: rejected.
  - Play on the origin after export: rejected as a fork. The stored origin
    record makes a later three-way merge possible.
  - Undecoded tails or DS-only bitsets going stale relative to the carried
    story.
  - A changed index not yet admitted: rejected.
  - DS-only indices in late content (unknown).
- **Acceptance.** See section 5.

### C: whole-buffer copy between boundary-matched saves

- **Guards.** A boundary recognizer for source and template, a settled-save
  check and a "source not behind template" check.
- **Failure modes.**
  - A meaningful "boundary-matched" guard means the saves are story-equal, so
    copying moves only history. Progress needs unmatched boundaries.
  - With unmatched boundaries, C overwrites every unknown template byte.
  - Platform-only and scene state stay at the template's values for a
    different place in the story.
  - Nothing prevents a regression.
- **Use.** C is the right model only for the first hop, when no ancestor
  exists. There it is B with the template as base.

## 5. Recommendation: B, staged

### Mechanism

The **story record** is:

- the 512-byte event buffer;
- the three location tuples;
- the nine roster bytes and the joined mask;
- the mapped key multiset;
- on DS, the world working copies `0x2052..0x2055` and the mode bytes `0x204A`,
  `0x2050` and `0x2129`.

It excludes `0x1EE` and, since change S0 ([stage 2c plan](story-stage2c-plan.md#change-s0-exclude-0x1ec-separate-lands-before-2c)), `0x1EC` (last battle lost), since change S2 ([stage 2d plan](story-stage2d-plan.md#event-0x14c-the-proto-dome-portal-counter)) `0x14C` (the Proto Dome Portal touch counter), the DS locals and the DS minimap, music and bestiary
regions.

**World-save test.** This is derived from 17 SNES and 16 DS world saves, with
no exception:

- On SNES, the primary map is in `0x1F0..0x1FF` and events `0x1CF`, `0x1ED`
  and `0x197` are all 0.
- On DS, the same conditions hold, plus `0x204A=5`, `0x2050=0`, `0x2129=0`,
  and `0x2052..0x2055` equal to primary X×8, Y×8.

1. **Join (first hop).** The source and template must be *story-equivalent*:
   - equal event buffers outside admitted history entries;
   - equal roster, joined mask and keys;
   - an equal primary tuple;
   - both saves passing the world-save test.

   A recency check rejects the join when the template holds pickup bits the
   source lacks, because the template would then be ahead in that area. Choice
   and value history are alternatives, not progress, so they are exempt.

   The conversion then writes the source's admitted history values: chests,
   choices, tally, dialogue flags and the inn tuple. After the join, both
   lineages share one history. This generalizes what the checkpoint profiles
   already do for three pickup bits. On all three converter-written hops that
   exist (section 8), the join would write exactly `0x051`, `0x054`, `0x055`
   and `0x166..0x16C`. The template keeps its secondary and tertiary tuples,
   which the next field entry regenerates.

   **Who can join.** A real user rarely owns a native save on the other
   platform at the same boundary. Stages 1–3 therefore serve three kinds of
   campaign:
   - campaigns started on both platforms from New Game, or switched before the
     first divergence; the census pre-fair and check-first pairs have
     identical event buffers;
   - campaigns whose user made a matching save on each platform;
   - project fixtures.

   A real mid-game first hop needs stage 4.
2. **Export.** Every story-profile write emits a sidecar. It holds:
   - the story record exactly as written, as the ancestor;
   - the source's full story record, as the origin;
   - the origin settled-slot hash.

   The sidecar schema moves to version 2. Existing field restoration is
   unchanged.
3. **Return.** The returning source must bind to the sidecar (existing checks)
   and pass the fork check. The changed indices are
   `{i : source[i] ≠ ancestor[i]}`, minus excluded bytes. Every changed index
   must be admitted with that bit mask, and the played value must be one the
   entry has observed. Otherwise the conversion is rejected. The default merge
   is value: write the played byte. Bitwise merging is used only for entries
   admitted as independent bitfields, and only when the template byte also
   differs. After a join, that case does not arise. Roster, joined mask, keys
   and location move as whole fields when they changed.
4. **Admission table** (data, beside the census). Each entry holds:
   - index and bit mask;
   - merge type (value or bitfield);
   - class (story, history, pickup or scene);
   - the values observed;
   - evidence.

   Native census evidence only *nominates* an entry. An entry needs one of two
   things before it is admitted for writing:
   - a producer traced on both ROMs; or
   - a matched native transition plus a converted gameplay acceptance that
     exercises it.

   This breaks the circularity of admitting from the same data that motivated
   the design. The inferred prison bytes `0x190`, `0x191` and `0x199` stay
   unadmitted. Scene bytes are never written; the world-save test pins them
   to 0.
5. **Overlaps.** Magic access `0x1E0` must agree with the coupled tech plan, or
   the conversion is rejected. B is mutually exclusive with the household,
   Silver Points, cat/candy and checkpoint profiles; it subsumes their bytes
   only through admission.

### Stages

| Stage | Scope | Gate to enter the next stage |
|---|---|---|
| 0 | Report-only. Compute and print the join check, the delta and the admission verdicts for real conversions; emit ancestor sidecars; no story writes | Offline cases from the census chains and the converter-written hops reproduce their counterparts modulo history (sections 2 and 8) |
| 1 | History-only delta. Only history and pickup entries may change. Counter `0x000`, roster, joined mask, keys and the primary map must equal the ancestor. World saves only. Covers chests, NPC and dialogue flags, inn visits and fair or household history. Split by the [stage 1 plan](story-stage1-plan.md): 1a (implemented, opt-in `story_history_experimental` profiles) carries ten admitted chest bits and `0x144&04/08/10/20` by sidecar delta with a no-write first hop; 1b adds the join and the remaining entries | Gameplay: a chest opened and an NPC flag set on platform B survive the return with no duplicate pickup. A forked template, a field-save source, a foreign sidecar and an unadmitted change are each rejected |
| 2 | Boundary crossing at world saves. Story entries, roster, joined mask, keys, location tuples and DS world copies join the delta. Prerequisite: static decode of SNES `0x816..0x833`, DS `0x43A..0x45B`, `0x2138` and `0x2166`, or a native demonstration that leaving them stale is harmless. Split by the [stage 2 plan](story-stage2-plan.md): 2a (implemented, opt-in `story_crossing_experimental` profiles; gameplay gate passed, [validation](../implementation/story-crossing-validation.md)) carries the Bike Key boundary `0x33 → 0x37` in the 2300 A.D. window with roster and joined mask fixed; the [stage 2b plan](story-stage2b-plan.md) extends that window to Robo's join `0x37 → 0x3C` (implemented; gameplay gate passed, [validation](../implementation/story-crossing-2b-validation.md)), writing the recorded roster and joined mask on the join hop only; the Factory stays held. The [stage 2c plan](story-stage2c-plan.md) adds a second window to the same profiles (implemented; gameplay gate passed, [validation](../implementation/story-crossing-2c-validation.md)): Heckran to Zombor, `0x51 → 0x57 → 0x5A`, across the 1000 A.D. → 600 A.D. era change, with no key change and pinned story bits per counter | The repeated-switch protocol below |
| 3 | Save-point (field) saves: scene bytes, DS locals, the secondary-Y anomaly | Native field/world pairs at the same boundary; immediate reload before any map change |
| 4 | First hop without a story-equivalent template (C through the same admission table); DS-exclusive content; NG+ | Late matched pairs; DS-exclusive index audit |

### Gameplay acceptance for stage 2 (repeated switches)

Declare every expected story record before play, as the future-arrival block
did. Use the campaign agents' native saves as both inputs and comparison
controls.

1. Join SNES at the 2300 A.D. arrival onto the DS native arrival (SNES → DS).
   Make an immediate DS save, then a fresh reload.
2. On DS, play through the Guardian, the Seed and the Bike Key to a 2300 A.D.
   world save. Save and reload.
3. Convert DS → SNES by delta onto the SNES origin. Make an immediate save and
   a fresh reload with no movement.
4. Compare the result with the SNES native Bike Key save, modulo the
   pre-declared history.
5. On SNES:
   - re-enter Arris Dome and confirm there is no Guardian and no Doan replay;
   - confirm the Bike Key works at Lab 32;
   - play on to the world save after Robo joins.
6. Convert SNES → DS by delta onto the game-written DS save. Reload and check:
   - Robo is in the roster and the joined mask;
   - the DS minimap and bestiary are stale but cosmetic, as recorded.
7. Continue to the Factory, then make one more switch each way.

Negative controls on real files:

- a forked template, both by grinding on the origin and by a story change;
- a source below the export's lineage markers;
- a field-save source;
- a sidecar from another lineage;
- a changed unadmitted index;
- a magic-access disagreement with the tech plan.

## 6. Biggest risks

1. **Story outside the buffer.** The undecoded tails and DS `0x2138`/`0x2166`
   change at story boundaries. Leaving them with the template could break a
   later consumer silently. This is the assumption most likely to be wrong.
2. **Settledness of world saves.** The census shows scene bytes at 0 in world
   saves. That is observed only on this route, not proven for vehicles, the
   Epoch, the End of Time or scripted world events.
3. **Location caches.** The secondary and tertiary tuples are regenerated on
   field entry by traced producers. Consumers before that entry are not
   exhausted. The Arris secondary-Y difference shows DS and SNES can store
   different return data.
4. **DS-only event indices in late content.** Their absence is untested. B
   rejects unadmitted indices, which is safe but blocks progress until pairs
   exist.
5. **Forks and join reach in normal use.** A player who keeps playing the old
   save after exporting is rejected. The join precondition excludes most
   existing mid-game campaigns until stage 4. Both limits are correct
   behavior, but they need clear reporting.

## 7. Native boundaries that would most reduce uncertainty

1. **DS Arris Dome after the Bike Key**, plus a 2300 A.D. *world* save after it
   on both platforms. This pairs SNES `s05`, adds the first key gain, and
   gives the password bytes `0x0A4`/`0x0EC`. Stage 1–2 also need world saves,
   not save-point saves.
2. **DS Robo joined, 2300 A.D. world save**, to pair the new SNES `s06`. This
   is the first new member and joined-mask change (`E8 → F8`) in the window,
   with three new undecoded events and an SNES tail change.
3. **End of Time and Spekkio magic.** This overlaps the event buffer with tech
   ownership at `0x1E0` and adds a non-world hub location.
4. **Heckran / gate return to 1000 A.D. and 600 A.D. arrival / Zenan Bridge.**
   These are era switches with world saves.
5. **A field save and a world save at one boundary on each platform.** This
   isolates scene bytes and the secondary-Y anomaly.

## 8. Review follow-ups

An independent review of the first draft raised eight points. Each changed
the proposal or was checked offline:

1. **The fork guard hashed only the story record**, so grinding on the origin
   would be overwritten silently. Fixed: the sidecar now stores a settled-slot
   hash of the origin plus its full story record. A whole-slot hash would have
   rejected the switch chain's re-save-only sibling template; the census
   records that difference.
2. **Falling back to template story with an exact bag** recreates duplicate
   pickups. Fixed: the profile is all or nothing.
3. **The join precondition is rare for real users.** Stated explicitly under
   "Who can join", with the New Game route and stage 4.
4. **Stage 1 was too broad.** Narrowed: history and pickup entries only, with
   the counter `0x000` and all other story fields unchanged.
5. **Admission was partly circular and too coarse.** Entries are now index,
   mask and observed values. Census evidence only nominates. The inferred
   bytes stay unadmitted.
6. **World-save test, secondary X and DS locals.**
   - The world-save test is now defined per platform and holds on all 33
     world saves.
   - The secondary X is DS = SNES + 1 in 4 rows and equal in 15, so it is not
     a fixed offset. The exit producer that creates the difference is not
     traced.
   - DS locals are non-zero in 15 of 16 world saves, so stale-scene residue is
     the norm.
7. **The simulation used no converter-written ancestors.** Run on the three
   existing hops: both future-arrival directions and switch-chain leg 1. Each
   delta is empty apart from `0x1EE`. The predicted return equals the actual
   return and, where one exists, the native continuation. None of these hops
   crosses a boundary yet, so boundary crossing is still supported only by the
   native-chain simulation.
8. **Join recency and the inn tuple class.** A pickup-superset recency check
   was added. The inn tuple is now classed as history only.

Details are under `review_followups` in the
[census data](../../data/story_transport_census.json).
