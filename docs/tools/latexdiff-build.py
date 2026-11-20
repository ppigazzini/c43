#!/usr/bin/env python3
"""Build the manual with every change between two revisions marked.

A reviewer reads a merge request as a list of diffs over LaTeX source.
This produces the other half of the picture: the document itself, with
what goes and what comes shaded red and green on the page where it
lands.

    make diff                      # master against the working tree
    make diff MERGE=<branch>       # what merging that branch changes
    make diff OLD=<rev> NEW=<rev>  # any two revisions
    make diff NOTES=1              # and a note per changed paragraph, with its source diff

It writes ``C47_R47_calc_Diff_Crop.pdf``, cropped: a review reads on a
screen, where the margins of a printed page are only in the way. Pass
``VARIANT=`` empty for the uncropped one.

An application note takes the same run, named with ``--doc``:

    docs/tools/appnote-diff.sh docs/appnotes/sources/AN0032_Template/AN0032-\
        2026-07-29-C47-R47-DE-Template.ltx --merge <branch>

It is built the way the note itself is, by ``build-note-100.sh`` and
``pdfcrop-uniform.py``, and lands in ``docs/appnotes`` under the note's
published name with ``_Diff_Crop`` on it. The manual is the default
document, so nothing else changes.

`MERGE` is the merge-request view and the one to reach for. It test
merges the branch onto OLD and diffs OLD against the result, so the
page shows what the document becomes, not what the branch carries.
Diffing against the merge base would answer a different question, and
answer it wrongly wherever OLD has moved in the same files since.

Four things the manual needs on top of a plain latexdiff run, each one
measured on c43 !1906:

* **tabular.** latexdiff loses a `\\\\` in a `tabularx` row and the build
  stops. The environments listed in PICTUREENV below are taken whole
  from the new revision instead, so the tables are unmarked and the
  document compiles.
* **`$$`.** Adjacent maths groups are post-processed into `$a${}$b$`
  in the temporary checkout: same rendering, and a form latexdiff can
  parse. Left as they are, they read as display maths and the parse
  derails, taking the brace nesting with it.
* **the colours.** latexdiff paints the glyphs, and the manual's own
  keycaps, soft keys and screen lines paint themselves, so a changed
  one looks like an unchanged one. The markup is a background tint
  instead, drawn by lua-ul, which survives a line break.
* **the document's own commands.** Everything the new revision defines,
  in the shared styles or in the document itself, is declared safe, so
  latexdiff keeps it inside its markup: a deleted `\\vr{PPER/a}` is
  struck out rather than dropped, and an added `\\mmenu{HOME}` is a
  marked cap rather than an unmarked one. The list is read from the
  sources, not kept by hand.
* **a command this revision adds.** It has no old side, so latexdiff
  leaves it outside the markup and it would read as unchanged text.
  Those calls are wrapped in `\\DIFunknown`, which grounds them in
  yellow: changed here, and the tool cannot show what.
* **the index and the bookmarks.** The diff document holds both
  revisions, so it holds the old index keys too, and an old key that
  makeindex cuts in half stops the run. A diff needs no index, so the
  three index hooks are emptied. The markup also reaches section
  titles, where hyperref builds a PDF string out of it, so `\\DIFadd`
  and its siblings are declared there as well.

Exit codes: 0 built, 1 latexdiff or the build failed, 2 a revision or
a tool is missing.
"""

from __future__ import annotations

import argparse
import difflib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Environments taken whole from the new revision. latexdiff calls this
# class "picture-like": anything it cannot safely mark up inside.
#
# ntable is a note's own table. Its head cell is \hd, which goes through
# \lsc to \MakeUppercase, and a mark inside that argument runs the case
# change past the end of the cell: AN0023 stopped with "File ended while
# scanning use of \__text_expand_loop:w". A note's tables therefore come
# through unmarked, and the redline marks them, since it drops this list
# for a note.
#
# The three table environments are marked inside in the two-colour diff,
# so a changed cell shows where it changed (c43 issue 655). What latexdiff
# cannot mark is a row that comes or goes: the row's & and \\ go into the
# markup, one cell spans the row, and a tabularx collapses while a
# longtable pairs a code with the next row's message. whole_where_rows_move()
# finds those tables and wraps them in DIFnomarkup on both sides, so they
# come through whole, as every table did before. The redline does the
# same: a cell that opens with an insertion starts its line before the red
# (appnote-redline-preamble.tex), so its row stays on one line.
TABLE_ENVS = ("tabularx", "tabular", "longtable")
PICTURE_ENV = (
    r"(?:picture|tikzpicture|circuitikz|DIFnomarkup|rpncode|example|ntable|ftable)"
    r"[\w\d*@]*"
)

# Safe commands are the ones latexdiff may keep inside its markup. One
# it has not been told about stays *outside* it -- the run reads
# `\mmenu{HOME}\DIFadd{, }\mmenu{MyM}`, so the two caps are drawn
# unmarked and only the comma between them is a change -- and is dropped
# from a deletion rather than struck out, which loses the old side of a
# rename.
#
# The rule is mechanical, so no list has to be kept by hand: a command
# the *new* revision defines can run inside the markup on both sides,
# because the diff document is built from the new tree. One only the old
# revision had cannot, and stays unsafe, which is exactly why latexdiff
# drops it instead of stopping on an undefined control sequence.
#
# The core below is the floor, for a document built away from the styles.
SAFE_CORE = frozenset((
    "cmd,cmdi,cmds,cmdmenu,cmdmenui,cmdmenus,vr,menu,menui,menuat,"
    "flag,reg,msg,key,fkey,gkey,mkey,screen"
).split(","))

# Defined in the styles, and still not safe: a switch sets state for what
# comes after it, and inside \DIFadd that state ends with the markup. A
# program listing reads a file. \texorpdfstring passes its argument
# through, so declaring it safe keeps a deleted line live -- and a line
# this revision deleted may call a command it also deleted, which is an
# undefined control sequence at build time. Unsafe, latexdiff comments
# the line out instead, which is what it is for.
UNSAFE_CMDS = frozenset(
    "keystyle keyshape rpnheadon rpnheadoff rpnprogram rpncode "
    "texorpdfstring".split())

_DEFINES = (
    re.compile(r"\\(?:new|renew|provide)command\*?\s*\{?\\([A-Za-z]+)\}?"
               r"\s*(?:\[(\d+)\])?\s*(\[)?"),
    re.compile(r"\\DeclareRobustCommand\*?\s*\{?\\([A-Za-z]+)\}?"
               r"\s*(?:\[(\d+)\])?\s*(\[)?"),
)

# A command is safe only if it is inline. One that builds a block or a
# table row is not: `\revision` is `#1 & #2 & #3 \\`, and markup around
# a row takes the alignment with it -- the run stopped on `Missing \cr'.
# The body says which it is, so this is read rather than listed.
_BLOCK = re.compile(
    r"\\par\b|\\begin\{|\\item\b|\\\\|&|\\vspace\b|\\hspace\*|"
    r"\\medskip\b|\\bigskip\b|\\noindent\b|\\clearpage\b|\\newpage\b|"
    r"\\section\b|\\caption\b|\\centering\b|\\vfill\b|\\tabularnewline\b"
)


def defines(paths) -> dict[str, tuple[int, bool]]:
    r"""The inline commands the given files define: name -> (arguments,
    first optional).

    latexdiff's own `\DIF...` are skipped, so a diff source left in the
    folder by --keep does not read as a definition of them.
    """
    found: dict[str, tuple[int, bool]] = {}
    for path in paths:
        text = path.read_text(encoding="utf-8", errors="replace")
        for rx in _DEFINES:
            for m in rx.finditer(text):
                name = m.group(1)
                if name.startswith("DIF"):
                    continue
                start = m.end()
                if m.group(3):          # past the optional argument's default
                    close = text.find("]", start)
                    start = start + 1 if close < 0 else close + 1
                body = text[start:_group(text, start, "{", "}")]
                if _BLOCK.search(body):
                    found.pop(name, None)
                    continue
                found[name] = (int(m.group(2) or 0), bool(m.group(3)))
    return found


def definitions(paths, names: set[str]) -> dict[str, str]:
    r"""The `\newcommand` line that defines each of `names`, as written.

    A `\renewcommand` is not read: the one an application note makes of
    a shared command calls the note's own commands, which the manual has
    not got, and a `\renewcommand` of something undefined stops the run
    in any case.
    """
    found: dict[str, str] = {}
    first = re.compile(r"\\(?:new|provide)command\*?\s*\{?\\([A-Za-z]+)\}?"
                       r"\s*(?:\[(\d+)\])?\s*(\[)?")
    for path in paths:
        text = path.read_text(encoding="utf-8", errors="replace")
        for m in first.finditer(text):
            name = m.group(1)
            if name not in names or name in found:
                continue
            start = m.end()
            if m.group(3):
                close = text.find("]", start)
                start = start + 1 if close < 0 else close + 1
            end = _group(text, start, "{", "}")
            if end > start:
                found[name] = (text[m.start():end]
                               .replace("\\newcommand", "\\providecommand", 1))
    return found


