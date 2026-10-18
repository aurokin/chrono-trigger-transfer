# Deferred Extensions

Chrono Trigger SNES ↔ DS transport is the active product. Both directions use
the adapter → IR → planner → explicit plan → writer pipeline. Priorities belong in
the [milestones](../../plans/project-completion.md); architecture and ownership are in
the [implementation plan](../implementation/implementation-plan.md) and
[mapping matrix](../overview/mapping-matrix.md).

## More versions of this game

The long-term goal is more versions of Chrono Trigger: Japanese SNES, Japanese and
European DS (European DS is multilingual), and the PC (Steam) and mobile releases. The
converter works on battery save files, not emulator states, so any emulator, flash cart
or dump that writes the standard save is covered once its version is. Each version needs
its slot layout, checksum, item and text tables confirmed from its ROM and native saves,
then its own corpus, differential and load smoke. The PC and mobile save formats are not
yet known to match either; the [Steam research](../research/steam-save-decryption/README.md)
records what is known.

## Out of scope

Other games, savestate conversion and synthesis of a blank destination save.

If another game is ever added, give it a sibling package under `src/saveconv/games/`.
Reuse format-independent byte utilities, plans, policies and reports; keep each game's
offsets, dictionaries, semantic model and writers separate. Do not add generic RPG models
or plugin interfaces before there is a concrete second game.

Template patching and blank-slot synthesis have different ownership requirements.
A synthesis mode would have to define every required byte; it cannot inherit
permission to zero unknown fields from the current patch writer.
