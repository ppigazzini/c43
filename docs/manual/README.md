# C47 & R47 Calculator — Unofficial Owner's Manual — Source Bundle

A ~260-page LaTeX manual for the SwissMicros C47 (DM42 / DM42n) and
R47 calculator firmware.

The title still says *Unofficial*. Whether it stays is the open question
of the merge request that brought the document here, and it is the
maintainers' to answer.

**Writing for the manual?** Start with [`doc/authoring.md`](doc/authoring.md)
— the contributor orientation (conventions in one minute, the `.sty`
framework, the RefDB47 tool recipes, how to submit). This file is the
build-and-inventory half; that one is the authoring half.

**See also:** [`doc/refdb47.md`](doc/refdb47.md) for the RefDB47
integration (`\menuimage`, `\cmd` checker, `\rpnprogram` checker, key
checker), [`../refdb47/README.md`](../refdb47/README.md) for the tables
themselves, and [`../styles/README.md`](../styles/README.md) for the
style layer this shares with `docs/appnotes/`.

## Building

TeX Live and nothing else. No Python, no pixi, no database, no network.

On Windows that comes from MSYS2, where the package prefix follows the
shell: `mingw-w64-ucrt-x86_64-` in a UCRT64 prompt,
`mingw-w64-x86_64-` in MINGW64.

```sh
pacman -Syu                  # update first, and reopen the shell if asked
pacman -S mingw-w64-ucrt-x86_64-texlive-core \
          mingw-w64-ucrt-x86_64-texlive-latex-recommended \
          mingw-w64-ucrt-x86_64-texlive-latex-extra \
          mingw-w64-ucrt-x86_64-texlive-fonts-recommended \
          mingw-w64-ucrt-x86_64-texlive-pictures \
          mingw-w64-ucrt-x86_64-texlive-luatex \
          mingw-w64-ucrt-x86_64-texlive-extra-utils \
          mingw-w64-ucrt-x86_64-texlive-fonts-extra
```

`extra-utils` is there for `latexmk`, which `make pdf` drives.
`makeindex`, which `imakeidx` calls for the Command Index, comes with
`texlive-core`. `fonts-extra` carries Noto Sans Mono, one of the two
faces the listing fallback in `tex/C47_R47_calc.tex` reaches for; the
other, TeX Gyre DejaVu Math, is in `fonts-recommended`. Without Noto
the fallback has an empty slot and the run stops in
`luaotfload-fallback.lua`.

The `texlive-full` group works too and installs 36 packages, 17 of them
language support this document has no use for. The seven above were
measured on MSYS2 with TeX Live 2026: every class and package the
manual loads resolves under `kpsewhich`. That measurement covers
availability rather than a complete build.

```sh
cd docs/manual
make pdf       # latexmk runs lualatex until refs converge (3 passes);
               #   the PDF lands beside this file and is gitignored
make watch     # rebuild on every source change
make clean     # remove aux files in tex/
make distclean # remove aux files AND the PDF
```

Two things come from outside this directory and both are in this
repository, so nothing has to be installed for them:

* `docs/styles/` holds the style layer, shared with the application
  notes. The Makefile puts it on `TEXINPUTS`.
* `res/fonts/` holds the calculator's own faces. `c47glyphs.sty` opens
  them by file, and the Makefile names that directory in
  `C47_FONT_DIR`. A name would go through luaotfload's database, which
  answers with an installed copy where one exists. In the manual's previous home this needed the fonts
  installed on the machine, and CI cloned this repository to get them.

## History

The manual was written and published at
<https://gitlab.com/h2x/c47-wiki> up to 2026-09-07, the state imported
here. That repository holds the full commit history, the release PDFs
and the issue thread, and stays as the record of it.

## Contents

```
C47_R47_calc.tex          master document (preamble + \input{...} list)
01-introduction.tex       Chapter 1
02-quickstart.tex         Chapter 2
03-stack.tex              Chapter 3
04-numentry.tex           Chapter 4
05-datatypes.tex          Chapter 5
06-tagging.tex            Chapter 6
07-complex.tex            Chapter 7
08-fractions.tex          Chapter 8
09-statusbar.tex          Chapter 9
10-registers.tex          Chapter 10
11-mathfn.tex             Chapter 11
12-stats.tex              Chapter 12
13-tvm.tex                Chapter 13
14-base.tex               Chapter 14
15-matrix.tex             Chapter 15
16-programming.tex        Chapter 16
17-alpha.tex              Chapter 17
18-userassign.tex         Chapter 18
19-stopwatch.tex          Chapter 19
20-equations.tex          Chapter 20
21-plotting.tex           Chapter 21
23-files.tex              Chapter 23
24-errors.tex             Chapter 24
25-install.tex            Chapter 25
26-customisation.tex      Chapter 26
27-rpn-intro.tex          Chapter 27
28-shortcuts.tex          Chapter 28
29-flagref.tex            Chapter 29
30-fnref.tex              Chapter 30
31-menuref.tex            Chapter 31
32-keyboard.tex           Chapter 32
33-resources.tex          Chapter 33
figures/r47-display.tex   TikZ figure: screen layout
figures/r47-keyboard.tex  TikZ figure: keyboard sketch
figures/r47-stack.tex     TikZ figure: stack diagram
figures/r47-statusbar.tex TikZ figure: status bar diagram
```