def _group(text: str, i: int, open_c: str, close_c: str) -> int:
    """Past one {...} (or [...]) starting at or after i; i if there is none."""
    j = i
    while j < len(text) and text[j] in " \t\n":
        j += 1
    if j >= len(text) or text[j] != open_c:
        return i
    depth, j = 1, j + 1
    while j < len(text) and depth:
        if text[j] == "\\":
            j += 2
            continue
        if text[j] == open_c:
            depth += 1
        elif text[j] == close_c:
            depth -= 1
        j += 1
    return j


def flag(text: str, watched: dict[str, tuple[int, bool]]) -> tuple[str, dict]:
    r"""Wrap each call of a watched command in `\DIFunknown{...}`.

    These are the commands this revision introduces itself, outside the
    shared styles. latexdiff knows nothing about them, so it leaves them
    outside its markup: on a changed page they are the one thing that
    carries no mark, and a reader takes an unmarked word for unchanged.
    """
    out: list[str] = []
    seen: dict[str, int] = {}
    i, n = 0, len(text)
    while i < n:
        if text[i] == "%" and (i == 0 or text[i - 1] != "\\"):
            j = text.find("\n", i)
            j = n if j < 0 else j + 1
            out.append(text[i:j])
            i = j
            continue
        if text[i] != "\\":
            out.append(text[i])
            i += 1
            continue
        # Inside \DIFadd or \DIFdel the call is marked already: a
        # wrapper there would ground it twice and, since a note keeps
        # the source of what it marks, would show up in the note text.
        marked = re.compile(r"\\DIF(?:add|del)\{").match(text, i)
        if marked:
            j = _group(text, marked.end() - 1, "{", "}")
            out.append(text[i:j])
            i = j
            continue
        m = re.compile(r"\\([A-Za-z]+)").match(text, i)
        if not m:
            out.append(text[i:i + 2])
            i += 2
            continue
        args = watched.get(m.group(1))
        if args is None:
            out.append(m.group(0))
            i = m.end()
            continue
        # The arguments travel inside the wrapper. Left outside it, the
        # command would read its first argument past the closing brace
        # and the run would stop there.
        count, optional = args
        j = m.end()
        if optional:
            j = _group(text, j, "[", "]")
            count -= 1
        for _ in range(count):
            j = _group(text, j, "{", "}")
        out.append("\\DIFunknown{" + text[i:j] + "}")
        seen[m.group(1)] = seen.get(m.group(1), 0) + 1
        i = j
    return "".join(out), seen

# `$a$$b$` is two maths groups to a reader and display maths to
# latexdiff's parser, which loses the brace nesting on it: an `\ann{...}`
# whose argument holds one came out with half the argument outside the
# braces, and the build stopped on `Extra }`.
#
# Writing `$a${}$b$` instead keeps the two groups exactly as they were --
# an empty group in text mode contributes nothing, and the two formulas
# stay separate, so the spacing is unchanged. Measured on the case that
# broke: 34.048pt either way, where joining the groups into `$ab$` gives
# 38.492pt, because the operator stops being the first atom of its
# formula and becomes a binary one.
#
# Done here rather than asked of the authors, because the pattern is not
# an error: it is how you keep maths from adding space where the machine
# shows none, and the manual and the notes both rely on that.
#
# The substitution is textual and would mangle `$$...$$` display maths.
# Neither document family uses it -- display maths here is `\[...\]` --
# and a file that did would need this stepped over.
DOUBLE_MATHS = "${}$"

# One bookmark per changed paragraph, carrying the source of the first
# change in it. The hook is `\DIFadd` and `\DIFdel`, which is where the
# text is; a shipout hook would be the obvious place for a page-level
# note and does not fire more than once here. `para/begin` clears the
# flag, so a paragraph with eight changes still gets one entry.
#
# The bookmarks go one level below whatever section they sit in, so the
# outline stays readable and a viewer's contents panel becomes the list
# of changes: click, and the page with that change opens.
HIGHLIGHT = r"""%DIF The markup is a background, not a colour on the glyphs.
%DIF
%DIF latexdiff paints added text blue and deleted text red, which the
%DIF manual's own colours beat: a keycap, a soft key and a screen line
%DIF set their own ink, so a changed \fkey{i} looks exactly like an
%DIF unchanged one and the reader cannot tell the sides apart. A tint
%DIF behind the text leaves every one of those colours alone and still
%DIF marks the span.
%DIF
%DIF lua-ul does it and survives a line break, which \colorbox does not.
%DIF It needs luacolor, and says so rather than degrading.
%DIF Deleted text can call a command the new tree has no package for:
%DIF \bm, where the old revision loaded bm and this one does not. The
%DIF definition cannot come back the way a deleted command's own one
%DIF does -- it lives in a package that is not here -- so a stub keeps
%DIF the run going and the deletion legible. \providecommand touches
%DIF nothing where the package is loaded after all.
%DIF A key macro may compare its argument after expanding it in full
%DIF (xstring's \IfStrEq, for the negative alpha), and a deleted
%DIF \fcmd{$\bm{i}$} then expands \bm until TeX's parameter stack runs
%DIF out. \protected keeps \bm whole there; \protect does not, \edef
%DIF ignores it.
\AtBeginDocument{%
  \providecommand{\boldsymbol}[1]{\mathbf{#1}}%
  \providecommand{\bm}[1]{\boldsymbol{#1}}%
  \let\DIFbmorig\bm\protected\def\bm{\DIFbmorig}%
}
\usepackage{luacolor}
\usepackage{lua-ul}
\definecolor{DIFaddback}{RGB}{205,240,205}
\definecolor{DIFdelback}{RGB}{252,212,212}
\makeatletter
%DIF The band is the line's own strut: as high as \strutbox and as deep,
%DIF so it stands clear of every ascender and descender, and of the drawn
%DIF boxes -- a cap is about 10.9pt tall centred on the maths axis, which
%DIF leaves 1.3pt of band above it and the same below. Being exactly the
%DIF strut, the band cannot move a line: it is the box the line already
%DIF has, and two marked lines above each other tile without a seam.
\newif\ifDIF@inband
\colorlet{DIF@backink}{DIFaddback}
\DeclareRobustCommand{\DIF@band}[2]{%
  \begingroup\DIF@inbandtrue\colorlet{DIF@backink}{#1}%
    \underLine[color=#1, top=\ht\strutbox, bottom=-\dp\strutbox]{#2}%
  \endgroup}
\renewcommand{\DIFadd}[1]{\DIF@band{DIFaddback}{#1}}
\renewcommand{\DIFdel}[1]{\DIF@band{DIFdelback}{#1}}
%DIF A third colour, for a command this revision brings with it. It is
%DIF new, so latexdiff has nothing to compare it against and leaves it
%DIF outside the markup: green would claim the tool checked it, and no
%DIF mark at all would read as unchanged. Yellow says what is true --
%DIF changed here, and the tool cannot show what.
\definecolor{DIFunkback}{RGB}{250,232,120}
\DeclareRobustCommand{\DIFunknown}[1]{\DIF@band{DIFunkback}{#1}}
%DIF The same three colours under their capitalised names. A note's table
%DIF head cell is \hd, which goes through \lsc to \MakeUppercase, and the
%DIF case change reaches the colour name inside the markup it wraps: xcolor
%DIF is handed DIFDELBACK and stops the run. Measured on AN0023, where a
%DIF word changed in the head cell of the summary table.
\colorlet{DIFADDBACK}{DIFaddback}
\colorlet{DIFDELBACK}{DIFdelback}
\colorlet{DIFUNKBACK}{DIFunkback}
%DIF A drawn key or menu box takes the band away twice over: lua-ul
%DIF steps into the box and paints nothing behind a picture it cannot
%DIF bracket, and the box then fills its own ground -- white for a key,
%DIF menufill for a soft key, keyink for a menu on a soft key, white
%DIF again for a note's key. An added box therefore came out looking
%DIF untouched, which is the one thing a reader must not conclude from
%DIF a diff.
%DIF
%DIF So a box inside a marked span gets the band laid under it by hand,
%DIF as wide as the box and as high as the strut, and the box is set on
%DIF top of it: the ground shows around the cap, the cap itself is left
%DIF exactly as the page has it everywhere else. The hooks are the four
%DIF macros that draw a box, each taken only if the document has it, so
%DIF a document with no design layer is left exactly as it was.
\DeclareRobustCommand{\DIF@backing}[1]{%
  \begingroup
    \sbox\z@{#1}%
    \rlap{\color{DIF@backink}%
      \vrule height\ht\strutbox depth\dp\strutbox width\wd\z@}%
    \usebox\z@
  \endgroup}
%DIF The test carries no \else: a conditional with one, inside a macro
%DIF a cap expands in, loses its \fi to the surrounding machinery and
%DIF the run stops on `Incomplete \iffalse'. \expandafter closes the
%DIF conditional before the backing runs, which is the same shape the
%DIF paragraph notes below use.
\DeclareRobustCommand{\DIF@maybeback}[1]{\ifDIF@inband\expandafter\DIF@backing\fi{#1}}
\AtBeginDocument{%
  \@ifundefined{cdesign@cap}{}{\let\DIF@ocap\cdesign@cap
    \renewcommand{\cdesign@cap}[2]{\DIF@maybeback{\DIF@ocap{#1}{#2}}}}%
  \@ifundefined{cdesign@mcap}{}{\let\DIF@omcap\cdesign@mcap
    \renewcommand{\cdesign@mcap}[1]{\DIF@maybeback{\DIF@omcap{#1}}}}%
  \@ifundefined{cdesign@rcap}{}{\let\DIF@orcap\cdesign@rcap
    \renewcommand{\cdesign@rcap}[1]{\DIF@maybeback{\DIF@orcap{#1}}}}%
  \@ifundefined{kbx}{}{\let\DIF@okbx\kbx
    \renewcommand{\kbx}[3]{\DIF@maybeback{\DIF@okbx{#1}{#2}{#3}}}}%
}
\makeatother
"""


