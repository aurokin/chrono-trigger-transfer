# Roadmap

Updated October 16, 2026. [Current status](project-status.md) ·
[Milestones](../../plans/project-completion.md) · [Process](../../plans/process.md)

The goal is faithful shared-campaign SNES ↔ DS continuation with explicit
handling of platform differences.

## Strategy

Story progress is transported as a whole, not one scene at a time. The event
buffer has the same 512-byte layout on both platforms, and no
platform-specific flag encoding has been found through Denadoro. One campaign
planner owns that buffer, plus locations, party availability and keys. The
work that remains is classifying the exceptions: excluded and scene bytes,
DS-only state, and keys that map by item rather than position.

Correctness comes from a corpus of paired native saves across the whole game:

- T1: offline diffs against the native save at the same point.
- T2: automated load smoke tests.
- T3: targeted gameplay only where those two leave a question.

[process.md](../../plans/process.md) defines the tiers and budgets.

## Order of work

1. **Corpus (M2) and differential harness (M3).** Measure how far a wholesale copy
   already is from native at each sample point before writing the planner.
2. **Campaign planner for world saves (M4)** and **load smoke (M5)**.
3. **Other save kinds (M6)**, then **retire the per-step planners (M7)**.
4. **DS-only policy (M8)** and **character/household families (M9)**.
5. **Release (M10).**

## What “trustworthy and complete” means

| Milestone | Release claim |
|---|---|
| Bounded experimental tool (current) | Partial fields and recorded story steps through `66` |
| Campaign experimental (after M5) | Story transport at any world save across the corpus, T1/T2-verified |
| Shared-campaign completion (after M9) | All save kinds, DS-only policy, character families |
| Release (M10) | Independently reproduced advertised scope on declared versions |

Other games, Steam as a shipping target, a GUI and generalized plugin architecture
are out of scope. See [future notes](../future/phases-and-architecture.md).
