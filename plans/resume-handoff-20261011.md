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
| Converted DS summit ascent, port 55420 | Frame 10270, map `08E`, native floor 1; ordinary Up8 moved north and slightly west, failing the prospective exact-X guard | Use a separately reviewed northward walking scope; qualify the ladder and any native floor transition before continuing |
| Converted SNES summit battle, port 55419 | Frame 12780; Marle's MAIN Attack hand is visible; live enemy slot 6 has 32/110 HP while the displayed 110/110 panel is stale | Open the target selector once, inspect current native target and rendering, then qualify the final action separately |
| Native DS Hilt continuation, port 55418 | Frame 21118 after one ordinary Attack confirmation; party HP 179/119/217 and MP 16/12/2 held; no damage result yet | Observe the pending battle result, finish the remaining encounter and obtain ordinary world Save32/fresh reload and Frog non-repeat Save33/fresh reload |
| Native DS Marle growth preparation, port 55421 | Frame 4155; Crono's Item row is visibly selected, released input and Item-open gate captured; party HP 116/208/177 and MP 32/27/10 held | Open Item, inspect the actual MidPotion entry and recipient, heal Crono, then resume the separately declared growth experiment |

The ascent's first guard failure is **lateral movement**, not absence of
northward movement. Its unused second Up8 remains unrun. The earlier SNES
field-buffer guard failure also remains negative; independent native comparisons
do not change that result. Native DS post-confirmation queue bytes do not prove
command execution. No new save was produced by these checkpoints.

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
- `snes-B12750-render-reviewed-result01.json`
- `ds-native-hilt69-21080-command-final21114-execution-index21118-v3.json`

The native Marle directory is
`local-data/runtime-probe/marle-silver-earring-20261010/`, with
`root-Marle4143-MAIN-Item-render-closed4155-v1.json`. Original ROM bytes for seven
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
not registered with the thread. Passing software checks remain separate from
the gameplay gates above.
