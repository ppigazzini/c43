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

# Two overrides. Both are round-trip-safe (a .p47 stores the opcode, not
# the name), which is why the byte-identity check below cannot catch
# them: rejig accepts both spellings as input for the same op.
#
#   CPX𝒿 -> CPXⅉ   NOT a bug -- a deliberate divergence we keep.
#       rejig canonicalises toward standard Unicode as a core design
#       value, so it emits U+1D4BF (mathematical script small j) where
#       the firmware's catalog has U+2149 (double-struck italic
#       small j). Per Warren: U+1D4BF sits beyond the 15-bit ceiling
#       the C47 two-byte private encoding can address, so the firmware
#       puts a close-looking lower codepoint in its place and paints
#       U+1D4BF's glyph on it. This manual follows the catalog, not
#       rejig -- U+2149 is what docs/styles/c47glyphs.sty maps, what
#       refdb47's export has (so \cmd{CPXⅉ} resolves under
#       `make refdb47-check-commands`), and what the \cmd/\flag uses in
#       ch. 2, 5 and 26 already print, including the comment line three
#       rows above this very op in SETT. Permanent: do not delete.
#
#   nDROP -> NDROP, nDUP -> NDUP, nSWAP -> NSWAP   the program editor's names.
#       rejig names these ops by their softkey labels. A listing shows a
#       program as the calculator's program editor does, and that names
#       a step by its catalog name: decode.c at 00.109.05.00b2
#       (4b11ea3e0) copies indexOfItems[op].itemCatalogName, and items.c
#       has NDROP/nDROP, NDUP/nDUP, NSWAP/nSWAP. Seen with rejig 0.44 in
#       SwapXY (2026-11-14).
#
# Do NOT "fix" tex/programs/ to match rejig -- fix rejig's output here.
# Re-check this table whenever the rejig version changes.
REJIG_GLYPH_FIXUPS = {
    # permanent -- rejig canonicalises away from the firmware catalog
    "CPX\U0001d4bf": "CPXⅉ",
    # the program editor shows the catalog name, not the softkey label
    "nDROP": "NDROP",
    "nDUP": "NDUP",
    "nSWAP": "NSWAP",
}


# No closing `END`: rejig no longer writes one, and the program's own
# RTN ends it. A listing ends with its last step, as the trace does.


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
