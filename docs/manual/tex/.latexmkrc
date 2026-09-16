# latexmkrc for the C47/R47 manual.
#
# Usage:
#   latexmk            build (runs lualatex until refs converge, typically 3x)
#   latexmk -pvc       continuous preview: rebuild whenever a source changes
#   latexmk -c         remove aux files (keep the PDF)
#   latexmk -C         remove aux files AND the PDF
#
# The thin Makefile wraps these as `make pdf / watch / clean / distclean`.

# Build engine: lualatex (pdf_mode = 4), producing PDF directly — no
# .xdv/xdvipdfmx second step.
#
# Migrated from xelatex 2026-08-05. Two reasons, in order of weight:
#
#  1. Upstream c43's application-note design language
#     (docs/appnotes/sources/style/c47appnote.sty) is LuaTeX-only. Sharing
#     one design language with the appnotes is only possible on this
#     engine; under xelatex it would have to be re-implemented and kept in
#     sync by hand indefinitely.
#  2. LuaTeX writes a cleaner PDF text layer — the ff/fi/fl ligatures come
#     back out of `pdftotext` as ASCII rather than as U+FB00-block glyphs
#     (26 of them under xelatex, 0 here). This repo requires content to
#     survive copy-paste into `rejig`, so that matters.
#
# Measured cost of the switch: three passes go 13.1s -> 20.4s locally
# (1.55x). In CI that is ~27s -> ~42s of a ~153s job, because the image
# pull dominates. Verified equal on what matters: zero `Missing
# character` warnings, the C47 firmware TTF still embeds, same 34 fonts.
# Paragraphs reflow slightly (221 -> 220 pages) — engines break
# differently; that is expected, not a defect.
$pdf_mode = 4;

# Pass -shell-escape so the engine can shell out for fonts and helpers.
$lualatex = 'lualatex -shell-escape -interaction=nonstopmode -file-line-error %O %S';

# Only build the top-level document, ignore stray chapter files at the root.
@default_files = ('C47_R47_calc.tex');

# Also clean these on `latexmk -c` (latexmk's default list is conservative).
$clean_ext = 'bbl run.xml synctex.gz fls fdb_latexmk';
