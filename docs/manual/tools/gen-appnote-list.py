#!/usr/bin/env python3
"""Generate the back-matter application-note table from c43's own filenames.

c43's ``docs/appnotes/`` directory *is* the index: every rendered note is
one PDF whose name carries the number, the revision date, the platforms
it covers, the author initials and the title::

    AN0024 2026-05-28 C47 R47 JM Assigning custom conversion pairs.pdf
    ^^^^^^ ^^^^^^^^^^ ^^^^^^^ ^^ ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    number date       for     by title

Every published PDF is dated, and this parser requires it. A note that
more than one author works on, or is expected to, has no date in its
*source* name, and only its PDF is dated, with the date that PDF
published. AN0007, AN0023 and AN0031 are written that way. This table is built from the PDF
names, so a dateless source does not reach it.

Hand-writing that table in LaTeX is how the manual ended up with four
dead links (c43 renamed every note once) and with AN0025 citing two
different dates in one sentence — the URL said 2026-07-13, the link text
2026-05-28. So the table is generated and the citation goes through one
macro, ``\\refan{0024}``, which links to the generated row rather than to
a URL spelled out per chapter.

**Only the newest edition of each note is listed.** A note can be
revised in place under a new date — AN0023 currently ships as both
2026-04-17 and 2026-09-18 — and a reader wants the current one.

Usage::

    tools/gen-appnote-list.py --appnotes ../rpncalculators--c43/docs/appnotes \\
                              --out tex/appnotes-list.tex
    tools/gen-appnote-list.py ... --check     # exit 1 if --out is stale

The output is committed, because CI builds the PDF from a texlive image
with no c43 checkout in it. Regenerate with ``make appnote-list``
whenever c43 adds or revises a note.

Exit codes:
  0  written (or, under --check, already up to date)
  1  under --check: the committed file does not match what c43 holds now
  2  setup error (no appnote directory, unparsable filename)
"""

from __future__ import annotations

import argparse
import re
import sys
import urllib.parse
from pathlib import Path

# c43 is the upstream of record for application notes; 47calc.com mirrors
# the PDFs but lags. Blob, not raw: GitLab renders a PDF preview in the
# browser and offers the download from there.
BLOB_TEMPLATE = "https://gitlab.com/rpncalculators/c43/-/blob/{ref}/docs/appnotes/"

# The ref the links point at. `master` is right while the manual
# documents a released firmware, and wrong the moment it does not:
# AN0007 (structured programming) exists only on the branch c43
# 00.109.04.00a3.Internal, so a master link 404s. Passing the pinned
# commit instead makes every link a permalink to the exact snapshot
# the rest of the manual is checked against, at the cost of the whole
# table churning when the pin moves -- acceptable in a generated file.
DEFAULT_REF = "master"

# Platform tokens appear before the author initials and are a closed set.
PLATFORMS = ("C47", "R47", "DM42", "C43", "WP43")

# Author initials are a CURATED SET, not a pattern. The obvious rule --
# "2-3 capitals is an author" -- is wrong, and wrong quietly: it read
# `AN0011 ... JM EQN and ADV menu solver...` as two authors "JM EQN"
# with the title "and ADV menu solver...", and did the same to AN0022's
# `JM RPN solve integration plot`. An acronym opening a title is
# indistinguishable from a second author by shape alone, so the corpus
# decides instead of a regex.
KNOWN_INITIALS = {"NUK", "JM", "WGR", "DE", "DL", "DA"}

# Acronyms that open a title and would otherwise look like initials.
# Listed so a genuinely new author still trips the check below rather
# than being absorbed into a title in silence.
TITLE_ACRONYMS = {"EQN", "RPN", "TVM", "ELEC"}

# Shape of a token that *could* be either. Used only to decide whether
# an unrecognised token deserves a complaint.
INITIALS_RE = re.compile(r"^[A-Z]{2,4}$")

# Words are separated by a space or by a hyphen: the published PDFs were
# renamed to the hyphen form in 2026-09, while older copies keep spaces.
# The date is captured on its own, so its hyphens stay out of the split.
SEP = r"[-\s]+"
NAME_RE = re.compile(
    r"^AN(?P<num>\d{4})" + SEP + r"(?P<date>\d{4}-\d{2}-\d{2})" + SEP + r"(?P<rest>.+)$"
)

