from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import cast

import pytest

from saveconv.core import retroarch_session as rs
from saveconv.core.retroarch import RuntimeControlError, StepResult
from saveconv.core.retroarch_session import Session, SessionError


@dataclass
class FakeClient:
    """Scripted stand-in for the UDP client; records every call."""

    statuses: list[str | RuntimeControlError] = field(
        default_factory=list[str | RuntimeControlError]
    )
    step_status: str = "GET_STATUS PAUSED core,game,frame=60"
    step_error: RuntimeControlError | None = None
    control_error: RuntimeControlError | None = None
    on_send: Path | None = None
    calls: list[str] = field(default_factory=list[str])

    def status(self, *, timeout: float | None = None) -> str:
        self.calls.append("status")
        reply = self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]
        if isinstance(reply, RuntimeControlError):
            raise reply
        return reply

    def pause(self) -> None:
        self.calls.append("pause")
        if self.control_error:
            raise self.control_error

    def clear_input(self) -> None:
        self.calls.append("clear")

    def save_files(self) -> None:
        self.calls.append("save_files")

    def send(self, command: str) -> None:
        self.calls.append(command)
        if self.on_send is not None:
            self.on_send.write_bytes(b"png" + rs.PNG_TRAILER)

    def step(self, mask: int, frames: int, *, timeout: float = 30.0) -> StepResult:
        self.calls.append(f"step {mask} {frames}")
        if self.step_error:
            raise self.step_error
        return StepResult(frames, mask, self.step_status, 1.0)


def _inputs(tmp_path: Path) -> dict[str, Path]:
    paths = {name: tmp_path / "inputs" / name for name in ("retroarch", "core", "rom.nds", "save")}
    for path in paths.values():
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(path.name.encode())
    return paths


def _session(tmp_path: Path, port: int = 55000) -> Session:
    paths = _inputs(tmp_path)
    return rs.create_session(
        tmp_path / "session",
        platform="ds",
        port=port,
        executable=paths["retroarch"],
        core=paths["core"],
        rom=paths["rom.nds"],
        save=paths["save"],
        save_subdir="melonDS DS",
    )


def _no_sleep(_seconds: float) -> None:
    pass


def _serve(monkeypatch: pytest.MonkeyPatch, client: FakeClient) -> None:
    def use(_session: Session) -> FakeClient:
        return client

    monkeypatch.setattr(Session, "client", use)


def _use(monkeypatch: pytest.MonkeyPatch, client: FakeClient) -> None:
    _serve(monkeypatch, client)
    monkeypatch.setattr(rs.time, "sleep", _no_sleep)


@pytest.fixture
def owned_process(tmp_path: Path) -> Iterator[tuple[Session, subprocess.Popen[bytes]]]:
    session = _session(tmp_path, port=_free_port())
    # The config path in argv is what marks a process as this session's own.
    child = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)", str(session.config)]
    )
    helper = subprocess.Popen(["/bin/sh", "-c", "exit 0"])
    helper.wait()
    session.process_file.write_text(
        json.dumps({"pid": child.pid, "caffeinate_pid": helper.pid}), encoding="utf-8"
    )
    yield session, child
    if child.poll() is None:
        child.kill()
        child.wait()


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return cast(int, probe.getsockname()[1])


def test_config_isolates_directories_and_unbinds_hotkeys(tmp_path: Path) -> None:
    config = rs.render_config(tmp_path, 55123)
    lines = config.splitlines()
    assert 'network_cmd_port = "55123"' in lines
    assert f'savefile_directory = "{tmp_path / "saves"}"' in lines
    assert 'input_toggle_fast_forward = "nul"' in lines
    assert 'bundle_assets_extract_enable = "false"' in lines
    keys = [line.split(" = ")[0] for line in lines]
    assert len(keys) == len(set(keys)) and keys.count("vrr_runloop_enable") == 1


def test_create_session_records_inputs_and_isolated_layout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = _session(tmp_path)
    assert session.content.resolve() == (tmp_path / "inputs" / "rom.nds").resolve()
    assert session.save_file.read_bytes() == b"save"
    assert session.save_file.parent.name == "melonDS DS"
    assert session.platform == "ds" and session.port == 55000
    assert session.record["rom_sha256"] == rs.sha256_file(tmp_path / "inputs" / "rom.nds")
    assert session.screenshots.is_dir() and session.config.is_file()
    assert rs.load_session(session.root).record == session.record
    with pytest.raises(SessionError, match="already exists"):
        _session(tmp_path)


