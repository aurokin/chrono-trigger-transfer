# Story transport stage 1a: admission evidence and implementation plan

[Research index](README.md) · [Design](story-transport-design.md) · [Evidence data](../../data/story_stage1_admission_evidence.json) · [Census](../../data/story_transport_census.json)

Status: research and plan, September 30, 2026, revised after the plan review.
Offline only. No emulator was run, no tracked source changed and no write
ownership changed. The traces read the local ROMs, the extracted DS overlays
and the event scripts with the decoders under
`local-data/runtime-probe/ct021-household-static-20260930/`.

## Answers first

- **Stage 1 is split.**
  - **Stage 1a** (this plan) moves only admitted chest bits and the Truce Inn
    NPC flags `0x144&04/08/10/20`. It works by sidecar delta on a return.
    The first hop is an **anchor**: it writes no story byte, checks that the
    two saves agree, and emits a sidecar.
  - **Stage 1b** adds the join write and the remaining entries: the inn
    tuple, `0x051`, `0x054&03`/`0x055&30`, `0x1D3`, and the rest of the
    chest rule.
- **Chest rule: proven on both ROMs.** Chest index `i` sets event byte
  `1 + (i >> 3)`, mask `1 << (i & 7)`, on SNES and DS. There are 249
  identical records, so the bits occupy events `0x001..0x020`.
- **Clear risk: mostly resolved.**
  - **DS script `0x14E` "clear `0x018`"** is a misdecode. A jump lands on
    `IfEventMem 0x146&01`, whose last operand is the `0x66`.
  - **DS table-indexed ops.** Tables `0x3D`/`0x3E` are the event buffer, and
    none of their writes touches `0x001..0x020` or `0x144`.
  - **SNES bank C3.** The stores at `C300EA`/`C30116` go to the HDMA table at
    `7F17C8`/`7F1AC8`.
  - **Undecoded spans.** Every undecoded span was raw-scanned; the only
    matches were operand bytes.
  - **Still unresolved:** two graphics stores, `C303F2`/`C304D3`. Their
    output base is set from RAM code.
- **What 1a admits.**
  - 10 chests seen in matched native transitions or converted gameplay:
    9, 24, 28, 30, 109, 110, 111, 208, 235, 246;
  - `0x144&04/08/10/20`.

  The other 239 chests stay nominated, chests 184–191 among them.
- **Cost of 1a.** No join exists, so the census headline pairs stay
  `not_equivalent` until 1b. Each platform keeps its own tally, fair and inn
  history. A return that includes an inn rest, a fair choice, a `0x1D3`
  pickup or a non-admitted chest is rejected.
- **Lost sidecar.** Without a sidecar the conversion is an anchor hop, which
  is a plain player-state conversion. **Decision: reject** when the source
  differs from the template in any pickup byte or admitted flag. That is
  exactly the case where a lost sidecar would drop played history. Every
  other anchor **warns** that it was treated as a first hop.
- **Gate.** The post-Marle 600 A.D. leg sets an NPC flag and opens chest 28.
  The 2300 A.D. leg covers Lab 16 chests 109 and 111. No NPC flag exists in
  the 2300 A.D. window before Arris Dome.

## 1. Evidence summary

Details, addresses and hashes are in the
[evidence data](../../data/story_stage1_admission_evidence.json):
`chest_rule`, `clear_risk_resolution`, `stage_1a`, `deferred_to_1b`,
`traces` and `offline_simulation_1a`.

### Chest rule

| | SNES | DS |
|---|---|---|
| Map → first index | `F5F000`, `(ptr − F402) / 4` | overlay 4 `02140B04` |
| Records (X, Y, reward) | `F5F402`, 249 × 4 | overlay 4 `0214157C`, 249 × 4 |
| Pickup | `C01E22..C01E4B`, already-open branch `C01E8D` | overlay 0 `02102452..0210258A`, already-open branch `02102580` |
| Opened-graphics read | `C0A712` / `C0A7BC` | overlay 4 `021307F4..0213099C` |

All 513 map ranges and all 249 tiles are equal on both ROMs. 44 rewards are
identical and 205 are crosswalk-equal.

### Clear-risk resolution (review finding 3)

