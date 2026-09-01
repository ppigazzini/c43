#!/usr/bin/bash
#
# Convert one of this repo's Markdown docs to PDF.
#
#   tools/md2pdf.sh docs/AUTHORS-manual.md
#
# Output lands next to the input, as quarto does by default.
#
# Why this exists rather than a bare `quarto render`: these docs quote
# calculator glyphs and firmware mis-decodes verbatim -- ℂ ⅅ ⅈ ◭ ◮ ⎙ in
# AUTHORS-manual.md, ⁻¹ and xⅢ in refdb47.md -- and those are content,
# not decoration. Naming fonts with the coverage keeps them out of
# typst's later fallback stages, where the substituted shape is
# whatever happens to be found.
#
# typst falls back per glyph rather than per document, so the chain
# still reaches NotoSansMath / NotoSansSymbols for what Noto Sans itself
# lacks. Verified on both docs: every non-ASCII character in the source
# survives into the PDF text layer.
#
# Known cosmetic limit: ◭ (U+25ED) and ◮ (U+25EE) draw near-identically
# at body size, the half-black distinction being lost by the font that
# supplies them. Both appear only in a list of example glyphs, so
# nothing is misread.

set -euo pipefail

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 <file.md>" >&2
    exit 1
fi

if [ ! -f "$1" ]; then
    echo "error: no such file: $1" >&2
    exit 1
fi

command -v quarto >/dev/null 2>&1 || {
    echo "error: quarto not on PATH — see https://quarto.org/docs/download/" >&2
    exit 2
}

quarto render "$1" \
    -M code-fold:true \
    -M papersize:a4 \
    -M mainfont:"Noto Sans" \
    -M monofont:"DejaVu Sans Mono" \
    --to typst
