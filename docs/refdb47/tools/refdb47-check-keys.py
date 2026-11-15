#!/usr/bin/env python3
"""Cross-check `\\key{}`, `\\fkey{}`, `\\gkey{}` and `\\lkey{}` legends against refdb47.

`refdb47-check-commands.py` validates command *names*; this validates key
*legends*, which is a different question and was previously unchecked --
which is how `\\fkey{xⅢ}` (a mis-decoded `x²`) and a set of C47-only trig
keys both reached the PDF.

The semantics matter, and are easy to get backwards. `01-introduction.tex`
§1.4 settles it: **the argument is the shifted function** -- the coloured
legend printed above the key -- *not* the key's own label. `\\fkey{i}`
means "press f, then the key whose yellow legend is i". So `\\fkey{X}`
requires X on the f-shifted layer, and X being a *primary* legend is a
mismatch, not a confirmation.

An earlier version of this docstring claimed the opposite -- that the
argument names the base key's primary legend, so a primary hit was
"correct, not a mismatch". That was stale, and the code never agreed
with it. If a WRONGSHIFT finding looks like a false positive, re-read
§1.4 before relaxing the rule: 39 real errors sat behind that
misreading.

Two findings follow:

WRONGSHIFT -- the legend is on this keyboard but on another layer.
Nearly always the manual named the key instead of the shifted function:
`\\fkey{ENTER}` where the R47 prints COMPLEX in yellow above ENTER.

C47ONLY -- the legend is absent from R47 but present on C47/DM42, an
instruction the reader cannot follow on the machine the book is about.
`01-introduction.tex` states the manual is "written primarily from the
R47's perspective".

ALPHA -- the legend is the item of the alpha-mode f or g layer, which
the faceplate does not print: `\\fkey{CASE DN}` where the R47 prints
SST (≡▼) above the key. The `painted` column of keyboard.utf8.tsv
(refdb47, from the key descriptions in gtkGui.c) marks the layers that
are printed. Listed in a section of its own and not failed on, since a
text written for alpha mode may name the key that way.

A legend matching no keyboard at all is reported as UNKNOWN under
`--strict`, which is meant to be usable as a gate. Two things had to
happen before it could be:

* **TeX spellings are normalised to legends.** The manual typesets the
  roll-down key as `R$\\downarrow$`; refdb47 calls it `R↓`. Every such
  legend used to fall through to UNKNOWN, so `--strict` reported 164
  findings, nobody could run it, and real errors hid in the noise --
  `\\gkey{y$^x$}` among them, where `yˣ` is *primary* on the R47. See
  `_TEX_TO_LEGEND` below.
* **Softkeys are recognised structurally.** `F1`..`F6` name menu
  positions, not keyboard items, and are valid under all three macros
  (the three rows of a menu page). They are not in refdb47's keyboard
  table and never will be.

What is left over -- prose placeholders, keys refdb47 does not model --
lives in `tools/key-ignore.txt`, one justified line each. That file is
deliberately separate from `cmd-ignore.txt`: a command name must not be
able to whitelist a key legend, they are different vocabularies.

Exit codes:
  0  no C47-only legends (and, with --strict, no unknown ones)
  1  something to look at
  2  setup error
"""

from __future__ import annotations

import argparse
import importlib.util
import csv
import re
import sys
from pathlib import Path

# A shift followed by a plain key, \fpkey{↓}, or the same after a menu
# name, \atf{F1}, names the key's own label, not a shifted one: f or g
# is pressed first, then the key labelled ↓ or F1. The fourth group
# (fpkey, gpkey, atp, atf, atg) is therefore checked as \key.
_KEY_RE = re.compile(r"\\(?:(key|fkey|gkey|lkey)|(pcmd|fcmdb|gcmdb|fcmd|gcmd|fmenu|gmenu)(i|s)?"
                     r"|(fpkey|gpkey|atp|atf|atg))\{")

# A command or a menu drawn as its key (c47names.sty, c43 !1906) asserts
# the same legend as the key macro it draws with, so it is checked as
# that macro. The i and s forms carry an index key first; the legend is
# their second argument.
_AS_KEY = {"pcmd": "key", "fcmd": "fkey", "gcmd": "gkey",
           "fcmdb": "fkey", "gcmdb": "gkey",
           "fmenu": "fkey", "gmenu": "gkey"}



