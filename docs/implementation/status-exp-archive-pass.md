# Status-EXP Archive Pass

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

The remainder preserves the original Phase 1 archive-only assessment of DS EXP
at `+0x1C`. Its shipping recommendations were superseded by controlled gameplay
and ROM evidence; links to live code/maps are not snapshots of that old policy.

Its job is not to prove EXP write ownership. Its job is to decide whether the
current archive justifies more archive-only work or whether the field should be
frozen as preserve-target for the current shipping scope.

## Scope

Question:

- is DS EXP at `+0x1C` safe enough to own, or should it remain preserve-target?

This pass uses only:

- repo-owned validation notes
- the normalized public/local DS corpus
- local reference repos already stored in this workspace

It does not use new controlled fixtures or a DS level-curve model.

## Inputs

- [status-block-validation.md](status-block-validation.md)
- `local-data/agent-ingest/claude-findings/ds-stat-block-analysis.md`
- `local-data/agent-ingest/claude-findings/ct-011-ct-012-corpus-matrix.md`
- [confirmed_ds_offsets.json](../../data/confirmed_ds_offsets.json)
- [mapping-matrix.md](../overview/mapping-matrix.md)

## Archive-Only Findings

### The field is probably real

The widened corpus continues to support `+0x1C` as a real EXP-like field:

- it scales broadly with level,
- it behaves like per-character progression data,
- it sits exactly where the current DS status-block model expects a large
  progression value.

So the archive does not argue for removing or relocating the candidate.

### The field is still not safe to own

The same corpus also makes direct ownership weaker, not stronger.

Same-level spreads remain too large for a safe direct SNES -> DS transplant.
The current widened examples include multiple edited level-99 public saves with
values reaching `9,999,999` EXP. That makes archive-only inference worse, not
better, because the public corpus no longer behaves like a trustworthy level
curve.

The result is an awkward but stable conclusion:

- `+0x1C` is probably the right field
- the current archive still does not justify write ownership

### Reference-repo mining did not close the gap

The local reference repos corroborate surrounding DS field layout and text/save
container behavior, but they do not provide a verified DS EXP curve or a safer
reverse mapping rule.

So there is no new archive-only path from "probable field" to "safe ownership."

## Phase 1 Conclusion

Current disposition:

- keep DS EXP as the candidate field at `+0x1C`
- freeze EXP as `preserve_target` for the current shipping scope
- stop treating archive-only EXP work as a near-term promotion path

This is an explicit decision, not just a lack of progress.

## Shipping Consequence

The current planner behavior remains correct:

- preserve target/template EXP on SNES -> DS
- do not widen the reverse-mode MVP to include EXP
- keep EXP out of the owned status subset until stronger evidence exists

## What Would Reopen The Question

Only reopen EXP ownership if one of these appears:

1. a controlled EXP-only fixture family that separates EXP gain from level-up
2. a reliable DS level-curve model strong enough to validate same-level values
3. source-backed DS editor/game evidence that proves the field semantics beyond
   the current noisy public corpus

Until then, EXP should stay off the critical path.
