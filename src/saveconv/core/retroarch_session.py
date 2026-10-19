"""Owned, isolated RetroArch sessions for gameplay evidence.

A session is one directory holding a generated config, a link to the content,
the core's save file, screenshots, logs and an append-only action log. Launch,
input, screenshots and cleanup are recorded there; shared RetroArch state is
neither read for settings nor written. Game-specific boot, capture and save
checks belong to the game layer. Use one controller per session: every public
operation expects the caller to hold ``session_lock``.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, cast

from saveconv.core.retroarch import RetroArchClient, RuntimeControlError

SESSION_FILE = "session.json"
PROCESS_FILE = "process.json"
PNG_TRAILER = bytes.fromhex("0000000049454e44ae426082")

BUTTONS: dict[str, int] = {
    "b": 1,
    "y": 2,
    "select": 4,
    "start": 8,
    "up": 16,
    "down": 32,
    "left": 64,
    "right": 128,
    "a": 256,
    "x": 512,
    "l": 1024,
    "r": 2048,
}

# Keyboard hotkeys are unbound so stray keystrokes (for example from a computer-use
# agent) cannot fast-forward, load states, reset or quit an evidence session.
HOTKEYS = (
    "audio_mute",
    "cheat_index_minus",
    "cheat_index_plus",
    "cheat_toggle",
    "desktop_menu_toggle",
    "exit_emulator",
    "fps_toggle",
    "frame_advance",
    "game_focus_toggle",
    "grab_mouse_toggle",
    "hold_fast_forward",
    "hold_slowmotion",
    "load_state",
    "menu_toggle",
    "netplay_game_watch",
    "netplay_player_chat",
    "pause_toggle",
    "reset",
    "rewind",
    "save_state",
    "screenshot",
    "shader_next",
    "shader_toggle",
    "state_slot_decrease",
    "state_slot_increase",
    "toggle_fast_forward",
    "toggle_fullscreen",
    "volume_down",
    "volume_up",
)

# Pacing and safety values match the configs qualified on September 28-29, 2026.
PINNED_SETTINGS: dict[str, str] = {
    "config_save_on_exit": "false",
    "bundle_assets_extract_enable": "false",
    "network_cmd_enable": "true",
    "network_remote_enable": "false",
    "vrr_runloop_enable": "true",
    "video_vsync": "true",
    "video_swap_interval": "1",
    "video_adaptive_vsync": "false",
    "video_hard_sync": "false",
    "video_frame_delay": "0",
    "video_frame_delay_auto": "false",
    "video_threaded": "false",
    "video_max_swapchain_images": "3",
    "video_refresh_rate": "60.000000",
    "video_driver": "gl",
    "video_fullscreen": "false",
    "video_gpu_screenshot": "false",
    "video_shader_enable": "false",
    "audio_enable": "false",
    "audio_mute_enable": "true",
    "audio_mixer_mute_enable": "true",
    "audio_sync": "true",
    "fastforward_ratio": "1.0",
    "fastforward_frameskip": "true",
    "run_ahead_enabled": "false",
    "preemptive_frames_enable": "false",
    "rewind_enable": "false",
    "menu_pause_libretro": "true",
    "pause_nonactive": "false",
    "pause_on_disconnect": "false",
    "history_list_enable": "false",
    "content_runtime_log": "false",
    "content_runtime_log_aggregate": "false",
    "savestate_auto_load": "false",
    "savestate_auto_save": "false",
    "savestate_auto_index": "false",
    "savefiles_in_content_dir": "false",
    "savestates_in_content_dir": "false",
    "screenshots_in_content_dir": "false",
    "sort_savefiles_enable": "true",
    "sort_savefiles_by_content_enable": "false",
    "autosave_interval": "0",
    "block_sram_overwrite": "false",
    "global_core_options": "false",
    "game_specific_options": "false",
    "auto_overrides_enable": "false",
    "auto_remaps_enable": "false",
    "cheevos_enable": "false",
    "discord_allow": "false",
    "input_menu_toggle_gamepad_combo": "0",
    "input_quit_gamepad_combo": "0",
}


class Spawned(Protocol):
    """The part of a spawned process that launch records."""

    @property
    def pid(self) -> int: ...


class SessionError(RuntimeError):
    """A session precondition failed; nothing further was attempted."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def render_config(root: Path, port: int) -> str:
    """Return a complete generated config; RetroArch defaults fill unlisted keys."""
    settings = dict(PINNED_SETTINGS)
    settings["network_cmd_port"] = str(port)
    settings.update({f"input_{name}": "nul" for name in HOTKEYS})
    directories = {
        "savefile_directory": "saves",
        "savestate_directory": "states",
        "screenshot_directory": "screenshots",
        "system_directory": "system",
        "cache_directory": "cache",
        "playlist_directory": "playlists",
        "log_dir": "logs",
        "core_options_path": "config/core-options.cfg",
    }
    settings.update({key: str(root / value) for key, value in directories.items()})
    return "".join(f'{key} = "{value}"\n' for key, value in sorted(settings.items()))


