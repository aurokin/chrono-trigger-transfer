# M49 — browser page, Two Sides (surface: Two Eras)

Built November 16, 2026 on `9c22aeb`; follow-up November 19 on `d040256` (engine 1.1.0), after
which every check marked "final build" below was re-run. A 1.2.1 follow-up on November 21
(`5356456`) and the Two Eras redesign the same day (WD12, on `f3f1eec`) are described in their own
sections at the end; the redesign replaced the fonts and stylesheet described below. The old page, mock engine and help page
are replaced by one page built on [the browser engine API](web-page.md); design notes and the
page-authored copy table are in `web/DESIGN.md`. [Machine record](../../data/m49_page_validation.json)
has every hash, flow, harness scenario and result. The page was served from the
`scripts/build_web.py` output on 127.0.0.1 and driven with Playwright in Chromium (headless shell
1243), Firefox 1543 and WebKit 2359. Private saves stayed under `local-data/`.

## Inputs (names and hashes in the record)

The inputs were corpus points `fair_pre` (`baseline.srm`, `native-pre-fair.sav`), `gamefaqs22851_s1`,
`enhasa_finalbattle_s3` and `gamefaqs18394_s1`. Also used: the M43 Sanctum save
(`sanctum-village-saved.sav`), the Japanese SFC opening (`kana-opening.srm`), a non-save text file,
the labelled bad DeSmuME footer, and a wrong-direction restoration file from the final-pass cases.

## What the follow-up changed

- The SNES version question shows the version the engine assumed (USA SNES) as selected, because
  the preview used it. Choosing Japanese Super Famicom sends it and re-runs the preview.
- "Next" is `output.loadInstruction`. A warning without an action sits under the file line of the
  side its `subject` names. Only `subject: null` warnings stay above Convert.
- The page no longer skips the preview when a slot's inspection check fails. The preview's
  refusal has the same message and next step as that check.
- After converting, "Your new files" sits under the new slot on the destination side. It no
  longer stretches the shared row above the slots, so the original side has no empty band.

## Checked

- **Byte parity, 17 of 17 equal on the final build.** The page's downloaded save and restoration
  file equal what `ct-convert` writes with the same inputs, slots and options. Chromium ran nine
  flows: SNES→DS; DS→SNES with DS-only losses; the return to DS with the restoration file from
  that step (47 values restored, nothing left behind); SNES version Japan, and USA chosen
  explicitly after Japan; New Game+ unlock taken and not taken; keep-destination-story; SNES slot 3
  into DS slot 2. Firefox and WebKit each ran SNES→DS, DS→SNES, the return trip and explicit USA.
  The first build had 27 of 27 equal across the three browsers.
- **Assumed version.** In all three engines, USA SNES is selected under "USA SNES is assumed…"
  before any choice. After choosing Japanese Super Famicom, that choice is selected and the
  sentence is gone.
- **Refusals with the real engine.** DS-only area and damaged bag now refuse through a preview
  call, shown beside the slot with the engine's message and next step. Unreadable file and bad `.dsv` show the inspection error on the
  side they were chosen for. Two SNES files show the engine's `same_platform` refusal on the DS
  side. A wrong-direction restoration file is refused beside the restoration file, with choose and
  remove controls. Kana names raise the DS version question on the DS side.
- **Documented JSON.** With `engine.js` replaced by a stub (route interception only), all 20
  refusal kinds render their message and next step verbatim. That covers every browser kind, the
  four CLI-only kinds (no controls) and an unknown kind (text only). Each sits next to its slot,
  question or restoration file, or takes Convert's place. The success scenarios render their
  actions and notes: SNES version, New Game+ offer and taken, kana loss, return with restoration, an unknown
  warning action, and the `ds_gates` note. Warnings with `subject` source and destination sit
  on those sides; `subject: null` and older JSON without a subject sit above Convert. Re-run on
  the final build.
