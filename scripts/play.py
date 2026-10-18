"""Play helpers for T3 sessions (plans/playthroughs.md), on top of the runtime harness.

    uv run python scripts/play.py fight SESSION [--max-presses 400]
    uv run python scripts/play.py talk SESSION [--presses 10] [--gap 40]

`fight` confirms the default command and target until the battle ends: Attack on the
first enemy, which wins ordinary fights. A fight that needs items or techs is played by
hand with `runtime_cli press`. It ends after a screenshot, when the battle flag has stayed
clear for two seconds or the press budget is spent. `talk` advances dialogue with A.
Every input goes through the harness, so it is logged in the session's actions.jsonl and
replayable.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from saveconv.core.retroarch_session import Session, screenshot, session_lock, step
from saveconv.games.chrono_trigger import runtime_harness as harness
from saveconv.games.chrono_trigger.navigation.live import DS_BATTLE_ACTIVE

# Settled frames after the battle flag clears before the fight counts as over.
_CLEAR_FRAMES = 120
# Frames to wait for a battle to begin before giving up.
_START_FRAMES = 600


def _in_battle(session: Session) -> bool:
    if session.record["platform"] != "ds":
        raise SystemExit("fight needs the DS battle flag; the SNES flag is not confirmed yet")
    return session.client().read_memory(DS_BATTLE_ACTIVE, 1)[0] == 1


def fight(session: Session, max_presses: int) -> dict[str, object]:
    """The battle flag rises only after the opening animation, so wait for it first."""

    presses, clear, waited = 0, 0, 0
    started = False
    while presses < max_presses and clear < _CLEAR_FRAMES and waited < _START_FRAMES:
        if _in_battle(session):
            started, clear = True, 0
            step(session, "a:4")
            step(session, "none:12")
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
        step(session, "a:4")
        step(session, f"none:{gap}")
    return {"presses": presses, "shot": str(screenshot(session))}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    fight_parser = commands.add_parser("fight")
    fight_parser.add_argument("session")
    fight_parser.add_argument("--max-presses", type=int, default=400)
    talk_parser = commands.add_parser("talk")
    talk_parser.add_argument("session")
    talk_parser.add_argument("--presses", type=int, default=10)
    talk_parser.add_argument("--gap", type=int, default=40)
    args = parser.parse_args()
    session = harness.load(Path(args.session))
    with session_lock(session):
        if args.command == "fight":
            result = fight(session, args.max_presses)
        else:
            result = talk(session, args.presses, args.gap)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
