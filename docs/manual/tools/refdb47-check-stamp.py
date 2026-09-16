#!/usr/bin/env python3
"""Check that `tex/firmware.tex` still names the ingested firmware.

`tex/firmware.tex` is hand-maintained on purpose: `input/` is gitignored,
so no CI build has `input/provenance.tex`, and every release is a CI
build. Three tracked macros -- `\\fwVersion`, `\\fwCommit`, `\\fwDate` --
are therefore the only firmware identification a released PDF carries.

The cost of that choice is that a stale stamp builds cleanly and
silently misidentifies the release. This closes that gap.

Truth is taken from RefDB47, in order of preference:

1. **`db_meta`** in RefDB47's SQLite, plus the commit date read from its
   ``dep/c47`` submodule. `db_meta` records what was actually *ingested*,
   which is what the exported TSVs -- and hence the manual's generated
   tables -- reflect. The submodule's current HEAD is only used to date
   that commit, and a disagreement between the two is reported as INFO:
   it means RefDB47 itself wants a re-ingest, which is not this file's
   fault.
2. **`input/provenance.tex`**, when RefDB47 is not reachable. It carries
   the version and commit but no date, so `\\fwDate` goes unchecked.

Exit codes:
  0  the stamp matches (or matches as far as the available source knows)
  1  a macro disagrees with the source
  2  setup error -- neither source available, or the stamp is unreadable
"""

from __future__ import annotations

import argparse
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

_MACRO_RE = re.compile(
    r"\\newcommand\{\\(fwVersion|fwCommit|fwDate)\}\{([^}]*)\}"
)

# \item[Calculator firmware] c43/c47 00.109.04.00b0 (commit \texttt{057b62fc06})
_PROV_RE = re.compile(
    r"\\item\[Calculator firmware\]\s*c43/c47\s+(?P<version>\S+)"
    r".*?\\texttt\{(?P<commit>[0-9a-f]+)\}",
    re.DOTALL,
)

_MIN_SHA = 7


def _git(repo: Path, *args: str) -> str:
    """Run git in `repo`, returning stripped stdout or "" on any failure."""
    try:
        r = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True, text=True, check=False, timeout=10,
        )
    except (subprocess.SubprocessError, OSError):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def read_stamp(path: Path) -> dict[str, str]:
    """Parse the three macros out of tex/firmware.tex."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"SETUP  cannot read {path}: {exc}", file=sys.stderr)
        raise SystemExit(2)
    found = {m.group(1): m.group(2).strip() for m in _MACRO_RE.finditer(text)}
    missing = sorted({"fwVersion", "fwCommit", "fwDate"} - found.keys())
    if missing:
        # Kept off the f-string expression: a backslash inside one is a
        # syntax error before Python 3.12.
        names = ", ".join("\\" + m for m in missing)
        print(f"SETUP  {path} defines no {names}", file=sys.stderr)
        raise SystemExit(2)
    return found


def from_refdb47(refdb: Path) -> tuple[dict[str, str], list[str]] | None:
    """(truth, notes) from db_meta + dep/c47, or None if unavailable."""
    db = refdb / "db" / "refdb47.sqlite"
    if not db.exists():
        return None
    try:
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        row = conn.execute(
            "SELECT c47_commit, c47_describe FROM db_meta WHERE id = 1"
        ).fetchone()
        conn.close()
    except sqlite3.Error:
        return None
    if not row or not row[0]:
        return None

    commit, describe = row[0], (row[1] or "")
    notes: list[str] = []

    # Date the *ingested* commit, not whatever the submodule points at
    # now -- `git show -s` resolves the object even after a checkout move,
    # as long as it is still in the object store.
    sub = refdb / "dep" / "c47"
    date = _git(sub, "show", "-s", "--format=%cd", "--date=short", commit)
    if not date:
        notes.append(
            f"could not date {commit[:10]} in {sub} — \\fwDate not checked"
        )

    head = _git(sub, "rev-parse", "HEAD")
    if head and head != commit:
        notes.append(
            f"RefDB47 ingested {commit[:10]} but dep/c47 now points at "
            f"{head[:10]} — RefDB47 wants a re-ingest (not a stamp problem)"
        )

    return {
        "fwVersion": describe or commit[:10],
        "fwCommit": commit,
        "fwDate": date,
    }, notes


def from_provenance(path: Path) -> tuple[dict[str, str], list[str]] | None:
    """(truth, notes) from the generated snippet, or None if unavailable."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    m = _PROV_RE.search(text)
    if not m:
        return None
    return (
        {
            "fwVersion": m.group("version").replace("\\", ""),
            "fwCommit": m.group("commit"),
            "fwDate": "",
        },
        [f"{path} carries no firmware date — \\fwDate not checked"],
    )


def sha_matches(stamp: str, truth: str) -> bool:
    """Prefix comparison — the two sources abbreviate to different lengths."""
    n = min(len(stamp), len(truth))
    return n >= _MIN_SHA and stamp[:n].lower() == truth[:n].lower()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stamp", default="tex/firmware.tex")
    ap.add_argument("--refdb47-dir", default="../../../raprism--refdb47")
    ap.add_argument("--provenance", default="input/provenance.tex")
    args = ap.parse_args(argv)

    stamp = read_stamp(Path(args.stamp))

    source = from_refdb47(Path(args.refdb47_dir).resolve())
    origin = "RefDB47 db_meta + dep/c47"
    if source is None:
        source = from_provenance(Path(args.provenance))
        origin = args.provenance
    if source is None:
        print(
            "SETUP  no firmware source available.\n"
            f"       Tried RefDB47 at {args.refdb47_dir} (needs "
            "db/refdb47.sqlite) and\n"
            f"       {args.provenance} (written by `make refdb47-data`).\n"
            "       The PDF still builds — tex/firmware.tex is tracked and "
            "self-sufficient;\n"
            "       only this cross-check needs RefDB47.",
            file=sys.stderr,
        )
        return 2

    truth, notes = source
    bad = []

    if truth["fwVersion"] and stamp["fwVersion"] != truth["fwVersion"]:
        bad.append(("fwVersion", stamp["fwVersion"], truth["fwVersion"]))
    if truth["fwCommit"] and not sha_matches(stamp["fwCommit"], truth["fwCommit"]):
        bad.append(("fwCommit", stamp["fwCommit"], truth["fwCommit"][:10]))
    if truth["fwDate"] and stamp["fwDate"] != truth["fwDate"]:
        bad.append(("fwDate", stamp["fwDate"], truth["fwDate"]))

    for note in notes:
        print(f"INFO   {note}")

    for macro, got, want in bad:
        print(f"STALE  \\{macro} is {got!r}, RefDB47 says {want!r}")

    checked = sum(1 for k in ("fwVersion", "fwCommit", "fwDate") if truth[k])
    print(
        f"STATS  checked {checked}/3 macros in {args.stamp} against {origin}, "
        f"{len(bad)} stale"
    )

    if bad:
        # Findings go to stdout, the hint to stderr; without this flush the
        # two streams interleave and the hint prints above what it explains.
        sys.stdout.flush()
        print(
            f"\nFix {args.stamp} and rebuild — page 2 and the Credits chapter "
            "both\nname the firmware from it, so a stale stamp misidentifies "
            "the release.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
