"""Chrono Trigger boot, capture, freeze and reload checks for owned RetroArch sessions.

These helpers turn an isolated session (``saveconv.core.retroarch_session``) into
evidence: boot reaches gameplay and proves the intended slot loaded, captures
hash raw memory regions, freezing requires an actual in-game save, and reloads
start a new process from the frozen bytes. Comparisons reuse the offline reload
checker with no expected differences; any difference is reported for review
rather than accepted automatically.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

from saveconv.core.retroarch import RetroArchClient, RuntimeControlError
from saveconv.core.retroarch_session import (
    SESSION_FILE,
    Session,
    SessionError,
    append_record,
    create_session,
    frame_counter,
    launch,
    load_session,
    port_is_free,
    process_state,
    session_lock,
    sha256_file,
    step,
    stop,
)
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.runtime_validation import (
    Artifact,
    RuntimeCase,
    RuntimeRegion,
    run_case,
)

DS_POINTER_WINDOW = range(0x2000000, 0x2400000)


@dataclass(frozen=True)
class Region:
    """A captured memory range and, when known, its selected-slot save offset."""

    name: str
    offset: int
    size: int
    slot_offset: int | None
    base: Literal["object", "events", "locals"] | None = None


@dataclass(frozen=True)
class Platform:
    name: Literal["snes", "ds"]
    format_id: Literal["snes-raw", "ds-raw"]
    save_subdir: str
    save_suffix: str
    boot: tuple[str, ...]
    regions: tuple[Region, ...]
    identity: tuple[str, ...]
    core_options: str = ""
    # Inputs that answer a load prompt the default boot missed, stepped only when the
    # default boot did not load the slot.
    load_confirm: tuple[str, ...] = ()

    def slots(self, raw: bytes) -> tuple[tuple[bytes, bool], ...]:
        """Return each slot's bytes and whether its checksum is valid."""
        parsed = (
            snes.SnesSaveAdapter().parse(raw)
            if self.name == "snes"
            else ds.DsSaveAdapter().parse(raw)
        )
        status = parsed.checksum_status
        return tuple(
            (slot.data, status.expected[index] == status.actual[index])
            for index, slot in enumerate(parsed.slots)
        )

    def save_count(self, slot: bytes) -> int:
        if self.name == "snes":
            return slot[snes.SAVE_COUNT_OFFSET]
        return int.from_bytes(slot[ds.SAVE_COUNT_OFFSET : ds.SAVE_COUNT_OFFSET + 4], "little")

    def next_save_count(self, count: int) -> int:
        # The SNES byte wraps; the DS count stops at ds.SAVE_COUNT_MAX.
        return (count + 1) & 0xFF if self.name == "snes" else min(count + 1, ds.SAVE_COUNT_MAX)


# Region maps and boot inputs come from the September 29 character-boost reload
# manifest and its qualified title/load sequences. Boot selects the title
# screen's default load cursor; the identity check proves which slot loaded.
SNES = Platform(
    name="snes",
    format_id="snes-raw",
    save_subdir="Snes9x",
    save_suffix=".srm",
    boot=("none:300", "start:2", "none:120", "a:2", "none:180"),
    regions=(
        Region("location", 0x100, 16, 0x5F3),
        Region("inventory", 0x2400, 512, 0x000),
        Region("characters", 0x2600, 560, 0x200),
        Region("roster", 0x2980, 9, 0x580),
        Region("joined", 0x29AF, 1, 0x5AF),
        Region("events", 0x10000, 512, 0x603),
        Region("gold", 0x2C53, 3, 0x5E0),
        Region("names", 0x2C23, 48, 0x5B0),
        Region("techs", 0x2830, 44, 0x430),
        Region("save_count", 0x299C, 1, 0x59C),
        Region("locals", 0x10200, 512, None),
    ),
    identity=("names", "gold", "inventory", "save_count"),
)

