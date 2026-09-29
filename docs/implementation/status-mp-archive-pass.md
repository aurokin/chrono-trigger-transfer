# Status-MP Archive Pass

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

> **Superseded status interpretation (2026-09-21).** Retained as historical
> archive evidence. Runtime cartridge-load checks established that `+0x0C` and
> `+0x0E` are max/current MP, not level/level-copy; level is `u8 +0x19`.
> HP ordering and accuracy/evasion offsets were also wrong in the old map.
> Consequently, archive conclusions based on the old level or stat fields
> (including EXP-versus-level comparisons and the failed MP search) must be
> reassessed. See [runtime mapping corrections](runtime-mapping-corrections.md)
> for the initial corrections, then [character validation](character-fidelity-validation.md)
> for confirmed EXP/next-level distance, growth baselines, and base/effective HP.
> Preserved-EXP and mirror claims below are historical, not current policy.

The remainder preserves the original Phase 1 archive-only assessment of DS
`current_mp`. Its discovery blocker and shipping recommendations were superseded
by runtime evidence; links to live code/maps are not snapshots of that old policy.

Its job is to close the "keep searching the current archive" loop for CT-011.
It does not claim a DS MP offset. It records why the current archive is
exhausted and what evidence would actually move the question forward.

## Scope

Question:

- where is DS `current_mp` inside the 96-byte character status block?

This pass uses only:

- the current normalized DS raw corpus
- repo-owned status validation docs
- local reference repos already stored under `local-data/references/`

It does not use new controlled fixtures or runtime memory probing.

## Inputs

- [status-block-validation.md](status-block-validation.md)
- `local-data/agent-ingest/claude-findings/ct-011-mp-candidate-hunt.md`
- `local-data/agent-ingest/claude-findings/ds-stat-block-analysis.md`
- `local-data/agent-ingest/claude-findings/ct-011-ct-012-corpus-matrix.md`
- [SaveData.cs](../../local-data/references/turtle-insect-ChronoTrigger/ChronoTrigger/SaveData.cs)
- [Character.cs](../../local-data/references/turtle-insect-ChronoTrigger/ChronoTrigger/Character.cs)
- [ViewModel.cs](../../local-data/references/turtle-insect-ChronoTrigger/ChronoTrigger/ViewModel.cs)

## Archive-Only Findings

### Corpus scan result

The current checksum-valid DS corpus still does not produce a credible MP field
candidate.

The best remaining non-owned `u16le` offsets were already narrowed to:

- `+0x1E`
- `+0x20`
- `+0x3C`
- `+0x50`

None of them survive basic plausibility checks across the widened corpus:

- `+0x1E` is too small and too sparse
- `+0x20` widens into obviously non-MP values once more saves are included
- `+0x3C` appears tied to the unresolved `0x3A..0x3F` cluster
- `+0x50` is too low-entropy to explain real current MP

That leaves no field strong enough to promote beyond `unknown`.

### Reference-repo result

The locally cached DS editor sources are useful for confirming general DS save
layout, but they do not close MP.

The strongest DS reference repo found so far:

- confirms the visible slot/addressing model,
- confirms fixed-width DS name/resource/party fields,
- does **not** expose a concrete DS MP field.

The clearest negative evidence is that `Character.cs` accepts a `statusAddress`
parameter, but the class never uses it to bind status-block semantics. That
strongly suggests the reference tree does not contain the missing MP mapping in
usable form.

### No new archive-only hypothesis survives

This pass did not produce a stronger follow-up candidate such as:

- a byte pair that tracks known MP-bearing characters cleanly,
- a source-backed offset from a local editor/reference repo,
- a plausible live mirror outside the known 96-byte block.

The archive is therefore exhausted for MP discovery.

## Phase 1 Conclusion

Current disposition:

- DS `current_mp` remains `unknown`
- CT-011 archive-only work for MP is complete
- more public saves are not the right next step

This question should now be treated as blocked on a different evidence class.

## Shipping Consequence

The current planner behavior remains correct:

- preserve target/template MP
- do not widen DS status-block write ownership
- keep MP out of reverse-mode MVP scope

## Evidence That Would Actually Help Next

The next useful evidence must be one of:

1. a controlled fixture where only MP changes between the before/after saves
2. runtime or emulator probing while MP changes live
3. a stronger external source that binds the DS status-block layout directly

Until one of those exists, the repo should stop spending archive-only time on
MP candidate hunting.
