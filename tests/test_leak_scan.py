"""Exercise the publication scanner with synthetic payloads."""
import importlib.util
import random
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "leak_scan", Path(__file__).parents[1] / "scripts/leak_scan.py"
)
assert spec and spec.loader
scanner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scanner)


def test_scanner_flags_private_shapes_without_reporting_values() -> None:
    assert scanner.rules('userdata/' + '123456/save.sav', b'7656119' + b'1' * 10) == {
        'account-path', 'forbidden-extension', 'steam-id'
    }
    assert 'email' in scanner.rules('x.txt', b'person' + b'@' + b'example.com')
    assert not scanner.rules('x.txt', b'noreply@example.com')
    binary = random.Random(42).randbytes(5000)
    assert {'non-text', 'high-entropy-binary'} <= scanner.rules('x.dat', binary)
    assert 'size' in scanner.rules('x.txt', b'a' * 3_000_001)


def test_archive_members_are_scanned() -> None:
    import io
    import zipfile

    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w') as archive:
        archive.writestr('nested/save.sav', b'payload')
    entries = list(scanner.expanded('build.whl', output.getvalue()))
    assert len(entries) == 2
    assert 'forbidden-extension' in scanner.rules(*entries[1])
