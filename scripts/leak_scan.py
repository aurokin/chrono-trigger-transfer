#!/usr/bin/env python3
"""Report likely private payloads without printing their contents."""
import argparse
import io
import math
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import zipfile

FORBIDDEN = re.compile(r'\.(?:srm|sav|dsv|sfc|smc|nds|exe|dll|iso|bin|state\d*|ds\d+|dst|zst)$', re.I)
ACCOUNT = re.compile(r'userdata/\d{6,}', re.I)
STEAM_ID = re.compile(rb'(?<!\d)7656119\d{10}(?!\d)')
EMAIL = re.compile(rb'[\w.+-]{1,64}@[\w.-]{1,253}\.[a-zA-Z]{2,63}')
# Images and fonts are shipped UI assets; archives are inspected separately as artifacts.
BINARY_ALLOW = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.ico', '.woff', '.woff2'}


def is_web_font(path: str, data: bytes) -> bool:
    """True for a whole WOFF/WOFF2 file: right signature, and its header length is the file's.

    Web fonts are compressed, so they always look like high-entropy data. The length check
    means nothing can be appended to a font and pass.
    """
    signature = {'.woff': b'wOFF', '.woff2': b'wOF2'}.get(Path(path).suffix.lower())
    return (
        signature is not None
        and data[:4] == signature
        and int.from_bytes(data[8:12], 'big') == len(data)
    )


def rules(path: str, data: bytes) -> set[str]:
    found = set()
    if ACCOUNT.search(path.replace('\\', '/')):
        found.add('account-path')
    if FORBIDDEN.search(path):
        found.add('forbidden-extension')
    if len(data) > 3_000_000:
        found.add('size')
    if STEAM_ID.search(data):
        found.add('steam-id')
    if b'@' in data and any(b'noreply' not in m.group().lower() for m in EMAIL.finditer(data)):
        found.add('email')
    try:
        data.decode('utf-8')
        binary = b'\0' in data
    except UnicodeDecodeError:
        binary = True
    if binary:
        if Path(path).suffix.lower() not in BINARY_ALLOW:
            found.add('non-text')
        # Update the histogram one byte at a time so unaligned runs are detected.
        size = 4168
        if len(data) >= size and not is_web_font(path, data):
            counts = Counter(data[:size])
            terms = [0.0] + [n * math.log2(n) for n in range(1, size + 1)]
            total = sum(terms[n] for n in counts.values())
            for start in range(len(data) - size + 1):
                if math.log2(size) - total / size > 7.8:
                    found.add('high-entropy-binary')
                    break
                if start == len(data) - size:
                    break
                old, new = data[start], data[start + size]
                if old != new:
                    n = counts[old]
                    total += terms[n - 1] - terms[n]
                    counts[old] -= 1
                    n = counts[new]
                    total += terms[n + 1] - terms[n]
                    counts[new] += 1
    return found


def expanded(path: str, data: bytes):
    """Inspect archive members in memory without extracting paths to disk."""
    yield path, data
    stream = io.BytesIO(data)
    if zipfile.is_zipfile(stream):
        with zipfile.ZipFile(stream) as archive:
            for item in archive.infolist():
                if not item.is_dir():
                    yield from expanded(f'{path}!{item.filename}', archive.read(item))
    elif path.endswith(('.tar.gz', '.tgz')):
        stream.seek(0)
        with tarfile.open(fileobj=stream, mode='r:gz') as archive:
            for item in archive:
                if item.isfile():
                    member = archive.extractfile(item)
                    if member is not None:
                        yield from expanded(f'{path}!{item.name}', member.read())


def main() -> int:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--rev', help='scan files changed in commit range A..B')
    group.add_argument('--path', type=Path, help='scan files under this directory')
    args = parser.parse_args()
    if args.path:
        entries = ((str(p), p.read_bytes()) for p in args.path.rglob('*') if p.is_file())
    elif args.rev:
        # Enumerate every newly reachable blob, including files later deleted in the range.
        lines = subprocess.check_output(
            ['git', 'rev-list', '--objects', args.rev]
        ).decode().splitlines()
        def blobs():
            for line in lines:
                oid, _, path = line.partition(' ')
                if not path:
                    continue
                kind = subprocess.check_output(['git', 'cat-file', '-t', oid]).strip()
                if kind == b'blob':
                    yield path, subprocess.check_output(['git', 'cat-file', 'blob', oid])
        entries = blobs()
    else:
        paths = subprocess.check_output(['git', 'ls-files', '-z']).decode().split('\0')[:-1]
        entries = ((p, Path(p).read_bytes()) for p in paths if Path(p).is_file())
    bad = False
    for outer_path, outer_data in entries:
        for path, data in expanded(outer_path, outer_data):
            found = rules(path, data)
            if path == outer_path and path.endswith(('.whl', '.tar.gz', '.tgz')):
                # A build archive is compressed by nature; its members are scanned instead.
                found -= {'non-text', 'high-entropy-binary', 'size'}
            for rule in sorted(found):
                print(f'{path}: {rule}')
                bad = True
    return int(bad)


if __name__ == '__main__':
    sys.exit(main())
