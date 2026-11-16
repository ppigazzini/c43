# Application note builds.  Run this inside docs/appnotes.
#
#   make AN0007                 every .ltx of sources/AN0007_* at 100%, each PDF under its own name
#   make AN0007 VARIANT=115     the same at 115%, written to the same name with 115 on the end
#   make AN0007 VARIANT=crop    the same cut back to the ink for the screen, with Crop on the end
#   make AN0007 stdcrop         that note, the build that publishes
#   make all stdcrop            the same for every note this folder can build
#   make list                   lists the note numbers this folder can build
#
# VARIANT and MARGIN are the same variables as in docs/manual/Makefile, where the same document is
# `make pdf'. The plain build has no suffix, and every variant writes its own file, so one build never
# overwrites another.
#
# Where a PDF is written, and under what name.  sources/published.tsv answers both.  A .ltx listed there is
# written here, in docs/appnotes, under the name the table gives it.  A .ltx that is not listed is built
# and left beside its own .ltx under its own name, which is what a technical note wants.
#
# The name is looked up, never derived.  The AN0032 Template is dated 2026-07-29 in its source and 2026-08-01
# in its published name.  build-note-100.sh says the
# same in its own header.
#
# A note that more than one author works on, or is expected to, has no date in its source name, and the date
# in its published name is the date that PDF published.  AN0007, AN0023 and AN0031 are written that way.
#
# Every build writes here first, because build-note-100.sh cleans the source folder at the end of its run
# and would delete a PDF written into it.  The PDF that belongs beside its .ltx is moved there after.
#
# A note number with more than one source folder, such as AN0023, builds every folder of that number.

SHELL := /bin/zsh

