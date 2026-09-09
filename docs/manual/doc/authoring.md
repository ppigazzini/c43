# Authoring the manual

A short orientation for human contributors writing or editing the
C47/R47 owner's manual.

**Where the manual is.** Every source file is under
[`tex/`](../tex/), the style layer it shares with the application notes
is at [`docs/styles/`](../../styles/), and the reference tables the
checkers use are at [`docs/refdb47/`](../../refdb47/). Paths below are
written relative to `docs/manual/`, and the `make` targets are run from
there.

This document came from the manual's previous home at
<https://gitlab.com/h2x/c47-wiki>, where development ran on a `LaTeX`
branch that was promoted to `main` for each release. That split is gone:
the manual now follows this repository's own branching. Where the text
below still describes the old flow, the repository's contribution guide
wins.

For the build side (which `.tex` files are where, how to run
`make pdf`, CI), see [`README.md`](../README.md).

## Pre-flight

```sh
cd docs/manual
make pdf                # build the manual; C47_R47_calc.pdf lands beside the Makefile
```

TeX Live is the only requirement. The C47 display fonts come from
`res/fonts/` in this repository — the Makefile points `C47_FONT_DIR` at
them, so nothing is installed and nothing is cloned.

The checkers in *Using the RefDB47 tools* below read
[`docs/refdb47/data/`](../../refdb47/data/), which is tracked, so they
need Python and nothing else. Only *regenerating* those tables
(`make refdb47-data`) needs [pixi](https://pixi.sh/) and a checkout of
[`raprism/refdb47`](https://gitlab.com/raprism/refdb47) — see
[`docs/refdb47/README.md`](../../refdb47/README.md). Without either,
every macro still renders and the PDF still builds; a missing menu PNG
draws a placeholder frame.

## Writing conventions in one minute

[`tex/CLAUDE.md`](https://gitlab.com/h2x/c47-wiki/-/blob/main/tex/CLAUDE.md) is the long-form spec; the three rules
that catch first-time contributors:

1. **Verify every claim against a source.** Local PDF (HP-42S
   OM/PE&T, HP-15C AFH, c43 application notes), the c43/wp43 source
   trees, an audit's corrigendum, or another part of the manual.
   If the source doesn't say it, don't write it. A confident-sounding
   wrong claim is worse than a marked gap — past hallucinations have
   already cost us multiple reviewer audit rounds.
2. **Wrap on-device verb names with `\cmd{X}`, `\cmdmenu{X}`, or
   `\cmdM{$…$}`**. `\cmd{X}` for the catalog/PEM identifier (the
   `rejig`-round-trippable form), `\cmdmenu{X}` for the on-screen
   soft-key label (often shorter; e.g. `\cmd{ASSIGN}` for the catalog
   name, `\cmdmenu{ASN}` for the soft-key); `\cmdM{$…$}` for math-mode
   args. The Command Index in the back of the PDF separates these.
3. **RPN programs round-trip through `rejig`.** Use
   `\begin{rpncode}…\end{rpncode}` for inline listings; for runnable
   worked-example programs, put the source under
   `tex/programs/<NAME>/program.tex` + `meta.toml` and `\input` via
   `\rpnprogram{NAME}`. See *Using `\rpnprogram`* below.

## The markup defined in `C47_R47_calc.tex`

The naming vocabulary lives in
[`tex/c47names.sty`](../../styles/c47names.sty), which the manual shares
with the c47 application notes; the preamble of
[`tex/C47_R47_calc.tex`](../tex/C47_R47_calc.tex) loads it, fills in
its index hooks and adds what is only ours (`\R`, the `\menuimage`
family). Each macro carries a comment at its definition.

`c47names.sty` lives at [`docs/styles/`](../../styles/), one copy,
shared with the application notes. It used to be vendored into the
manual's own repository with a `make check-c47names` target to catch
drift; both are gone, because there is nothing left to drift apart.

Since **v1.0** it covers two families, not one. The naming macros
(`\cmd`, `\menu`, `\flag`, …) it defines outright; the keystroke macros
(`\key`, `\fkey`, `\gkey`, `\mkey`, `\fmkey`, `\gmkey`, `\lkey`,
`\mvia`) it only *declares* — what each one means, and a plain fallback
for a document with no design layer. The caps you actually see are
`c47design.sty`'s, and they win outright, so nothing about this manual's
appearance comes from the shared file.

How things *look* is the next section.

### Naming things on the calculator

| macro | for | renders | indexed |
|---|---|---|---|
| `\cmd{X}` | catalog / PEM / program name | `X` in mono | `X` |
| `\cmdM{$…$}` | the same, when the name contains maths | `…` in mono | no |
| `\cmdmenu{X}` | on-screen soft-key label | soft-key cap | `X (menu)` |
| `\cmdmenuM{$…$}` | the same, when it contains maths | soft-key cap | no |
| `\menu{NAME}` | a menu | `[NAME]` | no |
| `\menuat{NAME}{SLOT}` | a menu, and a soft-key *within* it | `[NAME] SLOT` | no |
| `\flag{X}` | a flag name | `X` in mono | no |
| `\vr{X}` | a named variable (`Mat\_A`, a user variable) | `X` in mono | no |
| `\ann{X}` | a status-bar annunciator | `X` bold mono | no |
| `\R{n}` | numbered register | `Rn` | no |

The `M` variants exist because `makeindex` reads `commands.idx` back
in text mode, where a `$` breaks the build — so those names skip the
index instead.

Two rules do most of the work:

* **Choose by what the name *is*, not by what it contains.** `\cmd`
  names a catalog identifier, `\cmdmenu` a label on the display — the
  same function usually has both:

  ```latex
  assign it with \cmdmenu{ASN}       % display; catalog name is ASSIGN
  All menus, used by \cmd{ASSIGN}.   % catalog; soft-key reads ASN
  \cmd{M.FIND} (rendered as \cmdmenu{FIND} in the soft-menu)
  ```

  A variable is not a command, however command-like it looks. The
  \autoref-able example is ch.15: `\vr{Mat\_A}` is the variable
  \cmd{SIM\_EQ} reads, and `\cmdmenu{Mat A}` is the soft-key you press
  to edit it — same thing, two names, and neither is `MATA`, which is
  only the C identifier.

* **The `M` variants only drop the index entry.** Take one when the
  name contains maths, for whichever macro you would have used anyway:

  ```latex
  \cmdM{$\to$POLAR}                          % \cmd + maths
  \cmdmenu{[A]} and \cmdmenuM{[A$^{-1}$]}    % \cmdmenu + maths
  \cmdM{W$_p$}, \cmdM{k$_B$}, \cmdM{r$_{Bohr}$}   % sub/superscripts
  ```

  Write sub- and superscripts the ordinary LaTeX way, in either case.
  Firmware keeps subscript letters in two different glyph families and
  picks per item; the checker knows both and maps `$_B$` and `$_p$` onto
  the right one, so there is never a reason to drop to plain `\texttt`
  and lose the index entry. The stacked markers on `Draw`, `cpxSlv`,
  `realSlv`, `HOME` and `MyM` work the same way — write
  `\cmdM{cpxSlv$^x_y$}` or `\cmd{Draw\(_\mathrm{y}^\mathrm{x}\)}`.

* **Name a menu the way the display does.** RefDB47's `menu.name` is
  the C array identifier from `softmenus.c`, and **35 of the 140
  menus display under something else** — so the array name is exactly
  the string the reader will never find:

  ```latex
  \menu{REAL}     % the array is menu_PARTS[]; the display says REAL
  \menu{I/O}      % not IO
  \menu{CNST}     % not CONST
  \menu{Misc:}    % the colon really is part of the label
  ```

  Naming a menu alone is `\menu`; naming a soft-key **inside** it —
  not the key that opens it — is `\menuat`:

  ```latex
  \menu{STK}        % renders [STK]      — "the STK menu"
  \menuat{DISP}{F4} % renders [DISP] F4  — "in DISP, press F4"
  ```

  Which slot is which comes from RefDB47, and the page *is* the shift
  row — page 0 is `F1`–`F6`, page 1 is `f`-`F1`…, page 2 is `g`-`F1`…:

  ```sh
  sqlite3 db/refdb47.sqlite \
    "SELECT page, slot FROM menu WHERE name = 'TRG';"
  ```

  Yes, that query keys on the array name: it is the right key to *look
  things up by* and the wrong string to *print*. An empty result means
  no array is called TRG — never that the menu doesn't exist.
  [`refdb47.md`](refdb47.md) has the join that converts one to the
  other.

* **Flags, annunciators and registers take the plain forms.** No index
  entry, no checker, so spell them as `defines.h` does:

  ```latex
  % 05-datatypes.tex:131
  unless \flag{CPXRES} is also set, in which case it becomes $\mathrm{i}$
  % 13-tvm.tex:111 — \flag and \ann in one sentence
  \flag{ENDPMT} (default \texttt{SET}, status-bar \ann{END}) means
  payments are made at the end of each period
  % 10-registers.tex:11
  The R47 has 100 \emph{numbered registers} \R{00}--\R{99}
  ```

`\trishift` and `\bsmash` are stand-in glyphs (triple-shift, the
`HOME⇕`/`MyM⇕` marker) for characters the text fonts lack.

Validate with `make refdb47-check-commands` — it knows all four
command macros and both menu macros.

### Program listings

`\begin{rpncode}…\end{rpncode}` for an inline listing; `\rpntab` after
a `\\` indents a continuation line under its `LBL`.
`\rpnprogram{NAME}` pulls in `tex/programs/NAME/program.tex`, the same
file the checker feeds to `rejig` and `t47`. It is generated by
`make refdb47-regen-programs`, so edit it and regenerate rather than
hand-tuning the op spelling.

### Menu screenshots

`\menuimage{NAME}`, `\menuimagep{NAME}{page}`,
`\menuimagepw{NAME}{page}{width}` — RefDB47 PNGs from
`tex/figures/menus/`, defaulting to page 1 at `0.45\linewidth`. A
missing PNG renders a placeholder rather than failing the build.

### Callout boxes and citations

Five `tcolorbox` environments, fixed title, optional argument passed
through to tcolorbox: `note`, `tip`, `warning` (*Caution*), `c47box`
(*C47 difference*), `example`.

`\hpPET`, `\hpOM` and `\hpFAH` expand to the hyperlinked HP title —
one at a chapter's first reference, then cite short.

### Not defined here

Keycaps (`\key`, `\fkey`, `\gkey`, `\mkey`, `\mvia`) are *drawn* by
`c47design.sty` and *declared* by `c47names.sty` — the meaning is
shared with the application notes, the appearance is ours alone. The
`keyseq` environment is `c47design.sty`'s outright, as are the
firmware-font glyph macros (`\rsym`, `\rsymN`, `\rsymT`) in
`c47glyphs.sty`. All are covered below.

## The style framework — what the .sty files do

Everything about how the manual *looks* lives in two packages under
`tex/`, not in the 400-line preamble it used to. You do not need to
read them to write a chapter, but you do need to know they exist
before you change anything visual.

| file | what it owns | safe to load elsewhere? |
|---|---|---|
| `c47glyphs.sty` | the C47 firmware fonts and ~50 private glyph redirects (`ℂ ⅅ ⅈ ◭ ◮` …) | **yes** — it sets no fonts and has no design opinion |
| `c47design.sty` | palette, keycaps, and the choice of typography | yes, via its options |
| `C47_R47_calc.tex` | semantic markup (`\cmd`, `\flag`), callout boxes, the index | no — book-specific |

### Choosing a typography

`c47design` ships the two established pairings and lets the document
pick. This is why it is not called `c47appnote`: a 220-page serif
reference book and a 22-page sans application note *should* look
different, and the shared part is the vocabulary, not the font stack.

```latex
\usepackage[book]{c47design}     % Latin Modern Roman/Mono + CM maths
                                 %   — this manual's identity (default)
\usepackage[note]{c47design}     % TeX Gyre Heros + JuliaMono +
                                 %   NewCMSansMath — matches the
                                 %   application notes in the c43 repo
\usepackage[nofonts]{c47design}  % set your own
```

The package also loads the maths packages, which is not an
overreach: `book` needs `amssymb`, `note` needs `unicode-math`, and
**those two cannot both be loaded**. Do not add `\usepackage{amsmath}`
or `amssymb` to a document yourself.

*Known limitation of `note`:* `unicode-math` plus `hyperref` fails on
maths inside a **section title** ("Improper alphabetic constant").
This manual has 17 such titles, so it is not currently buildable with
`note` without wrapping each in `\texorpdfstring{$x$}{x}`. A document
written for `note` from the start rarely puts maths in headings.

### Keys and keycaps

Write `\key{ENTER}`, `\fkey{}`, `\gkey{STO}`. That is the whole
authoring interface — **how a key looks is a document setting, never a
per-key decision**, and no call-site ever changes when the look does.

Two renderings exist:

```latex
\keystyle{caps}   % a drawn keycap — shows the physical key
\keystyle{text}   % [ENTER] — compact, good in dense tables

\keyshape{tikz}   % how a drawn cap is rendered: rounded (default)
\keyshape{box}    % square, \fcolorbox, no TikZ dependency
```

`\keystyle` picks *whether* keys are drawn; `\keyshape` picks *how*.

`\fmkey{X}`, `\gmkey{X}` and `\lkey{X}` — a shifted soft key and a long
press — come with v1.0 from the application notes, which had them
first. No chapter uses them yet; until `c47design.sty` draws them they
render in the shared file's plain fallback.

Soft-key (display) labels get their own cap: `\cmdmenu{X}` renders as a
grey-washed box under `caps`, so a keystroke sequence reads consistently
while still distinguishing "press this key" from "this soft-key is
labelled X". `\cmd{}` stays plain in both styles — it names a catalog
identifier, not something on the display.

**Keys are R47 keys.** This manual is written from the R47's
perspective, and its text came from the *C47* wiki, so C47 gestures
leak in. `make refdb47-check-keys` catches a legend that does not exist
on an R47 (`\gkey{SIN}` — trig is `\fkey{7}`/`\fkey{8}`/`\fkey{9}`
there). When you deliberately cite the C47 form as a difference, mark
the line `% keys-ok: <why>`.
Calculator glyphs (`ℂ`, `◭`, `ⅅ` …) render in the C47 firmware font
inside a cap just as they do in prose — that routing is independent of
either setting.

The manual ships **mixed**: drawn caps through the tutorial chapters,
where a reader is still learning the machine, and the compact form from
"Part 2" onward, where dense reference tables would be hurt by a box on
every row. The seam is two lines in `tex/C47_R47_calc.tex`, next to the
two blocks of `\input{...}` chapter lines — move them to move the seam,
or set one style twice to make the whole book uniform.

`\fkey{}` and `\gkey{}` with an *empty* argument mean the shift key
itself, and render as just the badge. That is deliberate — 50 places in
the manual rely on it, 24 `\fkey{}` and 26 `\gkey{}` — and since
`c47names.sty` v1.0 it is written down there as part of the shared
contract rather than being a house habit of ours.

### Two rules if you edit `c47design.sty`

1. **`fcol` and `gcol` mean "f shift" and "g shift" and nothing else.**
   Not a heading, not a rule, not a callout frame. The values come from
   upstream, which measured them for colour-blind contrast. Book chrome
   uses `boxink` / `boxback` / `warnink` precisely so it cannot borrow
   the shift blue — the old `r47blue` did, and that is the drift this
   rule prevents.
2. **`\key`, `\fkey` and `\gkey` must stay robust** — declared with
   `\DeclareRobustCommand`. `c47names.sty` v1.0 states this as the
   design layer's obligation, so it is no longer a rule only we
   remember. Four section titles use them, and section
   titles get written to the `.toc` and to PDF bookmarks; a fragile
   macro expands during that write and drops a `tikzpicture` into a
   context that cannot run it, producing an endless error cascade that
   looks exactly like a hung build. (This cost us a wrong diagnosis
   once: it was blamed on TikZ being slow.)
3. **Two keycap backends**, switched with `\keyshape{}`: `tikz`
   (default — rounded corners, matches the upstream appnote look) and
   `box` (`\fcolorbox`, square, no TikZ dependency). Whole-manual build
   cost measured at 20s text-only, 14s box, 25s tikz, so either is
   fine; pick on appearance, not speed.

## Using the RefDB47 tools manually

[RefDB47](https://gitlab.com/raprism/refdb47) is a SQLite + TSV
mirror of the c43 firmware (every menu, item, flag, key binding,
appnote citation). Five workflows below let you call it from
within an editing session — all are local-only; CI doesn't need
them. [`refdb47.md`](refdb47.md) has the long-form reference.

### `\menuimage{NAME}` — embed a screenshot of a soft-menu

```latex
\par\noindent\centerline{\menuimage{TRG}}     % page 1, default width
\menuimagep{ADV}{2}                            % explicit page
```

When you add a new menu image to a chapter:

```sh
make refdb47-data                              # if not already populated
make refdb47-stage-menu IMG=ADV                # copies input/refdb47/menu_images/ADV.1.png
                                               # → tex/figures/menus/ADV.1.png
git add tex/figures/menus/ADV.1.png tex/XX-something.tex
```

The PDF still builds when the PNG is missing — a placeholder
frame renders instead — so reviewers without a local RefDB47 cache
aren't blocked by your edit.

### `\rpnprogram{NAME}` — externalise a worked-example program

For any program that's a complete labelled routine (not a
teaching-fragment listing with `; ...` prose placeholders):

```sh
mkdir tex/programs/MYPROG
$EDITOR tex/programs/MYPROG/program.tex        # then: make refdb47-regen-programs
$EDITOR tex/programs/MYPROG/meta.toml          # name, description, [mode], [[case]]s
```

Then in the chapter: `\rpnprogram{MYPROG}`. If `rejig` and the c43
`t47` binary are on `$PATH`, `make refdb47-check-programs` will run
every `[[case]]` headlessly and report PASS/FAIL. For programs that
can't drive headless (interactive `INPUT`/`PROMPT`, solver `MVAR`,
side-effects-on-flags-only), add `skip = "reason"` to `meta.toml`
and the checker render-only's the program. See
[`refdb47.md`](refdb47.md) for the full `meta.toml`
schema.

### `make refdb47-check-commands` — validate `\cmd{}`, `\cmdmenu{}` and `\menu{}` args

After editing a chapter, run the checker against it to catch typos,
renames, and notation drift:

```sh
make refdb47-check-commands CHAPTER=tex/12-stats.tex
make refdb47-check-commands CHAPTER="$(echo tex/*.tex)"   # whole manual
```

It ends with two lines, and both are the thing to watch:

```
STATS  checked 2892 \cmd/\cmdmenu uses (1093 unique), 0 candidate, 193 arg-form, 12 unknown, 0 unresolved, 1799 gaps
STATS  checked 205 \menu/\menuat uses against 183 display names, 0 bad
```

What matters is that **your edit does not raise unknown, unresolved,
or bad**. Note the numbers before you start.

Six findings, in the order you will meet them:

**ARG** — the argument is a known name plus a recognised trailing
value (`\cmd{FIX\,n}`, `\cmd{D.MAX = 64}`, `\cmd{IPGRP1\,3}`) — writing
the argument is the manual's own documented idiom, not an error.
Informational, does not exit 1; see `strip_arg_suffix` in
`tools/refdb47-check-commands.py` for the six recognised shapes.

```
ARG  tex/04-numentry.tex:339  \cmd{RNG\,nn} → 'RNGnn'  (argument form of 'RNG')
```

**UNKNOWN** — the argument matches no catalog or softmenu name, and no
recognised argument shape rescues it either. Typo or rename. Exits 1.

```
UNKNOWN  tex/06-tagging.tex:308  \cmd{CONV\_hp} → 'CONV_hp'  did you mean CONV?
```

**MENU-ARRAY** — the commonest menu mistake, and a silent one: you
named the `menu_FOO[]` array from `softmenus.c` instead of the label
on the display. The PDF builds; the reader hunts for a string that is
nowhere on the machine. The message hands you the right name. Exits 1.

```
MENU-ARRAY  tex/02-quickstart.tex:146  \menu{IO} → 'IO'
            that is the softmenus.c array identifier; this menu displays as I/O
```

**MENU-UNKNOWN** — neither a display name nor a known array. Usually a
plain typo. Exits 1.

```
MENU-UNKNOWN  tex/06-tagging.tex:243  \menu{CONST} → 'CONST'  did you mean CNST?
```

A `NAME.PAGE` argument — the *menu.page* shorthand of
[§1.6](../tex/01-introduction.tex), `\menu{PREF.4}{F1}` for page 4 of
the already-open `PREF` menu — is validated on its base, so the page
form needs no whitelist entry and a page reference to a menu you named
wrongly is still caught. The report says which base it judged:

```
MENU-ARRAY  tex/09-example.tex:12  \menu{IO.2} → 'IO.2' (page ref, base 'IO')
            that is the softmenus.c array identifier; this menu displays as I/O
```

**UNRESOLVED** — the canonicaliser hit LaTeX maths it doesn't know.
Informational; extend `_LATEX_MAP` in
`tools/refdb47-check-commands.py`.

**GAP** — a catalog name no chapter mentions. Informational; the
manual is a tutorial, not a complete catalogue. Silence it with
`--no-gap`.

**CANDIDATE** — `--strict-cmd` only: a `\cmd{}` whose argument is a
softmenu name but not a catalog name, i.e. it probably wants
`\cmdmenu{}`.

Two whitelists, deliberately separate so that exempting a string as a
menu name does not also exempt it as a command name:
`tools/cmd-ignore.txt` for typographic uses with no firmware
counterpart, `tools/menu-ignore.txt` for the handful of legitimate
non-menus (the `\menuat{NAME}{Fn}` notation legend, the catalog path
`CAT.FCNS`, and three page references whose base is not a menu name
either — see `tex/TODO.md`). Adding an entry hides a real mismatch from review — fix
the argument first, and reach for the whitelist only when the prose is
right and RefDB47 has no name for what it describes.

### Touching the shared vocabulary

`\cmd`, `\menu` and `\flag` are defined in
[`docs/styles/c47names.sty`](../../styles/c47names.sty), which the
manual and the application notes both load. An edit there changes both
documents at once, so rebuild a note as well as the manual before
proposing one. There is no drift check any more, and none is needed:
the file has one copy in this repository.

A macro you need that the package does not have is a change to make in
the c47 repository first. Anything genuinely local — `\R`, the
`\menuimage` family, the index hooks — belongs in the preamble of
`tex/C47_R47_calc.tex` instead.

### `make refdb47-check-stamp` — after a firmware bump

`tex/firmware.tex` holds three hand-set macros (`\fwVersion`,
`\fwCommit`, `\fwDate`) that page 2 and the Credits chapter print to
say which firmware the edition describes. They are hand-set because
`input/` is gitignored and every release is a CI build, so a generated
stamp would be blank exactly where a reader looks.

```sh
make refdb47-check-stamp
```

Run it whenever RefDB47 re-ingests a new firmware tag, and update
`tex/firmware.tex` in the same commit — the refresh commands are in
that file's header. A stale stamp builds cleanly and silently
misidentifies the release, which is the only thing this check exists to
prevent.

Instead of hand-writing a table that RefDB47 already knows about,
emit it:

```sh
# Where is the .d verb bound across all 10 keyboard layouts?
tools/refdb47-emit-tex.py key-reach .d

# Side-by-side TRG-page comparison (C47 vs R47).
tools/refdb47-emit-tex.py menu-pages TRG_C47 TRG

# Per-key reference table or TikZ scaffold for one layout.
tools/refdb47-emit-tex.py layout C47 --style table
tools/refdb47-emit-tex.py layout C47 --style sketch > tex/figures/c47-keyboard.tex

# "Everywhere this verb appears" summary.
tools/refdb47-emit-tex.py verb-card SOLVE
```

Each command writes a ready-to-`\input` tabularx or TikZ snippet
to stdout (or `-o FILE`), preceded by an `% Auto-generated by …`
comment so the next editor can re-run the exact same recipe.
Make-target aliases exist:
`make refdb47-emit-{key-reach,menu-pages,layout,verb-card}`.

### Refreshing or bypassing the cache

The four `emit-tex` sub-commands default to reading
`input/refdb47/*.utf8.tsv`. Pass `--refresh` to re-run `make
refdb47-data` first, or `--source firmware` to bypass the cache
entirely (shells out to `tools/refdb47 export tsv` into a tempdir).
Use the latter when c43 has just been pulled and the cache is
stale.

## AI-assisted contributions (Claude Code / etc.)

[`tex/CLAUDE.md`](https://gitlab.com/h2x/c47-wiki/-/blob/main/tex/CLAUDE.md) is auto-loaded into the context of every
[Claude Code](https://claude.com/claude-code) session opened in
this repository. Drop into a session with `claude` from the repo
root and the conventions above (verify-against-a-source rule,
`\cmd`/`\cmdmenu`/`\cmdM` semantics, RPN listing rules, the
*handling third-party feedback* procedure for TODO entries) become
the standing instructions — no copy-paste needed.

Other AI tools (Aider, Cursor, Continue, …) don't auto-discover
`CLAUDE.md` but accept it as an explicit instructions file:

```sh
aider --read tex/CLAUDE.md --read docs/refdb47.md tex/12-stats.tex
```

The two docs together are enough context for an assistant to apply
the wiki's house style without re-deriving it from grep'ing the
codebase. For a one-shot prompt to a general-purpose LLM that
doesn't take attachments, paste the *Writing conventions* section
of `CLAUDE.md` and the relevant *Using the RefDB47 tools manually*
recipe from this file.

When a reviewer's feedback lands as a forum quote or audit email,
the [*handling third-party feedback*
procedure](https://gitlab.com/h2x/c47-wiki/-/blob/main/tex/CLAUDE.md#todomd--handling-third-party-feedback) in
`CLAUDE.md` walks through how to fold it into `TODO.md` so the
verbatim quote stays distinct from the working tasks — both human
and AI contributors should follow it.

## Submitting changes

- Branch: `LaTeX` is the live working branch; commit there
  directly or open an MR against it. `main` carries the
  maintainer-promoted snapshot plus the wiki-container side of the
  repo, and is fed only by `tools/promote-latex.sh <old> <new>` —
  never by merging `LaTeX` into `main` (their merge base predates
  `tex/`, so a direct merge conflicts on every file). See
  [`tex/CLAUDE.md`](https://gitlab.com/h2x/c47-wiki/-/blob/main/tex/CLAUDE.md), *Branches and releases*.
- Commit message: short imperative subject (≤72 chars), one-line
  blank, then a wrapped body explaining the *why* (not the *what*
  — the diff is the *what*). Co-Author trailers welcome for AI-
  assisted edits.
- TODO/DONE: open work goes in [`tex/TODO.md`](https://gitlab.com/h2x/c47-wiki/-/blob/main/tex/TODO.md); closed audits
  get a dated batch entry in [`tex/DONE.md`](https://gitlab.com/h2x/c47-wiki/-/blob/main/tex/DONE.md) and are removed
  from `TODO.md` per the CLAUDE.md procedure step 6. Reviewer
  feedback (forum quote, audit email) gets its own `### …` block
  under `## User Bug Reports` until fully resolved.
- Build clean: `make pdf` should finish with only the two
  known-harmless warnings documented in *CLAUDE.md → Build
  hygiene*. Anything new is a regression — fix or document.

## Where to look next

- [`tex/README.md`](../README.md) — the per-chapter file inventory and
  build/CI details.
- [`tex/CLAUDE.md`](https://gitlab.com/h2x/c47-wiki/-/blob/main/tex/CLAUDE.md) — the full writing conventions (command
  macros, RPN code rules, application-note citation pattern, glyph
  routing for missing characters, etc.).
- [`refdb47.md`](refdb47.md) — the RefDB47
  integration reference (full `\menuimage` / `\cmd` checker /
  `\rpnprogram` / emit-tool docs).
- [`tex/TODO.md`](https://gitlab.com/h2x/c47-wiki/-/blob/main/tex/TODO.md) — open work, weighted `++` / `+` / `/` / `o`.
- [`tex/DONE.md`](https://gitlab.com/h2x/c47-wiki/-/blob/main/tex/DONE.md) — closed audit batches (the short canonical
  record; git history carries the verbatim per-task trail).

Reading offline? `tools/md2pdf.sh docs/AUTHORS-manual.md` renders any of
these to PDF (quarto + typst), with fonts chosen to cover the
calculator glyphs the docs quote. The output is gitignored.
