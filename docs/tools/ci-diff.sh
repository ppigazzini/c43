#!/bin/sh
# ci-diff.sh manual | appnotes
#
# The marked-up build, in CI. `manual' builds the owner's manual with
# every change the branch makes to it shown on the page; `appnotes'
# does the same for each application note the branch changes, and only
# for those. Both write <name>_Diff_Crop.pdf, with additions and
# deletions marked, and <name>_Redline_Crop.pdf, the new text with its
# additions in red; the job keeps both as artefacts for the reviewer, each
# with a note per changed paragraph that holds its source diff.
#
# latexdiff-build.py beside this file does the work and is the same
# tool `make diff' runs by hand. This only answers the two questions
# a pipeline has to answer for it: which revision the branch is
# measured against, and which documents changed.
#
# The comparison is a test merge of the branch onto its target, not the
# branch against the merge base, so the page shows what the document
# becomes. Only a branch that conflicts with its target falls back to
# the merge base (below). Both need a common ancestor, which a shallow
# clone does not have: both jobs set GIT_DEPTH: 0.
#
# On the default branch there is nothing to merge, since the merge has
# happened. The comparison there is the revision before the push, so a
# merge to master keeps the marked-up build of what it brought.
set -e

WHAT=${1:-manual}
case $WHAT in
  manual|appnotes) ;;
  *) echo "ci-diff: give manual or appnotes, not '$WHAT'" >&2; exit 2 ;;
esac


# The revision under test: the pipeline's commit, and HEAD when this is
# run by hand. The list of changed notes and the test merge take the same
# one, so the job reads and builds one revision and not two.
REV=${CI_COMMIT_SHA:-HEAD}

# What the revision is measured against. A merge request names its
# target. A branch pipeline has none, so the default branch is it. On the
# default branch itself it is the revision before the push, which
# GitLab names, with the commit's own first parent where it does not (a
# new branch, or a run by hand). A release tag has no predecessor in the
# clone, since the jobs fetch no tags, and builds nothing here.
BASE=${CI_MERGE_REQUEST_TARGET_BRANCH_NAME:-}
PREV=
if [ -z "$BASE" ]; then
  if [ -n "$CI_COMMIT_TAG" ]; then
    echo "ci-diff: a tag has nothing to compare against, no marked-up build"
    exit 0
  fi
  if [ -n "$CI_COMMIT_BRANCH" ] && [ "$CI_COMMIT_BRANCH" = "$CI_DEFAULT_BRANCH" ]; then
    PREV=${CI_COMMIT_BEFORE_SHA:-}
    # All zeros is GitLab's word for "no revision before this one".
    case $PREV in *[!0]*) ;; *) PREV= ;; esac
    if [ -n "$PREV" ] && ! git cat-file -e "$PREV^{commit}" 2>/dev/null; then
      PREV=
    fi
    [ -n "$PREV" ] || PREV=$(git rev-parse -q --verify "$REV^" || true)
    if [ -z "$PREV" ]; then
      echo "ci-diff: no revision before this one, no marked-up build"
      exit 0
    fi
  else
    BASE=${CI_DEFAULT_BRANCH:-master}
  fi
fi

if [ -n "$PREV" ]; then
  # The merge is in the revision already, so the new side is the revision
  # itself and not a test merge of it.
  OLD=$PREV
  NEW="--new $REV"
  RANGE="$PREV..$REV"
else
  git fetch --no-tags --quiet origin "+refs/heads/$BASE:refs/remotes/origin/$BASE"
  OLD=origin/$BASE
  NEW="--merge $REV"
  RANGE="origin/$BASE...$REV"
  # A branch that conflicts with its target outside docs/, such as a docs
  # branch made from a release branch that is not on master yet, cannot be
  # test merged. It is compared against the merge base instead: the page
  # then shows what the branch changes, though not what the document
  # becomes. Exit 1 is a conflict; any other failure, such as a git
  # without --write-tree, keeps the test merge.
  rc=0
  git merge-tree --write-tree "origin/$BASE" "$REV" >/dev/null 2>&1 || rc=$?
  if [ "$rc" -eq 1 ]; then
    OLD=$(git merge-base "origin/$BASE" "$REV")
    NEW="--new $REV"
    echo "ci-diff: $REV does not merge onto origin/$BASE without conflict;" \
         "comparing against the merge base $(git rev-parse --short "$OLD")"
  fi