NOTES = r"""%DIF One note per changed paragraph, holding the source diff of that
%DIF paragraph: every deleted line with a minus, every added one with a
%DIF plus. A reader opens the note on the page and sees what the source
%DIF did, without going back to the repository.
%DIF
%DIF Collected across the paragraph and written at its end, because the
%DIF two sides of a change arrive as separate macros and both belong in
%DIF one note. The collection is emptied when the note is written, and
%DIF at no other point.
%DIF
%DIF Emptying it at `para/begin` is the obvious place and the wrong one.
%DIF A paragraph that opens with a change collects it before its first
%DIF character is set, so the hook fires afterwards and throws that
%DIF collection away -- with the flag, so the paragraph writes no note at
%DIF all and its text joins the next one that happens to change in the
%DIF middle. A document whose changes sit inside sentences never shows
%DIF it; a newly added section, where every paragraph begins with a
%DIF change, loses all of them. Measured on c43 !1914, a note added
%DIF whole: 31 notes before, 58 after, and page 14 went from 2 to 11,
%DIF one per paragraph and each starting at the paragraph's first word.
%DIF The manual over the same two revisions is unchanged at 21.
%DIF
%DIF \escapechar renders a macro with a slash. \detokenize gives a real
%DIF backslash, which breaks the byte pairing of the UTF-16 string the
%DIF note is written as, and every note came out as Chinese. The text is
%DIF expanded into a macro while \escapechar is set, since the note is
%DIF written later, outside the group.
\usepackage{pdfcomment}
\makeatletter
\newif\ifDIF@para
\gdef\DIF@acc{}

%DIF The conditional closes before the payload runs: a note written from
%DIF an \else branch takes the \fi with it.
%DIF The test sits in a macro, not in the hook's own token list: a bare
%DIF conditional there loses its \fi to the hook machinery.
\AddToHook{para/end}{\DIF@maybeflush}
\newcommand{\DIF@maybeflush}{\ifDIF@para\expandafter\DIF@flush\fi}
%DIF A backslash cannot travel in a PDF string: hyperref's \pdfstringdef
%DIF drops the character and leaves the UTF-16 text one byte short, so
%DIF everything after it is misread. \textbackslash survives and arrives
%DIF as U+005C. So the source is detokenized with ^^A as the escape
%DIF character -- a character no .tex file contains -- and each one
%DIF becomes \textbackslash here, where the note is written. Until now
%DIF the escape character was `/', which read as `/mmenu' in every note.
%DIF The substitution runs here rather than inside \pdfcomment: its
%DIF argument is read by \pdfstringdef, where expl3 does not execute and
%DIF the sentinel would travel through untouched.
\ExplSyntaxOn
\tl_new:N \l__dif_note_tl
\cs_generate_variant:Nn \tl_replace_all:Nnn { Nen }
\cs_new_protected:Npn \DIF@makesafe
  {
    \tl_set_eq:NN \l__dif_note_tl \DIF@acc
    \tl_replace_all:Nen \l__dif_note_tl
      { \char_generate:nn {1} {12} } { \textbackslash }
    \tl_gset_eq:cN { DIF@safe } \l__dif_note_tl
  }
\ExplSyntaxOff
\newcommand{\DIF@flush}{%
  \global\DIF@parafalse
  \DIF@makesafe
  \pdfcomment[icon=Note,color=yellow,open=false,author={latexdiff}]{\DIF@safe}%
  \gdef\DIF@acc{}}
\let\DIF@origadd\DIFadd
\let\DIF@origdel\DIFdel
%DIF A section title carries its markup into the .toc and into the PDF
%DIF bookmark, and collecting there breaks the write. \protect tells the
%DIF two apart: it is \@typeset@protect only while the page is really
%DIF being set.
\newcommand{\DIF@collect}[2]{%
  \ifx\protect\@typeset@protect
    \global\DIF@paratrue
    \begingroup\escapechar=1\relax
      \protected@xdef\DIF@acc{\DIF@acc#1 \detokenize{#2}^^J}%
    \endgroup
  \fi}
\renewcommand{\DIFadd}[1]{\DIF@collect{+}{#1}\DIF@origadd{#1}}
%DIF A command this revision brings is an addition that never reaches
%DIF \DIFadd -- latexdiff leaves it outside -- and a list item whose
%DIF whole new side is one such call had a note with the old text and
%DIF nothing new. It is collected here, so the note holds both sides.
\let\DIF@origunknown\DIFunknown
\renewcommand{\DIFunknown}[1]{\DIF@collect{+}{#1}\DIF@origunknown{#1}}
\renewcommand{\DIFdel}[1]{\DIF@collect{-}{#1}\DIF@origdel{#1}}
%DIF A float variant sits in a caption, a moving argument, and a note
%DIF written from there stops the run. Those keep the colour and take no
%DIF note.
%DIF A table taken whole has no markup to collect from: the tool writes
%DIF its source diff into \DIFtablenote in the header row.
\renewcommand{\DIFtablenote}[1]{%
  \pdfcomment[icon=Note,color=yellow,open=false,author={latexdiff}]{#1}}
\renewcommand{\DIFaddFL}[1]{\DIF@origadd{#1}}
\renewcommand{\DIFdelFL}[1]{\DIF@origdel{#1}}
\makeatother
"""

PREAMBLE = r"""%DIF A table whose rows come or go between the revisions is wrapped in
%DIF DIFnomarkup on both sides, and latexdiff leaves it unmarked. Empty,
%DIF and only where the document has none of its own. \providecommand
%DIF cannot do it: LaTeX refuses a command whose name begins with \end.
\ifdefined\DIFnomarkup\else\newenvironment{DIFnomarkup}{}{}\fi
%DIF The note a table taken whole carries; empty unless NOTES=1.
\providecommand{\DIFtablenote}[1]{}
%DIF the diff holds both revisions, so it holds the old index keys too,
%DIF and an old key that makeindex cuts in half stops the run. A diff
%DIF needs no index.
%DIF
%DIF Provided first: the revision the document is built beside may be older
%DIF than one of the three, and \renewcommand on a macro that is not there
%DIF stops the run.
\makeatletter
\providecommand{\cnameindexcmd}[1]{}
\providecommand{\cnameindexmenu}[1]{}
\providecommand{\cnameindexmenuname}[1]{}
\renewcommand{\cnameindexcmd}[1]{}
\renewcommand{\cnameindexmenu}[1]{}
\renewcommand{\cnameindexmenuname}[1]{}
\makeatother
%DIF the markup reaches section titles, and a bookmark is a PDF string.
%DIF A document without hyperref has no bookmarks, and no such command.
\providecommand{\pdfstringdefDisableCommands}[1]{}
\pdfstringdefDisableCommands{%
  \def\DIFadd#1{#1}\def\DIFdel#1{}%
  \def\DIFaddbegin{}\def\DIFaddend{}\def\DIFdelbegin{}\def\DIFdelend{}%
}
"""


