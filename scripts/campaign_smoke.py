"""Tier T2 load smoke for campaign conversions (plans/process.md, milestone M5).

For each selected corpus point and direction: convert the native save onto the earliest
native template of the other platform, boot it in an owned harness session, compare RAM
with the slot, walk on the world map, save in game, freeze, reload in a fresh process and
compare again. Results go to OUT/results.json; sessions stay under OUT for inspection.

    uv run python scripts/campaign_smoke.py local-data/runtime-probe/t2-campaign-YYYYMMDD \
        --points 12,3C,5A,66,6C

Acceptance per case: the loaded RAM matches the slot in every region (on DS the eight
opaque character bytes the game zeroes on every load are allowed), the party moves, the
game writes the slot, and the fresh reload matches the saved slot the same way.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal

from saveconv.games.chrono_trigger.adapters import snes
from saveconv.games.chrono_trigger.corpus import Corpus, CorpusPoint, CorpusSave, load_corpus

type Platform = Literal["snes", "ds"]

_REPO = Path(__file__).resolve().parents[1]
_LOCAL = _REPO / "local-data"
_RETROARCH = (
    _LOCAL / "runtime-probe/early-arc-20260928/runtime-reliability/candidate-v2/"
    "RetroArch-reliability.app/Contents/MacOS/RetroArch"
)
_CORES = {
    "snes": _LOCAL / "tools/retroarch/cores/snes9x_libretro.dylib",
    "ds": _LOCAL / "tools/retroarch/cores/melondsds_libretro.dylib",
}
_ROMS = {
    "snes": _LOCAL / "roms/chrono-trigger/snes/Chrono Trigger (USA) [SNES].sfc",
    "ds": _LOCAL / "roms/chrono-trigger/ds/Chrono Trigger (USA) (En,Fr) [NDS].nds",
}
# World-map save inputs recorded by earlier accepted harness sessions (ds-d1, snes-d1).
_SAVE_TOKENS = {
    "ds": "x:8 none:120 down:6 right:6 none:12 right:6 a:6 none:120 a:6 none:120 left:6 "
    "none:6 a:6 none:240",
    "snes": "x:2 none:60 left:2 none:20 a:2 none:60 a:2 none:30 a:2 none:180 b:2 none:30 "
    "b:2 none:90",
}
# Confirm inputs from the file-select screen, retried when a slower menu (a full late-game
# party) left the first presses unconsumed.
_CONFIRM_TOKENS = {
    "ds": "a:6 none:120 left:6 none:6 a:6 none:240",
    "snes": "a:2 none:30 a:2 none:180 b:2 none:30 b:2 none:90",
}
_MOVES = ("left:24", "right:24", "up:24", "down:24")
# Close the save screen and menu after an in-game save (the DS stays on its file list).
_CLOSE_MENU = "b:6 none:30 b:6 none:30 b:6 none:60"
_DS_OPAQUE_ZEROED = 8


@dataclass
class Result:
    case: str
    direction: str
    counter: str
    steps: dict[str, object] = field(default_factory=dict[str, object])
    passed: bool = False
    failure: str | None = None


def _run(*args: str) -> tuple[int, str]:
    completed = subprocess.run(args, cwd=_REPO, capture_output=True, text=True, check=False)
    return completed.returncode, completed.stdout + completed.stderr


def _rt(*args: str) -> tuple[int, dict[str, object] | str]:
    module = "saveconv.games.chrono_trigger.runtime_cli"
    code, out = _run("uv", "run", "python", "-m", module, *args)
    start = out.find("{")
    try:
        return code, json.loads(out[start:]) if start >= 0 else out
    except json.JSONDecodeError:
        return code, out


def _snes_template(template: CorpusSave, case: Path) -> str:
    """The SNES writer needs every slot checksum-valid: copy the template slot into all three."""

    raw = (_REPO / template.path).read_bytes()
    data = snes.extract_slots(raw)[template.slot - 1].data
    filled = bytearray(raw)
    for index in range(snes.SLOT_COUNT):
        filled[index * snes.SLOT_SIZE : (index + 1) * snes.SLOT_SIZE] = data
    prepared = case / "template-all-slots.srm"
    prepared.write_bytes(snes.write_snes_checksums(bytes(filled)))
    return str(prepared)


def _convert(source: CorpusSave, template: CorpusSave, out: Path) -> str | None:
    if source.platform == "snes-raw":
        args = ("snes-to-ds", "--snes", source.path, "--snes-slot", str(source.slot),
                "--ds-template", template.path, "--ds-slot", str(template.slot),
                "--target-profile", "chrono_trigger.ds.campaign_experimental")
    else:
        args = ("ds-to-snes", "--ds", source.path, "--ds-slot", str(source.slot),
                "--snes-template", _snes_template(template, out.parent),
                "--snes-slot", str(template.slot),
                "--target-profile", "chrono_trigger.snes.campaign_experimental")
    code, text = _run("uv", "run", "ct-convert", *args, "--out", str(out),
                      "--json-report", str(out.with_suffix(".report.json")))
    return None if code == 0 and out.exists() else text[-800:]


def _field_load_rewrite(region: dict[str, object], diff: dict[str, int], primary: bytes) -> bool:
    """Whether a difference is a field load's own rewrite. Loading a field save copies the
    primary location tuple into the tertiary one (native DS and SNES reloads do the same),
    recomputes the save-point latch 0x1CF from where the party stands, and on DS rewrites
    the scene locals."""

    name, offset = region["name"], diff["offset"]
    if name == "locals" or (name == "events" and offset == 0x1CF):
        return True
    if name == "location_tertiary":
        return diff["runtime"] == primary[offset]
    if name == "location" and offset >= 10:  # SNES: three five-byte tuples in one region
        return diff["runtime"] == primary[offset - 10]
    return False


def _region_verdict(
    session: Path, platform: Platform, field: bool = False
) -> tuple[bool, dict[str, str]]:
    """Judge the newest comparison: every region exact, except the DS load-zeroed bytes and,
    for field saves, the field load's own rewrites."""

    comparisons = list((session / "comparisons").glob("*.json"))
    if not comparisons:
        raise RuntimeError("boot produced no comparison (the load or identity check failed)")
    newest = max(comparisons, key=lambda path: path.stat().st_mtime)
    regions = json.loads(newest.read_text(encoding="utf-8"))["regions"]
    statuses = {region["name"]: region["status"] for region in regions}
    by_name = {region["name"]: region for region in regions}
    primary_region = by_name.get("location_primary") or by_name["location"]
    primary = Path(primary_region["artifact"]["path"]).read_bytes()
    ok = True
    for region in regions:
        diffs = region["actual_differences"]
        if region["status"] == "exact":
            continue
        if field and all(_field_load_rewrite(region, diff, primary) for diff in diffs):
            continue
        zeroed = all(diff["runtime"] == 0 for diff in diffs)
        if not (platform == "ds" and region["name"] == "characters" and zeroed
                and len(diffs) <= _DS_OPAQUE_ZEROED):
            ok = False
    return ok, statuses


