#!/bin/zsh
# build-note-115.sh <note.ltx> [published.pdf]
#
# The same build as build-note-100.sh beside it, with the finished PDF magnified to 115% about the centre of each page. The page size does not change, so
# the margins run off the sheet rather than the type getting smaller, and pagination cannot move.
#
# Measured on AN0032 page 5 at 150 dpi: the ink sits 0.787 in from the top edge unscaled and 0.080 in at 115%. That is inside the hardware margin of most
# printers, so the running head and the footer are clipped on paper and are correct on screen.
#
#   cd docs/appnotes/sources/AN0032_Template
#   zsh ../build-note-115.sh AN-0032-C47-R47-Application-Note-2026-07-29-DE-Template.ltx \
#       "../../AN0032-2026-08-01-C47-R47-DE-Template.pdf"
set -e
exec zsh "${0:a:h}/build-note-100.sh" "$1" "$2" 1.15
