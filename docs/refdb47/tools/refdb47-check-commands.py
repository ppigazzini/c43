#!/usr/bin/env python3
"""Cross-check `\\cmd{...}`, `\\cmdmenu{...}` and the shifted softkey
macros `\\fmkey{...}` / `\\gmkey{...}` against refdb47.

Scans the supplied `.tex` file(s) for `\\cmd{NAME}` and
`\\cmdmenu{NAME}` calls, canonicalises each NAME from LaTeX-math
markup to Unicode, and looks up the result in
`docs/refdb47/data/items.utf8.tsv`. `\\cmd` is matched
against `catalog_name` ∪ `softmenu_name` (lenient: this is the
historical behaviour and tolerates pre-migration soft menu uses still
wrapped in `\\cmd`). `\\cmdmenu` is
matched against `softmenu_name` only — treat any mismatch as either
a typo or a case where the soft menu form really is a renamed
catalog item that needs a different treatment. Unknowns are printed
with `difflib`-suggested near-matches; gaps (catalog functions never
mentioned in the prose) are reported informationally.

A name that fails an exact match is also tried against a small set of
trailing-argument shapes (`\\cmd{FIX\\,n}`, `\\cmd{D.MAX = 64}`) before
being called UNKNOWN — see `strip_arg_suffix`. A hit is reported as
ARG, not silenced, so the argument-carrying idiom stays visible
without also hiding a genuinely wrong base name inside it.

`\\menu{NAME}` and `\\menuat{NAME}{SLOT}` are also checked, against the
names menus are *displayed* under. This is a distinct namespace and
the reason the check exists:

  refdb47's `menu.name` is the firmware's **C array identifier**, taken
  from the `menu_FOO[]` arrays in softmenus.c. What the calculator
  shows on screen is a different field — the names on the matching
  `MNU_FOO` item row. **35 of the 140 menu arrays differ**: PARTS
  displays as REAL, IO as I/O, CONST as CNST, PLOTTING as PLOT, TRI as
  TRIG.

Naming a menu by its array identifier is therefore a silent error: it
points the reader at a string that appears nowhere on the machine. A
`\\menu{}` arg that is not a display name but *is* an array name is
reported as MENU-ARRAY with the display name it should have been,
rather than as a bare unknown — that is the diagnosis, not a guess.
The array-to-menu link is read from softmenus.utf8.tsv, which exports
the firmware's own `softmenu[]` registry; it is never derived from the
two identifiers, which agree by convention only (`menu_TRG` belongs to
`MNU_TRG_R47`).

A menu has **two** display names and both are accepted. The firmware
resolves an item's name under one of two priorities it names itself
(`screen.c::pickValidItemFromItems`): a softkey in an open menu takes
`itemSoftmenuName`, while CATALOG, OPENM, the program editor and the
status bar take `itemCatalogName`. Ten menus differ between the two —
MyMenu appears as `MyM` on the softkey and as `MyMenu` wherever a menu
is named — so a checker holding one column would reject a name the
reader really sees. Which spelling the manual prefers is an editorial
choice, not a firmware fact; the STATS line lists the uses so the
choice can be seen, and refdb47 answers the question instead of each
case being argued again (c43 !1878).

A trailing `.<digits>` is the manual's *menu.page* shorthand
(`\\menu{PREF.2}` = page 2 of the already-open PREF menu, defined at
01-introduction.tex:224). It is stripped and the base validated, so the
page form needs no whitelist entry while `\\menu{IO.2}` is still caught
as an array identifier.

The page number is not checked, only the base — but get it right by
hand: a page holds **18** entries (six softkeys × unshifted / f / g),
per c47 `softmenus.c` `fnOpenMenu` (`numItems > 18 * (menuPageNumber-1)`)
and the `for(y=0; y<3; y++) for(x=0; x<6; x++)` draw loop. RefDB47's
`menus.utf8.tsv` `page` column counts rows of **six**, so an item's
display page is `(page*6 + slot) / 18 + 1`, not `page + 1`. Reading that
column as a device page is what put `PREF.4` in ch.3 (53e1ba4,
2026-05-14) when `SSIZE4` is on page 2.

Exit codes:
  0  every \\cmd / \\cmdmenu / \\menu arg matched (gaps, candidates and
     arg-forms are informational, not failures)
  1  one or more args are unknown
  2  setup error (missing items.utf8.tsv, malformed args)
"""

from __future__ import annotations

import argparse
import csv
import difflib
import json
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# LaTeX-math → Unicode canonicalisation
# ---------------------------------------------------------------------------

# Greek letters, arrows, operators. Keyed by the *bare* LaTeX command
# (without the leading backslash). Built from a survey of the args
# appearing in tex/30-fnref.tex.
_LATEX_MAP: dict[str, str] = {
    # lowercase greek
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ",
    "epsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ",
    "iota": "ι", "kappa": "κ", "lambda": "λ", "mu": "μ",
    "nu": "ν", "xi": "ξ", "omicron": "ο", "pi": "π",
    "rho": "ρ", "sigma": "σ", "tau": "τ", "upsilon": "υ",
    "chi": "χ", "psi": "ψ", "omega": "ω",
    # uppercase greek
    "Alpha": "Α", "Beta": "Β", "Gamma": "Γ", "Delta": "Δ",
    "Epsilon": "Ε", "Zeta": "Ζ", "Eta": "Η", "Theta": "Θ",
    "Iota": "Ι", "Kappa": "Κ", "Lambda": "Λ", "Mu": "Μ",
    "Nu": "Ν", "Xi": "Ξ", "Omicron": "Ο", "Pi": "Π",
    "Rho": "Ρ", "Sigma": "Σ", "Tau": "Τ", "Upsilon": "Υ",
    "Phi": "Φ", "Chi": "Χ", "Psi": "Ψ", "Omega": "Ω",
    # variants. The two phis are the engine's, not a convention: under
    # unicode-math `\phi` sets U+1D719, the italic of U+03D5 ϕ (PHI
    # SYMBOL, the closed-loop form the calculator draws), and `\varphi`
    # sets U+1D711, the italic of U+03C6 φ (the cursive form). Read off
    # the built pages: AN0023's `\fmkey{E($\phi$,m)}` prints U+1D719
    # and the manual's `\cmd{E($\varphi$,m)}` prints U+03C6. refdb47
    # spells `ITM_Ephik` with U+03D5, so `\phi` is the one that matches
    # it. Mapped the other way round until 2026-09-26, which passed the
    # manual's cursive φ and refused the note's correct one.
    "phi": "ϕ",
    "varphi": "φ", "varepsilon": "ε", "vartheta": "ϑ",
    # arrows and relations
    "to": "→", "rightarrow": "→", "leftarrow": "←",
    "uparrow": "↑", "downarrow": "↓",
    "Rightarrow": "⇒", "Leftarrow": "⇐",
    "rightleftarrows": "⇄", "leftrightarrows": "⇆",
    "leftrightarrow": "↔",
    # operators
    "div": "÷", "times": "×", "pm": "±", "mp": "∓",
    "cdot": "·", "circ": "°", "neq": "≠", "le": "≤", "ge": "≥",
    "leq": "≤", "geq": "≥",
    "infty": "∞", "approx": "≈", "equiv": "≡",
    "partial": "∂", "nabla": "∇", "sqrt": "√", "sum": "∑",
    "prod": "∏", "int": "∫",
    "top": "⊤", "bot": "⊥", "perp": "⊥",
    "odot": "⊙", "angle": "∠", "parallel": "∥", "square": "□",
    # `\measuredangle` -> U+2221 MEASURED ANGLE, distinct from the plain
    # U+2220 ANGLE above. ITM_MODANG_XFN's catalog name is "XMOD∡" (the
    # measured-angle glyph), 11-mathfn.tex:508.
    "measuredangle": "∡",
    # `\dots` -> U+2026 HORIZONTAL ELLIPSIS. Confirmed against
    # items.utf8.tsv: ITM_dddIJ "… IJ", ITM_dddEL "… EL", ITM_Min
    # "… Min", ITM_Max "… Max" all use the real ellipsis character, not
    # three periods (16-programming.tex §*Shortcut menus*).
    "dots": "…",
    # `\blacktriangleleft` / `\blacktriangleright` -> U+25ED / U+25EE,
    # the distribution-menu left-tail/right-tail CDF markers (e.g.
    # ITM_BINOM "Binom◭", ITM_BINOMU "Binom◮", 12-stats.tex). Neither
    # LaTeX macro's usual glyph (◀/▶) is what firmware actually shows;
    # these are the nearest named LaTeX symbols the author had for an
    # on-device pair with no standard-Unicode-math equivalent.
    "blacktriangleleft": "◭", "blacktriangleright": "◮",
    # spacing — eaten
    ",": "", "!": "", ";": "", ":": "", "quad": " ", "qquad": "  ",
}

# `\mathbb{X}` blackboard-bold mapping — small set covering the manual's
# actual uses (complex/vector spaces).
#
# D and T are not really blackboard-bold anything; they are the
# author's nearest LaTeX approximation of two firmware-private glyphs
# that tag a value's type, verified against items.utf8.tsv:
#   ⅅ  U+2145 DOUBLE-STRUCK ITALIC CAPITAL D — the Date tag
#      (ITM_DATEQ "ⅅ?", ITM_XtoDATE "x→ⅅ") — visually is a mathbb D,
#      so `\mathbb{D}` is the right prose spelling as well as the
#      right lookup.
#   ℸ  U+2138 DALET SYMBOL — the Time tag (ITM_HMStoTM "H.MS→ℸ",
#      ITM_TIMEQ "ℸ?") — a Hebrew letter, not a mathbb T at all. The
#      manual's `\mathbb{T}` is prose shorthand for this glyph, not a
#      claim that it looks like one; recognising it here is a lookup
#      fix, not an endorsement of the spelling, in case that pairing
#      (Date "ⅅ" but Time written as though it matched) is ever worth
#      revisiting in the prose itself.
_MATHBB: dict[str, str] = {
    "C": "ℂ", "R": "ℝ", "N": "ℕ", "Z": "ℤ", "Q": "ℚ",
    "V": "𝕍", "H": "ℍ", "D": "ⅅ", "T": "ℸ",
}

# Combining diacritics applied to the following letter.
# `\bar{x}` → "x" + COMBINING MACRON (U+0304).
# `\hat{x}` → "x" + COMBINING CIRCUMFLEX (U+0302).
_COMBINING: dict[str, str] = {
    # U+0305 COMBINING OVERLINE, *not* U+0304 COMBINING MACRON. refdb47
    # renders the firmware's bar-letter glyphs (STD_x_BAR and friends)
    # with U+0305 — see refdb47's PRIVATE_UTF8_OVERRIDES — so `\bar{x}`
    # has to land on the same codepoint or every x̅/s̅/y̅ name misses.
    "bar": "̅",
    "hat": "̂",
    "tilde": "̃",
    "vec": "⃗",
    "dot": "̇",
}

# Subscript and superscript glyphs. Used when a `$\chi^2_p$`-style
# fragment is decomposable into base + sup + sub one-token-each.
_SUPER: dict[str, str] = {
    "0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴",
    "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹",
    "+": "⁺", "-": "⁻", "(": "⁽", ")": "⁾",
    "n": "ⁿ", "i": "ⁱ", "x": "ˣ", "T": "ᵀ",
}
# Firmware writes a subscript letter as one of two glyph families, and
# picks per item rather than consistently: `STD_SUB_g` decodes to ⒢
# (parenthesised block) while `STD_SUB_G` decodes to ⓖ (circled block).
# ITM_XW uses the first, ITM_XG the second.
_SUB_PAREN_A, _SUB_CIRCLED_A = 0x249C, 0x24D0


