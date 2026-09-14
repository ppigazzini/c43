#!/usr/bin/env python3
"""Crop a PDF to one page size for every page, with every page in the same place.

Ghostscript measures the ink of each page.  One window is then taken for the whole file, the union
of every page's ink plus the margin, and every page is shown through that same window.  The window
never moves, so a page's text sits exactly where the page before it sat, and the type is the same
size throughout.

    pdfcrop-uniform.py <in.pdf> <out.pdf> [side margin in mm, default 5] [top and bottom, default same]

The window is measured per file, so one document's page size is not another's.  Its height holds every
page's ink.  Its width is taken at a percentile of the pages, so a page wider than the file around it
loses a little at the edge instead of setting the width for every page.  Each such page is named, with
what it loses, at the end of the report.

Ghostscript writes the window as the CropBox of every page and leaves the page coordinates as they are.
The pages are rewritten, not placed into a new document, so the links and the bookmarks of the source
work in the cropped file and every link lands where it lands in the source.  pdfpages, and pdfjam built
on it, drop both.
"""
import os
import subprocess
import sys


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

    # The width of the window is taken at the 98th percentile of the pages, not at the widest page, so
    # two pages in a hundred may lose a little at the edge. One table wider than the rest of the file
    # used to set the window for every page, and the overhang correction below then put that width back
    # as white on the other side. Height is still the full union: a page cut off at the foot is a page
    # with a line missing, which is not the same trade.
    # Two pages in a hundred is under one page in a file of fifty, and the percentile then takes the
    # widest page and trims nothing at all. One page is the minimum, so a short file gets the same
    # treatment as a long one. Under three pages there is no percentile worth taking and none is taken.
    lo, hi = 0.02, 0.98
    xs0 = sorted(b[0] for b in boxes)
    xs1 = sorted(b[2] for b in boxes)
    end = len(boxes) - 1
    trim = 0 if len(boxes) < 3 else max(1, int(round((1.0 - hi) * len(boxes))))
    ink = [xs0[trim], min(b[1] for b in boxes),
           xs1[end - trim], max(b[3] for b in boxes)]

    # Ink that sticks out past the body text on one side only. The section numbers hang into the left
    # margin of a note, and a wide table runs past the right of the measure in the manual. Left alone,
    # the window holds that ink on one side and the text sits off centre on every page.
    #
    # The body text edge is read at a percentile of the page edges, not at the extreme: a part title or
    # a centred figure starts further in still, and one such page taken as the text edge puts its whole
    # indent on the other side of every page in the file. Measured on the manual 2026-09-13: 240 of 259
    # pages start at 74.2 pt and one part title at 267.6, so the maximum gave a 198 pt overhang against
    # the 5 pt the percentile gives.
    #
    # Whatever sticks out on one side is then added to the other, so the white each side of the body
    # text is the same. The page grows by the two overhangs together and by nothing else.
    lefts = sorted(b[0] for b in boxes)
    rights = sorted(b[2] for b in boxes)
    last = len(boxes) - 1
    text_left = lefts[min(last, int(round(0.95 * last)))]
    text_right = rights[min(last, int(round(0.05 * last)))]
    over_left = max(0.0, text_left - ink[0])
    over_right = max(0.0, ink[2] - text_right)

    x0, y0 = ink[0] - over_right - side_bp, ink[1] - updown_bp
    x1, y1 = ink[2] + over_left + side_bp, ink[3] + updown_bp
    width, height = x1 - x0, y1 - y0

    # The window is the CropBox of every page, in the coordinates of the source, so the link rectangles and the link
    # destinations need no change. A second run with -dUseCropBox would make the window the MediaBox too, but it moves the
    # page origin and the rectangles with it and leaves every destination where it was, so a link lands up to the window
    # offset away from its target. Ghostscript re-encodes some colour images as JPEG by default; the image settings keep
    # them Flate encoded and do not downsample, and a JPEG in the source is copied unchanged.
    mark = '[/CropBox [%.3f %.3f %.3f %.3f] /PAGES pdfmark' % (x0, y0, x1, y1)
    subprocess.run(['gs', '-q', '-dBATCH', '-dNOPAUSE', '-dSAFER', '-sDEVICE=pdfwrite', '-dAutoRotatePages=/None',
                    '-dAutoFilterColorImages=false', '-dColorImageFilter=/FlateEncode', '-dDownsampleColorImages=false',
                    '-dAutoFilterGrayImages=false', '-dGrayImageFilter=/FlateEncode', '-dDownsampleGrayImages=false',
                    '-dDownsampleMonoImages=false', '-o', out, '-c', mark, '-f', src], check=True, capture_output=True)

    print('%d pages, page %.1f x %.1f pt, %.1f mm of white at the sides and %.1f top and bottom, '
          'the same window on every page' % (len(boxes), width, height, side, updown))
    print('window: ink %.2f %.2f %.2f %.2f, body text %.2f to %.2f, %.1f pt added left and %.1f right'
          % (ink[0], ink[1], ink[2], ink[3], text_left, text_right, over_right, over_left))

    # Name every page the width window cuts, and by how much. The window is taken at a percentile, so
    # a page wider than the rest loses its edge instead of setting the width for the whole file. In
    # yellow on a terminal, plain when the output is redirected, so a build log stays readable.
    clipped = []
    for n, b in enumerate(boxes, 1):
        lost = max(0.0, x0 - b[0]) + max(0.0, b[2] - x1)
        if lost > 0.5:
            clipped.append((n, lost))
    if clipped:
        pct = '%g' % (hi * 100)
        head = ('width window at the %sth percentile: %d of %d pages lose ink at the side'
                % (pct, len(clipped), len(boxes)))
        rows = ', '.join('p%d %.1f pt' % (n, lost) for n, lost in clipped)
        if sys.stdout.isatty():
            print('\033[33m%s\033[0m' % head)
            print('\033[33m%s\033[0m' % rows)
        else:
            print(head)
            print(rows)


main()