# The pages that carry a change, written while the document is set, so a
# later step can keep those pages and drop the rest without looking at the
# ink. Every visible mark records the page it lands on: \DIFadd in both
# modes, \DIFdel only in the diff, where a deletion shows. The count is the
# document's own, stepped at each shipout, so a roman front matter or a
# restarted page number does not confuse it; LaTeX's abspage is still 0
# when a \write on the page runs. The \write is deferred to the shipout,
# which is where the page is known. Around marked text it is skipped in
# vertical mode, where a whatsit between paragraphs could move a page
# break, and taken before and after the text, so a change that starts a
# paragraph is still caught at its end. \DIFaddend is recorded in any
# mode: it is the only trace of a command latexdiff cannot mark inside, a
# figure whose width alone changed, and it sits between paragraphs as
# often as not, the way a \label does. \DIFaddbegin is not: before a
# figure that starts a new page it lands on the page before, and AN0023
# kept two pages too many with it. Wrapped at
# \begin{document}, after the notes and the red preamble have defined the
# commands it wraps.
#
# A change that starts a paragraph is recorded at the paragraph's first
# line as well: the mark skipped in vertical mode is taken by the
# para/begin hook, inside the paragraph, so a new paragraph that starts at
# the foot of a page and runs on keeps both pages. AN0035 lost page 52
# without it. The mark after the text clears a request no paragraph took.
#
# The \DIFaddend mark expands to nothing between the rows of a table.
# A \write there starts a cell, and the \caption, \cmidrule or \midrule
# that follows stops the run on "Misplaced \noalign"; AN0035 has four such
# places. Between two rows TeX is in vertical mode inside the alignment's
# own group, type 6, and both tests are expandable, so the mark is not
# \protected and its saved copy has a name of letters only: in a moving
# argument it expands to the command it wraps.
PAGES = r"""%DIF The pages that carry a change, one number per line in
%DIF \jobname.difpages: see PAGES in latexdiff-build.py.
\makeatletter
\newwrite\DIF@pagefile
\newcount\DIF@abspage
\newif\ifDIF@pagepending
\AddToHook{shipout/before}{\global\advance\DIF@abspage\@ne}
\AddToHook{para/begin}{%
  \ifDIF@pagepending
    \global\DIF@pagependingfalse\write\DIF@pagefile{\the\DIF@abspage}%
  \fi}
\newcommand{\DIF@page}{%
  \ifx\protect\@typeset@protect\ifvmode\global\DIF@pagependingtrue\else
    \write\DIF@pagefile{\the\DIF@abspage}%
  \fi\fi}
\newcommand{\DIF@pageafter}{%
  \ifx\protect\@typeset@protect\ifvmode\global\DIF@pagependingfalse\else
    \write\DIF@pagefile{\the\DIF@abspage}%
  \fi\fi}
\newcommand{\DIF@pagemark}{%
  \ifx\protect\@typeset@protect
    \ifnum\currentgrouptype=6 \ifvmode\else
      \write\DIF@pagefile{\the\DIF@abspage}%
    \fi\else
      \write\DIF@pagefile{\the\DIF@abspage}%
    \fi
  \fi}
\newcommand{\DIF@pagewrapmark}[1]{%
  \expandafter\let\csname DIF@pg@\expandafter\@gobble\string#1\endcsname#1%
  \edef#1{\noexpand\DIF@pagemark
    \expandafter\noexpand\csname DIF@pg@\expandafter\@gobble\string#1\endcsname}}
\newcommand{\DIF@pagewrap}[1]{%
  \expandafter\let\csname DIF@pg@\string#1\endcsname#1%
  \protected\edef#1##1{\noexpand\DIF@page
    \expandafter\noexpand\csname DIF@pg@\string#1\endcsname{##1}\noexpand\DIF@pageafter}}
\AtBeginDocument{%
  \immediate\openout\DIF@pagefile=\jobname.difpages\relax
  WRAP}
\makeatother
"""
PAGES_ADD = (r"\DIF@pagewrap\DIFadd\DIF@pagewrap\DIFaddFL"
             r"\DIF@pagewrapmark\DIFaddend\DIF@pagewrapmark\DIFaddendFL")
PAGES_DEL = r"\DIF@pagewrap\DIFdel\DIF@pagewrap\DIFdelFL"


# The document a bare run compares. Any other is named with --doc.
MANUAL = "docs/manual/tex/C47_R47_calc.tex"

# `--mode redline` writes the additions-only form: every insertion in red,
# every deletion dropped, so the page reads as the new text with the new
# parts marked. It was a pair of zsh scripts until this file took it over,
# and the two implementations had drifted -- the note redline knew the
# \char fix and nothing else did, the manual redline knew \href and the
# note one did not. One backend, two modes, so a rule is written once.
#
# The red-only preamble stays in its own file, docs/tools/
# appnote-redline-preamble.tex, which is where the key bands and the
# \DIFredon machinery live.
RED_PREAMBLE = "docs/tools/appnote-redline-preamble.tex"

# A note's own text commands. latexdiff treats an unknown command's
# argument as one opaque token, so without them a word added inside
# \ctext{} or \step{} is not marked at all. Longer rather than shorter:
# a macro left out is a change the redline does not show.
NOTE_TEXTCMD = (
    "revision,ctext,entry,cmd,cmdi,cmdmenu,menu,vr,reg,flag,screen,prog,"
    "lkey,hd,step,notetitle,noteshorttitle,mkey,fmkey,gmkey,grmenu,lit,file"
)

# What latexdiff leaves behind in a note's redline, and what to do with it.
# Each of these was measured on a real note; the comment says which case.
NOTE_FIXUPS = (
    # A deleted key label or badge would still show its empty frame: the
    # wrapper stays and only its text is emptied.
    (r"\\(?:mkey|fmkey|gmkey|menu|grmenu|vr|ctext|cmd|reg|lit|file|screen)"
     r"\{\\DIFdel\{[^{}]*\}\}", ""),
    # \lit is \lstinline, whose argument is verbatim: the mark has to sit
    # outside it, or the argument prints the markup.
    (r"\\lit\{\\DIFadd\{([^{}]*)\}\}", r"\\DIFadd{\\lit{\1}}"),
    # A new \cmidrule comes back split, which stops the build on "Argument
    # of \@@@cmidrule has an extra }". It draws a line and takes no mark.
    (r"\\cmidrule\\DIFadd\{(\([a-z]*\))\}\{\\DIFadd\{([0-9]+-[0-9]+)\}\}",
     r"\\cmidrule\1{\2}"),
    # A \cmidrule whose columns changed comes back with both ranges marked
    # inside its argument, and stops the build the same way: AN0035,
    # {4-7} becoming {4-5}. The new range is kept, unmarked.
    (r"\\cmidrule(\([a-z]*\))?\{\\DIFdelbegin \\DIFdel\{[0-9]+-[0-9]+\}"
     r"\\DIFdelend \\DIFaddbegin \\DIFadd\{([0-9]+-[0-9]+)\}\\DIFaddend \}",
     r"\\cmidrule\1{\2}"),
    # An argument that starts a continuation line comes back marked on its
    # own. In AN0035 it is the second capture name of a \shotpair, a file
    # name, and the build stops on a file that is not there. It takes no
    # mark; the caption after it shows one.
    (r"(?m)^(\s*)\{\\DIFadd\{([\w./-]+)\}\}(?=\{)", r"\1{\2}"),
    # A table header is set in capitals, and \MakeUppercase turns the
    # \color{red} of an insertion into \color{RED}, which is not a colour.
    # The header is left unmarked; its rows show the mark.
    (r"\\hd\{\\DIFadd\{([^{}]*)\}\}", r"\\hd{\1}"),
)



def _unmark_hd(body: str) -> str:
    """A table head cell with no marks inside: the new text only.

    \\hd goes through \\lsc to \\MakeUppercase, and a mark inside its
    argument runs the case change past the end of the cell. The rule in
    NOTE_FIXUPS covers a head that is wholly new; a changed word inside
    one, \\hd{UNIT 4} becoming \\hd{EPFX 4}, stopped AN0017 with "File
    ended while scanning use of \\__text_expand_loop:w". The rows below
    the head show the marks."""
    out, i = [], 0
    while (j := body.find(r"\hd{", i)) >= 0:
        k, depth = j + 4, 1
        while k < len(body) and depth:
            depth += {"{": 1, "}": -1}.get(body[k], 0)
            k += 1
        arg = body[j + 4:k - 1]
        if r"\DIF" in arg:
            arg = re.sub(r"\\DIFdelbegin.*?\\DIFdelend\s?", "", arg, flags=re.S)
            arg = re.sub(r"\\DIF(?:add|del)(?:begin|end)(?:FL)?\s?", "", arg)
            arg = re.sub(r"\\DIFdel(?:FL)?\{[^{}]*\}", "", arg)
            arg = re.sub(r"\\DIFadd(?:FL)?\{([^{}]*)\}", r"\1", arg)
        out.append(body[i:j] + r"\hd{" + arg + "}")
        i = k
    out.append(body[i:])
    return "".join(out)


