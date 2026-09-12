# Build Targets

Run these from `docs/manual/`. TeX Live is the only requirement; `README.md` names the
packages and `doc/authoring.md` covers writing for the manual.

## Documents
```
make pdf                    - Build C47_R47_calc.pdf beside this file
make sampleC47font          - Build sampleC47font.pdf, the calculator glyph sample
make pdf115                 - Build the manual and rescale it to 115%
make sampleC47font115       - Build the sample and rescale it to 115%
make pdfHeros115            - The manual in TeX Gyre Heros, rescaled to 115%
make sampleHerosC47font115  - The sample in TeX Gyre Heros, rescaled to 115%
make watch                  - Rebuild on every source change (latexmk -pvc)
```

The two 115% targets rescale the PDF from the build they ran, in place and under the same name.
The page size does not change, so the margins run off the sheet rather than the type getting
smaller, and pagination cannot move. This is what
`docs/appnotes/sources/build-note-115.sh` does to an application note, and 115% is the size
the notes publish at. Pass another factor with `SCALE=`, for example
`make pdf115 SCALE=1.118`, which is the largest factor that keeps a quarter inch clear at the
head of an appnote page.

The two `Heros` targets set the body in TeX Gyre Heros, the free Helvetica the application
notes are set in. They pass `c47design`'s `heros` option on the command line, which changes
the text faces and leaves the maths and the monospace face as the book pairing has them. Each
writes its own name, `C47_R47_calc-heros.pdf` and `sampleC47font-heros.pdf`, and keeps its own
aux files, so the Latin Modern PDFs stay where they are.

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
