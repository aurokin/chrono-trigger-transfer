# Steam M39B — partial checkpoint through Medina

October 27, 2026. **Partial: magic `4D` and Medina world `4E` qualify; the
assigned later campaign and converted-output play remain open.** The
[record](../../data/steam_m39b_validation.json) contains hashes, limitations,
cleanup and exact resume instructions. Two entries append to the
[corpus](../../data/steam_corpus.json); all 21 M39A entries and their metadata
remain unchanged. Private evidence is under
`local-data/runtime-probe/pending-20261025/steam-m39b/` in the main checkout,
mirrored from herb's `~/workspace/ct-m37/m39b-20261027/`.

**Qualified saves:** the exact M39A `4C` manual save continued through
Spekkio's ceremony after corrected clockwise laps; the optional fight was
declined. The `4D` save freshly loads at End of Time with C/M/L, levels
11/11/10, 1,587 G and 10:52, and Lightning listed. Native spring healing,
Gaspar's post-grant talk, the Medina pillar and residence exit lead to `4E`.
Its world save freshly loads with the same party/levels/gold, full active
HP/MP and 10:58. Field/menu screenshots establish displayed state; no
whole-payload runtime comparison was performed.

**Comparisons:** 3,244 enumerated semantic comparisons yield **2,917 matched,
276 player variance, 51 unknown**, with every residual retained. Unrecruited
Magus's remaining EXP is the previously established native initialization
difference. Other unresolved event/history and extended-script differences
remain unknown. Names use NFKC; repeated Steam names and DS timer copies
agree internally. Opaque bytes, unowned locals and global/container semantics
are unassessed. The Medina pair is world versus DS Heckran save-point field:
equal counter and party do not establish identical history or field portability.
Existing DS provenance was used without new DS runtime sessions.

**Four conversion attempts, four refusals:** both directions reject `4D`
and `4E` under the existing early/`5D`/`6C` gate. No output was installed or
played, no gate/source code changed, and no converter defect is established.
The requested two native converted outputs remain outstanding.

**Exploratory cave play:** entrance enemies, Octoblobs, another two-enemy
group, slimes and a four-enemy group were won without an observed knockout.
Lightning, Ice, Fire, Aura and Antipode were used. Idle damage, auto-mode
timing mistakes, failed laps, navigation misses and bookmark/Resume attempts
are retained. Resume returned to map entrances or the EOT save-point area;
bookmark previews retained earlier resources. Their cause is unestablished.
These attempts are excluded, and cave progress is not one uninterrupted replay.
The water route did not yield a qualified field save before this stop.

**Resume from `snapshots/medina4e-world.tar.gz`, manual slot 1**, container
SHA-256 `2158c81d11ceb0c40caa6eeec9625078d01b94ef2779bb7619140ab312992dfb`:
world `1F0`, (116,47), C/M/L, 1,587 G, 10:58. After a fresh prefix backup,
restore that folder, launch the existing offline client and choose **Load
Game**, slot 1, Yes. No cave battles belong to this save. The final cave
folder and bookmarks are diagnostic evidence, not the qualified resume source.
Next: normal Heckran field save/reload, Heckran/Zombor/Tata `5D`, admitted
conversions in both directions, then `6C`/`88`/`BD` and natural Epoch V1/V2.

**Cleanup:** all 27 prefix-user files, sizes, modes, types and symlinks match
the pre-test backup; both archives hash `5378581e…ef7ff2f`. Test saves/userdata
were moved to evidence and copied locally. Only the original Cloud marker
remains. Game/input daemon stopped; original Steam PID 98468 unchanged,
visibly OFFLINE, Cloud ON. No DS session started. Online sync and haste untested.

T0 exits **0**: ruff, basedpyright, xenon; private pytest **4,317 passed,
5 skipped**; absent-private **3,010 passed, 1,312 skipped**, both **100% line/branch
coverage**. No conversion-code change; release check not rerun. Later recruits,
Frog/Masamune, Magus's castle, Epoch, NG+ and vehicles remain unverified.
