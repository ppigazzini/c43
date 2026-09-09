# c47appnote.sty

The shared design language for C47/R47 application notes: page geometry, palette, keypress and screen
notation, callout blocks, listing and table styles, chart styles, running heads, the front and back
matter, and both keyboard maps.

It replaces the ~50 lines of definitions that AN0029, AN0030 and AN0031 each carried inline, with a
comment in each saying to consolidate them once all three had landed.

**AN0032 is the template and the reference.** Copy `../AN0032_Template/` to start a new note, and read AN0032
itself for what every construct looks like and when to use it.

## Using it

A note's whole preamble:

```latex
\documentclass[canadian]{article}
\usepackage{c47appnote}

\notenumber{032}
\noteshorttitle{Template}
\notedate{2026-07-29}
\notetitle{The Application Note Template}
```

The author is not a front-matter field. Attribution sits once, in `\authorblock` at the back beside
the colophon.

## Building

Two scripts build a note and publish it in one command. Run either from the note's own directory, with
the source file and the published name.

`../build-note-100.sh` publishes the PDF at the size LaTeX wrote it.

```
zsh ../build-note-100.sh AN-00NN-C47-R47-Application-Note-YYYY-MM-DD-XX-slug.ltx \
    "../../AN00NN YYYY-MM-DD C47 R47 XX Short Title.pdf"
```

`../build-note-115.sh` takes the same two arguments and magnifies the finished PDF to 115%. It calls the
first script with the scale, so there is one build and two sizes.

**`build-note-115.sh` is the one that publishes.** The file in `docs/appnotes/` is the 115% build, under
the published name. `build-note-100.sh` is for checking a note while it is being written: run it with no
published name, which writes `<note>-out.pdf` beside the source and leaves `docs/appnotes/` alone. Give
it a published name and it warns, because both scripts write the same file and the last one to run wins.

Both do four things.

- They run lualatex three times.
- They report the page count, the errors, the missing characters, the overfull boxes and the warnings.
- They write the PDF to `docs/appnotes/` under its published name.
- They clear every build artefact out of the source folder.

`build-note-100.sh` takes an optional third argument, any other scale. At 1 it copies the PDF and never
calls Ghostscript. Leave the published name off and the script stops after the build, writing
`<note>-out.pdf` beside the source and clearing nothing.

The published name is an argument because it cannot be derived. AN0023 is dated 2026-07-30 in its source
name and 2026-08-01 in its published one, and the initials differ as well.

**Three runs, not two.** Measured on AN0032 on 2026-08-29: the second run still reports `Label(s) may
have changed. Rerun to get cross-references right.` and the third reports nothing.

**The magnification is a post-process, not a setting in `c47appnote.sty`.** LaTeX composes the pages and
writes the file. The script then rescales each page of that file about its centre, so pagination cannot
move: the type is larger on the same sheet and the margins run off the edge. Measured on AN0032 page 5 at
150 dpi, the ink sits 0.787 in from the top edge unscaled and 0.080 in at 115%. That is inside the
hardware margin of most printers, so the running head and the footer are clipped on paper and are correct
on screen. 111.8% is the largest scale that keeps 0.25 in clear at the head.

By hand, the style files sit at `docs/styles/`, which is three directories up from a note, so `TEXINPUTS`
has to point at them, and the trailing colon keeps the default search path:

```
TEXINPUTS=../../../styles: lualatex AN-00NN-C47-R47-Application-Note-YYYY-MM-DD-XX-slug.ltx
```

They are one level above `docs/appnotes/` because the owner's manual under `docs/manual/` uses the same
files. `build-note-100.sh` sets this for you, along with `C47_FONT_DIR`.

Run that three times, then copy the PDF to `docs/appnotes/` under the published name.

## Requirements

- **lualatex.** The package calls `\RequireLuaTeX` and stops under pdflatex or xelatex.
- **TeX Live 2023 or later**, for TeX Gyre Heros, New Computer Modern Sans Math, tcolorbox, titlesec,
  tocloft, booktabs, pgfplots and unicode-math. Nothing else has to be installed.
- **`res/fonts/C47__StandardFont.ttf`**, the calculator's own display font, taken from this repository
  four directories above a note. The key legends on the keyboard maps are set in it, and it is the only
  face that has the firmware's glyphs. Without it the legends fall back to the body face, which has none
  of them, and the build stops on the missing characters rather than publishing a map with holes in it.
- **JuliaMono**, from <https://juliamono.netlify.app>. This is the one font the package cannot supply
  from TeX Live. The `\screen` and `\prog` boxes reproduce the calculator display and need its glyphs
  literally. Without it the package falls back to DejaVu Sans Mono and warns during the build.

