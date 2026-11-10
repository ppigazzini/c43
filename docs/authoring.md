# Authoring C47/R47 documents

The conventions that bind every document under `docs/`: the owner's
manual in [`manual/`](manual/) and the application notes in
[`appnotes/`](appnotes/). The two look different by design, and each
has its own guide for that. What they do not differ on is what a piece
of markup means and how prose is written, and that is what this file
covers.

The two trees share the style layer in [`styles/`](styles/), the
reference tables in [`refdb47/`](refdb47/), and they cross-reference
each other, so a difference in these conventions is visible to anyone
reading both.

## Verify every claim against a source

A local PDF (HP-42S OM or PE&T, HP-15C AFH, an existing note), the
c43/wp43 source trees, an audit's corrigendum, or another part of the
same document. If the source does not state it, do not write it. A
confident wrong claim is worse than a marked gap: past ones have cost
several reviewer audit rounds.

## Name what the calculator shows with the naming macros

[`styles/c47names.sty`](styles/c47names.sty) is the shared vocabulary,
loaded by the manual and by `c47appnote.sty` alike. It marks what a
piece of text **is**, leaving each tree to decide how it looks.

* `\cmd{X}`: the catalog or PEM identifier, the form `rejig` round-trips.
* `\cmdmenu{X}`: the on-screen softkey label, often shorter:
  `\cmd{ASSIGN}` for the catalog name, `\cmdmenu{ASN}` for the key.
* `\menu{X}`, `\flag{X}`, `\vr{X}`, `\key{X}` and the shift forms for
  menus, flags, variables and keys. `\cmd`, `\cmdmenu`, `\menu`,
  `\flag` and the key macros are each validated against RefDB47, in
  three separate namespaces — a name exempt as a menu is still checked
  as a command.

Never `\texttt{}` for a name the calculator shows. Only the arguments
of these macros are validated against RefDB47, so a name in `\texttt`
goes unchecked: an invented `+NRM` setting survived in two chapters
that way until a reviewer found it in 2026-09. The checkers run over
the manual today and can be pointed at the notes once they use the
macros throughout.

## British spelling, logical quoting

Colour, centre, `-ize`. This is the variant `AGENTS.md` §8.3 asks for
in what we send upstream, and `-ize` is the Oxford form and British, so
`factorize` rather than `factorise`. Some `-ise` spellings predate the
rule and are left where they are; match the rule in new text rather
than rewriting old paragraphs.

Softkey is one word. It names the six keys F1 to F6 under the screen
and the labels above them: a softkey, the softkeys, a softkey label.
Never write soft-key. Write soft key, two words, only where the key
itself is soft.

Soft menu is two words: a soft menu, the soft menus. Never write
soft-menu, and write softmenu only where it is a firmware identifier,
such as `softmenus.c`.

The faceplate is the printed front a calculator is made with: the
R47 has its own, the DM42 and the DM42n have theirs. The bezel is the
C47 overlay for a DM42 or DM42n, placed on top of the faceplate or in
its place. Do not use bezel for anything else: the area around the
display is the black border of the display.

The keys are keys, not buttons. Button stays in a fixed expression,
such as radio button or panic button, and for a button of a user
interface on a computer screen.

Quote prose with `\enquote{…}` (`csquotes`), never a typed `"…"` or
`` `` '' ``. A typed pair sets both marks as closing ones. `\enquote`
applies the marks and the punctuation placement automatically, and the
placement is logical: a comma or full stop sits outside the closing
mark unless it was part of what was quoted. That matters here because a
quotation is often the calculator's own text, character for character.

Both trees declare the same setting, the manual through
`\usepackage[british]{babel}` with `[style=british]{csquotes}`, a note
through `\documentclass[british]` with the csquotes line in
`c47appnote.sty`. A note that omits the class option gets babel's
default instead.

Nothing in the build catches a spelling slip. Check one locally before
submitting, for example `aspell --lang=en_GB --mode=tex <file>` or
`hunspell -d en_GB -t < <file>`.

## What CI does with a documentation change

The pipeline is gated by path, as a positive list in `.gitlab-ci.yml`:
the firmware jobs run for `src/`, `res/`, `dep/`, the top-level
`tools/` and the build files, and the `manual` job runs for
`docs/manual/`, `docs/styles/`, `docs/tools/`, `docs/refdb47/data/` and
`docs/refdb47/tools/`. A change to a note, or to this file, runs
nothing.

Two pipelines run for a branch with a merge request open, and they are
gated differently.

* The **push** pipeline compares against the previous push, so the list
  above applies to it directly. A change under `docs/manual/`,
  `docs/styles/`, `docs/tools/` or `docs/refdb47/` costs the one
  `manual` job, and a change to a note or to this file creates no
  pipeline at all.
* The **merge request** pipeline compares the whole branch against
  `master`, not against the previous push, so it runs every job that
  any commit on the branch matches. A branch that touches
  `.gitlab-ci.yml` therefore runs the full firmware build on every
  push for as long as the merge request is open, because that file is
  in both path lists.

**Create a branch with `git push -o ci.skip`**, which skips both
pipelines. GitLab has no previous state to compare a new branch with,
so without it every rule matches.

The checker scripts are in the list on purpose. A change to
`docs/refdb47/tools/` can turn a clean document into a failing one, or
the reverse, without a line of the document moving.

## Where the tree-specific guides are

* The manual: [`manual/authoring.md`](manual/authoring.md) for
  its markup, its style framework and the RefDB47 make targets;
  [`manual/README.md`](manual/README.md) for the build.
* The application notes: [`appnotes/BUILD.md`](appnotes/BUILD.md) for
  the build targets and what each one publishes.
