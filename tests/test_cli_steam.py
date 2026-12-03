"""Steam CLI behavior with public generated saves and an injected test cipher."""

import json
import os
from dataclasses import dataclass, replace
from pathlib import Path

import jsonschema
import pytest

from games.chrono_trigger.directions.test_ds_to_steam_experimental import source, template
from games.chrono_trigger.directions.test_steam_played_return import ds_original
from saveconv.cli import main
from saveconv.cli_player import require_fresh
from saveconv.cli_steam_io import folder_snapshot, validate_paths, write_fresh
from saveconv.core.errors import SaveconvError
from saveconv.core.plans.conversion_plan import PlanMeta
from saveconv.core.sidecars.document import (
    build_sidecar_document,
    parse_sidecar_document,
)
from saveconv.games.chrono_trigger.adapters import ds
from saveconv.games.chrono_trigger.adapters.ds_dsv import DsDsvAdapter
from saveconv.games.chrono_trigger.adapters.steam_container import SteamCipher, SteamContainer
from saveconv.games.chrono_trigger.directions.ds_to_steam import convert_ds_to_steam
from saveconv.games.chrono_trigger.directions.steam import execute
from saveconv.games.chrono_trigger.steam_common import slot_filename
from saveconv.games.chrono_trigger.steam_sidecar import capture_exact_return
from symlink_helpers import junction_or_skip, symlink_or_skip


def sidecar_path_for(path: Path) -> Path:
    return Path(f"{path}.restoration.json")


@dataclass(frozen=True)
class Inputs:
    root: Path
    ds: Path
    steam: Path
    exe: Path
    cipher: SteamCipher

    def command(self, *, reverse: bool = False, folder: bool = True, slot: int = 1) -> list[str]:
        steam_path = self.steam if folder else self.steam / slot_filename(slot - 1)
        return [
            str(steam_path if reverse else self.ds),
            str(self.ds if reverse else steam_path),
            "--source-slot", str(slot if reverse else 1),
            "--destination-slot", str(1 if reverse else slot),
            "--steam-exe", str(self.exe),
        ]

    def logical(self, name: str = "save_00.bin") -> bytes:
        return self.cipher.decrypt((self.steam / name).read_bytes()).payload

    def encrypt(self, payload: bytes) -> bytes:
        return self.cipher.encrypt(
            SteamContainer(payload, bytes(-(len(payload) + 4) % 8), b"testhead")
        )


@pytest.fixture
def inputs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Inputs:
    cipher = SteamCipher(list(range(1042)), b"testmask")

    def load_cipher(path: Path) -> SteamCipher:
        return cipher

    monkeypatch.setattr(SteamCipher, "from_executable", staticmethod(load_cipher))
    folder = tmp_path / "steam"
    folder.mkdir()
    ds_path = tmp_path / "source.sav"
    ds_path.write_bytes(ds_original())
    result = Inputs(tmp_path, ds_path, folder, tmp_path / "owner.exe", cipher)
    result.exe.write_bytes(b"test seam, not an executable")
    _, payload = convert_ds_to_steam(source(), template())
    for index in range(20):
        (folder / slot_filename(index)).write_bytes(result.encrypt(payload))
    (folder / "save_03.bin").write_bytes(b"opaque resume")
    (folder / "common.bin").write_bytes(b"opaque common")
    (folder / "meta.bin").write_bytes(b"opaque meta")
    (folder / "steam_autocloud.vdf").write_bytes(b"generated marker")
    return result