| Suspect | Result |
|---|---|
| DS script `0x14E` @`0x2F6` `66 0A 18` | **Misdecode.** The jump `16 DB 05 00 47` @`0x2A7` lands at `0x2F2`, where the real command is `16 46 01 86 66` (`IfEventMem 0x146&01`), followed by `RemoveObject 0x18/0x1A/0x1C`. SNES has the same structure at `0x2F1` |
| SNES `C300EA`, `C30116` | **Resolved.** `ScreenFx_Request` writes the scanline table at base `$0356`, and every one of the ten assignments in bank C0 is `0x17C8` or `0x1AC8` (bank 7F) |
| SNES `C303F2`, `C304D3` | **Unresolved.** `Gfx_ScaleImage` writes 32-byte rows through cursor `$2F`. It is entered from RAM code, so its base is unknown. A hit would also rewrite the counter at `$0000,Y`, not single chest bits |
| DS table-indexed ops `0x48..0x4D` | **Resolved** by pairing with SNES ops at the same script positions: tables `0x3D`/`0x3E` = event pages `0x000`/`0x100`. Their 9 writes touch only `0x0AB`, `0x0F4`, `0x1CD/0x1CE`, `0x1F1`, `0x1F6` |
| 43 SNES / 25 DS undecoded spans | **Raw-scanned.** The only matches were `65/66 10 04` in script `0x1A6`, which are operand bytes of `04 08 65/66` plus `10 04` on both ROMs |

Because two stores remain unresolved, 1a admits only chests with
independent native or converted evidence. The general rule waits for 1b and
a runtime write trace at `C303D7..C304D3`.

### 1a admitted entries (review finding 8)

| Chest | Map | Event & mask | Evidence |
|---|---|---|---|
| 9 | `0x01E` Prison Torture Storage | `0x002&02` | Matched native: DS parcel→office, SNES office→office-grind |
| 24 | `0x048` Prison Stairwells | `0x004&01` | Matched native, same steps |
| 28 | `0x070` Truce Canyon (17,15) | `0x004&10` | Matched native accessory block on both platforms; the offline delta reproduces the native counterpart exactly in both directions |
| 30 | `0x07A` Queen's Chamber 600 | `0x004&40` | Converted gameplay (Cathedral profiles) |
| 109, 110, 111 | `0x0D4` Lab 16 West | `0x00E&20/40/80` | Matched native: census future_arrival→arris_pre_guardian |
| 208 | `0x158` Arris Dome Food Locker | `0x01B&01` | Matched native: SNES s04→s05, DS d06/d08→d09 |
| 235 | `0x1D4` Queen's Tower 600 | `0x01E&08` | Converted gameplay (Cathedral profiles) and a native castle control |
| 246 | `0x1E9` Guardia Prison Tower | `0x01F&40` | Matched native: census office_grind→future_arrival |

The `0x144` flags are four `bitfield` / `history` entries (`&04`, `&08`,
`&10`, `&20`), each with observed values `00` and its mask:

- **Producer.** Script `0x151` (Truce Inn 1F, 600 A.D.) is traced on both
  ROMs. obj17 fn1 sets `&04` and obj16 fn1 sets `&08` on the first talk
  while the counter is below `0x2B`. obj19 fn1 sets `&10` and obj16 fn3 sets
  `&20`.
- **Consumers.** Only script `0x151` reads these bits.

Every other chest gets its own `pickup` entry with admission `nominated`.
These replace the stage-0 entries `0x002&02`, `0x004&01`, `0x004&40`,
`0x00E&E0`, `0x00F&80`, `0x01B&01`, `0x01E&08` and `0x01F&40`. All other
entries keep their stage-0 admission.

### Deferred to 1b

The traces stay in the evidence file. For each item, the table says what 1b
needs before admitting it.

| Entry | What 1b needs |
|---|---|
| Inn tuple `0x166..0x16C` | Value-unit merge, tuple validation, `0x152 == 0`, join |
| `0x051` | Value merge, join |
| `0x054&03`, `0x055&30` | Value merge, join |
| `0x1D3` | Admission; `&04` has a DS-only reader |
| 232 other real chests | Runtime trace of the C3 graphics stores, or an explicit risk acceptance |

