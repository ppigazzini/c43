# Release of the documents under docs/. Only the owner's manual is released: an application note sets its own date in its file name and is also published
# on 47calc.com, so how a note joins a release is still open. release.tsv shows the line a note would take.
#
# make release builds nothing. It takes the PDFs that release.tsv lists, which a build has already written, and copies each into release/ as
# <release name>-<yyyy-mm-dd>-<sha>.pdf, the date and the eight-character hash of the commit. That is the naming the manual's releases took before the manual
# moved to c43, and a release name without a date, such as AN0032-Template, takes the same form. A listed file that is missing stops the run.
#
# In CI a release tag with docs- in front, such as docs-00.109.04.00b0.RC1, runs the manual job, then make release in docs-stage, then the upload and the
# release. A local run copies whatever PDFs are on disk, so build them first:
#
#   make -C docs/manual pdf VARIANT=crop
#   make -C docs release    copy the PDFs of release.tsv into release/, with a VERSION file beside them

# CI gives the commit it builds. A local run takes the checked out commit.
COMMIT_DATE := $(or $(word 1,$(subst T, ,$(CI_COMMIT_TIMESTAMP))),$(shell git log -1 --format=%cs 2>/dev/null))
COMMIT_SHA  := $(or $(CI_COMMIT_SHORT_SHA),$(shell git rev-parse --short=8 HEAD 2>/dev/null))
ifeq ($(COMMIT_DATE)$(COMMIT_SHA),)
$(error release needs the commit: run it in the git checkout, or set CI_COMMIT_TIMESTAMP and CI_COMMIT_SHORT_SHA)
endif
VERSION := $(COMMIT_DATE)-$(COMMIT_SHA)
TABLE   := release.tsv
OUT     := release

.PHONY: release

release:
	rm -rf $(OUT)
	mkdir -p $(OUT)
	@tab=$$(printf '\t'); \
	grep -v -e '^#' -e '^$$' $(TABLE) | while IFS=$$tab read -r src name; do \
	  if [ ! -f "$$src" ]; then echo "release: $$src is missing, build it before make release" >&2; exit 1; fi; \
	  cp "$$src" "$(OUT)/$$name-$(VERSION).pdf" || exit 1; \
	  echo "release: $$src -> $(OUT)/$$name-$(VERSION).pdf"; \
	done
	echo $(VERSION) > $(OUT)/VERSION
