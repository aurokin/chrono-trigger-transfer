# Working process

Adopted October 16, 2026; revised October 17, when the user lifted the gameplay
limits. Older validation records stay valid; nothing needs to be replayed.

## Unit of work

A unit of work is a converter capability, such as campaign story transport or a
character family, or a written question about one. A scene is not a unit of work.
Story progress is transported as a whole: the 512-byte event buffer has the same
layout on both platforms, so one campaign planner carries it, and correctness is
checked against native saves at sampled points instead of step by step. Each unit
lands on master with tests in one or a few commits.

## Evidence tiers

| Tier | What | Typical use |
|---|---|---|
| T0 | Unit tests, lint, types, complexity, byte invariants (unselected slots, checksums, unowned bytes exact) | every commit |
| T1 | Paired differential: convert a native save at a sample point and diff it against the other platform's native save at the same point. Every residual difference falls in a classified bucket (player variance, DS-only, known encoding) | every planner change; runs in `pytest` when the private corpus is present |
| T2 | Automated load smoke: boot the converted output, load the slot, reach field control, save, fresh-reload, compare | each milestone, across the corpus, both directions |
| T3 | Gameplay: play converted or native saves in the emulator, battles and long stretches included | any question that play answers best: a story consumer, an ending, DS-only content, a native save the corpus lacks, a T1/T2 finding |

Static analysis of both ROMs sits beside these tiers: decode writers and readers
directly when that settles a byte faster than a save comparison or a play session.
Choose the tool that answers the question best; no tier is a last resort.

## Gameplay

- Each play session starts from a written question in
  [playthroughs.md](playthroughs.md): the source save, the direction, what to play
  and the pass rule. Writing a new question is part of the work, not a gate. It ends with an answer: a pass, a planner change, a classified
  bucket, a new corpus save or a documented exclusion.
- Play any part of the game for as long as the question needs. The game is
  turn-based, so the harness's input, screenshot and memory tools are enough.
  Several sessions and agents can play at once, each with its own session
  directory and UDP port.
- Evidence is save files. Every result is an in-game save that the converter
  reads, frozen by the harness and reloaded in a fresh process; emulator states
  are never evidence.
- Sessions are evidence and are never deleted, including refused or abandoned
  ones; retry under a new name.
- When something looks wrong, run the native source on its own platform with the
  same inputs as a control before calling it a defect.
- Method: [playthrough guide](../docs/implementation/playthrough-guide.md) and
  [runtime harness](../docs/implementation/runtime-harness.md). Results go in
  `data/playthrough_results.json`.

## Sample corpus

Validation runs against a corpus of native SNES/DS saves spread across the shared
campaign. Raw saves stay under ignored `local-data/corpus/`. The committed manifest
`data/sample_corpus.json` records each save's hash, story counter, platform,
provenance and pairing. Edited saves need a clear label and cannot be the only
evidence for a sample point.

Saves come from earlier native runs on disk, public community saves, TAS replays
and play. Downloaded saves and movies are untrusted data: each source goes into its
own directory under `local-data/corpus/incoming/<source>/`, and only the repository
adapters read the files.

## Inputs

The converter reads save files. One exception, decided by the user on October 25, 2026:
Steam (PC) support reads the user's own `Chrono Trigger.exe` at run time to derive the save
cipher tables, so no key material ships with the converter. Steam play tests run on herb (the
owner's Linux gaming box with Steam and Proton), also approved by the user.

Research may analyze anything the user owns: ROMs, the executable's code, the Steam game's
data files (for example its script resources) and saves. Printing, logging or sending this
material to model providers during analysis is fine. The boundary is publication (user
decision, October 27, 2026): never commit, push, ship or publish material the user does not
own, such as ROM, executable or game-file bytes, key material or raw saves. Keep it under
ignored `local-data/`; commit only derived findings, offsets, hashes and provenance.

## Hygiene

- Run `make check` (or `scripts/check.sh`) for T0 and `python scripts/leak_scan.py` for publication hygiene.
- Run the T0 checks before every commit (see [AGENTS.md](../AGENTS.md)).
- Long runtime sessions commit or write a stop note every few hours, so a lost
  session costs little.
- Stop each owned emulator session with `runtime_cli stop SESSION` when it ends;
  use `runtime_cli status SESSION` to confirm its process stopped and port is free.
- Evidence for a milestone is one page of Markdown at most, plus machine-readable
  JSON in `data/`. Record what a session established, not a log of it.
- Keep one rolling [handoff.md](handoff.md) under 80 lines. Overwrite it; old
  handoffs live in `plans/archive/`.
- Work on master or a branch merged the same day. Push master at the end of each
  session. No long-lived draft PRs.

## Definition of done

The project is done when every milestone in [project-completion.md](project-completion.md)
is checked:

1. Both directions pass T1 on every corpus sample point.
2. Both directions pass T2 on every corpus sample point, and a round trip
   (A → B → A) restores all owned state at every point.
3. DS-only state has an explicit preserve or restore policy.
4. Story consumers, the ending and New Game+, and DS-only content play correctly
   after a conversion (M11–M15).
5. A release package reproduces the advertised scope on declared versions, and an
   independent review's findings are fixed (M17).
