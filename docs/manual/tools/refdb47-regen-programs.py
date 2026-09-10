#!/usr/bin/env python3
"""Regenerate every ``tex/programs/<NAME>/program.tex`` through rejig.

A listing is not transcribed by hand; it is what ``rejig -f p47 -t latex``
emits for the program's byte code. This tool re-derives each one:

    program.tex --strip--> UTF-8 --rejig--> .p47 --rejig--> program.tex

and then proves the result did not change the program, by translating
the regenerated listing back to byte code and comparing:

    program.tex --strip--> UTF-8 --rejig--> .p47   must be byte-identical

Run it after editing a listing, and whenever rejig's canonical op
spelling changes upstream. ``--check`` reports what would change
without writing, which is the form CI wants.

Exit 0 when every program round-trips (and, under ``--check``, when
none is stale); 1 otherwise.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.rpn_strip import strip_latex  # noqa: E402

# Three overrides, of two kinds. All are verified against
# input/refdb47/items.utf8.tsv, and all are round-trip-safe either way
# (a .p47 stores the opcode, not the display glyph) -- which is exactly
# why the byte-identity check below cannot catch any of them: rejig
# accepts both spellings as input for the same op.
#
# The first two are upstream bugs that are FIXED ON TRUNK but not in any
# release. Keeping them means one generated listing whichever binary is
# on PATH: a trunk build makes them no-ops, a released 0.31.0 needs
# them. Drop each row only once a *released* rejig emits the right
# glyph. Reported on the SwissMicros forum 2026-08-17; Warren: "Those
# and a few more are sorted out on trunk. I have no immediate plan to
# ship them as a .1 release. Maybe yes, maybe no."
#
#   MULT⋅ -> MULT·   rejig's spelling (U+22C5, dot operator) is
#       actually ITM_GAPWIDDOT_RX's glyph; ITM_MULTDOT's catalog name
#       is "MULT·" (U+00B7, middle dot).
#   RWDOT• -> RWDOT⋅   the same confusion from the other side:
#       rejig 0.31.0 wrote U+2022 (bullet) where ITM_GAPWIDDOT_RX's
#       catalog name is "RWDOT ⋅" (U+22C5, dot operator -- items.utf8.tsv
#       row 2140, and what 26-customisation.tex and c47glyphs.sty use).
#
# The third is not a bug and never expires:
#
#   CPX𝒿 -> CPXⅉ   NOT a bug -- a deliberate divergence we pin.
#       rejig canonicalises toward standard Unicode as a core design
#       value, so it emits U+1D4BF (mathematical script small j) where
#       the firmware's catalog carries U+2149 (double-struck italic
#       small j). Per Warren: U+1D4BF sits beyond the 15-bit ceiling
#       the C47 two-byte private encoding can address, so the firmware
#       stands a close-looking lower codepoint in its place and paints
#       U+1D4BF's glyph on it. This manual follows the catalog, not
#       rejig -- U+2149 is what tex/c47glyphs.sty maps, what refdb47's
#       export carries (so \cmd{CPXⅉ} resolves under
#       `make refdb47-check-commands`), and what the \cmd/\flag uses in
#       ch. 2, 5 and 26 already print, including the comment line three
#       rows above this very op in SETT. Permanent: do not delete.
#
# Do NOT "fix" tex/programs/ to match rejig -- fix rejig's output here.
# Re-check this table whenever the rejig version changes (tex/CLAUDE.md:
# "the rejig version is part of the contract"), and see tex/TODO.md's
# "rejig --to latex" entry for the full citation trail.
REJIG_GLYPH_FIXUPS = {
    # temporary -- fixed on rejig trunk, awaiting a release
    "MULT⋅": "MULT·",
    "RWDOT•": "RWDOT⋅",
    # permanent -- rejig canonicalises away from the firmware catalog
    "CPX\U0001d4bf": "CPXⅉ",
}


# Render the closing `END` flush with the `LBL` it pairs with, the way
# the C47/R47 program-entry view shows a program: `LBL` opens it, `END`
# closes it, and the steps in between are the body. rejig's LaTeX
# writer indents every row after the label, `END` included; this takes
# that one indent back off so a listing in the manual reads the way the
# program reads on the machine.
#
# A different category from REJIG_GLYPH_FIXUPS above, which is why it
# is its own function: that table is about *glyphs*, characters the
# firmware catalog does not use. This is *layout* -- the same token,
# rendered to match the calculator, and no byte of the program moves.
# It belongs here for the same reason, though, and under the same rule:
# apply it to rejig's output, never to tex/programs/, or the next regen
# undoes it.
#
# Safe by construction: `lib.rpn_strip.strip_latex` removes `\rpntab`
# before either rejig call, so the before/after byte comparison that
# proves the listing still encodes the same program never sees it. And
# because this runs inside `regenerate()`, `--check` and the write path
# derive the same text, so a listing cannot be reported stale for it.
_END_INDENT_RE = re.compile(r"^\\rpntab (END\s*(?:\\\\)?\s*)$", re.MULTILINE)


def unindent_end(listing: str) -> str:
    """Return ``listing`` with the closing ``END`` flush against its ``LBL``."""
    return _END_INDENT_RE.sub(r"\1", listing)


def rejig(args: list[str], stdin: str | None = None) -> str:
    """Run rejig, raising CalledProcessError with stderr on failure."""
    return subprocess.run(
        ["rejig", *args], input=stdin, capture_output=True, text=True, check=True
    ).stdout


def regenerate(listing: str) -> tuple[str, bool]:
    """Return (regenerated listing, round-trips-identically)."""
    with tempfile.TemporaryDirectory() as td:
        before, after = Path(td) / "before.p47", Path(td) / "after.p47"
        rejig(["-f", "utf8", "-t", "p47", "-o", str(before), "-"],
              stdin=strip_latex(listing))
        out = rejig(["-f", "p47", "-t", "latex", str(before)])
        for wrong, right in REJIG_GLYPH_FIXUPS.items():
            out = out.replace(wrong, right)
        out = unindent_end(out)
        rejig(["-f", "utf8", "-t", "p47", "-o", str(after), "-"],
              stdin=strip_latex(out))
        return out, before.read_bytes() == after.read_bytes()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--programs-dir", type=Path, default=Path("tex/programs"))
    ap.add_argument("--check", action="store_true",
                    help="report stale listings without writing (exit 1 if any)")
    args = ap.parse_args(argv)

    stale, broken, total = [], [], 0
    for prog in sorted(args.programs_dir.iterdir()):
        listing = prog / "program.tex"
        if not listing.is_file():
            continue
        total += 1
        current = listing.read_text(encoding="utf-8")
        try:
            fresh, ok = regenerate(current)
        except subprocess.CalledProcessError as e:
            tail = (e.stderr or "").strip().splitlines()[-1:] or ["rejig failed"]
            broken.append((prog.name, tail[0]))
            continue
        if not ok:
            broken.append((prog.name, "byte code differs after round-trip"))
            continue
        if fresh != current:
            stale.append(prog.name)
            if not args.check:
                listing.write_text(fresh, encoding="utf-8")

    verb = "stale" if args.check else "regenerated"
    for name in stale:
        print(f"  {verb}: {name}")
    for name, why in broken:
        print(f"  FAIL {name}: {why}")
    print(f"{total} programs, {len(stale)} {verb}, {len(broken)} failed")
    return 1 if broken or (args.check and stale) else 0


if __name__ == "__main__":
    raise SystemExit(main())
