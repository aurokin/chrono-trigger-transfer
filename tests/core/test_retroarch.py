from __future__ import annotations

import socket
import threading
from collections.abc import Iterator
from contextlib import contextmanager

import pytest

from saveconv.core import retroarch
from saveconv.core.retroarch import RetroArchClient, RuntimeControlError


@contextmanager
def _udp_reply(payload: bytes | None) -> Iterator[tuple[int, list[bytes]]]:
    received: list[bytes] = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as server:
        server.bind(("127.0.0.1", 0))
        server.settimeout(1)

        def serve() -> None:
            command, address = server.recvfrom(65535)
            received.append(command)
            if payload is not None:
                server.sendto(payload, address)

        thread = threading.Thread(target=serve)
        thread.start()
        try:
            yield server.getsockname()[1], received
        finally:
            thread.join(timeout=2)
            assert not thread.is_alive()


def _script(monkeypatch: pytest.MonkeyPatch, replies: list[str | RuntimeControlError]) -> list[str]:
    commands: list[str] = []

    def request(_client: RetroArchClient, command: str, *, timeout: float | None = None) -> str:
        assert timeout is None or timeout > 0
        commands.append(command)
        reply = replies.pop(0)
        if isinstance(reply, RuntimeControlError):
            raise reply
        return reply

    monkeypatch.setattr(RetroArchClient, "request", request)
    return commands


def _step_acks() -> list[str | RuntimeControlError]:
    return [
        "SET_PAUSE PAUSED",
        "SET_INPUT_PORT 0 mask=256 lx=0 ly=0 rx=0 ry=0",
        "STEP_FRAME 60",
    ]


def test_udp_exchange_uses_requested_endpoint_and_one_command() -> None:
    with _udp_reply(b"GET_STATUS PAUSED snes,game,frame=123\n") as (port, commands):
        client = RetroArchClient(port)
        assert client.status() == "GET_STATUS PAUSED snes,game,frame=123"
    assert commands == [b"GET_STATUS\n"]


@pytest.mark.parametrize("payload", [None, b"\xff"])
def test_missing_or_non_ascii_reply_is_not_success(payload: bytes | None) -> None:
    with (
        _udp_reply(payload) as (port, commands),
        pytest.raises(RuntimeControlError, match="GET_STATUS"),
    ):
        RetroArchClient(port, command_timeout=0.1).status(timeout=0.1)
    assert commands == [b"GET_STATUS\n"]


@pytest.mark.parametrize("command", ["", "GET_STATUS\nSET_PAUSE OFF", "PING\r", "PING\0"])
def test_invalid_command_is_rejected_before_network_io(command: str) -> None:
    with pytest.raises(ValueError, match="single nonempty line"):
        RetroArchClient(1).request(command)


def test_non_ascii_command_has_explicit_failure() -> None:
    with pytest.raises(RuntimeControlError, match="PING"):
        RetroArchClient(1).request("PING é")


@pytest.mark.parametrize("port", [0, 65536])
def test_invalid_port_rejected(port: int) -> None:
    with pytest.raises(ValueError, match="port"):
        RetroArchClient(port)


@pytest.mark.parametrize("timeout", [0, -1, float("inf"), float("nan")])
def test_unbounded_or_invalid_timeout_rejected(timeout: float) -> None:
    with pytest.raises(ValueError, match="timeout"):
        RetroArchClient(1, command_timeout=timeout)


@pytest.mark.parametrize("mask,frames", [(-1, 1), (65536, 1), (0, 0), (0, 0x80000000)])
def test_invalid_step_rejected_before_network_io(mask: int, frames: int) -> None:
    with pytest.raises(ValueError, match="mask"):
        RetroArchClient(1).step(mask, frames)


def test_step_waits_for_its_status_and_clears_only_after_completion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    commands = _script(
        monkeypatch,
        [
            *_step_acks(),
            "GET_STATUS PLAYING snes,game,frame=400",
            "GET_STATUS PAUSED snes,game,frame=405",
            "CLEAR_INPUT_PORT 0",
        ],
    )
    result = RetroArchClient(1).step(256, 60)
    assert result.frames == 60 and result.mask == 256
    assert result.status == "GET_STATUS PAUSED snes,game,frame=405"
    assert result.elapsed_seconds >= 0
    assert commands == [
        "SET_PAUSE ON",
        "SET_INPUT_PORT 0 256",
        "STEP_FRAME 60",
        "GET_STATUS",
        "GET_STATUS",
        "CLEAR_INPUT_PORT 0",
    ]


@pytest.mark.parametrize(
    "reply", ["SET_PAUSE PAUSED", "GET_STATUS CONTENTLESS", "GET_STATUS PAUSED", ""]
)
def test_stale_pause_ack_cannot_complete_step(monkeypatch: pytest.MonkeyPatch, reply: str) -> None:
    commands = _script(
        monkeypatch, [*_step_acks(), reply, "SET_PAUSE PAUSED", "CLEAR_INPUT_PORT 0"]
    )
    with pytest.raises(RuntimeControlError, match=r"unexpected reply.*cleanup: pause"):
        RetroArchClient(1).step(256, 60)
    assert commands[-2:] == ["SET_PAUSE ON", "CLEAR_INPUT_PORT 0"]
    assert commands.count("STEP_FRAME 60") == 1


