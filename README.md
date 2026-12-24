# jsonl-dedupe

Remove repeated records from a JSON Lines stream while keeping the first occurrence of each one. Useful for cleaning up exported logs, event dumps or any file that may have been appended to twice. Reads from a file or stdin, writes kept lines to a file or stdout, and prints counts of what it saw, kept and dropped.

Requires Python 3.12. Standard library only.

## Quickstart

Create `events.jsonl`:

```text
{"user": "ada", "action": "login"}
{"user": "grace", "action": "login"}
{"user": "ada", "action": "login"}
{"user": "linus", "action": "logout"}
```

Run:

```text
python jsonl_dedupe.py --input events.jsonl
```

Output:

```text
{"user": "ada", "action": "login"}
{"user": "grace", "action": "login"}
{"user": "linus", "action": "logout"}
seen=4 kept=3 dropped=1
```

## Options

- `--input PATH` — file to read. Defaults to `-`, which reads stdin.
- `--output PATH` — file for kept records. Defaults to stdout.
- `--key PATH` — dedupe on the value at a dot-separated path instead of the whole record, for example `user` or `user.email`. Records where the path does not resolve are always kept.
- `--stats PATH` — write the summary line to this file instead of stdout. `-` means stdout.
- `--quiet` — do not write the summary line.
- `--skip-bad` — pass lines that are not valid JSON through unchanged instead of aborting. When set, the summary also includes `bad=<count>`.

## Comparison rules

Without `--key`, two lines are duplicates when their parsed JSON values are equal, regardless of key order or whitespace. With `--key`, only the value at that path is compared, serialized canonically, so `1` and `"1"` remain distinct.

## Limits and errors

The canonical form of each kept record is stored in memory, so memory use grows with the number of distinct records rather than the file size.

Blank lines are ignored and not counted. A line that fails to parse raises an error naming the line number on stderr and exits with status `1`, unless `--skip-bad` is given; such lines are then counted in `bad`, passed through unchanged, and included in `kept`. Input or output paths that cannot be opened exit with status `2`.

Input order is never changed; the first occurrence of each record is kept.

<!-- updated: 2026-12-24 -->
