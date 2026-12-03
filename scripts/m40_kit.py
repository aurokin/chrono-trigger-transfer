"""Windows check kit for M40: the same conversions on two machines, compared by hash.

``build`` runs on the lead's machine: it copies the private inputs and the released wheel
into an ignored kit folder, runs every case with an installed ``ct-convert`` and records
exit codes, output hashes and printed text as ``expected.json``. ``check`` runs on the
other machine (Windows) against that kit and reports every difference.

Standard library only, so the kit needs nothing but Python 3.13 and the wheel. The kit
holds private saves: it lives under ignored ``local-data/`` and is never committed.
Runbook: plans/windows-session.md.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import subprocess
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path

# Tracked files every kit carries, relative to the repository root.
KIT_FILES = (
    "scripts/m40_kit.py",
    "scripts/steam_snapshot.py",
    "plans/windows-session.md",
    "plans/windows-verification.md",
)
PINNED_STEAM_EXE = "8fe9d75e4cdc279645c5bc932fc163fd67147255fc0c673ac45bbf0a6d2e00d7"
STEAM_EXE = "{steam_exe}"


@dataclass(frozen=True)
class Case:
    """One or more commands run in a fresh folder that holds only ``files``."""

    name: str
    question: str
    files: dict[str, str]  # name inside the case folder -> kit input name
    steps: tuple[tuple[str, ...], ...]
    steam: bool = False


# Kit input name -> path under local-data/ on the machine that builds the kit.
INPUTS: dict[str, str] = {
    "owner.srm": "runtime-probe/web-20261116/lead-check/live121/cli/Chrono Trigger (USA).srm",
    "owner.sav": (
        "runtime-probe/web-20261116/lead-check/live121/cli/Chrono Trigger (USA) (En,Fr).sav"
    ),
    "jp.srm": "runtime-probe/web-20261116/lead-check/jp/jp.srm",
    "jp-ds.sav": "runtime-probe/web-20261116/lead-check/jp/ds.sav",
    "early-ds.sav": "runtime-probe/early-arc-20260928/ds-runtime/post-organ-game-saved.sav",
    "herb-steam-slot2.bin": "runtime-probe/pending-20261025/steam-m38d/steam-source.bin",
    "ngplus.srm": "runtime-probe/audit-20261115/ngplus-file-case/c2-ngplus.srm",
    "ngplus-ds.sav": "runtime-probe/audit-20261115/ngplus-file-case/ds.sav",
    "ngplus.restoration.json": "runtime-probe/audit-20261115/ngplus-file-case/c1.restoration.json",
    "lower-exp.srm": "runtime-probe/audit-20261115/ngplus-file-case/m43-ngplus.srm",
}
_OWNER = {"Chrono Trigger (USA).srm": "owner.srm", "Chrono Trigger (USA) (En,Fr).sav": "owner.sav"}
_NGPLUS = {"ds.sav": "ngplus-ds.sav", "c1.restoration.json": "ngplus.restoration.json"}
_SLOTS = ("--source-slot", "1", "--destination-slot", "1")

CASES: tuple[Case, ...] = (
    Case("version", "Which version is the installed command?", {}, (("--version",),)),
    Case(
        "owner-there-and-back",
        "The owner's SNES save to DS, then that DS save back to SNES with its restoration file.",
        _OWNER,
        (
            (
                "Chrono Trigger (USA).srm",
                "Chrono Trigger (USA) (En,Fr).sav",
                "--out",
                "out.sav",
                "--report",
                "there.json",
            ),
            ("out.sav", "Chrono Trigger (USA).srm", "--out", "back.srm"),
        ),
    ),
    Case(
        "owner-ds-to-snes",
        "The owner's DS save to SNES, first trip.",
        _OWNER,
        (("Chrono Trigger (USA) (En,Fr).sav", "Chrono Trigger (USA).srm", "--out", "out.srm"),),
    ),
    Case(
        "owner-preview",
        "A preview prints the plan and writes nothing.",
        _OWNER,
        (
            (
                "Chrono Trigger (USA).srm",
                "Chrono Trigger (USA) (En,Fr).sav",
                "--out",
                "p.sav",
                "--preview",
            ),
        ),
    ),
    Case(
        "folder-with-kana-and-spaces",
        "Do folder names with spaces and non-ASCII characters work as arguments?",
        {f"セーブ データ/{name}": source for name, source in _OWNER.items()},
        (
            (
                "セーブ データ/Chrono Trigger (USA).srm",
                "セーブ データ/Chrono Trigger (USA) (En,Fr).sav",
                "--out",
                "セーブ データ/out.sav",
            ),
        ),
    ),
    Case(
        "ngplus-with-restoration-file",
        "A New Game+ SNES save with a restoration file written in New Game+.",
        {"c2-ngplus.srm": "ngplus.srm", **_NGPLUS},
        (
            (
                "c2-ngplus.srm",
                "ds.sav",
                *_SLOTS,
                "--restoration-file",
                "c1.restoration.json",
                "--out",
                "out.sav",
            ),
        ),
    ),
    Case(
        "refusal-other-save",
        "A restoration file from another save is refused with the same sentence.",
        {"m43-ngplus.srm": "lower-exp.srm", **_NGPLUS},
        (
            (
                "m43-ngplus.srm",
                "ds.sav",
                *_SLOTS,
                "--restoration-file",
                "c1.restoration.json",
                "--out",
                "out.sav",
            ),
        ),
    ),
    Case(
        "kana-names-refusal",
        "A Japanese save with kana names onto a DS save asks which DS version.",
        {"jp.srm": "jp.srm", "ds.sav": "jp-ds.sav"},
        (("jp.srm", "ds.sav", *_SLOTS, "--snes-version", "japan", "--out", "out.sav"),),
    ),
    Case(
        "kana-names-kept-on-usa-ds",
        "The same pair with the DS version stated.",
        {"jp.srm": "jp.srm", "ds.sav": "jp-ds.sav"},
        (
            (
                "jp.srm",
                "ds.sav",
                *_SLOTS,
                "--snes-version",
                "japan",
                "--ds-version",
                "usa",
                "--out",
                "out.sav",
            ),
        ),
    ),
    Case(
        "steam-there-and-back",
        "DS to a Steam slot and back with this machine's own executable (build 11890051).",
        {"ds.sav": "early-ds.sav", "save_01.bin": "herb-steam-slot2.bin", "fwd/.keep": ""},
        (
            (
                "ds.sav",
                "save_01.bin",
                "--source-slot",
                "1",
                "--destination-slot",
                "2",
                "--steam-exe",
                STEAM_EXE,
                "--out",
                "fwd/save_01.bin",
            ),
            (
                "fwd/save_01.bin",
                "ds.sav",
                "--source-slot",
                "2",
                "--destination-slot",
                "1",
                "--steam-exe",
                STEAM_EXE,
                "--out",
                "returned.sav",
            ),
        ),
        steam=True,
    ),
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _text(raw: bytes) -> list[str]:
    """Printed lines, however this machine encoded them."""
    try:
        decoded = raw.decode("utf-8")
    except UnicodeDecodeError:
        decoded = raw.decode(sys.getdefaultencoding(), errors="replace")
    return decoded.replace("\r\n", "\n").splitlines()


def run_case(case: Case, kit: Path, work: Path, ct_convert: str, steam_exe: str | None) -> dict:
    """Run one case in an empty folder and describe what it printed and wrote."""
    folder = work / case.name
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    for name, source in case.files.items():
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if source:
            shutil.copyfile(kit / "inputs" / source, target)
        else:
            target.write_bytes(b"")
    given = {path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file()}
    steps = []
    for arguments in case.steps:
        filled = (steam_exe if a == STEAM_EXE and steam_exe else a for a in arguments)
        command = [ct_convert, *filled]
        done = subprocess.run(command, cwd=folder, capture_output=True, check=False)
        steps.append(
            {"exit": done.returncode, "stdout": _text(done.stdout), "stderr": _text(done.stderr)}
        )
    written = {
        path.relative_to(folder).as_posix(): sha256(path)
        for path in sorted(folder.rglob("*"))
        if path.is_file() and path.relative_to(folder).as_posix() not in given
    }
    return {"steps": steps, "written": written}


def _missing(case: Case, kit: Path) -> list[str]:
    return sorted({s for s in case.files.values() if s and not (kit / "inputs" / s).is_file()})


def run_all(kit: Path, work: Path, ct_convert: str, steam_exe: str | None) -> dict[str, dict]:
    results: dict[str, dict] = {}
    for case in CASES:
        missing = _missing(case, kit)
        if missing:
            results[case.name] = {"skipped": f"inputs not in the kit: {', '.join(missing)}"}
        elif case.steam and not steam_exe:
            results[case.name] = {"skipped": "no --steam-exe given"}
        else:
            results[case.name] = run_case(case, kit, work, ct_convert, steam_exe)
    return results


def _written_differences(expected: dict[str, str], actual: dict[str, str]) -> list[str]:
    failures: list[str] = []
    for name in sorted(expected.keys() | actual.keys()):
        want, got = expected.get(name), actual.get(name)
        if want is None:
            failures.append(f"{name}: written here, not expected")
        elif got is None:
            failures.append(f"{name}: expected, not written here")
        elif want != got:
            failures.append(f"{name}: {got[:16]} here, expected {want[:16]}")
    return failures


def differences(expected: dict, actual: dict) -> tuple[list[str], list[str]]:
    """Return (failures, text notes): bytes and exit codes fail, printed text is a note."""
    if "skipped" in expected or "skipped" in actual:
        if expected.get("skipped") == actual.get("skipped"):
            return [], []
        return [f"not compared: {actual.get('skipped') or expected.get('skipped')}"], []
    failures: list[str] = []
    notes: list[str] = []
    for index, (want, got) in enumerate(zip(expected["steps"], actual["steps"], strict=True), 1):
        if want["exit"] != got["exit"]:
            failures.append(f"step {index}: exit {got['exit']}, expected {want['exit']}")
        notes += [
            f"step {index}: {stream} differs"
            for stream in ("stdout", "stderr")
            if want[stream] != got[stream]
        ]
    return failures + _written_differences(expected["written"], actual["written"]), notes


def _write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=1, ensure_ascii=False) + "\n", "utf-8")


def _steam_exe_fact(steam_exe: str | None) -> dict | None:
    if not steam_exe:
        return None
    digest = sha256(Path(steam_exe))
    return {"sha256": digest, "is_pinned_build": digest == PINNED_STEAM_EXE}


def build(args: argparse.Namespace) -> int:
    kit: Path = args.kit
    (kit / "inputs").mkdir(parents=True, exist_ok=True)
    absent = []
    for name, relative in INPUTS.items():
        source = args.local_data / relative
        if source.is_file():
            shutil.copyfile(source, kit / "inputs" / name)
        else:
            absent.append(name)
    wheel: Path = args.wheel
    shutil.copyfile(wheel, kit / wheel.name)
    repository = Path(__file__).resolve().parents[1]
    for tracked in KIT_FILES:
        shutil.copyfile(repository / tracked, kit / Path(tracked).name)
    results = run_all(kit, args.work, args.ct_convert, args.steam_exe)
    expected = {
        "kit_version": 1,
        "wheel": {"name": wheel.name, "sha256": sha256(wheel)},
        "built_on": platform.platform(),
        "page_download": {
            "what": "the owner's pair converted SNES to DS on the live page",
            "sha256": results["owner-there-and-back"].get("written", {}).get("out.sav"),
        },
        "cases": results,
    }
    _write_json(kit / "expected.json", expected)
    archive = kit.with_suffix(".zip")
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        for path in sorted(kit.rglob("*")):
            if path.is_file():
                bundle.write(path, Path(kit.name) / path.relative_to(kit))
    for name, result in results.items():
        print(f"{name}: {result.get('skipped') or 'recorded'}")
    if absent:
        print(f"inputs not found: {', '.join(absent)}")
    print(f"kit: {kit}\narchive: {archive} sha256 {sha256(archive)}")
    return 1 if absent else 0


def check(args: argparse.Namespace) -> int:
    kit: Path = args.kit
    expected = json.loads((kit / "expected.json").read_text("utf-8"))
    actual = run_all(kit, args.work, args.ct_convert, args.steam_exe)
    report: dict = {
        "kit_version": expected["kit_version"],
        "wheel": expected["wheel"],
        "checked_on": platform.platform(),
        "python": platform.python_version(),
        "steam_exe": _steam_exe_fact(args.steam_exe),
        "cases": {},
    }
    failed = 0
    for case in CASES:
        failures, notes = differences(expected["cases"][case.name], actual[case.name])
        verdict = "DIFFERENT" if failures else "same"
        if "skipped" in actual[case.name]:
            verdict = "skipped" if not failures else "NOT COMPARED"
        failed += bool(failures)
        report["cases"][case.name] = {
            "question": case.question,
            "verdict": verdict,
            "failures": failures,
            "text_notes": notes,
            "actual": actual[case.name],
        }
        print(f"{verdict:12} {case.name}")
        for line in (*failures, *notes):
            print(f"             {line}")
    _write_json(args.out, report)
    print(f"report: {args.out}")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name, handler in (("build", build), ("check", check)):
        sub = commands.add_parser(name)
        sub.set_defaults(handler=handler)
        sub.add_argument("--kit", type=Path, required=True, help="Kit folder.")
        sub.add_argument("--ct-convert", required=True, help="Installed ct-convert to run.")
        sub.add_argument("--steam-exe", help="This machine's own Chrono Trigger.exe.")
        sub.add_argument("--work", type=Path, required=True, help="Empty scratch folder.")
        if name == "build":
            sub.add_argument("--wheel", type=Path, required=True, help="Released wheel.")
            sub.add_argument("--local-data", type=Path, required=True)
        else:
            sub.add_argument("--out", type=Path, required=True, help="Result JSON to write.")
    args = parser.parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
