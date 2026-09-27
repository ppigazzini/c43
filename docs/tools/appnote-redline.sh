#!/bin/zsh
# An additions-only redline of one application note: the note as it is now, with every insertion since an older version in red and every deletion
# dropped, so the page reads as the new text with the new parts marked.
#
#   zsh appnote-redline.sh <note.ltx> <old version> <out.pdf> <variant> [margin mm]
#
# <note.ltx> is the path from docs/appnotes, as sources/AN0007_STRUCT/<file>.ltx. <old version> is a branch, a commit or a tag. `make AN0007 redline' in
# docs/appnotes is the usual way in. The note's folder is copied into a temporary tree and built there with build-note-100.sh, the way the note is built:
# <variant> is crop for the crop at the margin given, 115 for the 115% enlargement, and empty for the plain build. PAPER in the environment picks the
# sheet, as it does for the note itself. Nothing is written to the working tree.
#
# --append-textcmd is what makes the result useful. latexdiff treats an unknown command's argument as one opaque token, so without it a whole new
# \revision row, or a label respelled inside \ctext, shows as unchanged. Every macro of the notes that contains readable text is named below. Add to the
# list rather than shortening it: a macro left out is a change the redline will not show.
set -e
LC_ALL=C

TOOLS=${0:a:h}
ROOT=${TOOLS:h:h}

