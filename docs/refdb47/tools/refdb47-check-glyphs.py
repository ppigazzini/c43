#!/usr/bin/env python3
"""Refuse a substitute for a glyph that only the calculator font paints.

The firmware stores U+2138 for the time-type marker and the decode is
correct, but only the C47 font paints a T there. Every other font paints
the dalet Unicode names the slot. rejig keeps the list of such
codepoints, refdb47 stores it on each glyph row, and `fonts.utf8.tsv`
exports it as `c47_paints` / `unicode_names`.

`c47glyphs.sty` reaches the calculator's glyphs two ways, and this
checker follows both:

* A fallback chain, `luaotfload.add_fallback("name", {...})`: a codepoint
  the face lacks is drawn by the first font of the chain that has it.
  For each chain that contains a calculator font, prefixed by the
  calculator face that declares it, the checker looks up every font's
  character table with `otfinfo -u` and fails when a codepoint the
  manual uses comes from another font first. A chain without a
  calculator font, such as the one behind \\uglyph, sets Unicode shapes
  on purpose and is left alone, as are the codepoints inside \\uglyph.
* A `\\newunicodechar` route: it fails unless it ends in a calculator
  face.
* A `\\newfontalt{c}{replacement}` route, and `\\newfontsub` and
  `\\newfontsup`, which are built on it: the face in use prints c when it
  has it, otherwise the replacement. `\\iffontchar` asks the face itself,
  not its fallback chain, so for such a codepoint the replacement wins
  over the chain, and the chain is not checked for it. The route passes:
  it either prints from a calculator face or builds the glyph on purpose
  for this slot (ℸ as a blackboard T, the subscript α from an α). What it
  builds is a design decision of that file, not something this checker
  can measure; it only counts them.

`otfinfo` (LCDF typetools) and `luaotfload-tool` come with TeX Live;
the second resolves a `name:` entry to the file LuaLaTeX would load.

It exists because the rule is not one a person can be relied on to
remember. It was written down twice and broken twice in one day.
"""
from __future__ import annotations

import argparse
import csv
import re
import subprocess
import sys
from functools import cache
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_FONT_DIR = _HERE.parents[2] / "res" / "fonts"
_ROUTE_RE = re.compile(r"\\newunicodechar\{(.)\}\{(\\[A-Za-z@]+)")
_CHAIN_RE = re.compile(
    r'luaotfload\.add_fallback\("([^"]+)",\s*\{(.*?)\}\)', re.DOTALL)
_ENTRY_RE = re.compile(r'"([^"]*)"')
_FACE_RE = re.compile(
    r"\\newfontface\\([A-Za-z@]+)\{([^}]+)\}\[(.*?)\]", re.DOTALL)
_FEATURE_RE = re.compile(
    r"(?:(Upright|Bold|Italic|BoldItalic)Features=\{)?RawFeature=\{fallback=(\w+)\}")
_UGLYPH_RE = re.compile(r"\\uglyph\{[^{}]*\}")
_ALT_RE = re.compile(r"\\newfont(alt|sub|sup)\{(.)\}\{")
_MACRO_RE = re.compile(r"\\[A-Za-z@]+")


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


