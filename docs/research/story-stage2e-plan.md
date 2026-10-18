# Story transport stage 2e: the End of Time and Medina in one window

[Research index](README.md) · [Evidence data](../../data/story_stage2e_admission_evidence.json) · [Stage 3 plan](story-stage3-plan.md) · [Stage 2d plan](story-stage2d-plan.md) · [3a gate](../implementation/story-crossing-3a-validation.md) · [2d gate](../implementation/story-crossing-2d-validation.md) · [Design](story-transport-design.md#stages)

Retired on October 17, 2026 (M7): the story-crossing profiles of stage 2e were
replaced by the campaign profiles, which convert every available recorded input.

Status: implemented (23c5bd7); the gameplay gate passed on October 3, 2026
([validation](../implementation/story-crossing-2e-validation.md)). The plan text below
was written offline: No emulator was run, no tracked
source changed and no write ownership changed. It follows the
[stage 3](story-stage3-plan.md) and [stage 2d](story-stage2d-plan.md) plans in
structure, evidence standard and guard style. Methods:

- **Native diffs.** Same-lineage pairs of an End of Time save-point save and a
  Medina world save, diffed byte by byte across the whole slot.
- **Reload evidence.** Every DS reload case in `data/*reload_cases.json` that
  captured the locals at boot, 304 distinct boots in all.
- **The prototype.** A scratch patch puts the proposed window into today's
  converter in-process. It runs `ct-convert` on played and synthetic saves,
  and it re-runs all 50 recorded story-crossing transport cases.
- **Scratch tools.** They live in
  `local-data/runtime-probe/story-stage2e-plan-20261003/` (ignored).

Revision after review, October 3, 2026:

- **Gate order.** A cheap DS boot of the prototype's End of Time → world
  output (S0-0) now comes first, and the native D-4E (S0-4) is required.
- **Location owner.** Both `return_failures` (L1′) and `crossing_plan` now
  decide location ownership by the source's kind. Keying it on
  `window.field` alone would keep the template's location on every 2d
  world→world hop.
- **`0x1CF` and L2.** The prototype now uses the planned mechanism, a skip
  set limited to the field→world shape and the change `80 → 00`. L2 checks
  the plan's writes applied to the template, not the merged events. Outputs
  and verdicts are unchanged, and L2 rejects a missing write.
- **PA.** It is described as a played source with a stand-in ancestor.
- **New hops.** Only `4E` and `51` are admitted. A field→world hop to `57`/`5A`
  gets a named ban until a leg covers it.
- **Reverse case.** The argument cites every guard it rests on. An End of
  Time save at `0x4E` or later gets a named ban.
- **Magic.** A new test checks that a world→world `0x1E0` change still
  rejects.
- **Names.** The location-kind guard is renamed LK. The `continuation
  blocked` report finding is decided: fix it in 2e.

Implementation, October 3, 2026: the code of [section 3](#3-the-minimal-2e-rule)
is implemented, with admission table version 9. `WINDOW_2E` replaces the 2d and
3a windows; `save_point_of` returns the save point only on its map; location
ownership follows the source's kind in `return_failures` and `crossing_plan`;
`location_owned_events` drops `0x1CF` from the delta only on the field→world
shape and only for `80 → 00`; L2 (`leave_failures`) checks the crossed plan's
writes; W3 exempts `0x2129` on save-point records only; the three LK bans are
named. The implementation reproduces the prototype's PA and PB outputs byte for
byte (PB is the output step 0 boots) and every recorded transport output. The
controls of [section 5](#5-gameplay-gate-2e) run as synthetic unit tests with
their full reason sets (X9 by removing the latch write). Besides 2d N7 and 3a
N11, three synthetic control reason sets changed with the merge: 2d N5 (D3′ no
longer names `0x1E0`), 2d N11 with a door entry (clearing the now-admitted
`0x199&80` is a D6 failure) and 3a N1 (L1 reads the source's map, and W13 pins
magic access at `0x4E`). The report fix applies to executed SNES→DS runs; a dry
run, which has no output, still compares the source band with the template's.
Review fixes: every 2d story mask is pinned clear at `4C`/`4D` (W11), so a
save-point return still refuses later story bits as the 3a window did; the
report's general-rule `delta` leaves the location-owned latch out of `events`;
L2 also checks that the written tuples are the source's. Step 0 passed
([below](#step-0-result-october-3)); the gameplay legs ran later (status above).

## Answers first

- **Problem.** A 3a lineage cannot continue past the End of Time.
  - **The return.** The template and ancestor stand on the End of Time save
    point at `0x4D`. The source stands on the 1000 A.D. world at `0x4E`.
  - **Today's converter** rejects it for four reasons, and for no other:
    - W2 `crosses story-crossing windows: ancestor 3a, source 2d`;
    - D5 on `0x199&80`, `0x19C&20` and `0x1A2&01`;
    - D5 `0x1CF&80 is a scene byte and is never written`.

    This was run on the played DS save N11-src, onto the SNES `a3-imm` with
    the K1 sidecar. N11-src descends from `legA-4D`, not from K1-return, so
    the K1 ancestor is a stand-in with the same story record.
- **Location-kind verdict.** A save-point template **can** be turned into a
  world save. Same-lineage native pairs (DS `legA-4D → N11-src` and
  `D-EoT → D-pre`; SNES `S-EoT → S-pre`) differ, outside story bits and
  bookkeeping, only in:
  - the three tuples;
  - `0x1CF`;
  - DS `0x204A`, `0x2129` and the world copies `0x2052..0x2055`;
  - DS locals;
  - DS `0x2082`, the world song byte;
  - DS `0x209D`, one area-registry bit.

  On SNES, only the tuples and `0x1CF` differ. Applying the candidate write set
  to the End of Time template leaves, against the native Medina save, only:
  - the locals (6 bytes);
  - `0x2082`;
  - `0x209D`;
  - bookkeeping.

  Stage 2c already leaves those classes with the template.
  - **Must be written.** The tuples (source), the DS copies (primary × 8,
    which the existing writer already covers), `0x1CF = 00`, and the DS mode
    bytes `0x204A`/`0x2050`/`0x2129` = `5`/`0`/`00`.
  - **Not written.** The DS locals. In 274 of 274 world-save boots, the
    loader restored the saved locals verbatim. Native world saves carry
    residue from the last field map, including the same indices
    (`0x016`, `0x024`, `0x026`).
- **The reverse direction cannot arise in minimal 2e.** That is a save-point
  source onto a world template. Every save-point pair (`4C`, `4D`) lies below
  every world pair (`4E`..`5A`). A world ancestor with a save-point source is
  therefore a counter regression, or a source at the End of Time at `≥ 0x4E`,
  which is not a pair. The reverse first becomes reachable when 2b merges in
  (`0x3C` world → End of Time). It would then need the DS field bytes
  synthesized, and probe P0d (stale save-point locals) never ran. It stays
  out. The argument also rests on three existing guards (section 2):
  - "template location differs from the ancestor";
  - the fork check D2;
  - an anchor's join, which needs the source and template at one place.
- **Minimal 2e rule.** Merge 3a and 2d into one window, and leave 2b alone.
  - **Pairs.** (`4C`, `4D`) on the End of Time save point, (`4E`, `51`) on
    `0x1F0`, (`57`, `5A`) on `0x1F1`. No counter has two kinds, so a
    record's kind is just whether its map is the save point's.
  - **Location by kinds.** All three records on the save point: template-owned
    (3a). Source on a world pair: source-owned, as in 2d.
  - **New field→world hop.** A save-point ancestor and template with a world
    source also writes `0x1CF = 00` and the DS mode bytes. `0x1CF` becomes
    location-owned on that hop only.
  - **New entries.** Admission table version 9 admits `0x199&80`, `0x19C&20`
    and `0x1A2&01`, pinned clear at `4C`/`4D`.
  - **New ban.** An ancestor below `0x4D` with a world source (the grant and
    leaving in one conversion) rejects with a named ban.
  - **New bans.** A field→world hop that reaches `57`/`5A` (600 A.D.), until
    a leg covers it. An End of Time save at `0x4E` or later.
  - **New hops.** `4D` End of Time → `4E`/`51` world, in both directions.
- **Prototype.** The new hop passes both ways and writes exactly the
  declared bytes. Its continuation hops write an empty story delta. All 50
  recorded story-crossing transport cases still give byte-identical outputs.
  Every control rejects, including L2 when the `0x1CF` write is removed and
  a world→world `0x1E0` change.
- **Gate.** Step 0 first boots the prototype's DS End of Time → world output
  (S0-0, the cheapest test of the riskiest assumption). It then boots the
  never-booted 3a continuation outputs K1 and K3, and records native Medina
  world saves on both platforms from S-4D and D-4D. Leg E has DS play to
  Medina and return to SNES. Leg F has SNES play to Medina and return to DS.
  Each then chains on to Heckran at `0x51`.
- **Most likely wrong:** that the End of Time template's leftover DS field
  state is harmless on a 1000 A.D. world boot. That state is the locals,
  `0x2082 = 00` and `0xD58`.

## 1. Moving the location between kinds

### Same-lineage native pairs

"Field" is the End of Time save point `0x1D0` (24,22) at `0x4D`. "World" is
the first Medina world save at `0x4E`. Full diffs are in the
[evidence data](../../data/story_stage2e_admission_evidence.json)
(`native_pairs`).

| Pair | Platform | Events | Tuples | DS bytes outside the events |
|---|---|---|---|---|
| `legA-4D` → N11-src (3a Leg A lineage) | DS | counter 4D→4E, `0x199` +80, `0x19C` +20, `0x1A2` +01, `0x1CF` 80→00 | all three, as described below the table | `0x204A` 2→5, `0x2129` 80→00, copies (432,192)→(928,384), locals (6 bytes), `0x2082` 00→3C, `0x209D` 00→10, bookkeeping |
| `D-EoT` (`d13`) → D-pre (2d step 0) | DS | the same five | the same, primary (85,57) | the same, copies →(680,456), `0x2082` 00→01 |
| `S-EoT` (`s12`) → S-pre (2d step 0, after a route detour) | SNES | the same five, plus the detour's route bits | the same | none (SNES `0x5AE` song, RNG, battle cursor and route bytes only) |
| `D-EoT` → N4-source (2300 A.D. at `0x4D`) | DS | `0x1CF` 80→00 (`0x14C` excluded) | all three | `0x204A`, `0x2129`, copies, locals, `0x2082` |

- **Tuples.**
  - **Before.** At the End of Time: primary (`0x1D0`,24,22,f), secondary
    (`0x1D1`,5,15,0) and tertiary (`0x1D0`,31,16,1).
  - **After.** At the Medina world save, on both platforms and both lineages:
    primary (`0x1F0`,x,y,f), secondary (`0x024`,11,12,0) and tertiary
    (`0x024`,7,4,1), the Medina Portal map.
- **What stays equal.** `0x2050` (0 on both), the rest of the DS world struct
  `0x204A..0x209B`, the minimap, music history, bestiary, tech and item
  registries, `0x2138`/`0x2166` and `0x43A`/`0x43B`.

### What each byte is, and who must supply it

| Byte(s) | End of Time save point | Medina world save | On a field→world return |
|---|---|---|---|
| Three tuples | save point, Spekkio's room, entry | world tile, Medina Portal ×2 | **Written** from the source (2d writer) |
| `0x1CF&80` | `80` (save-point latch) | `00` | **Written** `00` by the location writer. The delta skips it (location-owned on this hop) |
| `0x1ED`, `0x197` | `00` | `00` | Unchanged; the record tests pin both kinds |
| DS `0x2052..0x2055` | (54,24)×8, last world entry | primary × 8 | **Written** primary × 8 (the existing `_location_writes`) |
| DS `0x204A` | `2` | `5` | **Written** `5` |
| DS `0x2050` | `0` | `0` | **Written** `0` (a no-op at the End of Time; explicit) |
| DS `0x2129` | `80` (`00` after a Shelter elsewhere) | `00` (census), `01` (corpus) | **Written** `00` |
| DS locals `0x28..0x227` | save-point object coords and facing (`0x012`/`0x014`/`0x016`), party IDs (`0x024`/`0x026`) | last field map's residue (`0x012 = 0B`, `0x014 = 0B`, `0x1FE = 03` after Medina) | **Template-owned** (residue), as in 2c and 2d |
| DS `0x2082` | `00` | current world song | **Template-owned**. Its only reader is the music controller, and the world song selector runs first (2c trace, inferred) |
| DS `0x209D` | Medina's area bit clear | set | **Template-owned** discovery history; a missed update, never a contradiction ([DS-only state](ds-only-state.md)) |
| DS `0xD58` / SNES `0x5AE` | field song `3E` | `3C` | **Template-owned**. `0x1ED = 0`, so the world does not read it (2c) |
| DS `0x2138` | `07` | `07` | Pinned by W3; no write |

**The locals question.** The plan leaves the template's End of Time locals in a
world save. The evidence covers 304 distinct DS reload boots that captured
locals:

- **World saves (274 boots).** None showed a locals difference at boot. The
  loader restores the saved locals verbatim, and nothing on the world map
  rewrites them before the capture. 261 of the 274 hold non-zero residue,
  among them saves with `0x016`, `0x024` and `0x026` set (for example
  `cat-candy-ds-return-s3-trial` on `0x1F0`). So a 1000 A.D. world save with
  last-field residue is the native norm. The End of Time residue is one more
  instance of that class.
- **Field saves (30 boots).** 9 cleared residue to 0 at boot. Field maps
  also appear to replace the locals on entry: the End of Time locals were
  gone after the Proto Dome Portal in `D-EoT → N4-source` (one pair, so
  inferred). If so, the first field map the player enters discards the End
  of Time residue.
- **Not shown.** No world save holding End of Time save-point residue has
  booted, and the world-map scripts' reads of locals are not traced. The gate
  checks it (Leg F).

**Whether the existing world writer covers it.** Partly:

- `crossing_plan → _location_writes` writes the three tuples and, on DS
  output, the copies as primary × 8.
- It does not write `0x204A`, `0x2050`, `0x2129` or `0x1CF`, because 2b/2d
  templates are already world saves. Those four writes are new.

**Simulation.** The candidate write set was applied to the End of Time
template and diffed against the native Medina save on the same lineage
(`simulate.py`). The DS residual was:

- the locals (6 bytes);
- `0x2082`;
- `0x209D`;
- the checksum, save count, timer and `0xD58`.

The SNES residual (`S-EoT → S-pre`) held only the detour's route bytes,
`0x5AE`, the RNG and the battle cursor.

### Verdict

A save-point template's field state can become a world save's. The write set
is:

- the tuples;
- the copies;
- `0x1CF`;
- `0x204A`, `0x2050` and `0x2129`.

The rest stays template-owned, in classes earlier gates already leave with
the template: the locals, the world song, discovery history and the field
song. The new risk is the End of Time locals and `0x2082 = 00` on a world
boot (risk 1).

## 2. The reverse direction

| Case | Reachable in minimal 2e? | What it would need |
|---|---|---|
| World source onto a save-point template (DS→SNES or SNES→DS) | **Yes**: the new hop | Section 1 |
| Save-point source onto a world template | **No.** A world ancestor sits at `≥ 0x4E` and a save-point source at `4C`/`4D`, so the counter falls (`story counter fell …`). A source at the End of Time at `≥ 0x4E` is not a pair (W2). Mixed ancestor and template kinds are blocked by "template location differs from the ancestor", and a moved template by D2 (fork). An anchor needs the source and template at one place (A1 join). Prototype X2b: an End of Time save at `0x4E` rejects with the world-save test, W2, L1 and the named ban `not supported in the 2e window: a save at the End of Time save point after Medina (counter 0x4E or later). Convert a world-map save instead, or use a default profile` | See below |
| World template and world source across the End of Time (`0x3C` → `0x4E`) | No: 2b stays a separate window | The full merge (2f): Factory, R-Series and arrival entries, plus world saves at `0x42`/`0x45` |

**What the reverse would need, when 2b merges.**

- **The SNES side is simple:** the tuples and `0x1CF = 80`.
- **The DS side must synthesize:**
  - `0x204A = 2`, `0x2050 = 0` and `0x2129 = 80`;
  - copies equal to the last world entry tile. At the End of Time before any
    pillar trip this is (54,24), the R-Series drop (inferred), and a SNES
    source cannot supply it in general;
  - save-point locals (`0x012`/`0x014`/`0x016` and the party IDs
    `0x022..0x026`). Field reloads clear stray residue, but no reload has
    shown that these refill from stale values. Probe P0d of the 3a plan,
    which would show it, never ran.

  So the reverse needs P0d, or a native End of Time boot with world-residue
  locals, first.

## 3. The minimal 2e rule

### Window

| Choice | Decision |
|---|---|
| Merge | **3a ∪ 2d** into one window, `WINDOW_2E` (stage `"2e"`), replacing both. `WINDOWS = (WINDOW_2B, WINDOW_2E)` |
| 2b | **Not merged.** The `0x3C → 0x4C` gap needs Factory, R-Series and arrival entries and world saves at `0x42`/`0x45` that no one has. It does not serve the continuity need. The stage-3 plan's "merge 2b, 3a and 2d" becomes two steps: 2e now, 2f for 2b |
| Pairs | (`4C`, `0x1D0`), (`4D`, `0x1D0`), (`4E`, `0x1F0`), (`51`, `0x1F0`), (`57`, `0x1F1`), (`5A`, `0x1F1`) |
| Pair kind | A save-point pair when the map is `field.map_id` (`0x1D0`), otherwise a world pair. `save_point_of(record)` still requires the record's (counter, map) to be a pair, and then returns the save point only for records on that map. An End of Time record at `0x4E` therefore takes the world-save test (X2). One counter, one kind, so `pairs: Mapping[int, int]` stays as it is |
| Story masks | 2d's ∪ 3a's ∪ `0x199&80`, `0x19C&20`, `0x1A2&01` |
| Pins (W11) | 2d's at `4E`..`5A`; at `4C`/`4D`, 3a's (`0x0A8&40`, `0x150&0F = 0C`) plus every story mask the window carries from Medina on **clear**: the three Medina bits, `0x0A6&01`, `0x0A9&1E`, `0x19A&47`, `0x1A3&02`, `0x1AE&B7` and `0x1F0&01` (review fix: without these pins a save-point return could carry them) |
| Magic (W13/W14) | `4C`: `0x1E0&7F = 00`, `0x0E1&02 = 00`. `≥ 4D`: `0x1E0&41 = 41`, `0x0E1&02 = 02` (2d's map with 3a's two counters) |
| W3 | `0x2138 = 07`; `0x2129` exempt on save-point records only (pinned `00` on world records, as 2d) |
| Keys, roster, joined mask | Unchanged (no gain; D3′ as both windows) |
| `tech_owns_magic` | True (the window spans `0x4D`), so the delta never writes `0x1E0` and the output reads the tech plan's write. World-only hops keep W5 |

### Location ownership by the kinds of (ancestor, source, template)

| Kinds | Hop | Location | Extra writes |
|---|---|---|---|
| field, field, field | 3a: `4C → 4C/4D`, `4D → 4D` | Template-owned | none |
| world, world, world | 2d: `4E..5A → 4E..5A` | Source-owned: tuples, DS copies | none |
| **field, world, field** | **`4D → 4E/51`** | **Source-owned:** tuples, DS copies | **`0x1CF = 00`; DS `0x204A`/`0x2050`/`0x2129` = `5`/`0`/`00`** (the world values in `DS_MODE_BYTES`) |
| field, world, field with ancestor `< 0x4D` | `4C → world` | — | **Rejected: the leave ban** |
| field, world, field with source `> 0x51` | `4D → 57/5A` | — | **Rejected: the era ban**, until a leg covers it |
| any other mix | not reachable in 2e (counter, W2, or "template location differs from the ancestor") | — | — |

**Why the leave ban.** Without it, the prototype accepts the played
`4C → 4E` hop (X1-noban): O1 moves the grant, and the location moves too. The
two units have been gated separately, never together. The ban keeps 2e to
gated compositions. The fallback is a save at the End of Time save point
after the grant. Allowing the hop is the first extension, with its own leg.

**Ownership is decided by the source's kind in both places.** Today
`return_failures` (L1′) and `crossing_plan` both test `window.field is not
None`. In the merged window that would keep the template's location, and
write no tuples, on every 2d world→world hop. Both must test whether the
source stands on the save point. The prototype does, and the 50 recorded
cases prove it.

### Writes on a field→world return

- **Events (delta).**
  - The counter, by value.
  - `0x199&80`, `0x19C&20` and `0x1A2&01`.
  - Any admitted 2d bits the source set, such as `0x19A&40` or, on a `→ 51`
    hop, the cave bits and `0x1F0&01`. A `→ 57/5A` hop is banned for now.
  - Never `0x1E0` or `0x1CF`.
- **Location (`crossing_plan`).**
  - The three source tuples.
  - On DS output, the copies as primary × 8.
  - Event `0x1CF = 00`.
  - On DS output, `0x204A = 5`, `0x2050 = 0` and `0x2129 = 00`.
- **Template-owned.**
  - The DS locals, `0x2082`, area registry, minimap, music history,
    bestiary and `0xD58`.
  - SNES `0x5AE`.
  - The battle cursor and `0x14C`.
- **Tech plan.** W5 holds (`0x1E0` is equal on all three records at `4D+`).

### Admitted entries (admission table version 9)

| Entry | Merge | Observed | Window scope | Producers (both ROMs, identical; 2d trace) | Route |
|---|---|---|---|---|---|
| `0x199&80` | bitfield (story) | `00`, `80` | 2e | `0x1A1` Medina Portal obj0 fn0, gate-arrival branch | Native `4D → 4E` on both platforms, two DS lineages and one SNES |
| `0x19C&20` | bitfield (story) | `00`, `20` | 2e | Position trigger over the Imps' house exit (mandatory to leave); also an imp talk | As above |
| `0x1A2&01` | bitfield (story) | `00`, `01` | 2e | The same trigger | As above |
| `0x1CF&80` | — | — | — | — | **Stays `scene`/`never`** for the delta. The method text names the location writer as its only writer, on a field→world return |

### Guards

All 2d and 3a guards carry over, keyed by window `2e`. W5′, G1, G2, M1, M3
and O1 stay keyed on the Spekkio boundary. Changes:

| # | Mode | Check | Rejection reason |
|---|---|---|---|
| W2 | both | The 2e pairs | unchanged texts, stage `2e` |
| G3′ / world-save test | both | The test of each record's kind (`save_point_of` per map) | unchanged |
| LK | delta | Location kinds (above). The leave ban: a field ancestor and template with a world source and an ancestor below `0x4D` | `not supported in the 2e window: Spekkio's grant and leaving the End of Time in one conversion. Convert a save made at the End of Time save point after the grant first, or use a default profile` |
| LK | delta | The era ban: the same shape with a source above `0x51` | `not supported in the 2e window: leaving the End of Time and reaching 600 A.D. in one conversion. Convert a world save made in 1000 A.D. first, or use a default profile` |
| LK | delta | A source on the End of Time map at `0x4E` or later | `not supported in the 2e window: a save at the End of Time save point after Medina (counter 0x4E or later). Convert a world-map save instead, or use a default profile` |
| L1′ | delta | The output's map is the template's only when the source stands on the save point; otherwise the source's | as 2d |
| **L2** | delta | **New, defensive.** On a field→world return, apply the plan's story and crossing writes to the template slot and run the world-save test on the result: map `0x1F0..0x1FF`, `0x1CF`/`0x1ED`/`0x197 = 0`, and on DS the copies (primary × 8) and modes `5`/`0`/`00`. It runs on the writes, not on the merged events, because the skip set makes the merge give `0x1CF = 00` even with no location write | `planned output fails the world-save test: …` |
| D3′, D4, D5 | delta | 2e masks and table v9. `0x1CF` is dropped from the hop's changed events only on the field→world shape and only when it changes `80 → 00` (location-owned). Any other `0x1CF` change still rejects as a scene byte | as 2d/3a, stage `2e` |
| W11 | both | Medina bits clear at `4C`/`4D`, set at `≥ 4E` (two-way); every other 2d story mask clear at `4C`/`4D` | `story bits and counter disagree: …` |

**Two-way rules in 2e:**

- Kind ⇔ field bytes on every record: G3′ at `4C`/`4D`, the world-save test
  at `≥ 4E`, and L2 on the output.
- Medina bits ⇔ counter (W11).
- Magic ⇔ counter (W13/W14).
- `0x2138&01 = 0x0A8&40` (W3 pins `07`).

### Files

| File | Change |
|---|---|
| `planners/story_crossing.py` | `WINDOW_2E` (stage `"2e"`) replaces `WINDOW_2D` and `WINDOW_3A`; `Window.stage` adds `"2e"`; `save_point_of` returns the field only on its map (still requiring a pair); a `location_owned_events(ancestor, source)` → `{0x1CF}` on the field→world shape with `80 → 00`; `return_failures` (L1′ by the source's kind, the three LK bans) and `crossing_plan` (location ownership by the source's kind, plus the four field→world writes); L2 on the crossed plan's writes; W3 exempts `0x2129` per record kind; `LEAVE_BAN`; `stage_warning` and `report_stage` fallback for `"2e"` |
| `planners/story_history.py` | `scope_failure`/`_delta_failures`/`_delta_plan` skip `location_owned_events` |
| `story_report.py`, `schemas/conversion-report.schema.json` | `StoryStage`/enum add `"2e"` |
| `src/saveconv/data/story_admission_table.json`, `story_admission.py` | Version 9 (entries above; method names `0x1CF`'s writer) |
| `core/policies/capability_profiles.py`, `docs/implementation/operator-guide.md`, `docs/overview/mapping-matrix.md`, `AGENTS.md` (project state), `data/release_scenarios.json` | Name the 2e window, its new hop and the leave ban |
| `template_compatibility.py` / report | **Finding, decided: fix in 2e.** On the SNES→DS field→world prototype return, the report shows `template_compatibility: incompatible` (End of Time band against the source's 1000 A.D. band). Its outcome line reads `continuation blocked`, while the conversion succeeds. When a story-crossing return owns the location, the band check compares the source band with the output band, and the template band is reported as replaced by the crossing. Report-only; one test |

### Tests

1. **Kinds.** `save_point_of` gives the End of Time for `4C`/`4D` records on
   `0x1D0` and nothing for 2e world records. Every 2b record keeps its test.
2. **Field→world writes, both platforms.** Exactly the events, `0x1CF = 00`,
   the tuples and, on DS, the copies and `5`/`0`/`00`. A whole-slot diff
   against the template shows nothing else (prototype PA, PB).
3. **K1.** `4C` ancestor with a world source: the leave ban as the full reason
   set (X1).
4. **L2.** With the `0x1CF` write removed, both directions reject with
   `planned output fails the world-save test: event 0x1CF is 0x80, not 0`
   (prototype L2-neg). A wrong DS mode or copy write rejects too.
5. **Magic on world→world hops.** `tech_owns_magic` is now true for 2d hops,
   so D3′ no longer names a `0x1E0&7F` change, and the planned-output W13
   reads the tech plan's value. A world→world return whose source gains a
   member's grant must still reject. In the prototype (W-frog: the 2d Leg A
   source plus Frog's bit) it rejects on the player guard, W5a, D5
   `0x1E0&7F value 0x57 was never observed natively` and W5.
6. **The bans.** The era ban (X57) and the End of Time ban (X2b), each with
   its full reason set.
7. **The controls below**, each with its full reason set.
8. **Unchanged verdicts.** Every 2b/2d/3a crossing test keeps its verdict and
   writes; stage labels change `2d`/`3a` → `2e`. Two reason sets change (see
   below).
9. **Local data** (skipped when absent):
   - the 50 recorded story-crossing transport cases give byte-identical
     outputs;
   - PA (N11-src with the K1 sidecar onto `a3-imm`) passes.

**Changed reason sets (prototype):**

- **2d N7** (`0x1E0 = 00` at `4E`) loses D3′ `story events 0x1E0` and the
  planned-output W13. The planned output now reads the tech plan's `0x1E0`,
  which keeps the template's `47`. It still rejects on the player guard, W13
  on the source, W5a and W5.
- **3a N11** becomes the leave ban alone.

## 4. Prototype

`proto/proto2e.py` patches the following into today's converter:

- the window, table v9 and the kinds;
- L1′ and crossing-plan ownership by the source's kind;
- the three LK bans;
- the field→world writes;
- the `0x1CF` skip set (the planned mechanism: changed events minus `0x1CF`,
  on the field→world shape with `80 → 00` only);
- L2 on the plan's writes.

A first run substituted the source's `0x1CF` into the ancestor and had no
L2. The rerun with the planned mechanism gave byte-identical PA and PB
outputs and the same verdicts. The only change is in X5, the stage 1a
profile, which now also lists `0x1CF` because the crossing skip does not
apply there.

**Prototype gap:** W3 exempts `0x2129` on every 2e record.

| Run | Inputs | Result |
|---|---|---|
| Regression | All 50 cases of `data/story_crossing*_transport_cases.json` (2a/2b, 2c, 2d, 3a) | **50/50 byte-identical** outputs (also 50/50 unpatched) |
| PA (DS→SNES) | Played source N11-src (`f13fbc7e`, Medina world (116,48)) with a **stand-in ancestor**: the K1 sidecar onto `a3-imm` (`cdc43dcf`). N11-src descends from `legA-4D`, not from K1-return (never booted); their story records are equal, and the lineage markers pass | Passes, stage `2e`. Writes `0x000` 4D→4E, `0x199` 2E→AE, `0x19C` 00→20, `0x1A2` 00→01, `0x1CF` 80→00 and the three tuples. Whole-slot diff against the template: those bytes plus the ordinary timer |
| PB (SNES→DS) | Synthetic SNES Medina save from K3-return (`PB-src`, (85,57)) + K3 sidecar onto `b3-imm` (`dcbb1b7b`) | Passes. Adds copies (680,456), `0x204A` 2→5, `0x2050` 0→0, `0x2129` 80→00. Whole-slot diff against the template: exactly those bytes and the checksum. Against native N11-src: the locals, `0x2082`, `0x209D`, the tile, and the Leg B lineage's own differences |
| KA, KB | Each output re-converted back onto its source with its new sidecar | Empty story delta (tuples rewritten equal) |
| X1 | Played N11-src + A1 anchor sidecar (`4C`) onto B7p2 | Exactly the leave ban. Without it (X1-noban) the hop passes |
| X2b | Synthetic End of Time save at `0x4E` (from K1-return) + K1 sidecar | World-save test (6 problems); W2 `outside the story-crossing windows: source counter 0x4E on map 0x1D0`; L1; the End of Time ban |
| X57 | N11-src set to `0x57` on (`0x1F1`,31,56) with the 2c and cave bits | The era ban only |
| L2-neg | PA and PB with the `0x1CF` write removed | `planned output fails the world-save test: event 0x1CF is 0x80, not 0`, both directions |
| W-frog | 2d Leg A return source + `0x1E0&10` (Frog), A1 sidecar onto S-pre-all | Player guard; W5a; D5 `0x1E0&7F value 0x57 was never observed natively`; W5 |
| X3 | PB-src without `0x199&80` (door entry) | W11 on the source and the output; Medina door ban |
| X4 | `b3-imm` with `0x2050 = 2` as template | G3′ `template fails the save-point test: DS 0x2050 is 2, not 0`; D2 fork |
| X5 | PA with `snes.story_history_experimental` | Template world-save test; D3 `outside stage 1a: counter, primary map, story events 0x000, 0x199, 0x19C, 0x1A2, 0x1CF` |
| X6 | N11-src at counter `0x4D` (Medina bits cleared) | W2 `source counter 0x4D on map 0x1F0`; D3′ `0x1CF` scene; L1 |
| X7 | N11-src with `0x0A6&02` | Bangor ban; D3′/D5 `0x0A6` |
| X8 | PB onto `b3-imm` with one inventory byte changed | D2 fork |

## 5. Gameplay gate (2e)

**General rules.** These are the 3a/2d rules:

- declarations before play;
- an immediate save and a fresh reload after each conversion;
- `--sidecar-in`, and returns onto the recorded origin;
- Wait mode;
- one emulator at a time.

The gate tile is (85,57) on `0x1F0`, the Heckran Cave entrance, as in 2d.

### What exists

| Save | Use |
|---|---|
| K1-return (`daa93337`, DS End of Time `0x4D`, sidecar `a197df7d`, origin `a3-imm`) | Leg E start. **Never booted** |
| K3-return (`6668be43`, SNES End of Time `0x4D`, sidecar `a67b5d50`, origin `b3-imm`) | Leg F start. **Never booted** |
| N11-src (DS Medina world (116,48), `legA-4D` lineage) | Native DS counterpart. Prototype PA source |
| D-pre (DS, `d13` lineage), S-pre (SNES, `s12` lineage with a route detour) | Field-byte comparisons only (other lineages) |
| S-4D, D-4D (natives at `0x4D` on the 3a lineages) | Step 0 bases |
| A1 sidecar, N11-src | Control X1 (played) |

**Missing:**

- a SNES Medina world save on a 3a lineage;
- any End of Time save at `≥ 0x4E`;
- a boot of either K output;
- any world save holding End of Time residue.

### Step 0

| Run | Platform | Play | Keeps |
|---|---|---|---|
| **S0-0 (first)** | DS | Boot the prototype output PB (`83d4befc`: `b3-imm` with the field→world writes, End of Time locals, `0x2082 = 00`, `0xD58 = 3E`). Capture locals, location and the world-song RAM at boot. Walk the 1000 A.D. world, enter Medina Portal and leave, then make a world save. No conversion | The cheapest test of risk 1. Expected: the locals read back as saved, the reload stands on (85,57) with the 1000 A.D. tag and minimap, and the re-save turns the residue native. **If the boot or the world fails, stop: the field→world rule is wrong on DS** |
| S0-1 | DS | Boot K1-return, immediate save on the save point, fresh reload | k1-imm. Reload manifest as 3a's End of Time cases |
| S0-2 | SNES | Boot K3-return, the same | k3-imm |
| S0-3 | SNES | From S-4D: pillar, Medina (arrival sets `4E`), leave the Imps' house, walk to (85,57), world save | **S-4E**, the first native SNES Medina world save on a 3a lineage |
| S0-4 (required) | DS | From D-4D: the same | **D-4E** at the gate tile. Leg F's whole-slot diff and its music check need it (N11-src is at (116,48)) |

### Leg E: DS plays to Medina; the field→world return lands on SNES

1. **DS play.** From k1-imm: pillar, Medina, leave the Imps' house, walk to
   (85,57), world save (E-src). Skip Melchior's hut.
2. **Convert.** DS → SNES onto `a3-imm`, with the K1 sidecar.
   - **Declared writes:** `0x000` 4D→4E, `0x199` 2E→AE, `0x19C` 00→20,
     `0x1A2` 00→01, `0x1CF` 80→00, and the tuples (`0x1F0`,85,57,f),
     (`0x024`,11,12,0), (`0x024`,7,4,1).
   - **Nothing else:** no tech or key write, slots 2/3 unchanged.
   - Compare with S-4E: equal in events except lineage history (fair and
     inn), and equal in tuples.
3. **SNES checks.**
   - The reload stands on (85,57) of the 1000 A.D. world, with the boot
     capture equal to the written tuples.
   - Load screen text and era.
   - Medina: the arrival scene does not replay, and the Imps give post-arrival
     lines.
   - Medina Portal: the pillar reaches the End of Time. The save point works:
     stand on the sparkle, A opens Save, back out. Gaspar talks. Spekkio gives
     the "practice" talk. The pillar returns to Medina.
   - A battle with magic moves next-tech TP.
   - The Heckran Cave entrance plays its first-entry ambush.
   - An immediate world re-save diffs against S-4E.
4. **K.** The SNES immediate save, back onto E-src with the E2 sidecar: an
   empty story delta.
5. **Chain to Heckran.**
   - SNES plays the cave, Heckran, Yes at the vortex, and a world save at
     (46,53).
   - Convert SNES → DS onto E-src with the E2 sidecar. This is a 2e
     world→world return, as in 2d Leg B: `0x000` 4E→51, `0x1A3`, `0x1AE` bits,
     `0x1F0&01`, the tuples and the copies.
   - DS checks as 2d B4: position, "1000 A.D." tag, minimap, no Heckran or
     ambush replay, a usable vortex.

### Leg F: SNES plays to Medina; the field→world return lands on DS (the risk leg)

1. **SNES play.** From k3-imm: the same route, a world save at (85,57)
   (F-src).
2. **Convert.** SNES → DS onto `b3-imm`, with the K3 sidecar.
   - **Declared writes:** the Leg E events and `0x1CF`, the tuples, copies
     (680,456), `0x204A` 2→5, `0x2050` 0, `0x2129` 80→00.
   - **Template-owned, declared in the reload manifest:** the locals
     (`0x012 = 18`, `0x014 = 16`, `0x016 = 03`, `0x024 = 02`, `0x026 = 01`,
     the reordered party), `0x2082 = 00`, `0x209D` clear, `0xD58 = 3E`.
   - Compare the whole slot with D-4E or N11-src. Expected residual: exactly
     the prototype PB list.
3. **DS checks.**
   - **Boot capture.** The locals read back as saved (expected, as in 274 of
     274 world boots). The written primary holds.
   - **Position.** On (85,57) with the "1000 A.D." tag and the 1000 A.D.
     minimap.
   - **Music.** Record the live world-song RAM byte after boot against D-4E's
     boot. Audio cannot be heard.
   - **Medina and the End of Time** as in Leg E (on DS, A on the save point
     opens the Save screen).
   - **After a field map.** Enter and leave a field map, then make a world
     re-save. Diff it against D-4E: the locals, `0x2082` and `0x209D` should
     be native again. Record which are.
   - **Battle.** A battle with magic.
4. **K.** The DS immediate save, back onto F-src: an empty story delta.
5. **Chain to Heckran.**
   - DS plays the cave, Heckran and the vortex, then a world save.
   - Convert DS → SNES onto F-src with the F2 sidecar.
   - SNES checks as in 2d A4.

**Optional Leg G.** `4D → 51` in one hop. From k1-imm, DS plays Medina, the
cave and Heckran, and returns onto `a3-imm`. This exercises the field→world
write with every 2d bit at once.

### Controls

Each control must exit with status 2 and write no output. The reason sets are
the prototype's (section 4). The implementation's unit tests fix the final
texts.

| # | Played or synthetic | Expected |
|---|---|---|
| X1 | Played, exists: N11-src + A1 sidecar onto B7p2 | The leave ban only |
| X2 | **Played in the gate:** after E1, pillar back to the End of Time, save on the save point (`0x4E`), K1 sidecar onto `a3-imm` | World-save test, W2 (`0x4E` on `0x1D0`), L1, the End of Time ban |
| X3 | Synthetic F-src without `0x199&80` | W11 ×2, Medina door ban |
| X4 | Synthetic `b3-imm` with `0x2050 = 2` | G3′ template, D2 |
| X5 | E2 with the stage 1a profile | Template world-save test, D3 |
| X6 | Synthetic E-src at `0x4D` | W2, D3′ `0x1CF`, L1 |
| X7 | Synthetic E-src with `0x0A6&02` | Bangor ban, D3′/D5 |
| X8 | F2 onto a forked `b3-imm` | D2 |
| X9 | Unit test; prototype L2-neg | L2 |
| X10 | Synthetic `4D → 57` (X57) | The era ban |
| X11 | Synthetic world→world `0x1E0` gain (W-frog) | Player guard, W5a, D5, W5 |

## 6. Risks

1. **The assumption most likely to be wrong:** that the End of Time template's
   DS field residue is harmless on a 1000 A.D. world boot. The residue is the
   save-point locals, `0x2082 = 00` and `0xD58 = 3E`.
   - **Support.** 274 of 274 world boots restore locals verbatim. Native world
     saves carry arbitrary last-field residue at the same indices. Field maps
     replace locals on entry. 2c left `0x2082` and `0xD58` with the template
     across an era change and passed.
   - **Unproven.** No world save with End of Time residue has booted, the
     world-map scripts' local reads are untraced, and `0x2082 = 00` (not a
     world song) is new. Leg F tests this first.
2. **`0x1CF` changes owner on one hop shape.** The location writer writes a
   scene byte the delta never writes. The value (`00`) is what every world
   save holds, and the record tests and L2 pin it.
3. **`0x2129` meaning is unknown.** `00` matches every census world save. The
   corpus also shows `01`.
4. **The merge relabels gated windows.** Report stages `2d`/`3a` become
   `2e`, and two control reason sets change (2d N7, 3a N11). Sidecars do not
   store the stage.
5. **Magic guards are thinner on 2d hops.** With `tech_owns_magic` true, a
   world→world `0x1E0` change is no longer named by D3′, and the
   planned-output W13 reads the tech plan's value. It still rejects (player
   guard, W5a, W5, and D5 for an unobserved value); test 5 pins it.
6. **The leave and era bans are strict.** A player who saved at `4C` and played the
   grant and Medina on the other platform can only use a default profile.
7. **The progression-band report** shows `continuation blocked` on a
   successful SNES→DS field→world return (section 3, Files).
8. **The prototype is not the code.** Its W3 is simplified.

## 7. What blocks 2e

Met: step 0 passed (below) and the gate passed on October 3, 2026
([validation](../implementation/story-crossing-2e-validation.md)).

## Limits

- **Native pairs.** Two DS lineages and one SNES lineage (with a detour) give
  the End of Time → Medina diff. No SNES pair exists on a 3a lineage until
  S0-3.
- **Prototype inputs.** PB's source is synthetic: K3-return with the native
  Medina bits and tuples. PA's source is played, but its ancestor is a
  stand-in (the K1 sidecar; N11-src descends from `legA-4D`). Only PA, X1
  and the regression ran on played saves.
- **Static traces.** No new ones. Producers come from the 2d plan's traces.
  Engine reads of the locals at a world boot were not traced.
- **Map labels** come from the mcred location list and are navigation labels.


## Step 0 result (October 3)

Step 0 passed ([findings](../../data/story_stage2e_step0.json)). S0-0 booted the
prototype's DS End of Time → Medina output: identity passed with only the eight
usual character triples, the party stood on (85,57) under the 1000 A.D. label and
minimap, the Medina Portal could be entered and left without an arrival replay, a
cave battle was won with magic, and a normal re-save reloaded cleanly. The
leftover End of Time locals and `0x2082 = 00` caused nothing visible, and the
game's own re-save brought `0x2082`, `0x209D` and `0xD58` to the native D-4E
values. The never-booted 3a outputs K1 (DS) and K3 (SNES) loaded and listed the
granted spells. Native Medina world saves S-4E and D-4E differ from their End of
Time parents exactly as predicted. `0x2082` depends on the world tile (01 at
(85,57), 3C at (116,48)). Music itself was not audible through the harness.