# ---------------------------------------------------------------------
# The sub/superscript tables come from refdb47, not from this file.
#
# They used to be written out by hand, and a hand-written table of 150
# entries is a table with holes in it: 80 of the firmware's
# `STD_SUB_*` / `STD_SUP_*` macros had no entry, so a name using one of
# them could not be resolved and looked like a mistake in the prose. It
# cost a wrong "correction" to the manual on 2026-09-23, where
# `\cmd{$\bm{i}_\odot$}` was flattened to `$\bm{i}\odot$` because
# `STD_SUB_SUN` was one of the 80. The macro name says SUB; the decoded
# string in items.utf8.tsv cannot, because the firmware encodes the
# subscript in the choice of codepoint. So the macro name decides, and
# it is read here rather than copied by hand.
#
# The source is `data/fonts.utf8.tsv`, refdb47's export of its
# `font_codepoint` table, which is fonts.h parsed once per firmware
# version. Reading the export rather than the firmware source also
# settles a question the source cannot answer: `rejig_canonical` says
# what a glyph looks like *inside an exported name*, and the two part
# company wherever the firmware paints one thing in a slot Unicode
# names another. STD_SUP_MINUS is stored as the roman numeral Ⅻ and
# every other export carries ⁻.
#
# The rule fonts.h follows, and the export preserves in its macro
# names: `STD_SUB_X` is the subscript form of `STD_X`, and `STD_SUP_X`
# the superscript form. A single letter or digit is its own base.
# Anything else must be listed in _GLYPH_NO_BASE with a reason, and a
# macro that is neither raises at import — a new firmware glyph fails
# loudly instead of going missing.
#
# The path is fixed rather than an option, because the tables are built
# at import and argparse has not run yet. It sits beside the five other
# tables the checkers read.
# ---------------------------------------------------------------------
_GLYPH_NO_BASE = {
    # Two characters, not one, so no single base glyph to key on.
    "10": "subscript 10, ITM_LOG10's suffix",
    "pir": "superscript πr, one glyph for two characters",
    # No full-size counterpart in fonts.h.
    "EARTH": "subscript earth, used in r⊕; fonts.h has no STD_EARTH",
    "E_OUTLINE": "subscript e outline, an unassigned Unicode slot",
    # The BOLD_ superscripts are the *real* Unicode modifier letters,
    # ˣ ᵀ ʰ ʳ ᶠ ᵍ, and items.c picks between them and the calculator
    # block per item. Both spellings reach the same name through
    # _lookup_variants, so the plain macro is the one keyed on.
    "BOLD_f": "real-Unicode variant of STD_SUP_f",
    "BOLD_g": "real-Unicode variant of STD_SUP_g",
    "BOLD_h": "real-Unicode variant of STD_SUP_h",
    "BOLD_r": "real-Unicode variant of STD_SUP_r",
    "BOLD_T": "real-Unicode variant of STD_SUP_T",
    "BOLD_x": "real-Unicode variant of STD_SUP_x",
}

_FONTS_TSV = Path(__file__).resolve().parent.parent / "data" / "fonts.utf8.tsv"


def _glyph_tables(tsv: Path) -> tuple[dict[str, str], dict[str, str]]:
    """(subscripts, superscripts), each base character -> the exported glyph.

    `fonts.utf8.tsv` is refdb47's export of `font_codepoint`, which is
    `fonts.h` parsed once per firmware version. Its `rejig_canonical`
    column is the spelling the other exports carry, and that is the one
    a name is matched against: firmware stores the superscript minus as
    the roman numeral Ⅻ and `items.utf8.tsv` says ⁻.
    """
    macros: dict[str, str] = {}
    with tsv.open(encoding="utf-8", newline="") as f:
        # `without_banner` is defined below this point and the tables are
        # built at import, so the banner filter is inline here.
        for row in csv.DictReader(
                (ln for ln in f if not ln.startswith("#")), delimiter="\t"):
            glyph = row["rejig_canonical"] or row["utf8"]
            if glyph:
                macros[row["macro"]] = glyph
    sub: dict[str, str] = {}
    sup: dict[str, str] = {}
    unresolved: list[str] = []
    for name, glyph in macros.items():
        m = re.fullmatch(r"STD_(SUB|SUP)_(.+)", name)
        if not m:
            continue
        kind, suffix = m.group(1), m.group(2)
        if len(suffix) == 1 and suffix.isalnum():
            base = suffix
        elif macros.get("STD_" + suffix):
            base = macros["STD_" + suffix]
        elif suffix in _GLYPH_NO_BASE:
            continue
        else:
            unresolved.append(name)
            continue
        (sub if kind == "SUB" else sup)[base] = glyph
    if unresolved:
        raise SystemExit(
            "fonts.utf8.tsv has sub/superscript macros with no base character\n"
            "and no entry in _GLYPH_NO_BASE: " + ", ".join(sorted(unresolved)) + "\n"
            "Add the base macro, or the macro to _GLYPH_NO_BASE with a reason.")
    # STD_SUP_BOLD_x is the real modifier letter ˣ where STD_SUP_x is the
    # calculator block ⒙, and items.c picks per item. The bold one is what
    # an author writes, so it wins; the other is tried by _lookup_variants.
    bold = {m.group(1): g for n, g in macros.items()
            if (m := re.fullmatch(r"STD_SUP_BOLD_(.)", n))}
    return sub, {**sup, **{b: g for b, g in bold.items() if b in sup}}, sup


_SUB, _SUPER, _SUP_PLAIN = _glyph_tables(_FONTS_TSV)
# Parentheses have no STD_SUP_ macro; the manual writes them and refdb47
# exports the real Unicode forms.
_SUPER.setdefault("(", "⁽")
_SUPER.setdefault(")", "⁾")
_SUP_FIRMWARE = {_SUPER[b]: _SUP_PLAIN[b] for b in _SUP_PLAIN
                 if b in _SUPER and _SUPER[b] != _SUP_PLAIN[b]}
_SUP_UNICODE = {v: k for k, v in _SUP_FIRMWARE.items()}

# Character classes for the single-character sub/superscript passes,
# built from the tables so a new firmware glyph is matched the moment
# fonts.h names it.
_SUB_CLASS = "[" + re.escape("".join(sorted(_SUB))) + "]"
_SUPER_CLASS = "[" + re.escape("".join(sorted(_SUPER))) + "]"

# The imaginary unit is its own glyph, STD_op_i and STD_op_j in fonts.h,
# decoding to ⅈ and ⅉ. An author types the ASCII letter, and the
# firmware name carries the double-struck italic one: ITM_op_j_pol is
# `ⅈ⊚`. Two letters, so they are listed rather than derived.
_IMAGINARY_UNIT = {"i": "ⅈ", "j": "ⅉ", "ⅈ": "i", "ⅉ": "j"}

# Sentinels standing in for `\_` and `\^` while the sub/superscript
# passes run. Non-characters, so they cannot collide with a real name.
_LITERAL_UNDERSCORE = "﷐"
_LITERAL_CARET = "﷑"


# Locates the macro and its opening brace only; the argument itself is
# read by a balanced-brace scan (`_read_braced`). Args nest two deep in
# practice — `\cmd{$\bar{x}_{\mathrm{rms}}$}` — and the previous
# fixed-depth pattern truncated those mid-token, reporting UNRESOLVED
# against LaTeX that was in fact well-formed.
# Longest alternative first: `cmdmenu` would otherwise capture the
# `\cmdmenu` prefix of `\cmdmenus` and the trailing s would be left to
# be read as text. Same for the `i` (index-key) forms.
# `menuat` before `menu`, same longest-first rule. `\menuimage` and
# friends are NOT swept up: the pattern requires the brace immediately
# after the macro name, and `\menuimage{` has an `i` there.
_CMD_OPEN_RE = re.compile(
    r"\\(cmdmenui|cmdmenus|cmdmenu|cmdi|cmds|cmd"
    r"|mcmdi|mcmds|mcmd"
    r"|mmenuatfi|mmenuatfs|mmenuatf|mmenuatgi|mmenuatgs|mmenuatg"
    r"|mmenuati|mmenuats|mmenuat|mmenui|mmenus|mmenu"
    r"|lmenui|lmenus|lmenu"
    r"|fmenui|fmenus|fmenu|gmenui|gmenus|gmenu"
    r"|menuati|menuats|menuat|menui|menus|menu"
    r"|frmenu|grmenu|rmenu|fmkey|gmkey|flag|vr|mfam"
    r"|rbcmd|srbcmd|scmd|ccmd|cbflag|rbflag|mflag)(\*?)(\[[^]\n]*\])?\{"
)

# Drawing variants of the naming macros, from c47glyphs.sty and
# c47names.sty: a softkey with a radio button (\rbcmd, \srbcmd), with
# a subscript argument (\scmd), with a catalog suffix (\ccmd), and a
# flag drawn as a softkey (\mflag, \cbflag, \rbflag). Each names what
# the macro it wraps names, so it is checked in that macro's namespace.
# \ccmd prints the name a catalog lists, the catalog name.
_ALIAS_MACROS = {
    "rbcmd": "mcmd", "srbcmd": "mcmd", "scmd": "mcmd", "ccmd": "cmd",
    "mflag": "flag", "cbflag": "flag", "rbflag": "flag",
}

# `\fmkey{U.P}` / `\gmkey{REGR}` name a softkey on the f- or g-shifted
# row: "press f, then the key under this label". The label is the one
# the display prints, so the argument belongs to the same namespace
# `\cmdmenu{}` is checked against -- softmenu_name, not catalog_name --
# and these two are validated exactly as `\cmdmenu` is. What differs is
# only which shift row you arrive on, which is not a naming question.
#
# `\lkey{}` is deliberately NOT here: its argument is a physical key
# legend, so refdb47-check-keys.py owns it.
_SHIFTED_MENU_MACROS = frozenset({"fmkey", "gmkey", "frmenu", "grmenu"})

# Macros whose argument names a *menu* rather than a command, and so is
# looked up in the display-name namespace (see the module docstring).
# `\menu{NAME}{SLOT}` and `\menuat{NAME}{SLOT}` both carry the name
# first; the trailing slot group is deliberately NOT consumed, so a
# `\cmd{}` nested inside it still gets checked on the next pass.
# `\lmenu{}` is NOT here. It names a softkey that opens a menu, and
# the firmware gives that key an item of its own rather than an MNU_
# row: CFLG is ITM_CFG and REGS is ITM_RBR, so the name lives in the
# softkey namespace `\cmdmenu` is checked against, not among the
# display names of menus.
_MENU_MACROS = frozenset({"menu", "menuat", "rmenu",
                         "mmenu", "mmenuat", "mmenuatf", "mmenuatg", "lmenu",
                         "fmenu", "gmenu"})

# `\flag{X}` names a flag, or a setting a flag backs, as the machine
# shows it. Its namespace is neither of the two above: the names come
# from the item rows the firmware reaches a flag through, which is
# fnGetSystemFlag for a system flag (the SFL_ items, CAT_SYFL),
# SetSetting and fnFlipFlag for one the user toggles by name, and
# fnLongPressSwitches for the shift-cycle choices. flags.utf8.tsv adds
# the lettered flags, which no item names.
#
# `\ann{}` is deliberately NOT here. An annunciator is what the status
# bar paints, not an item: BEG, rad and the printer glyph name nothing
# in items.c, so checking them against this namespace would report the
# whole status-bar chapter.
_FLAG_MACROS = frozenset({"flag"})

# `\mfam{PER.}` names a softkey label as the label of a whole family, the
# commands that share it (IPER., FPER. and RPER.). Its argument has to be
# such a label: one no command has as its catalog name and more than one
# command shows on a softkey. Anything else names one command, and takes
# that command's macro.
_FAMILY_MACROS = frozenset({"mfam"})
_FLAG_FN_POINTERS = frozenset({
    "fnGetSystemFlag", "SetSetting", "fnFlipFlag", "fnLongPressSwitches",
})

