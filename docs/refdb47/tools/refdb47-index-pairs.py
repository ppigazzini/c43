#!/usr/bin/env python3
"""Write the index aliases: one index entry per command, whatever the source spelling.

The naming macros index a command by its argument as written in the source.
Three things then split one command over several index lines:

* an item with two names, a catalog name and a softkey label, ASSIGN and ASN;
* one name in several spellings, `{\\to}POLAR`, `$\\to$POLAR` and `→POLAR`;
* a name with its argument, `\\cmd{FIX\\,n}` beside `\\cmd{FIX}`.

This script reads every name macro of the manual, resolves each spelling to
the command it names (the name checker's own reading), and writes for each
spelling that needs it

    \\cnameindexpair{<spelling>}{<sort key>}{<id>}

plus one \\cnameindexentry{<id>}{<entry text>} per command, and a
\\cnameindexsee line for the softkey label of a pair. The index hooks of
C47_R47_calc.tex look a spelling up and file its page under the entry.

A label another item also carries is left alone: `n` is the softkey of nΣ
and also the TVM variable, `EDIT` belongs to three items; bundling those
would put pages of unrelated items under one entry.

Usage: refdb47-index-pairs.py --items items.utf8.tsv --tex tex/*.tex --out tex/index-pairs.tex
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import importlib.util
import re
import unicodedata
from pathlib import Path

_CHECK = Path(__file__).resolve().parent / "refdb47-check-commands.py"
_spec = importlib.util.spec_from_file_location("refdb47_check_commands", _CHECK)
_check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_check)

# The macros that hand an index key to \cnameindexcmd or \cnameindexmenu:
# the single-argument forms index their name, the i forms their first
# argument, the s forms "sort@text" built from their two arguments.
_MACRO_RE = re.compile(r"\\(cmd|cmdmenu|mcmd|fcmd|gcmd|pcmd)(i|s)?\{")

# The drawing variants in c47glyphs.sty hand their name to \mcmd or
# \mcmdi as the index key; \scmd appends \tamsub to it. Their optional
# argument is a value or a state, never part of the key.
_VARIANT_RE = re.compile(r"\\(rbcmd|srbcmd|scmd|ccmd)(i|s)?(?:\[[^]\n]*\])?\{")


def _braced(text: str, i: int) -> tuple[str, int] | None:
    """The group opening at text[i] == '{', and the index after it."""
    depth = 0
    j = i
    while j < len(text):
        c = text[j]
        if c == "\\":
            j += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[i + 1:j], j + 1
        j += 1
    return None

undefinedrb = "\\rb[?]"
tamsub = "\\tamsub"

def index_keys(tex: Path) -> list[tuple[str, str, str]]:
    """(index key, name, printed) of every naming macro in one file,
    comments skipped.

    The name is what the key stands for: the key itself, or for an s form
    the text after its @. Printed is what the page shows: for an i form,
    \\mcmdi{S.UK}{UK}, its second argument, the softkey label."""
    lines = tex.read_text(encoding="utf-8").splitlines()
    text = "\n".join(ln[:_check.comment_from(ln)] for ln in lines)
    keys = []
    for m in _MACRO_RE.finditer(text):
        first = _braced(text, m.end() - 1)
        if not first:
            continue
        if m.group(2) == "s":
            j = first[1]
            second = _braced(text, j) if j < len(text) and text[j] == "{" else None
            if second:
                keys.append((f"{first[0]}@{second[0]}", second[0], second[0]))
            continue
        if m.group(2) == "i":
            j = first[1]
            second = _braced(text, j) if j < len(text) and text[j] == "{" else None
            keys.append((first[0], first[0], second[0] if second else first[0]))
            continue
        keys.append((first[0], first[0], first[0]))
    for m in _VARIANT_RE.finditer(text):
        first = _braced(text, m.end() - 1)
        if not first:
            continue
        if m.group(1) == "rbcmd":
            if m.group(2) == "s":
                j = first[1]
                second = _braced(text, j) if j < len(text) and text[j] == "{" else None
                if second:
                    secondkey = second[0] + undefinedrb
                    keys.append((f"{first[0]}@{secondkey}", secondkey, secondkey))
                continue
            if m.group(2) == "i":
                j = first[1]
                second = _braced(text, j) if j < len(text) and text[j] == "{" else None
                firstkey = first[0] + undefinedrb
                if second:
                    secondkey = second[0] + undefinedrb
                keys.append((f"{first[0]}@{firstkey}", firstkey, secondkey if second else firstkey))
                continue
        key = first[0]
        if m.group(1) == "ccmd":
            keys.append((key, key, key))
            continue
        if m.group(1) == "scmd":
            key = key + tamsub
        else:
            key = key + undefinedrb
        keys.append((f"{first[0]}@{key}", key, key))
    return keys


# \\mfam{PER.}, a softkey label meaning the whole family that shares it.
_FAM_RE = re.compile(r"\\mfam\{")


def fam_keys(tex: Path) -> list[str]:
    """The argument of every \\mfam in one file, comments skipped."""
    lines = tex.read_text(encoding="utf-8").splitlines()
    text = "\n".join(ln[:_check.comment_from(ln)] for ln in lines)
    return [b[0] for m in _FAM_RE.finditer(text) if (b := _braced(text, m.end() - 1))]


# \\mfamown{RPER.}: this family member keeps its own entry.
_OWN_RE = re.compile(r"\\mfamown\{")


def own_keys(tex: Path) -> list[str]:
    """The argument of every \\mfamown in one file, comments skipped."""
    lines = tex.read_text(encoding="utf-8").splitlines()
    text = "\n".join(ln[:_check.comment_from(ln)] for ln in lines)
    return [b[0] for m in _OWN_RE.finditer(text) if (b := _braced(text, m.end() - 1))]


# The menu macros, which index "<name> (menu)" through \\cnameindexmenuname
# and \\cnameindexmenumenu; the i forms name the key first, the s forms
# give "sort@text".
_MENU_RE = re.compile(r"\\(menu|menuat|fmenu|gmenu|lmenu|mmenu|mmenuat|mmenuatf|mmenuatg)(i|s)?\{")


def menu_keys(tex: Path) -> list[tuple[str, str, str]]:
    """(index key, sort basis, entry text) of every menu macro in one file."""
    lines = tex.read_text(encoding="utf-8").splitlines()
    text = "\n".join(ln[:_check.comment_from(ln)] for ln in lines)
    out = []
    for m in _MENU_RE.finditer(text):
        first = _braced(text, m.end() - 1)
        if not first:
            continue
        if m.group(2) == "s":
            j = first[1]
            second = _braced(text, j) if j < len(text) and text[j] == "{" else None
            if second:
                out.append((f"{first[0]}@{second[0]}", first[0], second[0]))
            continue
        key = first[0]
        # A key may carry its own sort part, \\menui{chi2@$\\chi^2$:}{…}:
        # an unquoted @ splits it into the sort basis and the text.
        at = re.search(r'(?<!")@', key)
        if at:
            out.append((key, key[:at.start()], key[at.end():]))
        else:
            out.append((key, key, key))
    return out


def _tex(name: str) -> str:
    """A firmware name as index text: the characters LaTeX reserves escaped."""
    prefix = _remove_suffixes(name)
    suffix = name.removeprefix(prefix)
    for ch in "\\#$%&_{}":
        prefix = prefix.replace(ch, "\\" + ch)
    return prefix + suffix


# Superscript and subscript characters, ⁻¹ in A⁻¹. The typewriter face of
# the index has none of them, so a run of them is set as maths instead.
_SUP = dict(zip("⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱ", "0123456789+-=()ni"))
_SUB = dict(zip("₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎", "0123456789+-=()"))
_SCRIPT_RE = re.compile(f"[{''.join(_SUP)}]+|[{''.join(_SUB)}]+")


def _tex_text(name: str) -> str:
    """A firmware name as entry text: _tex, with script characters as maths."""
    def script(m: re.Match) -> str:
        run = m.group(0)
        if run[0] in _SUP:
            return "$^{" + "".join(_SUP[c] for c in run) + "}$"
        return "$_{" + "".join(_SUB[c] for c in run) + "}$"
    return _SCRIPT_RE.sub(script, _tex(name))


# The catalog sort order of the glyphs (fonts.utf8.tsv, from the
# firmware's res/fonts/sortingOrder.xlsx): character -> (rank 1, sort as).
# Filled by main() from --fonts.
_RANKS: dict[str, tuple[int, str]] = {}
_PUA = 0xE000


def load_ranks(fonts_tsv: Path) -> None:
    with open(fonts_tsv, encoding="utf-8", newline="") as f:
        for r in csv.DictReader((ln for ln in f if not ln.startswith("#")), delimiter="\t"):
            if not r.get("sort_rank1"):
                continue
            for ch in {r["utf8"], r["rejig_canonical"]}:
                if len(ch) == 1:
                    _RANKS.setdefault(ch, (int(r["sort_rank1"]), r["sort_as"]))

def _remove_suffixes(key: str) -> str:
    return key.removesuffix(undefinedrb).removesuffix(tamsub)

def _sort_key(name: str) -> str:
    """A sort key that files a name the way the calculator's catalog does.

    The catalog sorts by rank 1 of each glyph (src/c47/sort.c): ℂ as C,
    ⅈ as I, then Greek after Z and the symbols after Greek, in a fixed
    order. makeindex compares bytes, so a glyph whose rank 1 files it as
    a letter or digit is written as that, and any other ranked glyph as
    the private-use character U+E000 + rank 1, which sorts after every
    letter and keeps the catalog order among them. A glyph the table has
    no rank for falls back to its compatibility form (NFKC)."""
    out = []
    for ch in _remove_suffixes(name):
        if ch.isascii():
            out.append(ch)
            continue
        rank = _RANKS.get(ch)
        if rank:
            r1, as_ = rank
            out.append(as_ if as_.isascii() and as_.isalnum() else chr(_PUA + r1))
            continue
        nf = unicodedata.normalize("NFKC", ch).replace("\u2212", "-")
        out.append(nf if nf.isascii() else chr(_PUA + 999))
    return _sort("".join(out))


def _sort(name: str) -> str:
    """A firmware name as makeindex sort key: its special characters quoted."""
    out = _tex(name)
    for ch in '"@!|':
        out = out.replace(ch, '"' + ch)
    return out


# Maths macros that c47glyphs.sty turns into their character outside maths,
# but only inside its cdesignfonts environment (the Tutorial): R\uparrow
# works there and stops the run anywhere else, the index included. Read
# from the style, so the list follows it.
_STYLE = Path(__file__).resolve().parents[2] / "styles" / "c47glyphs.sty"
_UNICODE_CHARS = dict(zip(
    re.findall(r"\\unicodechar\{(\\[A-Za-z]+)\}\{.\}", _STYLE.read_text(encoding="utf-8")),
    re.findall(r"\\unicodechar\{\\[A-Za-z]+\}\{(.)\}", _STYLE.read_text(encoding="utf-8"))
)) if _STYLE.exists() else dict()
_ENV_ONLY = set(re.findall(r"\\unicodechar\{\\([A-Za-z]+)\}",
                           _STYLE.read_text(encoding="utf-8"))) if _STYLE.exists() else set()

def _replace_unicodechars(spelling: str) -> str:
    """Replaces occurences of the unicodechar strings outside math with their value"""
    parts = spelling.split("$") # odd parts are between $
    for i in range(0, len(parts), 2):
        for unicodechar, value in _UNICODE_CHARS.items():
            parts[i] = parts[i].replace(f"{{{unicodechar}}}", value).replace(unicodechar, value)
    return "$".join(parts)

def _fits_index(spelling: str) -> bool:
    """False when the spelling uses one of _ENV_ONLY outside $...$."""
    outside = re.sub(r"\$[^$]*\$", "", spelling)
    return not any(re.search(r"\\" + m + r"(?![A-Za-z])", outside) for m in _ENV_ONLY)


def _id(name: str) -> str:
    """A link and lookup name built from letters and digits only."""
    return hashlib.sha1(name.encode("utf-8")).hexdigest()[:12]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--items", required=True)
    ap.add_argument("--fonts", help="fonts.utf8.tsv, for the catalog sort ranks")
    ap.add_argument("--tex", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    if args.fonts:
        load_ranks(Path(args.fonts))

    with open(args.items, encoding="utf-8", newline="") as f:
        items = list(csv.DictReader((ln for ln in f if not ln.startswith("#")),
                                    delimiter="\t"))
    carriers: dict[str, set[str]] = collections.defaultdict(set)
    for it in items:
        for field in ("catalog_name", "softmenu_name"):
            if it[field]:
                carriers[it[field]].add(it["enum_name"])
    known = set(carriers)
    # ∫f\,d for the firmware's ∫f d: the text writes \, where the name
    # has a thin space, and canonicalise drops both, as the checker does.
    known_thin = {_check._strip_thin_spaces(n): n for n in sorted(known)}
    # The softkey label of an item with two names. A name may belong to
    # several items, as Mat_X / Mat X does to the variable and to the
    # command, as long as every one of them carries the same pair; a label
    # that also names something else is left alone.
    # An item without a catalog name is a character the alpha keyboard
    # types (ⅈ, the letters of UK), not a command: it shares no name.
    pair_of: dict[str, set[tuple[str, str]]] = collections.defaultdict(set)
    for it in items:
        cat, soft = it["catalog_name"], it["softmenu_name"]
        if not cat:
            continue
        for name in (cat, soft):
            if name:
                pair_of[name].add((cat, soft))
    partner: dict[str, str] = {}
    for it in items:
        cat, soft = it["catalog_name"], it["softmenu_name"]
        if cat and soft and cat != soft and pair_of[cat] == pair_of[soft] == {(cat, soft)}:
            partner[soft] = cat
    soft_of = {cat: soft for soft, cat in partner.items()}

    def command(key: str) -> tuple[str, bool] | None:
        """(the command a key names, whether it carries an argument)."""
        prefix = _remove_suffixes(key)
        suffix = key.removeprefix(prefix)
        # makeindex quoting, x"! for x!, is not part of the name.
        canon, ok = _check.canonicalise(re.sub(r'"(.)', r"\1", prefix))
        if not ok:
            return None
        for v in _check._lookup_variants(canon):
            if v in known:
                return v + suffix, False
        for v in _check._lookup_variants(canon):
            if v in known_thin:
                return known_thin[v] + suffix, False
        base = _check.strip_arg_suffix(canon, known)
        if base:
            return base + suffix, True
        # A name the checker accepts by rule rather than from the table,
        # such as the conversion HMS→HR, files under its own spelling.
        return canon + suffix, False

    # Per command (a softkey label of a pair counts as its catalog name):
    # each source spelling, how often, and what it names.
    spellings: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    names: dict[str, tuple[str, bool]] = {}
    shown: dict[str, str] = {}          # the text a key prints: the name part of an s form
    printed_labels: dict[str, set[str]] = collections.defaultdict(set)  # entry -> labels printed
    for tex in args.tex:
        for key, name, printed in index_keys(Path(tex)):
            got = names.get(key) or command(name.removesuffix(undefinedrb).removesuffix(tamsub))
            if got is None:
                continue
            names[key] = got
            shown[key] = name
            entry = partner.get(got[0], got[0])
            spellings[entry][key] += 1
            label = command(printed)
            if label:
                printed_labels[entry].add(label[0])

    # A softkey label several commands share and none has as its catalog
    # name, NEW for EQ.NEW and M.NEW. The text names the command
    # (`\\mcmdi{EQ.NEW}{NEW}`, the name checker refuses the bare label), so
    # the label itself has no entry; a reader who looks it up, as it is
    # printed on the softkey, finds "NEW, see EQ.NEW, M.NEW". Each target
    # is listed below, so it has an anchor to link to.
    catalog = {it["catalog_name"] for it in items if it["catalog_name"]}
    label_owners: dict[str, set[str]] = collections.defaultdict(set)
    for it in items:
        if it["softmenu_name"] and it["catalog_name"]:
            label_owners[it["softmenu_name"]].add(it["catalog_name"])
    shared = {label: sorted(o for o in owners if o in spellings and o != label)
              for label, owners in label_owners.items()
              if len(owners) > 1 and label not in catalog and label not in spellings}
    shared = {label: targets for label, targets in shared.items() if targets}

    # A label written \\mfam{PER.} stands for its whole family. The family
    # has one index line, the label with its members after it, and every page
    # goes there: an \\mfam and a member the text names alike. A member is
    # listed only as a "see" line, unless \\mfamown{RPER.} gives it an
    # entry with its own pages. The members come from refdb47, all of them.
    families: dict[str, set[str]] = collections.defaultdict(set)
    for tex in args.tex:
        for key in fam_keys(Path(tex)):
            got = command(key)
            if got and len(label_owners.get(got[0], ())) > 1 and got[0] not in catalog:
                families[got[0]].add(key)
    family_of = {m: label for label in families for m in label_owners[label]}
    own: set[str] = set()
    for tex in args.tex:
        for key in own_keys(Path(tex)):
            got = command(key)
            if got and got[0] in family_of:
                own.add(got[0])
            else:
                print(f"WARN  \\mfamown{{{key}}}: not a member of a family written \\mfam")
    for label in families:
        shared.pop(label, None)
    force = {t for targets in shared.values() for t in targets} | set(family_of)

    lines, counts = [], collections.Counter()
    for entry in sorted(spellings):
        keys = spellings[entry]
        # A family member without its own entry files its pages on the
        # family's line.
        if entry in family_of and entry not in own:
            label = family_of[entry]
            for key in sorted(keys):
                lines.append(f"\\cnameindexpair{{{key}}}{{{_sort_key(label)}}}{{{_id(label)}}}")
            continue
        soft = soft_of.get(entry)
        # Paired when the text names the softkey label: bare (\\cmd{ASN}) or as
        # the printed part of an i form (\\mcmdi{S.UK}{UK}).
        paired = soft is not None and (any(names[k][0] == soft for k in keys)
                                       or soft in printed_labels[entry])
        # A \cmds key, "sort@text", is always listed: the index hook prints
        # its key as the entry text and would print the sort part too.
        # So is a spelling that works only inside the Tutorial's environment:
        # the hook would print it where it stops the run.
        if (len(keys) < 2 and not paired and not any(names[k][1] for k in keys)
                and not any(k != shown[k] for k in keys)
                and all(_fits_index(shown[k]) for k in keys)
                and entry not in force
                and unicodedata.normalize("NFKC", entry) == entry
                and entry.isascii()
                and not any(re.search(r"[\\\\${]", k) or not k.isascii() for k in keys)):
            continue
        # The entry text: the spelling the manual uses most often for the
        # bare name, the softkey label of a pair after it in parentheses.
        # A macro that only works inside the Tutorial's environment,
        # R\uparrow, is replaced by the character it stands for: the index
        # is set outside it.
        bare = sorted(((c, k) for k, c in keys.items()
                       if names[k] == (entry, False)), reverse=True)
        text = _replace_unicodechars(shown[bare[0][1]] if bare else _tex_text(entry))
        if paired:
            soft_bare = sorted(((c, k) for k, c in keys.items()
                                if names[k] == (soft, False)), reverse=True)
            soft_text = _replace_unicodechars(shown[soft_bare[0][1]] if soft_bare else _tex_text(soft))
            text = f"{text} ({soft_text})"
            counts["pairs"] += 1
        else:
            counts["other"] += 1
        # A member with its own entry names its family's label after it, as
        # a link to the family's line: "RPER. (PER.)".
        family = family_of.get(entry) if not paired else None
        # The sort key: the one the author gave with an s form,
        # \\cmds{i\\,C}{i\\,\\CC}, else the name with its letters (_sort_key).
        # Either way as plain text, never TeX code: a macro in a sort key
        # expands differently inside the Tutorial's font environment
        # (\\rightarrow becomes →) and splits the entry, and raw code such
        # as $\\alpha$Misc files among the symbols.
        authored = collections.Counter({k.split("@", 1)[0]: c for k, c in keys.items()
                                        if k != shown[k] and "@" in k})
        if authored:
            sort = _sort_key(_check.canonicalise(re.sub(r'"(.)', r"\\1",
                                                        authored.most_common(1)[0][0]))[0])
        else:
            sort = _sort_key(entry)
        ident = _id(entry)
        lines.append(f"% {entry}")
        if family:
            label_text = _replace_unicodechars(_tex_text(family))
            lines.append(f"\\cnameindexownentry{{{ident}}}{{{text}}}{{{_id(family)}}}{{{label_text}}}")
        else:
            lines.append(f"\\cnameindexentry{{{ident}}}{{{text}}}")
        for key in sorted(keys):
            lines.append(f"\\cnameindexpair{{{key}}}{{{sort}}}{{{ident}}}")
        if paired:
            lines.append(f"\\cnameindexsee{{{_sort_key(soft)}}}{{{soft_text}}}{{{ident}}}")

    for label in sorted(families):
        members = sorted(label_owners[label])
        ident = _id(label)
        lines.append(f"% {label} = {', '.join(members)}")
        lines.append(f"\\cnameindexentry{{{ident}}}{{{_tex_text(label)} "
                     f"({', '.join(_tex_text(m) for m in members)})}}")
        lines.append(f"\\cnameindexfamname{{{ident}}}{{{_tex_text(label)}}}")
        for key in sorted(families[label]):
            lines.append(f"\\cnameindexpair{{{key}}}{{{_sort_key(label)}}}{{{ident}}}")
        for m in members:
            if m in own and m in spellings:
                continue
            if m in own:
                print(f"WARN  \\mfamown{{{m}}}: the text never names it, so it keeps a see line")
            lines.append(f"\\cnameindexseefam{{{_sort_key(m)}}}{{{_tex_text(m)}}}{{{ident}}}")
            counts["members"] += 1
        counts["families"] += 1

    for label in sorted(shared):
        ids = ",".join(_id(t) for t in shared[label])
        lines.append(f"% {label} -> {', '.join(shared[label])}")
        lines.append(f"\\cnameindexseemany{{{_sort_key(label)}}}{{{_tex_text(label)}}}{{{ids}}}")
        counts["shared"] += 1

    # Menus: a name with a glyph or TeX code in it gets the catalog's sort
    # key as well, so "α (menu)" files with the Greek and "⎙ (menu)" with
    # the symbols, in the calculator's order.
    menus: dict[str, tuple[str, str]] = {}
    for tex in args.tex:
        for key, basis, text in menu_keys(Path(tex)):
            if key in menus or (basis.isascii() and not re.search(r"[\\\\${]", basis)):
                continue
            name, _ok = _check.canonicalise(re.sub(r'"(.)', r"\\1", basis))
            menus[key] = (_sort_key(name) + " (menu)", text)
    for key in sorted(menus):
        sort, text = menus[key]
        lines.append(f"\\cnameindexmenusort{{{key}}}{{{sort}}}{{{text}}}")
        counts["menus"] += 1

    head = ("% Generated by docs/refdb47/tools/refdb47-index-pairs.py (make refdb47-index-pairs).\n"
            "% Do not edit: every spelling of a command, its other name included,\n"
            "% files its index pages under one entry. See the script for the rule.\n")
    Path(args.out).write_text(head + "\n".join(lines) + "\n", encoding="utf-8")
    print(f"WROTE  {args.out}: {counts['pairs'] + counts['other']} entries, "
          f"{counts['pairs']} of them name pairs, "
          f"{counts['shared']} shared labels with a see line, "
          f"{counts['families']} families ({counts['members']} members as see lines), "
          f"{counts['menus']} menu sort keys")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
