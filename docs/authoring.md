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
* `\cmdmenu{X}`: the on-screen soft-key label, often shorter:
  `\cmd{ASSIGN}` for the catalog name, `\cmdmenu{ASN}` for the key.
* `\cmdM{$…$}`: the same for a maths argument.
* `\menu{X}`, `\flag{X}`, `\vr{X}`, `\key{X}` and the shift forms for
  menus, flags, variables and keys.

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

## Where the tree-specific guides are

* The manual: [`manual/doc/authoring.md`](manual/doc/authoring.md) for
  its markup, its style framework and the RefDB47 make targets;
  [`manual/README.md`](manual/README.md) for the build.
* The application notes: [`appnotes/BUILD.md`](appnotes/BUILD.md) for
  the build targets and what each one publishes.
