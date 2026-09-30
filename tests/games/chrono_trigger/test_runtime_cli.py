from __future__ import annotations

import json
from pathlib import Path

import pytest

from saveconv.core.retroarch_session import Session, SessionError
from saveconv.games.chrono_trigger import runtime_cli as cli
from saveconv.games.chrono_trigger import runtime_harness as harness


class FakeClient:
    """Answers the status and memory reads the CLI performs itself."""

    def status(self) -> str:
        return "GET_STATUS PAUSED core,game,frame=5"

    def read_memory(self, address: int, size: int) -> bytes:
        return bytes([address & 0xFF] * size)


def _serve(monkeypatch: pytest.MonkeyPatch) -> None:
    def use(_session: Session) -> FakeClient:
        return FakeClient()

    monkeypatch.setattr(Session, "client", use)


def _new(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Path:
    for name in ("retroarch", "core", "rom.sfc", "save"):
        (tmp_path / name).write_bytes(name.encode())
    root = tmp_path / "session"
    code = cli.main(
        [
            *("new", str(root), "--platform", "snes", "--port", "55000"),
            *("--retroarch", str(tmp_path / "retroarch"), "--core", str(tmp_path / "core")),
            *("--rom", str(tmp_path / "rom.sfc"), "--save", str(tmp_path / "save")),
        ]
    )
    assert code == 0 and json.loads(capsys.readouterr().out)["platform"] == "snes"
    return root


def test_new_creates_a_session(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = _new(tmp_path, capsys)
    assert (root / "input.save").read_bytes() == b"save"


def test_commands_dispatch_under_the_session_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = str(_new(tmp_path, capsys))
    _serve(monkeypatch)
    calls: list[str] = []

    def record(name: str, result: object = None) -> object:
        def call(*args: object, **_kwargs: object) -> object:
            calls.append(f"{name} {' '.join(str(a) for a in args[1:])}".strip())
            return result if result is not None else {"ok": name}

        return call

    monkeypatch.setattr(cli, "launch", record("launch"))
    monkeypatch.setattr(cli, "step", record("step"))
    monkeypatch.setattr(cli, "screenshot", record("shot", Path("x.png")))
    monkeypatch.setattr(cli, "stop", record("stop"))
    monkeypatch.setattr(cli, "reap", record("reap"))
    monkeypatch.setattr(harness, "boot", record("boot"))
    monkeypatch.setattr(harness, "capture", record("capture"))
    monkeypatch.setattr(harness, "freeze", record("freeze"))
    monkeypatch.setattr(harness, "compare", record("compare", {"passed": True}))
    monkeypatch.setattr(harness, "reload", record("reload"))
    monkeypatch.setattr(harness, "where", record("where"))

    def fake_replay(
        _session: Session, tokens: list[str], *, shot_range: tuple[int, int] | None
    ) -> dict[str, object]:
        calls.append(f"replay {' '.join(tokens)} {shot_range}")
        return {"steps": len(tokens)}

    monkeypatch.setattr(cli, "replay", fake_replay)
    log = tmp_path / "log.jsonl"
    log.write_text("".join(json.dumps({"mask": m, "frames": 2}) + "\n" for m in (0, 256, 1)))
    commands = [
        ["launch", root],
        ["boot", root, "--slot", "2"],
        ["press", root, "a:2", "shot"],
        ["shot", root],
        ["capture", root, "label"],
        ["freeze", root, "label", "--slot", "1"],
        ["compare", root, "label", "save.srm", "--slot", "1"],
        ["stop", root],
        ["reap", root, "--reason", "crashed"],
        ["reload", root, "label", "child"],
        ["boot", root, "--boot-tokens", "none:9 a:2"],
        ["where", root],
        ["replay", root, str(log), "--first", "1", "--count", "1", "--shot-range", "0:1"],
        ["replay", root, str(log)],
    ]
    for command in commands:
        assert cli.main(command) == 0, command
    assert calls == [
        "launch",
        "boot 2 None",
        "step a:2",
        "shot",
        "shot",
        "capture label",
        "freeze label 1",
        "compare label save.srm 1",
        "stop",
        "reap crashed",
        "reload label child 1 None",
        "boot 1 ('none:9', 'a:2')",
        "where",
        "replay a:2 (0, 1)",
        "replay none:2 a:2 b:2 None",
    ]
    capsys.readouterr()
    assert cli.main(["read", root, "2c53", "2"]) == 0
    assert json.loads(capsys.readouterr().out) == {"address": "2c53", "hex": "5353"}


def test_status_reports_emulator_only_while_running(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = str(_new(tmp_path, capsys))
    _serve(monkeypatch)
    assert cli.main(["status", root]) == 0
    assert "emulator" not in json.loads(capsys.readouterr().out)

    def running(_session: Session) -> dict[str, object]:
        return {"running": True}

    monkeypatch.setattr(cli, "process_state", running)
    assert cli.main(["status", root]) == 0
    assert json.loads(capsys.readouterr().out)["emulator"].endswith("frame=5")


def test_failures_and_unpassed_comparisons_have_distinct_exit_codes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = str(_new(tmp_path, capsys))

    def unpassed(*_args: object) -> dict[str, object]:
        return {"passed": False}

    monkeypatch.setattr(harness, "compare", unpassed)
    assert cli.main(["compare", root, "label", "save", "--slot", "1"]) == 2

    def refuse(*_args: object) -> None:
        raise SessionError("no process record to stop")

    monkeypatch.setattr(cli, "stop", refuse)
    assert cli.main(["stop", root]) == 1
    assert "no process record" in capsys.readouterr().err
    assert cli.main(["status", str(tmp_path / "missing")]) == 1