@dataclass(frozen=True)
class Session:
    root: Path
    record: dict[str, object]

    @property
    def platform(self) -> str:
        return cast(str, self.record["platform"])

    @property
    def port(self) -> int:
        return cast(int, self.record["port"])

    @property
    def config(self) -> Path:
        return self.root / "config" / "retroarch.cfg"

    @property
    def content(self) -> Path:
        return self.root / cast(str, self.record["content"])

    @property
    def save_file(self) -> Path:
        return self.root / cast(str, self.record["save_file"])

    @property
    def screenshots(self) -> Path:
        return self.root / "screenshots"

    @property
    def actions(self) -> Path:
        return self.root / "actions.jsonl"

    @property
    def process_file(self) -> Path:
        return self.root / PROCESS_FILE

    def client(self) -> RetroArchClient:
        """A control client for this session's own running RetroArch.

        Ports are shared between sessions over time. If this session's launch was
        refused because another session still held the port, commands sent to the
        port would drive that other game while being logged here.
        """
        require_own_process(self)
        return RetroArchClient(self.port)


def _harness_revision() -> dict[str, object]:
    """Record the loaded source checkout's revision; installed copies have no Git identity."""
    module = Path(__file__).resolve()
    root = module.parents[3]
    relative = Path("src/saveconv/core/retroarch_session.py")
    if module != root / relative or not (root / ".git").exists():
        return {"commit": None, "dirty": None}
    try:
        subprocess.run(
            ["git", "ls-files", "--error-unmatch", "--", str(relative)],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        )
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=True
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return {"commit": None, "dirty": None}
    return {"commit": commit, "dirty": bool(dirty)}


def create_session(
    root: Path,
    *,
    platform: str,
    port: int,
    executable: Path,
    core: Path,
    rom: Path,
    save: Path,
    save_subdir: str,
    parent: dict[str, object] | None = None,
    core_options: str = "",
) -> Session:
    """Create a new session directory; never reuse or overwrite an existing one.

    ``core_options`` is the core's option file, recorded by hash with the session.
    """
    if root.exists():
        raise SessionError(f"session directory already exists: {root}")
    if not 1 <= port <= 65535:
        raise SessionError("port must be between 1 and 65535")
    for path in (executable, core, rom, save):
        if not path.is_file():
            raise SessionError(f"missing input file: {path}")
    root = root.resolve()
    for name in ("config", "content", "saves", "states", "screenshots", "system", "cache"):
        (root / name).mkdir(parents=True)
    (root / "playlists").mkdir()
    (root / "logs").mkdir()
    content = Path("content") / f"game{rom.suffix.lower()}"
    (root / content).symlink_to(rom.resolve())
    save_file = Path("saves") / save_subdir / "game.srm"
    (root / save_file).parent.mkdir(parents=True)
    shutil.copyfile(save, root / save_file)
    config = render_config(root, port)
    (root / "config" / "retroarch.cfg").write_text(config, encoding="utf-8")
    (root / "config" / "core-options.cfg").write_text(core_options, encoding="utf-8")
    (root / "actions.jsonl").touch()
    record: dict[str, object] = {
        "version": 1,
        "platform": platform,
        "port": port,
        "created": time.time(),
        "executable": str(executable.resolve()),
        "executable_sha256": sha256_file(executable),
        "core": str(core.resolve()),
        "core_sha256": sha256_file(core),
        "rom": str(rom.resolve()),
        "rom_sha256": sha256_file(rom),
        "content": str(content),
        "save_file": str(save_file),
        "input_save": str(save.resolve()),
        "input_save_sha256": sha256_file(save),
        "config_sha256": hashlib.sha256(config.encode()).hexdigest(),
        "core_options_sha256": hashlib.sha256(core_options.encode()).hexdigest(),
        "parent": parent,
        "harness": _harness_revision(),
    }
    (root / SESSION_FILE).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return Session(root, record)


