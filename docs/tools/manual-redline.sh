#!/bin/sh
# manual-redline.sh [options]
#
# The manual as it is now, every insertion since the older revision in
# red and every deletion dropped, so the page reads as the new text with
# the new parts marked. `make redline' in docs/manual runs this.
#
#   ./manual-redline.sh                    origin/master against the working tree
#   ./manual-redline.sh --old <version>    against a branch, a commit or a tag
#
# A wrapper and nothing more: latexdiff-build.py beside it does the work,
# in its redline mode, and takes every other option. --help lists them.
exec python3 "$(dirname "$0")/latexdiff-build.py" --mode redline "$@"