# The manual's "menu.page" shorthand: a menu display name, a dot, and a
# page number *within* that already-open menu. Documented at
# 01-introduction.tex:224 (*Menu-reference notation*) — `\menu{PREF}{F1}`
# names the key action that opens the menu, `\menu{PREF.2}{F1}` points at
# page 2 of it (18 entries per page — see the module docstring). The
# suffix is stripped and the base validated, so the page form needs no
# whitelist entry and an array identifier wearing one (`\menu{IO.2}`) is
# still reported as MENU-ARRAY rather than passing.
# `.+` is greedy on purpose: `α.FN.1` has to reduce to `α.FN`, not `α`.
_MENU_PAGE_RE = re.compile(r"^(?P<base>.+)\.(?P<page>\d+)$")



def without_banner(lines):
    """Yield a RefDB47 TSV's lines with its leading ``#`` licence block gone.

    Every file the exporter writes opens with a `#` block naming the
    licence of its columns: GPL-3.0-only for everything parsed from the
    firmware, GFDL-1.3-or-later for `doc_curated`. RJvM asked for the
    statement to sit in each file rather than in a LICENSE beside them,
    so it cannot be separated from the data, and the cost is this skip.

    Only the leading block goes. A `#` further down is data.
    """
    it = iter(lines)
    for line in it:
        if not line.startswith("#"):
            yield line
            break
    yield from it

def strip_menu_page(canonical: str) -> tuple[str, str | None]:
    """Split a `NAME.PAGE` menu reference into ``(base, page)``.

    Returns ``(canonical, None)`` when there is no page suffix, so the
    caller can use the first element unconditionally.
    """
    m = _MENU_PAGE_RE.match(canonical)
    if m is None:
        return canonical, None
    return m.group("base"), m.group("page")

# `\cmdi{KEY}{NAME}` / `\cmdmenui{KEY}{NAME}` / `\menui{KEY}{NAME}` /
# `\menuati{KEY}{NAME}{SLOT}` carry a makeindex sort key in the FIRST
# group and the command or menu name in the second (see the macro
# comments in tex/C47_R47_calc.tex). Only the name is a name, so the
# key group is read and dropped, and the call is reported under the
# base macro — `\cmdi` is checked exactly as `\cmd` is, `\menuati`
# exactly as `\menuat` is. `\menuati`'s third group is the softkey
# slot, which `\menuat` does not check either.
# The `s` forms are the same shape with a different purpose: their first
# group is a sort key that makes a name with a special character file
# next to its plain sibling, rather than one that files it at all. Same
# arity, same second group, so they are read the same way.
_INDEX_KEY_MACROS = {
    "cmdi": "cmd",
    "cmdmenui": "cmdmenu",
    "menui": "menu",
    "menuati": "menuat",
    "cmds": "cmd",
    "cmdmenus": "cmdmenu",
    "menus": "menu",
    "menuats": "menuat",
    "mcmdi": "mcmd",
    "mcmds": "mcmd",
    "mmenui": "mmenu",
    "mmenus": "mmenu",
    "mmenuati": "mmenuat",
    "mmenuats": "mmenuat",
    "mmenuatfi": "mmenuat",
    "mmenuatfs": "mmenuat",
    "mmenuatgi": "mmenuat",
    "mmenuatgs": "mmenuat",
    "lmenui": "lmenu",
    "lmenus": "lmenu",
    "fmenui": "fmenu",
    "fmenus": "fmenu",
    "gmenui": "gmenu",
    "gmenus": "gmenu",
}


def _read_braced(s: str, open_idx: int) -> tuple[str, int] | None:
    """Read the `{...}` group at ``open_idx``, honouring nesting.

    Returns ``(body, index_just_past_the_closing_brace)``, or ``None``
    when the braces don't balance before the string ends — an argument
    wrapped across source lines, which is reported rather than guessed.
    """
    depth = 0
    for i in range(open_idx, len(s)):
        c = s[i]
        escaped = i > 0 and s[i - 1] == "\\"
        if c == "{" and not escaped:
            depth += 1
        elif c == "}" and not escaped:
            depth -= 1
            if depth == 0:
                return s[open_idx + 1 : i], i + 1
    return None


def _canon_math_atom(atom: str) -> str:
    """Map `^X` / `_X` / `\\name` / `$` inside one math chunk."""
    # Handle `\(...\)` math-mode delimiters by stripping them; the
    # contents will be canonicalised as math-mode code below.
    atom = atom.replace(r"\(", "").replace(r"\)", "")
    # `~` is LaTeX's non-breaking-space character — it types as a real
    # interword space, unlike the `\,`-family spacing macros stripped
    # below (which type as *no* space). Firmware names that contain a
    # literal space (e.g. ITM_USER_R47f_g "f g", ITM_USER_R47fg_bk
    # "_f^g ▢") are sometimes written with `~` in the manual to prevent
    # an awkward line break, so it must canonicalise to " ", not be
    # dropped — 18-userassign.tex:273-274.
    atom = atom.replace("~", " ")
    # LaTeX spacing macros are pure typesetting — they carry no part of
    # the command's name, so drop them before anything else looks at the
    # string. Without this, `\cmd{$\mathrm{e}^x\!-\!1$}` kept its `\!`
    # and was reported UNRESOLVED.
    atom = re.sub(r"\\[,!;:>]|\\ (?=\S)|\\quad\b|\\qquad\b", "", atom)
    # \mathbb{X}: lookup; \mathrm{X} / \textit{X}: pass through. Both
    # are pure typesetting in this context — `\textit{angle}` in e.g.
    # `\cmd{$\Rightarrow$\textit{angle}}` names a *family* of verbs
    # (⇒DEG, ⇒RAD, ⇒GRAD, …), not one firmware name, so passing it
    # through turns UNRESOLVED into a real UNKNOWN ("⇒angle") that a
    # human decides whether to whitelist — the point of this table is
    # to stop hiding genuine mismatches, not to also silence this one.
    def sub_mathbb(m: re.Match[str]) -> str:
        return _MATHBB.get(m.group(1), m.group(0))
    atom = re.sub(r"\\mathbb\{([A-Za-z])\}", sub_mathbb, atom)
    # `_\mathrm{max}` / `^\mathrm{max}` first, *before* the generic
    # \mathrm unwrap below strips the braces along with the command:
    # x$_\mathrm{max}$ (12-stats.tex) needs to reach the braced-multi
    # sub/superscript pass as `_{max}`, not fall through to the
    # single-char pass matching only `_m` and leaving "ax" as plain
    # trailing text. Confirmed against items.utf8.tsv: ITM_XMAX is
    # "xⓜⓐⓧ" — every letter of "max" subscripted, circled family,
    # despite "max" being lowercase (firmware's per-item, not
    # per-case, choice — see the _SUB family comment below).
    atom = re.sub(r"([_^])\\mathrm\{([^{}]+)\}", r"\1{\2}", atom)
    atom = re.sub(r"\\mathrm\{([^{}]*)\}", lambda m: m.group(1), atom)
    atom = re.sub(r"\\textit\{([^{}]*)\}", lambda m: m.group(1), atom)
    # \bm{i} is the imaginary unit set bold, a weight rather than a
    # different character, so the body is what names the item.
    atom = re.sub(r"\\bm\{([^{}]*)\}", lambda m: m.group(1), atom)
    # Combining diacritics: \bar{x} → x̄, \hat{x} → x̂
    def sub_combining(m: re.Match[str]) -> str:
        name, body = m.group(1), m.group(2)
        if name in _COMBINING:
            return body + _COMBINING[name]
        return m.group(0)
    atom = re.sub(r"\\(bar|hat|tilde|vec|dot)\{([^{}]*)\}", sub_combining, atom)
    # \sqrt[n]{body} — the optional-arg root index sits *before* the
    # brace \sqrt{} itself would consume, so the generic \name{} pass
    # below never reaches it (it leaves "[3]{x}" stranded after "√").
    # Firmware has three fixed root verbs: ITM_SQUAREROOTX "√Ϳ",
    # ITM_CUBEROOT "∛Ϳ", ITM_XTHROOT "∜Ȳ" (Ϳ/Ȳ are its private
    # radicand/index-placeholder glyphs — see the encoding-artifact note
    # in cmd-ignore.txt). "3" selects cube root; any other index (a
    # variable like "y") selects the general xth-root glyph.
    def sub_root(m: re.Match[str]) -> str:
        idx, body = m.group(1), m.group(2)
        return ("∛" if idx == "3" else "∜") + body
    atom = re.sub(r"\\sqrt\[([^\[\]]+)\]\{([^{}]*)\}", sub_root, atom)
    # Bare \sqrt{body} (no root-index bracket) — same reasoning, just
    # without the index argument.
    atom = re.sub(r"\\sqrt\{([^{}]*)\}", lambda m: "√" + m.group(1), atom)
    # \textsubscript{body} / \textsuperscript{body} — rewrite to the `_{}`
    # and `^{}` forms the sub/sup passes below already handle char by char,
    # rather than teaching those passes a second syntax. They keep their own
    # "only if every character maps" guard, so an unmappable body still
    # surfaces as a mismatch instead of being silently half-translated.
    # Seen in c43's AN0033, which writes R\textsubscript{Xnn}$\rightarrow$V
    # for the item refdb47 calls Rⓧ⒩⒩→V.
    atom = re.sub(r"\\textsubscript\{([^{}]*)\}", lambda m: "_{" + m.group(1) + "}", atom)
    atom = re.sub(r"\\textsuperscript\{([^{}]*)\}", lambda m: "^{" + m.group(1) + "}", atom)
    # \name (with optional `{}` to terminate, e.g. \^{})
    def sub_cmd(m: re.Match[str]) -> str:
        name = m.group(1)
        if name in _LATEX_MAP:
            return _LATEX_MAP[name]
        # `\_` and `\^` are *literal* characters, not sub/superscript
        # markers — firmware names really do contain them (TRG_C47,
        # SIM_EQ, 'γ_Brent'). Park them on sentinels so the sub/sup
        # passes below cannot claim them, and restore at the end.
        # Without this, `TRG\_C47` became `TRGⓒ47` as soon as upper-case
        # subscripts were mapped.
        if name == "_":
            return _LITERAL_UNDERSCORE
        if name == "^":
            return _LITERAL_CARET
        # \^{} → ^ (literal caret via `\^{}` idiom)
        if name in ("%", "#", "&", "$", "{", "}"):
            return name
        return m.group(0)
    # The trailing `(?:\{\})?` only ever matches a *paired, empty*
    # brace group (the `\^{}` idiom above). It used to be two
    # independently optional single chars, `\{?\}?`, which silently
    # absorbed just the opening brace of a non-empty argument and left
    # the closing brace stranded as literal text — `\sqrt{x}` canonicalised
    # to "√x}" instead of "√x". Confirmed via direct canonicalise() probing,
    # 20-equations.tex:97/98.
    out = re.sub(r"\\(\^|\_|[A-Za-z]+|[%#&\$\{\}])(?:\{\})?", sub_cmd, atom)
    # ^X and _X — single-char arg in super/sub. The character class is
    # the table's own keys, not a fixed [A-Za-z0-9+-()]: firmware has a
    # subscript form for ⊙ ⊕ α δ μ π and more, and a fixed class made
    # `$\bm{i}_\odot$` look like a name the firmware does not have.
    def sub_sup_single(m: re.Match[str]) -> str:
        ch = m.group(1)
        return _SUPER.get(ch, m.group(0))
    out = re.sub(r"\^(" + _SUPER_CLASS + r")", sub_sup_single, out)
    def sub_sub_single(m: re.Match[str]) -> str:
        ch = m.group(1)
        return _SUB.get(ch, m.group(0))
    out = re.sub(r"_(" + _SUB_CLASS + r")", sub_sub_single, out)
    # ^{XYZ} and _{XYZ} — char-by-char super/sub if every char has a mapping
    def sub_sup_multi(m: re.Match[str]) -> str:
        body = m.group(1)
        mapped = [_SUPER.get(c) for c in body]
        if all(c is not None for c in mapped):
            return "".join(mapped)  # type: ignore[arg-type]
        return m.group(0)
    out = re.sub(r"\^\{([^{}]+)\}", sub_sup_multi, out)
    def sub_sub_multi(m: re.Match[str]) -> str:
        body = m.group(1)
        mapped = [_SUB.get(c) for c in body]
        if all(c is not None for c in mapped):
            return "".join(mapped)  # type: ignore[arg-type]
        return m.group(0)
    out = re.sub(r"_\{([^{}]+)\}", sub_sub_multi, out)
    # A caret in front of an already-translated symbol (`^\top` became
    # `^⊤` above). The firmware writes such superscripted operators as
    # the bare glyph — `[M]⊤`, not `[M]^⊤` — so drop the marker. Only
    # non-ASCII targets qualify: `^x` stays put for _SUPER to handle, and
    # an unmapped ASCII superscript should still surface as a mismatch.
    out = re.sub(r"\^([^\x00-\x7F])", r"\1", out)
    return out.replace(_LITERAL_UNDERSCORE, "_").replace(_LITERAL_CARET, "^")


