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


def _emit(stream: Iterable[str], key_path: str | None, skip_bad: bool) -> Iterator[str]:
    tally = {"seen": 0, "kept": 0, "dropped": 0, "bad": 0}
    already_seen: set[str] = set()

    for lineno, raw in enumerate(stream, start=1):
        text = raw.rstrip("\r\n")
        if not text.strip():
            continue
        tally["seen"] += 1
        try:
            record = json.loads(text)
        except json.JSONDecodeError as exc:
            if not skip_bad:
                raise MalformedLine(lineno, f"invalid JSON ({exc.msg})") from exc
            tally["bad"] += 1
            tally["kept"] += 1
            yield text + "\n"
            continue

        found, key = _fingerprint(record, key_path)
        if found:
            if key in already_seen:
                tally["dropped"] += 1
                continue
            already_seen.add(key)
        tally["kept"] += 1
        yield text + "\n"

    _emit.tally = tally  # type: ignore[attr-defined]


def dedupe_lines(
    lines: Iterable[str], key_path: str | None = None, skip_bad: bool = False
) -> DedupeResult:
    """Filter an iterable of JSON Lines, keeping first occurrences.

    The returned ``lines`` iterator yields kept lines with a trailing newline.
    Tally fields are filled once the iterator is exhausted.
    """

    tally = {"seen": 0, "kept": 0, "dropped": 0, "bad": 0}
    already_seen: set[str] = set()

    def generate() -> Iterator[str]:
        for lineno, raw in enumerate(lines, start=1):
            text = raw.rstrip("\r\n")
            if not text.strip():
                continue
            tally["seen"] += 1
            try:
                record = json.loads(text)
            except json.JSONDecodeError as exc:
                if not skip_bad:
                    raise MalformedLine(lineno, f"invalid JSON ({exc.msg})") from exc
                tally["bad"] += 1
                tally["kept"] += 1
                yield text + "\n"
                continue

            found, key = _fingerprint(record, key_path)
            if found and key in already_seen:
                tally["dropped"] += 1
                continue
            if found:
                already_seen.add(key)
            tally["kept"] += 1
            yield text + "\n"

    stream = generate()
    return _ResultView(tally, stream)  # type: ignore[return-value]


class _ResultView(DedupeResult):
    """DedupeResult whose tallies update as the line iterator runs."""

    def __init__(self, tally: dict[str, int], stream: Iterator[str]) -> None:
        object.__setattr__(self, "_tally", tally)
        super().__init__(0, 0, 0, 0, stream)

    @property
    def seen(self) -> int:  # type: ignore[override]
        return self._tally["seen"]

    @property
    def kept(self) -> int:  # type: ignore[override]
        return self._tally["kept"]

    @property
    def dropped(self) -> int:  # type: ignore[override]
        return self._tally["dropped"]

    @property
    def bad(self) -> int:  # type: ignore[override]
        return self._tally["bad"]
