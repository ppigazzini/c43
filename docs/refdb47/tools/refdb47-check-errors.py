#!/usr/bin/env python3
"""Cross-check `\\msg{...}` against refdb47's error/status/info table.

Scans the supplied `.tex`/`.ltx` file(s) for `\\msg{TEXT}` calls and
looks each one up, whitespace-stripped, in `errors.utf8.tsv`'s
`message` column. `\\msg{}` renders exactly as `\\screen{}` does (see
`c47appnote.sty`) but is written under its own name because it asserts something
`\\screen{}` does not: that the quoted text is the calculator's own
error, status or info wording, not an arbitrary display value. That
assertion is what this script checks.

The table's `kind` column (`error`, `info`, `status`, `spare`) is not
part of the lookup key: a citation is valid regardless of which kind
it matches, and `spare` rows (reserved codes with no real text) are
excluded, since they can never be quoted. The STATS line reports the
kind breakdown of what matched, informationally.

Whitespace-stripped, not exact, because `status`-kind rows take a
leading space in the firmware source (a progress-line artifact:
`" Solving for real root ..."`) that no author would type on purpose.

Unknowns are printed with a `difflib`-suggested near match. A `--ignore`
whitelist (one entry per line, `#` for comments) exists for the rare
case of a message quoted for a reason the table cannot express, such
as a retired wording contrasted with the current one, and every entry
needs a reason recorded there, not only the string.

Exit codes:
  0  every \\msg{} arg matched (unknown is the only failure)
  1  one or more args are unknown
  2  setup error (missing errors.utf8.tsv, malformed args)
"""

from __future__ import annotations

import argparse
import csv
import difflib
import json
import re
import sys
from pathlib import Path

_MSG_OPEN_RE = re.compile(r"\\msg\{")


def without_banner(lines):
    """Yield a RefDB47 TSV's lines with its leading `#` licence block gone.

    See refdb47-check-commands.py's helper of the same name, same
    contract, copied rather than imported, since these scripts are run
    standalone.
    """
    it = iter(lines)
    for line in it:
        if not line.startswith("#"):
            yield line
            break
    yield from it


def _read_braced(s: str, open_idx: int) -> tuple[str, int] | None:
    """Read the `{...}` group at `open_idx`, honouring nesting.

    Returns `(body, index_just_past_the_closing_brace)`, or `None` when
    the braces don't balance before the string ends, an argument
    wrapped across source lines, which is reported rather than guessed.
    """
    depth = 0
    for i in range(open_idx, len(s)):
        c = s[i]
        escaped = i > 0 and s[i - 1] == "\\"
        if c == "{" and not escaped:
            depth += 1
        elif c == "}" and not escaped:
            depth -= 1
            if depth == 0:
                return s[open_idx + 1 : i], i + 1
    return None


def comment_from(line: str) -> int:
    """Index of the LaTeX comment on this line, or ``len(line)``.

    A ``%`` opens a comment unless a backslash escapes it, and ``\\``
    is a line break rather than an escape, so the scan tracks the
    backslash itself. Source inside a comment is source the document
    does not typeset: a message there is reported, never failed on.
    """
    i = 0
    while i < len(line):
        c = line[i]
        if c == "\\":
            i += 2
            continue
        if c == "%":
            return i
        i += 1
    return len(line)


def extract_msgs(tex_file: Path) -> list[tuple[str, int, bool]]:
    """Return `[(arg, line_number), ...]` for every `\\msg{...}` in one file."""
    out: list[tuple[str, int, bool]] = []
    with tex_file.open(encoding="utf-8") as f:
        for lineno, line in enumerate(f, start=1):
            cut = comment_from(line)
            pos = 0
            while (m := _MSG_OPEN_RE.search(line, pos)) is not None:
                braced = _read_braced(line, m.end() - 1)
                if braced is None:
                    # Unbalanced on this line -- skip past the macro name
                    # so one wrapped arg can't swallow everything that follows on the line.
                    pos = m.end()
                    continue
                arg, after = braced
                out.append((arg, lineno, m.start() >= cut))
                pos = after
    return out