# LaTeX-special characters that actually occur, or plausibly could, in a
# title. Backslash is not escaped: a filename containing one would be a
# bigger problem than this table.
TEX_ESCAPES = {
    "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
    "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


def tex_escape(text: str) -> str:
    return "".join(TEX_ESCAPES.get(ch, ch) for ch in text)


def href_url(filename: str, ref: str = DEFAULT_REF) -> str:
    """Percent-encode a filename, then escape the `%` for LaTeX."""
    quoted = urllib.parse.quote(filename)
    base = BLOB_TEMPLATE.format(ref=urllib.parse.quote(ref, safe=""))
    return (base + quoted).replace("%", r"\%")


def parse(filename: str) -> dict:
    stem = filename[:-4] if filename.lower().endswith(".pdf") else filename
    # A note published as its screen crop has `Crop` glued to the end
    # of its name (c43 !1846). It names the build, not the title.
    stem = re.sub(r"Crop$", "", stem)
    m = NAME_RE.match(stem)
    if not m:
        raise ValueError(f"cannot parse appnote filename: {filename!r}")

    tokens = re.split(SEP, m.group("rest"))
    platforms: list[str] = []
    while tokens and tokens[0] in PLATFORMS:
        platforms.append(tokens.pop(0))

    authors: list[str] = []
    while len(tokens) > 1 and tokens[0] in KNOWN_INITIALS:
        authors.append(tokens.pop(0))

    if not tokens:
        raise ValueError(f"appnote filename has no title: {filename!r}")

    # An unrecognised initials-shaped token at the head of the title is
    # ambiguous: a new author, or an acronym this corpus has not seen
    # opening a title. Report it instead of guessing -- guessing is what
    # produced "JM EQN" and "JM RPN".
    ambiguous = (
        tokens[0]
        if len(tokens) > 1
        and INITIALS_RE.match(tokens[0])
        and tokens[0] not in TITLE_ACRONYMS
        else None
    )

    return {
        "num": m.group("num"),
        "date": m.group("date"),
        "platforms": platforms,
        "authors": authors,
        "title": " ".join(tokens),
        "filename": filename,
        "ambiguous": ambiguous,
    }


# Some notes ship a change-marked copy beside the note itself --
# "... Structured Programming Guide REDLINE vs 0.28.pdf" next to
# "... Structured Programming Guide.pdf". A redline is a diff against an
# earlier revision, not an edition a reader should be sent to, and it
# carries the same number and the same date as the note it marks up. The
# tie-break below is first-seen-wins, and " REDLINE " sorts before "." --
# so without this filter AN0007's row pointed at the diff, and titled
# itself "Structured Programming Guide REDLINE vs 0.28".
REDLINE_RE = re.compile(r"\bREDLINE\b", re.IGNORECASE)


def collect(appnote_dir: Path) -> list[dict]:
    """Newest edition of each note, sorted by number. Redlines skipped."""
    newest: dict[str, dict] = {}
    for pdf in sorted(appnote_dir.glob("AN*.pdf")):
        if REDLINE_RE.search(pdf.name):
            continue
        note = parse(pdf.name)
        prev = newest.get(note["num"])
        if prev is None or note["date"] > prev["date"]:
            newest[note["num"]] = note
    return [newest[k] for k in sorted(newest)]


def render(notes: list[dict], ref: str = DEFAULT_REF) -> str:
    lines = [
        "% Generated by tools/gen-appnote-list.py -- DO NOT EDIT BY HAND.",
        f"% Source: c43 docs/appnotes/ at {ref}, newest edition of each note.",
        "% Regenerate with `make appnote-list`; check with `make check-appnote-list`.",
        "%",
        "% Each row carries \\hypertarget{an:NNNN}, which is what \\refan{NNNN}",
        "% in the chapters links to. A note's own link is on its title.",
        "",
        "{\\small",
        "\\begin{longtable}{@{}l l l l p{0.44\\textwidth}@{}}",
        "\\caption{Application notes published in the c43 repository, "
        "newest edition of each.}\\label{tab:appnotes}\\\\",
        "\\toprule",
        "\\textbf{AN} & \\textbf{Date} & \\textbf{For} & \\textbf{By} & "
        "\\textbf{Title} \\\\",
        "\\midrule",
        "\\endfirsthead",
        "\\toprule",
        "\\textbf{AN} & \\textbf{Date} & \\textbf{For} & \\textbf{By} & "
        "\\textbf{Title} \\\\",
        "\\midrule",
        "\\endhead",
    ]
    for n in notes:
        anchor = f"\\hypertarget{{an:{n['num']}}}{{{n['num']}}}"
        platforms = "\\,".join(n["platforms"]) or "---"
        authors = "\\,".join(n["authors"]) or "---"
        title = (f"\\href{{{href_url(n['filename'], ref)}}}%\n"
                 f"  {{{tex_escape(n['title'])}}}")
        lines.append(
            f"{anchor} & {n['date']} & {platforms} & {authors} &\n  {title} \\\\"
        )
    lines += ["\\bottomrule", "\\end{longtable}}", ""]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--appnotes", required=True, type=Path,
                    help="c43's docs/appnotes directory")
    ap.add_argument("--ref", default=DEFAULT_REF,
                    help="git ref the generated links point at "
                         f"(default: {DEFAULT_REF}); pass the pinned commit "
                         "when the manual documents a branch")
    ap.add_argument("--out", required=True, type=Path,
                    help="LaTeX file to write (or to compare, under --check)")
    ap.add_argument("--check", action="store_true",
                    help="do not write; exit 1 if --out is stale or a "
                         "\\refan{} cites a note the table does not list")
    ap.add_argument("--texdir", type=Path, default=None,
                    help="under --check, also scan these .tex files for "
                         "dangling \\refan{} citations (default: --out's "
                         "directory)")
    args = ap.parse_args()

    if not args.appnotes.is_dir():
        print(f"ERROR  no such directory: {args.appnotes}", file=sys.stderr)
        return 2

    try:
        notes = collect(args.appnotes)
    except ValueError as exc:
        print(f"ERROR  {exc}", file=sys.stderr)
        return 2

    if not notes:
        print(f"ERROR  no AN*.pdf found in {args.appnotes}", file=sys.stderr)
        return 2

    rendered = render(notes, args.ref)

    ambiguous = [n for n in notes if n["ambiguous"]]
    for n in ambiguous:
        print(f"AMBIGUOUS  AN{n['num']}: is {n['ambiguous']!r} an author or the "
              f"first word of the title? Add it to KNOWN_INITIALS or "
              f"TITLE_ACRONYMS in {sys.argv[0]}", file=sys.stderr)

    if args.check:
        rc = 1 if ambiguous else 0
        current = args.out.read_text(encoding="utf-8") if args.out.exists() else None
        if current == rendered:
            print(f"OK     {args.out} matches {len(notes)} notes in {args.appnotes}")
        else:
            print(f"STALE  {args.out} does not match {args.appnotes}; "
                  f"run `make appnote-list`", file=sys.stderr)
            rc = 1

        # A \refan{} whose target is missing produces a link that goes
        # nowhere and warns about nothing: \hyperlink to an undefined
        # \hypertarget is silent in LaTeX, unlike \ref. So check it here,
        # where the set of real numbers is already in hand.
        texdir = args.texdir or args.out.parent
        numbers = {n["num"] for n in notes}
        dangling = 0
        cited = set()
        for tex in sorted(texdir.glob("*.tex")):
            if tex.resolve() == args.out.resolve():
                continue
            for num in re.findall(r"\\refan\{(\d+)\}",
                                  tex.read_text(encoding="utf-8")):
                cited.add(num)
                if num not in numbers:
                    print(f"DANGLING  {tex}: \\refan{{{num}}} — no such note",
                          file=sys.stderr)
                    dangling += 1
        if dangling:
            rc = 1
        else:
            print(f"OK     {len(cited)} of {len(numbers)} notes cited, "
                  f"every \\refan target resolves")
        return rc

    args.out.write_text(rendered, encoding="utf-8")
    print(f"WROTE  {args.out} — {len(notes)} notes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
