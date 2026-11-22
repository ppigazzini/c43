# Thin wrapper around latexmk so contributors only need `make`.
# All LaTeX source lives under tex/; the built PDF is dropped beside this
# Makefile. Build settings live in tex/.latexmkrc.
#
# Two things come from outside this directory, and both are in this
# repository:
#
#   docs/styles/   the style layer, shared with docs/appnotes/. Reached
#                  through TEXINPUTS below, because latexmk chdirs into
#                  tex/ before lualatex runs.
#   res/fonts/     the calculator's own faces. c47glyphs.sty opens them
#                  by file, so C47_FONT_DIR below names the directory.
#                  Before the move this needed the fonts installed on
#                  the machine, and CI cloned c43 to get them.
#
# Nothing else is needed: TeX Live builds this document. RefDB47 only
# verifies it, and the tables it verifies against are committed at
# docs/refdb47/data/.

# The list separator follows the TeX build, not the shell or the OS: a
# Windows lualatex reads `;`, and a `:` there makes the whole value one
# entry, so the standard search path is never appended. Ask the
# installation which one it prints. With no kpsewhich the answer is the
# Unix one, which is what this line did before.
TEXSEP := $(if $(findstring ;,$(shell kpsewhich --show-path=tex)),;,:)
export TEXINPUTS := ../../styles$(TEXSEP)$(TEXINPUTS)
# c47glyphs.sty loads the three faces by file, so this is a directory
# it opens rather than a hint to a font database. Trailing slash: the
# style file concatenates it with the file name.
export C47_FONT_DIR := $(abspath ../../res/fonts)/

DOC     := C47_R47_calc
TEXDIR  := tex
LATEXMK := latexmk

# -r tex/.latexmkrc  load the project rc *before* -cd takes effect, so the
#                    lualatex-mode + clean-ext settings are honoured (a plain
#                    ./.latexmkrc lookup happens before chdir and would miss
#                    a file inside tex/).
# -cd                chdir to the source's directory so relative \input{}
#                    paths and chapter files resolve.
# -outdir=..         final PDF lands in the parent of tex/, i.e.
#                    repo root.
# -auxdir=.          aux/log/fls files stay inside tex/, not littering root.
LMKFLAGS := -r $(TEXDIR)/.latexmkrc -cd -outdir=.. -auxdir=.

# RefDB47 reference-data integration.
#
# The five tables are committed at docs/refdb47/data/, so `make pdf` and
# the checkers need no RefDB47 checkout and no database. Only a refresh
# does, and only `make refdb47-data` performs one.
#
# Committed, the data is a snapshot by construction, and
# docs/refdb47/README.md names the firmware revision it describes. A
# refresh is a deliberate commit with a reviewable diff.
#
# For a refresh only (override either via env var):
#   $(REFDB47_DIR) — RefDB47 checkout with pixi configured.
#   $(T47_BINARY)  — headless C47/R47 build providing --dumpMenusAll
#                    (c43 worktree's t47 branch). If absent, the
#                    menu-images step is skipped and the BMP-related
#                    files just won't be written.

REFDB47_DIR ?= ../../../raprism--refdb47
# The tables are committed at docs/refdb47/data/, so a fresh clone needs
# no RefDB47 checkout. RefDB47 is needed only to refresh
# them; docs/refdb47/README.md gives that command.
REFDB47_OUT   := ../refdb47/data
REFDB47_TOOLS := ../refdb47/tools
# `tools/refdb47` is a thin wrapper that handles cd $(REFDB47_DIR) +
# PYTHONPATH=src + `pixi run python -m refdb47.cli`. Edit it (or
# export REFDB47_DIR=<other-path>) to point at a non-sibling
# checkout. The wrapper itself is the override point — Makefile
# rules stay short.
REFDB47_RUN  = REFDB47_DIR=$(REFDB47_DIR) tools/refdb47

# t47 default resolution: PATH first (shell `command -v`), trying `t47`
# and then `t47.sh`, before falling back to the t47 a build leaves at
# the repository root. The wrapper is named `t47.sh` (2026-08-26,
# consolidating an earlier t47-dev.sh), matching c47.sh / r47.sh, which
# also run -dev binaries without saying so — and the fallback is
# a build artefact that the c43 update script's closing `make clean`
# removes, so on a machine that builds that way PATH is the only route
# that survives. Override by exporting T47_BINARY or passing it on the
# make command line. rejig is resolved by
# tools/refdb47-check-programs.py via `command -v rejig` and doesn't
# need a Makefile variable.
T47_BINARY ?= $(or $(shell command -v t47),$(shell command -v t47.sh),../../t47)


