# Authoring the manual

A short orientation for human contributors writing or editing the
C47/R47 owner's manual.

**Where the manual is.** Every source file is under
[`tex/`](tex/), the style layer it shares with the application notes
is at [`docs/styles/`](../styles/), and the reference tables the
checkers use are at [`docs/refdb47/`](../refdb47/). Paths below are
written relative to `docs/manual/`, and the `make` targets are run from
there.

The manual follows this repository's own branching and review; see
*Submitting changes* below. The conventions it shares with the
application notes are in [`docs/authoring.md`](../authoring.md).

For the build side (which `.tex` files are where, how to run
`make pdf`, CI), see [`README.md`](README.md).

## Pre-flight

```sh
cd docs/manual
make pdf                # build the manual; C47_R47_calc.pdf lands beside the Makefile
```

TeX Live is the only requirement. The C47 display fonts come from
`res/fonts/` in this repository. The Makefile points `C47_FONT_DIR` at
them, so nothing is installed and nothing is cloned.

The checkers in *Using the RefDB47 tools* below read
[`docs/refdb47/data/`](../refdb47/data/), which is tracked, so they
need Python and nothing else. Only *regenerating* those tables
(`make refdb47-data`) needs [pixi](https://pixi.sh/) and a checkout of
[`raprism/refdb47`](https://gitlab.com/raprism/refdb47), see
[`docs/refdb47/README.md`](../refdb47/README.md). Without either,
every macro still renders and the PDF still builds; a missing menu PNG
draws a placeholder frame.

## Writing conventions in one minute

Four of the five rules that catch first-time contributors are shared
with the application notes and live in
[`docs/authoring.md`](../authoring.md): verify every claim against a
source, name what the calculator shows with the naming macros rather
than `\texttt{}`, write British English with `\enquote{…}` for
quoted prose, and write softkey as one word. Read that file first.

The fifth is the manual's own:

**RPN programs round-trip through `rejig`.** Use
`\begin{rpncode}…\end{rpncode}` for inline listings; for runnable
worked-example programs, put the source under
`tex/programs/<NAME>/program.tex` + `meta.toml` and `\input` via
`\rpnprogram{NAME}`. See *Using `\rpnprogram`* below.

## The markup defined in `C47_R47_calc.tex`

The naming vocabulary lives in
[`tex/c47names.sty`](../styles/c47names.sty), which the manual shares
with the c47 application notes; the preamble of
[`tex/C47_R47_calc.tex`](tex/C47_R47_calc.tex) loads it, fills in
its index hooks and adds what is only ours (`\R`, the `\menuimage`
family). Each macro carries a comment at its definition.

`c47names.sty` lives at [`docs/styles/`](../styles/), one copy,
shared with the application notes.

Since **v1.0** it covers two families, not one. The naming macros
(`\cmd`, `\menu`, `\flag`, …) it defines outright; the keystroke macros
(`\key`, `\fkey`, `\gkey`, `\mkey`, `\fmkey`, `\gmkey`, `\lkey`,
`\mvia`) it only *declares* what each one means, and a plain fallback
for a document with no design layer. The caps you actually see are
`c47design.sty`'s, and they win outright, so nothing about this manual's
appearance comes from the shared file.

How things *look* is the next section.

### Naming things on the calculator

| macro | for | renders | indexed |
|---|---|---|---|
| `\cmd{X}` | catalog / PEM / program name | `X` in mono | `X` |
| `\mcmd{X}` | a command on a softkey, by its softkey label | softkey cap | `X` |
| `\mfam{X}` | a softkey label that names the whole family sharing it (`PER.` for IPER., FPER., RPER.) | softkey cap | `X (members)` |
| `\fcmd{X}`, `\gcmd{X}`, `\pcmd{X}` | a command drawn as the f-shifted, g-shifted or primary key that runs it | keycap | `X` |
| `\fcmdb{X}`, `\gcmdb{X}` | the same f- or g-shifted key once the passage has shown its shift: the first mention keeps `\fcmd`/`\gcmd`, a later one may drop the badge. Not `\fcmd*`: an index macro takes no star or optional argument (`c47names.sty`, rule 1) | keycap in the shift colour, no badge | `X` |
| `\menu{NAME}` | a menu named in prose | `[NAME]` | `NAME (menu)` |
| `\mmenu{NAME}` | a menu on a softkey | reverse-video cap | `NAME (menu)` |
| `\fmenu{NAME}`, `\gmenu{NAME}` | a menu drawn as the shifted key that opens it; in Part III (`\keystyle{compact}`) the menu name alone, `[NAME]`, as `\menu` | keycap | `NAME (menu)` |
| `\lmenu{NAME}` | a menu in a list or a table | `NAME` in mono | `NAME (menu)` |
| `\menuat{NAME}{SLOT}` | a menu, and a softkey *within* it | `[NAME] SLOT` | `NAME (menu)` |
| `\flag{X}` | a flag name | `X` in mono | no |
| `\vr{X}` | a named variable (`Mat\_A`, a user variable) | `X` in mono | no |
| `\ann{X}` | a status-bar annunciator | `X` bold mono | no |
| `\R{n}` | numbered register | `Rn` | no |

The prefix sets how the name is shown: `f`, `g`, `p` as a key, `m` on a
softkey, `l` in a list. A suffix `i` takes an index key first, `s` a
sort key (below). `\cmdmenu` and `\rmenu` are the older spellings of
`\mcmd` and `\mmenu`; `\rmenu` does not index, so neither is used in
the chapters any more. A menu takes a menu macro even where the
firmware also has an item of that name: `\cmd` files it as a command.
`make refdb47-check-keys` checks the legend of the key forms as it does
`\fkey` and `\gkey`.

Which form, by where the name appears:

* **Running text, a softkey.** `\mcmd{X}` or `\mmenu{X}`, and where
  the route is not obvious the route after it:
  `\mcmd{FINISH}\mviaf{\gmenu{P.FN}}{F4}` means g P.FN, then f F4.
  For a menu and one of its softkeys, `\mmenuat{NAME}{F4}`, with
  `\mmenuatf` / `\mmenuatg` for the f and g rows. `\menuat` is the
  older text form; reference tables keep it for now.
* **Running text, a key that names a function.** A shifted legend is
  `\fcmd` / `\gcmd`, or `\fmenu` / `\gmenu` when the key opens a
  menu. A primary key is `\pcmd{ENTER}` where the text is about what the
  command does ("\pcmd{ENTER} duplicates $X$ into $Y$"), and `\key`
  where the key does something else: R/S paging a long \cmd{SHOW},
  ENTER closing a prompt, a key held, remapped or described by its
  place on the keyboard.
* **Keystroke sequences** (`\keys{}`, numbered steps, listings). Primary
  keys stay `\key{}`, so ENTER pressed in every example does not fill
  the index; shifted keys keep `\fcmd` / `\gcmd`.
* **Lists and tables of menus.** `\lmenu{NAME}`, without brackets.
* **A softkey label several commands share.** The separators are the
  common case: `PER.` is IPER., FPER. and RPER., the period in the
  integer part, the fraction and the radix. Where the text means one of
  them, it names that one, `\mcmdi{RPER.}{PER.}` for the radix. Where it
  means the label as such, a table of what each separator looks like,
  `\mfam{PER.}`. The family gets one index line, the label with its
  members, "PER. (FPER., IPER., RPER.)", and every page goes there, a
  member's included; each member is listed as "IPER., see PER.", so the
  name the program editor shows can still be looked up. Where the text
  is about one member as a command of its own, `\mfamown{RPER.}` near
  it gives that member an entry with its own pages, "RPER. (PER.)",
  the label a link to the family's line (ch. 17 does this). The family comes from refdb47. A bare `\mcmd{PER.}`
  is refused (AMBIGUOUS), and `\mfam` takes only a label several
  commands share (FAMILY).
* **Placeholders.** `NAME` or `MENU` in a convention list switch the
  index hook off locally, as section 1.4 does with
  `\renewcommand{\cnameindexmenumenu}[1]{}` inside the label.

There is no `M` variant any more. `\cmdM`, `\cmdmenuM` and `\menuM`
were removed in 2026-09. They existed for a name set as maths and never
wrote an index entry, on the belief that an index key cannot contain
`$…$`. It can: `\index` writes its argument as plain text and
`makeindex` sorts it as a string, and entries such as
`Re$\rightleftarrows $Im` were in `commands.idx` the whole time. What
breaks is the four characters `makeindex` reserves, `@ | ! "`, and a
macro expanding into one of them. Only `\sum` and `\prod` did, and
those four names are written as the characters the firmware shows.

The M forms cost 225 command names their index entry, among them
`CLΣ`, `nΣ`, `ΣPRN`, `∫fd`, `V→EQ`, `Γ(x)`, `ζ(x)`, `W⁻¹` and
`cpxSlv_y^x`. Removing them added 528 entries. If a name will not file
under itself, `\cmdi` gives it a key; dropping it from the index is not
the answer.

A broken key is reported in `tex/commands.ilg`, never in the LaTeX log,
so read that file after a build that touches the index.

The `i` variants take an index key as their first argument, for names
`makeindex` cannot file under themselves. Three reasons occur here:

```latex
\menui{chi2@$\chi^2$:}{$\chi^2$:}   % maths: sort as chi2, print as χ²
\mcmdi{f""}{f"}                     % " is makeindex's own quote character
\menuati{PREF}{PREF.2}{F1}          % file page 2 under its parent menu
```

The first argument is a sort key, never a second name. Reach for these
only where the plain form files wrongly.

A section title needs nothing extra. `C47_R47_calc.tex` tells `hyperref`
what each naming macro means in a PDF bookmark, so `\section{... \cmd{SHOW}}`
gives the bookmark "... SHOW" on its own. `\texorpdfstring` at the call
site is not needed. In the table of contents a menu shows as plain text,
"The [INFO] menu", without the key that opens it, as in the reference
part. The heading in the text keeps `\gmenu{INFO}` as written.

#### Which font a calculator character gets

Write the character the calculator shows and nothing else. The choice
of face is made once, in `c47glyphs.sty`, by one rule: **a maths command
whose codepoint is the same one the firmware uses wins, otherwise the
calculator's own font supplies the character.** So a chapter writes `ℝ?`,
not `$\mathbb{R}$?`, and both come out identical.

Four groups keep the calculator font although a maths command exists,
and the package states why at each of them: the large operators `∑` and
`∫`, because `\sum` and `\int` set at operator size in running text and
expand into a name with `@` in it; the arrows, because `\to` and its
family are maths relations and add space the calculator does not show;
the Greek letters, because the maths forms are italic and the
calculator's are upright; and `ⅅ ⅇ ⅈ ⅉ ℸ`, which no maths font we pair
with has at all, or has under a different picture.

**Check rejig before substituting anything.** `charset.go`'s
`unicodeExtensions` lists 207 codepoints where the C47 paints something
other than what Unicode names the slot, and 20 of the glyphs routed to
the calculator font are among them. Where a codepoint appears there, no
other font can stand in for it, however close it looks. The time marker
is the case that taught us: `0x2138: {C47: "time type", Unicode: "dalet
symbol"}`, so the C47 draws a T and `\daleth` draws a dalet. The
codepoint is right either way; only the calculator font paints it
right.

Two traps this rule avoids. `\mathbb{D}` is U+1D53B and `\mathbb{T}` is
U+1D54B, while the calculator shows `ⅅ` U+2145 and `ℸ` U+2138, so
neither is the right character for the date and time markers. And
`\bm{i}` is a bold italic `i`, not the `ⅈ` U+2148 the calculator draws.

Two rules do most of the work:

* **Choose by what the name *is*, not by what it contains.** `\cmd`
  names a catalog identifier, `\cmdmenu` a label on the display. The
  same function usually has both:

  ```latex
  assign it with \cmdmenu{ASN}       % display; catalog name is ASSIGN
  All menus, used by \cmd{ASSIGN}.   % catalog; softkey reads ASN
  \cmd{M.FIND} (rendered as \cmdmenu{FIND} in the soft menu)
  ```

  A variable is not a command, however command-like it looks. The
  \autoref-able example is ch.15: `\vr{Mat\_A}` is the variable
  \cmd{SIM\_EQ} reads, and `\cmdmenu{Mat A}` is the softkey you press
  to edit it: same thing, two names, and neither is `MATA`, which is
  only the C identifier.

* **Maths in a name needs no special macro.** Use the one the name
  calls for and put the maths in its argument:

  ```latex
  \cmd{$\to$POLAR}                           % a catalog name
  \cmdmenu{[A]} and \cmdmenu{[A$^{-1}$]}     % softkey labels
  \cmd{W$_p$}, \cmd{k$_B$}, \cmd{r$_{Bohr}$}    % sub/superscripts
  ```

  Write sub- and superscripts the ordinary LaTeX way, in either case.
  Firmware keeps subscript letters in two different glyph families and
  picks per item; the checker knows both and maps `$_B$` and `$_p$` onto
  the right one, so there is never a reason to drop to plain `\texttt`
  and lose the index entry. The stacked markers on `Draw`, `cpxSlv`,
  `realSlv`, `HOME` and `MyM` work the same way: write
  `\cmd{cpxSlv$^x_y$}` or `\cmd{Draw\(_\mathrm{y}^\mathrm{x}\)}`.

* **A variable with a value takes `\vr[V]{NAME}`.** The macro sets the
  `=` as a maths relation, so the spacing comes from TeX and every site
  reads the same. The value is in the same face as the name, and it can
  be a name of its own:

  ```latex
  \vr{D.MAX}              % D.MAX
  \vr[64]{D.MAX}          % D.MAX = 64
  \vr[\cmd{RAD}]{ADM}     % ADM = RAD
  ```

  The checker reads both arguments, so a name inside the brackets is
  validated like any other.

* **A double-struck capital follows the text around it.** `ℝ`, `ℂ` and
  `ℤ` are set from the maths font, which takes its size from the
  document and not from the font beside it, so inside `\cmd{}` they
  came out a fifth taller than the mono letters they sat with. The
  routing in `c47glyphs.sty` now measures the current capital and sets
  them to match, which is what the calculator font's own `ⅅ` and `ⅈ`
  already did. Write the character, the size follows.

* **Name a menu the way the display does.** RefDB47's `menu.name` is
  the C array identifier from `softmenus.c`, and **35 of the 140
  menus display under something else**, so the array name is exactly
  the string the reader will never find:

  ```latex
  \menu{REAL}     % the array is menu_PARTS[]; the display says REAL
  \menu{I/O}      % not IO
  \menu{CNST}     % not CONST
  \menu{Misc:}    % the colon really is part of the label
  ```

  A menu can appear under **two** names, and both are right. The soft
  key shows the short one, CATALOG and the program editor show the full
  one:

  ```latex
  \menu{MyM}      % what the softkey shows
  \menu{MyMenu}   % what CATALOG and the program editor show
  ```

  Ten menus differ between the two, among them `Ellipt`/`ELLIPT` and
  `Orthog`/`ORTHOG`. The check accepts either spelling and prints a
  count per menu, so a chapter can be kept consistent with the chapters
  beside it.

  Naming a menu alone is `\menu`; naming a softkey **inside** it
  (not the key that opens it) is `\menuat`:

  ```latex
  \menu{STK}        % renders [STK]:      "the STK menu"
  \menuat{DISP}{F4} % renders [DISP] F4:  "in DISP, press F4"
  ```

  Which slot is which comes from RefDB47, and the page *is* the shift
  row: page 0 is `F1`–`F6`, page 1 is `f`-`F1`…, page 2 is `g`-`F1`…:

  ```sh
  sqlite3 db/refdb47.sqlite \
    "SELECT page, slot FROM menu WHERE name = 'TRG';"
  ```

  Yes, that query keys on the array name: it is the right key to *look
  things up by* and the wrong string to *print*. An empty result means
  no array is called TRG, never that the menu doesn't exist.
  [`refdb47/usage.md`](../refdb47/usage.md) has the join that converts one to the
  other.

* **Flags, annunciators and registers take the plain forms.** No index
  entry, no checker, so spell them as `defines.h` does:

  ```latex
  % 05-datatypes.tex:131
  unless \flag{CPXRES} is also set, in which case it becomes $\mathrm{i}$
  % 13-tvm.tex:111: \flag and \ann in one sentence
  \flag{ENDPMT} (default \texttt{SET}, status-bar \ann{END}) means
  payments are made at the end of each period
  % 10-registers.tex:11
  The R47 has 100 \emph{numbered registers} \R{00}--\R{99}
  ```

`\trishift` and `\bsmash` are stand-in glyphs (triple-shift, the
`HOME⇕`/`MyM⇕` marker) for characters the text fonts lack.

Validate with `make refdb47-check-commands`. It covers all four
command macros and both menu macros.

### Program listings

`\begin{rpncode}…\end{rpncode}` for an inline listing; `\rpntab` after
a `\\` indents a continuation line under its `LBL`.
`\rpnprogram{NAME}` pulls in `tex/programs/NAME/program.tex`, the same
file the checker feeds to `rejig` and `t47`. It is generated by
`make refdb47-regen-programs`, so edit it and regenerate rather than
hand-tuning the op spelling. A listing ends with its last step: rejig
writes no closing `END`, and `make refdb47-check-listings` reports a
listing whose rejig round trip changes it.

### Stack traces

`\begin{rpntrace}[OPTIONS]{heading}` … `\end{rpntrace}` shows keys and
the stack after each step; `\rpntracefile[OPTIONS]{NAME}{heading}` takes
the rows from `tex/programs/NAME/trace.tex`, whose first column
`make refdb47-check-trace` compares with `program.tex` step for step.
A row is `keys & X & Y & Z & T & note \\`; the last row has no `\\`.

* **Options:** `num` numbers the steps, `dense` takes one size less and
  tighter register gaps, for rows with whole sub-expressions (the
  Mach trace). A trace is set in `\small`, a dense one in
  `\footnotesize`. There is no other size.
* **Heading:** name the inputs as the formula does and give the result.
* **Note column:** what a value is, in `\footnotesize`, maths
  allowed. It takes the room the line has left: a short note stays on
  its row, a longer one wraps, so keep notes short. It is out of the
  copy text. For a trace of a program, the notes are the step comments
  of `program.tex`, shortened where needed; a comment about the whole
  program goes into the heading.
* **Registers:** a value in the column it is in on the calculator; an
  empty column keeps the width of a value, so T is as wide as X.
  A value is set in the calculator's numeric font, as the display
  shows it; a symbol (HORNER's `$ax+b$`) is written in maths, since
  it is not output.

### Menu screenshots

`\menuimage{NAME}`, `\menuimagep{NAME}{page}`,
`\menuimagepw{NAME}{page}{width}`: RefDB47 PNGs from
`tex/figures/menus/`, defaulting to page 1 at `0.45\linewidth`. A
missing PNG renders a placeholder rather than failing the build.

### Quoting the display

`\screen{X: 7}` draws one line as the LCD shows it, a small panel in
the display's own background and font, shared with the application
notes. It covers anything on screen: a numeric readout, a made-up
example, a status or error message. Content is not checked, since most
of it has nothing to check against.

`\msg{Structure invalid}` renders identically (it delegates to
`\screen{}`) but asserts something narrower: that the quoted text is
the calculator's own error, status or info wording, verbatim. Use it,
not `\screen{}`, whenever that is the claim being made.
`make refdb47-check-errors` validates every `\msg{}` against
`errors.utf8.tsv`'s `message` column and reports an unknown one with a
suggestion, the same way `refdb47-check-commands` validates `\cmd{}`.

### Callout boxes and citations

Five `tcolorbox` environments, fixed title, optional argument passed
through to tcolorbox: `note`, `tip`, `warning` (*Caution*), `c47box`
(*C47 difference*), `example`.

`\hpPET`, `\hpOM` and `\hpFAH` expand to the hyperlinked HP title,
one at a chapter's first reference, then cite short.

### Not defined here

Keycaps (`\key`, `\fkey`, `\gkey`, `\mkey`, `\mvia`) are *drawn* by
`c47design.sty` and *declared* by `c47names.sty`. The meaning is
shared with the application notes, the appearance is ours alone. The
`keyseq` environment is `c47design.sty`'s outright, as are the
firmware-font faces and fallbacks in `c47glyphs.sty`. All are covered
below.

## The style framework: what the .sty files do

Everything about how the manual *looks* lives in two packages under
`tex/`, not in the 400-line preamble it used to. You do not need to
read them to write a chapter, but you do need to know they exist
before you change anything visual.

| file | what it owns | safe to load elsewhere? |
|---|---|---|
| `c47glyphs.sty` | the C47 firmware fonts and ~50 private glyph redirects (`ℂ ⅅ ⅈ ◭ ◮` …) | **yes**: it sets no fonts and has no design opinion |
| `c47design.sty` | palette, keycaps, and the choice of typography | yes, via its options |
| `C47_R47_calc.tex` | semantic markup (`\cmd`, `\flag`), callout boxes, the index | no, book-specific |

### Choosing a typography

`c47design` ships the two established pairings and lets the document
pick. This is why it is not called `c47appnote`: a 220-page serif
reference book and a 22-page sans application note *should* look
different, and the shared part is the vocabulary, not the font stack.

```latex
\usepackage[book]{c47design}     % Latin Modern Roman/Mono + CM maths
                                 %   this manual's identity (default)
\usepackage[note]{c47design}     % TeX Gyre Heros + JuliaMono +
                                 %   NewCMSansMath, matches the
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
authoring interface: **how a key looks is a document setting, never a
per-key decision**, and no call-site ever changes when the look does.

Three renderings exist:

```latex
\keystyle{caps}    % a drawn keycap, shows the physical key
\keystyle{text}    % [ENTER], compact, good in dense tables
\keystyle{compact} % keys as caps, softkey labels and menus as text

\keyshape{tikz}   % how a drawn cap is rendered: rounded (default)
\keyshape{box}    % square, \fcolorbox, no TikZ dependency
```

`\keystyle` picks *whether* keys are drawn; `\keyshape` picks *how*.

`\fmkey{X}`, `\gmkey{X}` and `\lkey{X}` (a shifted softkey and a long
press) come with v1.0 from the application notes, which had them
first. No chapter uses them yet; until `c47design.sty` draws them they
render in the shared file's plain fallback.

Softkey (display) labels get their own cap: `\cmdmenu{X}` renders as a
grey-washed box under `caps`, so a keystroke sequence reads consistently
while still distinguishing "press this key" from "this softkey is
labelled X". `\cmd{}` stays plain in both styles: it names a catalog
identifier, not something on the display.

**Keys are R47 keys.** This manual is written from the R47's
perspective, and its text came from the *C47* wiki, so C47 gestures
leak in. `make refdb47-check-keys` catches a legend that does not exist
on an R47 (`\gkey{SIN}`: trig is `\fkey{7}`/`\fkey{8}`/`\fkey{9}`
there). When you deliberately cite the C47 form as a difference, mark
the line `% keys-ok: <why>`.
Calculator glyphs (`ℂ`, `◭`, `ⅅ` …) render in the C47 firmware font
inside a cap as they do in prose. That routing is independent of
either setting.

The manual ships **mixed**: drawn caps through Parts I and II (Tutorial
and Reference), where a reader is still learning the machine, and
`compact` in Part III, where dense reference tables would be hurt by a box on
every softkey label and menu. The physical keys stay drawn there, and
`cdesignfonts` spans all three parts, so calculator glyphs and the key font
are the same throughout: `[CASE UP]` in brackets
looks like two words, a cap like one key. The table of contents is set in
`text`. The seam is two lines in `tex/C47_R47_calc.tex`, next to the
two blocks of `\input{...}` chapter lines. Move them to move the seam,
or set one style twice to make the whole book uniform.

`\fkey{}` and `\gkey{}` with an *empty* argument mean the shift key
itself, and render as the badge alone. That is deliberate (50 places in
the manual rely on it, 24 `\fkey{}` and 26 `\gkey{}`), and since
`c47names.sty` v1.0 it is written down there as part of the shared
contract rather than being a house habit of ours.

### Two rules if you edit `c47design.sty`

1. **`fcol` and `gcol` mean "f shift" and "g shift" and nothing else.**
   Not a heading, not a rule, not a callout frame. The values come from
   upstream, which measured them for colour-blind contrast. Book chrome
   uses `boxink` / `boxback` / `warnink` precisely so it cannot borrow
   the shift blue. The old `r47blue` did, and that is the drift this
   rule prevents.
2. **`\key`, `\fkey` and `\gkey` must stay robust**, declared with
   `\DeclareRobustCommand`. `c47names.sty` v1.0 states this as the
   design layer's obligation, so it is no longer a rule only we
   remember. Four section titles use them, and section
   titles get written to the `.toc` and to PDF bookmarks; a fragile
   macro expands during that write and drops a `tikzpicture` into a
   context that cannot run it, producing an endless error cascade that
   looks exactly like a hung build. (This cost us a wrong diagnosis
   once: it was blamed on TikZ being slow.)
3. **Two keycap backends**, switched with `\keyshape{}`: `tikz`
   (default, rounded corners, matches the upstream appnote look) and
   `box` (`\fcolorbox`, square, no TikZ dependency). Whole-manual build
   cost measured at 20s text-only, 14s box, 25s tikz, so either is
   fine; pick on appearance, not speed.

## Using the RefDB47 tools manually

[RefDB47](https://gitlab.com/raprism/refdb47) is a SQLite + TSV
mirror of the c43 firmware (every menu, item, flag, key binding,
appnote citation). Five workflows below let you call it from
within an editing session. All are local-only; CI doesn't need
them. [`refdb47/usage.md`](../refdb47/usage.md) has the long-form reference.

### `\menuimage{NAME}`: embed a screenshot of a soft menu

```latex
\par\noindent\centerline{\menuimage{TRG}}     % page 1, default width
\menuimagep{ADV}{2}                            % explicit page
```

When you add a new menu image to a chapter:

```sh
make refdb47-data                              # if not already populated
make refdb47-stage-menu IMG=ADV                # copies RefDB47's output/tsv/menu_images/ADV.1.png
                                               # → tex/figures/menus/ADV.1.png
git add tex/figures/menus/ADV.1.png tex/XX-something.tex
```

The PDF still builds when the PNG is missing (a placeholder
frame renders instead), so reviewers without a local RefDB47 cache
aren't blocked by your edit.

### `\rpnprogram{NAME}`: externalise a worked-example program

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
[`refdb47/usage.md`](../refdb47/usage.md) for the full `meta.toml`
schema.

### `make refdb47-check-commands`: validate `\cmd{}`, `\cmdmenu{}` and `\menu{}` args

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

**ARG:** the argument is a known name plus a recognised trailing
value (`\cmd{FIX\,n}`, `\cmd{D.MAX = 64}`, `\cmd{IPGRP1\,3}`). Writing
the argument is the manual's own documented idiom, not an error.
Informational, does not exit 1; see `strip_arg_suffix` in
`tools/refdb47-check-commands.py` for the six recognised shapes.

```
ARG  tex/04-numentry.tex:339  \cmd{RNG\,nn} → 'RNGnn'  (argument form of 'RNG')
```

**UNKNOWN:** the argument matches no catalog or softmenu name, and no
recognised argument shape rescues it either. Typo or rename. Exits 1.

```
UNKNOWN  tex/06-tagging.tex:308  \cmd{CONV\_hp} → 'CONV_hp'  did you mean CONV?
```

**VAR-CMD:** the argument is the command name, not the variable. A
reserved variable has two names: the softkey that starts the solver
for that quantity, and the name a program stores to. `STO 'NPPER'`
reaches the TVM period count, `STO 'n'` makes a variable of the
reader's own, and the firmware translates only when the key is pressed.
refdb47 exports both in `variables.utf8.tsv`. Exits 1.

```
VAR-CMD  tex/13-tvm.tex:19  \vr{n} → 'n'
         that is the command name, the softkey that starts the solver.
         The variable is 'NPPER' …
```

**VAR-NEAR:** a `\vr{}` argument close to a reserved variable without
being one. A variable name the author chose (`tmp`, `ctr`, `maxIter`)
is never reported, since inventing one is the point of the macro. A
name a letter or two from a firmware variable is either a typo or a
long form no display shows, and the second case belongs in
`tools/vr-ignore.txt` with its reason. Exits 1.

```
VAR-NEAR  tex/13-tvm.tex:20  \vr{I\%/a} → 'I%/a'
          the firmware spells that variable 'I/a'. …
```

**RVAR:** the argument names a reserved variable, not a command.
`D.MAX`, `ACC`, `↑Lim` and 13 more are storage locations the firmware
marks `CAT_RVAR` in `items.c`, so `\cmd{}` is the wrong macro and
`\vr{}` is the right one. A name a command also carries stays
accepted, so `\cmd{X}` and `\cmd{A}` are untouched. Exits 1.

```
RVAR  tex/08-fractions.tex:9  \cmd{D.MAX} → 'D.MAX'
      'D.MAX' is a reserved variable (CAT_RVAR in items.c) and no command; write \vr{D.MAX}
```

**AMBIGUOUS:** a softkey label several commands share, written as if it
named one: `\mcmd{PER.}` could be IPER., FPER. or RPER. Name the one
meant, `\mcmdi{RPER.}{PER.}`, or write `\mfam{PER.}` for the whole
family. A label that is also a catalog name, `EDIT`, names that command
and is not reported. Exits 1.

**FAMILY:** `\mfam{X}` where X is no label several commands share. It
names one command, so it takes that command's macro. Exits 1.

```
AMBIGUOUS  tex/04-numentry.tex:277  \mcmd{PER.}: FPER., IPER., RPER.; write \mcmdi{FPER.}{PER.} or \mcmdi{IPER.}{PER.} or \mcmdi{RPER.}{PER.}, or \mfam{PER.} for the whole family
```

**MENU-ARRAY:** the commonest menu mistake, and a silent one: you
named the `menu_FOO[]` array from `softmenus.c` instead of the label
on the display. The PDF builds; the reader hunts for a string that is
nowhere on the machine. The message hands you the right name. Exits 1.

```
MENU-ARRAY  tex/02-quickstart.tex:146  \menu{IO} → 'IO'
            that is the softmenus.c array identifier; this menu displays as I/O
```

**MENU-UNKNOWN:** neither a display name nor a known array. Usually a
plain typo. Exits 1.

```
MENU-UNKNOWN  tex/06-tagging.tex:243  \menu{CONST} → 'CONST'  did you mean CNST?
```

A `NAME.PAGE` argument (the *menu.page* shorthand of
[§1.6](tex/01-introduction.tex), `\menu{PREF.4}{F1}` for page 4 of
the already-open `PREF` menu) is validated on its base, so the page
form needs no whitelist entry and a page reference to a menu you named
wrongly is still caught. The report says which base it judged:

```
MENU-ARRAY  tex/09-example.tex:12  \menu{IO.2} → 'IO.2' (page ref, base 'IO')
            that is the softmenus.c array identifier; this menu displays as I/O
```

**UNRESOLVED:** the checker hit LaTeX maths it has no mapping for.
Informational; extend `_LATEX_MAP` in
`tools/refdb47-check-commands.py`.

**GAP:** a catalog name no chapter mentions. Informational; the
manual is a tutorial, not a complete catalogue. Silence it with
`--no-gap`.

**CANDIDATE:** `--strict-cmd` only: a `\cmd{}` whose argument is a
softmenu name but not a catalog name, i.e. it probably wants
`\cmdmenu{}`.

Two whitelists, deliberately separate so that exempting a string as a
menu name does not also exempt it as a command name:
`tools/cmd-ignore.txt` for typographic uses with no firmware
counterpart, `tools/menu-ignore.txt` for the handful of legitimate
non-menus (the `\menuat{NAME}{Fn}` notation legend, the catalog path
`CAT.FCNS`, and three page references whose base is not a menu name
either). Adding an entry hides a real mismatch from review. Fix
the argument first, and reach for the whitelist only when the prose is
right and RefDB47 has no name for what it describes.

### Touching the shared vocabulary

`\cmd`, `\menu` and `\flag` are defined in
[`docs/styles/c47names.sty`](../styles/c47names.sty), which the
manual and the application notes both load. An edit there changes both
documents at once, so rebuild a note as well as the manual before
proposing one. There is no drift check any more, and none is needed:
the file has one copy in this repository.

A macro you need that the package does not have is a change to make in
the c47 repository first. Anything genuinely local (`\R`, the
`\menuimage` family, the index hooks) belongs in the preamble of
`tex/C47_R47_calc.tex` instead.

### `make check-index`: after a build, when the index matters

makeindex reserves four characters: `@` separates a sort key from the
text to print, `!` opens a sub-entry, `|` starts the page encapsulation
and `"` quotes the next one. An index entry containing one of them
unquoted fails in one of two ways, and neither appears in the LaTeX
log.

A second unquoted `@` makes makeindex drop the entry. The report goes
to `tex/commands.ilg`, nothing else reads that file, and the build
stays green with the command missing from the index.

A single `@` is the normal sort-key syntax, so an entry with one is
accepted even where nobody wrote it. Every amsmath operator expands to
an internal name ending in `@`:

```latex
\cmd{$\int$AREA}   % \indexentry{$\DOTSI \intop \ilimits@ $AREA|hyperpage}
```

makeindex takes the first half as the sort key, prints the second, and
`tex/commands.ind` gets a `$` with no partner. The next LaTeX run stops
on it, latexmk reports "lualatex: gave an error in previous invocation
of latexmk", and the real message sits 3600 lines into
`C47_R47_calc.log`.

```sh
make pdf
make check-index
```

The check names the entry, the page it came from and the macro behind
the `@`. The cure is to give the sort key yourself, with `\cmdi{KEY}{X}`
or `\cmds{KEY}{X}`.

### `make diff`: the changes marked on the page

A merge request reads as a list of diffs over LaTeX source. This is the
other half of the picture: the document itself, with what goes shaded
red and what comes shaded green, on the page where it lands.

```sh
make diff                      # master against your working tree
make diff MERGE=<branch>       # what merging that branch changes
make diff OLD=<rev> NEW=<rev>  # any two revisions
make diff LTX=<path.ltx>       # an application note instead of the manual
```

`MERGE` is the merge-request view and the one to reach for. It test
merges the branch onto `OLD` and compares `OLD` with the result, so the
page shows what the document becomes. A diff against the merge base
answers a different question, and answers it wrongly wherever master has
moved in the same files since the branch forked.

It writes `C47_R47_calc_Diff_Crop.pdf` beside the manual. Two things to know
when reading it: tables come through unmarked, because latexdiff cannot
mark up a `tabularx` row without losing it, and the diff carries no
index, because it holds both revisions and so both sets of index keys.
`../tools/latexdiff-build.py` states the rest of the reasoning at the top.

Write maths as the page needs it, adjacent groups included: `$a$$b$`
keeps maths from adding space where the calculator shows none. The diff
build post-processes those into `$a${}$b$` in its own temporary copy:
same rendering, and a form latexdiff can parse.

`LTX` names an application note, which is built the way it publishes,
by its own `build-note-100.sh` and the same crop, and lands in
`docs/appnotes` under the note's published name with `_Diff_Crop` on
it.

CI runs both, so a reviewer does not have to. `docs-manual` builds the
manual, its crop and the marked-up crop; `docs-appnotes` builds the
marked-up crop of each note the branch changes, and of no other. Both
compare against the merge request's target branch, against the
default branch on a branch with no merge request, and on the default
branch itself against the revision before the push, so a merge to
master keeps the marked-up build of what it brought. Both are
artefacts of the pipeline. A release tag has nothing to compare
against and gets the plain builds alone. `docs/tools/ci-diff.sh` is
the whole of it.

### `make refdb47-check-stamp`: after a firmware bump

`tex/firmware.tex` holds three hand-set macros (`\fwVersion`,
`\fwCommit`, `\fwDate`) that page 2 and the Credits chapter print to
say which firmware the edition describes. They are hand-set because
`input/` is gitignored and every release is a CI build, so a generated
stamp would be blank exactly where a reader looks.

```sh
make refdb47-check-stamp
```

Run it whenever RefDB47 re-ingests a new firmware tag, and update
`tex/firmware.tex` in the same commit. The refresh commands are in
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
tools/refdb47-emit-tex.py layout C47 --style sketch

# "Everywhere this verb appears" summary.
tools/refdb47-emit-tex.py verb-card SOLVE
```

Each command writes a ready-to-`\input` tabularx or TikZ snippet
to stdout (or `-o FILE`), preceded by an `% Auto-generated by …`
comment so the next editor can re-run the exact same recipe.
Make-target aliases exist:
`make refdb47-emit-{key-reach,menu-pages,layout,verb-card}`.

### Refreshing or bypassing the cache

The four `emit-tex` sub-commands take their data from the tracked
tables in `docs/refdb47/data/`. Add `--refresh` to run `make
refdb47-data` first, which rewrites those tables, or `--source
firmware` to use a fresh export in a tempdir instead (it shells out to
`tools/refdb47 export tsv`). Use the latter to try a newer firmware
without touching the tracked files.

## AI-assisted contributions (Claude Code / etc.)

[`AGENTS.md`](../../AGENTS.md) at the repository root is the
instructions file for AI tools working in this repository; its §8
covers comments and written text.

For the manual's own conventions, give the assistant this file and
[`refdb47/usage.md`](../refdb47/usage.md) as well:

```sh
aider --read AGENTS.md --read docs/manual/authoring.md \
      --read docs/refdb47/usage.md docs/manual/tex/12-stats.tex
```

For a one-shot prompt to a general-purpose LLM that doesn't take
attachments, paste *Writing conventions in one minute* and the relevant
*Using the RefDB47 tools manually* recipe from this file.

## Submitting changes

- Branch from `master` and open a merge request against it in
  [rpncalculators/c43](https://gitlab.com/rpncalculators/c43).
- Commit message: a short imperative subject, then a few lines on the
  *why*; the diff shows the *what*.
- Open work and reviewer feedback go into issues with the label
  `documentation`.
- Build clean: `make pdf` should finish with no LaTeX error and no
  `Missing character` line in `tex/C47_R47_calc.log`.

## Where to look next

- [`README.md`](README.md): the per-chapter file inventory and
  build/CI details.
- [`refdb47/usage.md`](../refdb47/usage.md): the RefDB47
  integration reference (full `\menuimage` / `\cmd` checker /
  `\rpnprogram` / emit-tool docs).
- The manual's previous home, [h2x/c47-wiki](https://gitlab.com/h2x/c47-wiki),
  now read-only: its `tex/CLAUDE.md` has the long-form writing
  conventions this file summarises, and `tex/TODO.md` the items still
  open at the move.

Reading offline? `tools/md2pdf.sh authoring.md` renders any of
these to PDF (quarto + typst), with fonts chosen to cover the
calculator glyphs the docs quote. The output is gitignored.