- **Accessibility.** axe-core (WCAG 2.0–2.2 A and AA) found 0 violations on the final build in
  Chromium and Firefox (48 runs). The runs covered six states: preview, Japanese chosen, a source
  warning, both refusals and converted, each at 1280/390 px in light and dark. The empty, one-file
  and ask states did not change; they last passed on the first build. axe left some contrast checks undecided (text over
  overlapping layers); the computed token pairs are 5.4:1 or better for text and 3:1 or better for edges. A complete conversion by
  keyboard alone passed in all three engines on the final build, every focus stop outlined.
  On the first build, there was no horizontal overflow at 640 px and 320 px (200% and 400% zoom),
  forced colours kept slot state by outline shape, and reduced motion left no running animation.
- **Network.** The only origins were the page's own and `cdn.jsdelivr.net/pyodide/v314.0.7/full`.
  Fonts were self-hosted: Barlow Condensed 700 and Source Sans 3, renamed Sides Sans as its
  reserved font name requires, about 45 KB in total. (WD12 replaced Barlow Condensed with Jersey 15.)
- **Drag and drop.** Synthetic drop events carrying the real files place each file on its own side
  in all three engines.

## Engine problems

None open. The first build found four, all fixed in `ec1a230` and used by the page: preview
refusals for DS-only areas and damaged bags rejected with `KeyError: 'detail'`; the load
instruction existed only as the last line of `text`; warnings had no subject; failed inspection
checks had no `nextStep`.

## Not checked

Real phones and tablets, Safari itself, screen readers, Windows font fallback, dragging from a real
file manager, first-load time, and axe in WebKit. Since the follow-up, the following were not
re-run: reflow, forced colours, reduced motion and synthetic drag and drop (that CSS and code did
not change), and Firefox/WebKit parity for the five flows that ran only in Chromium. An empty source slot is not reachable in the page
(empty and invalid slots are not selectable); its refusal was rendered only from JSON.
`scripts/leak_scan.py` exits 0 with the font files since `d040256`.

## 1.2.1: saves in New Game+ (November 21, on `5356456`)

**Finding (lead).** The page proposed the direction by play time. New Game+ restarts the clock,
so for the M43 pair (SNES `checkpoint-ngplus.srm`, level 53 at 00:02 in New Game+, and the DS
save it came from, `native-hilt6C-world34.sav` at 05:57, counter 6C) the page said "Continuing
your DS game on the SNES … the DS file has the longer play time", the wrong way round.

**Change.** If any saved game in either file is in New Game+, the page asks which game continues
instead of proposing, unless only one file has a saved game. Preselecting the source slot inside
a file had the same flaw (GameFAQs 22851 has slot 1 at 31:36 and slots 2–3 in New Game+), so with
several saved games and any in New Game+ nothing is preselected and the page asks. Engine notes
moved from "Kept from this save" to their own "About the new copy" block on the destination side.
Rules and copy: `web/DESIGN.md`.

**Checked (engine 1.2.1).**

- Byte parity, 11 of 11 equal. Chromium: SNES New Game+ → DS with its restoration file
  (8 values restored, 4 left out) and without one; DS New Game+ → SNES with its file; 22851 slot 1
  → SNES after answering both questions; a pair still proposed by play time (`fair_pre`). Firefox
  and WebKit: the three New Game+ flows. No page errors; no origin besides the page and the CDN.
- The New Game+ pair now asks, with no play-time reason. The `ds_records` note, the restoration
  note ending "4 values were left out because this save started New Game+ after that
  conversion, and the new cycle resets them." and the refusal "It was written during a New Game+
  cycle, and this save's play time is now lower: …" appear verbatim. The note is on the DS side,
  and the other two are with the restoration file. The refusal came from real files: the SNES New
  Game+ save given the restoration file written by the DS New Game+ → SNES conversion. (The
  engine dropped that refusal sentence later on November 21: such a file is now read as a later
  cycle, or refused as a different save when EXP is lower.)
- axe-core WCAG 2.0–2.2 A/AA: 0 violations in Chromium across seven changed states (ask, preview
  with and without the file, converted, refused, DS New Game+ preview, unpreselected slot) at
  1280/390 px, light and dark (28 runs). Keyboard-only conversion through the direction and slot
  questions passed in Chromium, Firefox and WebKit. The documented-JSON harness (25 scenarios)
  places every refusal and warning as before.

