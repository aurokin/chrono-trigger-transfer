"""Outer-transform invariants; generated tables keep private keys out of fixtures."""

from __future__ import annotations

import hashlib
import os
from dataclasses import replace
from pathlib import Path

import pytest

from saveconv.games.chrono_trigger.adapters import steam_container as steam

_LOCAL = Path(os.environ.get(
    "SAVECONV_LOCAL_DATA", Path(__file__).resolve().parents[4] / "local-data",
))
_ARCHIVE_NAMES = (
    "01_millenialfair", "02_thequeenreturns", "03_avanishedprincess", "04_homecoming",
    "05_thetrial", "06_beyondtheruins", "07_beyondtheruins2", "08_thederelictfactory",
    "09_theendoftime", "10_fiendishfolk", "11_theheroappears", "12_tataandthefrog",
    "13_therareredrock", "14_footprintsfollow", "15_themasamune", "16_thefiendlordskeep",
    "17_thefiendlordskeep2", "18_forwardtothepast", "19_unnaturalselection",
    "20_unnaturalselection2", "21_themagickingdom", "22_tobreaktheseal", "23_theguruofwoe",
    "24_whatliesbeyond", "25_lavosbeckons", "25x_lavosbeckons", "26_thenewking",
    "26_thenewking_beforemagusfight", "27_thetimeegg", "28_thefatedhour",
    "28_thefatedhour_beforeblackomen", "29_dreamsend", "X01_thedreamproject",
    "X02_thesuccessorofguardia", "X03_goodnight", "X04_thelegendaryhero", "X05_theunknownpast",
    "X06_peopleofthetimes", "X07_theoath", "X08_dinoage", "X09_whattheprophetseeks",
    "X10_memorylane", "X11_reunion", "X12_dreamsepilogue", "meta", "common",
)


@pytest.fixture
def cipher(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> steam.SteamCipher:
    # A public, generated table is sufficient to exercise the entire key schedule.
    executable = bytes(range(256)) * ((0x39BB38 + 72) // 256 + 1)
    path = tmp_path / "generated.exe"
    path.write_bytes(executable)
    monkeypatch.setattr(steam, "EXECUTABLE_SHA256", hashlib.sha256(executable).hexdigest())
    return steam.SteamCipher.from_executable(path)


def test_executable_identity_gate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "owner.exe"
    with pytest.raises(FileNotFoundError):
        steam.SteamCipher.from_executable(path)
    path.write_bytes(b"unrecognized")
    with pytest.raises(ValueError, match=r"Unsupported.*11890051"):
        steam.SteamCipher.from_executable(path)
    executable = bytes(range(256)) * ((0x39BB38 + 72) // 256 + 1)
    path.write_bytes(executable)
    monkeypatch.setattr(steam, "EXECUTABLE_SHA256", hashlib.sha256(executable).hexdigest())
    loaded = steam.SteamCipher.from_executable(path)
    assert repr(loaded).startswith("<saveconv.")
    assert "_tables" not in repr(loaded)
    container = steam.SteamContainer(b"data", b"", bytes(8))
    assert loaded.decrypt(loaded.encrypt(container)) == container


@pytest.mark.parametrize("length", range(24))
def test_framed_roundtrip_preserves_header_and_opaque_padding(
    cipher: steam.SteamCipher, length: int,
) -> None:
    payload = bytes(range(length))
    padding = bytes(0xA5 ^ i for i in range(-(length + 4) % 8))
    container = steam.SteamContainer(payload, padding, bytes(range(8)))
    raw = cipher.encrypt(container)
    assert len(raw) % 8 == 0
    assert cipher.decrypt(raw) == container
    assert cipher.encrypt(cipher.decrypt(raw)) == raw


@pytest.mark.parametrize("length", range(24))
def test_unframed_roundtrip_preserves_partial_tail(cipher: steam.SteamCipher, length: int) -> None:
    body = bytes(range(length))
    raw = cipher.encrypt_unframed(body, header=bytes(range(8)))
    assert cipher.decrypt_unframed(raw) == body
    tail_size = length % 8
    if tail_size:
        assert raw[-tail_size:] == body[-tail_size:]


@pytest.mark.parametrize("raw", [b"", bytes(7), bytes(8), bytes(15), bytes(17)])
def test_reject_bad_framing(cipher: steam.SteamCipher, raw: bytes) -> None:
    with pytest.raises(ValueError, match="aligned nonempty body"):
        cipher.decrypt(raw)


def test_reject_truncated_unframed_header(cipher: steam.SteamCipher) -> None:
    with pytest.raises(ValueError, match="eight-byte header"):
        cipher.decrypt_unframed(bytes(7))


def test_reject_invalid_footer_and_padding(cipher: steam.SteamCipher) -> None:
    for body, message in [(b"abcd" + (5).to_bytes(4, "little"), "bounds"),
                          (bytes(12) + bytes(4), "padding length")]:
        raw = cipher.encrypt_unframed(body, header=bytes(8))
        with pytest.raises(ValueError, match=message):
            cipher.decrypt(raw)
    with pytest.raises(ValueError, match="padding length"):
        cipher.encrypt(steam.SteamContainer(b"data", b"unexpected", bytes(8)))
    with pytest.raises(ValueError, match="header must be eight bytes"):
        cipher.encrypt_unframed(b"", header=b"")


@pytest.fixture(scope="module")
def owner_cipher() -> steam.SteamCipher:
    executable = _LOCAL / "roms/chrono-trigger/steam-pc/Chrono Trigger.exe"
    if not executable.exists():
        pytest.skip("Owner Steam executable is not available")
    return steam.SteamCipher.from_executable(executable)


@pytest.mark.parametrize("name", _ARCHIVE_NAMES)
def test_archived_exact_roundtrips(owner_cipher: steam.SteamCipher, name: str) -> None:
    path = _LOCAL / f"agent-ingest/claude-findings/saves/steam/{name}.bin"
    expected = _LOCAL / f"rom-analysis/steam/decrypted/archive/{name}.bin"
    if not path.exists() or not expected.exists():
        pytest.skip("Private Steam archive is not available")
    raw = path.read_bytes()
    body = owner_cipher.decrypt_unframed(raw)
    assert body == expected.read_bytes()
    assert owner_cipher.encrypt_unframed(body, header=raw[:8]) == raw
    if name == "common":
        with pytest.raises(ValueError, match="aligned nonempty body"):
            owner_cipher.decrypt(raw)
    else:
        container = owner_cipher.decrypt(raw)
        assert len(container.payload) == (447 if name == "meta" else
                                          7889 if name == "X12_dreamsepilogue" else 7882)
        assert owner_cipher.encrypt(container) == raw
        assert owner_cipher.decrypt(owner_cipher.encrypt(container)) == container
        changed = replace(
            container, payload=bytes([container.payload[0] ^ 1]) + container.payload[1:],
        )
        assert owner_cipher.decrypt(owner_cipher.encrypt(changed)) == changed
