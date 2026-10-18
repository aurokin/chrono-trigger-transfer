# Working process

Adopted October 16, 2026; the gameplay limits were lifted on October 17 (user decision).
This replaces the per-scene evidence protocol in
[campaign-transport.md](archive/campaign-transport.md) for all new work. Older
validation records stay valid; nothing needs to be replayed.

## Why it changed

From October 7 to 15 the project spent about 169 agent-hours on frame-by-frame
native and converted play. The converter gained three story steps, and only one
of them passed gameplay acceptance. Every story step needed its own hand-written
contract plus native and converted playthroughs on both platforms. At that rate
the campaign never finishes.

The 512-byte event buffer has the same layout on both platforms, so story
progress can be transported as a whole. Correctness can then be checked by
comparing converted output against native saves at sampled points, without
playing every step.

## Unit of work

A unit of work is a converter capability, such as campaign story transport or a
character family. A scene is not a unit of work. Each unit lands on master with
tests in one or a few commits.

## Validation tiers

| Tier | What | Cost | Required for |
|---|---|---|---|
| T0 | Unit tests, lint, types, complexity, byte invariants (unselected slots, checksums, unowned bytes exact) | seconds | every commit |
| T1 | Paired differential: convert a native save at a sample point and diff it against the other platform's native save at the same point. Every residual difference must fall in a classified bucket (player variance, DS-only, known encoding) | seconds per pair | every planner change; runs in `pytest` when the private corpus is present |
| T2 | Automated load smoke: boot the converted output, load the slot, reach field control, save, fresh-reload, compare | minutes per sample | each milestone, across the whole corpus, both directions |
| T3 | Gameplay: play converted or native saves in the emulator, including battles and long stretches of the campaign | as long as the question needs | to answer a written question (a T1/T2 finding, a story consumer, an ending, a native save the corpus lacks) |

A T3 session starts with a written question and ends with an answer: a planner
change, a classified bucket, a new corpus save, or a documented exclusion. Agents
may play any part of the game, battles included; the game is turn-based, so the
harness's input and RAM tools are enough.

## Sample corpus

Validation runs against a corpus of paired native SNES/DS saves spread across the
shared campaign. Raw saves stay under `local-data/corpus/`, which is ignored. The
committed manifest `data/sample_corpus.json` records each save's hash, story
counter, platform, provenance and pairing. Edited saves need a clear label and
cannot be the only evidence for a sample point.

Source saves in this order:

1. Existing data: earlier native runs on disk, public community saves, and saves
   produced by replaying published TAS movies.
2. Play, to fill a gap the existing data cannot cover. Each gap is a written
   question: target story point, platform and stopping condition.

Downloaded saves and movies are untrusted data. Each source goes into its own
directory under `local-data/corpus/incoming/<source>/`, and only the repository
adapters read the files.

## Budgets and hygiene

- Long runtime sessions commit or write a stop note at least every few hours, so a lost
  session costs little.
- Close emulator processes when a session ends (`pkill -f MacOS/RetroArch`).
- Evidence for a milestone is one page of Markdown at most, plus machine-readable
  JSON in `data/`. Record what a play session established, not a log of it.
- Keep one rolling handoff, [handoff.md](handoff.md), under 80 lines. Overwrite
  it; do not create dated copies. Old handoffs live in `plans/archive/`.
- Work on master or a branch merged the same day. Push master at the end of each
  session. No long-lived draft PRs.
- Run the T0 checks before every commit (see AGENTS.md).

## Definition of done

The project is done when every milestone in [project-completion.md](project-completion.md)
is checked:

1. Both directions pass T1 on every corpus sample point.
2. Both directions pass T2 on every corpus sample point, and a round trip
   (A → B → A) restores all owned state at every point.
3. DS-only state has an explicit preserve or restore policy.
4. A release package reproduces the advertised scope on declared versions.