LTX=$1
OLD=$2
OUT=${3:+${3:a}}
VARIANT=$4
shift 4 2> /dev/null || true
MARGIN=($@)
if (( ! $#MARGIN )); then
  MARGIN=(3 5)
fi
if [[ -z $LTX || -z $OLD || -z $OUT ]]; then
  echo "usage: zsh appnote-redline.sh <note.ltx> <old version> <out.pdf> <variant> [margin mm]   note path from docs/appnotes" 1>&2
  exit 2
fi
if ! git -C $ROOT cat-file -e "$OLD:docs/appnotes/$LTX" 2> /dev/null; then
  echo "appnote-redline: ${LTX:t} is not in $OLD, no redline"
  exit 0
fi

TEXTCMD='revision,ctext,entry,cmd,cmdi,cmdmenu,menu,vr,reg,flag,screen,prog,lkey,hd,step,notetitle,noteshorttitle,mkey,fmkey,gmkey,grmenu,lit,file'

SCRATCH=$(mktemp -d ${TMPDIR:-/tmp}/appnote-redline.XXXXXX)
# KEEP=1 keeps the temporary tree for a look at the redline source after a failed build.
if [[ -z $KEEP ]]; then
  trap 'rm -rf $SCRATCH' EXIT
else
  echo "temporary tree kept at $SCRATCH"
fi
mkdir -p $SCRATCH/docs/appnotes/sources $SCRATCH/res
cp -R $ROOT/docs/appnotes/${LTX:h} $SCRATCH/docs/appnotes/sources/
cp $ROOT/docs/appnotes/sources/build-note-100.sh $SCRATCH/docs/appnotes/sources/
cp -R $ROOT/docs/styles $SCRATCH/docs/styles
cp -R $ROOT/res/fonts $SCRATCH/res/fonts

cd $SCRATCH/docs/appnotes/${LTX:h}
NAME=${LTX:t:r}
git -C $ROOT show "$OLD:docs/appnotes/$LTX" > $NAME-old.ltx
mv $NAME.ltx $NAME-new.ltx
# `$a$$b$' is two maths groups to a reader and display maths to latexdiff. Both temporary copies part every `$$' into `${}$', which renders the same.
perl -pi -e 's/\$\$/\$\{\}\$/g' $NAME-old.ltx $NAME-new.ltx
# latexdiff splits `\char"007F' into `\char\DIFadd{"007F}', which parts the number from \char, and the build stops on "Missing number". Both
# temporary copies write it as `\symbol{"007F}', which is the same glyph and one command with one argument.
perl -pi -e 's/\\char"([0-9A-Fa-f]+)/\\symbol{"$1}/g' $NAME-old.ltx $NAME-new.ltx
# The safe list is read from the sources, as in manual-redline.sh: every inline command the shared styles or the note defines, minus the ones this
# revision introduces, which have no old side. A command latexdiff has not been told about is left outside the markup, so an added \key, \fkey or \msg
# printed unmarked.
SAFECMD=$(python3 - $ROOT/docs/manual/tools/latexdiff-build.py $NAME-old.ltx $NAME-new.ltx $SCRATCH/docs/styles <<'PYEOF'
import importlib.util, pathlib, sys

spec = importlib.util.spec_from_file_location("ldb", sys.argv[1])
ldb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ldb)
old, new, sty = pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]), pathlib.Path(sys.argv[4])
own_new = ldb.defines([new])
styles_new = ldb.defines(sorted(sty.glob("*.sty")))
known_old = ldb.defines([old])
fresh = {n for n in own_new if n not in known_old and n not in styles_new}
print(",".join(sorted((set(styles_new) | set(own_new)) - fresh - ldb.UNSAFE_CMDS)))
PYEOF
)
latexdiff --preamble=$TOOLS/appnote-redline-preamble.tex --append-safecmd="$SAFECMD" --append-textcmd="$TEXTCMD" $NAME-old.ltx $NAME-new.ltx > $NAME.ltx
rm -f $NAME-old.ltx $NAME-new.ltx
# A deleted key label or badge would still show its empty frame, because latexdiff leaves the wrapper and only empties its text. Drop the wrapper with it.
perl -0pi -e 's/\\(mkey|fmkey|gmkey|menu|grmenu|vr|ctext|cmd|reg|lit|file|screen)\{\\DIFdel\{[^{}]*\}\}//g' $NAME.ltx
# \lit is \lstinline, whose argument is verbatim, so a new one comes back as \lit{\DIFadd{PGM_SINGLE_STEP}} and the build stops on "Too many }'s". Move the
# mark outside the verbatim argument. An identifier added this way still prints red.
perl -0pi -e 's/\\lit\{\\DIFadd\{([^{}]*)\}\}/\\DIFadd{\\lit{$1}}/g' $NAME.ltx
# A new \cmidrule comes back as \cmidrule\DIFadd{(lr)}{\DIFadd{2-3}}, which stops the build on "Argument of \@@@cmidrule has an extra }". The rule is a
# line on the page and takes no mark of its own; put it back whole.
perl -0pi -e 's/\\cmidrule\\DIFadd\{(\([a-z]*\))\}\{\\DIFadd\{([0-9]+-[0-9]+)\}\}/\\cmidrule$1\{$2\}/g' $NAME.ltx
# A table header is set in capitals, and \MakeUppercase turns the \color{red} of an insertion into \color{RED}, which is no colour. A new table's header is
# left unmarked; its rows show the mark.
perl -0pi -e 's/\\hd\{\\DIFadd\{([^{}]*)\}\}/\\hd{$1}/g' $NAME.ltx
# A revision row whose description was deleted would print as a number and a date beside nothing.
python3 $TOOLS/appnote-redline-drop-revisions.py $NAME.ltx
# Counted after \begin{document}: the preamble defines six \DIFadd macros, which are not insertions.
echo "insertions marked: $(sed -n '/\\begin{document}/,$p' $NAME.ltx | grep -c 'DIFadd' || true)"

SCALE=()
if [[ $VARIANT == 115 ]]; then
  SCALE=(1.15)
fi
zsh ../build-note-100.sh $NAME.ltx $SCRATCH/redline.pdf $SCALE > $SCRATCH/build.log 2>&1 || { cat $SCRATCH/build.log 1>&2; exit 1; }
if [[ $VARIANT == crop ]]; then
  python3 $TOOLS/pdfcrop-uniform.py $SCRATCH/redline.pdf "$OUT" $MARGIN > $SCRATCH/crop.log 2>&1 || { cat $SCRATCH/crop.log 1>&2; exit 1; }
else
  cp $SCRATCH/redline.pdf "$OUT"
fi
echo "redline written to $OUT"
