# October 11 continuation handoff

The implementation remains partial. The scoped Marle Silver Earring transport
and receiving return cycles are complete in
[the observation record](../docs/implementation/native-marle-silver-observation.md).
Actual converted Denadoro summit returns, native DS Hilt world saves and the
remaining campaign gates are still open. The
[completion ledger](project-completion.md) defines the full target.

## Retained continuation checkpoints

These are historical paused checkpoints, not instructions to replay their
inputs. Later journal entries take precedence. Runtime readers remain bound to
main revision `2af3dddeeb2af940ffe4ea13ec465de42cda0a77`; the draft implementation
branch was at `89b88a2c4678704e2357d8ed8f1dfb4196ef8693` before this handoff.
All raw payloads and runtime helpers remain ignored under `local-data/`.

| Session | Closed checkpoint | Next work |
|---|---|---|
| Converted DS summit ascent, port 55420 | Frame 10318, map `08E`, native floor 1, position 26.4375/20.4375; the first Right16 had no east displacement | Qualify an approach from below the ladder and any native floor transition before continuing |
| Converted SNES summit battle, port 55419 | Frame 12796; Marle Attack target 6 is selected, the image reads “Free Lancer 32”; native MAX HP is 110 | Qualify the final action separately against current target, resources and readiness |
| Native DS Hilt continuation, port 55418 | Frame 21272; the image shows highlighted Edible Frog 99/150, matching target 5; enemy HP changed during the render wait and the strict resource guard stopped it | Qualify Marle's final action against the observed 99 HP, finish the encounter and obtain ordinary world Save32/fresh reload and Frog non-repeat Save33/fresh reload |
| Native DS Marle growth preparation, port 55421 | Frame 4201; Item panel remains blank, page 230; native list entry 5 contains MidPotion quantity 12; party HP 116/208/177 and MP 32/27/10 held | Establish ordinary page navigation to the populated entries, inspect actual item and recipient, heal Crono, then resume the growth experiment |

The ascent's first guard failure is **lateral movement**, not absence of
northward movement. Its unused second Up8 remains unrun. The earlier SNES
field-buffer guard failure also remains negative; independent native comparisons
do not change that result. Native DS post-confirmation queue bytes do not prove
command execution. No new save was produced by these checkpoints.

The later ascent scope consumed exactly four Up8 steps and stopped on its first
no-displacement result. Native ladder code supports particular floor transitions;
sampled terrain and static code do not prove the current collision query or
authorize a forced floor write. The Item-opening input executed once. Its first
after-reader refused an unexpected capture journal event before connecting;
a separately reviewed read-only observer captured frame 4159 without replaying
the input. Its positive result does not replace the original refusal.

The eastward phase stopped after one Right16; its remaining three inputs stay
unrun. The native DS render wait consumed one NONE30 and retained enemy HP
150 to 99; this observation does not establish which command caused the damage.
The second wait remains unrun. Item rendering likewise consumed one NONE30;
its checkpoint writer omitted the paired reader's two capture events and refused
before writing. A file-only closure retains all six actual events and both
failures; the premature second before-reader refused before connecting. No
second wait or item use occurred.

The native DS Marle battle has live Marle HP 208, while the saved character
shadow still has 214. Preserve that distinction. Static Item code establishes a
native inventory debit before enqueue; it does not establish the healing
formula, current HP writer or canonical inventory copyback. A historical capped
heal is not a prediction for Crono's current 116/247 HP.

## Evidence and continuation rules

The experiment audit directory is
`local-data/runtime-probe/native-denadoro-summit-20261008/audit/`. Its immutable
checkpoint records include:

- `ds-A-prepared52-08e-10262-north-v1-terminal10270-pureNorth-negative-closed-v1.json`
- `ds-A-prepared52-08e-10302-ladder-v1-terminal10318-noEast-negative-closed-v1.json`
- `snes-B12784-render-reviewed-result01.json`
- `ds-native-hilt69-21242-render-closed21272-v2.json`

The native Marle directory is
`local-data/runtime-probe/marle-silver-earring-20261010/`, with
`root-Marle4171-Item-render-closed4201-v2.json`. Original ROM bytes for seven
Item-control spans, 286 annotated entries and 25 literals were independently
matched. Focused checks verify read bounds and refusal behavior; they do not
verify a heal or expand converter write ownership.

Each newly released finite phase requires a fresh paused before observation,
one completed production input, immediate complete paired raw capture before
semantic guards, one actual screenshot, a separate personal image inspection
and an immutable journal before dependent input. First failures stop the phase;
later predicates remain unevaluated and unused inputs stay unrun. Reuse the
source-grounded readers and review focused changes instead of repeating completed
experiments. Never replace unknown fields with inferred values.

The draft PR is <https://github.com/aurokin/chrono_trigger_transfer/pull/1>.
T3 thread linking returned `Authentication required` on October 11; the PR is
not registered with the thread. All three hosted CI jobs pass at draft revision
`d0fc4059d36ae212a574b86c365ffba3a97c1f1c`; these checks remain separate from
the gameplay gates above.
