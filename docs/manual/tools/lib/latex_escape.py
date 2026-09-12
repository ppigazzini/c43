"""LaTeX-escape free-form text destined for tabular/text contexts.

Intentionally minimal: we only escape the characters that would
otherwise break the LaTeX parser or change the rendered output in
the manual's prose/table cells. Math-mode contexts are out of scope —
the caller is expected to wrap math expressions in $…$ themselves.
"""

from __future__ import annotations

# Order matters: backslash MUST be replaced first or the later
# substitutions (which themselves introduce backslashes) get
# double-escaped.
_REPLACEMENTS: list[tuple[str, str]] = [
    ("\\", r"\textbackslash{}"),
    ("&", r"\&"),
    ("%", r"\%"),
    ("$", r"\$"),
    ("#", r"\#"),
    ("_", r"\_"),
    ("{", r"\{"),
    ("}", r"\}"),
    ("~", r"\textasciitilde{}"),
    ("^", r"\textasciicircum{}"),
]


def escape(text: str) -> str:
    """Escape LaTeX special characters in `text`."""
    for src, dst in _REPLACEMENTS:
        text = text.replace(src, dst)
    return text