def without_banner(lines):
    """Yield a RefDB47 TSV's lines with its leading ``#`` licence block gone.

    Every file the exporter writes opens with a `#` block naming the
    licence of its columns: GPL-3.0-only for everything parsed from the
    firmware, GFDL-1.3-or-later for `doc_curated`. RJvM asked for the
    statement to sit in each file rather than in a LICENSE beside them,
    so it cannot be separated from the data, and the cost is this skip.

    Only the leading block goes. A `#` further down is data.
    """
    it = iter(lines)
    for line in it:
        if not line.startswith("#"):
            yield line
            break
    yield from it

def _read_braced(s: str, open_idx: int) -> tuple[str, int] | None:
    """Balanced-brace read, matching refdb47-check-commands.py."""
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


# macro -> the keyboard layers it asserts
# `\key` accepts the alpha and TAM layers too, because the white letter
# labels live on primary_aim and TAM entry is a mode, not a shift.
# `\fkey` and `\gkey` name the orange and blue label printed on the
# faceplate, which is the f_shifted / g_shifted layer only. The alpha
# f and g layers are not printed; a name found there is an ALPHA
# finding (see _ALPHA_LAYER), never a match.
_LAYER = {
    "key":  ("primary", "primary_aim", "primary_tam", "key_lbl_aim"),
    "fkey": ("f_shifted",),
    "gkey": ("g_shifted",),
    # A long press asserts the same legend `\key` does -- it is the same
    # physical key, held rather than tapped. What the hold *reaches* is
    # the long-press cycle (see ch.2), which is a flag setting rather
    # than a legend, so there is nothing extra to validate here.
    "lkey": ("primary", "primary_aim", "primary_tam", "key_lbl_aim"),
}


_ALPHA_LAYER = {"fkey": "f_shifted_aim", "gkey": "g_shifted_aim"}


# TeX spellings of legends that refdb47 stores as Unicode. The manual
# typesets the roll-down key as `R$\downarrow$`; the keyboard table calls
# it `R↓`. Keep this table to *spelling* differences only -- it must never
# become a place to declare that one key means another, which is the
# checker's whole job.
_TEX_TO_LEGEND = {
    r"\leftarrow":        "←",
    r"\rightarrow":       "→",
    r"\uparrow":          "↑",
    r"\downarrow":        "↓",
    r"\rightleftarrows":  "⇄",
    r"\times":            "×",
    r"\div":              "÷",
    r"\Sigma":            "Σ",
    r"\Delta":            "Δ",
    r"\alpha":            "α",
    r"\pi":               "π",
    r"\odot":             "⊚",
    r"\to":               "→",
    r"\#":                "#",
    r"\%":                "%",
}

# Superscripts the manual sets in maths mode. `y$^x$` is the same key as
# refdb47's `yˣ`.
_SUPERSCRIPT = {"x": "ˣ", "2": "²", "y": "ʸ"}

# Whole-legend aliases, applied to the complete argument and never as a
# substring: the manual sets these in plain ASCII, the firmware font uses
# a private glyph. `i` -> `ⅈ` as a substring rule would rewrite every
# legend containing the letter, which is why this matches whole arguments.
_ALIAS = {
    r"\sqrt{}": "√Ϳ",   # R47 prints the root over a placeholder (Greek yot)
    r"\sqrt{x}": "√Ϳ",  # the same key written with an explicit radicand
    "i":        "ⅈ",    # imaginary unit
    "i⊚":       "ⅈ⊚",   # rectangular/polar complex-entry key
    "eˣ":       "ⅇˣ",   # Euler's e is STD_EulerE (U+2147), not ASCII e
    "⏻":        "OFF",  # the R47 bezel prints the power symbol, the item is OFF
}

# The shorthand macros of c47glyphs.sty, `\\swap` for ⇄ or `\\power` for ⏻,
# read from the style itself so a new one needs no change here. The name
# checker takes them the same way; see glyph_shorthands there.
_CHECK_COMMANDS = Path(__file__).resolve().parent / "refdb47-check-commands.py"


def _load_check_commands():
    spec = importlib.util.spec_from_file_location("refdb47_check_commands", _CHECK_COMMANDS)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_CHECK = _load_check_commands()
_SHORTHANDS = _CHECK._SHORTHANDS if _CHECK else {}
# \supc{} and \subc{} write a legend's super- or subscript with the
# calculator's own glyph, \pcmd{x\supc{2}} for the x² key; the name
# checker reads them, and the key is looked up by what they stand for.
_EXPAND_SCRIPTS = _CHECK._expand_scripts if _CHECK else (lambda a: a)
_SHORTHAND_RE = re.compile(r"\{?\\([A-Za-z]+)(?![A-Za-z])\}?")

