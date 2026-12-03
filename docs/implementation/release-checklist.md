# Release checklist

The steps for publishing any release, followed by a dated [release log](#release-log).
Steps 1–6 run locally and change nothing on GitHub or the live page. Steps 7–9 do, and
belong to the release owner; for 1.2.0 the lead ran them after the owner's approval.

Placeholders used below:

- `VERSION`: the release version without the `v`, for example `1.2.3`. The tag is
  `vVERSION`; `PREVIOUS` is the last released tag.
- `$LOCAL_DATA`: the private corpus root, the ignored `local-data/` of the checkout that
  holds the saves (the value `SAVECONV_LOCAL_DATA` takes in another checkout).
- `$SCRATCH`: a fresh ignored output folder for this attempt, for example under
  `$LOCAL_DATA/runtime-probe/`. Do not reuse an earlier attempt's outputs.

## Steps

1. **Scope and review.** Review every change since the last release
   (`git log PREVIOUS..main`). Describe still-open milestones honestly in the release
   notes and README; do not imply scope the evidence does not cover. Review the
   [player guide](operator-guide.md). Write `docs/release-notes-VERSION.md`, including
   the remaining gaps.
2. **Version.** Set `VERSION` consistently in `pyproject.toml`, `uv.lock` (the
   `saveconv` entry), the release notes and `CHANGELOG.md`. Update README's release
   status at publication. Do not call an unbumped build `VERSION`.
3. **Frozen campaign cases, if conversion output changed.** The release check
   reproduces 944 frozen cases from 41 manifests in `data/` (counted December 3, 2026).
   Of these, the 98 campaign cases in `data/campaign_transport_cases.json` are generated
   by `scripts/build_campaign_manifest.py`; no other manifest has a generator in
   `scripts/`. The script converts every corpus point whose SNES and DS saves are the
   same kind (world or field), in both directions, onto the earliest world pair of the
   target platform under the campaign profiles, and freezes each output's SHA-256 and
   ordinary item counts. Rerun it after a planner change that alters campaign output, or
   after adding a point to `data/sample_corpus.json`:

   ```sh
   uv run python scripts/build_campaign_manifest.py
   ```

   Run it from the repository root, with the corpus at that checkout's `local-data/`: it
   reads the paths in `data/sample_corpus.json` relative to the checkout and does not
   consult `SAVECONV_LOCAL_DATA`. It also writes an ignored SNES template,
   `local-data/corpus/templates/<save>-allslots.srm`, with the earliest pair's slot
   copied into all three slots, because the SNES writer needs every slot checksum-valid.
   It stops if any case fails to convert. The T1 tests
   (`tests/games/chrono_trigger/test_campaign_differential.py`) check that these outputs
   carry the source story and the native DS-only bytes; the manifest only freezes their
   bytes. Review the hash changes and give the reason in the commit message.
4. **T0 with the real corpus.** Keep the exit code and the full log:

   ```sh
   SAVECONV_LOCAL_DATA=$LOCAL_DATA scripts/check.sh > $SCRATCH/t0.txt 2>&1; echo $?
   ```

   The exit code must be 0. T0 includes the run without private data and the 100%
   coverage gates.
5. **Release qualification.**

   ```sh
   uv run python -m saveconv.games.chrono_trigger.release_check --local-data $LOCAL_DATA --output $SCRATCH/release-check.json
   ```

   Require `passed=True complete=True: 944 cases pass, 0 fail, 0 unavailable`. Exit 0
   alone is not enough: the command exits 0 whenever nothing fails, including when
   cases are unavailable because private saves are missing. These are byte comparisons
   of frozen outputs, not fresh gameplay or platform acceptance.
6. **Leak scan, build and install.** Build from the reviewed, bumped commit:

   ```sh
   uv run python scripts/leak_scan.py
   uv build --out-dir $SCRATCH/dist
   uv run python scripts/leak_scan.py --path $SCRATCH/dist
   ```

   Inspect every finding rather than trusting the exit code; the scan reads the
   compressed sdist as one file, so check a finding there member by member (the 1.2.0
   preparation flagged `email` on the sdist and found nothing in its members). List both
   archives' contents, then install the wheel in a clean environment outside the
   checkout and run `ct-convert --version`. Generate `SHA256SUMS` over the wheel and the
   sdist only, so the checksum file is not in its own input:

   ```sh
   cd $SCRATCH/dist
   shasum -a 256 saveconv-VERSION-py3-none-any.whl saveconv-VERSION.tar.gz > SHA256SUMS
   ```

   (`sha256sum` on Linux.)
7. **CI on three systems.** GitHub CI is manual-only and kept disabled. Enable it,
   dispatch it, check it and disable it again, even after a failed run:

   ```sh
   gh workflow enable ci.yml
   gh workflow run ci.yml --ref main
   gh run list --workflow ci.yml
   gh run view RUN_ID --exit-status
   gh workflow disable ci.yml
   ```

   `RUN_ID` is the newly dispatched run. Check the quality job and every
   installed-package job on Linux, macOS and Windows. An earlier run does not qualify a
   new commit. If the run never starts, publishing on local checks alone is the owner's
   decision; record it and the run IDs in the release log (1.2.2 did this).
8. **Tag and publish.** Create an annotated tag `vVERSION` on the reviewed commit and
   push it, then confirm the remote tag with `git ls-remote --tags origin vVERSION`.
   Create the release with explicit assets:

   ```sh
   gh release create vVERSION $SCRATCH/dist/saveconv-VERSION-py3-none-any.whl $SCRATCH/dist/saveconv-VERSION.tar.gz $SCRATCH/dist/SHA256SUMS --verify-tag --title VERSION --notes-file docs/release-notes-VERSION.md
   ```

   `--verify-tag` aborts when the tag is not already on the remote, instead of creating
   one on the default branch. If
   `gh release create` hits GitHub's GraphQL rate limit, create the release and upload
   the three assets through the REST API with `gh api` instead; the `git ls-remote`
   check above then stands in for `--verify-tag`.

   The repository is private, so download the published assets with `gh api` (the
   asset endpoint with `Accept: application/octet-stream`), not `curl`. Check them
   against `SHA256SUMS` and install the downloaded wheel.
9. **Page and records.** Rebuild and deploy the page by the
   [web procedure](web-page.md#build-deploy-and-verification): preview first, then
   production. Check that the live files equal the build and that the previous
   version's files are gone, then drive a representative conversion on the live page in
   Chromium, Firefox and WebKit and compare its bytes with the command's (`ct-convert`
   names its output with `--out`). Update the changelog, milestones, handoff and README
   so they separate released facts from pending work, and add an entry to the release
   log below.

## Release log

**1.3.0, December 3, 2026 (M40 closed; report and path fixes).** Annotated tag `v1.3.0`
on `879e00f`; notes in [release-notes-1.3.0.md](../release-notes-1.3.0.md). Steps 1 to 7
ran at that commit: T0 with the corpus (4,358 passed at 100% coverage; 2,956 without private
data), `passed=True complete=True: 944 cases pass, 0 fail, 0 unavailable`, both leak
scans without findings, wheel `368e727d…` and sdist `1a00cc41…` built with `SHA256SUMS`
and the wheel installed clean on macOS and on Windows 11, where the rebuilt kit's ten
conversions matched the Mac's. CI run 47203991011 passed on that commit: quality and the
installed-package jobs on Linux, macOS and Windows; workflow disabled again. An earlier
probe run on `a7f0503` (47174162784) passed on Linux and Windows and lost its macOS job
to a runner shortage. The two runs queued since November 21 (44963423636, 44965878668)
never started and cannot be cancelled. Before the version commit, 2,150 runs of the
command over the corpus gave identical results before and after the command-line
refactor. With the owner's go-ahead the lead then pushed the tag, created the release
with the wheel, sdist and `SHA256SUMS`, downloaded the three assets, checked them and
installed the downloaded wheel. The page was built from the tag (its wheel is the
released one), deployed to preview and then to production: all 14 live files equal the
build, the 1.2.2 wheel returns 404, and the owner's pair converted on the live page in
Chromium, Firefox and WebKit to the command's bytes. The New Game+ page case was not
repeated (its inputs were temporary files that no longer exist). The preview differs
from the build only by the toolbar script Vercel adds to preview HTML. The same day the
default branch was renamed from `master` to `main`.

**1.2.2, November 21, 2026 (page look and title-screen label fix).** Annotated tag
`v1.2.2` on `3385593`; notes in [release-notes-1.2.2.md](../release-notes-1.2.2.md).
**It shipped without a CI run.** Two manual runs (44963423636, 44965878668) stayed queued
with no jobs for 90 minutes while GitHub reported no incident, and the owner chose to
publish on the local checks: T0, 944/944, the leak scan and the wheel installed in a
clean Python 3.13 environment, all on macOS only. The code differs from `v1.2.1` by eight
lines in `src/saveconv/web.py` and one test. The page was deployed and driven live in
Chromium, Firefox and WebKit. If the queued runs ever start, record their result here;
the cause is unknown (the lead's `gh` login cannot read Actions billing).

**1.2.1, November 21, 2026 (New Game+ fixes).** Annotated tag `v1.2.1` on `79927fa`,
after CI run 44939637527 on Linux, macOS and Windows; notes in
[release-notes-1.2.1.md](../release-notes-1.2.1.md). It followed the steps above. The page
was deployed and driven live in Chromium, Firefox and WebKit.

**1.2.0, November 19–20, 2026 (one command, shared result, new page).** A documentation
audit on November 15 ran the conversion, corpus, packaging and local-check steps against
master `1eadb78` without tagging, publishing, deploying or dispatching CI; its release
check gave `passed=True complete=True: 944 cases pass, 0 fail, 0 unavailable`. On
November 19 the lead, with the owner's approval, ran the local steps at `7655e02` and
`9ea4c84` (identical artifacts), CI run 44686290383 (quality and installed-package jobs
passed on Linux, macOS and Windows; workflow disabled again), and created annotated tag
`v1.2.0` on `9ea4c84` with the wheel, sdist and `SHA256SUMS`. `gh release create` hit a
GraphQL rate limit, so the release was created through the REST API and the remote tag
confirmed with `git ls-remote`. The published assets were downloaded, their hashes checked
and the wheel installed. On November 20 the page was deployed to preview, checked, then
deployed to production: all ten live files equalled the build, the 1.1.0 files returned
404, and one SNES-to-DS conversion of the owner's saves on the live page matched the
command's bytes in Chromium, Firefox and WebKit. Notes in
[release-notes-1.2.0.md](../release-notes-1.2.0.md).

**1.1.0 and 1.0.0.** 1.2.0 was the first release with a `SHA256SUMS` asset. As read with
`gh release view` during the November 15 audit, `v1.1.0` has only
`saveconv-1.1.0-py3-none-any.whl` (SHA-256
`f0663de50d8d0f14cb34684b6f5db4c24cab1357bd63ebebc2ba993eb9b63067`) and
`saveconv-1.1.0.tar.gz` (`9042bfecac8961532a39d0d3af2a6075babd4040b67b5730acfd8db28a2ba4e9`).
Its release candidate passed CI run 40722714690, the last successful run before 1.2.0;
workflow inspection in the same audit identified CI `262962795`. Their audits:
[1.1.0 RC audit](rc-audit-1.1.0-validation.md),
[1.0.0 RC audit](rc-audit-validation.md) and
[release readiness (M24–M29)](release-readiness-validation.md).
