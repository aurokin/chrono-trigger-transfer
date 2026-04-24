# Research Program

This subfolder tracks evidence-gathering work that does not yet feed the
shipping converter.

It exists because the save-layer archive is now evidence-exhausted for several
open questions (DS `current_mp`, EXP, era/world at `0x204A`, story/event
flags, and the unexplained status-adjacent byte pairs). Those questions can
be attacked from different angles using raw material this repo already owns.

## Scope

Static and statistical reverse engineering that does not require new fixture
collection or manual playtesting.

Active streams:

- [nds-rom-analysis.md](/home/auro/code/chrono_trigger_transfer/docs/research/nds-rom-analysis.md)
- [snes-rom-cross-ref.md](/home/auro/code/chrono_trigger_transfer/docs/research/snes-rom-cross-ref.md)
- [statistical-corpus.md](/home/auro/code/chrono_trigger_transfer/docs/research/statistical-corpus.md)
- [action-replay-codes.md](/home/auro/code/chrono_trigger_transfer/docs/research/action-replay-codes.md)
- [ds-runtime-ram-crosswalk.md](/home/auro/code/chrono_trigger_transfer/docs/research/ds-runtime-ram-crosswalk.md)
- [ds-steam-gate-alignment.md](/home/auro/code/chrono_trigger_transfer/docs/research/ds-steam-gate-alignment.md)
- [steam-save-decryption/README.md](/home/auro/code/chrono_trigger_transfer/docs/research/steam-save-decryption/README.md)
- [steam-save-decryption/plan.md](/home/auro/code/chrono_trigger_transfer/docs/research/steam-save-decryption/plan.md)

## Relationship To Existing Plans

This program extends, it does not replace,
[docs/implementation/reverse-engineering-plan.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/reverse-engineering-plan.md)
and
[docs/implementation/reverse-engineering-scoreboard.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/reverse-engineering-scoreboard.md).

The save-layer plan still owns:

- the corpus-based hypothesis testing loop,
- controlled-fixture family design,
- the field-family scoreboard.

This research program adds non-save-layer attack paths against the same open
questions. Findings from here flow into the scoreboard, not around it.

## Non-Goals

- Widening shipping write ownership directly from research artifacts.
- Treating ROM offsets as repo-owned truth without the existing promotion
  gate.
- Running manual playtesting — that work belongs in controlled fixtures, not
  here.
- Collecting new user saves.
- Enabling any research artifact in `src/`, `data/`, or `schemas/` without
  the promotion gate below.

## Posture

Research findings are evidence, not contract. They stay in this subfolder
until each field-family finding passes the existing promotion gate:

1. A candidate offset or mapping exists.
2. The behavior is reproduced on a controlled artifact (fixture or ROM code
   path).
3. An automated test exists.
4. The finding is documented in repo-owned docs.

Until then, findings live here and the shipping code continues to preserve
opaque bytes.

## Source-Of-Truth Boundary

Repo-owned truth lives under:

- [docs/implementation/](/home/auro/code/chrono_trigger_transfer/docs/implementation)
- [data/](/home/auro/code/chrono_trigger_transfer/data)
- [schemas/](/home/auro/code/chrono_trigger_transfer/schemas)
- [src/](/home/auro/code/chrono_trigger_transfer/src)

Research working material lives under:

- [docs/research/](/home/auro/code/chrono_trigger_transfer/docs/research)
- `local-data/rom-analysis/` (gitignored artifact workspace; created on
  demand by each stream)

Promotion flows research → implementation docs → code, never the other
direction.

## Stream Priority

1. **NDS ROM static analysis.** Highest leverage. One careful disassembly
   session can resolve MP, EXP, era/world, story/event flags, and several
   unexplained byte-pair questions in a single pass.
2. **Statistical corpus pass.** Cheap; runs in parallel with Stream 1;
   narrows candidate regions even if nothing is fully resolved.
3. **SNES ROM cross-reference.** Only needed if Stream 1 leaves
   era/world-mapped gaps.
4. **Action Replay DS code mining.** The first pass is now complete. It
   narrowed the likely save-backed RAM band and produced named Stream 1
   anchors, but it remained evidence-poor for story/event and era semantics.
5. **Steam save decryption.** Active, and the outer decryption barrier is now
   broken for the archived Steam corpus using an executable-derived key
   schedule corroborated by `ChronoMod`. The remaining work is inner-layout
   mapping and live-save validation, not first-pass crypto guessing.
6. **DS / Steam gate alignment.** Active as a cross-corpus support stream.
   The first useful result is a shared mask-like ladder between DS
   `slot+0x0D41` and Steam `0x0B18`, with the DS byte still treated as a
   candidate/template-selection signal rather than write-owned truth.

## Working Rules

- Every stream note names the questions it is trying to answer, not the
  range of bytes it is exploring.
- Record negative results explicitly so the same path is not re-walked.
- Do not pre-commit research tooling to the shipping tree. Experimental
  scripts live under `local-data/rom-analysis/` until there is a real
  shipping need.
- A stream exits when every listed question has either a promoted field,
  a clear freeze/preserve decision, or an honest "not resolvable by this
  method" note.
- Findings are promoted one field at a time, not in bundles, so the
  scoreboard can carry partial progress.

## Tooling Assumptions

Most streams assume the following are available locally:

- `ndstool` or the Python `ndspy` library for NDS ROM unpacking
- `ghidra` (preferred) or `radare2` for ARM9 disassembly
- Python 3 with `numpy`, `scipy`, `pandas`, `scikit-learn` for statistical
  work
- The existing `uv run ct-convert ...` inspector for cross-checking
  research-derived offsets against real saves

Install commands and version notes belong in the individual stream notes so
each stream can be picked up independently.

## Definition Of Done For The Whole Program

This research program is successful when:

- every open question currently labelled `candidate` or `unknown` in the
  scoreboard has either a promoted finding or an explicit "research cannot
  close this without new fixtures" decision,
- every stream leaves a short working-conclusions note behind, and
- the shipping code surface only widens via the existing promotion gate.