_SUP_RE = re.compile(r"\^\{?([x2y])\}?")
_TEX_RE = re.compile("|".join(re.escape(k) for k in
                              sorted(_TEX_TO_LEGEND, key=len, reverse=True))
                     + r"(?![A-Za-z])")


# \bm{i} sets the imaginary unit bold. The weight is a typesetting
# choice, the letter is the legend, so the body is what gets looked up.
_BM_RE = re.compile(r"\\bm\{([^{}]*)\}")


# `_\odot` is the subscript sun, STD_SUB_SUN in fonts.h, a glyph of its
# own at U+229A. The full-size ⊙ is STD_SUN at U+2299, a different
# character, so the subscript has to be read as the one the bezel shows.
_SUBSUN_RE = re.compile(r"_\{?\\odot\}?")


def normalise(arg: str) -> str:
    """Rewrite a TeX-typeset legend into the spelling refdb47 uses."""
    arg = _EXPAND_SCRIPTS(arg)
    arg = _SHORTHAND_RE.sub(
        lambda m: _SHORTHANDS.get(m.group(1), m.group(0)), arg)
    arg = _SUBSUN_RE.sub("⊚", arg)
    arg = _BM_RE.sub(lambda m: m.group(1), arg)
    arg = _SUP_RE.sub(lambda m: _SUPERSCRIPT[m.group(1)], arg)
    arg = _TEX_RE.sub(lambda m: _TEX_TO_LEGEND[m.group(0)], arg)
    arg = arg.replace("$", "").strip()
    return _ALIAS.get(arg, arg)


# `F1`..`F6` are softkey positions, not keyboard items, and `Fn` is any one
# of them. All three macros
# take them -- `\fkey{F3}` is the f-shifted row of the open menu -- and
# refdb47's keyboard table does not model them.
_SOFTKEY_RE = re.compile(r"^F[1-6n]$")


def legends(kbd_tsv: Path) -> dict[tuple[str, str], set[str]]:
    """(family, layer) -> set of legends on that layer.

    A layer's legends are its item names, and for a painted row also the
    text the faceplate prints, `⇌⭣` beside SST."""
    out: dict[tuple[str, str], set[str]] = {}
    with kbd_tsv.open(encoding="utf-8") as f:
        for row in csv.DictReader(without_banner(f), delimiter="\t"):
            names = {row.get("item_softmenu_name") or ""}
            if row.get("painted") == "1":
                names.add(row.get("legend") or "")
            names.discard("")
            if names:
                out.setdefault((row["family"], row["layer"]), set()).update(names)
    return out


# A deliberate cross-family reference -- "on the C47 this is g+SIN" --
# is legitimate and should not be whitelisted by legend name, which
# would hide every genuine C47-ism using that key. Mark the line
# instead, where the intent is visible to a reader:
#
#     rectangular constructor is \gkey{SIN}; ...  % keys-ok: C47 difference
_ALLOW_RE = re.compile(r"%\s*keys-ok\b")


