"""Collision-aware walking for owned Chrono Trigger runtime sessions.

``rom`` decodes exit tables and map planes from a local US SNES ROM on demand (nothing
ROM-derived is committed), ``field`` and ``world`` model the game's movement rules, ``live``
reads the planes and positions from a running SNES or DS session, ``walk`` executes plans
with frame-exact steps and ``route`` chains exits across rooms. See
docs/implementation/runtime-harness.md for commands, addresses and limits.
"""