def _position(session: Path) -> object:
    """The live world tile on a world map, else the field position."""

    _, where = _rt("where", str(session))
    if not isinstance(where, dict):
        return None
    on_world = int(str(where.get("map", "0x0")), 16) in range(0x1F0, 0x200)
    return where.get("world_xy") if on_world else where.get("field_xy")


def _move(result: Result, session: Path) -> None:
    before = _position(session)
    for move in _MOVES:
        _rt("press", str(session), move, "none:30")
        after = _position(session)
        if after is not None and after != before:
            result.steps["moved"] = move
            return
    result.steps["moved"] = None
    raise RuntimeError(f"party did not move from {before}")


def _save_in_game(result: Result, session: Path, platform: Platform, slot: int) -> None:
    _rt("press", str(session), *_SAVE_TOKENS[platform].split(), "shot")
    code, frozen = _rt("freeze", str(session), "smoke-save", "--slot", str(slot))
    retries = 0
    while code and retries < 2:
        retries += 1
        _rt("press", str(session), *_CONFIRM_TOKENS[platform].split(), "shot")
        code, frozen = _rt("freeze", str(session), "smoke-save", "--slot", str(slot))
    result.steps["save_confirm_retries"] = retries
    result.steps["freeze"] = "kept" if code == 0 else frozen
    if code:
        raise RuntimeError("the game did not write the slot")


def _smoke(
    result: Result, session: Path, platform: Platform, save: Path, port: int, slot: int,
    field: bool,
) -> None:
    """Field saves save first, while the party still stands on the save point."""

    code, created = _rt("new", str(session), "--platform", platform, "--port", str(port),
                        "--retroarch", str(_RETROARCH), "--core", str(_CORES[platform]),
                        "--rom", str(_ROMS[platform]), "--save", str(save))
    if code:
        raise RuntimeError(f"new failed: {created}")
    code, launched = _rt("launch", str(session))
    if code:
        raise RuntimeError(f"launch failed: {launched}")
    _rt("boot", str(session))
    loaded, statuses = _region_verdict(session, platform, field)
    result.steps["boot_regions"] = statuses
    if not loaded:
        raise RuntimeError("loaded RAM differs from the converted slot")
    if field:
        _save_in_game(result, session, platform, slot)
        _rt("press", str(session), *_CLOSE_MENU.split())
        _move(result, session)
    else:
        _move(result, session)
        _save_in_game(result, session, platform, slot)
    child = session.with_name(session.name + "-reload")
    code, _ = _rt("reload", str(session), "smoke-save", str(child), "--slot", str(slot))
    reloaded_ok, child_statuses = _region_verdict(child, platform, field)
    result.steps["reload_regions"] = child_statuses
    _rt("stop", str(child))
    if not reloaded_ok:
        raise RuntimeError(f"fresh reload differs from the saved slot (exit {code})")


