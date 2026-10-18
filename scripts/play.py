"""Play helpers for T3 sessions (plans/playthroughs.md), on top of the runtime harness.

    uv run python scripts/play.py fight SESSION [--max-presses 400]
    uv run python scripts/play.py talk SESSION [--presses 10] [--gap 40]
    uv run python scripts/play.py save SESSION LABEL [--slot 1]

`fight` confirms the default command and target: Attack on the first enemy, which wins
ordinary fights. It watches the battle flag and stops after a screenshot once the flag has
stayed clear for two seconds. A fight that needs
items or techs is played by hand with `runtime_cli press`. `talk` advances dialogue with A.
`save` opens the menu where the party stands (on the world map or a save point), saves to
the slot and freezes the save. Every input goes through the harness, so it is logged in
the session's actions.jsonl and replayable.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from saveconv.core.retroarch_session import Session, screenshot, session_lock, step
from saveconv.games.chrono_trigger import runtime_harness as harness
from saveconv.games.chrono_trigger.navigation.live import DS_BATTLE_ACTIVE

# SNES 7E:0117 is 1 during battle and 0 on the field and in the menu (three battles and the
# field and menu observed on October 17, 2026; not traced in code).
SNES_BATTLE_ACTIVE = 0x0117

# Settled frames after the battle flag clears before the fight counts as over.
_CLEAR_FRAMES = 120
# Frames to wait for a battle to begin before giving up.
_START_FRAMES = 600
# Menu inputs that save to slot 1 from field control, recorded by accepted harness
# sessions (scripts/campaign_smoke.py). The DS file list keeps its cursor on slot 1.
_SAVE_TOKENS = {
    "ds": "x:8 none:120 down:6 right:6 none:12 right:6 a:6 none:120 a:6 none:120 left:6 "
    "none:6 a:6 none:240",
    "snes": "x:2 none:60 left:2 none:20 a:2 none:60 a:2 none:30 a:2 none:180 b:2 none:30 "
    "b:2 none:90",
}


def _ds(session: Session) -> bool:
    return session.record["platform"] == "ds"


def _in_battle(session: Session) -> bool:
    address = DS_BATTLE_ACTIVE if _ds(session) else SNES_BATTLE_ACTIVE
    return session.client().read_memory(address, 1)[0] == 1


def _press_attack(session: Session) -> None:
    step(session, "a:4" if _ds(session) else "a:2")
    step(session, "none:12")


def fight(session: Session, max_presses: int) -> dict[str, object]:
    """The battle flag rises only after the opening animation, so wait for it first."""

    presses, clear, waited = 0, 0, 0
    started = False
    while presses < max_presses and clear < _CLEAR_FRAMES and waited < _START_FRAMES:
        if _in_battle(session):
            started, clear = True, 0
            _press_attack(session)
            presses += 1
        else:
            step(session, "none:20")
            if started:
                clear += 20
            else:
                waited += 20
    result = "over" if clear >= _CLEAR_FRAMES else "budget" if started else "no-battle"
    return {"result": result, "presses": presses, "shot": str(screenshot(session))}


def talk(session: Session, presses: int, gap: int) -> dict[str, object]:
    for _ in range(presses):
        step(session, "a:4" if _ds(session) else "a:2")
        step(session, f"none:{gap}")
    return {"presses": presses, "shot": str(screenshot(session))}


def save(session: Session, label: str, slot: int) -> dict[str, object]:
    """Slot 1 only: the recorded menu inputs confirm the first file."""

    if slot != 1:
        raise SystemExit("save presses the slot-1 menu inputs; save other slots by hand")
    for token in _SAVE_TOKENS["ds" if _ds(session) else "snes"].split():
        step(session, token)
    if _ds(session):
        # The DS stays on its file list after saving; close it and the menu so a later A
        # press does not offer to overwrite the slot.
        for token in ("b:6", "none:30", "b:6", "none:30", "b:6", "none:60"):
            step(session, token)
    return {"shot": str(screenshot(session)), "freeze": harness.freeze(session, label, slot)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Play helpers for T3 sessions.")
    commands = parser.add_subparsers(dest="command", required=True)
    fight_parser = commands.add_parser("fight")
    fight_parser.add_argument("session")
    fight_parser.add_argument("--max-presses", type=int, default=400)
    talk_parser = commands.add_parser("talk")
    talk_parser.add_argument("session")
    talk_parser.add_argument("--presses", type=int, default=10)
    talk_parser.add_argument("--gap", type=int, default=40)
    save_parser = commands.add_parser("save")
    save_parser.add_argument("session")
    save_parser.add_argument("label")
    save_parser.add_argument("--slot", type=int, default=1)
    args = parser.parse_args()
    session = harness.load(Path(args.session))
    with session_lock(session):
        if args.command == "fight":
            result = fight(session, args.max_presses)
        elif args.command == "talk":
            result = talk(session, args.presses, args.gap)
        else:
            result = save(session, args.label, args.slot)
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