**Not checked in this follow-up:** axe in Firefox and WebKit, reflow, forced colours, reduced
motion and drag and drop (CSS unchanged), and Firefox/WebKit parity for the two non-New Game+
flows.

## Two Eras redesign (WD12, November 21, on `f3f1eec`, engine 1.2.1)

**Change.** The owner chose WD11 direction C, "Two Eras", with direction A's pixel pointer. Only
the surface changed: `web/styles.css` rewritten, the gate drawn on the wire in `web/app.js`, the
favicon, and Jersey 15 (OFL, 14 KB, set only at 27 px and 54 px) in place of Barlow Condensed.
Layout, flow, copy and engine sentences are unchanged. Rules: `web/DESIGN.md`.

**Checked on the final build** (Chromium, Firefox and WebKit as above; names and hashes in
`redesign_two_eras` of the record):

- **Byte parity, 12 of 12 equal.** Four flows in each engine: the owner's pair (`owner_snes_s1` →
  `owner_ds_s1`), DS → SNES as proposed (`fair_pre`), the SNES New Game+ save → DS with its
  restoration file, and GameFAQs 22851 (several saved games, nothing preselected) → SNES after
  answering both questions. Save and restoration file equal `ct-convert --out` output.
- **States.** 19 real-engine states (first visit, one file, wrong side, unreadable file, two SNES
  files, drop veil, both questions about direction and slot, destination slot question,
  previews both ways, restoration file used and refused, DS-only refusal, three converted states,
  kana and French saves) and 31 harness states (every documented refusal and action kind, the DS
  version question, warnings beside each side and above Convert, loading, converting,
  converted without a restoration file, engine load failure, internal error). All at 1280 and
  390 px in light and dark. The real-engine states had no page error, no horizontal overflow and
  no origin other than the page and the CDN path. Every harness refusal is verbatim and placed
  as before.
- **axe-core WCAG 2.0–2.2 A and AA: 0 violations in 256 runs.** Chromium ran 76 real-engine runs
  and 124 harness runs. Firefox and WebKit each ran 28: seven main states at both widths and in
  both schemes.
- **Contrast** (token pairs): body 11.1:1 or better. Muted 6.4:1 or better. Amber "does not
  cross" 5.67:1 or better, the lowest pair being the light SNES side; on its hatch it is 5.69. The
  pointer and focus ring are 13:1 or better on every surface they sit on. Gate rings are 4.2:1 or
  better, and choosable edges 4.1:1.
- **Keyboard only.** Two full conversions per engine, one answering the direction question and
  one answering the slot question, plus the slot flow at 390 px in Chromium. Every focus stop
  showed the focus ring. The pointer was beside every focused control and never in two places.
- **Forced colours, motion and zoom.** In forced colours, shapes survive and decoration drops;
  the pointer is `CanvasText` and a blocked slot gets a double outline. Under reduced motion no
  animation runs at any step. With motion allowed, everything stops within 3 s except the
  loading hourglass. At 640 and 320 px (200% and 400% of 1280) and at 390 px nothing scrolls
  sideways.
- **Pixel type at 1x.** Left-aligned Jersey 15 at whole-pixel positions renders with no blended
  pixels in all three engines, once macOS smoothing is set to grayscale. Centred lines (direction
  sentence, Convert) can start on a half pixel and get a one-pixel soft edge.
- **Names.** Kana from a real Japanese DS save (`jp_kana03`) fall back to the system Japanese
  face. In that save and in `eu_french03`, the accented names are not in the active party.
  Injected accented names stay in Sides Sans.
- `scripts/check.sh` and `scripts/leak_scan.py` exit 0.

**Not checked in this redesign:** real phones, Windows and Linux rendering of the pixel face,
screen readers, Safari proper, and a real Japanese SNES save for the DS version question (it
was rendered from the documented JSON). The page has no separate "reading" state: inspection
returns in about 30 ms, so nothing is drawn between choosing a file and seeing it.
