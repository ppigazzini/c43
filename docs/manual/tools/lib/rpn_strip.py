"""Strip LaTeX wrapping from a `tex/programs/<NAME>/program.tex` file.

The .tex file is consumed both by LaTeX (via `\\rpnprogram{NAME}`
which `\\input`s it inside an `rpncode` environment) and by the
refdb47-check-programs.py driver (which feeds the stripped form to
`rejig` for translation to a `.p47` byte-code file).

LaTeX residue this strips:
  * trailing `\\\\` (and `\\\\[Npt]`) — LaTeX line break
  * `\\rpntab` — visible-indent macro (`\\hspace*{2em}`)
  * leading whitespace from indentation (handled by stripping)
  * `%`-to-end-of-line LaTeX comments (kept distinct from `#`, which
    is rejig's own comment delimiter and stays in the output)
  * `\\input` lines (just in case — usually a program.tex is leaf
    content, but be defensive)
  * the literal sequence `END` at the very end is preserved as-is
    since rejig accepts both `END` and `.END.` terminators.
"""

from __future__ import annotations

import re

_LATEX_LINEBREAK_RE = re.compile(r"\\\\(?:\[[^\]]*\])?\s*$")
_LATEX_RPNTAB_RE = re.compile(r"\\rpntab\b")
_LATEX_COMMENT_RE = re.compile(r"(?<!\\)%.*$")
_LATEX_INPUT_RE = re.compile(r"^\s*\\input\{[^}]*\}\s*$")


def strip_latex(src: str) -> str:
    """Return rejig-canonical UTF-8 with LaTeX wrapping removed."""
    out: list[str] = []
    for raw_line in src.splitlines():
        line = _LATEX_INPUT_RE.sub("", raw_line)
        line = _LATEX_COMMENT_RE.sub("", line)
        line = _LATEX_RPNTAB_RE.sub("", line)
        line = _LATEX_LINEBREAK_RE.sub("", line)
        stripped = line.strip()
        if stripped:
            out.append(stripped)
    # Trailing newline matches rejig's expectation for stdin input.
    return "\n".join(out) + "\n"