def load_session(root: Path) -> Session:
    path = root / SESSION_FILE
    if not path.is_file():
        raise SessionError(f"not a session directory: {root}")
    record = cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))
    return Session(root.resolve(), record)


@contextmanager
def session_lock(session: Session) -> Iterator[None]:
    """Hold an exclusive lock so two controllers never share one command port."""
    with (session.root / ".lock").open("a", encoding="utf-8") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise SessionError(f"another controller holds {session.root}") from error
        yield


def append_record(path: Path, record: dict[str, object]) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")


def port_is_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def _command_line(pid: int) -> str | None:
    result = subprocess.run(
        # -ww: unlimited width, or Linux ps truncates the config path it must show.
        ["ps", "-ww", "-p", str(pid), "-o", "command="],
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def _alive(pid: int) -> bool:
    try:
        # Reap our own exited child so it is not mistaken for a live zombie.
        if os.waitpid(pid, os.WNOHANG)[0] == pid:
            return False
    except ChildProcessError:
        pass
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _wait_exit(pid: int, timeout: float) -> bool:
    deadline = time.monotonic() + timeout
    while _alive(pid):
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.1)
    return True


def _process_record(session: Session) -> dict[str, object] | None:
    if not session.process_file.is_file():
        return None
    return cast(dict[str, object], json.loads(session.process_file.read_text(encoding="utf-8")))


def owns_process(session: Session, pid: int) -> bool:
    command = _command_line(pid)
    return command is not None and str(session.config) in command


# (config path, pid) pairs whose ownership ``ps`` already confirmed; a pid stays its
# session's until it exits, which the cheap liveness check catches.
_OWNED: set[tuple[str, int]] = set()


def require_own_process(session: Session) -> None:
    """Refuse control unless this session's recorded process is alive and its own."""
    record = _process_record(session)
    if record is None:
        raise SessionError(
            f"{session.root.name} has no running process; port {session.port} may belong "
            "to another session"
        )
    pid = cast(int, record["pid"])
    if not _alive(pid):
        raise SessionError(f"{session.root.name}'s process {pid} has exited; reap it")
    key = (str(session.config), pid)
    if key not in _OWNED:
        if not owns_process(session, pid):
            raise SessionError(f"pid {pid} is not {session.root.name}'s RetroArch")
        _OWNED.add(key)


def process_state(session: Session) -> dict[str, object]:
    """Report whether the recorded process is alive and still this session's own."""
    record = _process_record(session)
    if record is None:
        return {"running": False, "record": None, "port_free": port_is_free(session.port)}
    pid = cast(int, record["pid"])
    return {
        "running": _alive(pid),
        "owned": owns_process(session, pid),
        "record": record,
        "port_free": port_is_free(session.port),
    }


def frame_counter(status: str) -> int:
    match = re.search(r"frame=(\d+)$", status)
    if match is None:
        raise RuntimeControlError(f"status has no frame counter: {status!r}")
    return int(match.group(1))


