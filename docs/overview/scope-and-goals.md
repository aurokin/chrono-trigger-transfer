# Scope and Goals

Transport a Chrono Trigger playthrough between SNES and DS, including the state
needed to continue playing. The package provides a CLI and Python conversion
pipeline in both directions. [Current support](project-status.md) is partial;
the [mapping matrix](mapping-matrix.md) records the exact boundary and the
[roadmap](roadmap.md) defines completion gates.

Patch one selected slot in a destination template, resolve mappings and losses
explicitly, recompute that slot's checksum, and preserve unrelated bytes.
Inputs are SNES raw SRAM and DS raw cartridge saves; DeSmuME `.dsv` is handled
through a wrapper adapter. A known-good destination template is required.

Faithful transport means more than a file that parses or loads. Character,
inventory, learned-tech, story, location, era, and party-availability state must
agree with the source or have an explicit, accepted loss. The
[process](../../plans/process.md) defines how that is validated; the
[milestones](../../plans/project-completion.md) record status.

The current scope is the US SNES and US DS releases. Other versions of the game
(Japanese SNES, Japanese and European DS, PC and mobile) are later work, each once its
save layout is confirmed. Out of scope: other games, savestate conversion, blank-save
synthesis, and invented values for unknown fields. See
[deferred extensions](../future/phases-and-architecture.md) for the retained
architecture boundary.