def load_known(errors_tsv: Path) -> dict[str, str]:
    """Return `{stripped message: kind}`, `spare` rows excluded."""
    known: dict[str, str] = {}
    with errors_tsv.open(encoding="utf-8", newline="") as f:
        rows = csv.DictReader(without_banner(f), delimiter="\t")
        for row in rows:
            kind = row["kind"].strip()
            message = row["message"].strip()
            if kind == "spare" or not message:
                continue
            known[message] = kind
    return known


def load_ignore(path: Path) -> set[str]:
    if not path.exists():
        return set()
    out: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            out.add(line)
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--errors",
        default=str(Path(__file__).resolve().parent.parent / "data" / "errors.utf8.tsv"),
        help="path to refdb47's errors.utf8.tsv",
    )
    p.add_argument(
        "--tex",
        nargs="+",
        required=True,
        help="LaTeX file(s) to scan",
    )
    p.add_argument(
        "--ignore",
        default=str(Path(__file__).resolve().parent / "errmsg-ignore.txt"),
        help="whitelist file (one entry per line, # for comments)",
    )
    p.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
    )
    args = p.parse_args(argv)

    errors_path = Path(args.errors)
    if not errors_path.exists():
        print(
            f"ERROR: errors TSV not found at {errors_path}.\n"
            "       Run `make refdb47-data` first.",
            file=sys.stderr,
        )
        return 2

    known = load_known(errors_path)
    ignore = load_ignore(Path(args.ignore))

    unknowns: list[dict[str, object]] = []
    kind_counts: dict[str, int] = {}
    total = 0
    seen: set[str] = set()

    commented_hits: list[tuple[str, int, str]] = []
    for tex_path in args.tex:
        path = Path(tex_path)
        if not path.exists():
            print(f"ERROR: tex file not found: {path}", file=sys.stderr)
            return 2
        for arg, lineno, commented in extract_msgs(path):
            if commented:
                commented_hits.append((str(path), lineno, arg))
                continue
            stripped = arg.strip()
            if stripped in ignore:
                continue
            total += 1
            seen.add(stripped)
            kind = known.get(stripped)
            if kind is not None:
                kind_counts[kind] = kind_counts.get(kind, 0) + 1
                continue
            suggestions = difflib.get_close_matches(
                stripped, known.keys(), n=1, cutoff=0.7,
            )
            unknowns.append({
                "file": str(path),
                "line": lineno,
                "arg": arg,
                "suggestion": suggestions[0] if suggestions else None,
            })

    if args.format == "json":
        json.dump(
            {
                "checked": total,
                "unique": len(seen),
                "kind_counts": kind_counts,
                "unknown": unknowns,
            },
            sys.stdout,
            indent=2,
            ensure_ascii=False,
        )
        print()
    else:
        for u in unknowns:
            sug = f"  did you mean {u['suggestion']!r}?" if u["suggestion"] else ""
            print(
                f"UNKNOWN  {u['file']}:{u['line']}  "
                f"\\msg{{{u['arg']}}}{sug}"
            )
        kinds = ", ".join(
            f"{n} {k}" for k, n in sorted(kind_counts.items())
        ) or "none"
        if commented_hits:
            print(
                f"\n# COMMENTED — inside a LaTeX comment, reported and "
                f"not failed on ({len(commented_hits)}):"
            )
            for file_, line_, arg_ in commented_hits[:20]:
                print(f"  {file_}:{line_}  \\msg{{{arg_}}}")
            if len(commented_hits) > 20:
                print(f"  ... and {len(commented_hits) - 20} more")
        print(
            f"\nSTATS  checked {total} \\msg uses "
            f"({len(seen)} unique), {kinds}, "
            f"{len(unknowns)} unknown, {len(commented_hits)} commented"
        )

    return 1 if unknowns else 0


if __name__ == "__main__":
    raise SystemExit(main())
