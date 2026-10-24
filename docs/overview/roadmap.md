# Roadmap

Updated October 24, 2026. [Current status](project-status.md) ·
[Milestones](../../plans/project-completion.md) · [Process](../../plans/process.md)

The goal is faithful shared-campaign SNES ↔ DS continuation with explicit
handling of platform differences. The [milestones](../../plans/project-completion.md)
are the checklist; this page explains the strategy behind them.

## Strategy

Story progress is transported as a whole, not one scene at a time. The event
buffer has the same 512-byte layout on both platforms. One campaign planner owns
that buffer, plus locations, party availability, keys and the Epoch, and derives the
DS join and era bytes from their DS ROM writers. DS-only state the SNES cannot hold
travels in the restoration sidecar.

Evidence comes from four sources, chosen by which answers a question best:

- Static analysis of both ROMs: the writers and readers of each byte.
- T1: offline diffs against native saves at the same story point.
- T2: automated load, save and fresh-reload smoke tests over the corpus.
- T3: gameplay after a conversion, battles and long stretches included.

[process.md](../../plans/process.md) defines the tiers.

## Order of work

1. **Done (M1–M11, M16).** Corpus, differential, campaign planner for world and
   save-point saves, load smoke, retirement of the per-step planners, DS-only policy,
   character and household families, release checks, Epoch state, and engineering
   (installed-package, cross-platform and fuzz tests).
2. **Done (M12–M15).** Story scenes after a conversion at
   16 points, the ending and New Game+, DS-only content after a round trip, and a
   native first-cycle DS run of the late game so that T1 covers `6C`–`D6`.
3. **Done (M17–M18).** Independent review findings fixed; all twelve late pairs
   smoke both ways and ten converted late saves pass play and return checks.
   Publishing a release is the user's call.
4. **Later: more game versions** (Japanese SNES, Japanese and European DS, PC and
   mobile), working from battery saves only.

<a id="what-trustworthy-and-complete-means"></a>

## Release claims

| Stage | Claim |
|---|---|
| M1–M11 | Campaign transport at any world or save-point save through `D6`, T1/T2-verified on the sampled corpus; Epoch flight played after conversion |
| M12–M15 complete | Story consumers, the ending and New Game+, and DS-only content play correctly after a conversion |
| M17 complete | An independent review's findings are fixed; publishing a release is the user's call |
| M18 complete | Native late pairs through `D6` pass T2 both ways; ten late conversions pass played continuation and return checks |

Other games, savestate conversion, a GUI and a generalized plugin architecture are
out of scope. See [future notes](../future/phases-and-architecture.md).