def run(cmd: list[str], cwd: Path | None = None, quiet: bool = True,
        env: dict | None = None):
    return subprocess.run(
        cmd, cwd=cwd, text=True, env=env,
        stdout=subprocess.PIPE if quiet else None,
        stderr=subprocess.PIPE if quiet else None,
    )


def repo_root(start: Path) -> Path:
    out = run(["git", "rev-parse", "--show-toplevel"], cwd=start)
    if out.returncode:
        raise SystemExit("error: not inside a git checkout")
    return Path(out.stdout.strip())


def normalise(tex_dir: Path, pattern: str = "*.tex", warn: bool = False) -> int:
    r"""Make a temporary copy safe for latexdiff, and count the files
    touched. The source is left as its author wrote it.

    Two rules, both measured on a build that stopped:

    * `$a$$b$` is two maths groups to a reader and display maths to the
      parser, which loses the brace nesting on it. Written `$a${}$b$`,
      which renders the same. See DOUBLE_MATHS above.
    * `\char"007F` is split into `\char\DIFadd{"007F}`, which parts the
      number from the command: the AN0032 Character Set stopped on 26
      "Missing number" errors. `\symbol{"007F}` is the same glyph and
      one command with one argument, so the markup goes around it.
    * An accent such as `\.` takes the next character as its argument,
      and latexdiff can close its markup between the two: `\Y\. That`
      became `\DIFadd{\Y\. }That`, and the build stopped on "Argument
      of \TU\. has an extra }". Written `\.{T}`, which renders the same,
      the argument stays with its accent. See brace_accents below.

    With `warn`, an accent whose argument follows a space is reported:
    it renders, but rarely as meant.
    """
    n = 0
    for path in sorted(tex_dir.glob(pattern)):
        text = path.read_text(encoding="utf-8")
        fixed = re.sub(r'\\char"([0-9A-Fa-f]+)', r'\\symbol{"\1}',
                       text.replace("$$", DOUBLE_MATHS))
        fixed = brace_accents(fixed, Path(path.parent.name, path.name)
                              if warn else None)
        if fixed == text:
            continue
        path.write_text(fixed, encoding="utf-8")
        n += 1
    return n


# The accents TeX writes as a backslash and one character. Each takes the
# next character as its argument, after any spaces: `\. T` is a dot over
# the T. Code listings and \verb are left alone, where a backslash and a
# quote are the code's own.
_ACCENT_RE = re.compile(r"(?<!\\)\\([.'`^\"~=])(\s*)([^\s{}\\%])")
_VERBATIM_RE = re.compile(
    r"\\begin\{(lstlisting|verbatim|Verbatim)\}.*?\\end\{\1\}|\\verb(.).*?\2",
    re.DOTALL)


def brace_accents(text: str, report: Path | None = None) -> str:
    """The text with every accent's argument in braces, which renders
    the same and keeps the two together in latexdiff's markup. With
    `report`, an accent whose argument follows a space is printed as a
    warning with its file and line."""
    out, i = [], 0
    for m in list(_VERBATIM_RE.finditer(text)) + [None]:
        end = m.start() if m else len(text)
        chunk = text[i:end]

        def brace(a: re.Match) -> str:
            if report is not None and a.group(2):
                line = text.count("\n", 0, i + a.start()) + 1
                start = text.rfind("\n", 0, i + a.start()) + 1
                if "%" not in text[start:i + a.start()]:
                    print(f"WARNING: {report}:{line}: \\{a.group(1)} takes "
                          f"'{a.group(3)}' after a space as its argument, "
                          f"so it puts an accent on that character")
            return f"\\{a.group(1)}{{{a.group(3)}}}"

        out.append(_ACCENT_RE.sub(brace, chunk))
        if m:
            out.append(m.group(0))
            i = m.end()
    return "".join(out)


_TABLE_RE = re.compile(r"\\(begin|end)\{(" + "|".join(TABLE_ENVS) + r")\}")


def _blank_comments(text: str) -> str:
    """The text with every comment turned to spaces, the same length, so a
    position found in it is a position in the text."""
    out = []
    for line in text.split("\n"):
        i = 0
        while i < len(line):
            if line[i] == "\\":
                i += 2
                continue
            if line[i] == "%":
                line = line[:i] + " " * (len(line) - i)
                break
            i += 1
        out.append(line)
    return "\n".join(out)


def _tables(text: str) -> list[tuple[int, int, str]]:
    """The outermost table environments as (start, end, body): start at the
    \\begin, end past the \\end, so a table inside a cell goes with its own."""
    out, stack = [], []
    for m in _TABLE_RE.finditer(text):
        if m.group(1) == "begin":
            stack.append(m)
        elif stack:
            first = stack.pop()
            if not stack:
                out.append((first.start(), m.end(), text[first.end():m.start()]))
    return out


def _rows(body: str) -> list[tuple[str, int]]:
    r"""A table's rows as (text, cell separators), split at the \\ and the &
    at brace depth 0. A rule line counts as a row like any other, since both
    sides have it."""
    rows, cur, cells, depth, i = [], [], 0, 0, 0
    while i < len(body):
        c = body[i]
        if c == "\\":
            if depth == 0 and body.startswith("\\\\", i):
                rows.append((" ".join("".join(cur).split()), cells))
                cur, cells = [], 0
            else:
                cur.append(body[i:i + 2])
            i += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        elif c == "&" and depth == 0:
            cells += 1
        cur.append(c)
        i += 1
    rows.append((" ".join("".join(cur).split()), cells))
    return rows


def _rows_move(old_body: str, new_body: str) -> bool:
    """True where the two revisions of a table do not pair row for row: a
    row added, removed or moved, or a pair with a different number of
    cells. A pair with the same cells and other words is a cell edit, and
    latexdiff marks that inside the table."""
    a, b = _rows(old_body), _rows(new_body)
    match = difflib.SequenceMatcher(None, [r for r, _ in a], [r for r, _ in b],
                                    autojunk=False)
    for tag, i1, i2, j1, j2 in match.get_opcodes():
        if tag == "equal":
            continue
        if tag != "replace" or i2 - i1 != j2 - j1:
            return True
        if any(a[i][1] != b[j][1] for i, j in zip(range(i1, i2), range(j1, j2))):
            return True
        # Rows edited throughout hide a move: the block pairs row for row,
        # but a row's first cell, its key, turns up at another place in
        # it. Marked row by row, a moved last row leaves its deletion
        # before \bottomrule, and the table breaks (c43 !2070, 3.6).
        firsts_a = [_first(a[i][0]) for i in range(i1, i2)]
        firsts_b = [_first(b[j][0]) for j in range(j1, j2)]
        if any(x != y and x in firsts_b for x, y in zip(firsts_a, firsts_b)):
            return True
    return False


def _first(row: str) -> str:
    """A row's first cell, up to the first & at brace depth 0."""
    depth = 0
    for i, c in enumerate(row):
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        elif c == "&" and depth == 0 and (i == 0 or row[i - 1] != "\\"):
            return row[:i].strip()
    return row.strip()


_TABLE_END_RE = re.compile(
    r"\\DIFdelbegin(?:(?!\\DIFdelbegin).)*?\\DIFdelend\s*"
    r"(?=\\bottomrule|\\hline\s*\\end\{|\\end\{(?:tabularx|tabular|longtable)\})",
    re.S)


def drop_trailing_row_deletions(body: str) -> tuple[str, list[str]]:
    r"""Remove a deleted row that latexdiff leaves between a table's last
    \\ and its \bottomrule or \end, and return the text and how many.

    latexdiff comments out the & and \\ of a deleted row and keeps its
    text in \DIFdel. In the middle of a table that text joins the next
    row's first cell and the table compiles. After the last row it opens
    a cell of its own, \bottomrule lands inside it (Misplaced \noalign),
    and the build stops: a row moved up from the end of a table does
    exactly this. Such a table is normally taken whole (see
    whole_where_rows_move); this is the net for one the check misses. A
    deletion there cannot be drawn, so it goes, with a warning."""
    out, last, dropped = [], 0, []
    for m in _TABLE_END_RE.finditer(body):
        before = body[last:m.start()].rstrip()
        if not before.endswith("\\\\"):
            continue
        out.append(body[last:m.start()])
        text = re.sub(r"%DIFDELCMD[^\n]*|\\DIF(?:del|add)(?:begin|end)?\b", " ", m.group(0))
        dropped.append(" ".join(text.split())[:60])
        last = m.end()
    out.append(body[last:])
    return "".join(out), dropped


def _head(text: str, start: int) -> str:
    r"""A table's opening: the \begin, its environment name and the brace
    and bracket groups after it, the column specification among them."""
    m = re.match(r"\\begin\{[^}]*\}", text[start:])
    if not m:
        return ""
    i, depth, close = start + m.end(), 0, {"{": "}", "[": "]"}
    while True:
        while i < len(text) and text[i] in " \t":
            i += 1
        if i >= len(text) or text[i] not in close:
            return " ".join(text[start:i].split())
        opener, depth = text[i], 0
        for j in range(i, len(text)):
            if text[j] == opener:
                depth += 1
            elif text[j] == close[opener]:
                depth -= 1
                if depth == 0:
                    i = j + 1
                    break
        else:
            return " ".join(text[start:].split())


