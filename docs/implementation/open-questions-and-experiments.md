# Open Questions and Experiments

This is the technical question catalog. The [milestones](../../plans/project-completion.md)
set work order; [project status](../overview/project-status.md) summarizes
progress. Use the [mapping matrix](../overview/mapping-matrix.md) for current
write ownership and [controlled research methods](reverse-engineering-plan.md)
for experiment design. Updated October 17, 2026.

## Open fidelity questions

| Question | What is established | What still needs evidence |
|---|---|---|
| Do story scenes play correctly after a conversion? | The campaign profiles carry the whole story state; T1 passed on 27 world pairs; five M15 pairs through `88` expose [T1 blockers](campaign-differential-validation.md#m15-first-cycle-pairs-october-20); T2 through `D6`; the Epoch and one trial stretch played after conversion | The reliability-phase questions in [playthroughs.md](../../plans/playthroughs.md) (M12–M15) |
| Is the late DS state right on first-cycle saves? | Derived DS bytes follow their DS ROM writers and reproduce all native DS corpus saves | Native first-cycle DS saves past `6C` (M15); the DS cycle marker `0x1FB` under New Game+ (M13) |
| Does DS-only content survive a round trip in play? | Every DS-only byte has a stated rule; sidecar restoration is tested offline | Arena, Lost Sanctum and Dimensional Vortex played after a round trip (M14) |
| What do adjacent DS metadata and late unlock regions mean? | Specific archive patterns, RAM anchors and overlay consumers | `0x0D5C`, `0x0D70`, secondary/tail metadata, late `0x2056..0x20D2` and `0x2110` save semantics; preserve unless separately owned |
| How broad is name support? | Current visible payload codecs and observed blank-name dialogue fixes | Native DS naming-menu termination/tail rules and broader renderer/encoding cases; see [name-codec validation](name-codec-validation.md) |
| Which other game versions are compatible? | Evidence binds the recorded ROMs, save families and emulator cores | Each version needs its own layout, corpus and checks ([more versions](../future/phases-and-architecture.md#more-versions-of-this-game)); matching offsets alone is insufficient |

## Discovery questions already answered

These should not reappear as first-priority offset hunts:

- **Shared item IDs:** the crosswalk and ordinary-inventory writers exist in
  both directions. DS entries are `u16 id + u8 count + one opaque byte`.
  Shared mapping does not make DS-exclusive items representable on SNES (they
  are left out and sidecar-restored) or grant ordinary profiles ownership of key
  progression. See the
  [inventory contract](inventory-merge-design.md).
- **Character status:** HP/MP, level, EXP, next-level distance, growth baselines
  and combat fields are mapped. The old status/MP/EXP archive interpretations
  are superseded by [runtime corrections](runtime-mapping-corrections.md) and
  [character validation](character-fidelity-validation.md).
- **Techs:** learned masks, counts, TP, magic access and the tech flags byte transfer
  as a guarded unit; both ROMs apply the same technique rules (M9).
- **Timer:** DS `0x0D4C` and mirror `0x21E8` store seconds and are written
  together. They are inside the selected slot, not examples of unknown
  file-tail metadata.
- **Party IDs and joined mask:** active IDs `0x00..0x06` and inactive identities
  `0x80..0x86` are verified; `0x80` is not an interchangeable empty marker.
  DS `0x0D41` upper seven bits encode joined characters; the campaign profiles
  carry the mask. The low bit remains preserved.
- **Story buffer:** the 512-byte event buffer has the same layout on both platforms;
  the campaign planner carries it whole, with excluded scene bytes and DS-only bits
  classified ([campaign record](campaign-differential-validation.md)).

## Choose a controlled experiment

Start with the missing observable behavior, then select the experiment that
distinguishes competing explanations most directly: a ROM trace, a save comparison,
or play. For play, write the question in [playthroughs.md](../../plans/playthroughs.md)
and follow the [playthrough guide](playthrough-guide.md).

For location/story work, use the
[map-versus-story fixture design](progress-map-vs-story-controlled-fixture.md).
Separate adjacent-map movement from a specific event trigger. Compare native
SNES and DS setters and consumers before proposing a checkpoint write.

For unknown party-adjacent metadata, change party order in the same slot while
holding map, inventory and story stable. Explain timer and save-count changes
before assigning meaning to nearby bytes.

For DS name tails, use short, full-capacity and shortened names. Compare the
whole 16-byte stride and observe dialogue as well as menu display; exact reload
bytes alone previously missed blank-name failures.

Archive entropy, clustering and cross-version similarity can narrow candidates.
They cannot promote semantics or establish faithful gameplay. Steam and
late-unlock investigations are [deferred research](../research/README.md).

## Save comparison workflow

Keep raw fixtures and generated reports under ignored `local-data/` with exact
actions, ROM/core identity, slot, hashes and visible expected values. Pair
before/after saves from the same slot and explain unrelated changes as possible
contamination. Do not claim a single-variable pair when ordinary gameplay also
changes rewards, timer, party or story state.

```bash
uv run ct-convert inspect-ds-raw path/to/before.sav
uv run ct-convert snapshot-ds-raw path/to/before.sav
uv run ct-convert compare-ds-raw path/to/before.sav path/to/after.sav
```

Record matching manifest `experiment` metadata for tracked pairs: shared
`family`, paired `before`/`after` roles and narrow `focus_domains`. Preserve
useful inspection and comparison JSON beside the raw inputs.

The JSON `exploration` section contains heuristics. Slot-state labels,
experiment-cleanliness assessments, change profiles and watch-window hits help
triage; they do not prove save semantics. Confirmed character fields, including
EXP, are decoded separately. The historically named era candidate remains
exploratory.

New write ownership requires independent semantic evidence, focused preservation
and behavior checks, explicit planner/profile ownership, and documented limits.
Read-side decoding can precede ownership. Follow the full
[promotion gate](reverse-engineering-plan.md#promotion-gate).
