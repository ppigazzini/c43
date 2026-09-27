#!/bin/sh
# appnote-diff.sh <note.ltx> [options]
#
# One application note with every change between two revisions marked,
# shaded red for what goes and green for what comes. It is built the way the note
# publishes and lands in docs/appnotes under the published name with
# _Diff_Crop on it.
#
#   ./appnote-diff.sh docs/appnotes/sources/AN0025_*/AN0025-*.ltx --old origin/master
#
# `make AN0025 diff' in docs/appnotes does the same for every .ltx of a
# note number. A wrapper and nothing more: latexdiff-build.py beside it
# does the work and takes every other option. --help lists them.
if [ $# -lt 1 ]; then
  echo "usage: $(basename "$0") <note.ltx> [options]" >&2
  exit 2
fi
doc=$1
shift
exec python3 "$(dirname "$0")/latexdiff-build.py" --doc "$doc" "$@"
