"""Parse the JSON files users hand to the CLI: decisions, sidecars, manifests and reports."""

from __future__ import annotations

import json
from pathlib import Path


class JsonInputError(ValueError):
    """Raised when a file's content is not one UTF-8 JSON document; the message is the reason."""


def read_json(path: Path) -> object:
    """Return the JSON document stored at ``path``.

    A UTF-8 byte-order mark is accepted, since Windows editors commonly write one. Syntax
    errors, undecodable bytes and nesting deep enough to exhaust the decoder's recursion
    limit all raise ``JsonInputError``. ``OSError`` from reading the file propagates.
    """

    payload = path.read_bytes()
    try:
        return json.loads(payload.decode("utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise JsonInputError(exc.msg) from exc
    except UnicodeDecodeError as exc:
        raise JsonInputError("not UTF-8 text") from exc
    except RecursionError as exc:
        raise JsonInputError("nesting is too deep") from exc
