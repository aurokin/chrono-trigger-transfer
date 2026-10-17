"""Build data/campaign_transport_cases.json from the sample corpus for the release check.

Every paired world and field point converts in both directions onto the earliest corpus
world pair of the target platform under the campaign profiles. The test suite's T1 checks
(tests/games/chrono_trigger/test_campaign_differential.py) establish that these outputs
carry the source story and the native DS-only bytes; this manifest freezes their bytes so
``release_check`` reproduces them. Rerun after a planner change, review the hash changes and
record the reason under ``output_revisions``.

    uv run python scripts/build_campaign_manifest.py
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from saveconv.games.chrono_trigger.adapters import snes
from saveconv.games.chrono_trigger.corpus import CorpusSave, load_corpus
from saveconv.games.chrono_trigger.transport_validation import load_cases, run_case

_REPO = Path(__file__).resolve().parents[1]
_OUT = _REPO / "data/campaign_transport_cases.json"
_TEMPLATES = Path("local-data/corpus/templates")


def _entry(path: str, slot: int) -> dict[str, object]:
    return {
        "path": path,
        "sha256": hashlib.sha256((_REPO / path).read_bytes()).hexdigest(),
        "slot": slot,
    }


def _snes_template(save: CorpusSave) -> str:
    """The SNES writer needs every slot checksum-valid: one copy of the slot in all three."""

    raw = (_REPO / save.path).read_bytes()
    data = snes.extract_slots(raw)[save.slot - 1].data
    filled = bytearray(raw)
    for index in range(snes.SLOT_COUNT):
        filled[index * snes.SLOT_SIZE : (index + 1) * snes.SLOT_SIZE] = data
    path = _TEMPLATES / f"{Path(save.path).stem}-allslots.srm"
    (_REPO / path).parent.mkdir(parents=True, exist_ok=True)
    (_REPO / path).write_bytes(snes.write_snes_checksums(bytes(filled)))
    return str(path)


def main() -> None:
    corpus = load_corpus(_REPO / "data/sample_corpus.json")
    earliest = next(point for point in corpus.points if point.world_pair)
    snes_template = _entry(_snes_template(earliest.snes), earliest.snes.slot)
    ds_template = _entry(earliest.ds.path, earliest.ds.slot)
    cases: list[dict[str, object]] = []
    for point in corpus.points:
        if point.snes.kind != point.ds.kind:
            continue
        for direction, source, template, profile in (
            ("snes-to-ds", point.snes, ds_template, "chrono_trigger.ds.campaign_experimental"),
            ("ds-to-snes", point.ds, snes_template, "chrono_trigger.snes.campaign_experimental"),
        ):
            cases.append(
                {
                    "id": f"campaign-{direction}-{point.id}",
                    "direction": direction,
                    "source": _entry(source.path, source.slot),
                    "template": template,
                    "profile": profile,
                    "expected_ordinary_counts": {},
                }
            )
    _OUT.write_text(json.dumps({"version": 1, "cases": cases}, indent=1) + "\n")
    for case, loaded in zip(cases, load_cases(_OUT), strict=True):
        result = run_case(loaded)
        if result.get("error"):
            raise SystemExit(f"{case['id']}: {result['error']}")
        case["expected_output_sha256"] = result["output_sha256"]
        case["expected_ordinary_counts"] = result["actual_ordinary_counts"]
    document = {
        "version": 1,
        "purpose": "Campaign profile outputs frozen for release_check; T1 tests verify them.",
        "cases": cases,
    }
    _OUT.write_text(json.dumps(document, indent=1) + "\n")
    print(f"{len(cases)} campaign cases written to {_OUT}")


if __name__ == "__main__":
    main()