@pytest.mark.parametrize("port,missing", [(0, None), (55000, "core")])
def test_create_session_rejects_bad_inputs(tmp_path: Path, port: int, missing: str | None) -> None:
    paths = _inputs(tmp_path)
    if missing:
        paths[missing].unlink()
    with pytest.raises(SessionError, match=r"port|missing"):
        rs.create_session(
            tmp_path / "session",
            platform="ds",
            port=port,
            executable=paths["retroarch"],
            core=paths["core"],
            rom=paths["rom.nds"],
            save=paths["save"],
            save_subdir="x",
        )


def test_load_session_requires_a_session(tmp_path: Path) -> None:
    with pytest.raises(SessionError, match="not a session"):
        rs.load_session(tmp_path)


@pytest.fixture
def harness_source(tmp_path: Path) -> Path:
    root = tmp_path / "source-checkout"
    module = root / "src/saveconv/core/retroarch_session.py"
    module.parent.mkdir(parents=True)
    module.write_text("source harness\n", encoding="utf-8")
    subprocess.run(["git", "init", str(root)], capture_output=True, check=True)
    subprocess.run(["git", "add", str(module)], cwd=root, capture_output=True, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Runtime Test",
            "-c",
            "user.email=runtime@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-m",
            "Source harness",
        ],
        cwd=root,
        capture_output=True,
        check=True,
    )
    return module


def test_harness_revision_follows_loaded_source_instead_of_caller_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, harness_source: Path
) -> None:
    root = harness_source.parents[3]
    caller = tmp_path / "caller-checkout"
    subprocess.run(["git", "init", str(caller)], capture_output=True, check=True)
    monkeypatch.chdir(caller)
    monkeypatch.setattr(rs, "__file__", str(harness_source))
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=True
    ).stdout.strip()
    assert rs._harness_revision() == {"commit": commit, "dirty": False}  # pyright: ignore[reportPrivateUsage]
    harness_source.write_text("changed source harness\n", encoding="utf-8")
    assert rs._harness_revision() == {"commit": commit, "dirty": True}  # pyright: ignore[reportPrivateUsage]


@pytest.mark.parametrize("location", ["installed", "untracked", "no-git"])
def test_harness_revision_refuses_copies_without_source_checkout_identity(
    monkeypatch: pytest.MonkeyPatch, harness_source: Path, location: str
) -> None:
    root = harness_source.parents[3]
    monkeypatch.chdir(root)
    if location == "installed":
        module = root / ".venv/lib/python3.13/site-packages/saveconv/core/retroarch_session.py"
        module.parent.mkdir(parents=True)
        module.write_text("installed harness\n", encoding="utf-8")
    elif location == "untracked":
        subprocess.run(["git", "rm", "--cached", str(harness_source)], cwd=root, check=True)
        module = harness_source
    else:
        (root / ".git").rename(root / "git-metadata")
        module = harness_source
    monkeypatch.setattr(rs, "__file__", str(module))
    assert rs._harness_revision() == {"commit": None, "dirty": None}  # pyright: ignore[reportPrivateUsage]


def test_harness_revision_accepts_worktree_git_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, harness_source: Path
) -> None:
    root = harness_source.parents[3]
    worktree = tmp_path / "worktree"
    subprocess.run(
        ["git", "worktree", "add", "--detach", str(worktree)],
        cwd=root,
        capture_output=True,
        check=True,
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(rs, "__file__", str(worktree / harness_source.relative_to(root)))
    assert (worktree / ".git").is_file()
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=True
    ).stdout.strip()
    assert rs._harness_revision() == {"commit": commit, "dirty": False}  # pyright: ignore[reportPrivateUsage]


def test_harness_revision_handles_unavailable_git(
    monkeypatch: pytest.MonkeyPatch, harness_source: Path
) -> None:
    monkeypatch.setattr(rs, "__file__", str(harness_source))

    def fail(*_args: object, **_kwargs: object) -> None:
        raise OSError("no git")

    monkeypatch.setattr(rs.subprocess, "run", fail)
    assert rs._harness_revision() == {"commit": None, "dirty": None}  # pyright: ignore[reportPrivateUsage]