@pytest.mark.parametrize("slot", [1, 2, 4, 20])
def test_folder_output_changes_only_selected_file_and_keeps_companions(
    inputs: Inputs,
    slot: int,
    capsys: pytest.CaptureFixture[str],
) -> None:
    before = folder_snapshot(inputs.steam)
    output = inputs.root / "converted"
    report = inputs.root / "report.json"
    assert (
        main([*inputs.command(slot=slot), "--out", str(output), "--report", str(report)]) == 0
    )
    assert folder_snapshot(inputs.steam) == before
    after = folder_snapshot(output)
    selected = slot_filename(slot - 1)
    assert {name: value for name, value in after.items() if name != selected} == {
        name: value for name, value in before.items() if name != selected
    }
    expected = execute(
        inputs.ds.read_bytes(),
        inputs.logical(selected),
        to_steam=True,
        ds_slot=0,
        steam_slot=slot - 1,
    ).output
    assert after[selected] == inputs.cipher.encrypt(
        replace(inputs.cipher.decrypt(before[selected]), payload=expected)
    )
    sidecar = parse_sidecar_document(json.loads(sidecar_path_for(output).read_text()))
    assert sidecar.export.target_slot == slot - 1
    payload = json.loads(report.read_text(encoding="utf-8"))["technical"]
    assert payload["meta"]["steam"]["slot_file"] == selected
    assert payload["meta"]["steam"]["build_id"] == "11890051"
    jsonschema.validate(
        payload,
        json.loads(
            (
                Path(__file__).resolve().parents[1] / "schemas/conversion-report.schema.json"
            ).read_text()
        ),
    )
    assert payload["meta"]["output_file"]["sha256"]
    assert "testmask" not in report.read_text()
    assert "Restoration file written:" in capsys.readouterr().err


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("mode", ["auto", "off"])
def test_file_output_and_dry_run(inputs: Inputs, reverse: bool, mode: str) -> None:
    output = inputs.root / ("return.sav" if reverse else "converted.bin")
    report = inputs.root / "dry.json"
    command = [
        *inputs.command(reverse=reverse, folder=False),
        *(["--no-restoration-file"] if mode == "off" else []),
        "--out",
        str(output),
    ]
    assert main([*command, "--preview", "--report", str(report)]) == 0
    assert not output.exists() and not sidecar_path_for(output).exists()
    assert json.loads(report.read_text(encoding="utf-8"))["status"] == "preview"
    assert main(command) == 0
    assert output.is_file()
    assert sidecar_path_for(output).exists() == (mode != "off")
    if reverse:
        before, after = inputs.ds.read_bytes(), output.read_bytes()
        assert before[: ds.SLOT_BASE] == after[: ds.SLOT_BASE]
        assert before[ds.SLOT_BASE + ds.SLOT_SIZE :] == after[ds.SLOT_BASE + ds.SLOT_SIZE :]
        assert (
            ds.DsSaveAdapter().parse(after).checksum_status.expected[0]
            == (ds.DsSaveAdapter().parse(after).checksum_status.actual[0])
        )


def test_discovered_and_explicit_sidecars_restore_exact_original(
    inputs: Inputs, capsys: pytest.CaptureFixture[str]
) -> None:
    exported = inputs.root / "export"
    assert main([*inputs.command(), "--out", str(exported)]) == 0
    returned = inputs.root / "returned.sav"
    command = inputs.command(reverse=True)
    command[command.index(str(inputs.steam))] = str(exported)
    assert main([*command, "--out", str(returned)]) == 0
    assert returned.read_bytes() == inputs.ds.read_bytes()
    assert (
        "Nothing needed to change: the destination slot already matches the source."
        in capsys.readouterr().err
    )
    assert json.loads(sidecar_path_for(returned).read_text())["entries"]
    report = inputs.root / "explicit.json"
    # Copy/rename the exported slot and provide its folder sidecar explicitly.
    moved = inputs.root / "moved"
    moved.mkdir()
    (moved / "save_00.bin").write_bytes((exported / "save_00.bin").read_bytes())
    command[command.index(str(exported))] = str(moved / "save_00.bin")
    assert (
        main(
            [
                *command,
                "--restoration-file",
                str(sidecar_path_for(exported)),
                "--preview",
                "--report",
                str(report),
            ]
        )
        == 0
    )
    assert json.loads(report.read_text(encoding="utf-8"))["status"] == "preview"


def _seed_arena(inputs: Inputs, reverse: bool) -> None:
    if reverse:
        original = bytearray(inputs.logical())
        original[0x9A4:0x9AA] = b"\x14\x40\x09\x20\x40\x02"
        (inputs.steam / "save_00.bin").write_bytes(inputs.encrypt(bytes(original)))
    else:
        original = bytearray(inputs.ds.read_bytes())
        start = ds.ds_abs(0, 0xB0C)
        original[start : start + 8] = b"\x14\x40\x09\0\x20\x40\x02\0"
        inputs.ds.write_bytes(ds.write_ds_slot_checksum(bytes(original), 0))