DS = Platform(
    name="ds",
    format_id="ds-raw",
    save_subdir="melonDS DS",
    save_suffix=".sav",
    boot=(
        "none:780",
        "a:30",
        "none:360",
        "a:10",
        "none:120",
        "a:10",
        "none:120",
        "a:5",
        "none:90",
        "left:5",
        "none:5",
        "a:5",
        "none:420",
    ),
    # Some late DS files, native and converted (M18 saves from AB on), open "Load this
    # file?" after the default boot's Yes input, so the prompt waits on No.
    load_confirm=("left:6", "none:12", "a:6", "none:240"),
    regions=(
        Region("events", 0, 512, 0x228, "events"),
        Region("locals", 0, 512, 0x028, "locals"),
        Region("location_primary", 0x18, 5, 0x428, "object"),
        Region("location_secondary", 0x2A, 5, 0x42E, "object"),
        Region("location_tertiary", 0x30, 5, 0x434, "object"),
        Region("roster_joined", 0x731F0, 10, 0xD38),
        Region("inventory", 0x72BB4, 0x56C, 0x6FC),
        Region("keys", 0x7306C, 0xB4, None),
        Region("gold", 0x731FC, 4, 0xD44),
        Region("characters", 0x72914, 0x2A0, 0x45C),
        Region("names", 0x73150, 0x70, 0xC98),
        Region("techs", 0x73120, 44, 0xC68),
    ),
    identity=("names", "gold", "inventory"),
    # melonDS DS 1.2.0's JIT hangs scripted scenes that its interpreter plays: the same
    # save and inputs freeze at the Epoch's "Get off" with JIT and disembark without it
    # (M12 #14, docs/implementation/runtime-harness.md).
    core_options='melonds_jit_enable = "disabled"\n',
)

PLATFORMS: dict[str, Platform] = {"snes": SNES, "ds": DS}


def platform_of(session: Session) -> Platform:
    return PLATFORMS[session.platform]


def _pointer(client: RetroArchClient, address: int, span: int) -> int:
    """Validate the full pointed-to span before issuing any dependent RAM read."""
    value = int.from_bytes(client.read_memory(address, 4), "little")
    if value not in DS_POINTER_WINDOW or value + span > DS_POINTER_WINDOW.stop:
        raise RuntimeControlError(
            f"pointer at {address:#x} spans outside main RAM: {value:#x} + {span:#x}"
        )
    return value - DS_POINTER_WINDOW.start


def _bases(platform: Platform, client: RetroArchClient) -> dict[str, int]:
    if platform.name == "snes":
        return {}
    spans = {
        base: max(region.offset + region.size for region in platform.regions if region.base == base)
        for base in ("object", "events", "locals")
    }
    game = _pointer(client, 0x708D4, spans["object"])
    return {
        "object": game,
        "events": _pointer(client, game, spans["events"]),
        "locals": _pointer(client, game + 4, spans["locals"]),
    }


def where(session: Session) -> dict[str, object]:
    """Read the map ID, saved location tuple, field and world positions without input.

    Field coordinates follow the active leader, are in tiles and are only
    meaningful on field maps. World coordinates are in world tiles and only
    meaningful on a world map: SNES
    reads its live tuple; DS reads the live pixel position at 01DE283/01DE285,
    the mirror of the SNES world-exit matcher's $0283/$0285 (DS refreshes its
    saved tuple only on map changes and saves). It tracked walks on world 0x1F1
    (nav-toolkit ds-world600 save, 35,35 to 38,38) and 0x1F0 (household save,
    equal to 01DED84/88 at 424/232 and 424/224; see
    docs/implementation/household-native-pairing-validation.md), where the member
    record at 01DEE04 read before was 0. The value fills in some frames after
    arrival and is exact only on the 8 px grid; a raw 0/0 is reported as None.
    """
    client = session.client()
    if session.platform == "snes":
        location = client.read_memory(0x100, 6)
        actor = client.read_memory(0x197, 1)[0]
        x, y = (client.read_memory(base + actor, 2) for base in (0x1800, 0x1880))
        world = [float(location[2]), float(location[3])]
    else:
        game = _pointer(client, 0x708D4, 0x1D)
        location = client.read_memory(game + 0x18, 5)
        actor = client.read_memory(0x7213A, 1)[0] // 2
        x, y = (client.read_memory(0x745DC + 0x58 * actor + offset, 2) for offset in (0x26, 0x28))
        raw = [int.from_bytes(client.read_memory(a, 2), "little") for a in (0x1DE283, 0x1DE285)]
        world = None if raw == [0, 0] else [value / 8 for value in raw]
    return {
        "map": hex(int.from_bytes(location[:2], "little")),
        "tuple": list(location[2:]),
        "field_xy": [int.from_bytes(x, "little") / 256, int.from_bytes(y, "little") / 256],
        "world_xy": world,
    }


