"""The comparison rule of the M40 check kit: bytes and exit codes fail, text is a note."""

import importlib.util
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "m40_kit", Path(__file__).parents[1] / "scripts/m40_kit.py"
)
assert spec and spec.loader
kit = importlib.util.module_from_spec(spec)
sys.modules["m40_kit"] = kit
spec.loader.exec_module(kit)


def result(exit_code: int, stdout: list[str], written: dict[str, str]) -> dict[str, object]:
    return {"steps": [{"exit": exit_code, "stdout": stdout, "stderr": []}], "written": written}


def test_different_bytes_missing_files_and_exit_codes_fail() -> None:
    wanted = {"out.sav": "a" * 64, "out.sav.restoration.json": "b" * 64}
    expected = result(0, ["Wrote out.sav"], wanted)
    actual = result(2, ["Wrote out.sav"], {"out.sav": "c" * 64, "extra.txt": "d" * 64})

    failures, notes = kit.differences(expected, actual)

    assert failures == [
        "step 1: exit 2, expected 0",
        "extra.txt: written here, not expected",
        f"out.sav: {'c' * 16} here, expected {'a' * 16}",
        "out.sav.restoration.json: expected, not written here",
    ]
    assert notes == []


def test_printed_text_alone_is_a_note_not_a_failure() -> None:
    expected = result(0, ["Wrote fwd/save_01.bin"], {"fwd/save_01.bin": "a" * 64})
    actual = result(0, ["Wrote fwd\\save_01.bin"], {"fwd/save_01.bin": "a" * 64})

    assert kit.differences(expected, actual) == ([], ["step 1: stdout differs"])


def test_a_case_run_on_one_machine_only_is_not_a_pass() -> None:
    expected = result(0, [], {"returned.sav": "a" * 64})
    skipped = {"skipped": "no --steam-exe given"}

    assert kit.differences(expected, skipped) == (["not compared: no --steam-exe given"], [])
    assert kit.differences(skipped, skipped) == ([], [])
