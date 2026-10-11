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
| Converted DS summit ascent, port 55420 | Frame 10366, map `08E`, native floor 1, position 27.4375/22.4375; Down16 and the first Right16 moved, the second Right16 had no east displacement | Qualify a further approach below the ladder and any native floor transition before continuing |
| Converted SNES summit battle, port 55419 | Frame 12800 after one Marle final A4; the image reads “Free Lancer 32/110”; a source-shaped queue entry was captured, followed by a ready-list guard failure | Review a separate battle observation profile against the actual ready list; preserve the failed guard and unevaluated later checks |
| Native DS Hilt continuation, port 55418 | Frame 21396 after one separately reviewed NONE120; an actual Lucca MAIN menu is visible; party resources, enemy HP 99/150 and 150/150, and saved state held | Qualify Lucca's next command, finish the encounter, then obtain ordinary world Save32/fresh reload and Frog non-repeat Save33/fresh reload |
| Native DS Marle growth preparation, port 55421 | Frame 4201; Item panel remains blank, page 230; stored page/cursor is 230/0 and native upper-page bound is 248; list entry 5 contains MidPotion quantity 12; party HP 116/208/177 and MP 32/27/10 held | Establish ordinary page-back navigation to populated entries, inspect actual item and recipient, heal Crono, then resume the growth experiment |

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

The subsequent southern approach consumed Down16 and two Right16 steps. Its
first two steps moved; the third stopped on no east displacement. The final
Up32 remains unrun. Both final battle confirmations executed once. The SNES
queue snapshot precedes the first ready-list refusal; later cursor and other
owner checks remain unevaluated. The DS confirmation's native owner change
does not establish an actual Lucca command menu or resolved damage.
The later battle observation consumed one NONE120 and stopped at the first
actual Lucca MAIN menu, with no HP change. Its other eleven waits remain unrun.

The separate fixed-frame Item read added eleven source-bounded bytes per
paused copy and passed, with no input, time advance or screenshot. Page-forward
clamps against 248, so it cannot reset page 230 to zero. Page-back subtracts
eight with a zero clamp; physical input mapping and held-button repetition need
their own qualification before a long hold. No item navigation or heal is
accepted by this read.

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
- `ds-A-prepared52-08e-10318-southapproach-v1-terminal10366-noEast-negative-closed-v2.json`
- `snes-B12796-final-reviewed-result03.json`
- `ds-native-hilt69-21276-consumer-closed21396-v2.json`

The native Marle directory is
`local-data/runtime-probe/marle-silver-earring-20261010/`, with
`root-Marle4201-Item-page-readonly-closed-v1.json`. Original ROM bytes for seven
Item-control spans, 286 annotated entries and 25 literals were independently
matched. The separate page-lifetime review matches 26 spans, 422 instructions
and 164 literal bytes against the original ROM; initializer, persistence and
final-reset tails are explicitly partial. Focused checks verify read bounds and
refusal behavior; they do not verify a heal or expand converter write ownership.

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
`71859be61e69e18d9a6e964b080d5123a115e5d9`; these checks remain separate from
the gameplay gates above.