def _check_following_arena_hop(inputs: Inputs, reverse: bool, output: Path) -> None:
    restored = (
        inputs.cipher.decrypt(output.read_bytes()).payload
        if reverse
        else (ds.DsSaveAdapter().parse(output.read_bytes()).slots[0].data)
    )
    start, stride = (0x9A4, 3) if reverse else (0xB0C, 4)
    assert restored[start : start + 3] == b"\x14\x40\x09"
    assert restored[start + stride : start + stride + 3] == b"\x20\x40\x02"
    # The next sidecar must validate after further play, not merely serialize.
    played_again = bytearray(restored)
    timer, width = (0xB1E, 3) if reverse else (0xD4C, 4)
    played_again[timer : timer + width] = (5000).to_bytes(width, "little")
    if not reverse:
        played_again = ds.DsSaveAdapter().parse(source(played_again)).slots[0].data
    next_sidecar = parse_sidecar_document(json.loads(sidecar_path_for(output).read_text()))
    following = execute(
        bytes(played_again) if reverse else source(played_again),
        inputs.ds.read_bytes() if reverse else inputs.logical(),
        to_steam=not reverse,
        ds_slot=0,
        steam_slot=0,
        sidecar=next_sidecar,
    )
    assert following.sidecar is not None


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("arena", [False, True])
def test_played_returns_keep_shared_changes_and_emit_next_sidecar(
    inputs: Inputs,
    reverse: bool,
    arena: bool,
) -> None:
    if arena:
        _seed_arena(inputs, reverse)
    if reverse:
        exported = inputs.root / "export.sav"
        assert main([*inputs.command(reverse=True), "--out", str(exported)]) == 0
        played = bytearray(exported.read_bytes())
        played[ds.ds_abs(0, 0xD44) : ds.ds_abs(0, 0xD48)] = (300).to_bytes(4, "little")
        exported.write_bytes(ds.write_ds_slot_checksum(bytes(played), 0))
        command = inputs.command(folder=False)
        command[command.index(str(inputs.ds))] = str(exported)
        output = inputs.root / "return.bin"
        assert main([*command, "--out", str(output)]) == 0
        assert inputs.cipher.decrypt(output.read_bytes()).payload[0xB1A:0xB1D] == (300).to_bytes(
            3, "little"
        )
    else:
        exported = inputs.root / "export"
        assert main([*inputs.command(), "--out", str(exported)]) == 0
        path = exported / "save_00.bin"
        container = inputs.cipher.decrypt(path.read_bytes())
        played = bytearray(container.payload)
        played[0xB1A:0xB1D] = (300).to_bytes(3, "little")
        path.write_bytes(inputs.cipher.encrypt(replace(container, payload=bytes(played))))
        command = inputs.command(reverse=True)
        command[command.index(str(inputs.steam))] = str(exported)
        output = inputs.root / "return.sav"
        assert main([*command, "--out", str(output)]) == 0
        assert output.read_bytes()[ds.ds_abs(0, 0xD44) : ds.ds_abs(0, 0xD48)] == (300).to_bytes(
            4, "little"
        )
    assert sidecar_path_for(output).is_file()
    if arena:
        _check_following_arena_hop(inputs, reverse, output)


@pytest.mark.parametrize("explicit", [False, True])
def test_other_platform_pair_is_ignored_only_when_discovered(
    inputs: Inputs,
    explicit: bool,
) -> None:
    document = build_sidecar_document(
        PlanMeta("chrono-trigger", "snes-sram", "ds-raw", "chrono_trigger.ds.campaign", 0, 0),
        (),
        {},
    )
    adjacent = sidecar_path_for(inputs.ds)
    adjacent.write_text(json.dumps(document.to_dict()))
    report, output = inputs.root / "report.json", inputs.root / "export"
    command = [
        *inputs.command(),
        "--out",
        str(output),
        "--report",
        str(report),
    ]
    if explicit:
        command += ["--restoration-file", str(adjacent)]
    assert main(command) == (2 if explicit else 0)
    payload = json.loads(report.read_text(encoding="utf-8"))["technical"]
    assert payload["sidecar"]["input"]["status"] == "ignored"
    assert output.exists() is not explicit
    if not explicit:
        assert "different platform pair" in payload["sidecar"]["input"]["reason"]
        assert any("different platform pair" in warning for warning in payload["warnings"])