# A single canonical form can't match both subscript families (see
# _SUB_PAREN_A above), so the lookup tries the alternate spelling rather
# than forcing the LaTeX to encode firmware's per-item choice.
# Typographic spaces are not part of a command's identity. The LaTeX
# side loses them already (`\,` is stripped as a spacing macro, which it
# must be so `|\,M\,|` reduces to `|M|`), but firmware carries real ones
# — ITM_CPXtoV uses U+2006 SIX-PER-EM SPACE, the four ITM_INP_DEF_*
# items (`i LI`, `i ℝ`, …, 04-numentry.tex §*Default input type*) use
# U+2004 THREE-PER-EM SPACE. Fold them out of both sides rather than
# making the manual encode an invisible codepoint.
_THIN_SPACES = "\u2004\u2006\u2009\u200a\u202f\u2005"


def _strip_thin_spaces(s: str) -> str:
    return s.translate({ord(c): None for c in _THIN_SPACES})


_norm_cache: dict[int, set[str]] = {}


def _norm_index(names: set[str]) -> set[str]:
    """Thin-space-stripped view of ``names``, built once per set."""
    key = id(names)
    if key not in _norm_cache:
        _norm_cache[key] = {_strip_thin_spaces(n) for n in names}
    return _norm_cache[key]


def _lookup_variants(canonical: str) -> list[str]:
    """Return the forms worth testing against the known-name sets.

    Always includes ``canonical`` itself, first.
    """
    out = [canonical, _strip_thin_spaces(canonical)]
    swapped = []
    for ch in canonical:
        cp = ord(ch)
        if _SUB_PAREN_A <= cp < _SUB_PAREN_A + 26:
            swapped.append(chr(cp - _SUB_PAREN_A + _SUB_CIRCLED_A))
        elif _SUB_CIRCLED_A <= cp < _SUB_CIRCLED_A + 26:
            swapped.append(chr(cp - _SUB_CIRCLED_A + _SUB_PAREN_A))
        elif ch in _SUP_FIRMWARE:
            swapped.append(_SUP_FIRMWARE[ch])
        elif ch in _SUP_UNICODE:
            swapped.append(_SUP_UNICODE[ch])
        elif ch in _IMAGINARY_UNIT:
            swapped.append(_IMAGINARY_UNIT[ch])
        else:
            swapped.append(ch)
    alt = "".join(swapped)
    if alt != canonical:
        out.append(alt)
    return out


# ~150 firmware conversion verbs truncate their own soft menu name to
# `SOURCE→` — items.utf8.tsv: `HR→` (ITM_HRtoHMS), `HMS→` (ITM_HMStoHR),
# `in→`, `km/h→`, `eV/kⓑ→`, and so on — because the real destination
# depends on which menu page is open (`in→` alone serves cm, mm, ft, …).
# Cross-verified: 06-tagging.tex spells the same two Misc: verbs
# 04-numentry.tex describes as `\cmd{HR$\to$HMS}` / `HMS$\to$HR` —
# matching firmware exactly — while 04-numentry.tex had drifted to
# `H$\to$HMS` / `HMS$\to$H` (fixed in prose, not here). Writing the
# destination back in is the reasonable, common thing an author does
# with a truncated name; this recognises it as the same name, not a
# new one, so it is a silent match like the subscript-family swap
# above — there is nothing here worth flagging to a human.
def _matches_truncated_arrow_name(canonical: str, target: set[str]) -> bool:
    idx = canonical.find("→")
    while idx != -1:
        # idx == 0 means there is no SOURCE before the arrow — that is
        # not a truncated conversion name, it is the bare indirection
        # glyph (ITM_INDIRECTION "→") with something appended, e.g.
        # `\cmd{$\to$UNIT}` (18-userassign.tex:207/219, a user-authored
        # program label in a worked example, not a firmware verb).
        # Matching that silently hid a real UNKNOWN.
        if idx > 0:
            candidate = canonical[: idx + 1]
            if candidate != canonical and candidate in target:
                return True
        idx = canonical.find("→", idx + 1)
    return False


# Some firmware glyphs are a single codepoint standing for a whole
# sub/superscript cluster — the y-over-x marker on Draw / cpxSlv /
# realSlv / ∫, and the f-over-g marker on HOME / MyMenu. refdb47 exports
# them as the literal ASCII cluster rejig uses (`Draw_y^x`, `HOME_f^g`),
# because no single Unicode character carries the meaning.
#
# Authors reasonably write them as real sub/superscripts, and two
# spellings are already in the manual. Translate the idiom here so the
# prose can stay typeset rather than being forced to `Draw\_y\^{}x`.
#
# The replacement goes in on the sentinels, not as bare `_y^x`: the
# sub/superscript passes would otherwise eat it right back and turn it
# into `⒴ˣ`.
def _literal(cluster: str) -> str:
    return (cluster.replace("_", _LITERAL_UNDERSCORE)
                   .replace("^", _LITERAL_CARET))


_CLUSTERS: dict[str, str] = {
    idiom: _literal(literal)
    for idiom, literal in {
        r"\(_\mathrm{y}^\mathrm{x}\)": "_y^x",
        r"\(^\mathrm{x}_\mathrm{y}\)": "_y^x",
        r"$^x_y$": "_y^x",
        r"$_y^x$": "_y^x",
        r"$^{x}_{y}$": "_y^x",
        # \int\textsubscript{y}\textsuperscript{x} -- 20-equations.tex
        # (:301, :329), the same y-over-x stack-argument marker as the
        # forms above, just typeset via \textsubscript/\textsuperscript
        # instead of math-mode sub/superscripts.
        r"\textsubscript{y}\textsuperscript{x}": "_y^x",
        r"\(_\mathrm{f}^\mathrm{g}\)": "_f^g",
        r"$^g_f$": "_f^g",
        r"$_f^g$": "_f^g",
        # \bsmash is the manual's own stand-in macro for that same
        # f-over-g marker (C47_R47_calc.tex, \Updownarrow), written
        # both bare and wrapped in math mode: `\flag{HOME\bsmash}`
        # in ch. 26/28/29, `\flag{HOME$\bsmash$}` in ch. 18. One
        # entry covers both, since the `$` pair around a sentinel
        # cluster reduces to nothing.
        r"\bsmash": "_f^g",
    }.items()
}


def _expand_clusters(arg: str) -> str:
    """Replace stacked-cluster idioms with the literal firmware form."""
    for idiom, literal in _CLUSTERS.items():
        arg = arg.replace(idiom, literal)
    return arg


# A soft menu command that takes a numeric argument is written with the
# argument as a subscript -- `\mcmd{DMX$_n$}` for the family and
# `\mcmdi{DMX$_n$}{DMX$_\mathrm{64}$}` for one setting of it. The
# firmware knows the stem, `DMX`, and nothing with a subscript, so the
# subscript is dropped before the name is looked up (c43 !1906,
# be-philippe). Only a trailing one goes: a subscript inside a name,
# such as `x$_\mathrm{sum}$`, is part of what the display prints.
_SUBSCRIPT_TAIL_RE = re.compile(r"\$_(?:\{[^{}]*\}|\\mathrm\{[^{}]*\}|[A-Za-z0-9])\$\s*$")


def strip_subscript(arg: str) -> tuple[str, bool]:
    """``(arg without a trailing subscript, whether one was dropped)``."""
    stripped = _SUBSCRIPT_TAIL_RE.sub("", arg)
    return stripped, stripped != arg


_KEYS_STY = Path(__file__).resolve().parents[2] / "styles" / "c47keys.sty"


def _kl_macros(sty: Path, fonts: Path) -> dict[str, str]:
    """The \\kl... macros of c47keys.sty as name -> the exported spelling.

    The macros hold the font's own code points, the plain decode of the
    two firmware bytes (U+0381 for STD_v_BAR); fonts.utf8.tsv gives the
    spelling the other exports carry for each (v̅)."""
    export: dict[str, str] = {}
    if fonts.exists():
        with fonts.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(
                    (ln for ln in f if not ln.startswith("#")), delimiter="\t"):
                hx, glyph = row["bytes_hex"], row["rejig_canonical"] or row["utf8"]
                if len(hx) == 4 and glyph:
                    raw = chr(((int(hx[:2], 16) & 0x7F) << 8) | int(hx[2:], 16))
                    if raw != glyph:
                        export[raw] = glyph
    out: dict[str, str] = {}
    if sty.exists():
        for m in re.finditer(r"\\newcommand\{\\(kl\w+)\}\{([^{}]*)\}",
                             sty.read_text(encoding="utf-8")):
            out[m.group(1)] = "".join(export.get(c, c) for c in m.group(2))
    return out


_KL_MACROS = _kl_macros(_KEYS_STY, _FONTS_TSV)
_KL_RE = re.compile(r"\\(kl[A-Za-z]+)(?:\{\})?")

_GLYPHS_STY = Path(__file__).resolve().parents[2] / "styles" / "c47glyphs.sty"


def glyph_shorthands(sty: Path, fonts: Path) -> dict[str, str]:
    """The shorthand macros of c47glyphs.sty as name -> the exported spelling.

    `\\swap` is ⇄, `\\ii` is ⅈ in text, `\\X` is the register name X: a
    macro whose body is plain text, `\\unicodeOrMath{text}{maths}` or
    `\\regs{name}`. Anything else is not a shorthand and is left alone.
    The text goes through the same export spelling as the \\kl macros, so
    `\\squared`, U+2162 in the calculator font, is the ² refdb47 exports."""
    export: dict[str, str] = {}
    subscript: dict[str, str] = {}
    if fonts.exists():
        with fonts.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(
                    (ln for ln in f if not ln.startswith("#")), delimiter="\t"):
                hx, glyph = row["bytes_hex"], row["rejig_canonical"] or row["utf8"]
                if row["macro"].startswith("STD_SUB_") and glyph:
                    subscript[row["macro"][8:]] = glyph
                if len(hx) == 4 and glyph:
                    raw = chr(((int(hx[:2], 16) & 0x7F) << 8) | int(hx[2:], 16))
                    if raw != glyph:
                        export[raw] = glyph
    out: dict[str, str] = {}
    if sty.exists():
        for m in re.finditer(r"\\newcommand\{\\([A-Za-z]+)\}\{(.*)\}\s*$",
                             sty.read_text(encoding="utf-8"), re.MULTILINE):
            body = m.group(2)
            text = re.fullmatch(r"\\unicodeOrMath\{([^{}]*)\}\{.*\}", body) \
                or re.fullmatch(r"\\regs\{([^{}]*)\}", body)
            body = text.group(1) if text else body
            # \lsub{n} is the calculator's subscript glyph, so \sumn,
            # ∑\lsub{n}, is the ∑⒩ refdb47 exports.
            body = re.sub(r"\\lsub\{([^{}])\}",
                          lambda s: subscript.get(s.group(1), s.group(0)), body)
            if body and "\\" not in body and "{" not in body and "#" not in body:
                out[m.group(1)] = "".join(export.get(c, c) for c in body)
    return out


