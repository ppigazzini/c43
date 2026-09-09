"""TSV reader for input/refdb47/*.utf8.tsv.

Thin csv.DictReader wrapper that opens a TSV file by short name
(e.g. ``read_tsv("keyboard")`` → ``input/refdb47/keyboard.utf8.tsv``)
and yields row dicts. Centralises the path convention so individual
tools (refdb47-emit-tex.py, future emitters) don't reinvent it.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path
from typing import Iterator

_DEFAULT_DIR = Path("input/refdb47")


def tsv_path(name: str, *, base_dir: Path | None = None) -> Path:
    """Resolve `<base_dir>/<name>.utf8.tsv`."""
    return (base_dir or _DEFAULT_DIR) / f"{name}.utf8.tsv"


def read_tsv(name: str, *, base_dir: Path | None = None) -> Iterator[dict[str, str]]:
    """Yield row dicts from `input/refdb47/<name>.utf8.tsv`.

    Exits with status 2 (setup error) if the file is missing — the
    canonical CLI convention for tools that depend on the refdb47
    cache. Caller prints the run-this-first hint.
    """
    path = tsv_path(name, base_dir=base_dir)
    if not path.exists():
        print(
            f"ERROR: {path} not found — run 'make refdb47-data' first "
            f"(or pass --refresh)",
            file=sys.stderr,
        )
        sys.exit(2)
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        yield from reader
