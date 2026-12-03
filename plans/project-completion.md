# Completion milestones

Updated November 15, 2026. [Process](process.md) · [Handoff](handoff.md) ·
[Status](../docs/overview/project-status.md) · [Task board](task-board.yaml)

The target is ordinary SNES ↔ DS continuation of the shared campaign, from the
opening through the ending, in both directions. The project is done when every
box below is checked. [process.md](process.md) defines the tiers (T0–T3) and
the budgets. M1–M10 closed the shared campaign on static, differential and load
evidence. The reliability phase (M11–M18) plays what that evidence could not reach:
story consumers after a conversion, the ending and New Game+, DS-only content, and a
native first-cycle DS run of the late game, and play of its saves after conversion.

## Milestones

- [x] **M1 Consolidate.** All agent branches merged or retired; per-scene protocol
  replaced by [process.md](process.md); dated handoffs archived. (October 16)
- [x] **M2 Sample corpus.** `data/sample_corpus.json` manifest with paired native
  SNES/DS world saves at ≥12 story points spread across the campaign, plus
  unpaired late saves. *Progress (Oct 16):* manifest written with 39 pairs
  (27 world pairs) from `03` to `6C`; 82 unpaired SNES saves (42 counters, `08`–`D6`,
  public and native) and 19 public DS slots (`08`–`D6`). *Done (Oct 17, user decision):*
  17 paired points through `6C`; late coverage stays unpaired (public SNES saves through
  `D6`, public New Game+ DS saves), since no first-cycle native DS saves past `6C` exist
  publicly. Targeted T3 play only when a specific question needs it.
  *Progress (Oct 20):* manifest expanded to 44 pairs (31 world, 11 field, two mixed),
  77 unpaired SNES saves and 19 public DS slots. Five M15 pairs through `88` pass after
  [T1 fixes](../docs/implementation/campaign-differential-validation.md#m15-first-cycle-pairs-october-20), with the approved movie-log and End of Time comparison rules.
  *Progress (Oct 21):* 47 pairs (33 world, 12 field, two mixed), 74 unpaired SNES
  saves and 19 public DS slots. `9F`, `AB` and `BD` pass T1; ROM control flow
  establishes that six mode/entrance bytes are route residue on all save-point field maps.
  *Progress (Oct 21, third batch):* 50 pairs (34 world, 14 field, two mixed),
  71 unpaired SNES saves and 19 public DS slots. Reload-qualified `CF`, `D3` and
  `D5` pass T1 without a converter change.
  *Done (Oct 23):* 51 pairs (34 world, 15 field, two mixed), 70 unpaired SNES
  saves and 19 public DS slots. All twelve M15 first-cycle targets through `D6`
  are paired and pass T1.
- [x] **M3 Differential harness (T1).** `test_campaign_differential.py` converts
  every corpus world pair both ways and checks the result against the native
  counterpart; see [the record](../docs/implementation/campaign-differential-validation.md).
  (October 16)
- [x] **M4 Campaign story transport, world saves.** One planner that carries the
  whole event buffer, locations, roster/joined mask and keys from the source,
  derives DS world/era bytes, and keeps excluded, scene and DS-only bytes
  template-owned or sidecar-restored. Exposed as `*.campaign_experimental`
  profiles. T1 green on every world-save sample in both directions.
  *Progress (Oct 16):* implemented (`planners/campaign_story.py`); T1 passes on
  all 27 world pairs through `6C`; supported through `D6` on public DS evidence and
  late T2. *Done (Oct 17):* no first-cycle native DS world saves past `6C` exist publicly,
  so the late DS bytes were settled from the DS ROM instead: every derived bit now follows
  its writer's exact condition, which reproduces all 58 native DS corpus saves, and the DS
  game keeps those bytes when it saves ([record](../docs/implementation/campaign-differential-validation.md#derived-ds-bytes)).
- [x] **M5 Load smoke (T2).** Automated boot/load/field-control/save/fresh-reload
  over the corpus for both directions, via the runtime harness. No manual play.
  *Progress (Oct 16):* `scripts/campaign_smoke.py` passes all 34 paired cases (17
  points `03`–`6C`) and all 60 late cases (15 points `6F`–`D5`: SNES → DS, then the
  DS game's own save → SNES). *Done (Oct 17):* six native late DS sources (`7E`–`D6`,
  public New Game+ saves) convert to SNES and pass; four late points pass again under the
  exact DS byte rules.
- [x] **M6 Save-point and field saves.** Extend M4 to End of Time and field save
  kinds (DS world copies, `0x1CF` latch, modes). *Progress (Oct 16):* implemented
  with a ROM-derived entrance table; T1 10/10 native field pairs; T2 11/12 paired and
  42/47 late (all failures explained). Leaving an area ignores the copies (T3,
  `D2`/`1A9`). Save-point tiles are identical on both ROMs; the remaining load
  differences are native behaviour. (October 17)
- [x] **M7 Retire per-step planners.** Replace the story-crossing windows and the
  Tata/summit/Medal return contracts with M4. Keep their recorded cases as
  regression tests. *Done (Oct 17):* `test_campaign_legacy_cases.py` converts all
  100 available legacy inputs under the campaign profiles; the story-history and
  story-crossing planners, profiles and tests are deleted and their transport
  manifests archived under `data/archive/`.
- [x] **M8 DS-only policy.** Explicit preserve/derive/restore rule for every
  DS-only region (`0x2138` era mask, `0x2166`, registries, Extras, Arena,
  DS-exclusive dungeons), each with a sidecar round-trip test. *Progress (Oct 16):*
  DS-only event bits identified from both ROMs and kept template-owned; DS join and
  era bytes derived; save count clamped. *(Oct 17):* DS-only items and gear are left
  off SNES (gear unequipped, stats recomputed from ROM formulas), reported and
  sidecar-restored on return. DS-only history (minimap, registries, Extras bits, DS-only
  events) travels in the sidecar and merges back by OR
  ([record](../docs/implementation/ds-history-validation.md)). *Done (Oct 17):* the Arena
  of the Ages monster and the DS-only areas' script bytes are restored exactly within one
  cycle; every other DS-only byte has a stated rule (derived, scratch or template).
- [x] **M9 Character and household families.** Close the remaining
  [character matrix](../data/character_behavior_matrix.json) and CT-021 items
  using T1 diffs across the corpus first; T3 only for unexplained residuals.
  *Done (Oct 17):* both ROMs apply identical rules to character state
  ([rules](../data/character_rules.json)); all 179 corpus conversions carry the true state
  and obey the target's formulas; the tech flags byte now travels with the techs; fair and
  household history rides in the carried event buffer
  ([record](../docs/implementation/character-parity-validation.md)). The Blackbird stash is
  translated (T1/T2); recovering the gear in play is not played (no unexplained residual).
- [x] **M10 Release (CT-024).** Default-profile decision, operator guide,
  declared versions/cores, independent reproduction of the advertised scope.
  *Done (Oct 17):* campaign is the default (user decision); the operator guide covers it;
  versions and cores are declared (`data/declared_versions.json`); an independent session
  reproduced the advertised scope from the docs alone (every documented command worked;
  its doc and behaviour findings are fixed). The October 21 release check reproduces
  96 frozen campaign cases (1,038 pass, 8 unavailable). Publishing a release is the user's call.

## Reliability phase (from October 17)

Gameplay has no time limit in this phase (user decision); agents play, battles included.
Each play session starts from a written question in [playthroughs.md](playthroughs.md).
Evidence stays save files: play uses the emulator, but every result is an in-game save
that the converter reads, never an emulator state.

- [x] **M11 Epoch state.** SNES `0x803..0x815` is template-owned and undecoded, so a
  late DS → SNES conversion keeps the template's Epoch. Decode it from the SNES ROM and
  saves, find the DS counterpart, carry it under the campaign profiles (T0/T1), then fly
  the Epoch after a conversion in both directions (T3). *Progress (Oct 17):* decoded from
  both ROMs ([record](../docs/implementation/epoch-state-validation.md)); the campaign now
  carries the block both ways (T0/T1 on every late corpus save). *Done (Oct 17):* T3 in both
  directions: warp without wings, flight and landing with wings, save, reload and return;
  the story-gated cockpit line at `D2` matches a native DS control
  ([results](../data/playthrough_results.json)).
- [x] **M12 Story continuation.** 12–15 points across the campaign, each just before a
  scene that reads story state (a boss, a gated door, a join, an era gate). Convert both
  ways and play on the target platform to the next story milestone and a save; one point
  as a full round trip. Pass: the scene plays as it does natively and the new save
  converts back. *Done (Oct 20):* all 16 passed ([results](../data/playthrough_results.json)).
  #9's save converted back equals the native SNES `mel6C` save exactly; #16 is the round
  trip, whose prison save equals the native DS one in every event; #12 reached the Ocean
  Palace with every story event equal to a native SNES run. The DS hangs in #12, #13 and
  #14 were melonDS's JIT (same save and inputs play with it off); DS sessions now run with
  the JIT off. One converter fix came out of M12: #7's round trip changed Lucca's blank
  name glyphs, and the SNES writer now keeps name bytes that already read as planned.
- [x] **M13 Ending and New Game+.** Convert the final-battle saves both ways, beat Lavos
  on the target, reach the ending and start New Game+, then save and convert the new
  cycle. Settles the inferred cycle marker (`0x1FB`) and New Game+ transport.
  *Progress (Oct 19):* the ending and New Game+ play on both platforms. SNES → DS passes;
  DS → SNES → DS fails: a SNES New Game+ save keeps a first-cycle DS template's `0x1FB` (00)
  where native New Game+ holds 45 ([results](../data/playthrough_results.json)). Fixed in
  conversion ([rule](../docs/implementation/ds-history-validation.md)) and played. The
  title's "New Game +" entry is gated outside the slots on both platforms, so it stays
  the template file's.
- [x] **M14 DS-only content after a round trip.** A DS save with Arena, Lost Sanctum and
  Dimensional Vortex progress goes to SNES and back; play each on DS and confirm the
  progress is intact. *Done (Oct 20):* Arena (monster and training timer), Time's Eclipse,
  the Lost Sanctum and all three Vortex dungeons pass on the return legs; in the 12,000 B.C.
  Vortex the already-beaten shade's chamber plays as cleared on every leg, and saves made
  inside reload exactly ([results](../data/playthrough_results.json)). Two round-trip fixes
  came out of it: a return onto the source's own DS save spot keeps its world bytes, and
  bag order now follows the source.
- [x] **M15 Native first-cycle DS late game.** Play the DS version natively from `6C` to
  the final battle, saving at the SNES corpus points.
  *Done (Oct 23):* twelve native first-cycle DS targets `6F`–`D6`, all paired;
  T1 473 pass, three existing skips. Later DS sessions (`s11`–`s69`), including D6,
  ran with melonDS's JIT off.
  D6 required the Black Omen final Queen and the full Lavos outer-shell sequence
  per the ROM. [Evidence](../data/m15_corpus_pairs_validation.json).
- [x] **M16 Engineering.** Tests on Linux, macOS and Windows; install from a built
  package; fuzz tests (corrupted saves convert to schema-valid output or refuse cleanly).
  *Done (Oct 17):* CI builds and installs the wheel and runs the full suite on all three
  systems (the macOS-only emulator harness is skipped on Windows); Hypothesis property tests
  damage saves, `.dsv` wrappers and file sizes. Four bugs fixed: an existing directory given
  as `--out` was silently replaced, piped JSON crashed on Windows code pages, malformed or
  deeply nested JSON inputs raised tracebacks, and two test IDs exceeded Windows limits.
- [x] **M17 Independent review.** A fresh adversarial review of the whole converter after
  M11–M16, and its findings fixed.
  *Progress (Oct 20):* review done (GPT-6.1-Sol, master `3441eae`): nine confirmed
  findings, three that lose or shift DS-only state on a return (a captured DS-only stack
  restored at the template's lower count, a DS-only key that cannot return into an
  equivalent key list, Arena timestamps drifting once the SNES timer saturates) and six
  on validation, sidecar lineage, reports and the plan API. Unselected slots, unowned and
  file-level bytes were sound across 990 profile/slot attempts and five round trips of 178
  corpus saves. All nine fixed (`84ee44c`) with regression tests; the reviewer's
  reproductions now pass or refuse cleanly, its 2,000-input mutation sweep has no uncaught
  exception, and the release check is unchanged. *Done (Oct 20):* a second review round
  found the nine closed (one partly) and no regression across 184 corpus and 168 public
  slots, plus three older defects, now fixed: a bound sidecar's own `0x1FB` now decides
  the New Game+ cycle, so a New Game+ DS save returning onto a first-cycle template keeps
  its minimap, area registry, Arena and DS-area progress; malformed sidecar text is
  refused cleanly; a captured name the target cannot encode is refused or skipped.

- [x] **M18 Late pairs, converted and played.** The twelve M15 pairs (`6F`–`D6`) have
  T1 only. Smoke them both ways (T2) and play ten converted late saves to the next story
  point ([questions](playthroughs.md#m18-late-pairs-converted-and-played)): eight DS → SNES
  from the native DS saves, two SNES → DS onto late native DS templates. Pass: the common
  rule in [playthroughs.md](playthroughs.md), and every end save converts back.
  *Done (Oct 23):* T2 26/26; all ten questions passed, from Nizbel to Death Peak and
  Cyrus's grave both ways. The Blackbird gear comes back exactly after conversion on both
  platforms. Every return carries the end save's story; #4's save count 110 clamps to 99
  on DS as documented and the sidecar restores it. Converter unchanged; the harness now
  answers a late DS "Load this file?" prompt
  ([record](../docs/implementation/m18-late-play-validation.md)).

## Hardening (from October 24)

The user asked for more verification, polish, bug fixing and cleanup after M18. Agents
gather evidence or work on their own branch; the lead fixes, merges and records.
Briefs: `local-data/runtime-probe/hardening-20261024/brief-*.md`.

- [x] **M19 Third independent review.** A fresh adversarial bug hunt on master, weighted
  to code changed since M17; every confirmed finding fixed with a regression test.
  *Done (Oct 24):* two findings, both fixed: a first-cycle sidecar's 00 cycle marker
  (`0f17c86`) and each platform's own derived stats at the caps, Third Eye (`c629a1d`).
  Its 612-case three-hop sweep found no other byte outside declared writes ([record](../docs/implementation/hardening-validation.md)).
- [x] **M20 Cleanup.** Dead code, duplicate helpers, stale scripts and docs that contradict
  current behavior, removed on a branch; every frozen release case keeps its bytes.
  *Done (Oct 24):* merged `bd671c4`; the eight lost story-chain reload cases moved to
  `data/archive/`, so the release check is complete: 1,040 pass, 0 unavailable.
- [x] **M21 Fresh-user polish.** Install the built wheel and follow the README as a new
  user, both directions and misuse; fix the docs, messages and defaults that trip them.
  *Done (Oct 24):* six findings fixed: campaign bag order (`8ba92dc`), stale report scope
  (`4da209c`), "default" wording, empty-slot refusals, report file provenance and the
  `.dsv` return recipe (`1cc3b7d`).
- [x] **M22 Open bytes.** Settle DS `0x2137`, `0x1D1`, DS scene local `0x22`, `0x060`
  at New Game+ start and #12's secondary location from the ROMs; add a rule only where
  one is proven. *Done (Oct 24):* one rule, the DS Blackbird latch `0x2137` bit 7
  (`be2d178`); the other four need none ([record](../docs/implementation/hardening-validation.md)).
- [x] **M23 Play gaps.** DS-only items and gear through DS → SNES → DS in play (with and
  without the sidecar); Gold Earring and Third Eye after conversion both ways; a SNES
  New Game+ start played on DS with `0x060` as converted. *Done (Oct 24):* all passed but
  one, now fixed: DS-only gear recovered on SNES came back only into the Blackbird stash;
  it now also goes to the DS bag (`03c5e28`). A fresh first-cycle sidecar onto a New Game+
  file plays as the source ([record](../docs/implementation/hardening-validation.md)).

## Release readiness (from October 24)

The user chose a release over more game versions, once every gap is verified, with
polish and cleanup continuing. Briefs: `local-data/runtime-probe/release-20261024/brief-*.md`.

- [x] **M24 Remaining play gaps.** Equip the returned Blackbird stash pieces from the bag;
  the uncapped Gold Earring both ways; conversions into slots 2 and 3 loaded from the
  game's file menu on both platforms; the New Game+ opening with `0x060=00` past the
  pendant, Marle and the Telepod. *Done (Oct 25):* all four passed in play; the played
  round trips came back byte-identical. The converted New Game+ file lacks the title's
  "New Game +" entry and shows a different attract sequence, both file-level (the
  template's settings), as decided on Oct 19.
- [x] **M25 Battle consumers.** From both ROMs: whether battle reads the stored derived
  stats (Third Eye evade, earring max HP, attack, defense) or recomputes them.
  *Done (Oct 24):* both rebuild evade and battle attack; SNES rebuilds max HP and
  defense, DS reads them stored. Native saves are consistent, so no converter change; a
  stored value the source menu would not reproduce stays as stored (documented in the
  operator guide and release notes).
- [x] **M26 Pre-release review.** A fourth independent review of the release candidate;
  every confirmed finding fixed with a regression test. *Done (Oct 24):* one finding,
  fixed: a Blackbird recovery made on DS before export duplicated DS-only stash gear
  on every round trip (`5af6b36`); 5,508 installed-wheel matrix conversions otherwise
  clean.
- [x] **M27 Release package.** LICENSE, version, `--version`, CHANGELOG, release notes, an
  end-user README quickstart, a navigable operator guide, and a package with only what a
  user needs; installed from the built wheel and run outside the checkout.
  *Done (Oct 24):* 1.0.0 release candidate merged (`c305add`): 102 installed-wheel
  corpus conversions byte-identical, installed release check complete.
- [x] **M28 Cleanup pass 2.** Deeper dead-code and duplication removal, docs link check,
  experimental-profile review; every frozen release case keeps its bytes.
  *Done (Oct 24):* merged `8f93296` (net −295 lines, 0 broken links of 1,579); profile
  recommendations recorded; no profile ID removed.
- [x] **M29 Cross-platform run.** The manual CI workflow on Linux, macOS and Windows on
  the release candidate.
  *Done (Oct 25):* run [40270190399](https://github.com/aurokin/chrono_trigger_transfer/actions/runs/40270190399)
  on `f8c1db8`: quality, Ubuntu, macOS and Windows jobs pass (Windows: installed wheel,
  2,549 tests passed, 1,311 skipped, POSIX-only harness tests excluded by design). The
  first runs found two test-only Windows defects, fixed: JSON read without UTF-8
  (cp1252 default) and a 32 KB parameter in a test ID (environment variable limit).
  The workflow was re-enabled for these runs and disabled again. Release head `9ff9a70`
  (tag `v1.0.0`) passed again in run 40390046434 after one more long-ID test fix and a
  collection guard that refuses such IDs on every platform.

## Release features (from October 25)

The user added two features to 1.0.0. Briefs: `local-data/runtime-probe/ngplus-unlock-20261025/`
and `local-data/runtime-probe/web-20261025/` (engine contract: `contract.md`).

  *Progress (Oct 25):* macOS (koopa) passes T0 every commit. Linux passes on herb (CachyOS,
  x86_64, Python 3.13): ruff, types, complexity, 2,761 tests at 100% coverage without private
  data, and the built wheel installs and runs (`ct-convert 1.0.0`). Herb keeps a clone at
  `~/code/chrono_trigger_transfer` for Linux work (owner approved). Windows passed in CI on Oct 25 (above).
- [x] **M30 Opt-in title "New Game +" unlock.** `--unlock-new-game-plus`: when the source
  proves a finished game, also set the destination file's title gate (SNES `0x1FE2`, DS
  settings `0x7859` with its record checksum) through a whitelisted file write; off by
  default; played on both platforms' title screens. *Done (Oct 25):* merged `3dcee81`;
  both title screens offer New Game+ with the flag and New Game+ starts with stats carried;
  without proof it converts without the unlock (`8595fff`)
  ([record](../docs/implementation/title-unlock-validation.md)).
- [x] **M31 Browser page.** A static page that runs the tested wheel in the browser
  (Pyodide), so players convert without installing anything and files never leave their
  computer. All design work by Claude Opus 5.5 (high), per the user; engine, build and
  tests by GPT-6.1-Sol; output bytes identical to the CLI. *Done (Oct 25):* two design and
  two engine rounds merged (`bc7ff43`, round-2 engine merge); six headless-Chromium flows
  (both directions, return with restoration file, `.dsv` source, title unlock, keep
  story) download CLI-identical bytes; axe WCAG 2.2 AA clean in 88 state/size/theme
  combinations; ships a help page. Hosting is the user's decision (repository private).

## Polish and other versions (from October 25)

Briefs: `local-data/runtime-probe/versions-20261025/brief-*.md`. Owner-provided images:
`data/version_assets.json`.

- [x] **M32 European DS.** Done October 25 (merged after lead review).
  All 300 cited USA/EU DS spans, gameplay tables and scripts match. Added native
  EU early/mid/late, New Game+ and French saves with explicit USA ancestry, cross-loads,
  bidirectional T1/T2, and converted EU dialogue/Arena play with save/fresh reload. The DS
  codec maps all 47 French keyboard codes and reads/writes the full 16-byte name record;
  native entry has six positions. Reverse names outside SNES's five-glyph table preserve
  the target spelling, report a loss and return exactly through the sidecar. Native USA/EU
  French saves and the played restoration-file return prove all eight name records.
  Evidence: [European DS validation](../docs/implementation/european-ds-validation.md),
  `data/ds_europe_validation.json`, `data/ds_french_name_validation.json`; private report
  `local-data/runtime-probe/versions-20261025/m32/report.md`. Release remains 1,040 pass,
  complete without re-freezing; both T0 suites retain 100% statement/branch coverage.
- [x] **M33 Japanese DS.** Done October 25, on revision-0 YQUJ evidence.
  All 306 structured USA DS spans are mapped: exact bytes or classified relocations,
  except JP's five-position name-entry limit. All 710 event-save/648 field scripts
  match. Native English early/mid/late/NG+ descendants of recorded USA ancestors,
  an independent Japanese opening, cross-loads and bidirectional T1/T2 pass.
  Japanese names preserve the USA SNES template spelling with a reported loss and
  return exactly through the sidecar after play; all 128 name bytes freshly match.
  Language is settings `+2C` and slot `2208` (JP loader restores it); both remain
  template-owned. Converted Japanese dialogue and Arena save/reload are recorded in
  [the validation](../docs/implementation/japanese-ds-validation.md) and
  `data/ds_japan_validation.json`. JP Super Famicom remains unverified.
- [x] **M36 Japanese Super Famicom.** Map the USA SNES evidence to the JP ROM, a JP kana name
  codec, an explicit SNES version choice (JP and USA saves are structurally identical), native
  JP corpus with ancestry and an independent kana save, T1/T2/T3 against all three DS versions.
  *Done (Oct 25):* merged `8cd3b18`. All 155 cited USA SNES spans map to the JP ROM;
  `--snes-version usa|japan` selects the name codec (saves cannot say which; omission warns
  and assumes USA); kana names carry to the Japanese DS and return exactly; USA/EU DS keep
  target names with losses and sidecar returns ([record](../docs/implementation/japanese-sfc-validation.md)).
  The browser page's version choice is in design (Opus 5.5, round 3).
- Steam track (user decisions Oct 25: read the user's own executable for the cipher tables;
  test on herb). Step 1 research done ([record](../docs/research/steam-save-format-step1.md));
  the owner's executable (build 11890051) reproduces all 46 archived decryptions.
  - [x] **M37 Steam container and native controls.** Cipher from the user's executable,
    decrypt/encrypt round trips, framing; a herb harness and controlled native saves;
    what the game accepts (round-trip files, benign edits) and what meta/common need.
    *Part A done (Oct 25):* runtime-derived cipher pinned to build 11890051; exact
    transforms and ciphertext returns for all 44 archived slots, meta and common; strict
    slot/meta length framing, common framing unverified
    ([validation](../docs/implementation/steam-container-validation.md)).
    *Done (Oct 26):* native controls on herb in Steam offline mode (Control plays on haste
    under the same account): real save folder and UI-slot mapping (manual 1 = `save_00.bin`),
    a known gold change, an unchanged decrypt/encrypt round trip and a one-byte HP edit
    (70 → 69) load, display, save and reload in a fresh process; installing a slot keeps
    meta/common, native saves rewrite them. Test saves moved out; prefix restored; Cloud ON;
    Steam left offline ([validation](../docs/implementation/steam-native-validation.md)).
  - [x] **M38 Steam adapter, IR and writer.** Map the payload to the canonical IR; write one
    slot of an existing Steam save; sidecar for DS-only state the Steam port lacks.
    *Part A done (Oct 25, offline):* experimental read-only adapter with provisional IR
    (characters, stats, gear, techs, names, inventory, party, location; gold/time/story
    null) and a bounded one-slot writer; all 44 archived slots round-trip byte-exactly; not
    wired into CLI, browser or release check
    ([validation](../docs/implementation/steam-adapter-validation.md)).
    *Part B done (Oct 26, herb offline):* gold and play time are three-byte fields (65,540 G
    and a third-byte timer carry load and reload); names, party, item counts, a new item,
    equipment, a stat and techs/TP written by the writer load, save and reload natively.
    Found: an equipment-ID write alone keeps stale effective stats (planners must keep gear
    and stats coherent); an imported slot-2 save defaults the save menu to slot 1
    ([validation](../docs/implementation/steam-m38b-validation.md)).
    *Part C done (Oct 26):* provisional story/item mapping (44/44 archives match DS era/reveal/
    NG+ predicates; event window aligned against 82 DS slots); an internal, guarded early
    DS → Steam direction (counters 03–21, first cycle, coherent gear/stats); the DS
    `post_organ` save converted into a native Steam slot played on herb through the
    Cathedral organ passage, saved and reloaded with all owned bytes exact
    ([validation](../docs/implementation/steam-m38c-validation.md)).
    *Part D done (Oct 26):* internal Steam → DS (native DS continuation at counter 15),
    forward checkpoints 5D and 6C played natively on herb, and an exact-export Steam sidecar
    ([validation](../docs/implementation/steam-m38d-validation.md)).
    *Part E done (Oct 26, offline):* guarded played-return restoration (lineage, cycle and
    played-value guards like DS/SNES), vehicle fields mapped provisionally, nonzero vehicles
    and NG+ still refused ([validation](../docs/implementation/steam-m38e-validation.md)).
    Remaining: native loads of played returns, vehicle and NG+ native controls, late
    coverage, paired T1 (M39).
  - [x] **M39 Steam corpus and T1.** Native Steam saves paired with SNES/DS points.
    *Part A done (Oct 27):* a natural first-cycle Steam game on herb through End of Time `4C`:
    21 world/save-point saves across 14 counters, each freshly reloaded and paired with a DS
    control; 34,062 comparisons classified (258 unknown); both directions planned or refused
    as expected; converted outputs not yet played
    ([validation](../docs/implementation/steam-m39a-validation.md), `data/steam_corpus.json`).
    *Unknowns (Oct 27, offline):* 228 of the 258 explained (21 native defaults, e.g. Magus's
    next-level EXP; 196 provisional DS correspondences; 11 runtime differences); 30 remain
    unknown and guarded ([validation](../docs/implementation/steam-unknowns-validation.md)).
    *Native conversions (Oct 27, herb):* six converted outputs played, saved and reloaded (DS →
    Steam at 03/08/15/1C, Steam → DS at 15/1C) with story consumers (Marle, Cathedral, Leene);
    archived and newly played returns load natively on their origin platforms
    ([validation](../docs/implementation/steam-native-conversions-validation.md)).
    *Scripts (Oct 27):* the last 30 unknowns (prison, Factory) resolved from the decoded Steam
    scripts against DS; sampled counters 27–4C enabled in the experimental planners
    ([validation](../docs/implementation/steam-prison2-validation.md)); native play pending.
    *Swarm (Oct 27):* executable and script analysis (save serializer, tables, early and late
    scripts, extras and vehicles; `docs/research/steam-*.md`) integrated into the experimental
    converter: serializer field map, ID maps, stat coherence, masked story ownership, Arena
    guard fix, vehicle fields, sidecar preservation; late/NG+ gates still closed
    ([validation](../docs/implementation/steam-integration-validation.md)). Native checks next.
  - [x] **M40 Steam T2/T3 on herb.** Load, play, save, reload after conversion; Steam Cloud
    import procedure.
    *Done (Dec 3):* on the owner's Windows PC a converted save loaded, played, saved and
    reloaded in the Steam game, converted back and loaded on DS; with Cloud switched back
    on it reached herb byte for byte, returned after a re-save there, and both conflict
    choices and a snapshot recovery were recorded
    ([record](../docs/implementation/m40-windows-cloud-validation.md)). Not done: Steam
    Deck (the owner has none), the full reconciliation matrix (checks N1, N2) and the
    save-list details (N4).
    *Status (Oct 28):* T2/T3 on herb done across the admitted scope (offline mode); the Cloud
    import procedure is researched ([procedure](../docs/research/steam-cloud-import.md)).
    Remaining: an online Cloud import/conflict check and a Windows or Steam Deck import, which
    need the owner's approval or hands ([plan](windows-verification.md), Nov 21). M39 closed on natural (to `5D`) plus archive-derived
    pairs across every range (Steam gate acceptance).
  - [x] **M41 Steam review and release surface.** Independent review, CLI/browser support.
    *Progress (Oct 28):* `ds-to-steam`/`steam-to-ds` in the CLI (not the browser: Steam needs
    the user's executable); gates open under the acceptance criteria below for counters 03–21,
    sampled 27–6C, world saves 5D–C2, C4–CE, D0–D6, the Ocean Palace `C3` and idle Blackbird
    cell `CF` points, bounded NG+ and Arena training
    ([world](../docs/implementation/steam-world-validation.md),
    [late](../docs/implementation/steam-late2-validation.md),
    [CLI](../docs/implementation/steam-cli-validation.md)).
    *Done (Oct 28):* independent review fixed four P2 findings (output-root guard, original
    template admission, symmetric name limits, dry-run sidecar collisions) with regression tests;
    107 of 108 historical pairs reproduce exactly, one now correctly refuses an out-of-scope D6
    field template ([review](../docs/implementation/steam-review-validation.md)). Browser support
    is out of scope by design: Steam needs the user's executable.
  - **Steam gate acceptance (lead decision, Oct 27).** An experimental Steam gate (a story range,
    vehicles, NG+, Arena) opens when, for its scope: (1) T1: every available natural or archive
    Steam save and DS corpus save in scope converts both ways offline with every residual
    classified; (2) T2/T3: at least one converted output per direction loads natively, plays
    through a story consumer for that scope, saves and fresh-reloads; (3) A → B → A restores all
    owned state, through the sidecar where needed. NG+ uses the M13/M30 bar: a completed save
    converted each way offers New Game+ on the title, starts a new cycle with the carried state,
    and its cycle markers and counters survive save and fresh reload. Archive-sourced saves count
    (labelled as such) where the natural corpus has not reached. Not required: final-boss or
    second-ending play after conversion, or every map in a range.
- [x] **M34 SNES bag order on return.** A SNES → DS → SNES trip keeps every item but
  regroups the SNES bag by DS category (found on the owner's own save); capture the SNES
  order in the sidecar and restore it on the return. *Done (Oct 25):* merged `ec87a47`;
  the full SNES bag order (ordinary and key items) returns; the owner's round trip differs
  only in sub-second timer frames (`0x5E3`) and the checksum.
- [x] **M35 Version-identity guard.** Other regions, re-releases and ROM hacks share the USA
  containers and are accepted silently; find what identifies a version and warn (or refuse
  on proof) without false positives on the corpus; state supported versions plainly.
  *Done (Oct 25):* merged `7f3a77b`. No save byte proves a version (Japanese SNES shares the
  USA save table and checksum routine; the three DS versions share name tables and settings
  code), so it warns rather than refuses when names do not decode in the USA codecs (one
  later exception: engine round 4 refuses DS → SNES destination names unreadable in the
  chosen `--snes-version`, since writing them garbles names in game); zero
  warnings on all 193 corpus slots; supported versions stated in README and release notes.

- [x] **M36 Japanese Super Famicom.** Done October 25. ROM span/table mapping, explicit SNES
  version selection and kana codec implemented. Native early/mid/late/NG+
  descendants plus an independent kana opening; 13 pairs pass T1, 24 converted
  regional cases pass T2, both source-platform name returns pass after play.
  Converted Japanese dialogue/200G, a forest battle (+6 EXP/+2 TP), native save
  and fresh reload pass with exact names and captured state; recorded in
  [M36 validation](../docs/implementation/japanese-sfc-validation.md).

## 1.1.1 round, released as 1.2.0 (opened November 15, 2026)

A whole-project audit after 1.1.0 (four independent reads, serious claims checked in code)
found five defects and two validation gaps. Briefs: `local-data/runtime-probe/audit-20261115/`.

- [x] **M42 DS-only state on unusual returns.** (a) DS-only gear unequipped for SNES is lost
  when the slot is re-equipped on SNES and the return goes onto a DS save that does not wear
  it; (b) it duplicates when the return goes onto another save of the same playthrough;
  (c) a DS save located on a DS-only map converts to SNES without complaint; (d) eight USA
  naming-screen symbols are missing from the SNES name table; (e) DS play time above the SNES
  limit refuses although the guide says it clamps; (f) DS-only history is missing from
  `losses`, items are named by ID, and refusals hide the root cause.
  *Done (Nov 16):* DS-only gear returns to the bag or is a reported loss, with no duplication
  (verified in game on three return destinations); saves made inside the Arena, Lost Sanctum
  or a Vortex are refused with an instruction, and saves made after leaving convert; the DS
  gates and late movies the DS game sets from shared story state are derived, so the Lost
  Sanctum and the Vortex open for SNES-origin saves (played); eight naming symbols added;
  natively tolerated technique data is carried with a warning; losses are grouped and named;
  the DS clear count and the native play-clock cap are handled. Records: `m42-validation.md`,
  `m42-dsgates-validation.md`, `m42-small-validation.md`, `m42-vortex-validation.md`. Known
  differences: DS-only bag order can change on return; one Arena flag (`2137&02`) is not carried.
- [x] **M43 Real saves and continuous play.** The owner's two saves load and play after
  conversion in both directions; one converted save per direction plays continuously from
  `6C` to the ending; DS-only content opens from a SNES-origin `D5` save on a fresh and on a
  used DS template. Questions in [playthroughs.md](playthroughs.md).
  *Done (Nov 21):* owner saves, DS-only returns, Sanctum and Vortex were played earlier in
  the round; both long lineages then played from `6C` through the ending into New Game+
  ([DS](../docs/implementation/m43-play-long-ds-validation.md),
  [SNES](../docs/implementation/m43-play-long-snes-validation.md)) with nothing wrong in
  play. Their New Game+ returns found two defects, fixed for 1.2.1
  ([record](../docs/implementation/m43-ngplus-return-validation.md)).
- [x] **M44 CLI parity with the page.** Existing outputs are refused without `--force`; the
  CLI says whether a restoration file was used or not found; a detected-direction command,
  default source slot and output name; a readable summary instead of plan JSON; refusals lead
  with the cause and the fix; research commands leave the main help. Page follow-up by the
  designer (version preselect, the USA/Europe DS question, loss wording).
  *Done (Nov 16):* the CLI items shipped with M47's one command
  ([record](../docs/implementation/m44-validation.md)); the page follow-up moves to M49.
- [x] **M47 Shape cleanup.** User decision (Nov 15): the project has no outside consumers, so
  command names, flags, report and page payload shapes and file names may change wherever that
  makes the tool better; the next release is 1.2.0. One player summary structure (moved, kept,
  losses by kind with item lists, restoration file, warnings, technical detail) built once and
  used by the CLI text, the JSON report and the page; `convert SOURCE DESTINATION` as the main
  command, Steam included; flags in the page's words (`--restoration-file`,
  `--keep-destination-story`); flags that do nothing removed; research tools out of the player
  command.
  *Done (Nov 16):* merged through `3607211`. `ct-convert SOURCE DESTINATION` (Steam with
  `--steam-exe`), `<output>.restoration.json`, one result structure with enumerated kinds and
  structured actions for CLI, `--report` and the browser engine (`load`, `inspect`, `convert`),
  keep-story moves ordinary items exactly (five bag-only freeze changes), unreachable policy
  machinery removed, research tools at `python -m saveconv.research_cli`, README and player
  guide rewritten; 28 built-engine browser cases match the CLI byte for byte
  ([record](../docs/implementation/m47-shape-validation.md),
  [engine API](../docs/implementation/web-page.md)).
- [x] **M48 Retire superseded profiles.** The fingerprint-bound experimental profiles (Cathedral,
  rescue, cat/candy, Silver Points, household, safe v1/v2) are superseded by the campaign
  profiles. Remove them with their planners, tests and frozen cases; every remaining frozen
  campaign and keep-story case must stay byte-identical.
  *Done (Nov 15):* merged `1b69d7e`. 18 profiles and aliases, their planners, the catalog and
  batch tooling and 96 frozen cases removed (about 4,600 source and 7,800 test lines); the 104
  kept transport cases and 840 reload cases are byte-identical; the release check is now 944
  cases; the full-corpus sweep is identical before and after
  ([record](../docs/implementation/m48-retirement-validation.md)).
- [x] **M49 New browser page.** User decision (Nov 15): the current page looks generic; discard
  its design and build a new one from scratch (Claude Opus 5.5 high, the only design owner),
  after M47 so it is built once on the final engine payload. Same function: both directions,
  files stay on the player's computer, byte-identical to the CLI, accessible.
  *Done (Nov 19):* three directions mocked; the user chose B, "Two Sides" (SNES always left,
  DS right, the transfer drawn as a line between slots, what cannot cross left on its own
  side). Built and merged (`58a433a`, follow-up `8db672f`); 17 of 17 downloads match the CLI
  byte for byte across Chromium, Firefox and WebKit, axe WCAG 2.2 AA clean, keyboard-only
  conversion works ([record](../docs/implementation/m49-page-validation.md)). The lead
  converted the owner's own saves through the built page in Chromium and WebKit with equal
  bytes. Engine fixes found by the page: preview refusals, load instruction, warning
  subject, check next step, SNES version detection during inspection. Untested: physical
  phones, Safari itself, screen readers.
- [x] **M46 Game settings.** Played on the owner's saves (Nov 15): a converted save runs with
  the destination's options (battle and message speed, cursor memory), silently. Map the
  options on both platforms and carry the shared ones; report what stays the destination's.
  *Done (Nov 15):* merged `ae1617b`. Battle and message speed, Active/Wait, menu and battle
  cursor memory and window background travel both ways (DS record at slot `D7E`, SNES
  `590–592`; mode and memory flags are inverted between platforms); checked in both options
  screens, through save, fresh reload and return. Button layout, gauge layout, sound and DS-only
  settings stay the destination's and are reported. 141 frozen cases changed in the option
  bytes and checksum only ([record](../docs/implementation/m46-options-validation.md)).
- [x] **M45 Repo cleanup.** Stale release statements corrected; T0 and leak-scan scripts in
  the repo; `*.exe` and similar ignored; a release checklist; dead registry scaffold removed.
  *Done (Nov 15):* merged `fc52bb8` (Terra): `make check`, `scripts/leak_scan.py` (tree, commit
  range or built artifacts), [release checklist](../docs/implementation/release-checklist.md),
  `plans/` out of the sdist, unused registry/contracts and Steam shims deleted, pre-commit
  config removed (never installed; T0 is the gate).

## Later: more versions

The long-term goal is more game versions. The converter works on battery save files (and,
for Steam, the user's own executable for the cipher tables; see process.md "Inputs"), not
emulator states, so any emulator, flash cart or dump that writes the standard save is
covered once its version is. Each new version needs its slot layout, checksum and item
and text tables confirmed from its ROM and native saves, then the corpus, differential
and smoke for that version. Evaluated October 25, 2026
([report](../docs/research/other-versions-evaluation.md),
[data](../data/other_versions_evaluation.json)). Done since: the version guard (M35),
European DS (M32), Japanese DS (M33) and Japanese Super Famicom (M36). In progress: Steam,
a separate new-container track (M37–M41). Deferred: PlayStation and mobile.

## Later: optional features

- [x] An opt-in flag that also unlocks the title's "New Game +" entry on the target file when
  the source proves a finished game (DS settings byte `0x7859` with its record checksum,
  SNES SRAM `0x1FE2`; [evidence](../data/ngplus_title_evidence.json)). It writes outside
  the selected slot, so the default stays off (user decision, Oct 19).
  *Done (Oct 25):* `--unlock-new-game-plus` on both directions and automatic forward
  conversion, source completion proofs, whitelisted `title_unlock` file writes, DS
  settings checksum, and reports. Native byte reproduction and title/New Game+
  starts on both platforms: [validation](../docs/implementation/title-unlock-validation.md).

## Evidence already earned

Older validation records stay valid and are not replayed:

- Story transport played through Zombor (`5A`) and the Tata return (`5D`) in both orders.
  The guarded summit (`60`) and Hero Medal (`66`) returns were converted and reloaded, but
  their converted gameplay was not finished before the per-step profiles retired.
- Native world saves on both platforms at `5D`, `60`, `66`, `69` and `6C`; SNES-only
  native saves at `6D`–`7B` (prehistory, Ayla, Kino). These join the M2 corpus.
- Character, inventory, household and sidecar blocks listed in
  [project status](../docs/overview/project-status.md).
