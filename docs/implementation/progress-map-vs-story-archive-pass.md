# Progress Map-vs-Story Archive Pass

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

Historical archive-only research. Later [progress validation](progress-validation.md)
establishes location layouts and bounded checkpoint ownership. The candidate
hotspots and priorities below describe this earlier pass, not the current map
or work queue. Story state is now carried whole by the campaign profiles (M4,
October 17, 2026). They treat DS `0x204A` as a save-mode byte (`5` world, `3`
field, `2` End of Time), not as an era field.

This note records the first Phase 1 archive-only pass on the highest-priority
reverse-engineering stream: separating DS location/progression bytes from
story/event-heavy state.

It uses only the existing public/local archive. No new fixtures were collected
for this pass.

## Inputs

- `local-data/agent-ingest/claude-findings/ds-binary-diff-summary.md`
- `local-data/agent-ingest/claude-findings/ct-012-story-hotspots.md`
- `local-data/agent-ingest/claude-findings/saves/gamefaqs/chrono-trigger.18484__vs__18485.compare.json`
- archive-only compare runs across:
  - `18485.raw -> 18486.raw`
  - `18486.raw -> 18490.raw`
  - `18484.raw -> 18490.raw`

## Pairs Reviewed

### `18484 -> 18485`

Known semantic changes:

- party growth `Crono / Marle` -> `Crono / Marle / Lucca`
- gold increase
- timer increase
- map change `496 -> 474`
- position change `(53, 29) -> (11, 60)`

Usefulness:

- still the best current staged progression pair
- not clean enough to isolate story-only state

### `18485 -> 18486`

Known semantic changes:

- slot 1 party change `Crono / Marle / Lucca` -> `Crono / Frog / Robo`
- timer increase
- resource changes

Usefulness:

- good for showing which unknown regions churn even when map/position stay fixed
- still contaminated by party and resource changes

### `18486 -> 18490`

Known semantic changes:

- slot 1 party change back to `Crono / Marle / Lucca`
- slot 2 and slot 3 map/position changes
- timer increase
- resource changes

Usefulness:

- good for confirming recurring unknown clusters across later staged saves
- not suitable for story-only promotion

### `18484 -> 18490`

Known semantic changes:

- broad progression jump
- party growth / roster changes
- resource changes
- map/position changes
- timer increase

Usefulness:

- useful only as a "far apart" contrast pair
- too contaminated to isolate additional semantics

## Archive-Only Findings

## 1. The current archive still does not isolate story-only bytes

Every useful public pair changes multiple semantic domains at once:

- party
- resources
- timer
- sometimes map and position

So the current archive can narrow search regions, but it still cannot justify
promoting new story/event ownership on its own.

## 2. The original `0x0D00..0x0FFF` lead is too narrow by itself

The current compare series still supports that region as interesting, but the
later staged pairs show recurring unknown churn beyond it.

The archive now argues for a broader working view:

- the current progress/story problem is not one tiny hotspot
- it is a set of recurring unknown clusters spread across later slot-local regions

## 3. Recurring unknown clusters do emerge across the staged GameFAQs series

The strongest recurring slot-local unknown clusters in slot 1 are:

- `0x10AF..0x1163`
- `0x13FB..0x15E2`
- `0x1818..0x18AB`

The first staged pair also shows a strong transitional cluster around:

- `0x1203..0x1317`

That cluster does not recur as cleanly across the later pairs, so it is better
treated as stage-specific supporting evidence rather than the next primary probe
target.

## 4. The `0x204A` neighborhood remains important, but still not solved

The archive continues to point at the era/timer-mirror neighborhood:

- `0x204A` remains the current era/world candidate
- recurring later-pair churn appears nearby around `0x2052`
- a smaller recurring tail of unknown changes appears near `0x2138`

This keeps the `0x2000..0x21FF` region in scope, but still does not promote any
new write-safe semantics beyond the already-owned timer mirror.

## 5. Read-safe progress fields explain only a small part of the total diff

The known read-safe fields:

- timer
- map
- packed position

do not account for most of the unknown slot-local change surface in these pairs.

That supports the existing conclusion that substantial progression or
story-adjacent state lives outside the currently promoted read-side progress
cluster.

## Working Conclusion

After this archive-only pass, the honest CT-012 posture is:

- map and packed position remain read-safe but preserve-target on writes
- `0x204A` remains a candidate, not a promoted field
- story/event-heavy state is still unresolved
- the current archive is good enough to guide the next fixture design, but not
  good enough to close the problem

## Implication For Controlled Fixtures

The next controlled `progress-map-vs-story` fixture should be designed to
separate these cases explicitly:

1. map change without story advancement
2. story advancement without party/resource churn if possible
3. progression change with map held as stable as practical

The first ranges to watch in those controlled pairs should be:

- `0x10AF..0x1163`
- `0x13FB..0x15E2`
- `0x1818..0x18AB`
- `0x204A..0x2138`

The older `0x0D00..0x0FFF` lead should remain in the watch list, but not as the
only primary target.

## Promotion Decision

This archive-only pass does **not** justify:

- new story/event field promotion
- new write ownership for map or position
- promotion of `0x204A` beyond candidate status

It does justify:

- keeping `progress-map-vs-story` as the top controlled-fixture family
- widening the watch window beyond the original `0x0D00..0x0FFF` lead
- treating the current public archive as near-exhausted for CT-012 without a
  cleaner single-variable pair