def test_scope_warning_names_bounded_cf_and_saved_arena(
    inputs: Inputs,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main([*inputs.command(), "--preview"]) == 0
    warning = capsys.readouterr().err
    assert "limited to tested saves" in warning and "unsupported locations are refused" in warning


def test_resume_refusal_identifies_the_slot_and_manual_alternatives(
    inputs: Inputs,
    capsys: pytest.CaptureFixture[str],
) -> None:
    command = inputs.command(folder=False)
    command[command.index(str(inputs.steam / "save_00.bin"))] = str(inputs.steam / "save_03.bin")
    assert main([*command, "--preview"]) == 2
    error = capsys.readouterr().err
    assert "save_03.bin is the Resume slot" in error
    assert "1/2 use save_00.bin/save_01.bin" in error and "slot 4 uses save_20.bin" in error


@pytest.mark.parametrize("reverse", [False, True])
def test_old_exact_only_sidecar_can_return_without_new_capture(
    inputs: Inputs, reverse: bool
) -> None:
    original = inputs.logical() if reverse else inputs.ds.read_bytes()
    target = inputs.ds.read_bytes() if reverse else inputs.logical()
    exported = execute(original, target, to_steam=not reverse, ds_slot=0, steam_slot=0)
    ds_record = inputs.ds.read_bytes()[ds.SLOT_BASE : ds.SLOT_BASE + ds.SLOT_SIZE]
    output_record = (
        ds.DsSaveAdapter().parse(exported.output).slots[0].data if reverse else exported.output
    )
    sidecar = capture_exact_return(exported.plan, original if reverse else ds_record, output_record)
    result = execute(
        exported.output,
        original if reverse else inputs.ds.read_bytes(),
        to_steam=reverse,
        ds_slot=0,
        steam_slot=0,
        sidecar=sidecar,
        capture=False,
    )
    assert result.output == (original if reverse else inputs.ds.read_bytes())
    assert result.sidecar is None


@pytest.mark.parametrize("reason", ["counter", "cycle", "locals", "item", "bad-sidecar", "cipher"])
def test_refusal_is_reported_and_writes_no_save(
    inputs: Inputs,
    reason: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    args = inputs.command()
    slot = bytearray(inputs.ds.read_bytes()[ds.SLOT_BASE : ds.SLOT_BASE + ds.SLOT_SIZE])
    if reason == "counter":
        slot[0x228] = 0xD7
    elif reason == "cycle":
        slot[0x423] = 0x45
    elif reason == "locals":
        slot[0x428:0x42A] = b"\x18\x00"
        slot[0x3F7] = 0x80
        slot[0x204A] = 3
        slot[0x2050] = 2
        slot[0x2129] = 0x80
        slot[0x28] = 1
    elif reason == "item":
        # A placeholder row stays unowned; Arena consumables now travel as reported losses.
        slot[0xB08:0xB0C] = b"\x15\x50\x01\x00"
    elif reason == "bad-sidecar":
        sidecar_path_for(inputs.ds).write_text("{}")
    else:

        def refuse(path: Path) -> SteamCipher:
            raise ValueError("Unsupported Chrono Trigger executable; expected Steam build 11890051")

        monkeypatch.setattr(SteamCipher, "from_executable", staticmethod(refuse))
    inputs.ds.write_bytes(source(slot))
    output, report = inputs.root / "out", inputs.root / "refusal.json"
    assert main([*args, "--out", str(output), "--report", str(report)]) == 2
    assert not output.exists() and not sidecar_path_for(output).exists()
    payload = json.loads(report.read_text(encoding="utf-8"))["technical"]
    assert json.loads(report.read_text(encoding="utf-8"))["status"] == "refused"
    assert payload["issues"][0]["severity"] == "error"
    assert "error:" in capsys.readouterr().err


@pytest.mark.parametrize(
    "problem",
    [
        "out",
        "sidecar",
        "report",
        "inside",
        "alias",
        "missing-source",
            ],
)
def test_rejects_unsafe_paths_and_missing_inputs(
    inputs: Inputs,
    problem: str,
) -> None:
    output, report = inputs.root / "out", inputs.root / "report.json"
    command = inputs.command()
    if problem == "out":
        output.mkdir()
    elif problem == "sidecar":
        sidecar_path_for(output).write_text("old sidecar")
    elif problem == "report":
        report.write_text("old report")
    elif problem == "inside":
        output = inputs.steam / "new.bin"
    elif problem == "alias":
        output = inputs.ds
    elif problem == "missing-source":
        inputs.ds.unlink()
    command += ["--out", str(output)]
    assert main([*command, "--report", str(report)]) == 2
    assert not sidecar_path_for(output).exists() or problem == "sidecar"
    if problem == "report":
        assert report.read_text() == "old report"
    elif problem == "missing-source":
        assert not report.exists()
    else:
        assert json.loads(report.read_text(encoding="utf-8"))["status"] == "refused"


def test_dsv_template_preserves_wrapper_and_unselected_slots(inputs: Inputs) -> None:
    adapter = DsDsvAdapter()
    inputs.ds.write_bytes(adapter.wrap(inputs.ds.read_bytes()))
    output = inputs.root / "output.dsv"
    assert main([*inputs.command(reverse=True), "--out", str(output)]) == 0
    assert adapter.parse(output.read_bytes()).footer == adapter.parse(inputs.ds.read_bytes()).footer
    assert len(output.read_bytes()) == len(inputs.ds.read_bytes())


def test_ambiguous_dsv_template_is_refused(inputs: Inputs) -> None:
    adapter = DsDsvAdapter()
    raw = bytearray(adapter.wrap(inputs.ds.read_bytes()))
    raw[-36:-32] = (len(raw) * 2).to_bytes(4, "little")
    inputs.ds.write_bytes(raw)
    assert main([*inputs.command(reverse=True), "--preview"]) == 2


@pytest.mark.parametrize("kind", ["nested", "symlink", "missing-common", "missing-meta"])
def test_folder_snapshot_never_drops_content(inputs: Inputs, kind: str) -> None:
    if kind == "nested":
        (inputs.steam / "nested").mkdir()
    elif kind == "symlink":
        symlink_or_skip(inputs.steam / "link", inputs.ds)
    else:
        (inputs.steam / ("common.bin" if kind == "missing-common" else "meta.bin")).unlink()
    assert main([*inputs.command(), "--out", str(inputs.root / "out")]) == 2


@pytest.mark.parametrize("folder_output", [False, True])
@pytest.mark.parametrize("phase", ["stage", "publish"])
def test_fresh_transaction_rolls_back_partial_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    folder_output: bool,
    phase: str,
) -> None:
    output, report = tmp_path / "out", tmp_path / "report.json"
    files = [(report, b"report")]
    if not folder_output:
        files.append((output, b"save"))
    if phase == "stage":
        import saveconv.cli_steam_io as io

        original = io.tempfile.mkstemp

        def fail_stage(*, prefix: str, dir: Path) -> tuple[int, str]:
            if prefix == ".out." or dir == output:
                raise OSError("staging failed")
            return original(prefix=prefix, dir=dir)

        monkeypatch.setattr(io.tempfile, "mkstemp", fail_stage)
    else:
        original_link = os.link

        def fail_publish(source: Path, target: Path) -> None:
            if target != report:
                raise OSError("publish failed")
            original_link(source, target)

        monkeypatch.setattr(os, "link", fail_publish)
    with pytest.raises(OSError, match="failed"):
        write_fresh(
            files,
            folder=output if folder_output else None,
            members={"save_00.bin": b"save"} if folder_output else None,
        )
    assert list(tmp_path.iterdir()) == []


def test_transaction_never_overwrites_a_file_that_appears_after_validation(tmp_path: Path) -> None:
    output = tmp_path / "out"
    validate_paths([], [output])
    output.write_bytes(b"racing writer")
    with pytest.raises(FileExistsError):
        write_fresh([(output, b"converted")])
    assert output.read_bytes() == b"racing writer"
    with pytest.raises(SaveconvError, match="already exists"):
        validate_paths([], [output])


def test_path_guard_rejects_parent_output(tmp_path: Path) -> None:
    with pytest.raises(SaveconvError, match="trees"):
        validate_paths([tmp_path / "future" / "input"], [tmp_path / "future"])


def test_path_guard_rejects_dangling_symlink(tmp_path: Path) -> None:
    output = tmp_path / "dangling"
    symlink_or_skip(output, tmp_path / "absent")
    with pytest.raises(SaveconvError, match="already exists"):
        validate_paths([], [output])


def test_path_guard_rejects_dangling_junction(tmp_path: Path) -> None:
    target = tmp_path / "absent"
    target.mkdir()
    output = tmp_path / "dangling"
    junction_or_skip(output, target)
    target.rmdir()
    with pytest.raises(SaveconvError, match="already exists"):
        validate_paths([], [output])
    with pytest.raises(SaveconvError, match="already exists"):
        require_fresh([output], force=False)


@pytest.mark.parametrize("kind", ["symlink", "junction"])
def test_output_guard_checks_the_folder_a_link_is_named_in(tmp_path: Path, kind: str) -> None:
    """Replacing a link writes where the link is, whatever it points to."""
    saves = tmp_path / "steam-root"
    saves.mkdir()
    for name in ("meta.bin", "common.bin"):
        (saves / name).write_bytes(b"opaque")
    outside = tmp_path / "outside"
    outside.mkdir()
    output = saves / "report.json"
    if kind == "symlink":
        symlink_or_skip(output, outside, target_is_directory=True)
    else:
        junction_or_skip(output, outside)
    with pytest.raises(SaveconvError, match="Steam save folders"):
        validate_paths([], [output], force=True)


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("artifact", ["save", "report"])
def test_single_file_mode_refuses_artifacts_inside_steam_save_root(
    inputs: Inputs, reverse: bool, artifact: str
) -> None:
    before = folder_snapshot(inputs.steam)
    output = (inputs.steam if artifact == "save" else inputs.root) / "new-output"
    report = (inputs.steam if artifact == "report" else inputs.root) / "review.json"
    assert (
        main(
            [
                *inputs.command(reverse=reverse, folder=False),
                "--out",
                str(output),
                "--report",
                str(report),
            ]
        )
        == 2
    )
    assert folder_snapshot(inputs.steam) == before
    assert not output.exists() and not sidecar_path_for(output).exists()
    if artifact == "report":
        assert not report.exists()
    else:
        assert json.loads(report.read_text(encoding="utf-8"))["status"] == "refused"


@pytest.mark.parametrize("via_symlink", [False, True], ids=["nested", "symlink"])
def test_output_guard_recognizes_unrelated_steam_folders(
    tmp_path: Path, via_symlink: bool,
) -> None:
    saves = tmp_path / "other-steam-root"
    saves.mkdir()
    for name in ("meta.bin", "common.bin"):
        (saves / name).write_bytes(b"opaque")
    output = saves / "nested" / "report.json"
    if via_symlink:
        alias = tmp_path / "alias"
        symlink_or_skip(alias, saves, target_is_directory=True)
        output = alias / "new.bin"
    with pytest.raises(SaveconvError, match="Steam save folders"):
        validate_paths([], [output])


@pytest.mark.parametrize("mode", ["auto", "off"])
def test_dry_run_checks_the_prospective_sidecar_path(inputs: Inputs, mode: str) -> None:
    output = inputs.root / "new-output"
    sidecar_path_for(output).write_bytes(b"existing sidecar")
    command = [
        *inputs.command(), "--out", str(output),
        *(["--no-restoration-file"] if mode == "off" else []),
    ]
    assert main([*command, "--preview"]) == 2
    assert main(command) == 2
    assert not output.exists()
    if mode == "off":
        assert main([*command, "--force"]) == 2
    assert sidecar_path_for(output).read_bytes() == b"existing sidecar"


def test_wrong_manual_file_is_refused(inputs: Inputs) -> None:
    command = inputs.command(folder=False)
    command[command.index("--destination-slot") + 1] = "4"
    assert main([*command, "--preview"]) == 2


def test_missing_executable_is_reported(inputs: Inputs, monkeypatch: pytest.MonkeyPatch) -> None:
    def missing(path: Path) -> SteamCipher:
        raise FileNotFoundError(path)

    monkeypatch.setattr(SteamCipher, "from_executable", staticmethod(missing))
    assert main([*inputs.command(), "--preview"]) == 2


@pytest.mark.parametrize("ds_slot,steam_slot", [(-1, 0), (3, 0), (0, -1), (0, 20)])
def test_orchestration_validates_manual_indices(ds_slot: int, steam_slot: int) -> None:
    with pytest.raises(ValueError, match="manual slot"):
        execute(source(), template(), to_steam=True, ds_slot=ds_slot, steam_slot=steam_slot)


def test_selected_third_ds_slot_roundtrip_preserves_all_other_bytes(inputs: Inputs) -> None:
    before = bytearray(inputs.ds.read_bytes())
    before[ds.ds_abs(2, 0) : ds.ds_abs(2, 0) + ds.SLOT_SIZE] = before[
        ds.ds_abs(0, 0) : ds.ds_abs(0, 0) + ds.SLOT_SIZE
    ]
    inputs.ds.write_bytes(ds.write_ds_slot_checksum(bytes(before), 2))
    exported = inputs.root / "export"
    command = inputs.command(slot=4)
    command[command.index("--source-slot") + 1] = "3"
    assert main([*command, "--out", str(exported)]) == 0
    command = inputs.command(reverse=True, slot=4)
    command[command.index("--destination-slot") + 1] = "3"
    command[command.index(str(inputs.steam))] = str(exported)
    output = inputs.root / "returned.sav"
    assert main([*command, "--out", str(output)]) == 0
    assert output.read_bytes() == inputs.ds.read_bytes()


def test_return_sidecar_refuses_other_slot_even_when_source_bytes_match(inputs: Inputs) -> None:
    exported = inputs.root / "export"
    assert main([*inputs.command(), "--out", str(exported)]) == 0
    command = inputs.command(reverse=True, slot=2)
    command[command.index(str(inputs.steam))] = str(exported)
    assert main([*command, "--preview"]) == 2


@pytest.mark.parametrize("folder_output", [False, True])
def test_rollback_failure_identifies_retained_outputs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    folder_output: bool,
) -> None:
    report, output = tmp_path / "report.json", tmp_path / "out"
    original_link, original_unlink = os.link, Path.unlink

    def fail_publish(source: Path, target: Path) -> None:
        if target != report:
            raise OSError("publish failed")
        original_link(source, target)

    def fail_rollback(path: Path, missing_ok: bool = False) -> None:
        if path == report:
            raise OSError("rollback failed")
        original_unlink(path, missing_ok=missing_ok)

    monkeypatch.setattr(os, "link", fail_publish)
    monkeypatch.setattr(Path, "unlink", fail_rollback)
    files = [(report, b"report")]
    if not folder_output:
        files.append((output, b"save"))
    with pytest.raises(SaveconvError, match=r"partial outputs retained at:.*report\.json"):
        write_fresh(
            files,
            folder=output if folder_output else None,
            members={"save_00.bin": b"save"} if folder_output else None,
        )
    assert report.read_bytes() == b"report"
    assert not output.exists()


