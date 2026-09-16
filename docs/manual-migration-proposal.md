# Proposal: one home for the project's LaTeX documents

**Status: draft, for discussion.** Nothing in this merge request moves
any code. It adds this document and one set of measurements, so the
question can be discussed against something concrete.

## What is being asked

Two things, and they are separable. The second does not depend on the
first being answered yes.

1. **Would you host the C47/R47 owner's manual in this repository**, as
   `docs/manual/`, beside `docs/appnotes/`? It is a LaTeX document that
   builds with TeX Live and nothing else. It is published today at
   <https://gitlab.com/h2x/c47-wiki>.

2. **Would you like its source files as the basis of an official user
   manual?** That is a bigger question than hosting, and the title, the
   byline and who arbitrates content come with it. If the answer
   is no, hosting it as a community document works and nothing else
   changes.

A user manual is a different document from the project's reference
documentation, and this is not offered in place of any of it.

## Why ask at all

This repository already publishes one family of LaTeX documents: 28
application notes, with their own style package and build script. The
manual is a second family. Whatever gets written next will be a third.

`c47names.sty` was the first piece shared between the two. It works: the
file is owned here, vendored into the wiki, and a `make check-c47names`
target catches drift. But one shared file already costs a copy and a
check, and a second would cost another. So in practice the two families
share almost nothing today, including the vocabulary they are both
written in.

## What this repository would get

The manual comes with checkers that validate `\cmd`, `\menu`, `\flag`
and key legends against this firmware's own `items.c`, `softmenus.c`,
`assign.c` and `defines.h`. **None of that is specific to the book.**
They check the vocabulary, so they work on any document written in it,
and the application notes are moving to LaTeX and to that vocabulary.

That is not a promise. `docs/appnote-checker-findings.md` in this merge
request is the result of running them over the six `.ltx` notes as they
are today, from separate checkouts, with nothing moved. In summary:

* **16 real keystroke errors**, of which 13 enter a variable name in the
  wrong case, so the sequence as printed creates `X` where the prose
  writes `x`. Variable lookup is case-sensitive.
* **One glyph error invisible to proofreading.** AN0023 1.2 writes the
  soft keys as `E(φ,m)`, `F(φ,m)`, `Z(φ,m)`. The firmware spells them
  with U+03D5 `ϕ`, and `Ζ(ϕ,m)` with a Greek capital Zeta.
* Two notes are already clean: AN0023 1.0 and AN0029 First Steps.

The findings document also names three false positives and one
unresolved case that were **our** bugs, since fixed. It seemed better to
report them than to present the run as cleaner than it was.

**Those notes benefit whether or not the manual ever moves.** The
findings are yours to use either way.

## What it would cost

| question | answer |
|---|---|
| How big is the manual? | 115 files, 0.76 MB of sources, against this repository's 1.68 GiB pack |
| What does it need to build? | TeX Live, nothing else |
| New tooling to install? | None. No Python, no pixi, no rejig, no t47, no database |
| Licence clash? | No. Manual GFDL-1.3+, notes GFDL-1.3-or-later, code GPL-3.0-only. `docs/appnotes` is already a differently-licensed tree here |
| CI? | One job on the same `texlive/texlive:latest` image the manual uses today |

The manual's CI currently shallow-clones this repository on every run
only to fetch `res/fonts/C47__*.ttf`. Hosted here, that clone disappears.

## Proposed layout

```
docs/
  styles/        shared: c47names.sty, c47appnote.sty, and the manual's design layer
  appnotes/      unchanged, except that its sources/style/ moves up to docs/styles/
  manual/        the book
  refdb47/       shared reference data and the checkers, serving both families
```

`docs/refdb47/` sits beside both document trees rather than inside
`docs/manual/`, because the same checker run that validates a chapter
validates an application note.

Moving `docs/appnotes/sources/style/` up one level is the only change
the notes feel. Measured against !1776, it is three lines: the
`TEXINPUTS` in `build-note-100.sh`, and two path mentions in the style
README. `build-note-115.sh` needs nothing, because it delegates.

## The reference data

The checkers read tables parsed from this firmware's own source. They
would be committed under `docs/refdb47/data/`, about 1.10 MB of TSV, so
that running a checker needs Python and the tracked files and nothing
else.

The generator, RefDB47, is a separate GPL-3.0 project. Three ways to
relate it to this repository, and the choice is yours:

1. **It stays separate and only its output is committed here.** Smallest
   ask, and the one we would open with. Nobody here installs anything.
2. **It becomes a submodule.** You would track the exact tool revision
   that produced the data, at the cost of a `.gitmodules` entry everyone
   sees and a toolchain to run it.
3. **It moves into this repository entirely.** Cleanest end state, and
   it removes a submodule pointing back at c43. But it hands you a
   Python project and a database schema you have not asked for.

One column is deliberately excluded from what would be committed:
hand-written descriptions that did not originate in this project and are
not ours to redistribute. No checker uses it. Having it here *would*
help anyone writing documentation, so it is worth asking about
separately rather than assuming the answer.

## Two things already done, so they are not promises

* **The export can leave that column out.** RefDB47 gained
  `export tsv --no-curated`, which omits it from the three tables where
  it appears. The column is last in each, so dropping it is a suffix
  truncation and consumers notice nothing. Verified: the default export
  is byte-identical to before, and the manual's checkers still succeed
  against the reduced set: 3250 `\cmd` uses with 0 unknown and 0
  unresolved, 264 `\menu` uses with 0 bad, 480 key legends with 0
  findings.
* **The manual's checkers already run from a plain tracked directory**,
  with no sibling checkout and no database, given only the TSVs. That is
  what makes the layout above possible without anyone here installing
  anything.

## One cost this would create

The eight build jobs here have no `changes:` gating, so once
`docs/manual/` exists a chapter typo would run a macOS build. The
migration causes that, so the fix belongs with it: a positive
`changes:` include list on the firmware jobs, since GitLab's matcher has
no negation. It would also save minutes on the docs-only commits already
being made today.

If you would rather not touch the firmware jobs at all, the manual can
follow the appnote model instead, built by hand with the PDF committed.

## Sequencing

This waits on **!1776**. That merge request introduces
`build-note-100.sh` and reworks the key-legend handling in
`c47appnote.sty`, which are exactly the files the style move touches.

## What is yours to decide

* Which of the three routes for the reference data.
* Whether this becomes the project's official user manual, and the title
  and byline that follow.
* Who arbitrates the manual's content after a move.
* Whether the firmware jobs get a `changes:` list, or the manual is
  built by hand.
* Whether `docs/manual/` contains the built PDF on every release or only
  on tagged ones.

Nothing here is settled. If the answer to the first question is no, the
findings document is still useful on its own.