fi

# The test merge makes no commit, so an identity is only ever read for a
# message it does not write. Exported rather than configured: this runs in
# a checkout, and `git config' would leave a line in it.
GIT_AUTHOR_NAME=${GIT_AUTHOR_NAME:-${CI_PROJECT_TITLE:-c47} CI}
GIT_AUTHOR_EMAIL=${GIT_AUTHOR_EMAIL:-ci@${CI_PROJECT_PATH:-local}}
GIT_COMMITTER_NAME=$GIT_AUTHOR_NAME
GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL
export GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL GIT_COMMITTER_NAME GIT_COMMITTER_EMAIL

DIFF="docs/tools/manual-diff.sh --old $OLD $NEW --notes"
REDLINE="docs/tools/manual-redline.sh --old $OLD $NEW --notes"

# The note built when the tooling changes and no note does. AN0031 is
# eleven pages, the shortest note that uses the macros a note brings of
# its own. A revision older than the note itself has nothing to compare
# with, and latexdiff-build.py reports that and builds nothing.
REFERENCE_NOTE=docs/appnotes/sources/AN0031_Algebraic_Numbers/AN0031-C47-R47-DE-Algebraic-number-identification.ltx

case $WHAT in
  manual)
    echo "ci-diff: the manual against $OLD"
    $DIFF
    $REDLINE
    ;;
  appnotes)
    # What the branch changes, not what the last push changed: a note
    # touched in an earlier commit of the same branch belongs in the
    # review as much as one touched in the last. Deletions are left
    # out, since a note that is gone has nothing to build.
    CHANGED=$(git diff --name-only --diff-filter=d "$RANGE" \
              -- docs/appnotes/sources | grep '\.ltx$' || true)
    # A .tex in a note's folder is part of a note and cannot be built on its
    # own. The .ltx beside it that includes it with \input is built instead,
    # and latexdiff's --flatten brings the changed lines into that diff.
    for tex in $(git diff --name-only --diff-filter=d "$RANGE" \
                 -- docs/appnotes/sources | grep '\.tex$' || true); do
      case $tex in docs/appnotes/sources/*/*) ;; *) continue ;; esac
      folder=$(echo "$tex" | cut -d/ -f1-4)
      name=${tex#"$folder"/}
      name=${name%.tex}
      CHANGED="$CHANGED
$(grep -lF -e "\\input{$name}" -e "\\input{$name.tex}" "$folder"/*.ltx 2>/dev/null || true)"
    done
    CHANGED=$(printf '%s\n' "$CHANGED" | sed '/^$/d' | sort -u)
    if [ -z "$CHANGED" ]; then
      # The note path is not the manual path: build-note-100.sh instead of
      # the manual's Makefile, the note's own text commands given to
      # latexdiff, no PICTUREENV in redline mode, the published name on
      # the file. A change to the tooling, to a build script or to the job
      # itself can break any of that while the manual still builds, so where
      # the revision touches one of them and no note, one note is built to
      # try the path. It is a small one, and its PDF is an artefact like
      # any other.
      if [ -n "$(git diff --name-only "$RANGE" -- docs/tools \
                 'docs/appnotes/sources/build-note-*.sh' \
                 .gitlab-ci.yml .gitlab/ci)" ]; then
        echo "ci-diff: no application note changed against $OLD," \
             "the tooling did; building $REFERENCE_NOTE"
        $DIFF --doc "$REFERENCE_NOTE"
        $REDLINE --doc "$REFERENCE_NOTE"
        exit 0
      fi
      echo "ci-diff: no application note changed against $OLD"
      exit 0
    fi
    for note in $CHANGED; do
      echo "ci-diff: $note against $OLD"
      $DIFF --doc "$note"
      $REDLINE --doc "$note"
    done
    ;;
esac
