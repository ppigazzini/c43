# Building the Manual

Run every command below in `docs/manual`. TeX Live is the only requirement, and `README.md` names the
packages.

## LaTeX version
- LaTeX must be dated 2025/06/01 or newer. The build stops with a message if it is not.
- An older LaTeX writes a command's index entry into the table of contents, so a title shows as
  `commands]IF|hyperpageIF`, and the log reports nothing.
- TeX Live 2026 is new enough. On TeX Live 2025, point `tlmgr` at that year's frozen repository and
  update:

```sh
tlmgr option repository \
  https://ftp.math.utah.edu/pub/tex/historic/systems/texlive/2025/tlnet-final
tlmgr update --self --all
```

- The first line of `tex/C47_R47_calc.log` gives the LaTeX date you have.

## Documents
```
make                        - The manual as it publishes: C47_R47_calc.pdf, beside this file
make pdf                    - The same
make watch                  - Rebuild on every change to a source file (latexmk -pvc)
make redline                - The manual, new text in red, removals left out; see Redlines
make diff                   - The manual, removals and new text both shown; see Redlines
make stdcrop                - The manual, shortcut for cropped and in Heros font
make pdf stdcrop            - The same
make sampleC47font          - sampleC47font.pdf, a sample of the calculator's characters
```

## Options
`<name>` below is the document's file name, `C47_R47_calc` or `sampleC47font`.

```
VARIANT=crop                - Also write <name>_Crop.pdf, trimmed to the printed content for reading on a screen
VARIANT=115                 - Also write <name>115.pdf, the type enlarged on the same paper
SCALE=1.15                  - The VARIANT=115 factor; 1.118 keeps a quarter inch clear at the head
FONT=heros                  - Set the text in TeX Gyre Heros and write <name>Heros.pdf
MARGIN=5                    - The crop margin in mm all round; MARGIN=3,5 is sides, then top and bottom
PAPER=letter                - Write <name>Letter.pdf on letter paper; PAPER=a4 is the default
GLYPHS=1                    - Add the glyph table appendix and write <name>_withGlyphs.pdf
stdcrop                     - The options the manual publishes with: VARIANT=crop and FONT=heros at MARGIN 5
```

Options go after the command,
in any order. Each combination writes its own file, so one build never overwrites another. A value not in
the table stops the run before anything is built.

```
make pdf stdcrop                        The manual, shortcut for cropped and in Heros font
make pdf VARIANT=crop FONT=heros        That same pair written out, which is what stdcrop means
make pdf VARIANT=crop MARGIN=3,5        The manual cropped, 3 mm at the sides and 5 top and bottom
make pdf VARIANT=115 SCALE=1.118        The manual enlarged, at a factor of your own
make pdf FONT=heros PAPER=letter        The manual in TeX Gyre Heros, on letter paper
make sampleC47font VARIANT=crop         The character sample, cropped
```

- `stdcrop` on its own means the manual.
- `PAPER=letter` keeps the printed area the same, so the lines break in the same places and the page
  count does not change. `tex/C47_R47_calc.tex` gives the two sizes.
- `VARIANT=115` is the older enlargement. The paper stays the same size, so the margins run off the sheet.
  `SCALE` sets the factor.
- `FONT=heros` is the free Helvetica-looking font that also the application notes are set in.

## The crop
- The crop trims every page to the printed content plus the margin, for reading on a screen.
- Every page gets the same crop, so the text sits in the same place on every page.
- A page or two can lose a little at the edge. `../tools/pdfcrop-uniform.py` names them in its report.
- The links, the table of contents and the bookmarks still work in the cropped file.

## Redlines
A redline is the manual with its changes against an older version marked on the page. `OLD` names the
older version. The command picks the kind:

- `make redline` shows the manual as it is now, with new text in red and removed text left out.
- `make diff` shows both: removed text on a red background and new text on a green one.

```
OLD=<version>                             - The older version: a branch, a commit or a tag
make redline OLD=<version>                - The manual in your files now, new text in red
make diff OLD=<version>                   - The manual in your files now, against the older version
make diff OLD=<version> MERGE=<branch>    - The manual as it becomes when <branch> is merged, against the older version
make diff OLD=<version> NEW=<version>     - The manual at version NEW, against the older version
make diff OLD=<version> NOTES=1           - Also a comment in the PDF on each changed paragraph, with the changed LaTeX lines
make diff OLD=<version> LTX=<path>        - A redline of an application note instead, see docs/appnotes/BUILD.md
```

Without `OLD=`, both compare against `upstream/master`, or `origin/master` where your copy of the
repository has no `upstream`, and print which one they used.

