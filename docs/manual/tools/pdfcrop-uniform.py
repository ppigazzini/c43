#!/usr/bin/env python3
"""Crop a PDF to one page size for every page, with every page in the same place.

Ghostscript measures the ink of each page.  One window is then taken for the whole file, the union
of every page's ink plus the margin, and every page is shown through that same window.  The window
never moves, so a page's text sits exactly where the page before it sat, and the type is the same
size throughout.

    pdfcrop-uniform.py <in.pdf> <out.pdf> [side margin in mm, default 5] [top and bottom, default same]

The window is measured per file, so one document's page size is not another's.  Nothing is cut: the
window is the union of every page's ink, so the widest page sets the size and every other page gets
its extra white on the side the wide page needed.

The window is a pdfpages viewport, one \\includepdf per page in a generated LaTeX file, because
neither ready-made tool can place pages this way: pdfcrop takes one box for the whole file but
writes it as a CropBox the viewer may ignore, and pdfjam reads the first page's size and applies it
to the rest, which cuts every larger page.
"""
import os
import shutil
import subprocess
import sys
import tempfile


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
    if len(sys.argv) not in (3, 4, 5):
        sys.exit(__doc__)
    src, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    side = float(sys.argv[3]) if len(sys.argv) >= 4 else 5.0
    updown = float(sys.argv[4]) if len(sys.argv) == 5 else side
    side_bp, updown_bp = side * 72.0 / 25.4, updown * 72.0 / 25.4

    boxes = ink_boxes(src)
    ink = [min(b[0] for b in boxes), min(b[1] for b in boxes),
           max(b[2] for b in boxes), max(b[3] for b in boxes)]

    # The section numbers hang into the left margin, so the leftmost ink is a number and not the text.
    # A page with no numbered heading shows the text edge itself, and that is the largest left edge in
    # the file. The difference is added on the right, so the white each side of the text is the same.
    hang = max(b[0] for b in boxes) - ink[0]

    x0, y0 = ink[0] - side_bp, ink[1] - updown_bp
    x1, y1 = ink[2] + hang + side_bp, ink[3] + updown_bp
    width, height = x1 - x0, y1 - y0

    body = ['\\includepdf[pages={%d},viewport=%.3f %.3f %.3f %.3f,clip,'
            'noautoscale=true,fitpaper=false]{%s}' % (n, x0, y0, x1, y1, src)
            for n in range(1, len(boxes) + 1)]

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

    print('%d pages, page %.1f x %.1f pt, %.1f mm of white at the sides and %.1f top and bottom, '
          'the same window on every page' % (len(boxes), width, height, side, updown))
    print('window: ink %.2f %.2f %.2f %.2f' % (ink[0], ink[1], ink[2], ink[3]))


main()
