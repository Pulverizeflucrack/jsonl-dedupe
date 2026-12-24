"""Command line entry point for streaming JSON Lines deduplication."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import IO, Sequence

from dedupe import MalformedLine, dedupe_lines


EXIT_OK = 0
EXIT_BAD_INPUT = 1
EXIT_IO = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jsonl_dedupe.py",
        description="Drop duplicate records from a JSON Lines stream.",
    )
    parser.add_argument(
        "--input",
        dest="input",
        default="-",
        help="file to read, or '-' for stdin (default)",
    )
    parser.add_argument(
        "--output",
        dest="output",
        default=None,
        help="file to write kept records to (default: stdout)",
    )
    parser.add_argument(
        "--key",
        dest="key",
        default=None,
        help="dot-separated field path to dedupe on, e.g. user.email",
    )
    parser.add_argument(
        "--stats",
        dest="stats",
        default=None,
        help="write the summary line to this path instead of stdout",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="skip the summary line",
    )
    parser.add_argument(
        "--skip-bad",
        action="store_true",
        help="pass malformed lines through instead of failing",
    )
    return parser


def _open_input(path: str) -> IO[str]:
    if path == "-":
        return sys.stdin
    return Path(path).open("r", encoding="utf-8", newline="")


def _open_output(path: str | None) -> IO[str]:
    if path is None:
        return sys.stdout
    return Path(path).open("w", encoding="utf-8", newline="")


def _open_stats(path: str | None) -> IO[str]:
    if path is None:
        return sys.stdout
    if path == "-":
        return sys.stdout
    return Path(path).open("w", encoding="utf-8", newline="")


def _format_stats(result, skip_bad: bool) -> str:
    parts = [
        f"seen={result.seen}",
        f"kept={result.kept}",
        f"dropped={result.dropped}",
    ]
    if skip_bad:
        parts.append(f"bad={result.bad}")
    return " ".join(parts)


