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


