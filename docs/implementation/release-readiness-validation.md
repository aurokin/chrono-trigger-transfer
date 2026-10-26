# Release readiness (M24–M29)

October 25, 2026. [Machine-readable record](../../data/release_readiness.json). Briefs
and evidence stay under ignored `local-data/runtime-probe/release-20261024/`. The user
chose a release over more game versions once every gap is verified.

- **M24 play:** the nine DS-only Blackbird pieces returned after a SNES recovery were
  equipped from the bag and used against Magus; the uncapped Gold Earring gives base +
  50% on both platforms through level-ups; conversions into slots 2 and 3 load from the
  game's file menu on both platforms with the other slots untouched; a converted SNES New
  Game+ start plays on DS to Manolia Cathedral's save point with every event but `0x060`
  equal to native. The played round trips came back byte-identical. The converted New
  Game+ file has no title "New Game +" entry and a different attract sequence: both
  follow the destination file's settings, which stay the template's (Oct 19 decision).
- **M25 battle consumers:** both platforms rebuild evade and battle attack; SNES rebuilds
  max HP and defense, DS reads them stored. Native saves are consistent, so the rule
  stays; the boundary is documented in the operator guide.
- **M26 review:** one blocker, fixed (`5af6b36`): a Blackbird recovery made on DS before
  export duplicated DS-only stash gear on every round trip. 5,508 installed-wheel
  conversions were otherwise clean.
- **M27 package:** 1.0.0 release candidate (`c305add`): LICENSE, version from metadata,
  restricted source archive, README quickstart, reordered operator guide, CHANGELOG and
  [release notes](../release-notes-1.0.0.md); 102 installed-wheel conversions identical.
- **M28 cleanup:** net −295 lines, no broken links, no profile ID removed (`8f93296`).
- **Initial M29 status:** open; the GitHub workflow was disabled and needed the user.
- **M29 follow-up, later October 25:** completed on `f8c1db8`, manual CI run
  `40270190399`; quality, Ubuntu, macOS and Windows installed-package jobs pass
  ([milestone](../../plans/project-completion.md)). The workflow was disabled
  again. The JSON's `open` entry records the earlier readiness-pass snapshot;
  the [RC audit](rc-audit-validation.md) records the later package check.
