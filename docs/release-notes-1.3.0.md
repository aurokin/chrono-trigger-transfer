# 1.3.0

Prepared December 3, 2026 (tag `v1.3.0`). The wheel, source archive and `SHA256SUMS` are
attached to the GitHub release; no package index upload.
[Changelog](../CHANGELOG.md) · [Player guide](implementation/operator-guide.md) ·
[1.2.2 notes](release-notes-1.2.2.md)

## Scope

1.3.0 closes the last open milestone: Steam on Windows and Steam Cloud were checked on
real machines. It fixes two things found on the way. SNES/DS conversions, the result
structure and the restoration file format are unchanged from
[1.2.2](release-notes-1.2.2.md): all 944 release cases give the same bytes. The
[browser page](https://chrono-trigger-save-transport.vercel.app) changes only its version
number.

## What changed for a player

- **Steam on Windows is no longer "unverified".** On a Windows 11 PC a DS save converted
  into the Steam game loaded with the right party, gold and play time, played, saved,
  loaded again after a restart, and converted back to a DS save that loads on DS.
- **So is Steam Cloud, for one save and two machines.** With Cloud switched back on after
  the import, Steam uploaded nothing until the game was started and closed, then sent the
  imported save unchanged; it arrived byte for byte on a Linux machine and came back
  after a save there. When both sides had changed, Steam asked which to keep, giving only
  two dates. The [import steps](implementation/operator-guide.md#locate-import-and-recover)
  describe this.
- **`--report` after a refused Steam conversion.** A Steam pair refused because the output
  exists, sits inside the save folder or would overwrite an input now writes the refused
  report, as SNES/DS pairs do.
- **Stricter output paths on Windows.** A junction, a link whose target is missing, or a
  link named inside a Steam save folder is refused as an output path.

## Evidence

- [M40 record](implementation/m40-windows-cloud-validation.md): the kit's ten conversions
  on Windows against the Mac's hashes; the page in Edge, Chrome and Firefox; the Steam
  import, play and return; the Cloud steps with every hash compared.
- 2,150 runs of the command over the private corpus (previews, conversions, return trips,
  every option, refusals) gave identical exit codes, text and files before and after the
  command-line changes.
- Release qualification: 944 frozen cases, all passing with none unavailable; none
  changed. These are byte comparisons, not gameplay.

## Known gaps

- Steam Deck is untested. Steam stays limited to build 11890051 and the tested kinds of
  save.
- The Cloud check used one save, one account and two machines. Which side Steam keeps
  when it does not ask was not mapped. A slot file that is only missing locally is
  downloaded again at the next launch.
- On Windows the game was driven by mouse through its Touch Pad/Mouse interface, by an
  agent; Firefox and the forced-colours view of the page were checked through browser
  automation, not by hand.
- The gaps listed for [1.2.2](release-notes-1.2.2.md#known-gaps) still apply, except its
  first: this release has a test run on Linux, macOS and Windows.
