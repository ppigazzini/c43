#!/bin/sh
# manual-diff.sh [options]
#
# The manual with every change between two revisions marked on the page,
# shaded red for what goes and green for what comes. `make diff' in docs/manual
# runs this, and so can you.
#
#   ./manual-diff.sh                       origin/master against the working tree
#   ./manual-diff.sh --merge <branch>      what merging that branch changes
#   ./manual-diff.sh --old <rev> --new <rev>
#
# A wrapper and nothing more: latexdiff-build.py beside it does the work,
# in its diff mode, and takes every other option. --help lists them.
exec python3 "$(dirname "$0")/latexdiff-build.py" "$@"
