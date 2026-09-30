"""Operate an owned Chrono Trigger RetroArch session from a shell.

Run ``python -m saveconv.games.chrono_trigger.runtime_cli COMMAND SESSION ...``.
Every command except ``new`` holds the session lock for its duration, prints a
JSON result and exits nonzero on any failed check. Screenshots are PNG files an
agent can inspect directly; no window or computer-use access is required. See
docs/implementation/runtime-harness.md for the workflow and its evidence limits.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import cast

from saveconv.core.retroarch import RuntimeControlError
from saveconv.core.retroarch_session import (
    Session,
    SessionError,
    launch,
    process_state,
    reap,
    recorded_steps,
    replay,
    screenshot,
    session_lock,
    step,
    stop,
)
from saveconv.games.chrono_trigger import runtime_harness as harness
from saveconv.games.chrono_trigger.navigation.live import Driver, show
from saveconv.games.chrono_trigger.navigation.rom import NavigationError, load_rom, slope_tables
from saveconv.games.chrono_trigger.navigation.route import Router
from saveconv.games.chrono_trigger.navigation.walk import navigate


def _nav_rom(session: Session, override: str | None) -> bytes:
    """The SNES (USA) ROM: --rom, else session.json ``nav_rom``, else an SNES session's ROM."""
    recorded = session.record.get("nav_rom")
    if override is not None:
        return load_rom(Path(override))
    if isinstance(recorded, str):
        return load_rom(Path(recorded))
    if session.platform == "snes":
        return load_rom(Path(cast(str, session.record["rom"])))
    raise NavigationError("DS sessions need --rom with the SNES (USA) ROM, or new --nav-rom")


def _nav(session: Session, args: argparse.Namespace) -> object:
    driver = Driver(session, slope_tables(_nav_rom(session, args.rom)))
    return navigate(
        driver,
        (args.tx, args.ty),
        adjacent=args.adjacent,
        size=(args.rect[0], args.rect[1]) if args.rect else (1, 1),
        dry_run=args.dry_run,
        max_replans=args.max_replans,
    )


def _route(session: Session, args: argparse.Namespace) -> object:
    rom = _nav_rom(session, args.rom)
    router = Router(Driver(session, slope_tables(rom)), rom)
    tile = (args.tile[0], args.tile[1]) if args.tile else None
    return router.route(int(args.map, 16), tile=tile, max_hops=args.max_hops, dry_run=args.dry_run)


def _grid(session: Session, args: argparse.Namespace) -> object:
    window = cast(tuple[int, int, int, int], tuple(args.window)) if args.window else None
    return show(Driver(session, slope_tables(_nav_rom(session, args.rom))), window)


def _press(session: Session, args: argparse.Namespace) -> object:
    results: list[object] = []
    for token in cast(list[str], args.tokens):
        results.append(str(screenshot(session)) if token == "shot" else step(session, token))
    return results


def _read(session: Session, args: argparse.Namespace) -> object:
    data = session.client().read_memory(int(args.address, 16), int(args.size))
    return {"address": args.address, "hex": data.hex()}


def _status(session: Session, _args: argparse.Namespace) -> object:
    state = process_state(session)
    if state["running"]:
        state["emulator"] = session.client().status()
    return state


def _replay(session: Session, args: argparse.Namespace) -> object:
    tokens = recorded_steps(Path(args.log))[args.first :]
    if args.count is not None:
        tokens = tokens[: args.count]
    shot_range = tuple(int(v) for v in args.shot_range.split(":")) if args.shot_range else None
    result = replay(session, tokens, shot_range=cast(tuple[int, int] | None, shot_range))
    return {"log": args.log, "first": args.first, **result}


def _reload(session: Session, args: argparse.Namespace) -> object:
    return harness.reload(
        session, args.label, Path(args.new_session), args.slot, _boot_tokens(args)
    )


def _boot_tokens(args: argparse.Namespace) -> tuple[str, ...] | None:
    return tuple(args.boot_tokens.split()) if args.boot_tokens else None


COMMANDS: dict[str, Callable[[Session, argparse.Namespace], object]] = {
    "launch": lambda session, _args: launch(session),
    "boot": lambda session, args: harness.boot(session, args.slot, _boot_tokens(args)),
    "press": _press,
    "shot": lambda session, _args: str(screenshot(session)),
    "read": _read,
    "where": lambda session, _args: harness.where(session),
    "replay": _replay,
    "capture": lambda session, args: harness.capture(session, args.label),
    "freeze": lambda session, args: harness.freeze(session, args.label, args.slot),
    "compare": lambda session, args: harness.compare(
        session, args.label, Path(args.save), args.slot
    ),
    "stop": lambda session, _args: stop(session),
    "reap": lambda session, args: reap(session, args.reason),
    "status": _status,
    "reload": _reload,
    "nav": _nav,
    "route": _route,
    "grid": _grid,
}


