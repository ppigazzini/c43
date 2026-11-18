# Building the Application Notes

Run every command below in `docs/appnotes`.

## Application Notes
```
make                        - Every note, at 100%
make AN0007                 - Every note in sources/AN0007_*, at 100%
make stdcrop                - Every note, as it publishes
make AN0007 stdcrop         - Every note in sources/AN0007_*, as it publishes
make list                   - The note numbers this folder can build
make AN0007 redline         - Every note in sources/AN0007_*, new text in red, removals left out; see Redlines
make AN0007 diff            - Every note in sources/AN0007_*, removals and new text both shown; see Redlines
```

## Options
`<name>` below is the note's published name, see Published Names.

```
VARIANT=crop                - Also write <name>Crop.pdf, trimmed to the printed content for reading on a screen
VARIANT=115                 - Also write <name>115.pdf, the type enlarged to 115% on the same paper
MARGIN=3,5                  - The crop margin in mm, sides then top and bottom; MARGIN=5 is all round
PAPER=a4                    - Write <name>A4.pdf on A4 paper; PAPER=letter is the default
stdcrop                     - The options a note publishes with: VARIANT=crop at the default MARGIN
```

Options go after the command, in any order. Each combination
writes its own file, so one build never overwrites another. A value not in the table stops the run
before anything is built.

```
make AN0007 stdcrop                     that note, as it publishes
make AN0007 VARIANT=crop MARGIN=5       that note, cropped at 5 mm all round
make AN0007 VARIANT=115                 that note, at 115%
make AN0020 PAPER=a4                    that note at 100%, on A4
make AN0023 VARIANT=115 PAPER=a4        that note, at 115%, on A4
make stdcrop PAPER=a4 MARGIN=5          every note, cropped at 5 mm, on A4
```

- `stdcrop` on its own means every note.
- `make AN0007` with no option writes the note at 100%, uncropped and without an annex. That file is
  a working copy.
- A note publishes on letter paper. `PAPER=a4` keeps the printed area at 6 by 8.5 in, so the lines break
  in the same places and the page count does not change.
- `VARIANT=115` is the older enlargement. The paper stays the same size, so the margins run off the sheet.

## The Crop
- The crop trims every page to the printed content plus the margin, for reading on a screen.
- Every page of a note gets the same crop, so the text sits in the same place on every page.
- A page or two can lose a little at the edge. `../tools/pdfcrop-uniform.py` names them in its report.
- The uncropped PDF is deleted once it is cropped.

## Published Names
```
sources/published.tsv       - One line per note: its file name, a tab, its published name
listed                      - The PDF is written in docs/appnotes under the published name
not listed                  - The PDF is left in the note's folder under the note's file name
```

- A note publishes as `<published name>Crop.pdf`.
- The published name is looked up, never worked out from the file name. The AN0032 Template file is
  dated 2026-07-29, and its published name 2026-08-01.
- Add a line when a note is added. Edit it when a note is re-dated or re-titled.
- A note with no line is a technical or internal note.
- A note that more than one author works on has no date in its file name, because that date is out of
  date after the second author's first edit. The PDF takes the date it published. AN0007, AN0023 and
  AN0031 are written that way.

## An Annex Bound Behind a Note
```
sources/<note's folder>/<published name>-annex.pdf  - Added after the crop, pages unchanged
```

- Only the crop build adds the annex. `make AN0023` writes the 1.0 note alone, 10 pages against the 17
  that publish. Do not send that file to anyone.
- Only the older AN0023, in `sources/AN0023_1.0_Elliptical_Functions`, has one. It is a Word export and
  is never rebuilt here.
- A note whose `.ltx` has `\label{annex1}` contains its annex as a section, and an annex PDF beside it
  is left out. The current AN0023 is written that way.

## Redlines
A redline is a note with its changes against an older version marked on the page. `OLD` names the older
version. A word after the note number picks the kind:

- `redline` shows the note as it is now, with new text in red and removed text left out.
- `diff` shows both: removed text on a red background and new text on a green one.

```
OLD=<version>                                    - The older version: a branch, a commit or a tag
make AN0007 redline OLD=<version>                - The note in your files now, new text in red
make AN0025 diff OLD=<version>                   - The note in your files now, against the older version
make AN0025 diff OLD=<version> MERGE=<branch>    - The note as it becomes when <branch> is merged, against the older version
make AN0025 diff OLD=<version> NEW=<version>     - The note at version NEW, against the older version
make AN0025 diff OLD=<version> NOTES=1           - Also a comment in the PDF on each changed paragraph, with the changed LaTeX lines
make all diff OLD=<version>                      - A redline of every note
make diff LTX=<path> OLD=<version>               - A redline of one file, named by its path from the top of the repository
```

