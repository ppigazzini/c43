#!/bin/zsh
# An additions-only redline of the owner's manual: the manual as it is now, with every insertion since an older version in red and every deletion
# dropped, so the page reads as the new text with the new parts marked.
#
#   zsh manual-redline.sh <old version> <file name> [NAME=value ...]
#
# <old version> is a branch, a commit or a tag. `make redline' in docs/manual is the usual way in. The older chapters come out of git with `git archive',
# the current ones are copied from the working tree, and both go into a temporary tree where the redline is built with the manual's own `make pdf',
# given the NAME=value options: VARIANT, FONT, PAPER, MARGIN and SCALE. <file name> is the PDF that build writes, and it is copied beside the manual.
# Nothing is written to git.
#
# docs/manual/tools/latexdiff-build.py is the two-colour form. The latexdiff settings below are the ones it measured on the manual: the tables are taken
# whole from the new side, the naming macros are safe inside the markup, the old index keys are switched off, and the markup is kept out of the PDF
# bookmarks.
set -e
LC_ALL=C

TOOLS=${0:a:h}
ROOT=${TOOLS:h:h}

OLD=$1
BUILT=$2
shift 2 2> /dev/null || true
OPTIONS=($@)
if [[ -z $OLD || -z $BUILT ]]; then
  echo "usage: zsh manual-redline.sh <old version> <file name> [NAME=value ...]" 1>&2
  exit 2
fi

PICTUREENV='(?:picture|DIFnomarkup|tabularx|tabular|longtable|rpncode|example)[\w\d*@]*'
SAFECMD='cmd,cmdi,cmds,cmdmenu,cmdmenui,cmdmenus,vr,menu,menui,menuat,flag,reg,msg,key,fkey,gkey,mkey,screen'

SCRATCH=$(mktemp -d ${TMPDIR:-/tmp}/manual-redline.XXXXXX)
# KEEP=1 keeps the temporary tree for a look at the redline source after a failed build.
if [[ -z $KEEP ]]; then
  trap 'rm -rf $SCRATCH' EXIT
else
  echo "temporary tree kept at $SCRATCH"
fi
mkdir -p $SCRATCH/old $SCRATCH/new/docs $SCRATCH/new/res
git -C $(git -C $ROOT rev-parse --show-toplevel) archive "$OLD" docs/manual/tex | tar -x -C $SCRATCH/old
cp -R $ROOT/docs/manual $ROOT/docs/styles $ROOT/docs/tools $SCRATCH/new/docs/
cp -R $ROOT/res/fonts $SCRATCH/new/res/

# `$a$$b$' is two maths groups to a reader and display maths to latexdiff, and a table containing one stops the build. Both temporary copies part every
# `$$' into `${}$', which renders the same, as latexdiff-build.py does. The sources keep what their author wrote.
perl -pi -e 's/\$\$/\$\{\}\$/g' $SCRATCH/old/docs/manual/tex/*.tex $SCRATCH/new/docs/manual/tex/*.tex

TEX=$SCRATCH/new/docs/manual/tex
latexdiff --flatten --math-markup=off --preamble=$TOOLS/appnote-redline-preamble.tex --append-safecmd=$SAFECMD --config "PICTUREENV=$PICTUREENV" \
  $SCRATCH/old/docs/manual/tex/C47_R47_calc.tex $TEX/C47_R47_calc.tex > $SCRATCH/diff.tex 2> $SCRATCH/latexdiff.log

# The old index keys and the PDF bookmarks, as in latexdiff-build.py: a diff needs no index, and a bookmark is a PDF string that cannot take the colour.
python3 - $SCRATCH/diff.tex $TEX/C47_R47_calc_Redline.tex <<'EOF'
import sys
body = open(sys.argv[1], encoding="utf-8").read()
extra = r"""\makeatletter
\providecommand{\cnameindexcmd}[1]{}
\providecommand{\cnameindexmenu}[1]{}
\providecommand{\cnameindexmenuname}[1]{}
\renewcommand{\cnameindexcmd}[1]{}
\renewcommand{\cnameindexmenu}[1]{}
\renewcommand{\cnameindexmenuname}[1]{}
\makeatother
\pdfstringdefDisableCommands{\def\DIFadd#1{#1}\def\DIFdel#1{}\def\DIFaddbegin{}\def\DIFaddend{}\def\DIFdelbegin{}\def\DIFdelend{}}
"""
open(sys.argv[2], "w", encoding="utf-8").write(body.replace(r"\begin{document}", extra + r"\begin{document}", 1))
print("insertions marked:", body.split(r"\begin{document}", 1)[-1].count(r"\DIFadd{"))
EOF

make -C $SCRATCH/new/docs/manual pdf DOC=C47_R47_calc_Redline $OPTIONS > $SCRATCH/build.log 2>&1 || {
  tail -40 $SCRATCH/build.log 1>&2
  grep -A3 ':[0-9]*: ' $TEX/C47_R47_calc_Redline*.log 1>&2 || true
  exit 1
}
if [[ ! -f $SCRATCH/new/docs/manual/$BUILT ]]; then
  echo "manual-redline: the build wrote no $BUILT" 1>&2
  exit 1
fi
cp $SCRATCH/new/docs/manual/$BUILT $ROOT/docs/manual/$BUILT
echo "redline written to $ROOT/docs/manual/$BUILT"
