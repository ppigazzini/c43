# Build Targets

## Application Notes
```
make AN0007                 - Build every .ltx of sources/AN0007_* at 100%, under its own name
make AN0007 stdcrop         - That note, the build that publishes: crop, in TeX Gyre Heros, MARGIN 3,5
make AN0007 VARIANT=crop    - The same cut back to the ink for the screen, with Crop on the end
make AN0007 VARIANT=115     - The same magnified to 115%, with 115 on the end
make all VARIANT=crop       - Every note this folder can build
make AN0007 PAPER=a4        - The same on A4, written to <name>A4.pdf; PAPER=letter is the default
make list                   - List the note numbers this folder can build
```

`stdcrop` is a word, not a target. Name it beside any note or beside `all`. It is `VARIANT=crop` at
this folder's own `MARGIN`, 3 mm at the sides and 5 mm top and bottom. `docs/manual/` has the same
word, where it also sets the text face; a note is already in TeX Gyre Heros, so here it sets only the
crop. `MARGIN=` still overrides the margin.

`make AN0007` on its own writes the note at 100% under the published name, with no crop and no annex.
That is a working copy. It is not the file that publishes.

`VARIANT`, `MARGIN` and `PAPER` are the same variables as in `docs/manual/Makefile`, where the same
document is `make pdf`. The plain build has no suffix. Every variant writes its own file, so one build
never overwrites another, and a misspelt value stops the run before any build starts.

`PAPER=a4` moves the note onto A4. The type block stays 6 by 8.5 in and the margins take up the
difference between the sheets, so the lines break in the same places and the page count is the same.
A note publishes on letter. `docs/manual/` has the variable the other way round.

`VARIANT=crop` is the screen size. The page is cut back to the ink plus 3 mm at the sides and 5 mm top
and bottom, so a reader fitting the page to the window gets larger text out of the same type. `MARGIN`
changes that, in mm, the sides first: `make AN0007 VARIANT=crop MARGIN=5,8`, or `MARGIN=5` for the
same all round.

`VARIANT=115` is the older enlargement, which keeps the paper size and magnifies the type so the
margins run off the sheet.

One window is taken for the whole note and every page is shown through it, so the text sits in the same
place on every page and the type is the same size throughout. Nothing is cut. The window comes from the
note itself, so one note's page size is not another's.

A note's section numbers stand to the left of the body text. The same width is added on the right, so
the white each side of the text is equal.

`../tools/pdfcrop-uniform.py` does the measuring, with Ghostscript. It sits one level up because
`docs/manual/` runs the same file, the way both reach `docs/styles/`.

## An Annex Bound Behind A Note
```
sources/AN00NN_Slug/<published name>-annex.pdf  - Appended to the Crop PDF, pages unchanged
```

A note that publishes with an annex behind it keeps that annex as a PDF in its own source folder, named
after the published PDF with `-annex` on the end. The `VARIANT=crop` build appends it after the crop, at
its own page size. AN0023 is the one that has an annex today, in both its source folders.

Only `VARIANT=crop` appends it. `make AN0023` writes the note alone, 15 pages against the 22 that
publish, under the published name. Do not send that file anywhere.

The annex is not rebuilt here and must not be. AN0023's annex is a Word document and only Windows Word
exports it with the right fonts: anything else substitutes the font and drops the Greek letters, with no
error. The PDF in the source folder was taken from the previously published PDF by removing the note
pages from the front. Do the same if the annex is revised, from a PDF that Windows Word wrote.

## Where Each PDF Is Written, And Under What Name
```
sources/published.tsv       - The table: the .ltx base name, a tab, the name it publishes under
listed in the table         - The PDF is written here, in docs/appnotes, under the table's name
not in the table            - The PDF is left beside its own .ltx, under the .ltx name
redlines                    - Produced separately; the Guide redline belongs in docs/appnotes
```

The published name is never worked out from the source name. AN0023 1.0 is dated 2026-04-13 in its
source and 2026-04-17 in its published name. AN0031 carries a different date and a different title.
Add a line to `sources/published.tsv` when a note is added, and edit its line when a note is re-dated
or re-titled. A source with no line is a technical note or an internal note, and stays in its folder.

## The Build Itself
```
sources/build-note-100.sh   - Three lualatex passes; the build behind every target
../tools/pdfcrop-uniform.py - The screen crop; one page size for the whole PDF, the same window everywhere
```

## Notes
- Run the target from inside `docs/appnotes`, not from the repository root.
- Every PDF comes from these targets. A raw `lualatex` run is not one.
- A note number with two source folders, AN0023 today, builds both folders.
- The source folder is cleaned after each build, so the `.aux`, `.log` and `.toc` files do not stay.
- Run the target twice after a change to a cross reference or to the table of contents. The script runs
  lualatex more than once, and a new label can still need a second target run to settle.
- A `Crop` PDF sits beside the plain one, under the same name plus `Crop`.