SAMPLE  := sampleC47font

# Two variables choose how `make pdf' and `make sampleC47font' build, and they combine:
#
#   VARIANT=       the PDF as LaTeX wrote it (default)
#   VARIANT=115    also write <name>115.pdf, magnified to 115% about the centre of each page
#   VARIANT=crop   also write <name>_Crop.pdf, cut back to the ink plus MARGIN for the screen
#   FONT=heros     set the body in TeX Gyre Heros and write <name>Heros.pdf
#
# `make pdf VARIANT=crop FONT=heros' writes C47_R47_calcHeros_Crop.pdf. Every combination writes its
# own file, so one build never overwrites another. A misspelt value stops the run here, before any
# build starts.
VARIANT ?=
FONT    ?=

# `stdcrop' named anywhere on the command line is that combination under one word:
#
#   make pdf stdcrop       the manual, the build that publishes
#
# It is read off the goals rather than taken as a variable, so it is typed as a word and not as
# NAME=value. docs/appnotes/Makefile has the same word. MARGIN= still overrides the margin.
ifneq ($(filter stdcrop,$(MAKECMDGOALS)),)
override VARIANT := crop
override FONT    := heros
endif

ifneq ($(filter-out 115 crop,$(VARIANT))$(word 2,$(VARIANT)),)
$(error VARIANT must be empty, 115 or crop, not '$(VARIANT)')
endif

# The sheet. The manual is A4 and KOMA's typearea computes its block from that, which is the layout it
# has always had. PAPER=letter pins that same block on letter paper, so the lines break in the same
# places and pagination cannot move. tex/C47_R47_calc.tex states the two figures and the branch.
# docs/appnotes/Makefile takes the same variable, the other way round: a note publishes on letter.
PAPER ?= a4
ifneq ($(filter-out a4 letter,$(PAPER))$(word 2,$(PAPER)),)
$(error PAPER must be a4 or letter, not '$(PAPER)')
endif
PAPERSUFFIX := $(if $(filter letter,$(PAPER)),Letter)
ifneq ($(filter-out heros,$(FONT))$(word 2,$(FONT)),)
$(error FONT must be empty or heros, not '$(FONT)')
endif

# The published size. The finished PDF is magnified about the centre of each page and the page
# size stays as it is, so the margins run off the sheet rather than the type getting smaller,
# and pagination cannot move. This is the post-process docs/appnotes/sources/build-note-115.sh
# applies to an application note, with one difference: the centre is read from the page itself,
# because the manual is A4 and the sample takes the article class default.
SCALE ?= 1.15
GS    ?= gs

define magnify
	$(GS) -q -dNOPAUSE -dBATCH -dSAFER -sDEVICE=pdfwrite \
	  -dAutoRotatePages=/None -dCompatibilityLevel=1.7 -dPDFSETTINGS=/prepress \
	  -dSubsetFonts=true -dEmbedAllFonts=true \
	  -sOutputFile=$(1)115.pdf \
	  -c "<< /BeginPage { currentpagedevice /PageSize get aload pop 2 div exch 2 div exch 2 copy translate $(SCALE) $(SCALE) scale neg exch neg exch translate } >> setpagedevice" \
	  -f $(1).pdf
	@echo "$(1)115.pdf is the $(SCALE) build of $(1).pdf"
endef

# The screen size. The page is cut back to the ink plus a margin, so a reader fitting the page
# to the window gets larger text out of the same type. ../tools/pdfcrop-uniform.py measures the ink
# with Ghostscript; it lives one level up because docs/appnotes/ runs the same file, the way both
# reach docs/styles/. MARGIN is in mm: one number for all round, or two for the sides and then top
# and bottom. It is the same variable as in docs/appnotes/Makefile.
MARGIN    ?= 5
comma     := ,
MARGIN_MM := $(subst $(comma), ,$(MARGIN))
ifneq ($(word 3,$(MARGIN_MM)),)
$(error MARGIN takes one or two numbers in mm, the sides and then top and bottom, not '$(MARGIN)')
endif

define cropuniform
	@python3 ../tools/pdfcrop-uniform.py $(1).pdf $(1)_Crop.pdf $(MARGIN_MM)
endef

# The font. c47design's `heros' option is that face on the book pairing's maths and monospace,
# and it is set on the command line rather than edited into the source. The build takes its own
# job name, so it keeps its own aux files and writes <name>Heros.pdf beside the Latin Modern one.
HEROSOPT   := \PassOptionsToPackage{heros}{c47design}
FONTSUFFIX := $(if $(FONT),Heros)

