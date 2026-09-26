#!/bin/zsh
# An additions-only redline of the owner's manual: the manual as it is now, with every insertion since an older version in red and every deletion
# dropped, so the page reads as the new text with the new parts marked.
#
#   zsh manual-redline.sh <old version> <out.pdf> [margin mm]
#
# <old version> is a branch, a commit or a tag. `make redline' in docs/manual is the usual way in. The older chapters come out of git with `git archive',
# the current ones are copied from the working tree, and both go into a temporary tree where the redline is built with the manual's own `make pdf' and
# the crop. Nothing is written to the working tree or to git.
#
# docs/manual/tools/latexdiff-build.py is the two-colour form. The latexdiff settings below are the ones it measured on the manual: the tables are taken
# whole from the new side, the naming macros are safe inside the markup, the old index keys are switched off, and the markup is kept out of the PDF
# bookmarks.
set -e
LC_ALL=C

TOOLS=${0:a:h}
ROOT=${TOOLS:h:h}

OLD=$1
OUT=${2:+${2:a}}
shift 2 2> /dev/null || true
MARGIN=($@)
if (( ! $#MARGIN )); then
  MARGIN=(5)
fi
if [[ -z $OLD || -z $OUT ]]; then
  echo "usage: zsh manual-redline.sh <old version> <out.pdf> [margin mm]" 1>&2
  exit 2
fi

PICTUREENV='(?:picture|DIFnomarkup|tabularx|tabular|longtable|rpncode|example)[\w\d*@]*'
SAFECMD='cmd,cmdi,cmds,cmdmenu,cmdmenui,cmdmenus,vr,menu,menui,menuat,flag,reg,msg,key,fkey,gkey,mkey,screen'

SCRATCH=$(mktemp -d ${TMPDIR:-/tmp}/manual-redline.XXXXXX)
trap 'rm -rf $SCRATCH' EXIT
mkdir -p $SCRATCH/old $SCRATCH/new/docs $SCRATCH/new/res
git -C $ROOT archive "$OLD" docs/manual/tex | tar -x -C $SCRATCH/old
cp -R $ROOT/docs/manual $ROOT/docs/styles $ROOT/docs/tools $SCRATCH/new/docs/
cp -R $ROOT/res/fonts $SCRATCH/new/res/

# `$a$$b$' is two maths groups to a reader and display maths to latexdiff. An older version may still have the three the sources used to have.
perl -pi -e 's/\$_\{Xnn\}\$\$\\to\$/\$_{Xnn}\\to\$/g; s/\$_\{nn\}\$\$\\to\$/\$_{nn}\\to\$/g; s/\$1 \+ \\bm\{i\}\$\$\\times\$\$2\$/\$1 + \\bm{i}\\times 2\$/g' \
  $SCRATCH/old/docs/manual/tex/*.tex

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

make -C $SCRATCH/new/docs/manual pdf DOC=C47_R47_calc_Redline VARIANT=crop MARGIN="$MARGIN" > $SCRATCH/build.log 2>&1 || {
  tail -40 $SCRATCH/build.log 1>&2
  grep -A3 ':[0-9]*: ' $TEX/C47_R47_calc_Redline.log 1>&2 || true
  exit 1
}
cp $SCRATCH/new/docs/manual/C47_R47_calc_Redline_Crop.pdf "$OUT"
echo "redline written to $OUT"