## Build directly (without the Makefile)

**LuaLaTeX** is the engine. Two things the Makefile sets have to be set
by hand, because the style layer and the fonts sit outside this
directory: `TEXINPUTS` for `docs/styles/`, and `C47_FONT_DIR` for the
display fonts in `res/fonts/`. Without the first the run stops at
`File 'c47design.sty' not found`; without the second it finishes and
quietly draws the calculator glyphs in a substitute face.

From inside this `tex/` directory:

```sh
export TEXINPUTS=../../styles:
export C47_FONT_DIR=$(cd ../../../res/fonts && pwd)/
lualatex -shell-escape C47_R47_calc.tex
lualatex -shell-escape C47_R47_calc.tex
lualatex -shell-escape C47_R47_calc.tex   # third pass: the index and the last cross-references
```

On Windows the same two variables take `;` as the list separator:

```bat
set TEXINPUTS=..\..\styles;
set C47_FONT_DIR=..\..\..\res\fonts\
```

**The separator follows the TeX build, not the shell.** An MSYS2, Git
Bash or Cygwin prompt looks like Unix while the lualatex underneath it
is a Windows binary, and there the separator is `;`. Written
`../../styles:`, the whole value becomes a single entry, the standard
search path is not appended, and the run stops at `I can't find file`
before any package is read. Forward slashes are fine; only the
separator matters. Measured on MSYS2 with TeX Live 2026:
`../../styles;` gives 66 search entries and builds, `../../styles:`
gives one and fails.

Check yours with `kpsewhich --show-path=tex` from `tex/`. Many entries,
beginning `../../styles` then `.`, means the value took. A single entry
means it did not.

The third pass is the Command Index: `imakeidx` calls `makeindex` from
inside the document, which is what `-shell-escape` is for, so it
settles one run after the cross-references.

Output: `C47_R47_calc.pdf` (259 pages), written **beside the sources**
in `tex/`. `make pdf` puts it one level up, next to the Makefile.

`make pdf` is preferred: it goes through `latexmk`, which reruns until
cross-references converge (a third pass is usually needed once the
index is in play) and passes the flags in `tex/.latexmkrc` —
`-shell-escape`, `-interaction=nonstopmode`, `-file-line-error`. That
last one matters when reading the log: errors are printed as
`./07-complex.tex:304: …` and do **not** start with `!`, so grepping
for `!` finds nothing on a failed build.

### C47 display fonts

