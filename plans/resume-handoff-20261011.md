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
| Converted DS summit ascent, port 55420 | Frame 10510, map `08E`, native floor 1, position 23.4375/36.3125; Left32, three Down32 steps and Down16 reached the lower-ladder approach with protected state held | Qualify alignment and the lower-ladder climb, including actual floor transitions, before continuing |
| Converted SNES summit battle, port 55419 | Frame 12920 after one separately qualified NONE120; the ready-list guard stopped the phase; the image shows Lucca's command menu and “Free Lancer 32/110”; resources and saved state held | Qualify a separate Lucca turn against the actual menu and ready list; preserve both failed guards and unevaluated later checks |
| Native DS Hilt continuation, port 55418 | Frame 21430 after one Lucca Attack-opening A4 and one NONE30; the actual target grid highlights Edible Frog 99/150; party resources and saved state held | Qualify final confirmation with Lucca as the last ready owner, finish the encounter, then obtain ordinary world Save32/fresh reload and Frog non-repeat Save33/fresh reload |
| Native DS Marle growth preparation, port 55421 | Frame 4345 after a separately qualified R24; page 0 and a named Item menu are visible, including Mid-Potion quantity 12; native resources and saved state held | Qualify cursor navigation to Mid-Potion and inspect its actual recipient before healing or resuming growth |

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

The separate SNES passive observation adopted frame 12800 as raw data and
independently qualified a fresh before bracket. One NONE120 reached frame 12920,
then stopped at the first ready-list mutation. Full native resources and saved
state held; later cursor, profile, initializer and message predicates remain
unevaluated. The actual image shows Lucca's command menu. Its other eleven waits
remain unrun, and neither ready-list failure is rewritten as a passing result.

The separate lower-ladder approach consumed all five declared inputs and stopped
at the observed lower turn row. The western grass column and lower ladder are
distinct from the previously attempted upper ladder. All steps retained native
floor 1; no climb or floor transition was executed. Earlier no-displacement
failures and unused inputs remain unchanged.

Lucca's subsequent Attack opening changed the native stage and saved owner while
its actual image still showed MAIN. One separately qualified NONE30 then exposed
the named target grid and Edible Frog 99/150. That visual boundary stopped the
render phase even though raw guards passed; its second wait remains unrun.

The separate fixed-frame Item read added eleven source-bounded bytes per
paused copy and passed, with no input, time advance or screenshot. Page-forward
clamps against 248, so it cannot reset page 230 to zero. Page-back subtracts
eight with a zero clamp; physical input mapping and held-button repetition need
their own qualification before a long hold. No item navigation or heal is
accepted by this read.

One empirical R120 subsequently captured page 230 to 14, with complete native
resources and saved state held. Its first guard refused ten changed bytes in the
inherited 175-by-88-byte raw span. Those entries are not all confirmed initialized
actors; the original failure remains negative, and later page/control predicates
remain unevaluated. The actual Item panel stayed blank. A separate prospective
page-only profile retains the complete paired span as diagnostic data while
guarding its metadata, native battle resources, party, inventory and save state.
This adds no item-selection, healing or converter-write ownership.

The distinct continuation used the actual held-key state and consumed one R24.
Its new guards passed at page 0; the actual menu displays Athenian Water 3,
Ether 2, Mid-Ether 2, Panacea 8, Potion 2 and Mid-Potion 12. Earlier raw-entry
labels were not confirmed rendered names. Stored page 230 and normalized page 0
remained unchanged. The phase stopped before cursor navigation, selection or
healing, and the original R120 failure remains negative.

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
- `ds-A-prepared52-08e-10366-lowerroute-v1-terminal10510-lowerturn-positive-closed-v1.json`
- `snes-B12796-final-reviewed-result03.json`
- `snes-B12800-processing-closed12920-ROOT-v1.json`
- `ds-native-hilt69-21276-consumer-closed21396-v2.json`
- `ds-native-hilt69-21400-render-closed21430-v2.json`

The native Marle directory is
`local-data/runtime-probe/marle-silver-earring-20261010/`, with
`root-Marle4201-Item-page-readonly-closed-v1.json`. Original ROM bytes for seven
Item-control spans, 286 annotated entries and 25 literals were independently
matched. The separate page-lifetime review matches 26 spans, 422 instructions
and 164 literal bytes against the original ROM; initializer, persistence and
final-reset tails are explicitly partial. Focused checks verify read bounds and
refusal behavior; they do not verify a heal or expand converter write ownership.
The empirical page hold is retained separately in
`root-Marle4201-Item-Rhold-closed-v1.json`. Seven additional original input/remap
and repeat spans match 203 instructions and 32 literal bytes; they do not prove
the physical shoulder mapping or current execution cadence.
The separately qualified continuation is retained in
`root-Marle4321-Item-R24-closed-v1.json`.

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
`867917e31c5cfe7b89a347a4f4d1842d2e0be895`; these checks remain separate from
the gameplay gates above.