def _wrap(text: str, tables: list[tuple[int, int, str]],
          notes: list[str] | None = None) -> str:
    """Wrap each table in DIFnomarkup; with notes, put a \\DIFtablenote
    into the table's first row, so the source diff travels with it."""
    pairs = sorted(zip(tables, notes or [None] * len(tables)),
                   key=lambda p: p[0][0], reverse=True)
    for (start, end, _), note in pairs:
        table = text[start:end]
        if note is not None:
            table = _note_into_first_row(table, note)
        text = (text[:start] + "\\begin{DIFnomarkup}" + table
                + "\\end{DIFnomarkup}" + text[end:])
    return text


_NOTE_ESCAPES = {"\\": "\\textbackslash{}", "{": "\\{", "}": "\\}", "%": "\\%",
                 "#": "\\#", "&": "\\&", "$": "\\$", "_": "\\_",
                 "^": "\\textasciicircum{}", "~": "\\textasciitilde{}"}


def _table_note(old_body: str | None, new_body: str) -> str:
    """The text of a table's note: why it is unmarked, then its source
    diff, a minus per deleted line and a plus per added one. Escaped for
    \\pdfcomment, lines joined with ^^J as the paragraph notes are."""
    lines = ["This table is shown in its new form, unmarked: rows moved, came or went."]
    old = (old_body or "").splitlines()
    new = new_body.splitlines()
    diff = [" ".join(line.split())
            for line in difflib.unified_diff(old, new, lineterm="", n=0)
            if not line.startswith(("---", "+++", "@@"))]
    # A PDF string is limited to 32 767 bytes in some viewers, and the note
    # is UTF-16: cut well below, and say how much is left out.
    size = len(lines[0])
    for k, line in enumerate(diff):
        if size + len(line) > 6000:
            lines.append(f"... {len(diff) - k} more lines")
            break
        lines.append(line)
        size += len(line) + 1
    text = "^^J".join(lines)
    return "".join(_NOTE_ESCAPES.get(c, c) for c in text).replace("\\textasciicircum{}\\textasciicircum{}J", "^^J")


def _note_into_first_row(table: str, note: str) -> str:
    r"""Insert \DIFtablenote{note} before the first \\ of a table at
    brace depth 0, the end of its header row, so the note adds no line."""
    depth, i = 0, table.find("}") + 1
    while i < len(table):
        c = table[i]
        if c == "\\" and table.startswith("\\\\", i) and depth == 0:
            return table[:i] + "\\DIFtablenote{" + note + "}" + table[i:]
        if c == "\\":
            i += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        i += 1
    return table


def whole_where_rows_move(old_dir: Path, new_dir: Path, pattern: str) -> int:
    """Wrap in DIFnomarkup, on both sides, every table whose rows do not
    pair row for row between the revisions, and return how many there were
    on the new side. Tables are paired by their order in a file; where a
    file gained or lost a table, or exists on one side only, all of its
    tables are wrapped, since the pairing can no longer be trusted."""
    count = 0
    names = ({f.name for f in old_dir.glob(pattern)}
             | {f.name for f in new_dir.glob(pattern)})
    for name in sorted(names):
        old_file, new_file = old_dir / name, new_dir / name
        old_raw = old_file.read_text(encoding="utf-8") if old_file.exists() else ""
        new_raw = new_file.read_text(encoding="utf-8") if new_file.exists() else ""
        old_tabs = _tables(_blank_comments(old_raw))
        new_tabs = _tables(_blank_comments(new_raw))
        if old_file.exists() and new_file.exists() and len(old_tabs) == len(new_tabs):
            # A table whose opening changed, tabular to tabularx or another
            # column specification, is taken whole as well: latexdiff would
            # mark the \begin and \end themselves, and the table breaks.
            old_text, new_text = _blank_comments(old_raw), _blank_comments(new_raw)
            move = [_head(old_text, o[0]) != _head(new_text, n[0])
                    or _rows_move(o[2], n[2]) for o, n in zip(old_tabs, new_tabs)]
        else:
            move = [True] * max(len(old_tabs), len(new_tabs))
        old_wrap = [tb for k, tb in enumerate(old_tabs) if move[k]]
        new_wrap = [tb for k, tb in enumerate(new_tabs) if move[k]]
        if old_wrap:
            old_file.write_text(_wrap(old_raw, old_wrap), encoding="utf-8")
        if new_wrap:
            notes = []
            for k, tb in enumerate(new_tabs):
                if move[k]:
                    paired = (old_file.exists() and new_file.exists()
                              and len(old_tabs) == len(new_tabs))
                    notes.append(_table_note(old_tabs[k][2] if paired else None, tb[2]))
            new_file.write_text(_wrap(new_raw, new_wrap, notes), encoding="utf-8")
        count += len(new_wrap)
    return count


def published_name(root: Path, doc: Path) -> str:
    """The name a note's PDF publishes under. Looked up, never derived:
    the AN0032 Template is dated 2026-07-29 in its source name and
    2026-08-01 in its published one."""
    tsv = root / "docs/appnotes/sources/published.tsv"
    if tsv.exists():
        for line in tsv.read_text(encoding="utf-8").splitlines():
            cells = line.split("\t")
            if len(cells) >= 2 and cells[0] == doc.stem:
                return cells[1]
    return doc.stem


def build_note(root: Path, doc: Path, name: str, variant: str,
               paper: str, mark: str = "_Diff", margin: str | None = None,
               scale: str | None = None) -> tuple[int, Path, str]:
    """Build one note in `root` and return (exit code, the PDF, its pages).

    The note's own build, not a second one written here:
    build-note-100.sh is what publishes a note, and it stops on a LaTeX
    error and on a character the font does not have. The options are the
    ones docs/appnotes/Makefile takes, with its names: A4 after the
    published name for PAPER=a4, 115 for VARIANT=115 at 1.15, and the crop
    at MARGIN, 3 mm and 5 mm unless given.
    --scale and --margin win when given.
    """
    folder = root / doc.parent
    pub = published_name(root, doc) + mark + ("A4" if paper == "a4" else "")
    stem = pub + ("115" if variant == "115" else "")
    pdf = root / "docs/appnotes" / f"{stem}.pdf"
    scale = [scale or "1.15"] if variant == "115" else []
    r = run(["zsh", "../build-note-100.sh", f"{name}.ltx", f"../../{stem}.pdf"]
            + scale, cwd=folder, env=dict(os.environ, PAPER=paper))
    if r.returncode or not pdf.exists():
        print(f"ERROR: the note did not build\n{r.stdout}{r.stderr}",
              file=sys.stderr)
        return 1, pdf, ""
    m = re.findall(r"\((\d+) pages", r.stdout or "")
    pages = m[-1] if m else ""
    if variant != "crop":
        return 0, pdf, pages
    cropped = pdf.with_name(f"{pub}_Crop.pdf")
    margin = (margin or os.environ.get("MARGIN", "3,5")).split(",")
    c = run(["python3", str(root / "docs/tools/pdfcrop-uniform.py"),
             str(pdf), str(cropped)] + margin)
    if c.returncode or not cropped.exists():
        print(f"ERROR: the crop failed\n{c.stdout}{c.stderr}", file=sys.stderr)
        return 1, pdf, pages
    pdf.unlink()
    return 0, cropped, pages


