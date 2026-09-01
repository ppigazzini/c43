#!/usr/bin/env python3
"""Check that every `tex/programs/NAME/trace.tex` agrees with its
`program.tex`, op for op.

A trace is rendered beside the program it traces, and its first column
IS the program -- that is the whole point of the `;` in the stack
column: `pdftotext -raw` flattens each table row into one line, rejig
skips from the `;` to end of line, and what comes back out is a valid
listing.  So the trace is a copy of the program that a reader will type
in, and nothing else stops the two drifting apart.

This does.  It compares the op sequence of the trace's first column
against `program.tex`, ignoring `;` comment rows (the trace carries its
stack in columns instead) and `\rpntab` indentation.

It also enforces one authoring rule on every trace, inline ones in the
chapters included: **the first row must not begin with a multi-digit
integer.**  rejig decides once per block, from its first op line,
whether a listing carries Klemm step numbers -- and if that line opens
with a 2+ digit integer it says yes and strips the leading number from
*every* row.  The listing still parses and still exits 0; it has just
quietly lost a literal from each line, which is the worst way for this
to fail.  A first row starting with an op, a single digit or a decimal
is safe, and so is any program trace, which starts with `LBL`.

Exit codes:
  0  every trace agrees with its program and every first row is safe
  1  one or more traces have drifted, or open with a multi-digit integer
  2  setup error
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

# `\rpntab` is indentation, `\\` is the row/line terminator, and a
# trailing `%` guards the newline after the last row.
_STRIP = re.compile(r"\\rpntab\s*|\\\\\s*%?\s*$")


def ops_from_program(path: Path) -> list[str]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = _STRIP.sub("", line).strip()
        if not line or line.startswith("%") or line.startswith(";"):
            continue
        out.append(line)
    return out


def ops_from_trace(path: Path) -> list[str]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("%"):
            continue
        first = line.split("&", 1)[0]
        first = _STRIP.sub("", first).strip()
        if first:
            out.append(first)
    return out


_FIRST_ROW_BAD = re.compile(r"^[0-9]{2,}(\s|$)")
_TRACE_ENV = re.compile(
    r"\\begin\{rpntrace\}(?:\[[^\]]*\])?\{[^}]*\}(.*?)\\end\{rpntrace\}", re.S)


def first_row(body: str) -> str | None:
    """The first non-comment, non-blank input cell of a trace body."""
    for line in body.splitlines():
        if not line.strip() or line.lstrip().startswith("%"):
            continue
        return line.split("&", 1)[0].strip()
    return None


def check_first_rows(tex_dir: Path) -> int:
    """Flag any trace whose first row would put rejig into step-number mode."""
    bad = 0
    for path in sorted(tex_dir.glob("*.tex")):
        for m in _TRACE_ENV.finditer(path.read_text(encoding="utf-8")):
            row = first_row(m.group(1))
            if row and _FIRST_ROW_BAD.match(row):
                line = path.read_text(encoding="utf-8").count(
                    "\n", 0, m.start()) + 1
                print("FAIL   %s:%d  trace opens with %r -- rejig will read it"
                      " as a step number and strip the leading literal from"
                      " every row" % (path.name, line, row))
                bad += 1
    for d in sorted(tex_dir.glob("programs/*/trace.tex")):
        row = first_row(d.read_text(encoding="utf-8"))
        if row and _FIRST_ROW_BAD.match(row):
            print("FAIL   %s opens with %r" % (d, row))
            bad += 1
    return bad


def main(argv: list[str] | None = None) -> int:
    root = Path(argv[0]) if argv else Path("tex/programs")
    if not root.is_dir():
        print("ERROR  no such directory: %s" % root, file=sys.stderr)
        return 2

    traced = sorted(p.parent for p in root.glob("*/trace.tex"))
    if not traced:
        print("STATS  no traces to check under %s" % root)
        return 0

    bad = 0
    for d in traced:
        prog = d / "program.tex"
        if not prog.exists():
            print("FAIL   %s has a trace but no program.tex" % d.name)
            bad += 1
            continue
        want, got = ops_from_program(prog), ops_from_trace(d / "trace.tex")
        if want == got:
            print("OK     %-10s %2d ops match program.tex" % (d.name, len(want)))
            continue
        bad += 1
        print("FAIL   %s: trace.tex has drifted from program.tex" % d.name)
        for i in range(max(len(want), len(got))):
            w = want[i] if i < len(want) else "<missing>"
            g = got[i] if i < len(got) else "<missing>"
            if w != g:
                print("         step %02d  program.tex: %-24s trace.tex: %s"
                      % (i + 1, w, g))

    bad += check_first_rows(root.parent)

    print("\nSTATS  %d program trace%s checked, %d problem%s"
          % (len(traced), "" if len(traced) == 1 else "s",
             bad, "" if bad == 1 else "s"))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