def test_session_lock_excludes_a_second_controller(tmp_path: Path) -> None:
    session = _session(tmp_path)
    with rs.session_lock(session):
        code = "import fcntl,sys;f=open(sys.argv[1],'a');fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)"
        other = subprocess.run([sys.executable, "-c", code, str(session.root / ".lock")])
        assert other.returncode != 0
        with pytest.raises(SessionError, match="another controller"), rs.session_lock(session):
            pass


def test_port_is_free_detects_a_bound_port() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as holder:
        holder.bind(("127.0.0.1", 0))
        assert not rs.port_is_free(holder.getsockname()[1])
    assert rs.port_is_free(_free_port())


def test_frame_counter_and_tokens() -> None:
    assert rs.frame_counter("GET_STATUS PAUSED core,game,frame=42") == 42
    with pytest.raises(RuntimeControlError, match="frame counter"):
        rs.frame_counter("GET_STATUS PAUSED core,game")
    assert rs.parse_token("none:30") == (0, 30)
    assert rs.parse_token("up+a:2") == (16 | 256, 2)
    for token in ("a", "a:0", "a:x", "jump:3"):
        with pytest.raises(ValueError, match=r"token|button"):
            rs.parse_token(token)


def test_launch_waits_for_frame_zero_and_records_process(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = _session(tmp_path, port=_free_port())
    client = FakeClient(
        statuses=[
            RuntimeControlError("not up"),
            "GET_STATUS PLAYING core,game,frame=0",
            "GET_STATUS PAUSED core,game,frame=0",
        ]
    )
    _use(monkeypatch, client)
    launched: list[list[str]] = []

    @dataclass
    class Child:
        pid: int

    def popen(args: list[str], **kwargs: object) -> Child:
        assert kwargs["stdin"] == subprocess.DEVNULL and kwargs["start_new_session"]
        launched.append(args)
        return Child(1000 + len(launched))

    record = rs.launch(session, popen=popen)
    assert launched[0][1] == "--start-paused" and launched[0][-1] == str(session.content)
    assert launched[1][:3] == ["caffeinate", "-dimsu", "-w"] and launched[1][3] == "1001"
    assert record["pid"] == 1001 and str(record["ready_status"]).endswith("frame=0")
    assert json.loads(session.process_file.read_text(encoding="utf-8"))["caffeinate_pid"] == 1002
    assert "launch" in session.actions.read_text(encoding="utf-8")
    with pytest.raises(SessionError, match="process record exists"):
        rs.launch(session, popen=popen)


def test_launch_gives_up_when_never_ready(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    session = _session(tmp_path, port=_free_port())
    _use(monkeypatch, FakeClient(statuses=["GET_STATUS PAUSED core,game,frame=9"]))

    @dataclass
    class Child:
        pid: int = 7

    def spawn(*_args: object, **_kwargs: object) -> Child:
        return Child()

    with pytest.raises(SessionError, match="never reported"):
        rs.launch(session, ready_timeout=0, popen=spawn)


def test_launch_refuses_busy_port_or_changed_inputs(tmp_path: Path) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as holder:
        holder.bind(("127.0.0.1", 0))
        busy = _session(tmp_path, port=holder.getsockname()[1])
        with pytest.raises(SessionError, match="in use"):
            rs.launch(busy)
    (tmp_path / "inputs" / "core").write_bytes(b"different")
    moved = Session(busy.root, {**busy.record, "port": _free_port()})
    with pytest.raises(SessionError, match="core changed"):
        rs.launch(moved)


def test_step_logs_exact_frames_and_failures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = _session(tmp_path)
    client = FakeClient(statuses=["GET_STATUS PAUSED core,game,frame=0"])
    _use(monkeypatch, client)
    record = rs.step(session, "a:60")
    assert record["frame_after"] == 60 and client.calls[-1] == "step 256 60"
    client.step_status = "GET_STATUS PAUSED core,game,frame=61"
    with pytest.raises(RuntimeControlError, match="advanced 61 frames"):
        rs.step(session, "a:60")
    client.step_error = RuntimeControlError("timed out")
    with pytest.raises(RuntimeControlError, match="timed out"):
        rs.step(session, "b:1")
    logged = [json.loads(line) for line in session.actions.read_text(encoding="utf-8").splitlines()]
    steps = [entry for entry in logged if entry["event"] == "step"]
    assert [entry.get("error") for entry in steps] == [None, None, "timed out"]
    assert [entry["event"] for entry in logged[:2]] == ["step-start", "step"]


def test_screenshot_returns_the_new_complete_png(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = _session(tmp_path)
    (session.screenshots / "old.png").write_bytes(b"old" + rs.PNG_TRAILER)
    client = FakeClient(
        statuses=["GET_STATUS PAUSED core,game,frame=1"], on_send=session.screenshots / "n.png"
    )
    _use(monkeypatch, client)
    assert rs.screenshot(session) == session.screenshots / "0001-n.png"
    assert client.calls[:2] == ["pause", "SCREENSHOT"]
    # RetroArch reuses a name within one second; the renamed first shot survives.
    assert rs.screenshot(session) == session.screenshots / "0002-n.png"
    assert (session.screenshots / "0001-n.png").is_file()
    client.on_send = None
    with pytest.raises(RuntimeControlError, match="no complete new screenshot"):
        rs.screenshot(session, timeout=0.01)


def test_stop_terminates_only_the_owned_process(
    owned_process: tuple[Session, subprocess.Popen[bytes]], monkeypatch: pytest.MonkeyPatch
) -> None:
    session, child = owned_process
    client = FakeClient(control_error=RuntimeControlError("no reply"))
    _serve(monkeypatch, client)
    state = rs.process_state(session)
    assert state["running"] and state["owned"]
    outcome = rs.stop(session)
    assert child.poll() is not None
    assert outcome["exited"] and outcome["caffeinate_exited"] and outcome["port_free"]
    assert outcome["control_failures_before_stop"] == ["no reply"]
    assert client.calls[:2] == ["save_files", "pause"]
    assert not session.process_file.exists()
    assert "save_sha256_after_stop" in (session.root / "logs" / "processes.jsonl").read_text(
        encoding="utf-8"
    )
    assert rs.process_state(session)["record"] is None
    with pytest.raises(SessionError, match="no process record"):
        rs.stop(session)


def test_client_refuses_a_session_without_its_own_live_process(
    owned_process: tuple[Session, subprocess.Popen[bytes]],
) -> None:
    session, child = owned_process
    # A refused launch leaves no record, while another session may hold the port.
    record = session.process_file.read_text(encoding="utf-8")
    session.process_file.unlink()
    with pytest.raises(SessionError, match="has no running process"):
        session.client()
    session.process_file.write_text(
        json.dumps({"pid": os.getpid(), "caffeinate_pid": 1}), encoding="utf-8"
    )
    with pytest.raises(SessionError, match="is not session's RetroArch"):
        session.client()
    session.process_file.write_text(record, encoding="utf-8")
    assert session.client().port == session.port
    assert session.client().port == session.port  # ownership is confirmed once per pid
    child.kill()
    child.wait()
    with pytest.raises(SessionError, match="has exited"):
        session.client()
    outcome = rs.stop(session)
    assert outcome["control_failures_before_stop"] == ["process had already exited"]


def test_stop_refuses_a_foreign_live_pid(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    session = _session(tmp_path)
    session.process_file.write_text(
        json.dumps({"pid": os.getpid(), "caffeinate_pid": 1}), encoding="utf-8"
    )
    with pytest.raises(SessionError, match="not this session"):
        rs.stop(session)


def test_stop_reports_a_process_that_ignores_sigterm(
    owned_process: tuple[Session, subprocess.Popen[bytes]], monkeypatch: pytest.MonkeyPatch
) -> None:
    session, _child = owned_process
    _serve(monkeypatch, FakeClient())

    def ignore(_pid: int, _signal: int) -> None:
        pass

    monkeypatch.setattr(rs.os, "kill", ignore)
    with pytest.raises(SessionError, match="did not exit"):
        rs.stop(session, timeout=0)


def test_reap_retires_only_dead_processes(
    owned_process: tuple[Session, subprocess.Popen[bytes]],
) -> None:
    session, child = owned_process
    with pytest.raises(SessionError, match="still alive"):
        rs.reap(session, "crash")
    child.kill()
    child.wait()
    assert rs.process_state(session)["running"] is False
    outcome = rs.reap(session, "emulator crashed")
    assert outcome["reason"] == "emulator crashed" and not session.process_file.exists()
    with pytest.raises(SessionError, match="no process record"):
        rs.reap(session, "again")


def test_alive_handles_permission_and_unknown_processes(monkeypatch: pytest.MonkeyPatch) -> None:
    def denied(_pid: int, _signal: int) -> None:
        raise PermissionError

    monkeypatch.setattr(rs.os, "kill", denied)
    assert rs._alive(1)  # pyright: ignore[reportPrivateUsage]
    assert rs._command_line(2**22 + 12345) is None  # pyright: ignore[reportPrivateUsage]


def test_stop_records_a_process_that_already_exited(
    owned_process: tuple[Session, subprocess.Popen[bytes]], monkeypatch: pytest.MonkeyPatch
) -> None:
    session, child = owned_process
    assert session.client().port == session.port
    child.kill()
    child.wait()
    _serve(monkeypatch, FakeClient())
    outcome = rs.stop(session)
    assert outcome["exited"] and not session.process_file.exists()


def test_recorded_steps_accepts_harness_and_earlier_logs(tmp_path: Path) -> None:
    log = tmp_path / "actions.jsonl"
    rows: list[dict[str, object]] = [
        {"event": "launch", "status": "GET_STATUS PAUSED core,game,frame=0"},
        {"event": "step", "token": "a:6", "mask": 256, "frames": 6},
        {"event": "step", "token": "b:1", "mask": 1, "frames": 1, "error": "timed out"},
        {"event": "screenshot", "path": "x.png"},
        {"action": "mask3072:600", "result": {"mask": 3072, "frames": 600}},
        {"action": "up:8", "mask": 16, "frames": 8},
        {"utc_epoch": 1.0, "action": "shot"},
    ]
    log.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    assert rs.recorded_steps(log) == ["a:6", "l+r:600", "up:8"]
    assert rs.mask_token(0, 30) == "none:30"
    with pytest.raises(ValueError, match="outside the known buttons"):
        rs.mask_token(0x8000, 1)


def _write_log(path: Path, rows: list[dict[str, object]]) -> Path:
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return path


def test_recorded_steps_fill_a_gap_from_an_interrupted_step(tmp_path: Path) -> None:
    def start(token: str, mask: int, frames: int, before: int) -> dict[str, object]:
        return {
            "event": "step-start",
            "token": token,
            "mask": mask,
            "frames": frames,
            "frame_before": before,
        }

    def done(token: str, mask: int, frames: int, before: int) -> dict[str, object]:
        return {
            **start(token, mask, frames, before),
            "event": "step",
            "frame_after": before + frames,
        }

    # The a:10 step was sent, then its process died before logging completion.
    log = _write_log(
        tmp_path / "interrupted.jsonl",
        [
            start("none:4", 0, 4, 0),
            done("none:4", 0, 4, 0),
            start("a:10", 256, 10, 4),
            start("up:2", 16, 2, 14),
            done("up:2", 16, 2, 14),
        ],
    )
    assert rs.recorded_steps(log) == ["none:4", "a:10", "up:2"]
    # A gap no interrupted step explains must not replay silently out of sync.
    unexplained = _write_log(
        tmp_path / "gap.jsonl", [done("none:4", 0, 4, 0), done("up:2", 16, 2, 14)]
    )
    with pytest.raises(ValueError, match="unlogged advance of 10 frames before frame 14"):
        rs.recorded_steps(unexplained)


def test_replay_steps_in_order_and_screenshots_inside_range(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = _session(tmp_path)
    stepped: list[str] = []

    def fake_step(_session: Session, token: str) -> dict[str, object]:
        stepped.append(token)
        return {}

    def fake_shot(_session: Session) -> Path:
        return tmp_path / f"shot-{len(stepped)}.png"

    monkeypatch.setattr(rs, "step", fake_step)
    monkeypatch.setattr(rs, "screenshot", fake_shot)
    result = rs.replay(session, ["a:1", "b:2", "none:3"], shot_range=(1, 2))
    assert stepped == ["a:1", "b:2", "none:3"]
    assert result == {"steps": 3, "screenshots": [str(tmp_path / "shot-2.png")]}
    assert rs.replay(session, ["a:1"]) == {"steps": 1, "screenshots": []}