def launch(
    session: Session,
    *,
    ready_timeout: float = 20.0,
    popen: Callable[..., Spawned] = subprocess.Popen,
) -> dict[str, object]:
    """Start the owned process paused at core frame zero, after verifying all inputs."""
    if _process_record(session) is not None:
        raise SessionError("a process record exists; stop or reap it first")
    if not port_is_free(session.port):
        raise SessionError(f"port {session.port} is already in use")
    for key in ("executable", "core", "rom"):
        actual = sha256_file(Path(cast(str, session.record[key])))
        if actual != session.record[f"{key}_sha256"]:
            raise SessionError(f"{key} changed since session creation")
    log_index = len(list((session.root / "logs").glob("runtime-*.log")))
    args = [
        cast(str, session.record["executable"]),
        "--start-paused",
        "--verbose",
        "--log-file",
        str(session.root / "logs" / f"runtime-{log_index}.log"),
        "-c",
        str(session.config),
        "-L",
        cast(str, session.record["core"]),
        str(session.content),
    ]
    save_sha256 = sha256_file(session.save_file)
    with (session.root / "logs" / f"stdout-{log_index}.log").open("wb") as output:
        child = popen(
            args,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    # Detached children must not inherit the caller's pipes, or a shell pipeline waits on them.
    awake = popen(
        ["caffeinate", "-dimsu", "-w", str(child.pid)],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    record: dict[str, object] = {
        "pid": child.pid,
        "caffeinate_pid": awake.pid,
        "argv": args,
        "started": time.time(),
        "save_sha256_at_launch": save_sha256,
        "fast_forward": "never enabled; hotkeys unbound",
    }
    session.process_file.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    client = session.client()
    deadline = time.monotonic() + ready_timeout
    while True:
        try:
            status = client.status(timeout=0.25)
            if status.startswith("GET_STATUS PAUSED ") and frame_counter(status) == 0:
                break
        except RuntimeControlError:
            pass
        if time.monotonic() >= deadline:
            raise SessionError("runtime never reported PAUSED at frame 0; stop it before retrying")
        time.sleep(0.1)
    record["ready_status"] = status
    session.process_file.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    append_record(session.actions, {"epoch": time.time(), "event": "launch", "status": status})
    return record


def parse_token(token: str) -> tuple[int, int]:
    """Parse ``button[+button]:frames`` or ``none:frames`` into (mask, frames)."""
    buttons, separator, count = token.partition(":")
    if not separator or not count.isdigit() or int(count) < 1:
        raise ValueError(f"invalid input token {token!r}; expected BUTTONS:FRAMES")
    mask = 0
    if buttons != "none":
        for name in buttons.split("+"):
            if name not in BUTTONS:
                raise ValueError(f"unknown button {name!r} in {token!r}")
            mask |= BUTTONS[name]
    return mask, int(count)


def mask_token(mask: int, frames: int) -> str:
    """Render a RetroPad mask as a ``button[+button]:frames`` token."""
    names = [name for name, bit in BUTTONS.items() if mask & bit]
    if mask & ~sum(BUTTONS.values()):
        raise ValueError(f"mask {mask:#x} has bits outside the known buttons")
    return f"{'+'.join(names) if names else 'none'}:{frames}"


def _gap_token(
    row: dict[str, object], last_after: int | None, started: dict[str, object] | None
) -> str | None:
    """Return the token of an interrupted step that explains a frame gap, or raise.

    ``step`` logs a ``step-start`` before sending; a process killed after sending
    leaves the core advanced with no completion record. Such a gap is replayable only
    when it equals the frames of the unmatched start at the gap's beginning.
    """
    before = row.get("frame_before")
    if last_after is None or not isinstance(before, int) or before == last_after:
        return None
    if (
        started is not None
        and started.get("frame_before") == last_after
        and started.get("frames") == before - last_after
    ):
        return mask_token(cast(int, started["mask"]), cast(int, started["frames"]))
    raise ValueError(f"unlogged advance of {before - last_after} frames before frame {before}")


def recorded_steps(path: Path) -> list[str]:
    """Return the completed frame-exact steps of a harness or earlier step log as tokens.

    Accepts harness ``actions.jsonl`` step records and earlier logs whose rows carry
    ``mask``/``frames`` at the top level or under ``result``. Failed steps and
    non-step records (screenshots, captures, launches) are skipped. A frame gap
    between consecutive harness steps is filled from the interrupted ``step-start``
    that explains it; any other gap raises rather than replaying out of sync.
    """
    tokens: list[str] = []
    last_after: int | None = None
    started: dict[str, object] | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        row = cast(dict[str, object], json.loads(line))
        event = row.get("event", "step")
        if event == "step-start":
            # Keep the first start after a completion: a later one cannot explain the gap.
            started = started or row
            continue
        if event != "step":
            continue
        if "error" in row:
            started = None
            continue
        interrupted = _gap_token(row, last_after, started)
        if interrupted is not None:
            tokens.append(interrupted)
        source = cast(dict[str, object], row.get("result", row))
        mask, frames = source.get("mask"), source.get("frames")
        if isinstance(mask, int) and isinstance(frames, int):
            tokens.append(mask_token(mask, frames))
        after = row.get("frame_after")
        last_after = after if isinstance(after, int) else None
        started = None
    return tokens


def replay(
    session: Session,
    tokens: list[str],
    *,
    shot_range: tuple[int, int] | None = None,
) -> dict[str, object]:
    """Step recorded tokens in order, screenshotting after indexes inside ``shot_range``.

    Replaying reproduces a recorded route only from identical save bytes, boot inputs
    and emulator build; compare the recorded captures rather than assuming it did.
    """
    shots: list[str] = []
    for index, token in enumerate(tokens):
        step(session, token)
        if shot_range is not None and shot_range[0] <= index < shot_range[1]:
            shots.append(str(screenshot(session)))
    return {"steps": len(tokens), "screenshots": shots}


def step(session: Session, token: str, *, timeout: float = 120.0) -> dict[str, object]:
    """Hold one input for an exact frame count and log it, including failures."""
    mask, frames = parse_token(token)
    client = session.client()
    before = frame_counter(client.status())
    record: dict[str, object] = {
        "epoch": time.time(),
        "event": "step",
        "token": token,
        "mask": mask,
        "frames": frames,
        "frame_before": before,
    }
    # Logged before sending, so a step interrupted after the core advanced stays replayable.
    append_record(session.actions, {**record, "event": "step-start"})
    try:
        result = client.step(mask, frames, timeout=timeout)
    except RuntimeControlError as error:
        append_record(session.actions, {**record, "error": str(error)})
        raise
    after = frame_counter(result.status)
    record.update(frame_after=after, elapsed_seconds=result.elapsed_seconds)
    append_record(session.actions, record)
    if after - before != frames:
        raise RuntimeControlError(f"{token}: core advanced {after - before} frames, not {frames}")
    return record


def screenshot(session: Session, *, timeout: float = 5.0) -> Path:
    """Request a screenshot and return the single new, complete PNG it produced.

    RetroArch names screenshots by the second, so a second shot within the same
    second would overwrite the first. Each result is renamed with a sequence
    number, which keeps earlier evidence and lets the next shot appear as new.
    """
    client = session.client()
    client.pause()
    before = set(session.screenshots.glob("*.png"))
    client.send("SCREENSHOT")
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        client.status()
        new = sorted(set(session.screenshots.glob("*.png")) - before)
        if len(new) == 1 and new[0].read_bytes().endswith(PNG_TRAILER):
            kept = new[0].rename(new[0].with_name(f"{len(before):04d}-{new[0].name}"))
            append_record(
                session.actions,
                {"epoch": time.time(), "event": "screenshot", "path": str(kept)},
            )
            return kept
        time.sleep(0.05)
    raise RuntimeControlError("no complete new screenshot appeared")


def _archive_process_record(session: Session, outcome: dict[str, object]) -> None:
    history = session.root / "logs" / "processes.jsonl"
    append_record(history, outcome)
    session.process_file.unlink()


def stop(session: Session, *, timeout: float = 10.0) -> dict[str, object]:
    """Stop only this session's process and its caffeinate, then verify the port is free.

    Cartridge saves are flushed first: a SIGTERM alone can drop in-game saves that
    the core has not yet written to disk.
    """
    record = _process_record(session)
    if record is None:
        raise SessionError("no process record to stop")
    pid = cast(int, record["pid"])
    if _alive(pid) and not owns_process(session, pid):
        raise SessionError(f"pid {pid} is alive but is not this session's RetroArch")
    control: list[str] = []
    if _alive(pid):
        client = session.client()
        for action in (client.save_files, client.pause, client.clear_input):
            try:
                action()
            except RuntimeControlError as error:
                control.append(str(error))
        os.kill(pid, signal.SIGTERM)
    else:
        control.append("process had already exited")
    exited = _wait_exit(pid, timeout)
    if not exited:
        raise SessionError(f"pid {pid} did not exit after SIGTERM")
    awake = cast(int, record["caffeinate_pid"])
    caffeinate_exited = _wait_exit(awake, 5.0)
    outcome: dict[str, object] = {
        **record,
        "stopped": time.time(),
        "signal": "SIGTERM",
        "exited": exited,
        "caffeinate_exited": caffeinate_exited,
        "control_failures_before_stop": control,
        "port_free": port_is_free(session.port),
        "save_sha256_after_stop": sha256_file(session.save_file),
    }
    _archive_process_record(session, outcome)
    append_record(session.actions, {"epoch": time.time(), "event": "stop"})
    return outcome


def reap(session: Session, reason: str) -> dict[str, object]:
    """Retire the record of a process that already exited, keeping why it ended."""
    record = _process_record(session)
    if record is None:
        raise SessionError("no process record to reap")
    if _alive(cast(int, record["pid"])):
        raise SessionError("the recorded process is still alive; use stop")
    outcome: dict[str, object] = {
        **record,
        "reaped": time.time(),
        "reason": reason,
        "port_free": port_is_free(session.port),
        "save_sha256_after_exit": sha256_file(session.save_file),
    }
    _archive_process_record(session, outcome)
    append_record(session.actions, {"epoch": time.time(), "event": "reap", "reason": reason})
    return outcome
