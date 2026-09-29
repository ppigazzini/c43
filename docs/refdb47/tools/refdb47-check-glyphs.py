#!/usr/bin/env python3
"""Refuse a substitute for a glyph that only the calculator font paints.

`c47glyphs.sty` routes a codepoint either to the calculator's own font,
through `\\rsym`, or to a maths command through `\\ensuremath`. The second
is a substitution, and for some codepoints a substitution is wrong however
close it looks: the firmware stores U+2138 for the time-type marker and
the decode is correct, but only the C47 font paints a T there. Every
other font paints the dalet Unicode names the slot.

rejig keeps that list, refdb47 carries it on each glyph row, and
`fonts.utf8.tsv` exports it as `c47_paints` / `unicode_names`. This
checker reads both files and fails when a routed codepoint with those
columns set is sent anywhere but the calculator font.

It exists because the rule is not one a person can be relied on to
remember. It was written down twice and broken twice in one day.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_ROUTE_RE = re.compile(r"\\newunicodechar\{(.)\}\{(\\[A-Za-z@]+)")


def glyph_facts(tsv: Path) -> dict[int, tuple[str, str]]:
    """codepoint -> (what the C47 paints, what Unicode names the slot)."""
    out: dict[int, tuple[str, str]] = {}
    with tsv.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(
                (ln for ln in f if not ln.startswith("#")), delimiter="\t"):
            paints, names = row.get("c47_paints"), row.get("unicode_names")
            glyph = row.get("utf8") or ""
            if paints and names and len(glyph) == 1:
                out[ord(glyph)] = (paints, names)
    return out


def routes(sty: Path) -> list[tuple[int, str, int]]:
    """(codepoint, the macro it is routed to, line number)."""
    found = []
    for n, line in enumerate(sty.read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith("%"):
            continue
        for m in _ROUTE_RE.finditer(line):
            found.append((ord(m.group(1)), m.group(2), n))
    return found


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fonts", default=str(_HERE.parent / "data" / "fonts.utf8.tsv"))
    ap.add_argument("--sty", default=str(_HERE.parents[1] / "styles" / "c47glyphs.sty"))
    ap.add_argument("--ignore", default=str(_HERE / "glyph-ignore.txt"))
    args = ap.parse_args(argv)

    facts = glyph_facts(Path(args.fonts))
    ignore = set()
    p = Path(args.ignore)
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("U+"):
                ignore.add(int(line[2:], 16))
    bad, checked, device, waived = [], 0, 0, 0
    for cp, macro, line in routes(Path(args.sty)):
        checked += 1
        if macro in (r"\rsym", r"\rsymN", r"\rsymT", r"\fontspec"):
            device += 1
            continue
        if cp in facts:
            if cp in ignore:
                waived += 1
                continue
            bad.append((cp, macro, line, facts[cp]))

    if bad:
        print(f"# GLYPH-SUBSTITUTED — the C47 paints these differently ({len(bad)}):")
        for cp, macro, line, (paints, names) in bad:
            print(f"  c47glyphs.sty:{line}  U+{cp:04X} {chr(cp)} -> {macro}")
            print(f"      the C47 paints {paints!r}, Unicode names the slot"
                  f" {names!r}; only the calculator font is right here")
        print()
    print(f"STATS  checked {checked} routed codepoints, {device} to the "
          f"calculator font, {waived} waived, {len(bad)} substituted where "
          f"no substitute exists")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
