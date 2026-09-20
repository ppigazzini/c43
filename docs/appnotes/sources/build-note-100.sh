#!/bin/zsh
# build-note-100.sh <note.ltx> [published.pdf] [scale]
#
# Build one application note at its own size and publish it. Three lualatex passes, then the finished PDF is written to docs/appnotes/ under its published
# name, and every build artefact is cleared out of the source folder.
#
# The optional third argument magnifies the finished PDF about the centre of each page, keeping the page size, so the margins run off the sheet rather
# than the type getting smaller. It defaults to 1, which publishes the PDF as LaTeX wrote it and never calls Ghostscript. build-note-115.sh beside this
# script is the same build at 1.15.
#
# The magnification is a post-process, not a setting in c47appnote.sty. LaTeX composes the pages and writes the file. This takes that file and rescales
# each page, so pagination cannot move.
#
# Three passes, not two. Measured on AN0032 on 2026-08-29: the second pass still reports "Label(s) may have changed. Rerun to get cross-references
# right." and the third reports nothing.
#
# Measured on AN0032 page 5 at 150 dpi. Unscaled the ink sits 0.787 in from the top edge; at 1.15 it sits 0.080 in from the top and 0.113 in from the
# bottom. That is inside the hardware margin of most printers, so the running head and the footer are clipped on paper and are correct on screen. 1.118
# is the largest scale that keeps 0.25 in clear at the head for printing.
#
#   cd docs/appnotes/sources/AN0032_Template
#   zsh ../build-note-100.sh AN0032-2026-07-29-C47-R47-DE-Template.ltx \
#       "../../AN0032-2026-08-01-C47-R47-DE-Template.pdf"
#
# Without the second argument the note is built and the result is left beside the source as <note>-out.pdf, and nothing is published or cleared. The
# published name is never derived: the AN0032 Template is dated 2026-07-29 in its source name and 2026-08-01 in its published one, so
# a rule that worked for the others would write the wrong file for that one.
#
# A note that more than one author works on, or is expected to, has no date in its source name at all, and the date in its published name is the date that
# PDF published. AN0007, AN0023 and AN0031 are written that way.
set -e

LTX=$1
# Absolute before the cd below, or a relative name would be taken relative to the note's
# folder: run from sources/ with out.pdf and the file lands two directories away.
OUT=${2:+${2:a}}
SCALE=${3:-1}

if [[ -z $LTX || ! -f $LTX ]]; then
  echo "build-note-100.sh: give the note's .ltx file. $LTX is not a file." 1>&2
  exit 2
fi

NOTE=${LTX:t:r}
DIR=${LTX:a:h}
cd $DIR

# The style files are shared with the owner's manual under docs/manual/, so they sit at docs/styles/ rather than beside the notes. Both document
# families reach them through TEXINPUTS.
export TEXINPUTS=../../../styles:
# c47appnote.sty needs the calculator font from res/fonts/ in the firmware tree. A note is built in its own folder, so a relative path there would fix
# how deep that folder sits. This is worked out from the script's own location instead, and the style file keeps the relative path as a fallback for a
# by-hand lualatex run.
export C47_FONT_DIR=${0:a:h}/../../../res/fonts/

# PAPER=a4 moves the note onto A4. c47appnote.sty fixes the type block at 6 by 8.5 in and centres it, so
# the sheet changes and the lines break in the same places: pagination, the cross references and the page
# count are the same on both. Anything but a4 is letter, which is what a note publishes on.
PRETEX=
if [[ $PAPER == a4 ]]; then
  PRETEX='\PassOptionsToPackage{a4}{c47appnote}'
fi
for pass in 1 2 3; do
  lualatex -interaction=nonstopmode "$PRETEX\input{$NOTE.ltx}" -jobname=$NOTE > $NOTE.pass$pass.txt 2>&1 || true
done

# lualatex wraps a long file name across two lines, so the newlines come out before the count is read.
echo "--- pages ---"
tr -d "\n" < $NOTE.pass3.txt | grep -o "Output written on [^(]*([0-9]* pages" || echo "NO PDF"
echo "--- errors ---"
ERRORS=$(grep -c "^!" $NOTE.pass3.txt || true)
echo $ERRORS
echo "--- missing characters ---"
MISSING=$(grep -c "Missing character" $NOTE.pass3.txt || true)
echo $MISSING
echo "--- overfull ---"
grep -c "Overfull" $NOTE.pass3.txt || true
echo "--- warnings ---"
grep -n "Warning\|warning:" $NOTE.pass3.txt || echo "none"

if [[ ! -f $NOTE.pdf ]]; then
  echo "build-note-100.sh: no PDF was written. Read $DIR/$NOTE.pass3.txt." 1>&2
  exit 1
fi

# A LaTeX error leaves a PDF behind, so the note published with the error in it and the script
# exited 0. The count was printed and nothing read it. Stop on it, the same way as below.
if [[ $ERRORS != 0 ]]; then
  echo "build-note-100.sh: $ERRORS LaTeX error(s). Nothing is published." 1>&2
  grep -A2 "^!" $NOTE.pass3.txt 1>&2
  exit 4
fi

# A character the font does not have is dropped and the build still succeeds, so the note publishes with the character silently gone. Measured on AN0005
# 2026-08-29: a soft key named with a Unicode subscript printed as a bare letter. Stop here instead, and name the characters.
if [[ $MISSING != 0 ]]; then
  echo "build-note-100.sh: $MISSING character(s) are not in the font asked for them. Nothing is published." 1>&2
  grep "Missing character" $NOTE.pass3.txt | sort -u 1>&2
  exit 3
fi

TARGET=$OUT
if [[ -z $TARGET ]]; then
  TARGET=$NOTE-out.pdf
fi

# Both scripts write the same published name, so the file in docs/appnotes/ is whichever ran last.
# The 115% build is the one that ships; say so when this one is about to overwrite it.
if [[ -n $OUT && ( $SCALE == 1 || $SCALE == 1.0 ) ]]; then
  echo "build-note-100.sh: written at 100%. The file that publishes is the Crop build beside it." 1>&2
fi

if [[ $SCALE == 1 || $SCALE == 1.0 ]]; then
  cp $NOTE.pdf "$TARGET"
else
  gs -q -dNOPAUSE -dBATCH -dSAFER -sDEVICE=pdfwrite \
     -dAutoRotatePages=/None \
     -dCompatibilityLevel=1.7 \
     -dPDFSETTINGS=/prepress \
     -dSubsetFonts=true -dEmbedAllFonts=true \
     -sOutputFile="$TARGET" \
     -c "<< /BeginPage { 306 396 translate $SCALE $SCALE scale -306 -396 translate } >> setpagedevice" \
     -f $NOTE.pdf
fi
echo "--- published ---"
echo "$TARGET at $SCALE"

if [[ -z $OUT ]]; then
  echo "--- source folder kept ---"
  echo "No published name was given, so the build artefacts are left in place."
  exit 0
fi

rm -f $NOTE.aux $NOTE.log $NOTE.out $NOTE.toc $NOTE.pdf $NOTE.pass1.txt $NOTE.pass2.txt $NOTE.pass3.txt
echo "--- source folder after cleanup ---"
ls
