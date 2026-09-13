# Application note builds.  Run this inside docs/appnotes.
#
#   make AN0007     builds every .ltx of sources/AN0007_* at 100% and writes each PDF under its own name
#   make AN0007115  the same at 115%, written to the same name with 115 on the end
#   make AN0007Crop the same cut back to the ink for the screen, with Crop on the end
#   make list       lists the note numbers this folder can build
#
# The three names follow docs/manual/Makefile, where the same document is `pdf', `pdf115' and `pdfCrop'.
# The plain build carries no suffix, and every target writes its own file, so one build never overwrites
# another.
#
# Where a PDF is written, and under what name.  sources/published.tsv answers both.  A .ltx listed there is
# written here, in docs/appnotes, under the name the table gives it.  A .ltx that is not listed is built
# and left beside its own .ltx under its own name, which is what a technical note wants.
#
# The name is looked up, never derived.  AN0023 1.0 is dated 2026-04-13 in its source and 2026-04-17 in its
# published name, and AN0031 carries a different date and a different title.  build-note-100.sh says the
# same in its own header.
#
# Every build writes here first, because build-note-100.sh cleans the source folder at the end of its run
# and would delete a PDF written into it.  The PDF that belongs beside its .ltx is moved there after.
#
# A note number with more than one source folder, AN0023 today, builds every folder that carries the number.

SHELL := /bin/zsh

# Only a folder that holds a .ltx can be built, so only those numbers are targets and only those are
# listed.  The rest of sources/ is the older notes, written in Word and published from there.
NOTESRC   := $(wildcard sources/AN*_*/*.ltx)
NOTES     := $(sort $(foreach f,$(NOTESRC),$(firstword $(subst _, ,$(notdir $(patsubst %/,%,$(dir $(f))))))))
NOTES115  := $(addsuffix 115,$(NOTES))
CROPS     := $(addsuffix Crop,$(NOTES))
PUBLISHED := sources/published.tsv

# The screen size.  The page is cut back to the ink plus a margin, so a reader fitting the page to the
# window gets larger text out of the same type.
#
# One window is taken for the whole note, the union of every page's ink plus the margin, and every page
# is shown through that same window.  The window never moves, so the text sits in the same place on every
# page of the note.  Each note is measured on its own, so one note's page size is not another's.
#
# tools/pdfcrop-uniform.py does the measuring, with Ghostscript.  It is the same file as
# docs/manual/tools/pdfcrop-uniform.py.
CROPMM  ?= 3
CROPMMV ?= 5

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

.PHONY: list $(NOTES) $(NOTES115) $(CROPS)

list:
	@echo $(NOTES)

$(NOTES):
	$(call buildnote,$@,build-note-100.sh,)

$(NOTES115):
	$(call buildnote,$(@:115=),build-note-115.sh,115)

# The screen build, one window for the whole note, $(CROPMM) mm at the sides and $(CROPMMV) mm top and
# bottom.  The sides are the tighter pair because a screen is wider than it is tall.  The plain build runs
# first, then each PDF it wrote is cropped beside itself under the Crop name.  The walk is the one above,
# because that is the only thing that knows where each PDF went.
#
# An annex.  A note whose source folder holds <published name>-annex.pdf gets those pages added after the
# crop, at their own size and untouched.  AN0023 is the one today: its annex is a Word document that only
# Windows Word exports with the right fonts, so the pages are kept as a PDF and never rebuilt here.  The
# annex is appended after the crop, not before, so the crop window is the note's own and the annex pages
# keep the size they were written at, which is what the earlier published file did.
#
# Only this target appends it.  `make AN0023' writes the note alone, under the published name and short by
# the annex.  That file is a working copy and is not the one to send anywhere.
$(CROPS):
	@$(MAKE) $(@:Crop=)
	@note=$(@:Crop=); \
	cropped=0; \
	for dir in sources/$${note}_*; do \
	  for f in $$dir/*.ltx(N); do \
	    [ -e "$$f" ] || continue; \
	    base=$${f:t:r}; \
	    name=$$(awk -F'\t' -v b="$$base" '$$1 == b { print $$2 }' $(PUBLISHED)); \
	    if [ -z "$$name" ]; then name=$$dir/$$base; fi; \
	    python3 tools/pdfcrop-uniform.py $$name.pdf $${name}Crop.pdf $(CROPMM) $(CROPMMV); \
	    annex=$$dir/$${name:t}-annex.pdf; \
	    if [ -e "$$annex" ]; then \
	      pdfunite $${name}Crop.pdf $$annex $${name}Crop-with-annex.pdf 2>/dev/null; \
	      mv $${name}Crop-with-annex.pdf $${name}Crop.pdf; \
	      echo "$@: $$annex appended"; \
	    fi; \
	    echo "$@: $${name}Crop.pdf written"; \
	    cropped=$$((cropped + 1)); \
	  done; \
	done; \
	echo "$@: $$cropped Crop PDF written"