def _uncommented(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*", "", ln) for ln in text.splitlines())


def routes(sty: Path) -> list[tuple[int, str, int]]:
    """(codepoint, the macro it is routed to, line number)."""
    found = []
    for n, line in enumerate(sty.read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith("%"):
            continue
        for m in _ROUTE_RE.finditer(line):
            found.append((ord(m.group(1)), m.group(2), n))
    return found


def alt_routes(sty: Path) -> list[tuple[int, str, list[str], int]]:
    """(codepoint, kind, the macros its replacement uses, line number) per \\newfontalt route."""
    text = sty.read_text(encoding="utf-8")
    lines = text.splitlines()
    found = []
    for m in _ALT_RE.finditer(text):
        line = text.count("\n", 0, m.start()) + 1
        if lines[line - 1].lstrip().startswith("%"):
            continue
        depth, i = 1, m.end()
        while i < len(text) and depth:            # the replacement, braces balanced
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
        found.append((ord(m.group(2)), m.group(1), _MACRO_RE.findall(text[m.end():i - 1]), line))
    return found


def font_file(entry: str) -> str | None:
    """A fallback entry or a face's file as a path, or None."""
    spec = entry.split(":mode=")[0].split(";")[0]
    if spec.startswith("[") and "]" in spec:
        name = spec[1:spec.index("]")].split()[-1].rsplit("/", 1)[-1]
        return str(_FONT_DIR / name)
    if spec.startswith("name:"):
        return _find_name(spec[5:].split(":")[0])
    if spec.startswith("file:"):
        spec = spec[5:]
    spec = spec.rstrip(":")
    if spec.startswith("C47__"):
        return str(_FONT_DIR / spec)
    return _kpse(spec)


@cache
def _find_name(name: str) -> str | None:
    out = subprocess.run(["luaotfload-tool", f"--find={name}"],
                         capture_output=True, text=True).stdout
    m = re.search(r'Resolved file name "([^"]+)"', out)
    return m.group(1) if m else None


@cache
def _kpse(name: str) -> str | None:
    out = subprocess.run(["kpsewhich", name], capture_output=True, text=True)
    return out.stdout.strip() or None


@cache
def cmap(path: str) -> frozenset[int]:
    out = subprocess.run(["otfinfo", "-u", path], capture_output=True,
                         text=True).stdout
    cps = set()
    for line in out.splitlines():
        tok = line.split(maxsplit=1)[0] if line.strip() else ""
        m = re.fullmatch(r"uni([0-9A-F]{4})|u([0-9A-F]{4,6})", tok)
        if m:
            cps.add(int(m.group(1) or m.group(2), 16))
    return frozenset(cps)


def is_calculator(path: str | None) -> bool:
    return bool(path) and Path(path).name.startswith("C47__")


def chains(sty: str) -> list[tuple[str, list[str]]]:
    """(label, font files in order) for every chain with a calculator font."""
    declared = {m.group(1): [font_file(e) for e in _ENTRY_RE.findall(m.group(2))]
                for m in _CHAIN_RE.finditer(sty)}
    used = set()
    out = []
    for m in _FACE_RE.finditer(sty):
        for fb in _FEATURE_RE.finditer(m.group(3)):
            if fb.group(2) not in declared:
                continue
            used.add(fb.group(2))
            shape = (fb.group(1) or "Upright").lower()
            label = f"\\{m.group(1)}" + ("" if shape == "upright" else f" {shape}")
            out.append((label, [font_file(m.group(2))] + declared[fb.group(2)]))
    for name, files in declared.items():
        if name not in used:
            out.append((name, files))
    return [(label, files) for label, files in out
            if any(is_calculator(f) for f in files)]


def used_codepoints(tex: list[Path]) -> dict[int, str]:
    """codepoint -> first place a source uses it, \\uglyph arguments aside."""
    out: dict[int, str] = {}
    for path in tex:
        for n, line in enumerate(
                _uncommented(path.read_text(encoding="utf-8")).splitlines(), 1):
            for ch in _UGLYPH_RE.sub("", line):
                out.setdefault(ord(ch), f"{path.name}:{n}")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fonts", default=str(_HERE.parent / "data" / "fonts.utf8.tsv"))
    ap.add_argument("--sty", default=str(_HERE.parents[1] / "styles" / "c47glyphs.sty"))
    ap.add_argument("--ignore", default=str(_HERE / "glyph-ignore.txt"))
    ap.add_argument("--tex", nargs="*", default=[],
                    help="sources whose codepoints the fallback chains must draw")
    args = ap.parse_args(argv)

    facts = glyph_facts(Path(args.fonts))
    ignore = set()
    p = Path(args.ignore)
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("U+"):
                ignore.add(int(line[2:], 16))
    sty_text = _uncommented(Path(args.sty).read_text(encoding="utf-8"))
    calc_faces = {r"\rsym", r"\rsymN", r"\rsymT", r"\fontspec"} | {
        f"\\{m.group(1)}" for m in _FACE_RE.finditer(sty_text)
        if is_calculator(font_file(m.group(2)))}

    bad, checked, device, waived = [], 0, 0, 0
    for cp, macro, line in routes(Path(args.sty)):
        checked += 1
        if macro in calc_faces:
            device += 1
            continue
        if cp in facts:
            if cp in ignore:
                waived += 1
                continue
            bad.append((cp, f"c47glyphs.sty:{line}", macro, facts[cp]))

    alt_routed, built = set(), 0
    for cp, kind, macros, line in alt_routes(Path(args.sty)):
        checked += 1
        alt_routed.add(cp)
        if kind == "alt" and any(mc in calc_faces for mc in macros):
            device += 1
        elif cp in facts:
            built += 1                     # built on purpose for this slot, not a stray Unicode shape

    used = used_codepoints([Path(t) for t in args.tex])
    want = sorted(cp for cp in facts if cp in used and cp not in alt_routed)
    fb_checked = 0
    substitutes: dict[int, list[str]] = {}
    for label, files in chains(sty_text):
        if any(not f or not Path(f).exists() for f in files):
            print(f"ERROR: chain {label}: font not found", file=sys.stderr)
            return 2
        for cp in want:
            first = next((f for f in files if cp in cmap(f)), None)
            if first is None:
                continue
            fb_checked += 1
            if not is_calculator(first):
                substitutes.setdefault(cp, []).append(
                    f"{label} ({Path(first).name})")
    fb_bad = []
    for cp, faces in substitutes.items():
        if cp in ignore:
            waived += 1
            continue
        fb_bad.append((cp, used[cp], "from " + ", ".join(faces), facts[cp]))

    found = bad + fb_bad
    if found:
        print(f"# GLYPH-SUBSTITUTED: the C47 paints these differently ({len(found)}):")
        for cp, where, how, (paints, names) in found:
            print(f"  {where}  U+{cp:04X} {chr(cp)} -> {how}")
            print(f"      the C47 paints {paints!r}, Unicode names the slot"
                  f" {names!r}; only the calculator font is right here")
        print()
    print(f"STATS  checked {checked} routed codepoints, {device} to the "
          f"calculator font, {built} built in c47glyphs.sty; {len(want)} codepoints the sources use, "
          f"{fb_checked} times through a fallback chain; {waived} waived, "
          f"{len(found)} substituted where no substitute exists")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