def test_rollback_retains_an_output_folder_if_another_writer_added_content(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output = tmp_path / "out"

    def fail_publish(source: Path, target: Path) -> None:
        (output / "other-writer").write_bytes(b"keep")
        raise OSError("publish failed")

    monkeypatch.setattr(os, "link", fail_publish)
    with pytest.raises(SaveconvError, match=r"partial outputs retained at:.*out"):
        write_fresh([], folder=output, members={"save_00.bin": b"save"})
    assert list(output.iterdir()) == [output / "other-writer"]


@pytest.mark.parametrize("reverse", [False, True])
def test_positional_defaults_and_public_summary(inputs: Inputs, reverse: bool) -> None:
    command = inputs.command(reverse=reverse, folder=False, slot=4)
    del command[2:6]  # Both endpoints contain exactly one usable slot.
    destination = Path(command[1])
    output = inputs.root / f"{destination.stem}-continued{destination.suffix}"
    report = inputs.root / "summary.json"
    assert main([*command, "--report", str(report)]) == 0
    payload = json.loads(report.read_text(encoding="utf-8"))
    assert payload["status"] == "converted"
    assert payload["source"]["platform"] == ("steam" if reverse else "ds")
    assert payload["destination"]["platform"] == ("ds" if reverse else "steam")
    assert payload["output"]["loadSlot"] == (1 if reverse else 4)
    assert output.is_file() and payload["restorationFile"]["written"]


@pytest.mark.parametrize("problem", ["snes-source", "snes-destination", "both-steam",
                                        "missing-exe", "ambiguous-slots", "resume",
                                        "ds-slot", "keep-story", "unlock", "wrapper"])
def test_positional_steam_selection_refusals(inputs: Inputs, problem: str,
                                             capsys: pytest.CaptureFixture[str]) -> None:
    command = inputs.command(folder=False)
    if problem.startswith("snes-"):
        snes = inputs.root / "source.srm"
        snes.write_bytes(bytes(0x2000))
        command[0 if problem == "snes-source" else 1] = str(snes)
        if problem == "snes-destination":
            command[0] = str(inputs.steam / "save_00.bin")
    elif problem == "both-steam":
        command[0] = str(inputs.steam)
    elif problem == "missing-exe":
        del command[-2:]
    elif problem == "ambiguous-slots":
        command = inputs.command()
        del command[4:6]
    elif problem == "resume":
        command[1] = str(inputs.steam / "save_03.bin")
        del command[4:6]
    elif problem == "ds-slot":
        command[3] = "4"
    else:
        command += {"keep-story": ["--keep-destination-story"],
                    "unlock": ["--unlock-new-game-plus"],
                    "wrapper": ["--out-format", "raw"]}[problem]
    assert main([*command, "--preview"]) == 2
    if problem.startswith("snes-"):
        assert "Use a DS save for the intermediate trip" in capsys.readouterr().err


@pytest.mark.parametrize("folder", [False, True])
@pytest.mark.parametrize("existing", [False, True])
def test_force_replaces_output_and_preserves_bytes(
    inputs: Inputs, folder: bool, existing: bool
) -> None:
    command = [*inputs.command(folder=folder), "--out", str(inputs.root / "out")]
    assert main(command if existing else [*command, "--force"]) == 0
    output = inputs.root / "out"
    before = folder_snapshot(output) if folder else output.read_bytes()
    assert main(command) == 2
    assert main([*command, "--force"]) == 0
    assert (folder_snapshot(output) if folder else output.read_bytes()) == before


@pytest.mark.parametrize("failure", ["backup", "publish", "restore"])
def test_force_failure_restores_or_identifies_originals(tmp_path: Path,
                                                        monkeypatch: pytest.MonkeyPatch,
                                                        failure: str) -> None:
    output = tmp_path / "out"
    output.write_bytes(b"original")
    original_replace, original_link = os.replace, os.link

    def replace(source: str | Path, destination: str | Path) -> None:
        if failure == "backup" or (failure == "restore" and str(source).endswith("original")):
            raise OSError("injected replacement failure")
        original_replace(source, destination)

    def link(source: str | Path, destination: str | Path) -> None:
        raise OSError("injected publish failure")

    monkeypatch.setattr(os, "replace", replace)
    monkeypatch.setattr(os, "link", link if failure != "backup" else original_link)
    if failure == "restore":
        with pytest.raises(SaveconvError, match="originals retained at"):
            write_fresh([(output, b"new")], force=True)
        backups = list(tmp_path.glob(".out.backup-*/original"))
        assert len(backups) == 1 and backups[0].read_bytes() == b"original"
    else:
        with pytest.raises(OSError, match="injected"):
            write_fresh([(output, b"new")], force=True)
        assert output.read_bytes() == b"original"
        assert not list(tmp_path.glob(".out.backup-*"))


@pytest.mark.parametrize("enabled", [False, True])
def test_strict_steam_losses_require_restoration(inputs: Inputs, enabled: bool) -> None:
    _seed_arena(inputs, False)
    output, report = inputs.root / "export", inputs.root / "strict.json"
    command = [*inputs.command(), "--strict", "--out", str(output), "--report", str(report)]
    if not enabled:
        command.append("--no-restoration-file")
    assert main(command) == (0 if enabled else 2)
    payload = json.loads(report.read_text(encoding="utf-8"))
    assert payload["status"] == ("converted" if enabled else "refused")
    if enabled:
        assert payload["losses"] and all(loss["restorable"] for loss in payload["losses"])


def test_single_manual_slot_folder_defaults(inputs: Inputs) -> None:
    for index in range(1, 20):
        (inputs.steam / slot_filename(index)).unlink()
    command = inputs.command()
    del command[2:6]
    assert main(command) == 0
    output = inputs.root / "steam-continued"
    assert output.is_dir()
    assert (output / "common.bin").read_bytes() == (inputs.steam / "common.bin").read_bytes()
