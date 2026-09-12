# Build Targets

Run these from `docs/manual/`. TeX Live is the only requirement; `README.md` names the
packages and `doc/authoring.md` covers writing for the manual.

## Documents
```
make pdf                    - Build C47_R47_calc.pdf beside this file
make sampleC47font          - Build sampleC47font.pdf, the calculator glyph sample
make pdf115                 - Also write C47_R47_calc115.pdf at 115%
make sampleC47font115       - Also write sampleC47font115.pdf at 115%
make pdfHeros               - Write C47_R47_calcHeros.pdf, the manual in TeX Gyre Heros
make pdfHeros115            - Also write C47_R47_calcHeros115.pdf at 115%
make sampleC47fontHeros     - Write sampleC47fontHeros.pdf, the sample in TeX Gyre Heros
make sampleC47fontHeros115  - Also write sampleC47fontHeros115.pdf at 115%
make pdfCrop                - Also write C47_R47_calcCrop.pdf, cropped for the screen
make sampleC47fontCrop      - Also write sampleC47fontCrop.pdf, cropped for the screen
make pdfHerosCrop           - Also write C47_R47_calcHerosCrop.pdf
make sampleC47fontHerosCrop - Also write sampleC47fontHerosCrop.pdf
make watch                  - Rebuild on every source change (latexmk -pvc)
```

Every target writes its own file, so a build never overwrites another one. The names are the
document, then `115`, `Crop`, `Heros`, `Heros115` and `HerosCrop`.

A 115% target builds the document first, then writes the rescaled pages to the `115` name. The
page size does not change, so the margins run off the sheet rather than the type getting
smaller, and pagination cannot move. This is what
`docs/appnotes/sources/build-note-115.sh` does to an application note, and 115% is the size
the notes publish at. Pass another factor with `SCALE=`, for example
`make pdf115 SCALE=1.118`, which is the largest factor that keeps a quarter inch clear at the
head of an appnote page.

A `Crop` target is the screen size. The page is cut back to the ink plus 5 mm, so a reader
fitting the page to the window gets larger text out of the same type. One box is used for the
whole file, the union of every page's ink, which is what keeps the enlargement the same on
every page; a per-page crop would shrink a sparse page and blow its text up. Change the margin
with `CROPMM=`, for example `make pdfCrop CROPMM=8`.

`tools/pdfcrop-uniform.py` measures the boxes with Ghostscript and shows each page through a
window of the one size, centred on that page's own ink. The size comes from the 95th percentile
page, not the widest one, so a single wide table cannot hand its extra white to every other
page; the few pages above that size are reduced to fit, and the script prints how many and by
how much. Set `PERCENTILE` in the script to 100 to reduce nothing and let the widest page set
the size. The window is a `pdfpages` viewport, one `\includepdf` per page in a generated LaTeX
file, because neither ready-made tool can place pages this way: `pdfcrop` takes one box for the
whole file, and `pdfjam` reads the first page's size and applies it to the rest, which cut every
page larger than the first.

The `Heros` targets set the body in TeX Gyre Heros, the free Helvetica the application notes are
set in. They pass `c47design`'s `heros` option on the command line, which changes the text
faces and leaves the maths and the monospace face as the book pairing has them. Each takes its
own job name, so it keeps its own aux files as well.

## Checks
```
make refdb47-check-commands - Validate \cmd and \cmdmenu names in CHAPTER (default tex/30-fnref.tex)
make refdb47-check-keys     - Validate \key, \fkey and \gkey legends against the R47 keyboard data
make refdb47-check-stamp    - Verify tex/firmware.tex names the firmware RefDB47 ingested
make refdb47-check-listings - Report program listings that no longer match their byte code
make refdb47-check-programs - Run the programs in tex/programs/ on t47
make refdb47-check-trace    - Compare each program's trace column against its listing
make check-appnote-list     - Report whether tex/appnotes-list.tex is stale
```

## Generated sources
```
make refdb47-data           - Refresh the five tables in docs/refdb47/data/ (needs RefDB47)
make refdb47-stage-menu IMG=ADV - Copy one menu image into tex/figures/menus/
make refdb47-regen-programs - Rewrite tex/programs/*/program.tex through rejig
make appnote-list           - Regenerate tex/appnotes-list.tex from the appnote filenames
```

## Utilities
```
make clean                  - Remove the aux files in tex/, keep the PDF
make distclean              - Remove the aux files and the PDF
make help                   - List every target with a one-line description
```

## Fonts and glyphs
- The style layer is `docs/styles/`, shared with `docs/appnotes/`. `make` reaches it through
  `TEXINPUTS`, and names the calculator's faces through `C47_FONT_DIR`.
- A calculator glyph is typed as the character itself. `c47glyphs.sty` puts
  `C47__StandardFont.ttf` behind the text faces, so a glyph Latin Modern lacks is drawn from
  the calculator's font. `make sampleC47font` prints a sample of them.
- `\rsym{X}` sets one glyph in that font at a matched size, and `\rsym{\char"NNNN}` reaches a
  code point Unicode does not assign. Application note AN0032 prints the whole character set.

## A build that passed
A clean build ends with no LaTeX error, no `Missing character` line and no unresolved
reference. Check the exit status of `make pdf`, then read `tex/C47_R47_calc.log`: a
`-file-line-error` build writes errors as `./file.tex:304:`, so a search for a leading `!`
misses them.