The C47 display fonts (`C47__StandardFont.ttf`,
`C47__NumericFont.ttf`, `C47__TinyFont.ttf`) must be installed for
the calculator-screen glyphs to render correctly; the firmware
distribution ships them under `res/fonts/` in
[`rpncalculators/c43`](https://gitlab.com/rpncalculators/c43).
Copy the three TTFs into a font directory the system picks up
(`~/.local/share/fonts/` works on Linux) and run `fc-cache -fv`.

They are a hard requirement, not a nicety, and they cover more than
screen captures: `c47glyphs.sty` routes a keycap legend the R47 really
carries — ⎌ (U+238C, the f-shift of ←) — to the Standard face, along
with ⏻, ⭡ and ⭣. No sans font in TeX Live has ⎌ at all, and a missing
glyph inside a `\key{}` cap prints as a silent blank, so a build
without these fonts is wrong without ever saying so.

Routing through the firmware fonts is deliberate: the alternative was a
`luaotfload` fallback onto `FreeSerif.otf`, which is TeX Live's
`gnu-freefont` package. That only ships in `collection-fontsextra`, so
`scheme-full` (the `install-tl` default) has it but the smaller schemes
do not, and Debian/Ubuntu package it separately as `fonts-freefont-otf`
— only *recommended* by `texlive-fonts-extra`, so an
`--no-install-recommends` install lacks it. Reusing the fonts the manual
already requires avoids that whole class of per-distribution surprise.

### Continuous integration

The `manual` job in `.gitlab-ci.yml` runs `make -C docs/manual pdf` on
the `texlive/texlive:latest` image and keeps the PDF as an artefact. It
runs when a commit touches `docs/manual/`, `docs/styles/`,
`docs/refdb47/data/` or the CI file itself, through the shared
`.manual-source-changes` anchor. Submodules are off for that job: a
TeX Live build has no use for the firmware's.

The eight firmware jobs have the matching gate, `.firmware-rules`, so a
chapter edit no longer runs a macOS build. A tag always builds
everything, because `upload` and `release` take those artefacts.

**Reading the built PDF.** Open the pipeline of the commit or the merge
request, then `manual` → Job artifacts → Browse, and take
`docs/manual/C47_R47_calc.pdf`. Nothing is published to the package
registry from here, so the artefact is the copy to read.

One case the gate cannot cover: a commit that edits `.gitlab-ci.yml`
matches both anchors, because the file is listed in each. The commit
that introduces the gate therefore builds everything, once. Every
commit after it is gated normally.

**A trap worth knowing.** GitLab reads the skip token anywhere in a
commit message, including in a sentence that talks *about* it. A message
saying a commit does not carry the token does carry it, and the whole
pipeline is skipped with no job run and no error. Name it as "the skip
token" in prose, never in its literal form.


### Required packages

KOMA-Script (`scrreprt`), `microtype`, `babel`, `amsmath`, `amssymb`,
`graphicx`, `xcolor`, `booktabs`, `tabularx`, `longtable`, `array`,
`enumitem`, `caption`, `tcolorbox` (with libraries `breakable` and
`skins`), `tikz` (libraries `positioning`, `calc`, `shapes.geometric`,
`arrows.meta`, `fit`, `backgrounds`), `hyperref`, `iftex`, `fontspec`
(Unicode engines only — LuaLaTeX here).

All of the above are part of a standard TeX Live distribution.

### Alternative engines

The manual built under **XeLaTeX** until 2026-08-05 and the source
still guards for it (`iftex`), but that path is no longer exercised —
CI and `make pdf` are LuaLaTeX-only. The two reasons for the move are
recorded in `tex/.latexmkrc`: upstream c43's shared appnote design
language is LuaTeX-only, and LuaTeX writes a cleaner PDF text layer
(ff/fi/fl come back out of `pdftotext` as ASCII rather than as
U+FB00-block glyphs — 26 of them under XeLaTeX, 0 here), which this
repo needs because listings must survive copy-paste into `rejig`.

`pdflatex` compiles but loses Unicode glyphs from the status-bar and
font-browser areas; `c47glyphs.sty` degrades those to typewriter.

## Pandoc conversions

```sh
pandoc -s C47_R47_calc.tex -o C47_R47_calc.html
pandoc -s C47_R47_calc.tex -o C47_R47_calc.md
```

Pandoc emits warnings on a few mathematical macros (square roots
written as `\sqrt{}` with empty argument as a typographic shorthand);
these warnings are cosmetic — the output renders correctly with
MathJax or KaTeX.

## License

GNU Free Documentation License v1.3 or later, matching the upstream
R47v0 reference pages and C47 community wiki.

## Sources of fact

- the [C47 community wiki](https://gitlab.com/h2x/c47-wiki/-/wikis/home)
- the R47v0 reference pages at [47calc.com](https://47calc.com/)
- the C47/R47 application notes (sources tracked in the
  [c43 GitLab repo](https://gitlab.com/rpncalculators/c43))
- the [R47 Calculator Explorer](https://47explorer.dansbeesllc.com/)
  by Dan's Bees LLC
- the [tangentsoft.com R47 articles](https://tangentsoft.com/rpn/wiki?name=R47:+A+Beginner%27s+Journey)
  by Warren Young
- the HP-42S Owner's Manual and Programming Examples and Techniques
  (Hewlett-Packard, 1988)
- the [WP\,34S Owner's Manual](https://literature.hpcalc.org/items/2265),
  edition 3.3 (unofficial) — structural template for this manual
- the [c43 source tree](https://gitlab.com/rpncalculators/c43)

## Other branches in this repository

- **`main`** — the community-wiki container (this branch's original
  purpose). The wiki pages live in the GitLab Wiki UI, not in tree.
- **`Wiki-to-ConTeXt`** — a parallel ConTeXt-based rendering of the
  wiki content (`Wiki-edited.{tex,pdf}`).

## Conventions inside the manual

See the introduction chapter for the typographic conventions (key
press notation, menu paths, command names, flag names, etc.).
