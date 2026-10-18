# Research Summary

The research established a working template-based converter in both directions.
The remaining problem is proving faithful behavior across more of the shared
campaign, not finding a first usable save or building a second writer. Start
with [project status](../overview/project-status.md) for validated progress and
the [roadmap](../overview/roadmap.md) for priorities.

## What the research established

| Finding | Engineering result | Current authority |
|---|---|---|
| Both versions have understood slot containers and checksums | Patch one selected slot in an existing destination save | [SNES format](file-format-snes.md), [DS format](file-format-ds.md) |
| DeSmuME `.dsv` wraps a raw DS payload | Handle the wrapper separately from game state | [Conversion strategy](../overview/conversion-strategy.md) |
| Shared names, character fields, tech state and item IDs have corroborated mappings | Both writers transfer their confirmed, representable subsets with guards | [Mapping matrix](../overview/mapping-matrix.md) |
| Archive correlation alone misidentified HP/MP, level and combat fields | Runtime and ROM evidence supersede the old status interpretation | [Runtime corrections](../implementation/runtime-mapping-corrections.md), [character validation](../implementation/character-fidelity-validation.md) |
| Controlled native scenes identify bounded story, roster and pickup transitions | Experimental profiles transport recognized checkpoint families; the campaign profiles (the defaults) carry the whole event buffer | [Cathedral validation](../implementation/cathedral-checkpoint-validation.md), [rescue evidence](../implementation/rescue-progression-evidence.md) |
| Fair choices and resources affect later consumers | Validate event history and resource behavior separately, including converted continuations | [Fair-history validation](../implementation/fair-history-validation.md) |
| Unknown and DS-only state remains | Preserve all bytes outside explicit plan ownership | [Mismatch policy](../implementation/mismatch-policy.md) |

Confirmed offsets, implemented writes and observed gameplay are different kinds
of evidence. A parser accepting a save does not prove that its story state is
compatible with another save. A successful bounded continuation does not certify
the full campaign.

## How to read the evidence

Use the [sources register](sources.md) for external source IDs. Official product
pages establish version context; emulator documentation establishes wrapper
behavior. Inspectable editor code and community maps supplied early offset
leads. They are not authoritative where later ROM consumers or controlled
gameplay contradict them. Public saves supply parser and preservation cases,
but edited or chapter-labelled archives cannot establish single-variable
semantics on their own.

The [research index](../research/README.md) separates reusable findings,
historical investigations and deferred work. The
[field-family scoreboard](../implementation/reverse-engineering-scoreboard.md)
links current boundaries to their evidence. The
[question catalog](../implementation/open-questions-and-experiments.md) keeps
unresolved questions separate from completed discovery tasks.

## Corpus status and provenance

The earlier public-fixture search found usable raw SNES and DS saves. Local
ingestion includes FantasyAnime and Zophar SNES archives, a Deth Guild DS raw,
a shared Google Drive DS raw, and raw payloads extracted from GameFAQs Action
Replay containers. The source register retains those origins; the
[archive summary](../implementation/archive-corpus-summary.md) records corpus
membership, normalization and limitations. These are historical acquisition
results, not promises that external downloads remain available.

Controlled native and converted saves now provide the stronger behavior
evidence. Raw saves, ROMs, emulator states, extracted binaries and reference
checkouts remain ignored under `local-data/`; their public availability does
not authorize committing them. Commit curated findings, hashes and provenance.

Steam archive decryption succeeded and produced structural leads. Steam
conversion is later work (more game versions, in
[project completion](../../plans/project-completion.md#later-more-versions)), and its
inner layout is not semantically complete. See the
[deferred Steam record](../research/steam-save-decryption/README.md).

## What no longer directs the work

- Repeating broad save hunts or archive sweeps is not a prerequisite for a
  specific controlled experiment.
- The old proposal to implement a first planner or reverse skeleton is complete.
- DS EXP is confirmed; the old EXP-versus-level archive grouping used a
  misidentified level field.
- DS `0x0D41` has joined-character-mask evidence. The earlier Steam-derived
  “coarse story gate” label is historical and cannot replace that mapping.
- Progression bands can guide template selection, but cannot prove story
  equivalence or justify arbitrary event copying.

Further mappings should follow the
[controlled research methods](../implementation/reverse-engineering-plan.md)
and answer a concrete fidelity question from the active roadmap.
