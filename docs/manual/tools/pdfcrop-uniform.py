#!/usr/bin/env python3
"""Crop a PDF to one page size for every page, with the ink centred on each one.

Ghostscript measures the ink of each page. Every page then gets the same page size, which keeps
the enlargement equal throughout: a per-page crop shrinks a sparse page and blows its text up.
Each page is shown through a window of that size, centred on its own ink, so the white is even
left and right.

    pdfcrop-uniform.py <in.pdf> <out.pdf> [margin in mm, default 5]

The size is the ink of the PERCENTILE page plus the margin, not the ink of the widest page. One
wide table would otherwise hand its own extra white to every other page in the book. The few
pages above that size are reduced to fit, which is the only way to keep the margin and one page
size at once; the script prints how many are reduced and by how much.

The window is a pdfpages viewport, one \\includepdf per page in a generated LaTeX file, because
neither ready-made tool can place pages this way: pdfcrop takes one box for the whole file, and
pdfjam reads the first page's size and applies it to the rest, which cuts every larger page.
"""
import os
import shutil
import subprocess
import sys
import tempfile

# The page whose ink sets the size. 100 takes the widest page and reduces nothing.
PERCENTILE = 95


def ink_boxes(path):
    run = subprocess.run(['gs', '-q', '-dBATCH', '-dNOPAUSE', '-dSAFER', '-sDEVICE=bbox', path],
                         capture_output=True, text=True)
    boxes = []
    for line in (run.stdout + run.stderr).splitlines():
        if line.startswith('%%HiResBoundingBox:'):
            boxes.append([float(v) for v in line.split(':')[1].split()])
    if not boxes:
        sys.exit('pdfcrop-uniform: Ghostscript reported no bounding box for %s' % path)
    return boxes


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    src, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    margin = float(sys.argv[3]) if len(sys.argv) == 4 else 5.0
    margin_bp = margin * 72.0 / 25.4

    boxes = ink_boxes(src)
    widths = sorted(b[2] - b[0] for b in boxes)
    heights = sorted(b[3] - b[1] for b in boxes)
    # The size comes from a percentile rather than the widest page, or one wide table hands its
    # own white to all 258 others. The pages above it are reduced to fit, which is the only way
    # to keep both the margin and one page size; the count and the worst reduction are printed.
    cut = min(len(boxes) - 1, int(round(PERCENTILE / 100.0 * (len(boxes) - 1))))
    width = widths[cut] + 2 * margin_bp
    height = heights[cut] + 2 * margin_bp

    body, over = [], []
    for n, b in enumerate(boxes, 1):
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        wide = b[2] - b[0] - (width - 2 * margin_bp)
        tall = b[3] - b[1] - (height - 2 * margin_bp)
        if wide > 0.5 or tall > 0.5:
            over.append((n, max(wide, 0.0), max(tall, 0.0)))
        body.append('\\includepdf[pages={%d},viewport=%.3f %.3f %.3f %.3f,clip,'
                    'noautoscale=true,fitpaper=false]{%s}'
                    % (n, cx - width / 2, cy - height / 2, cx + width / 2, cy + height / 2, src))

    doc = ('\\documentclass{article}\n'
           '\\usepackage[paperwidth=%.3fbp,paperheight=%.3fbp,margin=0bp]{geometry}\n'
           '\\usepackage{pdfpages}\n'
           '\\pagestyle{empty}\n'
           '\\begin{document}\n%s\n\\end{document}\n'
           % (width, height, '\n'.join(body)))

    work = tempfile.mkdtemp(prefix='pdfcrop-uniform-')
    try:
        tex = os.path.join(work, 'crop.tex')
        with open(tex, 'w') as f:
            f.write(doc)
        subprocess.run(['pdflatex', '-interaction=nonstopmode', '-halt-on-error', 'crop.tex'],
                       cwd=work, check=True, capture_output=True)
        shutil.move(os.path.join(work, 'crop.pdf'), out)
    finally:
        shutil.rmtree(work, ignore_errors=True)

    print('%d pages, page %.1f x %.1f pt, %.1f mm of white around the ink of an ordinary page'
          % (len(boxes), width, height, margin))
    print('size taken at the %d%% page' % PERCENTILE)
    if over:
        print('%d page(s) run past that size and are cut. Each one is a fault in the source:'
              % len(over))
        for n, wide, tall in over:
            print('  page %d: %.1f pt over the width, %.1f pt over the height' % (n, wide, tall))
    else:
        print('no page runs past that size')


main()
