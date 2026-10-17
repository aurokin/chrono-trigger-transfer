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
from saveconv.games.chrono_trigger.corpus import CorpusSave, load_corpus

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


def _region_verdict(session: Path, platform: Platform) -> tuple[bool, dict[str, str]]:
    """Judge the newest comparison: every region exact, except the DS load-zeroed bytes."""

    newest = max((session / "comparisons").glob("*.json"), key=lambda path: path.stat().st_mtime)
    regions = json.loads(newest.read_text(encoding="utf-8"))["regions"]
    statuses = {region["name"]: region["status"] for region in regions}
    ok = True
    for region in regions:
        if region["status"] == "exact":
            continue
        diffs = region["actual_differences"]
        zeroed = all(diff["runtime"] == 0 for diff in diffs)
        if not (platform == "ds" and region["name"] == "characters" and zeroed
                and len(diffs) <= _DS_OPAQUE_ZEROED):
            ok = False
    return ok, statuses


def _world_xy(session: Path) -> object:
    _, where = _rt("where", str(session))
    return where.get("world_xy") if isinstance(where, dict) else None


def _smoke(
    result: Result, session: Path, platform: Platform, save: Path, port: int, slot: int
) -> None:
    code, created = _rt("new", str(session), "--platform", platform, "--port", str(port),
                        "--retroarch", str(_RETROARCH), "--core", str(_CORES[platform]),
                        "--rom", str(_ROMS[platform]), "--save", str(save))
    if code:
        raise RuntimeError(f"new failed: {created}")
    code, launched = _rt("launch", str(session))
    if code:
        raise RuntimeError(f"launch failed: {launched}")
    _rt("boot", str(session))
    loaded, statuses = _region_verdict(session, platform)
    result.steps["boot_regions"] = statuses
    if not loaded:
        raise RuntimeError("loaded RAM differs from the converted slot")
    before = _world_xy(session)
    moved = None
    for move in _MOVES:
        _rt("press", str(session), move, "none:30")
        after = _world_xy(session)
        if after is not None and after != before:
            moved = move
            break
    result.steps["moved"] = moved
    if moved is None:
        raise RuntimeError(f"party did not move from world {before}")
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
    child = session.with_name(session.name + "-reload")
    code, _ = _rt("reload", str(session), "smoke-save", str(child), "--slot", str(slot))
    reloaded_ok, child_statuses = _region_verdict(child, platform)
    result.steps["reload_regions"] = child_statuses
    _rt("stop", str(child))
    if not reloaded_ok:
        raise RuntimeError(f"fresh reload differs from the saved slot (exit {code})")


def _case(
    out: Path, name: str, counter: int, direction: str, source: CorpusSave, template: CorpusSave,
    port: int,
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
        _smoke(result, session, platform, converted, port, template.slot)
        result.passed = True
    except RuntimeError as error:
        result.failure = str(error)
    finally:
        _rt("stop", str(session))
    return result, session


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--points", default="12,3C,5A,66,6C")
    parser.add_argument(
        "--late",
        action="store_true",
        help="smoke unpaired SNES world saves past 0x6C, then return each DS save the game "
        "wrote to SNES",
    )
    parser.add_argument("--only", default="", help="comma-separated corpus ids to run")
    parser.add_argument("--port", type=int, default=55600)
    args = parser.parse_args()
    only = {value for value in args.only.split(",") if value}
    corpus = load_corpus(_REPO / "data/sample_corpus.json")
    world = [point for point in corpus.points if point.world_pair]
    earliest = world[0]
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)
    results: list[Result] = []
    port = args.port

    def record(result: Result) -> None:
        results.append(result)
        print(json.dumps(asdict(result)), flush=True)
        (out / "results.json").write_text(
            json.dumps([asdict(item) for item in results], indent=2) + "\n", encoding="utf-8"
        )

    if args.late:
        for name, counter, save in corpus.unpaired:
            if save.platform != "snes-raw" or save.kind != "world" or counter <= 0x6C:
                continue
            if only and name not in only:
                continue
            forward, session = _case(out, name, counter, "snes-to-ds", save, earliest.ds, port)
            record(forward)
            if forward.passed:
                written = session / "frozen/smoke-save.sav"
                game_save = CorpusSave(
                    "ds-raw", str(written.relative_to(_REPO)) if written.is_absolute()
                    else str(written), earliest.ds.slot, "", "world",
                )
                back, _ = _case(
                    out, name, counter, "ds-to-snes", game_save, earliest.snes, port + 1
                )
                record(back)
            port += 2
        return
    wanted = {int(value, 16) for value in args.points.split(",")}
    chosen = {}
    for point in world:
        chosen.setdefault(point.counter, point)
    for counter in sorted(wanted & set(chosen)):
        point = chosen[counter]
        for direction, source, template in (
            ("snes-to-ds", point.snes, earliest.ds),
            ("ds-to-snes", point.ds, earliest.snes),
        ):
            result, _ = _case(out, point.id, counter, direction, source, template, port)
            record(result)
            port += 1


if __name__ == "__main__":
    main()
