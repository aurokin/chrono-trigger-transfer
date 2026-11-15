# Release checklist

- Run `scripts/check.sh` for T0, including private and absent-private-data runs.
- Run `uv run python -m saveconv.games.chrono_trigger.release_check --output /tmp/release-check.json` and confirm `passed` and `complete`.
- Update versions in `pyproject.toml`, `uv.lock`, `CHANGELOG.md`, `README.md`, and release notes; review the stated scope and limits.
- Run `python scripts/leak_scan.py` on the tracked tree and inspect all findings before publication.
- Run `uv build --out-dir /tmp/release-dist` and scan the built artifacts with `python scripts/leak_scan.py --path /tmp/release-dist`; inspect archive contents separately if flagged.
- Enable the manual-only CI workflow, dispatch it, check all platforms, and disable it again. The precise UI procedure is not confirmed here.
- Tag the reviewed commit, then create the release with wheel, sdist and checksums, for example:

  ```sh
  shasum -a 256 /tmp/release-dist/* > /tmp/release-dist/SHA256SUMS
  gh release create v<VERSION> /tmp/release-dist/* --notes-file docs/release-notes-<VERSION>.md
  ```

  Confirm the tag and release assets before publishing; the exact prior release command was not recorded.
- Rebuild and deploy the page as described in [web-page.md](web-page.md):

  ```sh
  uv run python scripts/build_web.py
  rsync -a --delete --exclude .vercel dist-web/ ~/workspace/chrono-trigger-save-transport-deploy/
  cd ~/workspace/chrono-trigger-save-transport-deploy
  with-secret vercel -- vercel deploy
  with-secret vercel -- vercel deploy --prod
  ```

  Review the preview first. The deploy folder and secret wrapper live outside git.
- Check the live page and release downloads, including representative conversions; update `plans/handoff.md`.
