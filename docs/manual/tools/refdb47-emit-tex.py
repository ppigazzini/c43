#!/usr/bin/env python3
"""Emit ready-to-`\\input` LaTeX snippets from RefDB47 TSV exports.

Companion to `tools/refdb47-check-*.py`: those tools *validate* the
manual against `docs/refdb47/data/`, this one *generates* small
snippets from the same source so chapter authors don't have to
hand-write tables that the data already pins down.

Four sub-commands:

  key-reach VERB [--layouts LAY1,LAY2,…]
    For a catalog verb (matched against item_enum or
    item_softmenu_name in keyboard.utf8.tsv), emit a tabularx of
    (layout, key_id, layer, label) rows showing where the verb is
    bound. Defaults to all 10 layouts.

  menu-pages MENU_A MENU_B
    Side-by-side tabularx of two menus' (page, slot, label) rows.
    Used to compare e.g. TRG_C47 vs TRG to show the C47-vs-R47
    page-layout split.

  layout LAYOUT [--style table|sketch]
    Per-key reference for one keyboard layout.
      --style table  (default): tabularx of (key_id, primary,
                     f-shifted, g-shifted, alpha-shifted) labels.
      --style sketch: TikZ scaffold following the
                     layout of the old manual sketch (ch. 30 now draws
                     the maps of c47keys.sty);
                     coordinates and styles need hand-tuning.

  verb-card VERB
    Compact "everything known about this verb" summary: catalog name,
    softmenu name, what it does, every menu hit, every key binding.

    The two documentation columns travel together and mean different
    things, so the card keeps them apart rather than merging them.
    `doc_source` is the c47 firmware's own inline comment, refreshed on
    every `refdb47 ingest firmware`; `doc_curated` is hand-written
    prose that survives re-ingest by design. Both are always printed,
    empty or not, so a missing upstream comment reads as a fact about
    the firmware rather than as a gap in this card. They are the only
    place the exports say what a verb *does* -- names, menus and key
    bindings say only where it is -- and until this card printed them,
    nothing under tools/ read either column.

Cache modes:
  default          read docs/refdb47/data/*.utf8.tsv
  --refresh        run `make refdb47-data` first, then read
  --source firmware
                   bypass the cache: run `tools/refdb47 export
                   tsv` into a tempdir and read from there.

Exit codes:
  0  snippet emitted
  1  bad input (verb/menu/layout not found in data)
  2  setup error (missing TSV cache, can't run refresh)
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

_TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(_TOOLS_DIR))
from lib.latex_escape import escape  # noqa: E402
from lib.tsv_io import read_tsv  # noqa: E402

LAYOUTS_ALL = [
    "C47", "D47", "DM42", "E47", "N47",
    "R47bk_fg", "R47f_g", "R47fg_bk", "R47fg_g", "V47",
]

# Layer order for sorting: primary first, then shift layers, then alpha.
_LAYER_ORDER = {
    "primary": 0,
    "f_shifted": 1,
    "g_shifted": 2,
    "fg_shifted": 3,
    "alpha": 4,
    "alpha_f_shifted": 5,
    "alpha_g_shifted": 6,
}


# ---------------------------------------------------------------------------
# Cache management
# ---------------------------------------------------------------------------

def _refresh_cache() -> None:
    """Run `make refdb47-data` from docs/manual/; it rewrites the tracked tables."""
    try:
        subprocess.run(["make", "refdb47-data"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"ERROR: `make refdb47-data` failed: {e}", file=sys.stderr)
        sys.exit(2)


def _firmware_source_to_tempdir() -> Path:
    """Run `tools/refdb47 export tsv` into a tempdir, return its path."""
    tmp = Path(tempfile.mkdtemp(prefix="refdb47_emit_"))
    try:
        subprocess.run(
            ["tools/refdb47", "export", "tsv", "--out-dir", str(tmp)],
            check=True,
        )
    except subprocess.CalledProcessError as e:
        print(
            f"ERROR: `tools/refdb47 export tsv` failed: {e}",
            file=sys.stderr,
        )
        sys.exit(2)
    return tmp


# ---------------------------------------------------------------------------
# Sub-commands
# ---------------------------------------------------------------------------

def cmd_key_reach(args: argparse.Namespace, base_dir: Path | None) -> int:
    verb = args.verb
    if args.layouts == "all":
        wanted = set(LAYOUTS_ALL)
    else:
        wanted = {s.strip() for s in args.layouts.split(",") if s.strip()}
        unknown = wanted - set(LAYOUTS_ALL)
        if unknown:
            print(
                f"ERROR: unknown layout(s): {sorted(unknown)} "
                f"(valid: {LAYOUTS_ALL})",
                file=sys.stderr,
            )
            return 1

    rows: list[tuple[str, str, str, str]] = []
    for r in read_tsv("keyboard", base_dir=base_dir):
        if r["layout"] not in wanted:
            continue
        if r["item_enum"] != verb and r["item_softmenu_name"] != verb:
            continue
        rows.append((
            r["layout"],
            r["key_id"],
            r["layer"],
            r["raw_token"] or r["item_softmenu_name"] or r["item_enum"],
        ))

    if not rows:
        print(
            f"ERROR: verb {verb!r} not bound in any of the requested "
            f"layouts ({sorted(wanted)}).",
            file=sys.stderr,
        )
        return 1

    rows.sort(key=lambda t: (LAYOUTS_ALL.index(t[0]), int(t[1]), _LAYER_ORDER.get(t[2], 99)))

    out: list[str] = []
    out.append(f"% Auto-generated by tools/refdb47-emit-tex.py key-reach {verb}")
    out.append(r"\begin{tabularx}{\linewidth}{l r l X}")
    out.append(r"\toprule")
    out.append(r"Layout & Key & Layer & Label \\")
    out.append(r"\midrule")
    for layout, key_id, layer, label in rows:
        out.append(
            f"{escape(layout)} & {key_id} & "
            f"{escape(layer)} & {escape(label)} \\\\"
        )
    out.append(r"\bottomrule")
    out.append(r"\end{tabularx}")
    _write_or_stdout(args, "\n".join(out))
    return 0


def cmd_menu_pages(args: argparse.Namespace, base_dir: Path | None) -> int:
    menu_a, menu_b = args.menu_a, args.menu_b
    # Collect (page, slot, label) per menu. The variant column is C47 /
    # R47v0..R47v3 etc.; menu-pages doesn't filter by variant since the
    # canonical question is "which menu carries which item on each page",
    # not "which variant". Caller picks distinct menu *names* (e.g.
    # TRG_C47 vs TRG) to surface the difference.
    by_menu: dict[str, list[tuple[int, int, str]]] = {menu_a: [], menu_b: []}
    for r in read_tsv("menus", base_dir=base_dir):
        m = r["menu"]
        if m not in by_menu:
            continue
        if r["kind"] == "null":
            continue
        label = r["item_softmenu_name"] or r["raw_token"]
        if not label:
            continue
        by_menu[m].append((int(r["page"]), int(r["slot"]), label))

    if not by_menu[menu_a] and not by_menu[menu_b]:
        print(
            f"ERROR: neither menu {menu_a!r} nor {menu_b!r} found in data",
            file=sys.stderr,
        )
        return 1

    for m in (menu_a, menu_b):
        by_menu[m].sort()
        # dedupe — the same (variant × menu × page × slot) row is repeated
        # once per variant when the binding is identical across variants.
        seen: set[tuple[int, int, str]] = set()
        deduped: list[tuple[int, int, str]] = []
        for t in by_menu[m]:
            if t not in seen:
                seen.add(t)
                deduped.append(t)
        by_menu[m] = deduped

    out: list[str] = []
    out.append(
        f"% Auto-generated by tools/refdb47-emit-tex.py "
        f"menu-pages {menu_a} {menu_b}"
    )
    out.append(r"\begin{tabularx}{\linewidth}{l r r X | r r X}")
    out.append(r"\toprule")
    out.append(
        f"& \\multicolumn{{3}}{{c}}{{{escape(menu_a)}}} "
        f"& \\multicolumn{{3}}{{c}}{{{escape(menu_b)}}} \\\\"
    )
    out.append(
        r"\# & Page & Slot & Label & Page & Slot & Label \\"
    )
    out.append(r"\midrule")
    n = max(len(by_menu[menu_a]), len(by_menu[menu_b]))
    for i in range(n):
        a = by_menu[menu_a][i] if i < len(by_menu[menu_a]) else ("", "", "")
        b = by_menu[menu_b][i] if i < len(by_menu[menu_b]) else ("", "", "")
        out.append(
            f"{i+1} & {a[0]} & {a[1]} & {escape(a[2])} "
            f"& {b[0]} & {b[1]} & {escape(b[2])} \\\\"
        )
    out.append(r"\bottomrule")
    out.append(r"\end{tabularx}")
    _write_or_stdout(args, "\n".join(out))
    return 0


def cmd_layout(args: argparse.Namespace, base_dir: Path | None) -> int:
    layout = args.layout
    if layout not in LAYOUTS_ALL:
        print(
            f"ERROR: unknown layout {layout!r} (valid: {LAYOUTS_ALL})",
            file=sys.stderr,
        )
        return 1

    # Build (key_id → {layer → label}) for this layout, plus (key_id →
    # (row, col)) for sketch-style coordinate scaffolding.
    by_key: dict[int, dict[str, str]] = {}
    rc_by_key: dict[int, tuple[int, int]] = {}
    for r in read_tsv("keyboard", base_dir=base_dir):
        if r["layout"] != layout:
            continue
        kid = int(r["key_id"])
        label = r["raw_token"] or r["item_softmenu_name"] or r["item_enum"]
        by_key.setdefault(kid, {})[r["layer"]] = label
        if r["layer"] == "primary":
            rc_by_key[kid] = (int(r["row"]), int(r["col"]))

    if not by_key:
        print(f"ERROR: no keys found for layout {layout!r}", file=sys.stderr)
        return 1

    if args.style == "table":
        return _emit_layout_table(layout, by_key, args)
    return _emit_layout_sketch(layout, by_key, rc_by_key, args)


def _emit_layout_table(
    layout: str,
    by_key: dict[int, dict[str, str]],
    args: argparse.Namespace,
) -> int:
    out: list[str] = []
    out.append(
        f"% Auto-generated by tools/refdb47-emit-tex.py "
        f"layout {layout} --style table"
    )
    out.append(r"\begin{tabularx}{\linewidth}{r X X X X}")
    out.append(r"\toprule")
    out.append(r"Key & Primary & f-shift & g-shift & Alpha \\")
    out.append(r"\midrule")
    for kid in sorted(by_key):
        layers = by_key[kid]
        out.append(
            f"{kid} "
            f"& {escape(layers.get('primary', ''))} "
            f"& {escape(layers.get('f_shifted', ''))} "
            f"& {escape(layers.get('g_shifted', ''))} "
            f"& {escape(layers.get('alpha', ''))} "
            r"\\"
        )
    out.append(r"\bottomrule")
    out.append(r"\end{tabularx}")
    _write_or_stdout(args, "\n".join(out))
    return 0


def _emit_layout_sketch(
    layout: str,
    by_key: dict[int, dict[str, str]],
    rc_by_key: dict[int, tuple[int, int]],
    args: argparse.Namespace,
) -> int:
    # Coordinates come from (row, col) in keyboard.utf8.tsv (collected
    # by cmd_layout). Hand-tune spacing and per-key styles to match
    # the keyboard maps of docs/styles/c47keys.sty.
    out: list[str] = []
    out.append(
        f"% Auto-generated by tools/refdb47-emit-tex.py "
        f"layout {layout} --style sketch"
    )
    out.append(
        f"% Scaffold only — hand-tune coordinates, styles, "
        f"and screen mockup by hand (see the maps in c47keys.sty)."
    )
    out.append(r"\begin{tikzpicture}[")
    out.append(r"  k/.style={draw, minimum width=12mm, minimum height=8mm, font=\small},")
    out.append(r"  yel/.style={font=\tiny, text=orange!70!black},")
    out.append(r"  blu/.style={font=\tiny, text=blue!60!black},")
    out.append(r"]")
    out.append(r"% (row, col) come from refdb47 keyboard.utf8.tsv;")
    out.append(r"% multiply by spacing then tweak by hand.")
    out.append(r"\foreach \kid/\r/\c/\m/\f/\g in {%")
    rows_out: list[str] = []
    for kid in sorted(by_key):
        if kid not in rc_by_key:
            continue
        row, col = rc_by_key[kid]
        layers = by_key[kid]
        m = layers.get("primary", "").replace(",", r"{,}")
        f = layers.get("f_shifted", "").replace(",", r"{,}")
        g = layers.get("g_shifted", "").replace(",", r"{,}")
        rows_out.append(f"  {kid}/{row}/{col}/{{{m}}}/{{{f}}}/{{{g}}}")
    out.append(",\n".join(rows_out) + "%")
    out.append(r"}{")
    out.append(r"  \node[k] (k\kid) at (\c*1.4, -\r*1.1) {\m};")
    out.append(r"  \node[yel, above=0.5pt of k\kid] {\f};")
    out.append(r"  \node[blu, below=0.5pt of k\kid] {\g};")
    out.append(r"}")
    out.append(r"\end{tikzpicture}")
    _write_or_stdout(args, "\n".join(out))
    return 0


def cmd_verb_card(args: argparse.Namespace, base_dir: Path | None) -> int:
    verb = args.verb
    # 1. items.utf8.tsv: find catalog and softmenu names, and what the
    #    verb actually does.
    cat = sm = enum = ""
    doc_source = doc_curated = ""
    for r in read_tsv("items", base_dir=base_dir):
        if (
            r["catalog_name"] == verb
            or r["softmenu_name"] == verb
            or r["enum_name"] == verb
        ):
            cat = r["catalog_name"]
            sm = r["softmenu_name"]
            enum = r["enum_name"]
            doc_source = r.get("doc_source", "").strip()
            doc_curated = r.get("doc_curated", "").strip()
            break
    if not enum:
        print(f"ERROR: verb {verb!r} not in items.utf8.tsv", file=sys.stderr)
        return 1

    # 2. menus.utf8.tsv: every (menu, page, slot) hit.
    menu_hits: list[tuple[str, int, int]] = []
    seen_m: set[tuple[str, int, int]] = set()
    for r in read_tsv("menus", base_dir=base_dir):
        if r["item_enum"] != enum and r["item_softmenu_name"] != verb:
            continue
        key = (r["menu"], int(r["page"]), int(r["slot"]))
        if key in seen_m:
            continue
        seen_m.add(key)
        menu_hits.append(key)
    menu_hits.sort()

    # 3. keyboard.utf8.tsv: every (layout, key_id, layer) binding.
    key_hits: list[tuple[str, int, str]] = []
    seen_k: set[tuple[str, int, str]] = set()
    for r in read_tsv("keyboard", base_dir=base_dir):
        if r["item_enum"] != enum and r["item_softmenu_name"] != verb:
            continue
        key = (r["layout"], int(r["key_id"]), r["layer"])
        if key in seen_k:
            continue
        seen_k.add(key)
        key_hits.append(key)
    key_hits.sort(key=lambda t: (LAYOUTS_ALL.index(t[0]) if t[0] in LAYOUTS_ALL else 99, t[1], _LAYER_ORDER.get(t[2], 99)))

    out: list[str] = []
    out.append(f"% Auto-generated by tools/refdb47-emit-tex.py verb-card {verb}")
    out.append(r"\begin{description}")
    # \cmd and \cmdmenu, not \texttt: these are the two names the
    # manual's own vocabulary exists for, and refdb47-check-commands
    # validates their arguments against exactly these columns. Emitting
    # \texttt would put generated snippets outside the checker -- it
    # scans \cmd/\cmdmenu/\menu and nothing else -- and re-introduce
    # the \texttt{DISPLAY-NAME} population that was swept out on
    # 2026-08-15 (then in h2x/c47-wiki, tex/DONE.md). The indexing forms are deliberate: a
    # verb card is where a reader wants the command index to point.
    #
    # The enum stays \texttt. ITM_MULPI2 is a C identifier, not a name
    # anyone sees on the calculator, and c47names has no macro for it.
    # Same reasoning keeps the menu and layout columns below as plain
    # text: `TRG_C47`, `AngleConv_43S`, `R47bk_fg` are softmenus.c and
    # assign.c array names, not display names, so \menu{} would be
    # wrong there and the checker would rightly reject them.
    out.append(f"\\item[Catalog name] \\cmd{{{escape(cat)}}}")
    out.append(f"\\item[Softmenu name] \\cmdmenu{{{escape(sm)}}}")
    out.append(f"\\item[Enum] \\texttt{{{escape(enum)}}}")
    out.append(r"\end{description}")

    # What it does comes before where it lives: a reader looking a verb
    # up usually wants the behaviour, and the menu/key tables answer a
    # different question.
    #
    # BOTH columns are always printed, empty or not. Dropping an empty
    # one would make "the firmware row carries no comment" look
    # identical to "this card does not report firmware comments", and
    # the first of those is a fact worth seeing -- it is the difference
    # between a verb nobody has documented upstream and one this card
    # simply skipped.
    out.append(r"\paragraph{Firmware comment}\leavevmode")
    out.append(escape(doc_source) if doc_source else r"\emph{none in the c47 source}")
    out.append(r"\paragraph{Curated description}\leavevmode")
    out.append(escape(doc_curated) if doc_curated else r"\emph{none written}")

    if menu_hits:
        out.append(r"\paragraph{Menu hits}\leavevmode")
        out.append(r"\begin{tabularx}{\linewidth}{l r r}")
        out.append(r"\toprule")
        out.append(r"Menu & Page & Slot \\")
        out.append(r"\midrule")
        for menu, page, slot in menu_hits:
            out.append(f"{escape(menu)} & {page} & {slot} \\\\")
        out.append(r"\bottomrule")
        out.append(r"\end{tabularx}")
    else:
        out.append(r"\paragraph{Menu hits} \emph{none}")

    if key_hits:
        out.append(r"\paragraph{Key bindings}\leavevmode")
        out.append(r"\begin{tabularx}{\linewidth}{l r X}")
        out.append(r"\toprule")
        out.append(r"Layout & Key & Layer \\")
        out.append(r"\midrule")
        for layout, key_id, layer in key_hits:
            out.append(
                f"{escape(layout)} & {key_id} & "
                f"{escape(layer)} \\\\"
            )
        out.append(r"\bottomrule")
        out.append(r"\end{tabularx}")
    else:
        out.append(r"\paragraph{Key bindings} \emph{none}")

    _write_or_stdout(args, "\n".join(out))
    return 0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _write_or_stdout(args: argparse.Namespace, content: str) -> None:
    if args.output:
        Path(args.output).write_text(content + "\n", encoding="utf-8")
        print(
            f"Wrote {len(content.splitlines())} lines to {args.output}",
            file=sys.stderr,
        )
    else:
        print(content)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="refdb47-emit-tex",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument(
        "--refresh", action="store_true",
        help="run `make refdb47-data` before reading the cache",
    )
    p.add_argument(
        "--source", choices=["cache", "firmware"], default="cache",
        help=(
            "cache (default) uses docs/refdb47/data/; "
            "firmware bypasses the cache and runs `tools/refdb47 "
            "export tsv` into a tempdir"
        ),
    )
    p.add_argument(
        "--output", "-o",
        help="write snippet to this file (default: stdout)",
    )

    sub = p.add_subparsers(dest="cmd", required=True)

    s_kr = sub.add_parser("key-reach", help="per-layout key binding for a verb")
    s_kr.add_argument("verb")
    s_kr.add_argument(
        "--layouts", default="all",
        help=f"comma-separated layout names; 'all' = {','.join(LAYOUTS_ALL)}",
    )

    s_mp = sub.add_parser("menu-pages", help="side-by-side menu page comparison")
    s_mp.add_argument("menu_a")
    s_mp.add_argument("menu_b")

    s_la = sub.add_parser("layout", help="per-key reference for one layout")
    s_la.add_argument("layout")
    s_la.add_argument(
        "--style", choices=["table", "sketch"], default="table",
    )

    s_vc = sub.add_parser(
        "verb-card", help="what a verb does, and everywhere it appears"
    )
    s_vc.add_argument("verb")

    args = p.parse_args(argv)

    if args.refresh:
        _refresh_cache()

    if args.source == "firmware":
        base_dir = _firmware_source_to_tempdir()
    else:
        base_dir = None  # tsv_io default = docs/refdb47/data

    if args.cmd == "key-reach":
        return cmd_key_reach(args, base_dir)
    if args.cmd == "menu-pages":
        return cmd_menu_pages(args, base_dir)
    if args.cmd == "layout":
        return cmd_layout(args, base_dir)
    if args.cmd == "verb-card":
        return cmd_verb_card(args, base_dir)
    p.error(f"unknown sub-command: {args.cmd}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
