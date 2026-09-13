# Build Targets

## Application Notes
```
make AN0007                 - Build every .ltx of sources/AN0007_* at 100%, under its own name
make AN0007 VARIANT=crop    - The same cut back to the ink for the screen, with Crop on the end
make AN0007 VARIANT=115     - The same magnified to 115%, with 115 on the end
make all VARIANT=crop       - Every note this folder can build
make list                   - List the note numbers this folder can build
```

`VARIANT` and `MARGIN` are the same variables as in `docs/manual/Makefile`, where the same document is
`make pdf`. The plain build has no suffix. Every variant writes its own file, so one build never
overwrites another, and a misspelt value stops the run before any build starts.

`VARIANT=crop` is the screen size. The page is cut back to the ink plus 3 mm at the sides and 5 mm top
and bottom, so a reader fitting the page to the window gets larger text out of the same type. `MARGIN`
changes that, in mm, the sides first: `make AN0007 VARIANT=crop MARGIN=5,8`, or `MARGIN=5` for the
same all round.

`VARIANT=115` is the older enlargement, which keeps the paper size and magnifies the type so the
margins run off the sheet.

One window is taken for the whole note, the union of every page's ink plus the margin, and every page is
shown through that same window. The window never moves, so the text sits in the same place on every page
and the type is the same size throughout. Nothing is cut: the widest page sets the window and every other
page keeps its own white.

Each note is measured on its own, so one note's page size is not another's.

`tools/pdfcrop-uniform.py` does the measuring, with Ghostscript. It is the same file as
`docs/manual/tools/pdfcrop-uniform.py`.

## An Annex Bound Behind A Note
```
sources/AN00NN_Slug/<published name>-annex.pdf  - Appended to the Crop PDF, pages unchanged
```

A note that publishes with an annex behind it keeps that annex as a PDF in its own source folder,
named after the published PDF with `-annex` on the end. The `VARIANT=crop` build appends it, at its own page
size, after the crop. AN0023 is the one that has one today, in both its source folders.

Only `VARIANT=crop` appends it. `make AN0023` writes the note alone, 15 pages against the 22 that
publish, under the published name. Do not send that file anywhere.

The annex is not rebuilt here and must not be. AN0023's annex is a Word document, and only Windows Word
exports it with the right fonts. The PDF in the source folder came out of the previously published file:
the note pages were dropped off the front and the annex pages kept. Do the same if the annex is ever
revised, from a PDF that Windows Word wrote.

The annex is appended after the crop, not before, so the crop window is measured from the note alone and
the annex pages keep the size they were written at. The published file therefore carries two page sizes,
which is what it carried before.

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
tools/pdfcrop-uniform.py    - The screen crop; one page size for the whole PDF, the same window everywhere
```

## Notes
- Run the target from inside `docs/appnotes`, not from the repository root.
- Every PDF comes from these targets. A raw `lualatex` run is not one.
- A note number with two source folders, AN0023 today, builds both folders.
- The source folder is cleaned after each build, so the `.aux`, `.log` and `.toc` files do not stay.
- Run the target twice after a change to a cross reference or to the table of contents. The script runs
  lualatex more than once, and a new label can still need a second target run to settle.
- A `Crop` PDF sits beside the plain one, under the same name plus `Crop`.