**1b join requirements (finding 2).** Every bitfield entry must be
set-only: `template | source`. Template-ahead must be rejected for every
bitfield class, not only pickups. Today `story_report.check_join` L211–217
checks pickups only.

## 2. Implementation plan

### Files

| File | Change |
|---|---|
| `src/saveconv/data/story_admission_table.json` | Version 2, stage 1a: the entries above; chest entries carry `chest_index` |
| `src/saveconv/games/chrono_trigger/story_admission.py` | Parse `merge`; add `AdmissionTable.admitted_bits(index) -> int` |
| `src/saveconv/games/chrono_trigger/planners/story_history.py` | **New.** `apply_story_history` (below) |
| `src/saveconv/games/chrono_trigger/directions/snes_to_ds.py`, `ds_to_snes.py` | Call the planner after `self.build_plan` (~L464 / ~L292). Pass `profile.profile_id` to `build_story_export` |
| `src/saveconv/games/chrono_trigger/story_report.py` | `build_story_export(..., profile_id)`; `build_story_report(..., stage)` with `writes` listing `story_history` writes |
| `src/saveconv/core/sidecars/document.py` | `SidecarStory.profile_id: str \| None`, written and parsed. When it is absent (older v2 files) it reads as `None` |
| `src/saveconv/cli_sidecar.py` | `sidecar_file(..., require_story: bool)` writes even without captures |
| `src/saveconv/cli.py`, `src/saveconv/cli_parser.py` | CLI rules C1–C3; remove the story profiles from the `auto-snes-to-ds` choices |
| `src/saveconv/core/policies/capability_profiles.py` | Two profiles, added to `default_profiles()` |
| Tests and docs | Below |

### Profiles

```python
CHRONO_TRIGGER_DS_STORY_HISTORY_EXPERIMENTAL = replace(
    CHRONO_TRIGGER_DS_SOURCE_INVENTORY,
    profile_id="chrono_trigger.ds.story_history_experimental",
    write_enabled_field_groups=CHRONO_TRIGGER_DS_SOURCE_INVENTORY.write_enabled_field_groups
    | {"story_history"},
    description=(
        "Experimental story history, stage 1a: on a return with its story sidecar, "
        "carries admitted chest bits and Truce Inn NPC flags opened on the other platform. "
        "The first hop writes no story. Counter, roster, keys, location, inn, fair and "
        "other events stay target-owned. Gameplay acceptance pending."
    ),
)
# chrono_trigger.snes.story_history_experimental: same, from CHRONO_TRIGGER_SNES_SOURCE_INVENTORY
```

The profiles use a source-shared inventory, because chest bits must travel
with a source-exact bag.

### Planner

```python
def apply_story_history(
    plan: ConversionPlan, *, source_slot: bytes, source_format: StoryFormat,
    template_slot: bytes, template_format: StoryFormat,
    baseline: SidecarStory | UnreadableSidecarStory | None,
    profile: CapabilityProfile,
) -> ConversionPlan
```

- If `profile.can_write("story_history")` is false, the planner returns the
  plan unchanged.
- The mode is **anchor** when `baseline is None` and **delta** otherwise.
- Every failure appends `BlockedFieldGroup("story_history", reason)` and an
  error-level `PlanIssue` with no writes, so the writer refuses the whole
  plan.

Pickup bytes are `0x001..0x020` plus `0x1D3`. Admitted flags are the
`0x144` bits in the table.