```
make redline                                    the manual in your files, new text since master in red
make redline OLD=HEAD                           the manual in your files, new text since your last commit in red
make redline FONT=heros PAPER=letter            the same in TeX Gyre Heros, on letter paper
make diff OLD=origin/master                     the manual in your files, against master
make diff OLD=origin/master MERGE=my-branch     the manual once my-branch is merged, against master
make diff OLD=a80509068^ NEW=a80509068          the change commit a80509068 made; ^ is the commit before it
make diff OLD=origin/master NOTES=1             the manual against master, with a comment on each change
```

- `make redline` writes `C47_R47_calc_Redline_Crop.pdf` beside this file. `make diff` writes
  `C47_R47_calc_Diff_Crop.pdf`; a version from before the `_Crop` name writes `C47_R47_calc_DiffCrop.pdf`.
  Git ignores both.
- Each file is copied to a name ending in `_vs_OLD_` and the first eight digits of the commit it was compared
  against, the default `OLD` included, eg. `C47_R47_calc_Redline_Crop_vs_OLD_79e7a528.pdf`. When run by
  CI, no such copies are made.
- Tables are not marked, and neither kind has an index.
- `make redline` takes `OLD` only. `MERGE`, `NEW` and `NOTES` belong to `make diff`.
- Both take the options of `make pdf`, `VARIANT`, `FONT`, `PAPER`, `MARGIN` and `SCALE`, and add the same
  to the file name, as `C47_R47_calc_RedlineHerosLetter115.pdf`. Without `VARIANT` the file is cropped.
  `VARIANT=` left empty gives the uncropped one.
- GitLab builds a redline of the manual on a branch and in a merge request, in its `docs-manual` job.

Two lines that work as typed. Commit a80509068 added a "C47 difference" box to the stopwatch chapter, on
page 219, and `a80509068^` is the commit before it:

```
make redline OLD=a80509068^                 shows differences in red, not highlighting deletions
make diff OLD=a80509068^ NEW=a80509068      shows deletions and additions
```

### The changed pages only
`make redline changed` cuts the redline to the front page plus the pages latexdiff marked, and drops the
others. Name `changed` beside `redline` on the same line.

```
make stdcrop redline changed              the published redline, cut to its changed pages
make redline changed OLD=<version>        the same against another version
```

- It writes `C47_R47_calc_Redline<suffix>_ChangedPages.pdf` beside the full redline, and needs poppler
  (`pdfseparate`, `pdfunite`) and Ghostscript.
- The pages come from the build: `latexdiff-build.py` records the page of every mark it sets and writes
  the list beside the PDF, `C47_R47_calc_Redline_Crop.pages`. A diff writes one too.
- A redline built before that list existed is scanned instead: a page is kept by the count of bright-red
  markup pixels on it, and `CHANGEDMIN` is the floor.
- The tool is `../tools/redline-select-changed-pages.py`, and it also serves `docs/appnotes`.

## Checks
```
make refdb47-check-commands - Check the \cmd and \cmdmenu names in CHAPTER (default tex/30-fnref.tex)
make refdb47-check-keys     - Check the \key, \fkey and \gkey legends against the R47 keyboard data
make refdb47-check-stamp    - Check that tex/firmware.tex names the firmware RefDB47 read in
make refdb47-check-listings - Report program listings that no longer match their byte code
make refdb47-check-programs - Run the programs in tex/programs/ on t47
make refdb47-check-trace    - Compare each program's trace column against its listing
make check-appnote-list     - Report whether tex/appnotes-list.tex is out of date
```

## Generated sources
```
make refdb47-data           - Refresh the five tables in docs/refdb47/data/ (needs RefDB47)
make refdb47-stage-menu IMG=ADV - Copy one menu image into tex/figures/menus/
make refdb47-regen-programs - Rewrite tex/programs/*/program.tex through rejig
make appnote-list           - Regenerate tex/appnotes-list.tex from the application note file names
```

## Tidying up
```
make clean                  - Remove LaTeX's working files in tex/, keep the PDF
make distclean              - Remove LaTeX's working files and the PDF
make help                   - List every make command with one line on each
```

## Fonts and characters
- The style files are in `docs/styles/`, shared with `docs/appnotes/`. `make` finds them through
  `TEXINPUTS`, and finds the calculator's fonts through `C47_FONT_DIR`.
- A calculator character is typed as itself. `c47glyphs.sty` puts `C47__ManualFont.ttf`, Latin Modern
  Math and `C47__StandardFont.ttf` behind the text fonts, in that order, so a character Latin Modern
  lacks is taken from the first of them that has it. `make sampleC47font` prints a sample of them.
- `\char"NNNN` reaches a character Unicode leaves unassigned. `\uglyph{X}` sets a character as Unicode
  draws it, never the calculator's glyph. Application note AN0032 prints the whole character set.

## A build that passed
- A clean build ends with no LaTeX error, no `Missing character` line and no unresolved reference.
- Check the exit status of `make pdf`, then read `tex/C47_R47_calc.log`. The log writes an error as
  `./file.tex:304:`, so a search for a leading `!` misses it.

## Writing for the manual
The conventions are in `authoring.md`.
