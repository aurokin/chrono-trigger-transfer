# Deferred Extensions

Chrono Trigger SNES ↔ DS transport is the active product. Both directions use
the existing adapter → IR → planner → explicit plan → writer pipeline. Current
priorities belong in the [roadmap](../overview/roadmap.md) and
[task board](../../plans/task-board.yaml); architecture and ownership are in the
[implementation plan](../implementation/implementation-plan.md) and
[mapping matrix](../overview/mapping-matrix.md).

Multi-game support, Steam/PlayStation/mobile conversion, savestate conversion,
and synthesis of a blank destination save are deferred. Research into another
version may provide evidence without enabling a new shipping format.

If another game is eventually added, give it a sibling package under
`src/saveconv/games/`. Reuse format-independent byte utilities, plans, policies,
and reports; keep each game's offsets, dictionaries, semantic model, and
writers separate. Do not add generic RPG models or plugin interfaces before
there is a concrete second game to support.

Template patching and blank-slot synthesis have different ownership requirements.
A future synthesis mode must explicitly define every required byte; it cannot
inherit permission to zero unknown fields from the current patch writer.

The reverse writer and shared pipeline are implemented. Broader character
behavior, shared-campaign progress and a reproducible limited release are
current SNES/DS work, not deferred platform extensions. They do not require a
new generic architecture phase.
