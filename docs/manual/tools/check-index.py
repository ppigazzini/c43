#!/usr/bin/env python3
"""Check the index file a build hands to makeindex, and what it reports.

Runs after a build, on `tex/commands.idx` and `tex/commands.ilg`.

Two failures hide here, and neither one names itself in the LaTeX log.

**A rejected entry.** makeindex reserves four characters: `@` separates a
sort key from the text to print, `!` opens a sub-entry, `|` starts the
page encapsulation and `"` quotes the next character. An entry holding a
second unquoted `@` is dropped, and the only report is a line in
`commands.ilg`, which nothing else reads. The command goes missing from
the index and the build stays green.

**A cut entry.** One unquoted `@` is the normal sort-key syntax, so an
entry with exactly one is accepted -- even where nobody wrote it. Every
amsmath operator expands to an internal name ending in `@`:

    \\cmd{$\\int$AREA}  ->  \\indexentry{$\\DOTSI \\intop \\ilimits@ $AREA|hyperpage}

makeindex takes `$\\DOTSI \\intop \\ilimits` as the sort key and ` $AREA`
as the text, and writes that half into `commands.ind` with one `$` and
no partner. The next LaTeX run stops on it with `Missing $ inserted`,
`commands.ilg` is clean, and latexmk reports only "lualatex: gave an
error in previous invocation of latexmk". The real message sits in
`C47_R47_calc.log`, past 3600 lines of font paths.

Both are found here by reading the `.idx` the way makeindex reads it:
`\\` escapes the next character, `"` quotes it, and the rest is split on
the unquoted metacharacters. An entry whose halves hold an odd number of
maths shifts cannot typeset, whoever wrote it.

Exit codes:
  0  every entry is well formed and makeindex rejected none
  1  at least one entry is broken or was rejected
  2  the .idx or .ilg is missing (build first)
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

_ENTRY_RE = re.compile(r"\\indexentry\{(?P<key>.*)\}\{(?P<page>[^{}]*)\}\s*$")
_REJECTED_RE = re.compile(r"\((?P<accepted>\d+) entries accepted, (?P<rejected>\d+) rejected\)")
_ILG_ERROR_RE = re.compile(r"^!! (?P<what>.*)$")
# An amsmath operator expands to an internal control sequence whose name
# ends in `@`. Naming it back is the whole diagnosis, so the mapping is
# spelled out rather than guessed at from the internal name.
_INTERNALS = {
    r"\sum@": r"\sum", r"\prod@": r"\prod", r"\coprod@": r"\coprod",
    r"\ilimits@": r"\int", r"\slimits@": r"\sum or \prod",
    r"\intop": r"\int", r"\ointop": r"\oint",
}


def split_unquoted(text: str, sep: str) -> list[str]:
    """Split on ``sep`` the way makeindex does.

    ``\\`` escapes the next character and ``"`` quotes it, so neither a
    ``\\@`` nor a ``"@`` separates anything.
    """
    parts, cur, i = [], "", 0
    while i < len(text):
        c = text[i]
        if c in ('"', "\\") and i + 1 < len(text):
            cur += text[i:i + 2]
            i += 2
            continue
        if c == sep:
            parts.append(cur)
            cur = ""
            i += 1
            continue
        cur += c
        i += 1
    parts.append(cur)
    return parts


def maths_shifts(text: str) -> int:
    """Count the ``$`` that open or close maths, ignoring ``\\$``."""
    n, i = 0, 0
    while i < len(text):
        if text[i] == "\\" and i + 1 < len(text):
            i += 2
            continue
        if text[i] == "$":
            n += 1
        i += 1
    return n


def culprit(key: str) -> str | None:
    """Name the macro behind an `@` nobody typed."""
    for internal, user in _INTERNALS.items():
        if internal in key:
            return user
    m = re.search(r"\\[A-Za-z]+@", key)
    return m.group(0) if m else None


def check_idx(idx: Path) -> list[dict]:
    findings: list[dict] = []
    seen: set[str] = set()
    for lineno, line in enumerate(idx.read_text(encoding="utf-8").splitlines(), 1):
        m = _ENTRY_RE.match(line.strip())
        if not m:
            continue
        key, page = m.group("key"), m.group("page")
        body = split_unquoted(key, "|")[0]
        fields = split_unquoted(body, "@")
        problems: list[str] = []
        if len(fields) > 2:
            problems.append(
                f"{len(fields) - 1} unquoted @, so makeindex drops the entry"
            )
        for field in fields:
            for level in split_unquoted(field, "!"):
                if maths_shifts(level) % 2:
                    problems.append(
                        f"{level.strip()!r} is half a maths group, so "
                        "commands.ind cannot typeset"
                    )
        if not problems or key in seen:
            continue
        seen.add(key)
        findings.append({
            "line": lineno, "page": page, "key": key,
            "problems": problems, "culprit": culprit(key),
        })
    return findings


def check_ilg(ilg: Path) -> tuple[int, int, list[str]]:
    """Return ``(accepted, rejected, messages)`` from the makeindex log."""
    accepted = rejected = 0
    messages: list[str] = []
    for line in ilg.read_text(encoding="utf-8").splitlines():
        m = _REJECTED_RE.search(line)
        if m:
            accepted = int(m.group("accepted"))
            rejected = int(m.group("rejected"))
        m = _ILG_ERROR_RE.match(line.strip())
        if m:
            messages.append(m.group("what"))
        elif line.strip().startswith("--") and messages:
            # makeindex prints its reason on the line below the `!!`.
            messages[-1] += " " + line.strip().lstrip("- ")
    return accepted, rejected, messages


def main(argv: list[str] | None = None) -> int:
    here = Path(__file__).resolve().parent
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument(
        "--idx",
        default=str(here.parent / "tex" / "commands.idx"),
        help="the .idx a build wrote (default: the manual's commands.idx)",
    )
    p.add_argument(
        "--ilg",
        default=None,
        help="the makeindex transcript (default: the .idx with .ilg instead)",
    )
    args = p.parse_args(argv)

    idx = Path(args.idx)
    ilg = Path(args.ilg) if args.ilg else idx.with_suffix(".ilg")
    if not idx.exists():
        print(
            f"ERROR: {idx} not found. Build the document first (`make pdf`).",
            file=sys.stderr,
        )
        return 2

    findings = check_idx(idx)
    accepted = rejected = 0
    messages: list[str] = []
    if ilg.exists():
        accepted, rejected, messages = check_ilg(ilg)
    else:
        print(f"note: {ilg} not found, checking the .idx only")

    for f in findings:
        hint = (
            f"\n            {f['culprit']} expands to an internal name "
            "containing @. Give the sort key yourself with \\cmdi or "
            "\\cmds, or use \\cmdM, which writes no index entry."
            if f["culprit"] else ""
        )
        print(
            f"BROKEN  {idx.name}:{f['line']} (page {f['page']})  "
            f"{f['key'][:100]}\n"
            + "".join(f"            {p}\n" for p in f["problems"]).rstrip()
            + hint
        )
    for message in messages:
        print(f"REJECTED  {ilg.name}  {message}")

    print(
        f"STATS  {accepted} entries accepted, {rejected} rejected by "
        f"makeindex, {len(findings)} broken in {idx.name}"
    )
    return 1 if (findings or rejected) else 0


if __name__ == "__main__":
    raise SystemExit(main())