## Options

| Option | Effect |
| --- | --- |
| `nofonts` | Do not touch the fonts; the note sets its own. |
| `serifmath` | Leave mathematics in the default face instead of matching the sans body. |

## What it defines

| Group | Commands |
| --- | --- |
| Keys | `\key` `\fkey` `\gkey` `\mkey` `\fmkey` `\gmkey` `\lkey` -- drawn here, *declared* in `c47names.sty` |
| Display | `\screen` `\prog` `\seq` `\keys` |
| Captures | `\shot` `\shotpair` `\shotfig` |
| Callouts | `note` `tip` `warning` |
| Listings | styles `c47text`, `c47code`, `c47inline`; `\lit` |
| Tables | `ntable`, `\hd`, booktabs rules |
| Charts | `nchart`, styles `canaxis` `canA` `canB` `canC` `canaccent` `canpoints` `canbars` `canemph` `canrest` |
| Markup | `\lsc` `\swatch` -- the others moved to `c47names.sty`, below |
| Front matter | `\notenumber` `\noteshorttitle` `\notedate` `\notetitle` `\notehead`, `revisions` + `\revision` |
| Back matter | `\colophon`, `\authorblock`, `\authors` + `\contributor`, `\keyboardappendix`, `\ckeyboard` `\rkeyboard`, `\kc` `\shiftcell` |

**A legend is spelled from `items.c`, never from a screen capture or an older document.** An item's two
name fields are its catalogue name and its soft-key name, and the soft-key name is the legend the menu
draws. `fonts.h` then gives the glyph for each character in it. AN0020 printed the exchange arrow U+21C4
on nine keys, where the firmware draws U+2194, because the legends were copied out of the word-processor
document it came from. Every legend that needs a firmware glyph is named in `c47keys.sty` with the item
number it came from, so it can be rechecked without leaving the repository. Add a legend there rather
than typing it into a note.

**A key legend is not always the command name.** `\key` and the keyboard maps print the legend on the bezel.
`\cmd` prints the name in the catalog. The change-sign key is `+/-` on the C47 bezel, `CHS` on the R47 bezel
and `CHS` in the catalog, `items.c` item 97, and each spelling is correct in its own macro. The exponent key
is `E` on the C47 bezel and `EEX` on the R47. Undo runs the other way: the catalog names it `UNDO`, item 1723,
and `⎌` is its soft-key label, which is `\cmdmenu`.

**A command name and a listing of it are spelled differently. `\prog` shows what rejig prints, `\cmd` the
name in the catalogue.** `\cmd` is set in the calculator's own face, so
every character in its argument has to be one the firmware draws. `\prog` is a rejig listing set in JuliaMono,
and rejig writes the same names in ordinary Unicode. `FORⓉⓄⓅ` is U+24C9 U+24C4 U+24C5 in a `\cmd` and `FORᵀᴼᴾ`
is U+1D40 U+1D3C U+1D3E in a `\prog`; `FOR𝑦ˣ` and `CL𝑥` use U+1D466 and U+1D465, which the calculator font
also does not have. Neither spelling is wrong. Each belongs in one macro and not the other.

`FORᵀᴼᴾ` in a `\cmd` is the one to watch, because it half works. U+1D40 `ᵀ` is in the calculator font and
U+1D3C `ᴼ` and U+1D3E `ᴾ` are not, so the build reports two missing characters where the name has three, and a
partial count is read as a font problem rather than as the wrong spelling. There is no fallback on the
calculator face, deliberately, so any such spelling stops the build instead of printing a lookalike.

U+1D40 is drawn because the firmware has its own glyph for it, `STD_SUP_BOLD_T`. There is no bold superscript
O or P, so those two are absent. The catalogue name takes the other superscript family whole, `STD_SUP_T`
`STD_SUP_O` `STD_SUP_P` at U+24C9 U+24C4 U+24C5, and the font draws all three. The hardest pair to tell apart
by eye is `STD_SUP_P` U+24C5 `Ⓟ` against `STD_SUB_P` U+24DF `ⓟ`, and the lower case pair repeats the trap at
U+2491 and U+24AB. The firmware uses all four. Read the codepoint, never the shape.

Checking a note is a scan of every `\cmd`, `\cmdi`, `\cmdM`, `\cmdmenu`, `\menu`, `\vr` and `\screen` argument
against the font's own cmap. On AN0007, 2026-08-31: 1491 arguments, 88 distinct codepoints, all of them drawn
by the font, and the four above confined to `\prog`.

# c47keys.sty