def main(argv: list[str] | None = None) -> int:
    here = Path(__file__).resolve().parent             # docs/tools
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--old", default="upstream/master",
                   help="the revision to compare against (default: %(default)s)")
    p.add_argument("--new", default=None,
                   help="the revision to compare (default: the working tree)")
    p.add_argument("--merge", default=None,
                   help="test merge this branch onto --old and compare the result")
    p.add_argument("--doc", default=MANUAL,
                   help="the document to compare, as a path in the repository "
                        "(default: %(default)s). A .ltx under docs/appnotes/ "
                        "is an application note and is built as one")
    p.add_argument("--name", default=None,
                   help="job name of the document to write (default: the "
                        "document's own name with _Diff on it)")
    p.add_argument("--variant", default="crop",
                   help="passed to the build, as VARIANT= is (default: "
                        "%(default)s). A review reads on a screen, where the "
                        "margins of a printed page are in the way, so the "
                        "crop is the one worth keeping. Pass an empty value "
                        "for the uncropped PDF")
    p.add_argument("--font", default="",
                   help="passed to the manual's build, as FONT= is: heros sets "
                        "the body in TeX Gyre Heros and puts Heros in the name")
    p.add_argument("--paper", default=None,
                   help="passed to the build, as PAPER= is (default: a4 for the "
                        "manual, letter for a note)")
    p.add_argument("--margin", default=None,
                   help="passed to the build, as MARGIN= is: the crop's edge "
                        "in millimetres")
    p.add_argument("--scale", default=None,
                   help="passed to the build, as SCALE= is: magnify the page "
                        "about its centre")
    p.add_argument("--mode", default="diff", choices=("diff", "redline"),
                   help="diff marks both sides on a tinted band and can take "
                        "a note per paragraph; redline sets every insertion "
                        "in red and drops the deletions, so the page reads as "
                        "the new text with the new parts marked (default: "
                        "%(default)s)")
    p.add_argument("--notes", action="store_true",
                   help="a note per changed paragraph, holding its source diff")
    p.add_argument("--keep", action="store_true",
                   help="keep the temporary checkouts, for a look at the diff source")
    args = p.parse_args(argv)

    root = repo_root(here)
    # A checkout without an upstream remote takes origin/master, as the Makefiles do.
    if args.old == "upstream/master" and run(["git", "rev-parse", "--verify", "-q", "upstream/master"], cwd=root).returncode:
        args.old = "origin/master"
    # The tool sits in docs/tools, beside the two other files the manual
    # and the notes both run; the manual it builds is found from the
    # checkout, not from where the file lives.
    manual = root / "docs/manual"
    doc = Path(args.doc)
    if doc.is_absolute():
        doc = doc.relative_to(root)
    if not (root / doc).exists():
        print(f"ERROR: no document {doc}", file=sys.stderr)
        return 2
    # A note is built by build-note-100.sh, which is zsh; the manual's own
    # Makefile is not. Named here rather than left to fail as a missing
    # file deep in the build.
    note = doc.parts[:2] == ("docs", "appnotes")
    for tool in ("latexdiff", "git") + (("zsh",) if note else ()):
        if shutil.which(tool) is None:
            print(f"ERROR: {tool} not on PATH", file=sys.stderr)
            return 2
    name = args.name or f"{doc.stem}_{'Redline' if args.mode == 'redline' else 'Diff'}"
    tmp = Path(tempfile.mkdtemp(prefix="c47diff-"))
    worktrees: list[Path] = []
    # The diff source, written beside the document it is built from. In
    # the working tree it is the one file of this run that git would see,
    # and a stray *_Diff.ltx in a note folder is a note the Makefile
    # would build, so it goes again unless --keep asked for it.
    sources: list[Path] = []

    def worktree(rev: str, name: str) -> Path:
        path = tmp / name
        r = run(["git", "worktree", "add", "-q", "--detach", str(path), rev], cwd=root)
        if r.returncode:
            print(f"ERROR: no revision {rev!r}\n{r.stderr}", file=sys.stderr)
            raise SystemExit(2)
        worktrees.append(path)
        return path

    def snapshot(rev: str, name: str) -> Path:
        # The files of a revision, read out of the repository with
        # `git archive`. Nothing is written into .git, where
        # `git worktree add` records its checkout, so a run without
        # --merge works in a checkout it may not write to.
        # --merge keeps the worktree: the test merge needs a checkout.
        # `tar -m`: each file takes the time of the run, as in a checkout.
        # With the commit's time luaotfload takes its cached font as
        # current, and the cache names the font file of the run before,
        # in a folder that is gone.
        path = tmp / name
        path.mkdir()
        tar = subprocess.run(["git", "archive", "--format=tar", rev],
                             cwd=root, capture_output=True)
        if tar.returncode:
            print(f"ERROR: no revision {rev!r}\n{tar.stderr.decode(errors='replace')}",
                  file=sys.stderr)
            raise SystemExit(2)
        if subprocess.run(["tar", "-x", "-m", "-C", str(path)],
                          input=tar.stdout).returncode:
            print(f"ERROR: revision {rev!r} does not unpack into {path}", file=sys.stderr)
            raise SystemExit(2)
        return path

    try:
        old = snapshot(args.old, "old")
        # The PDF keeps its name, which CI takes as its artefact. Outside CI a
        # copy states what it was compared against: _vs_OLD_ and the first
        # eight digits of OLD's commit, the default one included.
        vs = "_vs_OLD_" + run(["git", "rev-parse", "--short=8", f"{args.old}^{{commit}}"],
                              cwd=root).stdout.strip()
        # A document the old revision has not got has nothing to compare
        # with: `make redline` takes the same path.
        if not (old / doc).exists():
            print(f"{doc.name} is not in {args.old}, no {args.mode}")
            return 0
        if args.merge:
            new = worktree(args.old, "new")
            r = run(["git", "-c", "submodule.recurse=false", "merge",
                     "--no-commit", "--no-ff", args.merge], cwd=new)
            if r.returncode:
                print(f"ERROR: {args.merge} does not merge onto {args.old} "
                      f"without conflict:\n{r.stdout}{r.stderr}", file=sys.stderr)
                return 2
            print(f"test merged {args.merge} onto {args.old}")
        elif args.new:
            new = snapshot(args.new, "new")
        else:
            new = root                                  # the working tree

        # The working tree belongs to whoever is reading the diff, so the
        # `$$` parting happens in the temporary checkouts only. A note
        # carries the same pattern for the same reason, so it gets the
        # same treatment, over its own folder.
        where, pattern = (("docs/manual/tex", "*.tex") if not note
                          else (str(doc.parent), "*.ltx"))
        n_old = normalise(old / where, pattern)
        new_doc = new / doc
        if args.merge or args.new:
            n_new = normalise(new / where, pattern, warn=True)
        else:
            # The new side is the working tree, which belongs to whoever
            # is reading the diff and is never written to. latexdiff only
            # reads it -- `--flatten` puts the chapters into the diff
            # file, and the build compiles that -- so a parted copy of
            # the sources is enough, and the tree keeps what it has.
            copy = tmp / "worktree" / where
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(new / where, copy)
            n_new = normalise(copy, pattern, warn=True)
            new_doc = copy / doc.name
        if n_old or n_new:
            print(f"parted `$$` in {n_old + n_new} file(s)")

        # A table whose rows come or go is taken whole on both sides; the
        # others are marked inside, cell by cell, in either mode.
        new_where = new / where if (args.merge or args.new) else copy
        n_tables = whole_where_rows_move(old / where, new_where, pattern)
        if n_tables:
            print(f"{n_tables} table(s) taken whole, a row added or removed or the opening changed")

        # Safe by the rule above: everything the new tree defines, in
        # the shared styles or in the document itself. `fresh` is what
        # this revision adds on its own, which stays unsafe and is
        # marked yellow further down.
        own_new = defines(f for f in sorted(Path(new / where).glob(pattern))
                          if f.name != f"{name}{doc.suffix}")
        styles_new = defines(sorted((new / "docs/styles").glob("*.sty")))
        known_old = defines(sorted((old / "docs/styles").glob("*.sty"))
                            + sorted(Path(old / where).glob(pattern)))
        fresh = {n: a for n, a in own_new.items()
                 if n not in known_old and n not in styles_new}
        # The other end of the same question: a command this revision
        # deletes is undefined in the tree the diff is built from, so
        # latexdiff comments the deleted line out and the page shows the
        # new side alone -- a rename reads as a plain addition, and the
        # note for it holds one half. Its own definition comes back in
        # the preamble, which is enough to run it inside the markup, as
        # long as it does not call something else that went with it.
        # The document's own files come first: where a name is defined
        # in both, the document's definition is the one it ran with. The
        # styles hold every document's commands, and an application
        # note's \keys (a display block, \par first) is not the
        # manual's \keys (\texttt).
        removed = definitions(
            sorted(Path(old / where).glob(pattern))
            + sorted((old / "docs/styles").glob("*.sty")),
            set(known_old) - set(styles_new) - set(own_new))
        # A restored definition may call another restored one -- \mmenu
        # is \cnameindexmenumenu plus \rmenu, and a revision that adds
        # the family adds all three. TeX resolves a name when it is used,
        # not when it is defined, so they may come back together. What
        # cannot come back is a definition calling a *local* command that
        # neither tree has: an application note's \renewcommand of a
        # shared name reaches for the note's own macros, and the manual
        # has none of them.
        known_now = set(styles_new) | set(own_new)
        removed = {
            n: t for n, t in removed.items()
            if all(called in removed or called in known_now
                   or called not in known_old
                   for called in re.findall(r"\\([A-Za-z@]+)", t))
        }
        # The core is the floor only where the new tree has no styles: with
        # them, a core command the styles no longer define stays unsafe unless
        # its definition came back above, or a deleted call of it is kept live
        # and is undefined at build time.
        safe = ((set(styles_new) | set(own_new) | set(removed)
                 | (set() if styles_new else SAFE_CORE))
                - set(fresh) - UNSAFE_CMDS)
        if removed:
            print("restored, the commands this revision deletes: "
                  + ", ".join(f"\\{n}" for n in sorted(removed)))

        diff = tmp / "diff.tex"
        # --type: the diff colours the glyphs and the preamble then paints
        # bands behind them; the redline sets its own colour, so it takes
        # latexdiff's plain markup and the red-only preamble decides.
        # --math-markup=whole marks a changed display equation as a whole,
        # the old one deleted and the new one added. With off, a new
        # equation came through unmarked and a deleted one vanished.
        cmd = ["latexdiff", "--flatten", "--math-markup=whole",
               *(["--type=CFONT"] if args.mode == "diff"
                 # --preamble replaces latexdiff's own markup definitions.
                 # Appended to the document instead, the file's
                 # \providecommand would find them already there and do
                 # nothing, and the deletions would come back struck out.
                 else [f"--preamble={root / RED_PREAMBLE}"]),
               f"--append-safecmd={','.join(sorted(safe))}",
               # A URL is not text. latexdiff marks inside \href's first
               # argument by default, which writes `\href{\DIFadd{https://…}}`
               # and takes the closing brace of the second group with it: the
               # run stops on an input stack overflow, or on a conditional it
               # never closes. Excluded, the link is taken whole and the words
               # it shows are still marked.
               "--exclude-textcmd=href",
               # A note's own text commands, so a word added inside one is
               # marked. The manual's are in the safe list above.
               *([f"--append-textcmd={NOTE_TEXTCMD}"] if note else []),
               # A note's redline marks its tables, ntable and ftable as
               # well: the \cmidrule and \hd entries of NOTE_FIXUPS are for
               # exactly that. Everywhere else the list is the same in both
               # modes.
               *(["--config", "PICTUREENV=" + PICTURE_ENV]
                 if not (note and args.mode == "redline") else []),
               str(old / doc), str(new_doc)]
        print("latexdiff …", flush=True)
        r = subprocess.run(cmd, text=True, stdout=diff.open("w"),
                           stderr=subprocess.PIPE)
        if r.returncode or not diff.stat().st_size:
            # latexdiff's own message names the cause, a missing Perl
            # module or an option it refuses; its warnings otherwise stay
            # out of the log.
            tail = r.stderr.strip().splitlines()[-5:]
            print("ERROR: latexdiff failed" + "".join("\n  " + l for l in tail),
                  file=sys.stderr)
            return 1
        body = diff.read_text(encoding="utf-8")
        if fresh:
            head, sep, text = body.partition(r"\begin{document}")
            text, flagged = flag(text, fresh)
            body = head + sep + text
            if flagged:
                print("yellow, the commands this revision brings: "
                      + ", ".join(f"\\{n} ×{c}"
                                  for n, c in sorted(flagged.items())))
        # Counted in the document, not in the preamble latexdiff writes:
        # that defines the same six macros, so two identical revisions
        # came out as eight spans.
        marks = len(re.findall(r"\\DIF(?:add|del)(?:begin|end)?\b",
                               body.split(r"\begin{document}", 1)[-1]))
        # Built in the new tree, not in the current one. The style files
        # are part of what a branch changes -- c47design.sty is where
        # \RequirePackage{bm} arrived -- and they are loaded by name from
        # TEXINPUTS, so a build beside the old styles meets new text with
        # an old preamble. The figures and tex/programs go the same way.
        body, dropped = drop_trailing_row_deletions(body)
        for row in dropped:
            print(f"warning: a deleted last table row is left out, it cannot "
                  f"be drawn: {row}", flush=True)
        target = new / doc.with_name(f"{name}{doc.suffix}")
        if note:
            body = _unmark_hd(body)
        if args.mode == "redline":
            # The red-only rules went to latexdiff above; this adds only
            # what both modes need.
            # In the redline \DIFunknown prints through \DIFadd, which
            # NOTES already collects; its own collecting copy would list
            # each new command twice in the note.
            preamble = (PREAMBLE
                        + (NOTES + "\\makeatletter\\let\\DIFunknown"
                           "\\DIF@origunknown\\makeatother\n"
                           if args.notes else "")
                        + PAGES.replace("WRAP", PAGES_ADD))
            for pattern, replacement in NOTE_FIXUPS if note else ():
                body = re.sub(pattern, replacement, body)
        else:
            preamble = (PREAMBLE + HIGHLIGHT + (NOTES if args.notes else "")
                        + PAGES.replace("WRAP", PAGES_ADD + PAGES_DEL))
        if removed:
            preamble += ("%DIF The commands this revision deletes, defined as the\n"
                         "%DIF old revision had them, so a deleted line still runs.\n"
                         + "\n".join(removed[n] for n in sorted(removed)) + "\n")
        target.write_text(
            body.replace(r"\begin{document}", preamble + r"\begin{document}", 1),
            encoding="utf-8")
        sources.append(target)
        if args.mode == "redline" and note:
            # A revision row whose description was deleted would print as
            # a number and a date beside nothing. The rule needs the file,
            # so it runs on what was just written.
            run(["python3", str(root / "docs/tools"
                                / "appnote-redline-drop-revisions.py"),
                 str(target)])

        print(f"{marks} markup spans; building {name} …", flush=True)
        if note:
            code, pdf, pages = build_note(
                new, doc, name, args.variant, args.paper or "letter",
                "_Redline" if args.mode == "redline" else "_Diff",
                args.margin, args.scale)
            if code:
                return code
            out = root / "docs/appnotes" / pdf.name
            marked = new / doc.parent / f"{name}.difpages"
        else:
            build_dir = new / "docs/manual"
            for stale in build_dir.glob(f"tex/{name}.*"):
                if stale.suffix != ".tex":
                    stale.unlink()
            (build_dir / f"{name}.pdf").unlink(missing_ok=True)
            paper = args.paper or "a4"
            make_args = ["make", "pdf", f"DOC={name}", f"VARIANT={args.variant}",
                         f"FONT={args.font}", f"PAPER={paper}"]
            # Left out where they are not given, so the Makefile's own
            # defaults stand rather than an empty value overriding them.
            if args.margin is not None:
                make_args.append(f"MARGIN={args.margin}")
            if args.scale is not None:
                make_args.append(f"SCALE={args.scale}")
            build = run(make_args, cwd=build_dir)
            log = build_dir / "tex" / f"{name}{'Heros' if args.font else ''}{'Letter' if paper == 'letter' else ''}.log"
            pages = ""
            if log.exists():
                m = re.findall(r"\((\d+) pages",
                               log.read_text(encoding="utf-8", errors="replace"))
                pages = m[-1] if m else ""
            if build.returncode:
                dest = manual / "tex" / log.name
                if log.resolve() != dest.resolve():
                    shutil.copy2(log, dest)
                print(f"ERROR: the build failed, see tex/{log.name}",
                      file=sys.stderr)
                return 1
            # The crop step appends _Crop to the job name, so the file is
            # C47_R47_calc_Diff_Crop.pdf: one underscore before each suffix,
            # the same rule twice rather than a spelling of its own. Older
            # checkouts crop without the underscore, and are accepted.
            # FONT and PAPER put Heros and Letter in the job name, as they do
            # for `make pdf', and VARIANT=115 adds 115.
            job = (name + ("Heros" if args.font else "")
                   + ("Letter" if paper == "letter" else ""))
            tail = {"crop": "_Crop", "115": "115"}.get(args.variant, "")
            built = job + tail
            if not (build_dir / f"{built}.pdf").exists():
                built = job + ("Crop" if args.variant == "crop" else tail)
            pdf = build_dir / f"{built}.pdf"
            out = manual / pdf.name
            marked = build_dir / "tex" / f"{job}.difpages"
        if pdf != out:
            shutil.copy2(pdf, out)
        print(f"wrote {out}{f' ({pages} pages)' if pages else ''}")
        # The changed pages beside the PDF, for `make ... changed': the
        # crop keeps every page in its place, so the numbers hold for it.
        if marked.exists():
            nums = sorted({int(n) for n in marked.read_text().split() if n.isdigit()})
            out.with_suffix(".pages").write_text(" ".join(map(str, nums)) + "\n")
            print(f"changes on {len(nums)} pages, listed in {out.with_suffix('.pages').name}")
            # A note is built in its own folder, in the work tree, and the
            # note build removes its other work files but not this one.
            if not args.keep:
                marked.unlink()
        if not os.environ.get("CI"):
            copy = out.with_name(f"{out.stem}{vs}{out.suffix}")
            shutil.copy2(out, copy)
            print(f"copied to {copy.name}")
        return 0
    finally:
        if args.keep:
            print(f"temporary checkouts kept under {tmp}")
        else:
            for src in sources:
                src.unlink(missing_ok=True)
            for path in worktrees:
                run(["git", "worktree", "remove", "--force", str(path)], cwd=root)
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