# The glyph appendix. GLYPHS=1 adds the table of every calculator glyph as the manual's fonts set it,
# tex/00-allglyphs.tex, read at the end of the appendices when \cglyphtable is defined. The plain
# build and CI never read it. The job name takes _withGlyphs, so the PDF is <name>_withGlyphs.pdf
# and, cropped, <name>_withGlyphs_Crop.pdf; a later optional part continues in camel case after _with.
GLYPHSUFFIX := $(if $(GLYPHS),_withGlyphs)

# The settings reach the source the same way, as one pretex. A build that sets any of them takes its own
# job name, so it keeps its own aux files and writes its own PDF beside the plain one.
PRETEX  := $(if $(FONT),$(HEROSOPT))$(if $(PAPERSUFFIX),\def\cpaper{letter})$(if $(GLYPHS),\def\cglyphtable{})
SUFFIX  := $(FONTSUFFIX)$(PAPERSUFFIX)$(GLYPHSUFFIX)

# The document a target names: pdf is the manual, sampleC47font a one-page sample of the
# calculator's character set in the manual's own fonts, for a writer checking which glyphs can be
# typed into a chapter. Every glyph of the font is in AN0032.
docname = $(if $(filter pdf,$@),$(DOC),$(SAMPLE))

.PHONY: pdf watch clean distclean help refdb47-data refdb47-data-clean sampleC47font stdcrop

pdf sampleC47font:
	$(LATEXMK) $(LMKFLAGS) $(if $(SUFFIX),-jobname=$(docname)$(SUFFIX) -pretex='$(PRETEX)') $(TEXDIR)/$(docname).tex
ifeq ($(VARIANT),115)
	$(call magnify,$(docname)$(SUFFIX))
else ifeq ($(VARIANT),crop)
	$(call cropuniform,$(docname)$(SUFFIX))
endif

# Named beside a document it only sets the options, which the block above has already applied, so the
# recipe has nothing left to do. Named on its own it means the manual.
stdcrop: $(if $(filter-out stdcrop,$(MAKECMDGOALS)),,pdf)
	@:

watch:
	$(LATEXMK) $(LMKFLAGS) -pvc $(TEXDIR)/$(DOC).tex

clean:
	$(LATEXMK) $(LMKFLAGS) -c $(TEXDIR)/$(DOC).tex

distclean:
	$(LATEXMK) $(LMKFLAGS) -C $(TEXDIR)/$(DOC).tex

refdb47-data:
	@command -v pixi >/dev/null 2>&1 || { echo "ERROR: pixi not on PATH — see RefDB47 README.md"; exit 1; }
	@test -d $(REFDB47_DIR) || { echo "ERROR: RefDB47 not found at $(REFDB47_DIR)"; exit 1; }
	rm -f $(REFDB47_DIR)/db/refdb47.sqlite
	$(REFDB47_RUN) init
	$(REFDB47_RUN) ingest firmware
	-$(REFDB47_RUN) ingest appnotes
	-$(REFDB47_RUN) ingest curated ALL
	@if [ -x "$(T47_BINARY)" ]; then \
	  $(REFDB47_RUN) ingest menu-images --binary $(abspath $(T47_BINARY)); \
	else \
	  echo "(skipping menu-images: t47 not at $(T47_BINARY))"; \
	fi
	@# The full export, doc_curated included. That column is RJvM's
	@# documentation prose, shared with permission under GFDL-1.3-or-later
	@# while the firmware derived columns stay GPL-3.0-only; each file
	@# states both in the # block above its header row.
	$(REFDB47_RUN) export tsv
	@for f in items menus softmenus keyboard flags errors fonts variables; do \
	  cp $(REFDB47_DIR)/output/tsv/$$f.utf8.tsv $(REFDB47_OUT)/; \
	done
	@echo
	@echo "Refreshed the eight tables in docs/refdb47/data/."
	@echo "Review the diff and say in the commit message which firmware"
	@echo "revision the new files describe."

refdb47-data-clean:
	@echo "Nothing to clean: the tables are tracked at docs/refdb47/data/."
	@echo "To go back to a previous set, use git checkout on that directory."

# Stage a single menu PNG from the gitignored refdb47 export into
# the tracked tex/figures/menus/ tree. Use this when a chapter adds
# a new \menuimage{NAME} call so CI / contributors without RefDB47
# get the actual image rather than the placeholder fallback.
#
#   make refdb47-stage-menu IMG=ADV          # stage ADV.1.png
#   make refdb47-stage-menu IMG=ADV PAGE=2   # stage ADV.2.png
PAGE ?= 1
.PHONY: refdb47-stage-menu

