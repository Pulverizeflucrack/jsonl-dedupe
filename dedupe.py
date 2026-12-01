"""Streaming JSON Lines deduplication."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Iterable, Iterator


@dataclass(frozen=True)
class DedupeResult:
    """Tallies from a dedupe pass plus the kept lines."""

    seen: int
    kept: int
    dropped: int
    bad: int
    lines: Iterator[str]


class MalformedLine(ValueError):
    """Raised when a line isn't valid JSON and skip_bad is off."""

    def __init__(self, lineno: int, detail: str) -> None:
        super().__init__(f"line {lineno}: {detail}")
        self.lineno = lineno
        self.detail = detail


def canonical(value: object) -> str:
    """Serialize a value so equal JSON values give identical strings."""

    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def extract(record: object, key_path: str | None) -> tuple[bool, object]:
    """Pull the value at a dot-separated path. Returns (found, value)."""

    if not key_path:
        return True, record
    node = record
    for part in key_path.split("."):
        if isinstance(node, dict) and part in node:
            node = node[part]
        else:
            return False, None
    return True, node


def _fingerprint(record: object, key_path: str | None) -> tuple[bool, str]:
    found, value = extract(record, key_path)
    if not found:
        return False, ""
    return True, canonical(value)