| # | Mode | Check | Rejection reason |
|---|---|---|---|
| G1 | both | The profile has no checkpoint policy and no `checkpoint`, `fair_history`, `silver_points` or `household` group | `story history cannot be combined with checkpoint, cat/candy, Silver Points or household transfer` |
| G2 | both | `coupled_state_guard_failure` and `inventory_guard_failure` are `None` | the guard's message |
| G3 | both | Source and template pass `world_save_problems`; no `inventory_errors` | `source fails the world-save test: …` / `template …` / `keys are unknown: …` |
| A1 | anchor | `check_join(...)["equivalent_modulo_nominated_history"]` | `not a first-hop pair: ` + the join reasons |
| A2 | anchor | Pickup bytes are byte-equal, and the admitted `0x144` bits are equal | `source and template differ at pickup or flag bits 0x…; if this save returns from the other platform, supply its story sidecar` |
| W1 | anchor | Always, when A1 and A2 pass | Warning: `no story sidecar: treated as a first hop; no story history written` |
| D0 | delta | `baseline` is a readable `SidecarStory` whose `profile_id` ends `.story_history_experimental` | `story sidecar was not written by a story_history hop (profile …)` or `story ancestor unreadable: …` |
| D1 | delta | The ancestor decodes in the source format | `story ancestor does not match the source platform` |
| D2 | delta | Fork check: the template's settled hash equals the origin's | `template differs from the recorded origin (fork)` |
| D3 | delta | `_stage_1_scope(...)["within_scope"]` | `outside stage 1a: ` + changed fields (counter, roster, joined, keys, primary map, story events) |
| D4 | delta | Template equals ancestor on every pickup byte and admitted flag bit | `template and ancestor disagree at pickup or flag bits 0x…` |
| D5 | delta | Every changed event bit is covered by an **admitted** entry with an observed value | the `change_verdict` reason, e.g. `0x00F&01 is nominated only; not admitted for writing` |
| D6 | delta | No admitted bit goes 1 → 0 | `pickup or flag cleared: 0x…&…` |

**Writes (delta only).** For each event `i` with changed bits
`c = ancestor[i] ^ source[i]`, write `template[i] | (source[i] & c)`:

```python
PatchWrite(space="slot", field=f"canonical.progress.story_state.events[0x{i:03X}]",
           offset=base + i, length=1, encoding="u8", planner="story_history",
           value_preview=template[i] | (source[i] & c))
```

- `base` is `0x228` on DS and `0x603` on SNES.
- On a successful plan, the planner adds `"story_history"` to
  `owned_field_groups`. It also replaces the story-state preservation note
  with `PreservedTargetFeature(field="canonical.progress.story_state.other_flags", class_="preserve_target", reason="Story is preserved except admitted chest bits and Truce Inn flags carried from the story sidecar")`.
- Anchors write nothing.

**CLI rules for story-history profiles**, applied in `cli.py` after
`load_sidecar_input`:

- **C1.** `--sidecar off` is a usage error.
- **C2.** A sidecar that is located but `ignored`, or applied without a story
  block (version 1), raises
  `story_history needs the located sidecar to bind with a story ancestor: …`.
- **C3.** Real writes always emit a sidecar (`require_story=True`), carrying
  `profile_id`.
- `auto-snes-to-ds` does not offer these profiles.

Non-story profiles keep today's emission, but their story block now records
`profile_id`, which D0 rejects.

### Tests

**New file:** `tests/games/chrono_trigger/planners/test_story_history.py`.
It builds synthetic slots with the `_snes_slot` / `_ds_slot` helpers from
`test_story_transport.py` and checks declared bytes only, in the style of
`test_cat_candy._write_and_assert_unowned_bytes`.

1. **Anchor.**
   - An equal pair passes with no writes and the W1 warning.
   - Nominated fair/inn differences pass (no writes).
   - Each of the following rejects with its reason: a pickup difference in
     either direction (A2); an admitted `0x144` difference (A2); roster,
     keys or primary differ (A1); a field-save source or template (G3).
2. **Delta writes.** Each case writes exactly its bit:
   - an admitted chest bit;
   - `0x144&08`;
   - two chests in one byte;
   - a no-change delta succeeds with no writes.
3. **Delta rejections.** Each case rejects with its reason:
   - D0: `profile_id` missing or `chrono_trigger.ds.source_inventory`;
   - D0: an unreadable story;
   - D1: wrong format;
   - D2: fork;
   - D3: counter, roster, joined mask, keys, primary map, or a story event
     changed;
   - D4: the template is ahead of the ancestor on a pickup;
   - D5: a nominated chest (`0x00F&01`), `0x166` or `0x1D3&08` changed;
   - D6: a cleared admitted bit;
   - G3: a DS world-copy mismatch.
4. **Cleared-bit regression (finding 9).** A cleared bit rejects in both
   modes:
   - anchor: the template has `0x004&10`, the source lacks it;
   - delta: the ancestor has `0x004&10`, the source lacks it.
5. **Other guards.**
   - G1: a composed profile carrying `story_history` plus each other
     experimental group rejects.
   - G2: a reported loss (DS time above the SNES limit) rejects.