_SHORTHANDS = glyph_shorthands(_GLYPHS_STY, _FONTS_TSV)
_SHORTHAND_RE = re.compile(r"\\([A-Za-z]+)(?![A-Za-z])")


def script_glyphs(fonts: Path) -> dict[str, dict[str, str]]:
    """The characters \\supc{} and \\subc{} of c47glyphs.sty stand for.

    Each takes plain characters, \\supc{-1} for the superscript minus and
    one, and sets the calculator's own glyph for each, the STD_SUP_* or
    STD_SUB_* row of fonts.h. A name is compared in rejig's canonical
    form, so the glyph is read from that column: Ⅻ Ⅱ is the ⁻¹ of
    Σx⁻¹. Both minus signs, the ASCII one and U+2212, are the minus, as
    in the macros' own tables.
    """
    out: dict[str, dict[str, str]] = {"sup": {}, "sub": {}}
    if not fonts.exists():
        return out
    names = {"MINUS": "-", "PLUS": "+"}
    with fonts.open(encoding="utf-8") as f:
        for row in csv.DictReader((l for l in f if not l.startswith("#")),
                                  delimiter="\t"):
            m = re.fullmatch(r"STD_(SUP|SUB)_([0-9A-Za-z]|MINUS|PLUS)",
                             row["macro"])
            glyph = row["rejig_canonical"] or row["utf8"]
            if m and glyph:
                out[m.group(1).lower()][names.get(m.group(2), m.group(2))] = glyph
    for table in out.values():
        if "-" in table:
            table["−"] = table["-"]
    return out


_SCRIPTS = script_glyphs(_FONTS_TSV)
_SCRIPT_RE = re.compile(r"\\(sup|sub)c\{([^{}]*)\}")


def _expand_scripts(arg: str) -> str:
    """\\supc{-1} as ⁻¹; a character the table lacks keeps the call, so
    the name lands in UNRESOLVED rather than matching a wrong one."""
    def one(m: re.Match) -> str:
        table = _SCRIPTS[m.group(1)]
        if all(c in table for c in m.group(2)):
            return "".join(table[c] for c in m.group(2))
        return m.group(0)
    return _SCRIPT_RE.sub(one, arg)


def canonicalise(arg: str) -> tuple[str, bool]:
    """Return ``(canonical_form, fully_resolved)``.

    ``fully_resolved`` is False when the arg contained LaTeX markup
    the table couldn't translate — those land in UNRESOLVED so a
    human can extend the table.
    """
    arg = _expand_clusters(arg)
    # The \\kl... key-label macros of c47keys.sty stand for calculator
    # glyphs, \\klVECIII for v̅₃; a note writes a name with them.
    arg = _KL_RE.sub(lambda m: _KL_MACROS.get(m.group(1), m.group(0)), arg)
    # The shorthands of c47glyphs.sty, \\jj for ⅉ in CPX\\jj, likewise.
    # \\supc{} and \\subc{}, the calculator's super- and subscripts, before
    # the shorthands, which would take \\supc for a name of their own.
    arg = _expand_scripts(arg)
    arg = _SHORTHAND_RE.sub(lambda m: _SHORTHANDS.get(m.group(1), m.group(0)), arg)
    # Split on $...$ math chunks, canonicalise each chunk, join.
    parts = re.split(r"\$([^$]*)\$", arg)
    out: list[str] = []
    for i, part in enumerate(parts):
        if i % 2 == 0:
            # Text mode: handle `\#`, `\^{}` etc.
            out.append(_canon_math_atom(part))
        else:
            out.append(_canon_math_atom(part))
    canonical = "".join(out)
    # A brace group around one translated character is a typesetting
    # device, not part of the name: `\cmd{HR{\to}HMS}` writes the arrow
    # in a group so it keeps the spacing the calculator shows, rather
    # than the wider maths spacing of `$\to$`. Firmware names contain no
    # braces except the two bracket items themselves, `{` and `}`, and
    # those are single characters that this pattern cannot match.
    canonical = re.sub(r"\{([^{}])\}", r"\1", canonical)
    # ⧰ is what STD_YX decodes to by the encoding rule, and the calculator
    # font draws it as the y/x pair; refdb47 exports the pair as _y^x.
    canonical = canonical.replace("⧰", "_y^x")
    # Detect leftover backslash commands — those are unresolved.
    resolved = "\\" not in canonical and "$" not in canonical
    return canonical, resolved


# ---------------------------------------------------------------------------
# extraction
# ---------------------------------------------------------------------------


def comment_from(line: str) -> int:
    """Index of the LaTeX comment on this line, or ``len(line)``.

    A ``%`` opens a comment unless a backslash escapes it, and ``\\``
    is a line break rather than an escape, so the scan tracks the
    backslash itself. Source inside a comment is source the document
    does not typeset: a name there is reported, never failed on.
    """
    i = 0
    while i < len(line):
        c = line[i]
        if c == "\\":
            i += 2
            continue
        if c == "%":
            return i
        i += 1
    return len(line)


def extract_cmds(tex_file: Path) -> list[tuple[str, bool, str, int, bool, bool]]:
    """Return ``[(macro, starred, arg, line_number, commented, keyed), ...]``.

    ``keyed`` is true for an `i` or `s` form, whose first group names the
    index entry, so the printed name need not tell the command apart.

    ``macro`` is the bare LaTeX macro name (``cmd`` or ``cmdmenu``).
    """
    out: list[tuple[str, bool, str, int, bool, bool]] = []
    # A note's revision list names commands as they were, SIG0 or
    # ENDWHILE among them, so a name there is reported as a comment is,
    # never failed on.
    in_revisions = False
    with tex_file.open(encoding="utf-8") as f:
        for lineno, line in enumerate(f, start=1):
            if "\\begin{revisions}" in line:
                in_revisions = True
            out.extend(_scan(line, lineno, 0 if in_revisions else comment_from(line)))
            if "\\end{revisions}" in line:
                in_revisions = False
    return out


def _scan(line: str, lineno: int, cut: int) -> list[tuple[str, bool, str, int, bool, bool]]:
    """Every naming-macro call in one line."""
    out: list[tuple[str, bool, str, int, bool, bool]] = []
    pos = 0
    while (m := _CMD_OPEN_RE.search(line, pos)) is not None:
        braced = _read_braced(line, m.end() - 1)
        if braced is None:
            # Unbalanced on this line — skip past the macro name
            # so one wrapped arg can't swallow the rest of the file.
            pos = m.end()
            continue
        arg, after = braced
        macro = m.group(1)
        keyed = macro in _INDEX_KEY_MACROS
        if keyed:
            # First group was the index key; the name follows.
            second = _read_braced(line, after) if after < len(line) \
                and line[after] == "{" else None
            if second is None:
                pos = m.end()
                continue
            arg, after = second
            macro = _INDEX_KEY_MACROS[macro]
        macro = _ALIAS_MACROS.get(macro, macro)
        out.append(
            (macro, bool(m.group(2)), arg, lineno, m.start() >= cut, keyed)
        )
        optional = m.group(3)
        if optional:
            # `\vr[\cmd{RAD}]{ADM}` — the value can be a name of
            # its own, and the regex above steps over the bracket
            # group on its way to the brace. Scanning it here is
            # what keeps such a name from going unchecked.
            out.extend(
                (mac, star, a, lineno, m.start() >= cut, k)
                for mac, star, a, _, _, k in _scan(optional[1:-1], lineno, 0)
            )
        pos = after
    return out


def load_shared_labels(items_tsv: Path) -> dict[str, list[str]]:
    """Softkey label -> the catalog names of the commands that share it.

    A label is ambiguous when it is no command's catalog name and more
    than one command shows it on a softkey: NEW is EQ.NEW and M.NEW,
    COM, is ICOM, FCOM, and RCOM,. A bare `\\mcmd{NEW}` cannot tell which,
    and its index entry would mix them. The `i` form names the command,
    `\\mcmdi{EQ.NEW}{NEW}`, and a label meant for the whole family is
    `\\mfam{NEW}`, which files the page under the label and every
    member. A name that is also a catalog name, EDIT or SOLVE, names
    that command and is not listed.
    """
    rows = list(csv.DictReader(without_banner(items_tsv.open(encoding="utf-8")),
                               delimiter="\t"))
    catalog = {r["catalog_name"] for r in rows if r["catalog_name"]}
    owners: dict[str, set[str]] = {}
    for r in rows:
        if r["softmenu_name"]:
            owners.setdefault(r["softmenu_name"], set()).add(
                r["catalog_name"] or r["softmenu_name"])
    return {label: sorted(o for o in names if o != label)
            for label, names in owners.items()
            if len(names) > 1 and label not in catalog}


def load_flag_names(items_tsv: Path, flags_tsv: Path | None) -> set[str]:
    """Names the firmware shows for a flag or for a setting a flag backs.

    From the item rows whose function is one of _FLAG_FN_POINTERS, both
    the catalog and the softkey spelling, plus the lettered flags from
    flags.utf8.tsv, which no item names.
    """
    out: set[str] = set()
    with items_tsv.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(
            (ln for ln in f if not ln.startswith("#")), delimiter="\t"
        ):
            if row.get("fn_pointer") in _FLAG_FN_POINTERS:
                for key in ("catalog_name", "softmenu_name"):
                    if row.get(key):
                        out.add(row[key])
    if flags_tsv and flags_tsv.exists():
        with flags_tsv.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(
                (ln for ln in f if not ln.startswith("#")), delimiter="\t"
            ):
                if row.get("name_ascii"):
                    out.add(row["name_ascii"])
    return out


def load_known(
    items_tsv: Path,
) -> tuple[set[str], set[str], set[str], set[str], set[str]]:
    """Return ``(known_short, known_menu, known_enum, known_catalog, rvar)``.

    ``known_short`` is catalog_name ∪ softmenu_name (used for the
    lenient `\\cmd{}` lookup — still tolerates pre-migration soft menu
    uses still wrapped in `\\cmd`). ``known_menu`` is softmenu_name
    only (used for the strict `\\cmdmenu{}` lookup). ``known_enum``
    is enum_name (used by the starred form `\\cmd*{}`).
    ``known_catalog`` is catalog_name only (used by the strict
    `\\cmd{}` mode under ``--strict-cmd``, which surfaces
    matches in a soft menu only as CANDIDATE for `\\cmdmenu` conversion).

    ``rvar`` is every name a ``CAT_RVAR`` row uses, 54 of them. They
    are a storage location, not a verb, so `\\vr{}` is the macro for
    them. `\\cmd{}` is refused for the 16 that no command also uses --
    ``D.MAX``, ``ACC``, ``↓Lim`` and 13 more. The other 38 are shared:
    ``X``, ``A``, ``I``, ``PV`` and ``FV`` name both a register and a
    catalogue entry, so neither macro is wrong on them and the caller
    subtracts ``known_short`` to get the strict set.

    The names stay in ``known_menu``: a reserved variable does appear
    on a softkey, in the VAR menu, so `\\cmdmenu{}` is right for it.
    """
    short: set[str] = set()
    menu: set[str] = set()
    enum: set[str] = set()
    catalog: set[str] = set()
    rvar: set[str] = set()
    # refdb47 appends CAT_DEPREC? where the enum name is its own opcode,
    # the function pointer is the itemToBeCoded stub and the slot is not
    # CAT_FREE: a name the firmware once answered to and took back. The
    # question mark is refdb47's, and it carries through to the report --
    # an item not yet written has the same shape as a withdrawn one.
    global _WITHDRAWN
    _WITHDRAWN = set()
    with items_tsv.open(encoding="utf-8") as f:
        reader = csv.DictReader(without_banner(f), delimiter="\t")
        for row in reader:
            if row.get("enum_name"):
                enum.add(row["enum_name"])
            sm = row.get("softmenu_name")
            if sm:
                menu.add(sm)
            names = {v for v in (row.get("catalog_name"), sm) if v}
            if "CAT_DEPREC?" in (row.get("categories") or ""):
                _WITHDRAWN |= names
            if "CAT_RVAR" in (row.get("categories") or ""):
                rvar |= names
                continue
            short |= names
            cn = row.get("catalog_name")
            if cn:
                catalog.add(cn)
    return short, menu, enum, catalog, rvar


