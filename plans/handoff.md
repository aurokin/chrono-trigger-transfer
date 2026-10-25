# Handoff

Updated October 25, 2026. M32 implementation branch; lead review/merge remains.
This file is overwritten each session and stays under 80 lines.

## State

- Own branch `t3/implement-m32`, worktree `t3-70bb8ba4`; never pushed, tagged,
  published, deployed or changed main-checkout tracked files.
- Codec commit `502f4de`: all 47 native French keyboard codes (8502..8530), full
  16-byte DS name records, six-position English/French entry limit traced in ROM.
  Native USA/EU French accents and six-letter defaults save/fresh-reload exactly.
- DS names outside SNES's five supported glyphs keep destination names, report a
  loss and return exactly through the restoration file. The campaign permits
  those explicitly preserved/captured reverse names; Japanese-script refusal and
  other completeness guards remain. Forward SNES->DS representability unchanged.
- EU revision-0 YQUP declared supported with USA SNES and USA DS. ROM audit: all
  300 cited spans and gameplay tables/scripts match. Native EU early/mid/late/NG+
  were seeded from recorded USA ancestors, played, saved and freshly reloaded;
  French runs began erased. Both cross-load directions pass.
- Corpus: 55 pairs + 93 unpaired (203 slots), zero version warnings. Four added
  EU pairs pass T1; latest-template tests now use story counter, not list order.
  Six early/mid/late converted T2 cases, both NG+ legs and the played French
  restoration-file return pass. All eight full French records remain exact.
- Converted EU T3: Arena party dialogue, native monster selection/status UI,
  native save/fresh reload; French Gina dialogue, 200G receipt and save/fresh
  reload. Evidence and acceptance qualifications: data/ds_europe_validation.json.
- NG+ SNES loading recomputes rock-availability bytes 0458/045B (80->00): ROM
  C282E1..C28320 clears/rebuilds that area. The retained strict failure is qualified
  by only those exact differences; no converter write/guard relaxation added.
- T0 real exits all 0: Ruff, basedpyright, Xenon; private pytest 3,924 pass/5 skip,
  absent data 2,758 pass/1,171 skip, both 100% statement/branch coverage.
  Frozen release unchanged: 1,040 pass, zero fail/unavailable, complete.
- Raw payloads and every runtime attempt remain ignored under the main checkout's
  local-data/runtime-probe/versions-20261025/m32/. No payload staged or committed.
  Review report: that directory's report.md; final-checks.json and final-release.json.
- All owned sessions stopped through the harness; assigned ports 55880–55889 free.

## Review / next

1. Lead reviews both local commits and M32 evidence; integrate without losing the
   other workstreams. This branch never touches master or publishes the web page.
2. Native keyboard entry demonstrates six selected accents and the default Chrono;
   all 47 glyph identities use renderer/font evidence and exhaustive codec tests.
3. EU evidence is sampled continuation, not a full independent EU campaign replay.
   Japanese versions, other revisions/hacks, wireless, hardware and M29 remain
   unverified. Save files cannot reliably authenticate ROM identity.
4. Runtime navigation's USA hash guards are unchanged; EU special-map controls
   were manual harness inputs. Failed save/menu/navigation attempts are retained.
5. M29 and release/publishing remain the user's decision.