def _case(
    out: Path, name: str, counter: int, direction: str, source: CorpusSave, template: CorpusSave,
    port: int, field: bool = False,
) -> tuple[Result, Path]:
    """Convert and smoke one case; returns the result and the case's session directory."""

    platform: Platform = "ds" if direction == "snes-to-ds" else "snes"
    result = Result(name, direction, f"0x{counter:02X}")
    case = out / f"{name}-{direction}"
    case.mkdir(exist_ok=True)
    converted = case / ("converted.sav" if platform == "ds" else "converted.srm")
    session = case / "session"
    failure = _convert(source, template, converted)
    if failure is not None:
        result.failure = f"conversion: {failure}"
        return result, session
    try:
        _smoke(result, session, platform, converted, port, template.slot, field)
        result.passed = True
    except RuntimeError as error:
        result.failure = str(error)
    finally:
        _rt("stop", str(session))
    return result, session


@dataclass
class _Run:
    out: Path
    corpus: Corpus
    earliest: CorpusPoint
    only: set[str]
    field: bool
    port: int
    results: list[Result] = field(default_factory=list[Result])

    def record(self, result: Result) -> None:
        self.results.append(result)
        print(json.dumps(asdict(result)), flush=True)
        (self.out / "results.json").write_text(
            json.dumps([asdict(item) for item in self.results], indent=2) + "\n",
            encoding="utf-8",
        )

    def wanted(self, name: str) -> bool:
        return not self.only or name in self.only


def _late(run: _Run) -> None:
    """Unpaired SNES saves past 0x6C to DS, then the DS game's own save back to SNES."""

    kind = "field" if run.field else "world"
    for name, counter, save in run.corpus.unpaired:
        if save.platform != "snes-raw" or counter <= 0x6C or save.kind != kind:
            continue
        if not run.wanted(name):
            continue
        forward, session = _case(
            run.out, name, counter, "snes-to-ds", save, run.earliest.ds, run.port, run.field
        )
        run.record(forward)
        if forward.passed:
            written = session / "frozen/smoke-save.sav"
            path = str(written.relative_to(_REPO)) if written.is_absolute() else str(written)
            game_save = CorpusSave("ds-raw", path, run.earliest.ds.slot, "", "world")
            back, _ = _case(
                run.out, name, counter, "ds-to-snes", game_save, run.earliest.snes,
                run.port + 1, run.field,
            )
            run.record(back)
        run.port += 2


def _paired(run: _Run, wanted: set[int]) -> None:
    """Paired corpus points (world pairs, or field pairs with --field), both directions."""

    chosen: dict[int, CorpusPoint] = {}
    for point in run.corpus.points:
        same_kind = point.snes.kind == point.ds.kind == ("field" if run.field else "world")
        if same_kind and run.wanted(point.id):
            chosen.setdefault(point.counter, point)
    for counter in sorted(wanted & set(chosen)):
        point = chosen[counter]
        for direction, source, template in (
            ("snes-to-ds", point.snes, run.earliest.ds),
            ("ds-to-snes", point.ds, run.earliest.snes),
        ):
            result, _ = _case(
                run.out, point.id, counter, direction, source, template, run.port, run.field
            )
            run.record(result)
            run.port += 1


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--points", default="12,3C,5A,66,6C")
    parser.add_argument(
        "--late",
        action="store_true",
        help="smoke unpaired SNES saves past 0x6C, then return each DS save the game wrote "
        "to SNES",
    )
    parser.add_argument(
        "--field",
        action="store_true",
        help="smoke save-point field saves instead of world saves",
    )
    parser.add_argument("--only", default="", help="comma-separated corpus ids to run")
    parser.add_argument("--port", type=int, default=55600)
    args = parser.parse_args()
    corpus = load_corpus(_REPO / "data/sample_corpus.json")
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)
    run = _Run(
        out=out,
        corpus=corpus,
        earliest=next(point for point in corpus.points if point.world_pair),
        only={value for value in args.only.split(",") if value},
        field=args.field,
        port=args.port,
    )
    if args.late:
        _late(run)
    else:
        _paired(run, {int(value, 16) for value in args.points.split(",")})


if __name__ == "__main__":
    main()
