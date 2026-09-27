#!/bin/sh
# appnote-redline.sh <note.ltx> [options]
#
# One application note as it is now, every insertion since the older
# revision in red and every deletion dropped. It lands in docs/appnotes
# under the published name with _Redline_Crop on it.
#
#   ./appnote-redline.sh docs/appnotes/sources/AN0007_*/AN0007-*Guide.ltx --old origin/master
#
# `make AN0007 redline' in docs/appnotes does the same for every .ltx of a
# note number. A wrapper and nothing more: latexdiff-build.py beside it
# does the work, in its redline mode, and takes every other option.
if [ $# -lt 1 ]; then
  echo "usage: $(basename "$0") <note.ltx> [options]" >&2
  exit 2
fi
doc=$1
shift
exec python3 "$(dirname "$0")/latexdiff-build.py" --mode redline --doc "$doc" "$@"