6. **Table data** (`test_story_transport.py`):
   - each chest entry has `(index, mask) == (1+(i>>3), 1<<(i&7))`;
   - exactly the 10 listed chests and four `0x144` bits are admitted;
   - no entry overlaps another;
   - every admitted entry is `bitfield`.
7. **Sidecar** (`tests/test_cli_sidecar.py`):
   - the story profile emits a sidecar without captures, with `profile_id`;
   - C1 errors;
   - C2 errors for an ignored discovered sidecar and for a version-1
     sidecar;
   - a dry run writes nothing;
   - a version-2 file without `profile_id` parses as `None`.
8. **Census and local data** (`test_story_census.py`, skipped when data is
   absent):
   - the anchor passes for the headline world pairs;
   - the chest-28 delta reproduces the native counterpart in both
     directions;
   - `d05→d09`, `d06` and an `s04` template reject;
   - update `test_headline_world_pairs_join_only_modulo_their_nominated_history`
     for the v2 table.
9. **Directions:** add the two profile IDs to the profile lists in
   `test_snes_to_ds.py:344` and `test_ds_to_snes.py:85`.

**Docs to update with the code:** `docs/overview/mapping-matrix.md`,
`docs/implementation/operator-guide.md` (profiles, sidecar requirement,
rejection list, the lost-sidecar behaviour), the design's stage table and
`plans/task-board.yaml`.

## 3. Gameplay gate (the entry to 1b and stage 2)

General rules:

- Declare every expected write before play.
- After every conversion, make an immediate normal save and a fresh reload
  with no movement.
- Pass sidecars with `--sidecar-in`.

Inputs:

| Label | Path (`local-data/runtime-probe/…`) | Slot | sha256 (prefix) | State |
|---|---|---|---|---|
| S-Marle | `early-arc-20260928/snes-runtime/marle-world.srm` | 1 | `677a2b39471ebf35` | Counter `0x21`, world `0x1F1` (35,26) facing 1 |
| D-Marle | `early-arc-20260928/ds-runtime/post-marle-game-saved.sav` | 1 | `09f564d51c75ba6e` | Same state |
| S-2300 | `campaign-denadoro-20260930/snes-agent/s03/frozen/future-arrival.srm` | 1 | `c553e5592618c52f` | Counter `0x33`, world `0x1F2` (27,55) |
| D-2300 | `campaign-denadoro-20260930/ds-agent/d05/frozen/escape-2300.sav` | 1 | `5d5b15c484ec3299` | Same state |
| S-1000 | `early-arc-20260928/snes-runtime/return-1000-world.srm` | 1 | `99d8913c1902159b` | Counter `0x27`, same lineage as S-Marle |

### Leg B (NPC flag and chest): SNES → DS → SNES

1. **Anchor** with `chrono_trigger.ds.story_history_experimental`, S-Marle
   onto D-Marle. Expect no story writes, warning W1, and a sidecar with
   `profile_id`.
2. **On DS:**
   - In the Truce Inn 1F (600 A.D.), talk once to obj16 at tile (22,26).
     Expect "What a relief!…". Do not talk to obj17 at (24,26).
   - Do not rest at the inn.
   - Open Truce Canyon chest 28 at (17,15) (Power Glove).
   - Make a world save on the 600 A.D. map, then a fresh reload.
3. **Delta** with `chrono_trigger.snes.story_history_experimental` onto
   S-Marle. Declared writes, and nothing else in the event buffer:
   - `0x004` 00→10;
   - `0x144` 00→08.
4. **Checks on SNES:**
   - obj16's first talk says "The Queen has been through a lot!";
   - obj17 says "What a relief!…" (control);
   - chest 28 shows open and gives no award;
   - Power Glove total is 1;
   - counter `0x21`, roster and keys are unchanged.

### Leg A (2300 A.D. chests): DS → SNES → DS

1. **Anchor** D-2300 onto S-2300. Expect no story writes; the SNES output
   keeps its own `0x051`/`0x054`/`0x055`/inn bytes.
2. **On SNES:**
   - Enter Lab 16 West. Open chest 109 (Lode Sword) and chest 111
     (Berserker). Leave chest 110 (Lode Bow) closed.
   - Return to the 2300 A.D. world, make a world save, then a fresh reload.
   - Do not enter Arris Dome.
   - Keep this save as **B-ok**.
