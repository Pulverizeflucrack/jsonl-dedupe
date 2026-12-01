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