@pytest.mark.parametrize("stage", [0, 1, 2, 3])
def test_wrong_ack_stops_sequence_and_attempts_both_cleanup_commands(
    monkeypatch: pytest.MonkeyPatch, stage: int
) -> None:
    replies = [*_step_acks(), "GET_STATUS PAUSED snes,game", "CLEAR_INPUT_PORT 0"]
    failed = stage if stage < 3 else 4
    replies = [*replies[:failed], "WRONG ACK", "SET_PAUSE PLAYING", "CLEAR_INPUT_PORT 1"]
    commands = _script(monkeypatch, replies)
    with pytest.raises(RuntimeControlError, match=r"cleanup:.*SET_PAUSE.*CLEAR_INPUT_PORT"):
        RetroArchClient(1).step(256, 60)
    assert commands[-2:] == ["SET_PAUSE ON", "CLEAR_INPUT_PORT 0"]
    assert commands.count("STEP_FRAME 60") <= 1


def test_step_timeout_does_not_retry_mutation_and_reports_unconfirmed_cleanup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    commands = _script(
        monkeypatch,
        [
            *_step_acks(),
            RuntimeControlError("GET_STATUS timed out"),
            RuntimeControlError("SET_PAUSE timed out"),
            "CLEAR_INPUT_PORT 0",
        ],
    )
    with pytest.raises(RuntimeControlError, match=r"GET_STATUS timed out.*SET_PAUSE timed out"):
        RetroArchClient(1).step(256, 60)
    assert commands[-2:] == ["SET_PAUSE ON", "CLEAR_INPUT_PORT 0"]
    assert commands.count("STEP_FRAME 60") == 1


def test_continued_playing_expires_completion_deadline(monkeypatch: pytest.MonkeyPatch) -> None:
    ticks = iter([0.0, 0.0, 0.5, 2.0])
    monkeypatch.setattr(retroarch.time, "monotonic", lambda: next(ticks))
    def skip_sleep(_seconds: float) -> None:
        pass

    monkeypatch.setattr(retroarch.time, "sleep", skip_sleep)
    commands = _script(
        monkeypatch,
        [*_step_acks(), "GET_STATUS PLAYING snes,game", "SET_PAUSE PAUSED", "CLEAR_INPUT_PORT 0"],
    )
    with pytest.raises(RuntimeControlError, match="completion deadline exceeded"):
        RetroArchClient(1).step(256, 60, timeout=1)
    assert commands.count("GET_STATUS") == 1
    assert commands[-2:] == ["SET_PAUSE ON", "CLEAR_INPUT_PORT 0"]


def test_send_delivers_one_unanswered_command() -> None:
    with _udp_reply(None) as (port, commands):
        RetroArchClient(port).send("SCREENSHOT")
    assert commands == [b"SCREENSHOT\n"]


def test_send_rejects_invalid_or_undeliverable_commands() -> None:
    with pytest.raises(ValueError, match="single nonempty line"):
        RetroArchClient(1).send("SCREENSHOT\nQUIT")
    with pytest.raises(RuntimeControlError, match="SCREENSHOT"):
        RetroArchClient(1).send("SCREENSHOT é")


def test_save_files_requires_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    commands = _script(monkeypatch, ["OK", "NOPE"])
    RetroArchClient(1).save_files()
    with pytest.raises(RuntimeControlError, match="SAVE_FILES"):
        RetroArchClient(1).save_files()
    assert commands == ["SAVE_FILES", "SAVE_FILES"]


def test_read_memory_decodes_exactly_the_requested_bytes(monkeypatch: pytest.MonkeyPatch) -> None:
    commands = _script(monkeypatch, ["READ_CORE_MEMORY 2c53 0a 0b ff"])
    assert RetroArchClient(1).read_memory(0x2C53, 3) == b"\x0a\x0b\xff"
    assert commands == ["READ_CORE_MEMORY 2c53 3"]


@pytest.mark.parametrize(
    "reply,message",
    [
        ("READ_CORE_MEMORY 10 00", "unexpected reply"),
        ("GET_STATUS PAUSED", "unexpected reply"),
        ("READ_CORE_MEMORY 2c53 -1 no memory", "unreadable reply"),
        ("READ_CORE_MEMORY 2c53 0a", "expected 3 bytes"),
    ],
)
def test_read_memory_rejects_error_or_short_replies(
    monkeypatch: pytest.MonkeyPatch, reply: str, message: str
) -> None:
    _script(monkeypatch, [reply])
    with pytest.raises(RuntimeControlError, match=message):
        RetroArchClient(1).read_memory(0x2C53, 3)


@pytest.mark.parametrize("address,size", [(-1, 1), (0x100000000, 1), (0, 0), (0, 4097)])
def test_read_memory_bounds_are_checked_before_io(address: int, size: int) -> None:
    with pytest.raises(ValueError, match="address"):
        RetroArchClient(1).read_memory(address, size)