3. **Delta** onto D-2300. The declared write is `0x00E` 00→A0 only.
4. **Checks on DS:**
   - chests 109 and 111 are open with no award;
   - chest 110 awards once;
   - Berserker and Lode Sword ×1 each;
   - the party is at D-2300's location, because stage 1a carries no
     location.

### Negative controls

Each control must leave no output file and report the named reason.

| # | Control | Exact inputs | Expected rejection |
|---|---|---|---|
| N1 | Forked template (grinding) | Play S-Marle natively: one 600 A.D. battle, then a world save (S-Marle′). Run the Leg B delta onto S-Marle′ | D2 fork |
| N2 | Forked template (story) | Leg B delta onto S-1000 | D2 fork |
| N3 | Template ahead at anchor (finding 5) | Play D-Marle natively: open chest 28, walk back and world-save at (35,26) facing 1 (D-Marle-28). Anchor S-Marle onto D-Marle-28 | A2 at `0x004`, with A1's `template holds pickups the source lacks: 0x004&10`. Nothing else differs except nominated fair/inn bytes |
| N4 | Field-save source | Preferred: a save-point save on the B platform after Leg B or Leg A play, without a story change (location still to establish). Fallback: in Leg A, continue past Doan and save at the Arris Dome save point | G3 `source fails the world-save test` (the fallback adds D3 counter) |
| N5 | Foreign sidecar | (a) Leg B delta with `--sidecar-in` set to Leg A's anchor sidecar. (b) The same file copied beside the Leg B source as the discovered sidecar | (a) the CLI refuses binding (platform/lineage); (b) C2 |
| N6 | Sidecar from another profile | Repeat the Leg B anchor with `chrono_trigger.ds.source_inventory`, then run the delta with its sidecar. If that hop writes no sidecar (no captures), this control exists only as a unit test (D0) | D0 |
| N7 | Unadmitted change | From B-ok, also open Lab 16 East chest 112 (`0x00F&01`, nominated in 1a), then world-save. Run the Leg A delta | D5 `0x00F&01 is nominated only` |
| N8 | Story change | From B-ok, enter Arris Dome (Doan sets `0x000 = 0x34`), leave, world-save. Run the Leg A delta | D3 counter, D5 `0x000&3F` |
| N9 | Lost sidecar (finding 4) | Run the Leg B return with no `--sidecar-in` and no discovered sidecar | A2 at `0x004`, `0x144`; A1 likely adds `primary differs` |
| N10 | Cleared bit | Not reachable natively | Unit tests (test 4) |

Offline runs on native files already reproduce the logic of the N3, N8 and
N4-fallback controls (`d06`) and of a story fork (`s04`). Results are under
`offline_simulation_1a` in the evidence.

## 4. Risks

1. **Unresolved writers.** The SNES graphics stores `C303F2`/`C304D3` are
   unresolved, and native code other than the chest routines was not
   searched. 1a limits the exposure to 10 chests. This is the assumption
   most likely to be wrong.
2. **Lost sidecar (user-facing).** A save that returns without its sidecar
   becomes a first hop. If the player opened admitted chests or set the flag,
   the conversion is rejected and the message asks for the sidecar. If the
   player changed only non-admitted history (an inn rest, a fair choice),
   that history is silently replaced by the template's. A warning is the
   only signal.
3. **Location stays with the template.** After a return the party stands
   where the origin save stood.
4. **1a usefulness is narrow.** Any return containing an inn rest,
   non-admitted chest or `0x1D3` pickup is rejected, so most real
   back-and-forth play still needs 1b.
5. **DS-only state.** Minimap, bestiary and locals stay stale, as today.

## 5. What blocks stage 1a

- **Code before gameplay.** The files listed above must change before any
  gameplay run. No converted gameplay has exercised a story-history write.
- **N4 isolation.** It needs a save point reachable on the B platform
  without a story change. None was established statically.
- **N6 on real files.** It depends on a non-story hop actually writing a
  sidecar.
- **Widening to the full chest rule** (1b, not 1a) needs a runtime write
  trace at `C303D7..C304D3` or an explicit risk acceptance.
