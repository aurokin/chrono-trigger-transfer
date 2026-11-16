#!/usr/bin/env python3
"""Build the unchanged Python wheel and assemble a relocatable static website."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build() -> Path:
    destination = ROOT / "dist-web"
    with tempfile.TemporaryDirectory(prefix="saveconv-wheel-") as temporary:
        subprocess.run(
            ["uv", "build", "--wheel", "--out-dir", temporary],
            cwd=ROOT,
            check=True,
        )
        (wheel,) = Path(temporary).glob("*.whl")
        # Only this generated directory is replaced; source assets remain untouched.
        shutil.rmtree(destination, ignore_errors=True)
        shutil.copytree(ROOT / "web", destination, ignore=shutil.ignore_patterns("DESIGN.md"))
        shutil.copy2(wheel, destination / wheel.name)
        manifest = {
            "version": wheel.name.split("-")[1],
            "wheel": wheel.name,
            "sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
        }
        (destination / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return destination


if __name__ == "__main__":
    print(build())