The **spelling** of a key legend, written once. It defines the 25 legends that need a glyph from
`C47__StandardFont.ttf`, one `\kl…` macro each, named after what the key does rather than after the glyph it
is drawn with. `c47appnote.sty` requires it, and both keyboard maps name their legends instead of spelling
them.

Every definition gives the codepoint and the `fonts.h` macro the glyph comes from, so a spelling can be
checked against the firmware without leaving the repository. A legend that is plain ASCII is not defined
here, and is typed into the map directly. The owner's manual can load the file the same way it loads
`c47names.sty`.

# c47names.sty

The **naming** vocabulary: the macros that state what a piece of text *is*, as opposed to how it looks.
`c47appnote.sty` requires it, so a note loading `c47appnote` gets all of it and needs no extra
`\usepackage`.

It is a separate file because it is shared. The same package is loaded by the unofficial C47/R47
owner's manual at <https://gitlab.com/h2x/c47-wiki>, which has its own typography and must not inherit
ours. Keeping the vocabulary in one file is what lets that manual's checkers, which validate every
`\cmd` against the firmware's own `items.c` and `softmenus.c`, be pointed at these notes too.

| macro | means | renders |
| --- | --- | --- |
| `\cmd{X}` | a command as the catalog names it | `SLVP` |
| `\cmdi{KEY}{X}` | ditto, with an explicit index key | `SLVP` |
| `\cmdM{$…$}` | ditto, maths argument | |
| `\cmdmenu{X}` | a command as its soft-key labels it | soft-key cap |
| `\cmdmenui{KEY}{X}` | ditto, with an explicit index key | soft-key cap |
| `\cmdmenuM{$…$}` | ditto, maths argument | soft-key cap |
| `\menu{NAME}` | a menu | `[UNCT]` |
| `\menuat{NAME}{SLOT}` | a position within one | `[EQN] F6` |
| `\flag{X}` | a user or system flag | `FLAG_CPXRES` |
| `\ann{X}` | a status-bar annunciator | **`RAD`** |
| `\vr{X}` | a named variable | `U.TAB` |
| `\reg{X}` | a stack register or display field | **X** |
| `\file{X}` | a path in the source tree | `src/testSuite/tests` |
| `\HW{X}` / `\TODO{X}` | draft markers, in the accent | |

`\cmd`, `\vr`, `\reg`, `\menu`, `\file`, `\HW` and `\TODO` were defined in `c47appnote.sty` until
2026-08-11 and take the same arguments as before. The others are new here.

Two things are worth knowing before you write a new one:

- **`\menu{UNCT}` now prints `[UNCT]`.** That is the only visible change the move made to these notes.
  The brackets come from the manual, where command names and menu names appear on nearly every page and
  need to be distinguishable. One `\renewcommand` in `c47appnote.sty` reverses it.
- **Nothing in `c47names.sty` may take an optional argument.** An optional argument makes a macro
  self-protecting, so a `\cmd` inside a `\caption` survives into the `.lot` unexpanded and re-fires its
  `\index` when the List of Tables is typeset. That is why the index-key forms are `\cmdi{KEY}{X}` and
  not `\cmd[KEY]{X}`. The file's own header explains it at length.

### Umbrellas

v1.0 adds the **keystroke** vocabulary. These are the macros a note already writes; what is new is that
`c47names.sty` now states what each one *means*, while `c47appnote.sty` and the manual's `c47design.sty`
go on drawing them their own way:

| macro | means |
| --- | --- |
| `\key{7}` | press the key whose primary legend is 7 |
| `\fkey{MODE}` | f shift, then the key whose orange label is MODE |
| `\gkey{CLK}` | g shift, then the key whose blue label is CLK |
| `\mkey{DEG}` | a soft key, named by the label the display prints above it |
| `\fmkey{U.P}` | f shift, then the soft key printed with U.P on its orange row |
| `\gmkey{REGR}` | g shift, then the soft key printed with REGR on its blue row |
| `\lkey{f}` | a long press |
| `\mvia{\gkey{TRG}}{\fkey{F5}}` | how a soft key is reached: which menu, which of its eighteen slots |

Nothing there draws anything you will see. Each is a deferred `\providecommand`, so this package's TikZ
caps win outright in a note and the manual's win in the manual, and the plain fallbacks matter only to a
document that loads `c47names.sty` on its own. What the declaration buys is a written contract: the
manual's `refdb47-check-keys.py` validates a legend against the firmware's own `assign.c`, and it can
only be pointed at these notes once `\fkey` means one thing in both trees.

