# Build Targets

Run every target from inside `docs/appnotes`.

## Application Notes
```
make                        - Build every note this folder can build, at 100%
make AN0007                 - Build every .ltx of sources/AN0007_*, at 100%
make stdcrop                - Every note, the build that publishes
make AN0007 stdcrop         - One note, the build that publishes
make list                   - List the note numbers this folder can build
```

## Options
```
stdcrop                     - crop at the margin below; the options that publish, under one word
VARIANT=crop                - Also write <name>Crop.pdf, cut back to the ink for the screen
VARIANT=115                 - Also write <name>115.pdf, magnified to 115% on the same paper
MARGIN=3,5                  - The crop margin in mm, sides then top and bottom; MARGIN=5 is all round
PAPER=a4                    - Write <name>A4.pdf on A4 paper; PAPER=letter is the default
```

An option is a word or a `NAME=value` typed after the target. Write as many as the build needs, in any
order, separated by a space:

```
make AN0007 stdcrop                     that note, the build that publishes
make AN0007 VARIANT=crop MARGIN=5       that note, cropped at 5 mm all round
make AN0007 VARIANT=115                 that note, the 115% enlargement
make AN0020 PAPER=a4                    that note at 100%, on A4
make AN0023 VARIANT=115 PAPER=a4        that note, the 115% enlargement, on A4
make stdcrop PAPER=a4 MARGIN=5          every note, cropped at 5 mm, on A4
```

Each combination writes its own file, so one build never overwrites another. A value that is not in the
list above stops the run before any build starts.

`stdcrop` is an option word, not a target of its own. Typed alone it means every note.

A note publishes at the crop size, under the base name plus `Crop`. `sources/published.tsv` gives the
base name.

A note that more than one author works on, or is expected to, has no date in its source name. A source
date goes stale as soon as a second author edits the file, so only the PDF is dated, and that date is the
date it published. AN0007, AN0023 and AN0031 are written that way.

`make AN0007` with no option after it writes the note at 100%, with no crop and no annex, under the base
name alone. That file is a working copy.

`VARIANT=crop` is the screen size. The page is cut back to the ink plus 3 mm at the sides and 5 mm top
and bottom, so a reader who fits the page to the window gets larger text out of the same type. `MARGIN`
sets those two figures, the sides first.

One window is measured for the whole note, and every page is shown through it. The text therefore sits
in the same place on every page, and the type is one size throughout. Each note is measured on its own,
so two notes seldom share a page size.

The top and bottom of the window hold every page's ink. The sides are taken at the 98th percentile, so a
page or two in a hundred can lose a few points at the edge rather than the whole note standing off to
make room for them. At least one page is allowed to lose ink, whatever the note length, or a short note
would take its widest page and trim nothing. The measurer names those pages, and how much each loses, at
the end of its report.

A note's section numbers sit to the left of the body text. The same width is added on the right, which
puts equal white each side of the text.

`VARIANT=115` is the older enlargement. The paper size is unchanged and the type is magnified, so the
margins run off the sheet.

`PAPER=a4` moves the note onto A4. The type block is fixed at 6 by 8.5 in and the margins take up the
difference between the two sheets, so the lines break in the same places and the page count is the same.
A note publishes on letter paper.

`../tools/pdfcrop-uniform.py` measures the ink, with Ghostscript.

## An Annex Bound Behind A Note
```
sources/AN00NN_Slug/<base name>-annex.pdf  - Appended to the Crop PDF, pages unchanged
```

A note that publishes with an annex behind it keeps that annex as a PDF in its own source folder, named
after the base name with `-annex` on the end. The crop build appends it after the crop, at its own page
size. AN0023 has one, in both its source folders. A source whose .ltx has `\label{annex1}` contains the annex as a section, and its annex PDF is left out; AN0023 1.2 is written that way.

Only the crop build appends it. `make AN0023` writes the 1.0 note alone, 10 pages against the 17 that
publish. Do not send that file to anyone.

The annex is never rebuilt here. AN0023's annex is a Word document, and only Windows Word exports it
with the right fonts. Anything else substitutes the font and drops the Greek letters, and reports no
error. The PDF in the source folder was taken from the previously published PDF by removing the note
pages from the front. Do the same if the annex is revised, from a PDF that Windows Word wrote.

## Where Each PDF Is Written, And Under What Name
```
sources/published.tsv       - The table: the .ltx file name, a tab, the base name it takes
listed in the table         - The PDF is written here, in docs/appnotes, under the table's base name
not in the table            - The PDF is left beside its own .ltx, under the .ltx name
redlines                    - Produced separately; the Guide redline belongs in docs/appnotes
```

The base name is never worked out from the source name. The AN0032 Template is dated 2026-07-29 in its
source and 2026-08-01 in its base name. Add a line to
`sources/published.tsv` when a note is added, and edit its line when a note is re-dated or re-titled.
A source with no line is a technical note or an internal note, and is left in its folder.

## The Build Itself
```
sources/build-note-100.sh   - Three lualatex passes; the build behind every target
../tools/pdfcrop-uniform.py - The screen crop; one page size for the whole PDF, the same window everywhere
```

## Notes
- Every PDF comes from these targets. A raw `lualatex` run is not one.
- A note number with two source folders, such as AN0023, builds both folders.
- The source folder is cleaned after each build, so no `.aux`, `.log` or `.toc` file is left in it.
- Run the target twice after a change to a cross reference or to the table of contents. The script runs
  lualatex more than once, and a new label can still need a second target run to settle.
- The crop build leaves one PDF per source. The uncropped file is deleted once it has been cropped,
  in `docs/appnotes` and in a source folder alike, because the crop is the build that publishes.

## Writing A Note

The conventions a note shares with the owner's manual are in
[`../authoring.md`](../authoring.md): sourcing every claim, the naming
macros of `c47names.sty`, British spelling, and `\enquote{…}` for
quoted prose. This file covers only the build.
