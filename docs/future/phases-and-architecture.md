# Deferred Extensions

Chrono Trigger SNES ↔ DS transport is the active product. Both directions use
the existing adapter → IR → planner → explicit plan → writer pipeline. Current
work and ownership belong in the [implementation plan](../implementation/implementation-plan.md)
and [task board](../../plans/task-board.yaml).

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

The old reverse skeleton and architecture task lists were removed because their
useful boundaries are implemented and documented in the active plan. Reverse
coverage now advances through verified mappings, not another architecture phase.
