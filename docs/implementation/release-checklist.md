# Release checklist — 1.2.0

The DOCS pass ran conversion, corpus, packaging and local-check commands against
merged master `1eadb78`. It did **not** tag, publish, deploy, dispatch CI or change
GitHub settings. The remote-changing commands below are release-owner instructions,
validated against local `gh ... --help`, not claims that publication was performed.

**Performed November 19, 2026** by the lead after the owner's approval: steps 1–5 at
`7655e02`/`9ea4c84` (identical artifacts), step 6 as run `44686290383` (quality and the
installed-package jobs passed on Linux, macOS and Windows; workflow disabled again),
step 7 as annotated tag `v1.2.0` on `9ea4c84` with the wheel, sdist and `SHA256SUMS`.
The release was created through the REST API because `gh release create` hit a GraphQL
rate limit; the remote tag was confirmed with `git ls-remote` instead of `--verify-tag`.
The published assets were downloaded, their hashes checked and the wheel installed.
Step 8 was performed November 20: preview deployment checked, then production; all ten
live files equal the build, the 1.1.0 files return 404, and one SNES-to-DS conversion
of the owner's saves on the live page matched the command's bytes in Chromium, Firefox
and WebKit.

**1.2.1 (New Game+ fixes)** followed the same steps with `1.2.1` in place of `1.2.0`
(notes: `docs/release-notes-1.2.1.md`): performed November 21, 2026 as annotated tag
`v1.2.1` on `79927fa` after CI run 44939637527 on three systems; the page was deployed and
driven live in Chromium, Firefox and WebKit. Lessons from 1.2.0: the option that names the
output is `--out`; if `gh release create` hits the GraphQL rate limit, create the release
and upload the assets through the REST API and confirm the remote tag with
`git ls-remote`; the repository is private, so download assets with `gh api`, not `curl`.

**1.2.2 (page look and label fix)** was performed November 21, 2026 as annotated tag
`v1.2.2` on `3385593` **without step-2 CI**: two manual runs (44963423636, 44965878668)
stayed queued with no jobs for 90 minutes while GitHub reported no incident, and the
owner chose to publish on the local checks (T0, 944/944, leak scan, wheel installed in a
clean Python 3.13 environment; macOS only). The code differs from `v1.2.1` by eight lines
in `src/saveconv/web.py` and one test. The page was deployed and driven live in Chromium,
Firefox and WebKit. If the queued runs ever start, record their result here; the cause
is unknown (the lead's `gh` login cannot read Actions billing).

1. Finish M49's new page and its browser acceptance, reconcile M43/M40's still-open
   scope honestly, and review the [player guide](operator-guide.md). The deployed
   page remains 1.1.0 until separately rebuilt/deployed. Review all release changes.
2. Set version **1.2.0** consistently in `pyproject.toml`, `uv.lock`, release notes
   and changelog; master was bumped to 1.2.0 on November 19, 2026. Update
   README's release status at publication. Do not call an unbumped build 1.2.0.
3. Run T0 with the real corpus, and retain its exit code and full log:

   ```sh
   SAVECONV_LOCAL_DATA=/Users/auro/code/chrono_trigger_transfer/local-data scripts/check.sh > /tmp/docs-t0.txt 2>&1; echo $?
   ```

   Exit must be 0; T0 includes the absent-private-data run and 100% coverage gates.
   Adjust the private root for another machine. Commands below use this audit's
   ignored scratch; choose fresh output paths for a new release attempt.
4. Run release qualification with private payloads explicitly available:

   ```sh
   uv run python -m saveconv.games.chrono_trigger.release_check --local-data /Users/auro/code/chrono_trigger_transfer/local-data --output /Users/auro/code/chrono_trigger_transfer/local-data/runtime-probe/audit-20261115/docs/release-final.json
   ```

   Observed: `passed=True complete=True: 944 cases pass, 0 fail, 0 unavailable`.
   Require both booleans and all 944 cases; exit 0 alone can mean unavailable saves.
   These are frozen byte comparisons, not fresh gameplay or platform acceptance.
5. Run the leak scan, build wheel/sdist, scan the artifact directory, inspect
   archive contents and install the wheel outside the checkout:

   ```sh
   uv run python scripts/leak_scan.py
   uv build --out-dir /Users/auro/code/chrono_trigger_transfer/local-data/runtime-probe/audit-20261115/docs/dist
   uv run python scripts/leak_scan.py --path /Users/auro/code/chrono_trigger_transfer/local-data/runtime-probe/audit-20261115/docs/dist
   ```

   A preliminary artifact scan flagged `email` on the compressed sdist itself;
   member-by-member inspection found no flagged content. Recheck the final build
   and inspect every finding rather than treating a scan exit as self-explanatory.
   This audit's build is still 1.1.0. For publication rebuild from the reviewed,
   bumped commit, then generate `SHA256SUMS` for the wheel and sdist only (do not
   include the checksums file in its own input glob). Validate hashes after download.
6. Enable/dispatch/check/disable the manual workflow as the release owner:

   ```sh
   gh workflow enable ci.yml
   gh workflow run ci.yml --ref master
   gh run list --workflow ci.yml
   gh run view RUN_ID --exit-status
   gh workflow disable ci.yml
   ```

   `RUN_ID` is the actual newly dispatched run. Check quality and all installed-package
   jobs on Linux, macOS and Windows; disable again even after a failed run. Workflow
   inspection during this audit identified CI `262962795`; the latest prior successful
   run was `40722714690`. It does not qualify the new 1.2.0 commit.
7. After release approval, tag/push the reviewed commit by the project's release
   process. With the remote tag already present and fresh artifacts in `release-dist`,
   create the release with explicit assets:

   ```sh
   gh release create v1.2.0 release-dist/saveconv-1.2.0-py3-none-any.whl release-dist/saveconv-1.2.0.tar.gz release-dist/SHA256SUMS --verify-tag --title 1.2.0 --notes-file docs/release-notes-1.2.0.md
   ```

   The release notes must exist and state remaining gaps. `--verify-tag` prevents
   an accidental default-branch tag. This follows v1.1.0's wheel+sdist asset shape,
   adding a checksum asset. Read-only verification was run:

   ```sh
   gh release view v1.1.0 --json tagName,name,assets,url
   ```

   Actual prior assets: `saveconv-1.1.0-py3-none-any.whl` (SHA-256 `f0663de50d8d0f14cb34684b6f5db4c24cab1357bd63ebebc2ba993eb9b63067`)
   and `saveconv-1.1.0.tar.gz` (`9042bfecac8961532a39d0d3af2a6075babd4040b67b5730acfd8db28a2ba4e9`).
   **No checksum asset is attached to v1.1.0**; do not claim it was used there.
8. Rebuild/deploy and check the new page using the separately maintained
   [web procedure](web-page.md). Test representative conversions against CLI
   bytes and verify release downloads. Update the lead-owned changelog, milestones
   and handoff to distinguish released facts from pending work.