def _add_navigation(add_parser: Callable[..., argparse.ArgumentParser]) -> None:
    rom_help = "SNES (USA) ROM; default: session.json nav_rom, else an SNES session's ROM"
    nav = add_parser("nav", help="walk to a tile of the current map on live collision")
    nav.add_argument("session")
    nav.add_argument("tx", type=int)
    nav.add_argument("ty", type=int)
    nav.add_argument("--adjacent", action="store_true", help="stand next to the tile, face it")
    nav.add_argument("--rect", type=int, nargs=2, metavar=("W", "H"), help="goal rectangle")
    nav.add_argument("--dry-run", action="store_true", help="print the plan; press nothing")
    nav.add_argument("--max-replans", type=int, default=8)
    route = add_parser("route", help="chain exits to a map (hex id), then walk")
    route.add_argument("session")
    route.add_argument("map")
    route.add_argument("--tile", type=int, nargs=2, metavar=("X", "Y"))
    route.add_argument("--max-hops", type=int, default=12)
    route.add_argument("--dry-run", action="store_true", help="plan the first hop only")
    grid = add_parser("grid", help="print the live collision map as ASCII")
    grid.add_argument("session")
    grid.add_argument("--window", type=int, nargs=4, metavar=("X0", "Y0", "X1", "Y1"))
    for parser in (nav, route, grid):
        parser.add_argument("--rom", help=rom_help)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Operate an owned Chrono Trigger session.")
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("new", help="create an isolated session from a ROM and save")
    new.add_argument("session")
    new.add_argument("--platform", choices=sorted(harness.PLATFORMS), required=True)
    new.add_argument("--port", type=int, required=True)
    new.add_argument("--retroarch", required=True, help="qualified RetroArch executable")
    new.add_argument("--core", required=True)
    new.add_argument("--rom", required=True)
    new.add_argument("--save", required=True, help="raw save installed as the core's save file")
    new.add_argument("--nav-rom", help="SNES (USA) ROM recorded as nav_rom for nav/route/grid")
    for name, help_text in [
        ("launch", "start the owned process paused at frame 0"),
        ("shot", "write a screenshot PNG and print its path"),
        ("stop", "stop the owned process and verify cleanup"),
        ("status", "report process ownership, port and emulator status"),
        ("where", "read the map ID, location tuple and field position"),
    ]:
        commands.add_parser(name, help=help_text).add_argument("session")
    boot = commands.add_parser("boot", help="load the save and verify the slot identity")
    boot.add_argument("session")
    boot.add_argument("--slot", type=int, default=1)
    boot.add_argument("--boot-tokens", help="space-separated title/load inputs to use instead")
    press = commands.add_parser("press", help="step BUTTONS:FRAMES tokens; 'shot' screenshots")
    press.add_argument("session")
    press.add_argument("tokens", nargs="+")
    read = commands.add_parser("read", help="read core memory (hex address)")
    read.add_argument("session")
    read.add_argument("address")
    read.add_argument("size")
    for name, help_text in [
        ("capture", "write hashed memory regions under captures/LABEL"),
        ("freeze", "flush and keep the save if the game wrote the slot"),
    ]:
        command = commands.add_parser(name, help=help_text)
        command.add_argument("session")
        command.add_argument("label")
        if name == "freeze":
            command.add_argument("--slot", type=int, required=True)
    compare = commands.add_parser("compare", help="compare a capture with a save slot")
    compare.add_argument("session")
    compare.add_argument("label")
    compare.add_argument("save")
    compare.add_argument("--slot", type=int, required=True)
    reap_parser = commands.add_parser("reap", help="retire the record of an exited process")
    reap_parser.add_argument("session")
    reap_parser.add_argument("--reason", required=True)
    replay_parser = commands.add_parser("replay", help="step the recorded steps of an action log")
    replay_parser.add_argument("session")
    replay_parser.add_argument("log")
    replay_parser.add_argument("--first", type=int, default=0, help="index of the first step")
    replay_parser.add_argument("--count", type=int, default=None)
    replay_parser.add_argument("--shot-range", help="A:B screenshot after replayed steps A..B-1")
    reload = commands.add_parser("reload", help="load a frozen save in a new session")
    reload.add_argument("session")
    reload.add_argument("label")
    reload.add_argument("new_session")
    reload.add_argument("--slot", type=int, default=1)
    reload.add_argument("--boot-tokens", help="space-separated title/load inputs to use instead")
    _add_navigation(commands.add_parser)
    return parser


def _new(args: argparse.Namespace) -> object:
    session = harness.new_session(
        Path(args.session),
        platform=args.platform,
        port=args.port,
        executable=Path(args.retroarch),
        core=Path(args.core),
        rom=Path(args.rom),
        save=Path(args.save),
        nav_rom=Path(args.nav_rom) if args.nav_rom else None,
    )
    return session.record


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "new":
            result = _new(args)
        else:
            session = harness.load(Path(args.session))
            with session_lock(session):
                result = COMMANDS[args.command](session, args)
    except (
        SessionError,
        RuntimeControlError,
        NavigationError,
        OSError,
        ValueError,
        KeyError,
    ) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    # The ASCII grid is printed as text; every other result is JSON.
    print(result if args.command == "grid" else json.dumps(result, indent=2, default=str))
    # A comparison that ran but found differences is not a tool failure; flag it apart.
    if isinstance(result, dict) and cast(dict[str, object], result).get("passed") is False:
        return 2
    return 0


if __name__ == "__main__":  # pragma: no cover - module entry point
    raise SystemExit(main())