def comment_from(line: str) -> int:
    """Index of the LaTeX comment on this line, or ``len(line)``.

    A ``%`` opens a comment unless a backslash escapes it, and ``\\``
    is a line break rather than an escape, so the scan tracks the
    backslash itself. Source inside a comment is source the document
    does not typeset: a name there is reported, never failed on.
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


def scan(tex: Path) -> list[tuple[int, str, str, bool, str]]:
    out: list[tuple[int, str, str, bool, str]] = []
    for lineno, line in enumerate(tex.read_text(encoding="utf-8").splitlines(), 1):
        if _ALLOW_RE.search(line):
            continue
        cut = comment_from(line)
        pos = 0
        while (m := _KEY_RE.search(line, pos)) is not None:
            braced = _read_braced(line, m.end() - 1)
            if braced is not None and m.group(3):
                braced = _read_braced(line, braced[1]) if line[braced[1]:braced[1] + 1] == "{" else None
            if braced is None:
                pos = m.end()
                continue
            arg, after = braced
            macro = m.group(1) or ("key" if m.group(4) else _AS_KEY[m.group(2)])
            if arg.strip():
                # The name as written, for the report: \fpkey{SST} is
                # checked as \key but reported as \fpkey.
                name = m.group(1) or m.group(4) or m.group(2) + (m.group(3) or "")
                out.append((lineno, macro, arg, m.start() >= cut, name))
            pos = after
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--keyboard", default=str(
        Path(__file__).resolve().parent.parent / "data" / "keyboard.utf8.tsv"))
    ap.add_argument("--tex", nargs="+", required=True)
    ap.add_argument("--family", default="R47",
                    help="the family the document is written for (default R47)")
    ap.add_argument("--ignore", default=str(Path(__file__).resolve().parent / "key-ignore.txt"),
                    help="legends that are deliberately not keyboard items; "
                         "separate from cmd-ignore.txt on purpose")
    ap.add_argument("--strict", action="store_true",
                    help="also report legends matching no keyboard at all")
    args = ap.parse_args(argv)

    kbd = Path(args.keyboard)
    if not kbd.exists():
        print(f"error: {kbd} not found — run `make refdb47-data` first",
              file=sys.stderr)
        return 2
    leg = legends(kbd)
    if not any(f == args.family for f, _ in leg):
        print(f"error: no legends for family {args.family!r}", file=sys.stderr)
        return 2

    ignore: set[str] = set()
    ig = Path(args.ignore)
    if ig.exists():
        ignore = {ln.strip() for ln in ig.read_text(encoding="utf-8").splitlines()
                  if ln.strip() and not ln.startswith("#")}

    wrong = c47only = unknown = checked = 0
    commented_hits: list[tuple[str, int, str, str]] = []
    alpha_hits: list[tuple[str, int, str, str, str]] = []
    fam = args.family
    for name in args.tex:
        path = Path(name)
        for lineno, macro, raw, commented, name in scan(path):
            if commented:
                commented_hits.append((str(path), lineno, name, raw))
                continue
            checked += 1
            want = _LAYER[macro]
            arg = normalise(raw)
            # `\fkey{F3}` is the f-shifted row of the open menu, not a key.
            if _SOFTKEY_RE.match(arg):
                continue
            if arg in ignore or any(arg in leg.get((fam, w), ()) for w in want):
                continue
            # A letter key types either case: a prompt starts alpha in lower
            # case, plain alpha mode in upper case, and f flips one letter.
            if (len(arg) == 1 and arg.isalpha()
                    and any(arg.swapcase() in leg.get((fam, w), ()) for w in want)):
                continue
            # Show the normalised legend when it differs, so a finding can
            # be matched against refdb47's table without decoding TeX.
            shown = f"{{{raw}}}" + (f" [{arg}]" if arg != raw else "")
            alpha = _ALPHA_LAYER.get(macro)
            if alpha and arg in leg.get((fam, alpha), ()):
                alpha_hits.append((str(path), lineno, name, shown, alpha))
                continue
            here = sorted(l for (f, l) in leg if f == fam and arg in leg[(f, l)])
            if here:
                wrong += 1
                print(f"WRONGSHIFT  {path}:{lineno}  \\{name}{shown} — "
                      f"on {fam} this is {'/'.join(here)}, not {'/'.join(want)}")
                continue
            elsewhere = sorted({f for (f, l) in leg
                                if f != fam and arg in leg[(f, l)]})
            if elsewhere:
                c47only += 1
                print(f"C47ONLY  {path}:{lineno}  \\{name}{shown} — "
                      f"on {'/'.join(elsewhere)} only, absent from {fam}")
            elif args.strict:
                unknown += 1
                print(f"UNKNOWN  {path}:{lineno}  \\{name}{shown}")

    if commented_hits:
        print(f"\n# COMMENTED — inside a LaTeX comment, reported and not "
              f"failed on ({len(commented_hits)}):")
        for f, ln, macro, raw in commented_hits[:20]:
            print(f"  {f}:{ln}  \\{macro}{{{raw}}}")
        if len(commented_hits) > 20:
            print(f"  ... and {len(commented_hits) - 20} more")
    if alpha_hits:
        print(f"\n# ALPHA: the item of an alpha-mode layer, not printed on the "
              f"faceplate, reported and not failed on ({len(alpha_hits)}):")
        for f, ln, macro, shown, layer in alpha_hits:
            print(f"  {f}:{ln}  \\{macro}{shown}: {layer}")
    print(f"STATS  checked {checked} legends, {len(commented_hits)} commented, "
          f"{len(alpha_hits)} alpha-layer, "
          f"{wrong} wrong-shift, "
          f"{c47only} {fam}-absent" + (f", {unknown} unknown" if args.strict else ""))
    return 1 if (wrong or c47only or unknown) else 0


if __name__ == "__main__":
    raise SystemExit(main())