`\mvia` and the three shifted/long forms cross in opposite directions: `\mvia` comes from the manual,
`\fmkey` `\gmkey` `\lkey` from these notes, so each side gains what the other had already proved.

Two parts of that contract are not met on this side yet, and nothing looks wrong today:

- **An empty argument means the shift key itself**, not a shifted key with a blank legend. The manual
  writes `\fkey{}` 24 times and `\gkey{}` 26; `\fmkey{}` and `\gmkey{}` read the same way. A design
  layer should emit the shift badge alone and no cap. All four of ours draw an empty cap, which no note
  has hit because none of them writes an empty argument.
- **A drawn cap has to be robust.** A tikzpicture cannot survive being written to a `.toc` and cannot run
  inside a PDF bookmark at all, so a `\key` in a section title needs `\DeclareRobustCommand` and
  `\texorpdfstring`. `c47design.sty` does that; ours are plain `\newcommand`. No note puts a cap in a
  heading so far.

## Credit

`\authorblock{name}{site}{email}` for one author. The site and the email are each optional; leave one
or both empty and the block prints what it was given. Never fill either in on somebody's behalf.

For two or more contributors use `\authors`, one `\contributor{name}{site}{email}{what they wrote}` per
line, in the order the work appears in the document. The fourth argument is required: attribution that
does not state who wrote what is not attribution.

```latex
\authors{
    \contributor{William Gordon Rutherdale}{}{}{This note}
    \contributor{Jaco Mostert}{}{}{Annex 1, the worked tutorial}
}
```

This covers the case where the `.ltx` is one author's and an annex bound behind it in the published PDF
is another's, which is how AN0023 comes out as `WGR JM` in its PDF filename and `WGR` in its source
filename. The initials in the filename and the lines in the block have to name the same people.

## Technical note

A note may keep a `TechnicalNote.ltx` beside its `.ltx`. It is the working material behind the note:
the reasoning, the measurements, the checks, the recipes, everything that a maintainer or a later
reader may want and a user does not. It uses the same preamble and builds with the same command, and
it opens with `\technicalnotehead{NNN}`, which prints the same warning in every note: machine-generated
working material, checked for its facts but not edited for reading, not part of the note.

The rule for what goes where: everything a user needs in order to learn or operate the feature is in
the application note. Everything else goes to the technical note. The technical note is source only;
its PDF is never copied to `docs/appnotes`.

## Colours

Seven colours, and two of them are spoken for. `fcol` (orange, `DE6E10`) means "reached through the f
shift" and `gcol` (blue, `2C6DB5`) means "reached through the g shift", everywhere, without exception:
not a heading, not a rule, not a running head, not a callout. Everything else is `keyink`, `soft`, or a
tint of `keyink`. `warnink` (`B3341F`) is the only accent, spent on the `warning` callout and on the
`\HW` and `\TODO` draft markers.

A filled panel is the calculator's own screen: only `\screen` and `\prog` take the `lcdbg` wash, so a
quotation of the calculator never looks like a quotation of a file. Rules take weight in one direction
only: 1pt masthead, 0.7pt table, 0.4pt every other hairline. No double rules, no vertical rules.

There is no separate callout for hardware differences. A feature a build does not offer, or a capture
that will not reproduce, costs the reader an hour, which is what a `warning` is for. Name the build in
the first sentence.

## Charts

**A chart separates its series by dash pattern and marker, not by hue.** `canA` solid, `canB` dashed,
`canC` dotted, in that fixed order, all in `keyink`. Magnitude uses the grey ramp `seq1`..`seq5`.
Emphasis is one mark in `keyink` against the others in `seq4`. Never a second y axis.

Exactly **one** hue is available, `chartink` (`#00A099`), for the single series that is the point of the
chart. That is not a stylistic choice. A categorical palette has to clear a chroma floor, a lightness
band, a contrast floor and a pairwise separation floor of ΔE ≥ 15 in normal vision and ≥ 8 under
simulated protanopia and deuteranopia. Orange and blue are already spent on the shifts and red on the
warning accent, and against those three reserved inks:

| Candidate | Verdict | Why |
| --- | --- | --- |
| violet `#8A5CC7` | unusable | collapses against `gcol`, ΔE 3.4 under protanopia |
| ochre `#8A6B00` | unusable | collapses against `warnink`, ΔE 2.5 under deuteranopia |
| teal `#00918A` | unusable | chroma 0.089, below the 0.10 floor: shows as grey |
| teal `#00A099` | **clears every check** | clears `warnink`, `fcol` and `gcol` on every pair, in normal vision and under all three simulated deficiencies |

Read AN0032 section 10 for the worked examples. If you add a colour, re-run the check rather than
eyeballing it.
