"""Confirm CI imports the built wheel and its installed payload is byte-exact."""

import hashlib
import json
import platform
import sys
import sysconfig
from pathlib import Path
from zipfile import ZipFile

import saveconv


def verify_payload(wheel_path: Path, site_packages: Path) -> int:
    verified = 0
    with ZipFile(wheel_path) as wheel:
        for member in wheel.infolist():
            if member.is_dir() or not member.filename.startswith("saveconv/"):
                continue
            installed_path = (site_packages / member.filename).resolve(strict=True)
            if not installed_path.is_relative_to(site_packages):
                raise SystemExit(f"Wheel member escapes installed environment: {member.filename}")
            if installed_path.read_bytes() != wheel.read(member):
                raise SystemExit(f"Installed payload differs from wheel: {member.filename}")
            verified += 1
    if not verified:
        raise SystemExit("Wheel contains no saveconv package payload")
    return verified


def main() -> None:
    wheel_path = Path(sys.argv[1]).resolve(strict=True)
    site_packages = Path(sysconfig.get_path("purelib")).resolve(strict=True)
    origin = Path(saveconv.__file__).resolve(strict=True)
    expected_origin = site_packages / "saveconv" / "__init__.py"
    if origin != expected_origin:
        raise SystemExit(f"Imported package outside installed environment: {origin}")
    verified = verify_payload(wheel_path, site_packages)

    print(
        json.dumps(
            {
                "wheel": str(wheel_path),
                "wheel_sha256": hashlib.sha256(wheel_path.read_bytes()).hexdigest(),
                "installed_origin": str(origin),
                "installed_payload_files_verified": verified,
                "python": sys.version,
                "platform": platform.platform(),
                "isolated_interpreter": bool(sys.flags.isolated),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