refdb47-stage-menu:
	@test -n "$(IMG)" || { echo "ERROR: pass IMG=<menu-name>"; exit 1; }
	@test -f $(REFDB47_DIR)/output/tsv/menu_images/$(IMG).$(PAGE).png \
	  || { echo "ERROR: $(REFDB47_DIR)/output/tsv/menu_images/$(IMG).$(PAGE).png not found — run 'make refdb47-data' first"; exit 1; }
	mkdir -p tex/figures/menus
	cp $(REFDB47_DIR)/output/tsv/menu_images/$(IMG).$(PAGE).png tex/figures/menus/
	@echo "Staged tex/figures/menus/$(IMG).$(PAGE).png — git add and commit"

# One index entry for an item the manual names by its catalog name and by
# its softkey label: tex/index-pairs.tex, read by the index hooks of
# C47_R47_calc.tex. Rerun after a chapter starts using a new pair, and
# commit the file; the build itself needs no refdb47.
.PHONY: refdb47-index-pairs
refdb47-index-pairs:
	@python3 $(REFDB47_TOOLS)/refdb47-index-pairs.py \
	  --items $(REFDB47_OUT)/items.utf8.tsv \
	  --fonts $(REFDB47_OUT)/fonts.utf8.tsv \
	  --tex $(wildcard $(TEXDIR)/*.tex) \
	  --out $(TEXDIR)/index-pairs.tex

# Cross-check \cmd{NAME} usages in a chapter against refdb47's
# items.utf8.tsv. Surfaces typos, renames, and notation drift.
# Default scope is every chapter, tex/*.tex. CHAPTER=path limits it
# to one file.
#
# The same pass also checks \menu{NAME} / \menuat{NAME}{SLOT} against
# the names menus are *displayed* under. softmenus.utf8.tsv carries
# both of them: a menu shows its soft-key name on a soft key and its
# catalog name in CATALOG, OPENM and the program editor, and ten menus
# differ between the two (MyM / MyMenu). It also ties each menu to its
# softmenus.c array identifier, so a wrong name can be diagnosed as
# "that is the array identifier; it displays as X" -- 35 of the 140
# arrays display under a different name (PARTS shows as REAL, IO as
# I/O, CONST as CNST).
CHAPTER ?= $(wildcard tex/*.tex)

.PHONY: refdb47-check-commands

refdb47-check-commands:
	@python3 $(REFDB47_TOOLS)/refdb47-check-commands.py \
	  --items $(REFDB47_OUT)/items.utf8.tsv \
	  --softmenus $(REFDB47_OUT)/softmenus.utf8.tsv \
	  --tex $(CHAPTER) \
	  --flags $(REFDB47_OUT)/flags.utf8.tsv \
	  --ignore $(REFDB47_TOOLS)/cmd-ignore.txt \
	  --menu-ignore $(REFDB47_TOOLS)/menu-ignore.txt \
	  --vr-ignore $(REFDB47_TOOLS)/vr-ignore.txt \
	  --variables $(REFDB47_OUT)/variables.utf8.tsv \
	  --flag-ignore $(REFDB47_TOOLS)/flag-ignore.txt

# Cross-check \key/\fkey/\gkey legends against refdb47's keyboard data.
# `--strict` is on: a legend matching no keyboard layer on any family is
# a finding, not a shrug. It became affordable once the nine standing
# unknowns were resolved (2026-08-20); before that the target would have
# failed permanently. If a new one appears, either the legend is wrong or
# it belongs in tools/key-ignore.txt with its reason -- not silenced.
# Complements refdb47-check-commands, which validates command *names*
# but not key *legends* -- the gap that let a C47-only trig key and a
# mis-decoded `xⅢ` reach the PDF. Defaults to the R47 family, because
# the manual is written from the R47's perspective (01-introduction §1).
.PHONY: refdb47-check-keys

refdb47-check-keys:
	@python3 $(REFDB47_TOOLS)/refdb47-check-keys.py \
	  --keyboard $(REFDB47_OUT)/keyboard.utf8.tsv \
	  --ignore $(REFDB47_TOOLS)/key-ignore.txt \
	  --tex $(wildcard tex/*.tex) --strict

# Cross-check \msg{TEXT} against refdb47's error/status/info table. \msg
# renders exactly as \screen does but asserts the text is the calculator's
# own wording, not an arbitrary display value; this target checks that
# assertion. \screen itself has no such target, since most of what it
# wraps has nothing to check against.
.PHONY: refdb47-check-errors

refdb47-check-errors:
	@python3 $(REFDB47_TOOLS)/refdb47-check-errors.py \
	  --errors $(REFDB47_OUT)/errors.utf8.tsv \
	  --ignore $(REFDB47_TOOLS)/errmsg-ignore.txt \
	  --tex $(wildcard tex/*.tex)

# Refuse a substitute for a glyph that only the calculator font paints.
# c47glyphs.sty puts fallback chains behind its faces, and a codepoint
# the face lacks is drawn by the first font of the chain that has it.
# For the 178 codepoints rejig records as painted differently from what
# Unicode names the slot, that has to be a calculator font whenever a
# chapter uses one. Needs otfinfo and luaotfload-tool from TeX Live.
# U+2138 is the one that taught us: the C47 draws a T there and every
# other font draws the dalet. The rule was written down twice and broken
# twice in a day, which is why it is a target and not a paragraph.
.PHONY: refdb47-check-glyphs

refdb47-check-glyphs:
	@python3 $(REFDB47_TOOLS)/refdb47-check-glyphs.py \
	  --fonts $(REFDB47_OUT)/fonts.utf8.tsv \
	  --sty ../styles/c47glyphs.sty \
	  --ignore $(REFDB47_TOOLS)/glyph-ignore.txt \
	  --tex $(wildcard tex/*.tex)

# Check the index the last build handed to makeindex. Two failures hide
# there and neither one names itself in the LaTeX log: an entry makeindex
# drops, reported only in tex/commands.ilg, and an entry it cuts in half
# at an @ nobody typed, which leaves an unbalanced $ in tex/commands.ind
# and stops the next run with "Missing $ inserted" 3600 lines into the
# log. Every amsmath operator expands to an internal name ending in @,
# which is how \cmd{$\int$AREA} takes the index down.
#
# Needs a build first: it reads what the last `make pdf` wrote.
.PHONY: check-index

check-index:
	@python3 tools/check-index.py \
	  --idx $(TEXDIR)/commands.idx

# The manual with every change between two revisions marked on the page.
# A merge request reads as a list of source diffs; this is the other half,
# the document itself with what goes shaded red and what comes shaded green.
#
#   make diff                      master against the working tree
#   make diff MERGE=<branch>       what merging that branch changes
#   make diff OLD=<rev> NEW=<rev>  any two revisions
#   make diff NOTES=1              and a note per changed paragraph, with its source diff
#   make diff LTX=<path to a .ltx> an application note instead of the manual
#
# It writes C47_R47_calc_Diff_Crop.pdf. The crop is the default: a review
# reads on a screen, and the margins of a printed page are in the way.
#
# LTX names any document in the repository and is how a note is built:
# the note is written the way it publishes, under its published name with
# _Diff_Crop on it, in docs/appnotes.
#
# Every revision is quoted in the recipe: a branch name here carries
# parentheses, as docs(manual)--... does, and the shell would take them.
#
# MERGE is the merge-request view: it test merges onto OLD and compares
# OLD with the result, so the page shows what the document becomes.
.PHONY: diff

OLD ?= upstream/master

# Both review builds, diff and redline, take the options of the build they review: FONT, PAPER, VARIANT, MARGIN and SCALE, and the same suffixes in
# the file name. VARIANT left out is crop, the size a review reads at, and VARIANT= given empty is the plain build. PAPER goes on only when it is given,
# so a note keeps its own default, letter. OLD left at its default is upstream/master where the checkout has an upstream remote, and origin/master
# where the main repository is origin.
REVIEW_VARIANT = $(if $(filter file undefined,$(origin VARIANT)),crop,$(VARIANT))
REVIEW_TAIL    = $(SUFFIX)$(if $(filter crop,$(REVIEW_VARIANT)),_Crop,$(if $(filter 115,$(REVIEW_VARIANT)),115))
REVIEW_OLD     = $(if $(filter file,$(origin OLD)),$(shell git rev-parse --verify -q upstream/master > /dev/null && echo upstream/master || echo origin/master),$(OLD))

diff:
	@echo "diff: against $(REVIEW_OLD)"
	@../tools/manual-diff.sh --old '$(REVIEW_OLD)' \
	  $(if $(MERGE),--merge '$(MERGE)') $(if $(NEW),--new '$(NEW)') \
	  $(if $(LTX),--doc '$(LTX)') \
	  $(if $(NOTES),--notes) $(if $(KEEP),--keep) --variant '$(REVIEW_VARIANT)' --font '$(FONT)' \
	  $(if $(filter-out file,$(origin PAPER)),--paper '$(PAPER)')

# The additions-only redline: the manual as it is now, every insertion since OLD in red, every deletion dropped. It writes
# C47_R47_calc_Redline_Crop.pdf, with Heros, Letter or 115 in the name as `make pdf' puts them.
#   make redline                   the working tree against the default OLD
#   make redline OLD=<version>     against a branch, a commit or a tag
#   make redline LTX=<path>        an application note instead of the manual
#
# The same tool as `make diff', in its other mode: one pipeline parts the `$$' and the `\char"' forms, reads the safe list from the sources, runs
# latexdiff, fixes what it leaves behind, builds and crops. What differs between the two is the markup, and that is a preamble.
.PHONY: redline

redline:
	@echo "redline: against $(REVIEW_OLD)"
	@../tools/manual-redline.sh --old '$(REVIEW_OLD)' \
	  $(if $(MERGE),--merge '$(MERGE)') $(if $(NEW),--new '$(NEW)') \
	  $(if $(LTX),--doc '$(LTX)') \
	  $(if $(NOTES),--notes) $(if $(KEEP),--keep) --variant '$(REVIEW_VARIANT)' --font '$(FONT)' \
	  $(if $(filter-out file,$(origin PAPER)),--paper '$(PAPER)') \
	  $(if $(filter-out file,$(origin MARGIN)),--margin '$(MARGIN)') \
	  $(if $(filter-out file,$(origin SCALE)),--scale '$(SCALE)')

# The redline cut to its changed pages: the front page plus every page latexdiff marked, the rest
# dropped. Named beside redline on the same command line, `make stdcrop redline changed', it reads the
# redline just built and writes C47_R47_calc_Redline<suffix>_ChangedPages.pdf. A page is kept by
# the count of bright-red markup pixels on it, the dark-red C47-difference and Caution boxes excluded by
# colour, so eye-check the result: lower CHANGEDMIN to keep a thin change, raise it to drop stray red. The
# same tool serves docs/appnotes.
CHANGEDMIN ?= 5
.PHONY: changed

changed:
	@test -f $(DOC)_Redline$(REVIEW_TAIL).pdf || { echo "changed: no redline PDF; name it on the same line, as make stdcrop redline changed"; exit 1; }
	@python3 ../tools/redline-select-changed-pages.py $(DOC)_Redline$(REVIEW_TAIL).pdf $(DOC)_Redline$(SUFFIX)_ChangedPages.pdf --pages $(DOC)_Redline$(REVIEW_TAIL).pages --min $(CHANGEDMIN)

# Cross-check tex/firmware.tex (the hand-set \fwVersion / \fwCommit /
# \fwDate stamped on page 2) against what RefDB47 actually ingested.
# Hand-set because a generated stamp needs a RefDB47 checkout, which a
# CI build does not have, so it would be blank exactly where it matters
# -- the cost being that a stale one builds cleanly and misidentifies
# the release. Local-only like the other checkers; `make pdf` never needs
# RefDB47, and this target is not wired into it.
.PHONY: refdb47-check-stamp

refdb47-check-stamp:
	@python3 tools/refdb47-check-stamp.py \
	  --stamp tex/firmware.tex \
	  --refdb47-dir $(REFDB47_DIR)

# Regenerate tex/programs/<NAME>/program.tex from its own byte code so
# every listing carries rejig's canonical op spelling. `check-listings`
# reports stale listings without writing — the CI-shaped form.
.PHONY: refdb47-regen-programs refdb47-check-listings

refdb47-regen-programs:
	@python3 tools/refdb47-regen-programs.py --programs-dir tex/programs

refdb47-check-listings:
	@python3 tools/refdb47-regen-programs.py --programs-dir tex/programs --check

# Verify programs in tex/programs/<NAME>/ by running each on t47.
# Each program directory has program.tex + meta.toml; the driver
# translates via rejig and runs cases in headless mode.
# A trace (tex/programs/NAME/trace.tex) is rendered beside its program
# and its first column IS the program -- extracted from the PDF it is a
# valid listing, which is what the `;` leading the stack column buys.
# So a reader may well type the trace rather than the listing, and
# nothing else stops the two drifting. This compares them op for op.
.PHONY: refdb47-check-trace

refdb47-check-trace:
	@python3 tools/refdb47-check-trace.py $(TEXDIR)/programs

.PHONY: refdb47-check-programs

refdb47-check-programs:
	@python3 tools/refdb47-check-programs.py \
	  --programs-dir tex/programs \
	  --t47 $(T47_BINARY)

# The back-matter application-note table (tex/appnotes-list.tex) is
# generated from c43's own filenames, which carry every field it needs:
# number, revision date, platforms, author initials and title. Only the
# newest edition of each note is listed -- a note can be revised in
# place under a new date (AN0023 ships as both 2026-04-17 and
# 2026-08-01), and the reader wants the current one.
#
# Generated rather than hand-written because the manual has already paid
# for hand-writing it twice: c43 renamed every appnote once and all four
# links 404'd, and an AN0025 citation carried one date in the URL and a
# different one in the link text. Chapters now cite through \refan{NNNN}
# and name nothing else.
#
# The output IS committed: CI builds from a texlive image with no c43
# checkout in it. Run `make appnote-list` after c43 adds or revises a
# note; `make check-appnote-list` says whether the committed file still
# matches, and is the thing to run before publishing.
# The notes are in this repository, so the table is built from
# ../appnotes and needs no checkout of anything else. APPNOTE_REF is
# what the generated links point at; pass a commit SHA for permalinks
# to one state of the tree.
APPNOTE_DIR  := ../appnotes
APPNOTE_REF  ?= master
APPNOTE_LIST := $(TEXDIR)/appnotes-list.tex

.PHONY: appnote-list check-appnote-list

appnote-list:
	@python3 tools/gen-appnote-list.py \
	  --appnotes $(APPNOTE_DIR) --ref $(APPNOTE_REF) --out $(APPNOTE_LIST)

check-appnote-list:
	@if [ ! -d $(APPNOTE_DIR) ]; then \
	  echo "skip: no appnote directory at $(APPNOTE_DIR) (set REFDB47_DIR=<path>)"; \
	  exit 0; \
	fi; \
	python3 tools/gen-appnote-list.py \
	  --appnotes $(APPNOTE_DIR) --ref $(APPNOTE_REF) --out $(APPNOTE_LIST) --check

# Emit ready-to-\input LaTeX snippets from RefDB47 TSV data.
# Four sub-commands; each is exposed as its own Make target so the
# refdb47-emit-* tab-completion enumerates the choices. Pass the
# usual --refresh / --source firmware / --output flags via
# EMITFLAGS, e.g.
#
#   make refdb47-emit-key-reach VERB=.d EMITFLAGS=--refresh
#   make refdb47-emit-menu-pages MENU_A=TRG_C47 MENU_B=TRG \
#                                EMITFLAGS=--output=tex/snip.tex
#
# Default output is stdout; pipe or capture as you like.
EMITFLAGS ?=

.PHONY: refdb47-emit-key-reach refdb47-emit-menu-pages \
        refdb47-emit-layout refdb47-emit-verb-card

refdb47-emit-key-reach:
	@test -n "$(VERB)" || { echo "ERROR: pass VERB=<catalog-name-or-enum>"; exit 1; }
	@python3 tools/refdb47-emit-tex.py $(EMITFLAGS) key-reach "$(VERB)" \
	  $(if $(LAYOUTS),--layouts $(LAYOUTS))

refdb47-emit-menu-pages:
	@test -n "$(MENU_A)" || { echo "ERROR: pass MENU_A=<menu-name>"; exit 1; }
	@test -n "$(MENU_B)" || { echo "ERROR: pass MENU_B=<menu-name>"; exit 1; }
	@python3 tools/refdb47-emit-tex.py $(EMITFLAGS) menu-pages "$(MENU_A)" "$(MENU_B)"

refdb47-emit-layout:
	@test -n "$(LAYOUT)" || { echo "ERROR: pass LAYOUT=<layout-name>"; exit 1; }
	@python3 tools/refdb47-emit-tex.py $(EMITFLAGS) layout "$(LAYOUT)" \
	  $(if $(STYLE),--style $(STYLE))

refdb47-emit-verb-card:
	@test -n "$(VERB)" || { echo "ERROR: pass VERB=<catalog-name-or-enum>"; exit 1; }
	@python3 tools/refdb47-emit-tex.py $(EMITFLAGS) verb-card "$(VERB)"

# Export each program's intermediate rejig-canonical UTF-8 source
# (<NAME>.p47u — rejig's own filename convention for that form)
# and compiled p47 byte-code (<NAME>.p47) into
# $(REFDB47_EXPORT_DIR). The .p47 can be copied into the simulator's
# PROGRAMS folder and loaded via READP for interactive testing —
# useful for bisecting headless-vs-interactive divergences. The
# checker still runs all cases as a side effect; the export is
# purely additional.
REFDB47_EXPORT_DIR ?= output/programs

.PHONY: refdb47-export-programs

refdb47-export-programs:
	@python3 tools/refdb47-check-programs.py \
	  --programs-dir tex/programs \
	  --t47 $(T47_BINARY) \
	  --export-dir $(REFDB47_EXPORT_DIR) || true
	@echo
	@echo "Exported rejig/p47 pairs to $(REFDB47_EXPORT_DIR)/"
	@ls -1 $(REFDB47_EXPORT_DIR) 2>/dev/null | sed 's/^/  /'

help:
	@echo 'Targets:'
	@echo '  pdf                  build $(DOC).pdf in repo root (default)'
	@echo '  sampleC47font        build $(SAMPLE).pdf, the calculator glyph sample'
	@echo '  <target> stdcrop     the build that publishes: crop, TeX Gyre Heros, MARGIN (now $(MARGIN))'
	@echo '    VARIANT=115        also write <name>115.pdf, magnified to $(SCALE)'
	@echo '    VARIANT=crop       also write <name>_Crop.pdf, cut to the ink plus MARGIN mm (now $(MARGIN))'
	@echo '    FONT=heros         set the body in TeX Gyre Heros, as <name>Heros.pdf'
	@echo '                       (e.g. make pdf VARIANT=crop FONT=heros)'
	@echo '    GLYPHS=1           add the glyph table appendix, as <name>_withGlyphs.pdf'
	@echo '  watch               rebuild on every source change (latexmk -pvc)'
	@echo '  clean                remove aux files in $(TEXDIR)/, keep PDF'
	@echo '  distclean            remove aux files AND the PDF'
	@echo '  refdb47-data            refresh the five tables in docs/refdb47/data/ (needs RefDB47)'
	@echo '  refdb47-data-clean      says what to do instead: the tables are tracked'
	@echo '  refdb47-stage-menu      copy a menu PNG from RefDB47 into tex/figures/menus/'
	@echo '                          (e.g. make refdb47-stage-menu IMG=ADV)'
	@echo '  appnote-list            regenerate tex/appnotes-list.tex from c43 filenames'
	@echo '  check-appnote-list      report whether that generated table is stale'
	@echo '  refdb47-check-commands  validate \cmd{} args in CHAPTER (default: all chapters)'
	@echo '  refdb47-check-keys      validate \key/\fkey/\gkey legends against R47 keyboard data'
	@echo '  refdb47-check-errors    validate \msg{} args against the error message table'
	@echo '  refdb47-check-glyphs    refuse a substitute for a glyph only the C47 font paints'
	@echo '  check-index             report index entries makeindex drops or cuts (build first)'
	@echo '  diff                  the manual with a revision'\''s changes marked on the page'
	@echo '                          (make diff MERGE=<branch> for the merge-request view)'
	@echo '  redline changed       the redline cut to its changed pages (make stdcrop redline changed)'
	@echo '  refdb47-check-stamp     verify tex/firmware.tex still names the ingested firmware'
	@echo '  refdb47-regen-programs  rewrite tex/programs/*/program.tex via rejig -t latex'
	@echo '  refdb47-check-listings  report stale program.tex listings (no writes)'
	@echo '  refdb47-check-programs  run RPN programs in tex/programs/ via t47 + rejig'
	@echo '                          (needs C47_DIR, default ../rpncalculators--c43)'
	@echo '  refdb47-export-programs  also dump <NAME>.p47u + <NAME>.p47 into REFDB47_EXPORT_DIR'
	@echo '                          (default: output/programs/) for manual READP in the simulator'
	@echo '  refdb47-emit-key-reach   LaTeX snippet: per-layout binding for VERB'
	@echo '                          (e.g. make refdb47-emit-key-reach VERB=.d)'
	@echo '  refdb47-emit-menu-pages  LaTeX snippet: side-by-side MENU_A vs MENU_B'
	@echo '                          (e.g. make refdb47-emit-menu-pages MENU_A=TRG_C47 MENU_B=TRG)'
	@echo '  refdb47-emit-layout      LaTeX snippet: per-key reference for LAYOUT'
	@echo '                          (e.g. make refdb47-emit-layout LAYOUT=C47 STYLE=table)'
	@echo '  refdb47-emit-verb-card   LaTeX snippet: what VERB does (both doc columns),'
	@echo '                           plus every menu hit and key binding'