Without `OLD=` the older version is `upstream/master`, or `origin/master` where your copy of the
repository has no `upstream`. The run prints which one it used.

```
make AN0007 redline                                    AN0007 in your files, new text since master in red
make AN0007 redline OLD=HEAD                           AN0007 in your files, new text since your last commit in red
make AN0007 redline PAPER=a4 VARIANT=115               the same at 115%, on A4
make AN0025 diff OLD=origin/master                     AN0025 in your files, against master
make AN0025 diff OLD=origin/master MERGE=my-branch     AN0025 once my-branch is merged, against master
make AN0025 diff OLD=58818cae0^ NEW=58818cae0          the change commit 58818cae0 made; ^ is the commit before it
make AN0025 diff OLD=origin/master NOTES=1             AN0025 against master, with a comment on each change
```

- A note number with several notes, such as AN0032, gives one redline for each.
- A redline is written in `docs/appnotes`, built as the note is. `redline` writes
  `<published name>_Redline_Crop.pdf` and `diff` writes `<published name>_Diff_Crop.pdf`. Git ignores both.
- Each is copied to a name ending in `_vs_OLD_` and the first eight digits of the commit it was compared
  against, the default `OLD` included, eg. `<published name>_Redline_Crop_vs_OLD_79e7a528.pdf`. When run by
  CI, no copies are made.
- `redline` marks new text in tables too. `diff` leaves tables unmarked.
- `redline` takes `OLD` only. `MERGE`, `NEW` and `NOTES` belong to `diff`.
- Both take the note's options, `VARIANT`, `PAPER` and `MARGIN`, and add the same to the file name, as
  `<published name>_RedlineA4115.pdf`. Without `VARIANT` the file is cropped. `VARIANT=` left empty gives
  the uncropped one.
- `make diff LTX=<path>` typed in `docs/manual` writes the same file as `diff` here.
- GitLab builds a redline of each note a branch changes, in its `docs-appnotes` job.
- A redline needs `zsh` and `latexdiff`.
- A redline of the Guide goes in `docs/appnotes`.

Two lines that work as typed. Commit 58818cae0 changed one word of AN0025, "six" to "five" on page 8, and
`58818cae0^` is the commit before it:

```
make AN0025 redline OLD=58818cae0^      shows differences in red, not highlighting deletions
make AN0025 diff OLD=58818cae0^         shows deletions and additions
```

### The changed pages only
`make AN0017 redline changed` cuts the redline `redline` built to the front page plus the pages
latexdiff marked, and drops the others. Name `changed` after the note number and `redline`.

```
make AN0017 redline changed               AN0017 redline, cut to its changed pages
make AN0017 redline changed OLD=<version>  the same against another version
make all redline changed                  every note, each cut to its changed pages
```

- It writes `<published name>_Redline_ChangedPages.pdf` beside the full redline, and needs poppler
  (`pdfseparate`, `pdfunite`) and Ghostscript.
- The pages come from the build: `latexdiff-build.py` records the page of every mark it sets and writes
  the list beside the PDF, `<published name>_Redline_Crop.pages`. A change the redline shows no mark
  for, such as a new figure width, keeps no page.
- A redline built before that list existed is scanned instead: a page is kept by the count of bright-red
  markup pixels on it, and `CHANGEDMIN` is the floor. A note with its own bright red needs a higher one.
- The tool is `../tools/redline-select-changed-pages.py`, shared with `docs/manual`.

## The Build Itself
```
sources/build-note-100.sh   - Three LuaLaTeX runs; every build uses it
../tools/pdfcrop-uniform.py - The crop
```

## Notes
- Every PDF comes from these commands. A PDF from running `lualatex` by hand is not one.
- A note number with two folders, such as AN0023, builds both.
- A note's folder is cleaned after each build, so no `.aux`, `.log` or `.toc` file is left in it.
- After a change to a cross reference or to the table of contents, run the command twice. A new label can
  need a second run to come out right.

## Writing a Note
What a note shares with the owner's manual is in [`../authoring.md`](../authoring.md): a source for every
claim, the naming macros of `c47names.sty`, British spelling, and `\enquote{…}` for quoted text.