def load_variable_names(variables_tsv: Path) -> tuple[set[str], dict[str, str]]:
    """Return ``(names, command_of)`` from refdb47's variables.utf8.tsv.

    ``names`` is what a program stores to, the seventeen entries of the
    firmware's own lookup table. ``command_of`` maps each one to the
    command name the display shows for the same quantity, where the two
    differ.

    A reserved variable has two names and they are not interchangeable.
    `STO 'NPPER'` reaches the TVM period count; `STO 'n'` makes a
    variable of the reader's own, because `n` is the softkey that
    starts the solver. The firmware translates when the key is pressed,
    not when the name is typed (c43 !1906, Jaco).
    """
    names: set[str] = set()
    command_of: dict[str, str] = {}
    with variables_tsv.open(encoding="utf-8") as f:
        for row in csv.DictReader(without_banner(f), delimiter="\t"):
            name = row.get("name") or ""
            if not name:
                continue
            names.add(name)
            command = row.get("command_name") or ""
            if command and command != name:
                command_of[command] = name
    return names, command_of


def load_menu_names(
    items_tsv: Path, softmenus_tsv: Path,
) -> tuple[set[str], dict[str, str], dict[str, set[str]]]:
    """Return ``(display_names, array_to_display, other_spelling)``.

    ``display_names`` is every name the calculator can show a menu
    under. That is **two** names per menu, not one:
    `screen.c::pickValidItemFromItems` resolves an item's name under one
    of two priorities the firmware names itself, and which one applies
    is a property of the place on screen, not of the menu. A softkey in
    an open menu takes ``itemSoftmenuName`` (MyM); CATALOG, OPENM, the
    program editor and the status bar take ``itemCatalogName`` (MyMenu).
    Ten menus differ between the two, so checking against one column
    would reject a correct name in either direction. c43 !1878 is the
    upstream discussion of exactly this; the point of reading both is
    that it does not have to be re-read per case.

    ``array_to_display`` maps each ``menu_FOO[]`` array identifier to
    the name that menu shows on a softkey. It comes from
    softmenus.utf8.tsv, which exports the firmware's own ``softmenu[]``
    registry — the one place the array is tied to the ``MNU_*`` item
    carrying the names. Nothing here guesses the link from the
    identifiers: ``menu_TRG`` belongs to ``MNU_TRG_R47``, and the
    case-folding heuristic this function used before got that wrong.

    ``other_spelling`` maps each name of a two-name menu to the other
    names the same name is paired with, for the STATS line only. It is
    a set per name because one name can serve several menus: ``CAT`` is
    the softkey name of CATALOG, CATα and CATe alike.

    Both files are required. A missing one is a build error, not a
    silently weaker check.
    """
    display: set[str] = set()
    with items_tsv.open(encoding="utf-8") as f:
        for row in csv.DictReader(without_banner(f), delimiter="\t"):
            enum_name = row.get("enum_name") or ""
            names = [row.get("softmenu_name") or "", row.get("catalog_name") or ""]
            if not enum_name.startswith("MNU_"):
                # A handful of rows (3, as of this writing: Pareto:,
                # Uniform:, SecPrp:) carry no enum_name at all, so the
                # MNU_ requirement above drops them even though they
                # are real, on-screen menu names -- confirmed for
                # Pareto:/Uniform: by their full ITM_PARETO*/ITM_UNIFORM*
                # verb families existing with the same _P/_L/_U/_M1
                # pattern as every named distribution menu
                # (12-stats.tex Table *Distributions and their
                # parameter registers*). The trailing ":" is the same
                # structural marker every one of those rows uses, and
                # is not otherwise part of a display name, so it is a
                # safe, narrow net for this handful without loosening
                # the MNU_ requirement generally.
                for name in names:
                    if name.endswith(":"):
                        display.add(name)
                continue
            display.update(n for n in names if n)

    array_to_display: dict[str, str] = {}
    other_spelling: dict[str, set[str]] = {}
    with softmenus_tsv.open(encoding="utf-8") as f:
        for row in csv.DictReader(without_banner(f), delimiter="\t"):
            softkey = row.get("name_softkey") or ""
            selected = row.get("name_selected") or ""
            display.update(n for n in (softkey, selected) if n)
            array = row.get("array_name")
            if array and softkey and array not in array_to_display:
                array_to_display[array] = softkey
            if row.get("names_differ") == "1":
                other_spelling.setdefault(softkey, set()).add(selected)
                other_spelling.setdefault(selected, set()).add(softkey)
    return display, array_to_display, other_spelling


def load_feat_ignore(ignore_file: Path | None) -> dict[str, str]:
    """Names a *feature branch* documents that its own firmware lacks.

    Separate from cmd-ignore.txt and menu-ignore.txt on purpose. Those
    are permanent exemptions and travel to master; these are the opposite,
    a branch-local record of names master has added since this branch
    forked. They are reported, not silently skipped, and an entry whose
    name the firmware does provide is called out as stale so it leaves
    again when the branch catches up.

    One name per line. Text after a `#` on the line is the note printed
    with it, which is where the originating merge request belongs.
    """
    if ignore_file is None or not ignore_file.exists():
        return {}
    out: dict[str, str] = {}
    for line in ignore_file.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        # The name is the first whitespace-delimited token and the note
        # is the whole of the rest. NOT split on "#": a firmware name
        # contains one whenever it is a getter -- LP%#, RM#, WSIZE# --
        # and splitting there would register the wrong name and lose the
        # entry that was meant.
        parts = s.split(None, 1)
        name = parts[0]
        note = parts[1].lstrip("#").strip() if len(parts) > 1 else ""
        if name:
            out[name] = note
    return out


def load_ignore(ignore_file: Path | None) -> set[str]:
    if ignore_file is None or not ignore_file.exists():
        return set()
    out: set[str] = set()
    for line in ignore_file.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        out.add(s)
    return out


# `\cmd{FIX\,n}`, `\cmd{D.MAX = 64}`, `\cmd{IPGRP1\,3}` — the prose is
# correct (FIX genuinely takes an argument, and "FIX n" is the manual's
# own documented idiom, docs/manual/authoring.md §*Wrap on-device verb names*)
# but the checker only knows the bare catalog/softmenu name, so every
# one of these failed as UNKNOWN purely because of the trailing value.
# Recognised here rather than silenced — a hit is still reported, as
# ARG rather than passing invisibly, so `make refdb47-check-commands`
# stays honest about what it saw and a genuinely wrong base name still
# surfaces as UNKNOWN.
#
# Six closed shapes, matching every instance found in the manual:
#   "= <number>"    \cmd{D.MAX = 64}      -> base "D.MAX"
#   <digits>        \cmd{FIX4}, \cmd{YY\,2050},   -> base "FIX", "YY", "DMX"
#                   \cmd{DMX$_{64}$} (subscript digits — the same
#                   argument idiom, spelled the way `\cmd{cpxSlv$^x_y$}`
#                   already spells other arguments, 08-fractions.tex:66).
#                   A bare trailing "." with no fraction digits is also
#                   accepted here: \cmd{x> ?1.} -> base "x> ?" (the
#                   RPN keystroke convention of typing "1." to force a
#                   floating-point literal entry, 16-programming.tex:685)
#   n / nn          \cmd{FIX\,n}, \cmd{RNG\,nn}  -> base "FIX", "RNG"
#   <letter>        \cmd{RCL\,A}, \cmd{STO\,A}   -> base "RCL", "STO"
#                   (a named stack register A-D, 03-stack.tex:144-145).
#                   Also covers lowercase local-label letters,
#                   \cmd{LBL\,a} .. \cmd{LBL\,l} -> base "LBL"
#                   (c43 defines.h local-label range 0-99, A-L, a-l;
#                   16-programming.tex:136)
#   reg             \cmd{M.DIM\,reg}, \cmd{INDEX\,reg}  -> base "M.DIM",
#                   "INDEX" (a named register, 15-matrix.tex)
#   '...'           \cmd{MVAR\,'name'}, \cmd{INDEX\,'STATS'}  -> base
#                   "MVAR", "INDEX" (a quoted name/label, 11-mathfn.tex,
#                   16-programming.tex). Requires *non-empty* quotes:
#                   an empty `''` previously matched too, so \cmd{f''}
#                   (real second-derivative name is f"", double-quote,
#                   not two apostrophes) silently passed as "argument
#                   form of 'f'" instead of surfacing as UNKNOWN —
#                   caught by a reader-reported doubled index entry,
#                   20-equations.tex:231, 16-programming.tex:844.
# A match still requires the stripped base to be a real known name —
# this narrows an unknown string down to a specific shape, it never
# guesses at one the way the difflib suggestion below does.
_ARG_EQUALS_RE = re.compile(r"^(?P<base>.+?)\s*=\s*-?\d+(?:\.\d+)?$")
_ARG_DIGIT_RE = re.compile(r"^(?P<base>.+?)\s?-?[0-9₀-₉]+(?:\.[0-9₀-₉]*)?$")
_ARG_N_RE = re.compile(r"^(?P<base>.+)n$")
_ARG_LETTER_RE = re.compile(r"^(?P<base>.+?)\s?[A-Za-z]$")
_ARG_WORD_RE = re.compile(r"^(?P<base>.+?)\s?reg$")
_ARG_QUOTED_RE = re.compile(r"^(?P<base>.+?)\s?'[^']+'$")