def capture(session: Session, label: str) -> dict[str, object]:
    """Pause and write every platform region to ``captures/LABEL`` with hashes."""
    platform = platform_of(session)
    directory = session.root / "captures" / label
    if directory.exists():
        raise SessionError(f"capture label already used: {label}")
    client = session.client()
    client.pause()
    status = client.status()
    bases = _bases(platform, client)
    directory.mkdir(parents=True)
    regions: dict[str, object] = {}
    for region in platform.regions:
        address = region.offset + (bases[region.base] if region.base else 0)
        data = client.read_memory(address, region.size)
        path = directory / f"{region.name}.bin"
        path.write_bytes(data)
        regions[region.name] = {
            "address": address,
            "size": region.size,
            "slot_offset": region.slot_offset,
            "path": str(path),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
    record: dict[str, object] = {
        "label": label,
        "epoch": time.time(),
        "status": status,
        "frame": frame_counter(status),
        "bases": {name: hex(value) for name, value in bases.items()},
        "regions": regions,
    }
    (directory / "capture.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    append_record(session.actions, {"epoch": time.time(), "event": "capture", "label": label})
    return record


def compare(session: Session, label: str, save: Path, slot: int) -> dict[str, object]:
    """Compare a capture with one save slot; every difference is reported, none excused."""
    platform = platform_of(session)
    record = cast(
        dict[str, object],
        json.loads(
            (session.root / "captures" / label / "capture.json").read_text(encoding="utf-8")
        ),
    )
    regions: list[RuntimeRegion] = []
    for name, raw in cast(dict[str, dict[str, object]], record["regions"]).items():
        slot_offset = raw["slot_offset"]
        if slot_offset is None:
            continue
        regions.append(
            RuntimeRegion(
                name,
                cast(int, slot_offset),
                cast(int, raw["address"]),
                Artifact(Path(cast(str, raw["path"])), cast(str, raw["sha256"])),
                cast(int, raw["size"]),
                (),
            )
        )
    save_sha256 = sha256_file(save)
    case = RuntimeCase(
        f"{session.root.name}-{label}",
        platform.format_id,
        Artifact(save, save_sha256),
        slot,
        tuple(regions),
        {"session": str(session.root), "capture": label},
    )
    report = run_case(case)
    output = session.root / "comparisons" / f"{label}-vs-{save_sha256[:12]}-slot{slot}.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def _region_status(report: dict[str, object]) -> dict[str, str]:
    return {
        cast(str, region["name"]): cast(str, region.get("status", "error"))
        for region in cast(list[dict[str, object]], report.get("regions", []))
    }


def boot(
    session: Session, slot: int = 1, tokens: tuple[str, ...] | None = None
) -> dict[str, object]:
    """Load the save through the title menu, then prove the expected slot is live.

    ``tokens`` replaces the platform's default title/load inputs, for example to
    reproduce a recorded route's exact frame timing.
    """
    platform = platform_of(session)
    for token in platform.boot if tokens is None else tokens:
        step(session, token)
    label, report, mismatched = _boot_check(session, slot)
    if mismatched and tokens is None and platform.load_confirm:
        for token in platform.load_confirm:
            step(session, token)
        label, report, mismatched = _boot_check(session, slot)
    if mismatched:
        raise SessionError(f"loaded game does not match slot {slot}: {', '.join(mismatched)}")
    return {"capture": label, "regions": _region_status(report), "passed": report["passed"]}


def _boot_check(session: Session, slot: int) -> tuple[str, dict[str, object], list[str]]:
    label = f"boot-{len(list((session.root / 'captures').glob('boot-*')))}"
    capture(session, label)
    report = compare(session, label, session.root / "input.save", slot)
    statuses = _region_status(report)
    identity = platform_of(session).identity
    return label, report, [name for name in identity if statuses.get(name) != "exact"]


def _baseline(session: Session) -> tuple[Path, str]:
    records = [
        cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))
        for path in (session.root / "frozen").glob("*.json")
    ]
    if not records:
        return session.root / "input.save", "input"
    latest = max(records, key=lambda record: cast(float, record["epoch"]))
    return Path(cast(str, latest["path"])), cast(str, latest["label"])


def _stable_save(session: Session) -> bytes:
    first = session.save_file.read_bytes()
    time.sleep(0.5)
    second = session.save_file.read_bytes()
    if first != second:
        raise SessionError("save file is still changing after SAVE_FILES")
    return second


