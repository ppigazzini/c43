# Build Targets

Run these from `docs/manual/`. TeX Live is the only requirement; `README.md` names the
packages and `authoring.md` covers writing for the manual.

**The LaTeX kernel has to be 2025/06/01 or newer**, and the document stops with a
message if it is not. An older kernel writes the index entry of a command name into
the table of contents, so a title reads `commands]IF|hyperpageIF` and nothing in the
log reports it. TeX Live 2026 is fine. On TeX Live 2025, point `tlmgr` at the frozen
repository of that year and update:

```sh
tlmgr option repository \
  https://ftp.math.utah.edu/pub/tex/historic/systems/texlive/2025/tlnet-final
tlmgr update --self --all
```

The first line of `tex/C47_R47_calc.log` names the kernel you have.

## Documents
```
make                        - Build C47_R47_calc.pdf beside this file
make pdf                    - The same
make stdcrop                - The manual, the build that publishes
make pdf stdcrop            - The same
make sampleC47font          - Build sampleC47font.pdf, the calculator glyph sample
make watch                  - Rebuild on every source change (latexmk -pvc)
```

## Options
```
stdcrop                     - crop, in TeX Gyre Heros, at MARGIN 5; the options that publish
VARIANT=crop                - Also write <name>Crop.pdf, cut back to the ink for the screen
VARIANT=115                 - Also write <name>115.pdf, magnified to 115% on the same paper
FONT=heros                  - Set the body in TeX Gyre Heros and write <name>Heros.pdf
MARGIN=5                    - The crop margin in mm all round; MARGIN=3,5 is sides, then top and bottom
PAPER=letter                - Write <name>Letter.pdf on letter paper; PAPER=a4 is the default
SCALE=1.15                  - The VARIANT=115 factor; 1.118 keeps a quarter inch clear at the head
```

An option is a word or a `NAME=value` typed after the target. Write as many as the build needs,
in any order, separated by a space:

```
make pdf stdcrop                        the manual, the build that publishes
make pdf VARIANT=crop FONT=heros        that same pair written out, which is what stdcrop means
make pdf VARIANT=crop MARGIN=3,5        the manual cropped, 3 mm at the sides and 5 top and bottom
make pdf VARIANT=115 SCALE=1.118        the manual enlarged, at a factor of your own
make pdf FONT=heros PAPER=letter        the manual in TeX Gyre Heros, on letter paper
make sampleC47font VARIANT=crop         the glyph sample, cropped
```

Each combination writes its own file, so one build never overwrites another. A value that is not
in the list above stops the run before any build starts.

`stdcrop` is an option word, not a target of its own. Typed alone it means the manual.

`VARIANT=crop` is the screen size. The page is cut back to the ink plus `MARGIN`, so a reader who
fits the page to the window gets larger text out of the same type.

`VARIANT=115` is the older enlargement. The paper size is unchanged and the type is magnified, so
the margins run off the sheet. `SCALE` sets the factor.

`PAPER=letter` moves the manual onto letter paper. The type block is fixed and the margins take up
the difference between the two sheets, so the lines break in the same places and the page count is
the same. `tex/C47_R47_calc.tex` states the two figures.

One window is measured for the whole file, and every page is shown through it. The text therefore
sits in the same place on every page, and the type is one size throughout.

The top and bottom of the window hold every page's ink. The sides are taken at the 98th percentile,
so a page or two in a hundred can lose a few points at the edge rather than the whole file standing
off to make room for them. At least one page is allowed to lose ink, whatever the file length, or a
short file would take its widest page and trim nothing. The measurer names those pages, and how much
each loses, at the end of its report.

The manual has tables that run past the measure on the right. The same width is added on the left,
so the white each side of the text is equal.

`../tools/pdfcrop-uniform.py` measures the ink, with Ghostscript, and Ghostscript then writes the
window as the CropBox of every page. The pages are rewritten, not placed into a new document, so the
links, the table of contents and the bookmarks work in the cropped file as they do in the plain one.
`pdfpages`, and `pdfjam` built on it, drop all three.

`FONT=heros` sets the body in TeX Gyre Heros, the free Helvetica the application notes are set
in. It gives `c47design` its `heros` option on the command line, which changes the text faces and
leaves the maths and the monospace face as the book pairing has them. The build takes its own job
name, so it keeps its own aux files as well.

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
