# Runtime Probe

Put emulator runtime fixtures, copied emulator memory cards, temporary ROM/save
pairs, and live verification output here.

Suggested layout:

```text
local-data/runtime-probe/
  <experiment>-<date>/
```

Runtime probe inputs and outputs are ignored by git. Capture reproducible
commands, hashes, and non-infringing conclusions in tracked docs instead.

Create sessions with the [runtime harness](../../docs/implementation/runtime-harness.md);
it follows the [isolated runtime protocol](../../docs/implementation/retroarch-runtime-validation.md)
and feeds the [reload checker](../../docs/implementation/runtime-reload-validation.md).
Keep each experiment's inputs, manifests, captures and normal-save descendants
separate. Preserve frozen evidence and record process ownership before launching
or cleaning up runtimes. Folder existence does not mean a runtime is active.
