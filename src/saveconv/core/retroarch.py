"""Bounded controller input for an explicitly selected local RetroArch agent.

This controls a runtime, unlike the offline reload checker. The caller owns the
process and port, ensures fast forward is OFF, and records gameplay provenance.
The UDP protocol has no request IDs: use one client at a time per runtime.
"""

from __future__ import annotations

import math
import re
import socket
import time
from dataclasses import dataclass


class RuntimeControlError(RuntimeError):
    """A command was not acknowledged or a step did not finish as requested."""


@dataclass(frozen=True)
class StepResult:
    frames: int
    mask: int
    status: str
    elapsed_seconds: float


def _validate_timeout(timeout: float) -> None:
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be finite and positive")


@dataclass(frozen=True)
class RetroArchClient:
    port: int
    command_timeout: float = 2.0

    def __post_init__(self) -> None:
        if not 1 <= self.port <= 65535:
            raise ValueError("port must be between 1 and 65535")
        _validate_timeout(self.command_timeout)

    def request(self, command: str, *, timeout: float | None = None) -> str:
        """Send once, without retrying a possibly executed mutation.

        A separate connected socket isolates each exchange from queued replies
        on an earlier socket and filters datagrams from other endpoints. Callers
        must still validate the reply; receipt alone is not acknowledgement.
        """
        duration = self.command_timeout if timeout is None else timeout
        _validate_timeout(duration)
        if not command or any(char in command for char in "\r\n\0"):
            raise ValueError("command must be a single nonempty line")
        try:
            payload = (command + "\n").encode("ascii")
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as connection:
                connection.settimeout(duration)
                connection.connect(("127.0.0.1", self.port))
                connection.send(payload)
                return connection.recv(65535).decode("ascii").strip()
        except (OSError, UnicodeError) as error:
            raise RuntimeControlError(f"{command}: {error}") from error

    def _expect(self, command: str, reply: str) -> None:
        actual = self.request(command)
        if actual != reply:
            raise RuntimeControlError(f"{command}: expected {reply!r}, received {actual!r}")

    def status(self, *, timeout: float | None = None) -> str:
        reply = self.request("GET_STATUS", timeout=timeout)
        if re.fullmatch(r"GET_STATUS (PAUSED|PLAYING) .+", reply) is None:
            raise RuntimeControlError(f"GET_STATUS: unexpected reply {reply!r}")
        return reply

    def pause(self) -> None:
        self._expect("SET_PAUSE ON", "SET_PAUSE PAUSED")

    def clear_input(self) -> None:
        self._expect("CLEAR_INPUT_PORT 0", "CLEAR_INPUT_PORT 0")

    def _recover(self) -> tuple[str, ...]:
        failures: list[str] = []
        for action in (self.pause, self.clear_input):
            try:
                action()
            except RuntimeControlError as error:
                failures.append(str(error))
        return tuple(failures)

    def _wait_paused(self, deadline: float) -> str:
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RuntimeControlError("STEP_FRAME: completion deadline exceeded")
            reply = self.status(timeout=min(self.command_timeout, remaining))
            if reply.startswith("GET_STATUS PAUSED "):
                return reply
            time.sleep(min(0.05, remaining))

    def step(self, mask: int, frames: int, *, timeout: float = 30.0) -> StepResult:
        """Hold port-zero input until a fresh status reports PAUSED, then clear.

        Fast forward must already be OFF; the installed protocol cannot query it.
        A failed step attempts pause and clear separately, reports failed cleanup,
        and never retries STEP_FRAME. Cleanup adds at most two command timeouts.
        """
        if not 0 <= mask <= 0xFFFF or not 1 <= frames <= 0x7FFFFFFF:
            raise ValueError("mask must fit uint16 and frames must be 1..2147483647")
        _validate_timeout(timeout)
        started = time.monotonic()
        try:
            self.pause()
            self._expect(
                f"SET_INPUT_PORT 0 {mask}", f"SET_INPUT_PORT 0 mask={mask} lx=0 ly=0 rx=0 ry=0"
            )
            self._expect(f"STEP_FRAME {frames}", f"STEP_FRAME {frames}")
            reply = self._wait_paused(time.monotonic() + timeout)
            self.clear_input()
        except RuntimeControlError as error:
            failures = self._recover()
            cleanup = "; ".join(failures) if failures else "pause and input clear acknowledged"
            raise RuntimeControlError(f"Step failed: {error}; cleanup: {cleanup}") from error
        return StepResult(frames, mask, reply, time.monotonic() - started)