def freeze(session: Session, label: str, slot: int) -> dict[str, object]:
    """Flush and keep a save only if the game wrote exactly the selected slot anew."""
    platform = platform_of(session)
    output = session.root / "frozen" / f"{label}{platform.save_suffix}"
    if output.exists():
        raise SessionError(f"frozen label already used: {label}")
    client = session.client()
    client.pause()
    client.clear_input()
    client.save_files()
    raw = _stable_save(session)
    baseline_path, baseline_label = _baseline(session)
    before = platform.slots(baseline_path.read_bytes())
    after = platform.slots(raw)
    index = slot - 1
    data, valid = after[index]
    if not valid:
        raise SessionError(f"slot {slot} checksum is invalid")
    baseline_count = platform.save_count(before[index][0])
    expected_count = platform.next_save_count(baseline_count)
    # At the DS cap the count cannot advance; the rewritten slot (timer, state) proves the save.
    capped_unchanged = expected_count == baseline_count and data == before[index][0]
    if platform.save_count(data) != expected_count or capped_unchanged:
        raise SessionError(
            f"slot {slot} save count is {platform.save_count(data)}, expected {expected_count};"
            " the game has not saved this slot since the baseline"
        )
    changed_others = [
        number
        for number, (old, new) in enumerate(zip(before, after, strict=True), start=1)
        if number != slot and old[0] != new[0]
    ]
    if changed_others:
        raise SessionError(f"other slots changed: {changed_others}")
    output.parent.mkdir(exist_ok=True)
    output.write_bytes(raw)
    inputs = output.with_name(f"{label}-inputs.jsonl")
    shutil.copyfile(session.actions, inputs)
    record: dict[str, object] = {
        "label": label,
        "epoch": time.time(),
        "path": str(output),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "slot": slot,
        "save_count": platform.save_count(data),
        "baseline": baseline_label,
        "baseline_sha256": sha256_file(baseline_path),
        "status": client.status(),
        "inputs": str(inputs),
    }
    output.with_suffix(".json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    append_record(session.actions, {"epoch": time.time(), "event": "freeze", "label": label})
    return record


def new_session(
    root: Path,
    *,
    platform: str,
    port: int,
    executable: Path,
    core: Path,
    rom: Path,
    save: Path,
    parent: dict[str, object] | None = None,
    nav_rom: Path | None = None,
) -> Session:
    """Create a Chrono Trigger session and keep an immutable copy of its input save.

    ``nav_rom`` records the SNES (USA) ROM that navigation decodes; DS sessions need it.
    """
    session = create_session(
        root,
        platform=platform,
        port=port,
        executable=executable,
        core=core,
        rom=rom,
        save=save,
        save_subdir=PLATFORMS[platform].save_subdir,
        parent=parent,
        core_options=PLATFORMS[platform].core_options,
    )
    shutil.copyfile(save, session.root / "input.save")
    if nav_rom is not None:
        session.record["nav_rom"] = str(nav_rom.resolve())
        (session.root / SESSION_FILE).write_text(
            json.dumps(session.record, indent=2) + "\n", encoding="utf-8"
        )
    return session


def reload(
    parent: Session,
    label: str,
    root: Path,
    slot: int,
    boot_tokens: tuple[str, ...] | None = None,
) -> dict[str, object]:
    """Stop the parent, then load its frozen save in a new session and process."""
    platform = platform_of(parent)
    frozen = parent.root / "frozen" / f"{label}{platform.save_suffix}"
    record = cast(
        dict[str, object], json.loads(frozen.with_suffix(".json").read_text(encoding="utf-8"))
    )
    if sha256_file(frozen) != record["sha256"]:
        raise SessionError(f"frozen save {label} no longer matches its recorded hash")
    if process_state(parent)["record"] is not None:
        stop(parent)
    # Refuse before creating the child, so a busy port leaves no half-made session.
    if not port_is_free(parent.port):
        raise SessionError(f"port {parent.port} is in use by another process; no session created")
    nav_rom = parent.record.get("nav_rom")
    child = new_session(
        root,
        platform=platform.name,
        port=parent.port,
        executable=Path(cast(str, parent.record["executable"])),
        core=Path(cast(str, parent.record["core"])),
        rom=Path(cast(str, parent.record["rom"])),
        save=frozen,
        parent={"session": str(parent.root), "frozen": label, "sha256": record["sha256"]},
        nav_rom=Path(nav_rom) if isinstance(nav_rom, str) else None,
    )
    with session_lock(child):
        launch(child)
        result = boot(child, slot, boot_tokens)
    return {"session": str(child.root), **result}


def load(root: Path) -> Session:
    session = load_session(root)
    if session.platform not in PLATFORMS:
        raise SessionError(f"unsupported platform: {session.platform}")
    return session