# Only a folder that contains a .ltx can be built, so only those numbers are targets and only those are
# listed.  The rest of sources/ is the older notes, written in Word and published from there.
NOTESRC   := $(wildcard sources/AN*_*/*.ltx)
# override, because NOTES=1 on the command line is the redline's comment option and would replace this list.
override NOTES := $(sort $(foreach f,$(NOTESRC),$(firstword $(subst _, ,$(notdir $(patsubst %/,%,$(dir $(f))))))))
PUBLISHED := sources/published.tsv

# Which build a note target runs.  A misspelt value stops the run here, before any build starts.
VARIANT ?=

# `stdcrop' named anywhere on the command line is the settings that publish, under one word:
#
#   make AN0007 stdcrop    that note, the build that publishes
#   make all stdcrop       every note this folder can build
#
# It is read off the goals rather than taken as a variable, so it is typed as a word and not as
# NAME=value.  Here it sets the crop at this Makefile's own MARGIN, 3 mm at the sides and 5 top and
# bottom; docs/manual/Makefile has the same word and there it sets the text face as well.  MARGIN=
# on the command line still overrides the margin.
ifneq ($(filter stdcrop,$(MAKECMDGOALS)),)
override VARIANT := crop
endif

# `diff' named beside a note number writes a redline of each .ltx of that number instead of building it, through the
# diff target of docs/manual/Makefile.  OLD, MERGE, NEW and NOTES on the command line go down with it:
#
#   make AN0025 diff OLD=origin/master    a redline of every .ltx of sources/AN0025_*
#   make all diff OLD=origin/master       the same for every note this folder can build
DIFFNOTE := $(if $(filter diff,$(MAKECMDGOALS)),yes)

# `redline' named beside a note number writes the additions-only redline of each .ltx of that number instead: the note as
# it is now, every insertion since OLD in red, every deletion dropped.  ../tools/latexdiff-build.py builds it, in its
# redline mode, which is the same pipeline `make diff' takes.
#
#   make AN0007 redline OLD=origin/master    <published name>_Redline_Crop.pdf for every .ltx of sources/AN0007_*
REDONLY := $(if $(filter redline,$(MAKECMDGOALS)),yes)

# The older version a redline compares against, when OLD is not given: upstream/master where the checkout has an
# upstream remote, origin/master where the main repository is origin.
ifneq ($(filter diff redline,$(MAKECMDGOALS)),)
OLD ?= $(shell git rev-parse --verify -q upstream/master > /dev/null && echo upstream/master || echo origin/master)
endif

# Both redlines take the options of the build they review, PAPER, VARIANT and MARGIN, and the same suffixes in the file name.
# VARIANT left out is crop, the size a review reads at, and VARIANT= given empty is the plain build.
REVIEW_VARIANT = $(if $(filter file undefined,$(origin VARIANT)),crop,$(VARIANT))
REVIEW_TAIL    = $(PAPERSUFFIX)$(if $(filter crop,$(REVIEW_VARIANT)),_Crop,$(if $(filter 115,$(REVIEW_VARIANT)),115))

ifneq ($(filter-out 115 crop,$(VARIANT))$(word 2,$(VARIANT)),)
$(error VARIANT must be empty, 115 or crop, not '$(VARIANT)')
endif

# The sheet.  c47appnote.sty fixes the type block at 6 by 8.5 in and centres it, so the paper changes
# and nothing else does: the lines break in the same places and the page count is the same.  A note
# publishes on letter.  docs/manual/Makefile takes the same variable.
PAPER ?= letter
ifneq ($(filter-out a4 letter,$(PAPER))$(word 2,$(PAPER)),)
$(error PAPER must be letter or a4, not '$(PAPER)')
endif
export PAPER

# A sheet that is not the one a note publishes on writes its own file, the way every other variant does.
PAPERSUFFIX := $(if $(filter a4,$(PAPER)),A4)

# The screen size.  The page is cut back to the ink plus a margin, so a reader fitting the page to the
# window gets larger text out of the same type.
#
# One window is taken for the whole note, the union of every page's ink plus the margin, and every page
# is shown through that same window.  The window never moves, so the text sits in the same place on every
# page of the note.  Each note is measured on its own, so one note's page size is not another's.
#
# ../tools/pdfcrop-uniform.py does the measuring, with Ghostscript.  It sits one level up because
# docs/manual/ runs the same file, the way both reach docs/styles/.
#
# MARGIN is in mm: one number for all round, or two for the sides and then top and bottom.
MARGIN    ?= 3,5
comma     := ,
MARGIN_MM := $(subst $(comma), ,$(MARGIN))
ifneq ($(word 3,$(MARGIN_MM)),)
$(error MARGIN takes one or two numbers in mm, the sides and then top and bottom, not '$(MARGIN)')
endif

# One walk over the note's .ltx files.  $(1) is the note number, $(2) the build script, $(3) the suffix the
# PDF name carries.  The manual wraps its equivalent in a `magnify' and a `cropuniform' define because its
# document names are make variables; here the names come out of the shell loop, so the walk is the define.
define buildnote
	@built=0; \
	for dir in sources/$(1)_*; do \
	  for f in $$dir/*.ltx(N); do \
	    [ -e "$$f" ] || continue; \
	    base=$${f:t:r}; \
	    name=$$(awk -F'\t' -v b="$$base" '$$1 == b { print $$2 }' $(PUBLISHED)); \
	    if [ -n "$$name" ]; then here=yes; else name=$$base; here=no; fi; \
	    ( cd $$dir && zsh ../$(2) $${f:t} ../../$${name}$(3).pdf ); \
	    if [ $$here = no ]; then \
	      mv $${name}$(3).pdf $$dir/$${name}$(3).pdf; \
	      echo "$(1)$(3): $${name}$(3).pdf written to $$dir"; \
	    else \
	      echo "$(1)$(3): $${name}$(3).pdf written to docs/appnotes"; \
	    fi; \
	    built=$$((built + 1)); \
	  done; \
	done; \
	if [ $$built -eq 0 ]; then echo "$(1)$(3): no .ltx found in sources/$(1)_*"; exit 1; fi; \
	echo "$(1)$(3): $$built PDF written"
endef

.PHONY: all list stdcrop diff redline changed $(NOTES)

# First, so a bare `make' builds every note.
all: $(NOTES)

# Named beside a note it only sets the options, which the block above has already applied, so the recipe
# has nothing left to do.  Named on its own it means every note.
stdcrop: $(if $(filter-out stdcrop,$(MAKECMDGOALS)),,all)
	@:

list:
	@echo $(NOTES)

# The marked-up build of a note, for review.  The target is the one in docs/manual/Makefile, and make hands every
# NAME=value on the command line down to it, so `make diff LTX=...' here and in docs/manual are the same run.
# Named beside a note number, the note rule below writes the redline and this recipe has nothing left to do.
diff:
ifeq ($(filter-out diff,$(MAKECMDGOALS)),)
	@env -u PAPER $(MAKE) --no-print-directory -C ../manual diff OLD='$(OLD)'
else
	@:
endif

# Named beside a note number, the note rule below writes the redline.  On its own there is no note to write one of.
redline:
ifeq ($(filter-out redline,$(MAKECMDGOALS)),)
	@echo "redline: name a note number, as make AN0007 redline"
	@exit 2
else
	@:
endif

# `changed' named beside a note number cuts each redline that `redline' just built to its changed pages,
# the front page plus every page latexdiff marked, and drops the rest: `make AN0007 redline changed'. It
# reads <published name>_Redline<tail>.pdf and writes <published name>_Redline<paper>_ChangedPages.pdf,
# through ../tools/redline-select-changed-pages.py. The dark-red C47-difference and Caution boxes are
# dropped by colour, so a page is kept by its bright markup, and CHANGEDMIN is the floor. A note with its
# own bright red, a red callout circle or rectangle on a figure as some older notes use, needs a higher
# CHANGEDMIN: the colour test cannot tell that from markup.
CHANGEDMIN ?= 5

changed:
	@notes='$(if $(filter all,$(MAKECMDGOALS)),$(NOTES),$(filter $(NOTES),$(MAKECMDGOALS)))'; \
	found=0; \
	for note in $$notes; do \
	  for f in sources/$${note}_*/*.ltx(N); do \
	    [[ $$f == *_Diff.ltx || $$f == *_Redline.ltx ]] && continue; \
	    base=$${f:t:r}; \
	    name=$$(awk -F'\t' -v b="$$base" '$$1 == b { print $$2 }' $(PUBLISHED)); \
	    [ -n "$$name" ] || name=$$base; \
	    rl=$${name}_Redline$(REVIEW_TAIL).pdf; \
	    [ -e "$$rl" ] || continue; \
	    out=$${name}_Redline$(PAPERSUFFIX)_ChangedPages.pdf; \
	    python3 ../tools/redline-select-changed-pages.py $$rl $$out --pages $${rl:r}.pages --min $(CHANGEDMIN) || exit 1; \
	    echo "changed: $$out written"; \
	    found=$$((found + 1)); \
	  done; \
	done; \
	[ $$found -gt 0 ] || { echo "changed: no redline PDF; name a note and redline, as make AN0007 redline changed"; exit 1; }

# One rule for every note, and VARIANT decides which build it runs.  The screen build takes one window
# for the whole note, MARGIN at the sides and then top and bottom.  The sides are the tighter pair because a screen is wider than it is tall.  The plain build runs
# first, then each PDF it wrote is cropped beside itself under the Crop name.  The walk is the one above,
# because that is the only thing that knows where each PDF went.
#
# An annex.  A note whose source folder contains <published name>-annex.pdf gets those pages added after
# the crop, at their own size and untouched.  AN0023 has one: its annex is a Word document that only
# Windows Word exports with the right fonts, so the pages are kept as a PDF and never rebuilt here.  The
# annex is appended after the crop, not before, so the crop window is measured from the note alone and
# the annex pages keep the size they were written at.  A source whose .ltx has \label{annex1} contains
# the annex as a section of its own, and its annex PDF is left out.
#
# Only VARIANT=crop appends it.  `make AN0023' writes the note alone, under the published name and short by
# the annex.  That file is a working copy and is not the one to send anywhere.
#
# The uncropped PDF is deleted once it has been cropped, in docs/appnotes and in a source folder
# alike, so a crop build leaves one file and never a pair.  The crop is the build that publishes, so
# it is the file to keep in docs/appnotes, and the file to keep beside the .ltx of a source that has
# no published name.
$(NOTES):
ifeq ($(REDONLY),yes)
	@for f in sources/$@_*/*.ltx(N); do \
	  [[ $$f == *_Diff.ltx || $$f == *_Redline.ltx ]] && continue; \
	  echo "$@: $${f:t} against $(OLD)"; \
	  $(MAKE) --no-print-directory -C ../manual redline LTX=docs/appnotes/$$f OLD='$(OLD)' \
	    VARIANT='$(REVIEW_VARIANT)' PAPER='$(PAPER)' MARGIN='$(MARGIN)' || exit 1; \
	done
else ifeq ($(DIFFNOTE),yes)
	@for f in sources/$@_*/*.ltx(N); do \
	  [[ $$f == *_Diff.ltx || $$f == *_Redline.ltx ]] && continue; \
	  echo "$@: $${f:t} against $(OLD)"; \
	  $(MAKE) --no-print-directory -C ../manual diff LTX=docs/appnotes/$$f OLD='$(OLD)' \
	    VARIANT='$(REVIEW_VARIANT)' PAPER='$(PAPER)' MARGIN='$(MARGIN)' || exit 1; \
	done
else ifeq ($(VARIANT),115)
	$(call buildnote,$@,build-note-115.sh,$(PAPERSUFFIX)115)
else ifeq ($(VARIANT),crop)
	@$(MAKE) $@ VARIANT=
	@note=$@; \
	cropped=0; \
	for dir in sources/$${note}_*; do \
	  for f in $$dir/*.ltx(N); do \
	    [ -e "$$f" ] || continue; \
	    base=$${f:t:r}; \
	    name=$$(awk -F'\t' -v b="$$base" '$$1 == b { print $$2 }' $(PUBLISHED)); \
	    if [ -z "$$name" ]; then name=$$dir/$$base; fi; \
	    name=$${name}$(PAPERSUFFIX); \
	    python3 ../tools/pdfcrop-uniform.py $$name.pdf $${name}Crop.pdf $(MARGIN_MM) || exit 1; \
	    annex=$$dir/$${name:t}-annex.pdf; \
	    if [ -e "$$annex" ] && ! grep -q '\\label{annex1}' "$$f"; then \
	      pdfunite $${name}Crop.pdf $$annex $${name}Crop-with-annex.pdf 2>/dev/null || exit 1; \
	      mv $${name}Crop-with-annex.pdf $${name}Crop.pdf; \
	      echo "$@: $$annex appended"; \
	    fi; \
	    echo "$@: $${name}Crop.pdf written"; \
	    rm -f $$name.pdf; \
	    cropped=$$((cropped + 1)); \
	  done; \
	done; \
	echo "$@: $$cropped Crop PDF written"
else
	$(call buildnote,$@,build-note-100.sh,$(PAPERSUFFIX))
endif

# ---------------------------------------------------------------------------------------------------
# The names a note uses, checked against refdb47 with the tool docs/manual/Makefile runs on the manual.
#
#   make refdb47-check-commands                     every note under sources/, the template excepted
#   make refdb47-check-commands NOTE=AN0023         one note number
#   make refdb47-check-commands LTX='a.ltx b.ltx'   named files
#
# The exit code is the tool's: non-zero while a finding is left. No CI job runs this target yet. The
# notes still have open findings (56 unknown names and 3 menu names today), and
# most of them are a macro question, not a wrong name: a Mathematica function or a label the note
# creates is not \cmd{}.
# ---------------------------------------------------------------------------------------------------
REFDB47_OUT   := ../refdb47/data
REFDB47_TOOLS := ../refdb47/tools

# AN0032 is the template. It documents the style, so its \cmd{} calls name LaTeX macros such as
# \cmd{keying} and \cmd{today}. It is checked only when asked for by number.
CHECKSRC := $(filter-out sources/AN0032_Template/%,$(NOTESRC))

NOTE ?=
LTX  ?= $(if $(NOTE),$(wildcard sources/$(NOTE)_*/*.ltx),$(CHECKSRC))

.PHONY: refdb47-check-commands
refdb47-check-commands:
	@if [ -z "$(strip $(LTX))" ]; then echo "$@: no .ltx to check"; exit 0; fi
	@python3 $(REFDB47_TOOLS)/refdb47-check-commands.py \
	  --items $(REFDB47_OUT)/items.utf8.tsv \
	  --softmenus $(REFDB47_OUT)/softmenus.utf8.tsv \
	  --tex $(LTX) \
	  --flags $(REFDB47_OUT)/flags.utf8.tsv \
	  --ignore $(REFDB47_TOOLS)/cmd-ignore.txt \
	  --menu-ignore $(REFDB47_TOOLS)/menu-ignore.txt \
	  --vr-ignore $(REFDB47_TOOLS)/vr-ignore.txt \
	  --variables $(REFDB47_OUT)/variables.utf8.tsv \
	  --flag-ignore $(REFDB47_TOOLS)/flag-ignore.txt