def strip_arg_suffix(canonical: str, target: set[str]) -> str | None:
    """Return the base name if ``canonical`` is a known name plus a
    recognised trailing-argument shape, else ``None``.

    Only ever tried after an exact lookup of ``canonical`` itself has
    already failed.
    """
    m = _ARG_EQUALS_RE.match(canonical)
    if m and m.group("base") in target:
        return m.group("base")
    m = _ARG_DIGIT_RE.match(canonical)
    if m and m.group("base") in target:
        return m.group("base")
    # "n" / "nn" placeholder: peel one letter at a time, capped at two —
    # the only lengths this idiom is used at (`\,n` and `\,nn`).
    base = canonical
    for _ in range(2):
        m = _ARG_N_RE.match(base)
        if m is None:
            break
        base = m.group("base")
        if base in target:
            return base
    m = _ARG_LETTER_RE.match(canonical)
    if m and m.group("base") in target:
        return m.group("base")
    m = _ARG_WORD_RE.match(canonical)
    if m and m.group("base") in target:
        return m.group("base")
    m = _ARG_QUOTED_RE.match(canonical)
    if m and m.group("base") in target:
        return m.group("base")
    return None


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--items",
        default=str(Path(__file__).resolve().parent.parent / "data" / "items.utf8.tsv"),
        help="path to refdb47's items.utf8.tsv",
    )
    p.add_argument(
        "--tex",
        nargs="+",
        default=["tex/30-fnref.tex"],
        help="LaTeX file(s) to scan",
    )
    p.add_argument(
        "--ignore",
        default=str(Path(__file__).resolve().parent / "cmd-ignore.txt"),
        help="whitelist file (one entry per line, # for comments)",
    )
    p.add_argument(
        "--variables",
        default=str(
            Path(__file__).resolve().parent.parent / "data" / "variables.utf8.tsv"
        ),
        help=(
            "path to refdb47's variables.utf8.tsv: the names a program "
            "stores to, and the command names they are not"
        ),
    )
    p.add_argument(
        "--vr-ignore",
        default=str(Path(__file__).resolve().parent / "vr-ignore.txt"),
        help=(
            "whitelist for the \\vr{} near-miss report: a variable name "
            "the manual uses on purpose although the firmware spells it "
            "differently"
        ),
    )
    p.add_argument(
        "--softmenus",
        default=str(
            Path(__file__).resolve().parent.parent / "data" / "softmenus.utf8.tsv"
        ),
        help=(
            "path to refdb47's softmenus.utf8.tsv: the firmware's menu "
            "registry, carrying both names each menu can appear under "
            "and the layout array it uses"
        ),
    )
    p.add_argument(
        "--flags",
        default=str(Path(__file__).resolve().parent.parent / "data" / "flags.utf8.tsv"),
        help=(
            "path to refdb47's flags.utf8.tsv, for the lettered flags no "
            "item names. The \\flag{} namespace itself comes from the "
            "item rows that reach a flag."
        ),
    )
    p.add_argument(
        "--flag-ignore",
        default=str(Path(__file__).resolve().parent / "flag-ignore.txt"),
        help="whitelist for \\flag{} args, separate from --ignore",
    )
    p.add_argument(
        "--menu-ignore",
        default=str(Path(__file__).resolve().parent / "menu-ignore.txt"),
        help=(
            "whitelist for \\menu{}/\\menuat{} args. Separate from "
            "--ignore on purpose: the manual names menu *pages* and "
            "placeholders that are not firmware menus, and exempting "
            "those must not also exempt them as command names."
        ),
    )
    p.add_argument(
        "--ignore-feat",
        default=str(Path(__file__).resolve().parent / "cmd-ignore-feat.txt"),
        help=(
            "names a feature branch documents that its own firmware does "
            "not have yet. Reported separately, not counted as unknown; "
            "an entry the firmware does provide is reported stale. Empty "
            "on master."
        ),
    )
    p.add_argument(
        "--menu-ignore-feat",
        default=str(Path(__file__).resolve().parent / "menu-ignore-feat.txt"),
        help="the same, for \\menu{} and \\menuat{} names.",
    )
    p.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
    )
    p.add_argument(
        "--no-gap",
        action="store_true",
        help="skip the 'known but not mentioned' GAP report",
    )
    p.add_argument(
        "--strict-cmd",
        action="store_true",
        help=(
            "treat \\cmd{X} as needing X in catalog_name only. "
            "Matches in a soft menu only are reported as CANDIDATE for "
            "\\cmdmenu conversion rather than as UNKNOWN. Use to "
            "drive the \\cmdmenu sweep."
        ),
    )
    args = p.parse_args(argv)

    items_path = Path(args.items)
    if not items_path.exists():
        print(
            f"ERROR: items TSV not found at {items_path}.\n"
            "       Run `make refdb47-data` first.",
            file=sys.stderr,
        )
        return 2

    known_short, known_menu, known_enum, known_catalog, rvar_all = \
        load_known(items_path)
    # The strict set: a name no command also uses, so `\cmd{}` on it is
    # an error rather than a choice. See load_known's docstring.
    rvar_names = rvar_all - known_short
    shared_labels = load_shared_labels(items_path)
    # WPER ➉, WCOM ➈, WDOT ⋅ and WTICK ' have a four-per-em space the text
    # writes as \\, and the name as read drops it: look labels up without it.
    shared_by_bare = {_strip_thin_spaces(k): v for k, v in shared_labels.items()}
    ambiguous: list[dict] = []
    family_bad: list[dict] = []
    family_calls = 0
    ignore = load_ignore(Path(args.ignore))
    softmenus_path = Path(args.softmenus)
    if not softmenus_path.exists():
        print(
            f"ERROR: softmenus TSV not found at {softmenus_path}.\n"
            "       Run `make refdb47-data` first.",
            file=sys.stderr,
        )
        return 2
    menu_display, menu_arrays, menu_other_spelling = load_menu_names(
        items_path, softmenus_path,
    )
    menu_ignore = load_ignore(Path(args.menu_ignore))
    vr_ignore = load_ignore(Path(args.vr_ignore))
    variable_names, command_of_variable = load_variable_names(
        Path(args.variables))
    flag_names = load_flag_names(items_path, Path(args.flags))
    flag_ignore = load_ignore(Path(args.flag_ignore))
    flag_bad: list[dict] = []
    total_flag_calls = 0
    feat = load_feat_ignore(Path(args.ignore_feat))
    menu_feat = load_feat_ignore(Path(args.menu_ignore_feat))
    commented_hits: list[dict] = []
    feat_hits: list[dict] = []
    menu_feat_hits: list[dict] = []

    unknowns: list[dict[str, object]] = []
    rvar_hits: list[dict[str, object]] = []
    unresolveds: list[dict[str, object]] = []
    candidates: list[dict[str, object]] = []
    arg_forms: list[dict[str, object]] = []
    menu_bad: list[dict[str, object]] = []
    menu_two_name_uses: dict[str, int] = {}
    vr_near: list[dict[str, object]] = []
    vr_command: list[dict[str, object]] = []
    total_vr_calls = 0
    vr_known = 0
    seen_canonical: set[str] = set()
    total_calls = 0
    subscript_forms = 0
    withdrawn_hits: list[dict] = []
    total_menu_calls = 0

    for tex_path in args.tex:
        path = Path(tex_path)
        if not path.exists():
            print(f"ERROR: tex file not found: {path}", file=sys.stderr)
            return 2
        for macro, starred, arg, lineno, commented, keyed in extract_cmds(path):
            if macro in _FAMILY_MACROS and not commented:
                family_calls += 1
                if not shared_by_bare.get(_strip_thin_spaces(canonicalise(arg)[0])):
                    family_bad.append({"file": str(path), "line": lineno, "arg": arg})
                continue
            if commented:
                # Commented-out source: reported at the end, never a
                # failure, and kept out of every count that measures the
                # document, the GAP report included.
                commented_hits.append({
                    "file": str(path), "line": lineno,
                    "macro": macro, "arg": arg,
                })
                continue
            if not keyed and macro not in _FLAG_MACROS \
                    and macro not in _MENU_MACROS and macro != "vr":
                owners = shared_by_bare.get(_strip_thin_spaces(canonicalise(arg)[0]))
                if owners:
                    ambiguous.append({
                        "file": str(path), "line": lineno,
                        "macro": macro, "arg": arg, "owners": owners,
                    })
            if macro == "vr":
                # \vr{} names a variable, and a variable is not always
                # the firmware's. A chapter invents `tmp`, `ctr` and
                # `maxIter` freely, and those are right, so an unknown
                # name here is not a finding. What is checkable is the
                # near miss: a name close to a reserved variable without
                # being it, which is either a typo or a long form the
                # machine never shows. `I%/a` against the firmware's
                # `I/a` is the case this found.
                total_vr_calls += 1
                canonical, _ = canonicalise(arg)
                if canonical in vr_ignore:
                    continue
                if canonical in variable_names:
                    vr_known += 1
                    continue
                variable = command_of_variable.get(canonical)
                if variable is not None:
                    # The display shows this for the same quantity, but
                    # it is the softkey, not the variable.
                    vr_command.append({
                        "file": str(path), "line": lineno,
                        "arg": arg, "canonical": canonical,
                        "variable": variable,
                    })
                    continue
                near = difflib.get_close_matches(
                    canonical, variable_names, n=1, cutoff=0.7,
                )
                if near:
                    vr_near.append({
                        "file": str(path), "line": lineno,
                        "arg": arg, "canonical": canonical,
                        "suggestion": near[0],
                    })
                continue
            if macro in _FLAG_MACROS:
                total_flag_calls += 1
                canonical, resolved = canonicalise(arg)
                if canonical in flag_ignore:
                    continue
                flag_norm = _norm_index(flag_names)
                if any(v in flag_names or _strip_thin_spaces(v) in flag_norm
                       for v in _lookup_variants(canonical)):
                    continue
                flag_bad.append({
                    "file": str(path), "line": lineno, "arg": arg,
                    "canonical": canonical, "resolved": resolved,
                    "suggestion": next(iter(difflib.get_close_matches(
                        canonical, flag_names, n=1, cutoff=0.6,
                    )), None),
                })
                continue
            if macro in _MENU_MACROS:
                # Menu names live in their own namespace and must stay
                # out of seen_canonical, or a menu mention would mask a
                # same-named command in the GAP report.
                total_menu_calls += 1
                canonical, resolved = canonicalise(arg)
                if canonical in menu_ignore:
                    continue
                # A `NAME.PAGE` reference is validated on its base, so
                # the diagnosis below (array identifier? near miss?)
                # also runs against the base rather than the whole
                # string, which would match nothing.
                base, page = strip_menu_page(canonical)
                # A list of menus holds two kinds of name. Most are
                # menus, with an MNU_ row and a display name. Some are
                # the softkey that opens a settings view instead, and
                # the firmware gives that an item of its own: CFLG is
                # ITM_CFG under fnCFGsettings, REGS is ITM_RBR, both at
                # slot 5 of MODE and PREF. `\lmenu` takes either, since
                # the reader presses the same key for both.
                if macro in ("lmenu", "fmenu", "gmenu") \
                        and base not in menu_display \
                        and (base in known_menu or base in known_catalog):
                    continue
                if base in menu_display:
                    if base in menu_other_spelling:
                        # Both spellings are on the machine; which one
                        # the manual uses is an editorial choice, so it
                        # is counted and not judged.
                        menu_two_name_uses[base] = \
                            menu_two_name_uses.get(base, 0) + 1
                    continue
                array_of = menu_arrays.get(base, False)
                feat_note = menu_feat.get(canonical, menu_feat.get(base))
                if feat_note is not None:
                    menu_feat_hits.append({
                        "file": str(path), "line": lineno, "macro": macro,
                        "arg": arg, "canonical": canonical,
                        "note": feat_note,
                    })
                    continue
                menu_bad.append({
                    "file": str(path),
                    "line": lineno,
                    "macro": macro,
                    "arg": arg,
                    "canonical": canonical,
                    "base": base if page is not None else None,
                    "resolved": resolved,
                    # False when the name is not an array identifier
                    # either; otherwise the name that array displays under.
                    "array_display": array_of,
                    "suggestion": next(iter(difflib.get_close_matches(
                        base, menu_display, n=1, cutoff=0.7,
                    )), None),
                })
                continue
            if macro in _SHIFTED_MENU_MACROS and not arg.strip():
                # `\fmkey{}` with an empty argument is the shift key
                # itself, not a label -- the contract c47names.sty
                # states, and the same one `\fkey{}` carries. Skipped
                # at the same point refdb47-check-keys.py skips it.
                continue
            total_calls += 1
            canonical, resolved = canonicalise(arg)
            # The name as written wins. Only when the firmware has no
            # such name is the trailing subscript read as the argument
            # it stands for and dropped: `→POL$_\mathrm{hp}$` is a name
            # and stays whole, `DMX$_n$` is DMX with its argument shown.
            if canonical not in known_enum and canonical not in known_menu \
                    and canonical not in known_catalog:
                stem, subscripted = strip_subscript(arg)
                if subscripted:
                    stem_canonical, stem_resolved = canonicalise(stem)
                    if (stem_canonical in known_menu
                            or stem_canonical in known_catalog
                            or stem_canonical in known_enum):
                        subscript_forms += 1
                        arg, canonical, resolved = (
                            stem, stem_canonical, stem_resolved)
            if canonical in ignore:
                continue
            seen_canonical.add(canonical)
            if starred:
                target = known_enum
            elif macro in ("cmdmenu", "mcmd") or macro in _SHIFTED_MENU_MACROS:
                target = known_menu
            elif args.strict_cmd:
                # Strict mode: \cmd must match catalog_name.
                # A canonical that's only in softmenu_name is a
                # CANDIDATE for \cmdmenu conversion, not an UNKNOWN.
                if canonical in known_catalog:
                    continue
                if canonical in known_menu:
                    candidates.append({
                        "file": str(path),
                        "line": lineno,
                        "macro": macro,
                        "arg": arg,
                        "canonical": canonical,
                        "starred": starred,
                    })
                    continue
                target = known_catalog
            else:
                # Lenient (default): cmd looks up the catalog ∪
                # soft menu union, which tolerates a soft menu name
                # still wrapped in \cmd.
                target = known_short
            target_norm = _norm_index(target)
            if any(v in target or _strip_thin_spaces(v) in target_norm
                   for v in _lookup_variants(canonical)):
                continue
            if _matches_truncated_arrow_name(canonical, target):
                continue
            if not resolved:
                unresolveds.append({
                    "file": str(path),
                    "line": lineno,
                    "macro": macro,
                    "arg": arg,
                    "canonical": canonical,
                    "starred": starred,
                })
                continue
            arg_base = strip_arg_suffix(canonical, target)
            if arg_base is not None:
                arg_forms.append({
                    "file": str(path),
                    "line": lineno,
                    "macro": macro,
                    "arg": arg,
                    "canonical": canonical,
                    "base": arg_base,
                })
                continue
            # Resolved but not found — try difflib suggestion.
            suggestions = difflib.get_close_matches(
                canonical, target, n=1, cutoff=0.7,
            )
            if canonical in feat:
                feat_hits.append({
                    "file": str(path), "line": lineno, "macro": macro,
                    "arg": arg, "canonical": canonical,
                    "note": feat[canonical],
                })
                continue
            if target is not known_menu:
                # A reserved variable, and nothing else, carries this
                # name. It is a place a value is kept, not a verb, so
                # the macro is wrong rather than the name. The operand
                # form is the same mistake: `\cmd{D.MAX = 64}` is a
                # variable, an equals sign and a number.
                rvar_base = (canonical if canonical in rvar_names
                             else strip_arg_suffix(canonical, rvar_names))
                if rvar_base is not None:
                    if rvar_base in _WITHDRAWN:
                        withdrawn_hits.append({
                            "file": str(path), "line": lineno,
                            "macro": macro, "arg": arg, "base": rvar_base,
                        })
                        continue
                    rvar_hits.append({
                        "file": str(path), "line": lineno, "macro": macro,
                        "arg": arg, "canonical": canonical,
                        "base": rvar_base,
                    })
                    continue
            unknowns.append({
                "file": str(path),
                "line": lineno,
                "macro": macro,
                "arg": arg,
                "canonical": canonical,
                "starred": starred,
                "suggestion": suggestions[0] if suggestions else None,
            })

    gaps: list[str] = []
    if not args.no_gap:
        gaps = sorted(known_short - seen_canonical)

    if args.format == "json":
        json.dump(
            {
                "checked": total_calls,
                "unique": len(seen_canonical),
                "unknown": unknowns,
                "unresolved": unresolveds,
                "candidates": candidates,
                "arg_forms": arg_forms,
                "menu_checked": total_menu_calls,
                "rvar": rvar_hits,
                "vr_near": vr_near,
                "vr_command": vr_command,
                "menu_bad": menu_bad,
                "gaps": gaps,
            },
            sys.stdout,
            indent=2,
            ensure_ascii=False,
        )
        print()
    else:
        for c in candidates:
            print(
                f"CANDIDATE  {c['file']}:{c['line']}  "
                f"\\{c['macro']}{{{c['arg']}}} → {c['canonical']!r}  "
                f"(softmenu_name only — convert to \\cmdmenu?)"
            )
        for a in arg_forms:
            print(
                f"ARG  {a['file']}:{a['line']}  "
                f"\\{a['macro']}{{{a['arg']}}} → {a['canonical']!r}  "
                f"(argument form of {a['base']!r})"
            )
        for u in unknowns:
            sug = f"  did you mean {u['suggestion']}?" if u["suggestion"] else ""
            star = "*" if u["starred"] else ""
            print(
                f"UNKNOWN  {u['file']}:{u['line']}  "
                f"\\{u['macro']}{star}{{{u['arg']}}} → {u['canonical']!r}{sug}"
            )
        for v in vr_command:
            print(
                f"VAR-CMD  {v['file']}:{v['line']}  "
                f"\\vr{{{v['arg']}}} → {v['canonical']!r}\n"
                f"         that is the command name, the softkey that "
                f"starts the solver. The variable is {v['variable']!r}: "
                f"a program stores to that name and not to this one"
            )
        for v in vr_near:
            print(
                f"VAR-NEAR  {v['file']}:{v['line']}  "
                f"\\vr{{{v['arg']}}} → {v['canonical']!r}\n"
                f"          the firmware spells that variable "
                f"{v['suggestion']!r}. Either the name is a typo, or it is "
                f"a long form no display shows, which belongs in "
                f"tools/vr-ignore.txt with its reason"
            )
        for w in withdrawn_hits:
            print(
                f"WITHDRAWN  {w['file']}:{w['line']}  "
                f"\\{w['macro']}{{{w['arg']}}}\n"
                f"      {w['base']!r} is marked CAT_DEPREC? in refdb47: the "
                f"slot still holds a value, the name no longer reaches it, "
                f"and no menu shows it. Name the setting's live commands "
                f"instead, or use plain words"
            )
        for r in rvar_hits:
            print(
                f"RVAR  {r['file']}:{r['line']}  "
                f"\\{r['macro']}{{{r['arg']}}} → {r['canonical']!r}\n"
                f"      {r['base']!r} is a reserved variable (CAT_RVAR in "
                f"items.c) and no command; write \\vr{{{r['base']}}}"
            )
        for u in unresolveds:
            print(
                f"UNRESOLVED  {u['file']}:{u['line']}  "
                f"\\{u['macro']}{{{u['arg']}}} → {u['canonical']!r}  "
                "(extend tools/refdb47-check-commands.py _LATEX_MAP)"
            )
        for m in menu_bad:
            # For a NAME.PAGE reference, name the base as well — that is
            # what was judged, and the fix has to keep the suffix.
            judged = f" (page ref, base {m['base']!r})" if m["base"] else ""
            head = (
                f"{m['file']}:{m['line']}  "
                f"\\{m['macro']}{{{m['arg']}}} → {m['canonical']!r}{judged}"
            )
            disp = m["array_display"]
            if disp:
                print(
                    f"MENU-ARRAY  {head}\n"
                    f"            that is the softmenus.c array "
                    f"identifier; this menu displays as {disp}"
                )
            else:
                sug = f"  did you mean {m['suggestion']}?" \
                    if m["suggestion"] else ""
                hint = "" if m["resolved"] else \
                    "  (unresolved LaTeX — extend _LATEX_MAP)"
                print(f"MENU-UNKNOWN  {head}{sug}{hint}")
        if ambiguous:
            print(f"\n# AMBIGUOUS — a softkey label several commands share; "
                  f"name the one meant ({len(ambiguous)}):")
            for m in ambiguous:
                forms = " or ".join(
                    f"\\{m['macro']}i{{{o.replace('_', chr(92) + '_')}}}{{{m['arg']}}}"
                    for o in m["owners"])
                print(f"  {m['file']}:{m['line']}  \\{m['macro']}{{{m['arg']}}}: "
                      f"{', '.join(m['owners'])}; write {forms}, "
                      f"or \\mfam{{{m['arg']}}} for the whole family")
        if family_bad:
            print(f"\n# FAMILY — \\mfam names no label several commands share "
                  f"({len(family_bad)}):")
            for m in family_bad:
                print(f"  {m['file']}:{m['line']}  \\mfam{{{m['arg']}}}: "
                      f"name the command with its own macro")
        if flag_bad:
            print(f"\n# FLAG-UNKNOWN — names no flag and no setting ({len(flag_bad)}):")
            for m in flag_bad:
                sug = f"  did you mean {m['suggestion']}?" if m["suggestion"] else ""
                hint = "" if m["resolved"] else "  (unresolved LaTeX)"
                print(
                    f"  {m['file']}:{m['line']}  \\flag{{{m['arg']}}}"
                    f" → {m['canonical']!r}{sug}{hint}"
                )
        if commented_hits:
            print(
                f"\n# COMMENTED — inside a LaTeX comment, reported and not "
                f"failed on ({len(commented_hits)}):"
            )
            for m in commented_hits[:20]:
                print(f"  {m['file']}:{m['line']}  \\{m['macro']}{{{m['arg']}}}")
            if len(commented_hits) > 20:
                print(f"  ... and {len(commented_hits) - 20} more")
        if feat_hits or menu_feat_hits:
            n = len(feat_hits) + len(menu_feat_hits)
            print(f"\n# FEAT — documented here, absent from this branch's firmware ({n}):")
            for m in feat_hits + menu_feat_hits:
                note = f"  ({m['note']})" if m["note"] else ""
                print(f"  {m['file']}:{m['line']}  \\{m['macro']}{{{m['arg']}}}"
                      f" → '{m['canonical']}'{note}")
        stale = sorted(
            [n for n in feat if n in known_short]
            + [n for n in menu_feat if n in menu_display]
        )
        if stale:
            print(f"\n# STALE-FEAT — the firmware has these now, drop the entry ({len(stale)}):")
            for n in stale:
                print(f"  {n}")
        if not args.no_gap and gaps:
            print(f"\n# GAP — known to refdb47 but never mentioned ({len(gaps)}):")
            for g in gaps[:20]:
                print(f"  {g}")
            if len(gaps) > 20:
                print(f"  ... and {len(gaps) - 20} more")
        print(
            f"\nSTATS  checked {total_calls} \\cmd/\\cmdmenu uses "
            f"({subscript_forms} with the argument as a subscript) "
            f"({len(seen_canonical)} unique), "
            f"{len(candidates)} candidate, "
            f"{len(arg_forms)} arg-form, "
            f"{len(unknowns)} unknown, "
            f"{len(ambiguous)} ambiguous, "
            f"{family_calls} family ({len(family_bad)} bad), "
            f"{len(commented_hits)} commented, "
            f"{len(rvar_hits)} reserved variable, "
            f"{len(withdrawn_hits)} withdrawn name, "
            f"{len(feat_hits)} feature-absent, "
            f"{len(unresolveds)} unresolved, "
            f"{len(gaps)} gap{'s' if not args.no_gap else ' (suppressed)'}"
        )
        print(
            f"STATS  checked {total_vr_calls} \\vr uses, "
            f"{vr_known} of them a name a program stores to, "
            f"{len(vr_near)} near a reserved variable without being one, "
            f"{len(vr_command)} a command name"
        )
        print(
            f"STATS  checked {total_flag_calls} \\flag uses "
            f"against {len(flag_names)} flag and setting names, "
            f"{len(flag_bad)} unknown"
        )
        print(
            f"STATS  checked {total_menu_calls} \\menu/\\menuat uses "
            f"against {len(menu_display)} display names, "
            f"{len(menu_bad)} bad, "
            f"{len(menu_feat_hits)} feature-absent"
        )
        if menu_two_name_uses:
            # Not a finding. A menu whose softkey name and catalog name
            # differ is shown under both, so both spellings are correct
            # and the manual may use either. Listed so a deliberate
            # house choice can be seen, and seen to be consistent.
            pairs = ", ".join(
                f"{name}({n}, also "
                f"{'/'.join(sorted(menu_other_spelling[name]))})"
                for name, n in sorted(menu_two_name_uses.items())
            )
            print(
                f"STATS  {sum(menu_two_name_uses.values())} of those name a "
                f"menu that shows under two names: {pairs}"
            )

    # Exit non-zero only on real failures; candidates are informational.
    return 1 if (unknowns or rvar_hits or withdrawn_hits or menu_bad or flag_bad
                 or vr_near or vr_command or ambiguous or family_bad) else 0


if __name__ == "__main__":
    raise SystemExit(main())
