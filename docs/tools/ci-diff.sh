#!/bin/sh
# ci-diff.sh manual | appnotes
#
# The marked-up build, in CI. `manual' builds the owner's manual with
# every change the branch makes to it shown on the page; `appnotes'
# does the same for each application note the branch changes, and only
# for those. Both write <name>_Diff_Crop.pdf, which the job keeps as an
# artefact for the reviewer.
#
# docs/manual/tools/latexdiff-build.py does the work and is the same
# tool `make diff' runs by hand. This only answers the two questions
# a pipeline has to answer for it: which revision the branch is
# measured against, and which documents changed.
#
# The comparison is a test merge of the branch onto its target, not the
# branch against the merge base, so the page shows what the document
# becomes. It needs a common ancestor, which a shallow clone does not
# have: both jobs set GIT_DEPTH: 0.
set -e

WHAT=${1:-manual}
case $WHAT in
  manual|appnotes) ;;
  *) echo "ci-diff: give manual or appnotes, not '$WHAT'" >&2; exit 2 ;;
esac

# `$a$$b$' is two maths groups to a reader and display maths to
# latexdiff's parser, which derails on it. latexdiff-build.py normalises
# the three spellings it knows before it runs, so a known one builds and
# an unknown one stops the build with a message about something else
# entirely. One grep says it here instead, with the line, before anything
# is built. It is a warning and not an error: the build is still the
# thing that decides, and it is normalised for the spellings in the list.
say_double_maths() {
  grep -Hn '[$][$]' "$@" || return 0
  echo "ci-diff: warning: two adjacent maths groups above. latexdiff reads"
  echo "ci-diff:          them as display maths. Write \$a b\$ or \$a{}b\$."
}

# The manual's sources are there whatever the pipeline is, so this runs
# before the exit below: a release tag builds no marked-up document and
# still says what the next one would trip on. A note is only known after
# the comparison is, so its own check is further down.
if [ "$WHAT" = manual ]; then
  say_double_maths docs/manual/tex/*.tex
fi

# The revision to compare against. A merge request names its target. A
# branch pipeline has none, so the default branch is it. A pipeline on
# the default branch itself, and a release tag, have nothing to compare
# and build nothing here.
BASE=${CI_MERGE_REQUEST_TARGET_BRANCH_NAME:-}
if [ -z "$BASE" ]; then
  if [ -n "$CI_COMMIT_TAG" ] || [ "$CI_COMMIT_BRANCH" = "$CI_DEFAULT_BRANCH" ]; then
    echo "ci-diff: nothing to compare against, no marked-up build"
    exit 0
  fi
  BASE=${CI_DEFAULT_BRANCH:-master}
fi

git fetch --no-tags --quiet origin "+refs/heads/$BASE:refs/remotes/origin/$BASE"

# The test merge makes no commit, so an identity is only ever read for a
# message it does not write. Exported rather than configured: this runs in
# a checkout, and `git config' would leave a line in it.
GIT_AUTHOR_NAME=${GIT_AUTHOR_NAME:-${CI_PROJECT_TITLE:-c47} CI}
GIT_AUTHOR_EMAIL=${GIT_AUTHOR_EMAIL:-ci@${CI_PROJECT_PATH:-local}}
GIT_COMMITTER_NAME=$GIT_AUTHOR_NAME
GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL
export GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL GIT_COMMITTER_NAME GIT_COMMITTER_EMAIL

# The revision under test: the pipeline's commit, and HEAD when this is
# run by hand. The list of changed notes and the test merge take the same
# one, so the job reads and builds one revision and not two.
REV=${CI_COMMIT_SHA:-HEAD}

DIFF="python3 docs/manual/tools/latexdiff-build.py --old origin/$BASE --merge $REV --notes"

case $WHAT in
  manual)
    echo "ci-diff: the manual against origin/$BASE"
    $DIFF
    ;;
  appnotes)
    # What the branch changes, not what the last push changed: a note
    # touched in an earlier commit of the same branch belongs in the
    # review as much as one touched in the last. Deletions are left
    # out, since a note that is gone has nothing to build.
    CHANGED=$(git diff --name-only --diff-filter=d "origin/$BASE...$REV" \
              -- docs/appnotes/sources | grep '\.ltx$' || true)
    if [ -z "$CHANGED" ]; then
      echo "ci-diff: no application note changed against origin/$BASE"
      exit 0
    fi
    say_double_maths $CHANGED
    for note in $CHANGED; do
      echo "ci-diff: $note against origin/$BASE"
      $DIFF --doc "$note"
    done
    ;;
esac
