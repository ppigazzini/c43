#!/usr/bin/env python3
# Cut a red-only redline PDF down to the front page plus only the pages that carry latexdiff markup.
#
#   python3 redline-select-changed-pages.py <redline.pdf> <out.pdf> [--pages <file>] [--dpi 30] [--min 5] [--extra 1]
#
# --pages names the page list latexdiff-build.py writes beside the PDF it builds, <name>.pages: the
# pages a change was set on, taken from the build itself. With it no page is scanned, and the colour
# rules below do not apply. Without it, as for a redline built before that list existed, the scan runs.
#
# Why a plain red-pixel scan fails: a document carries its own red that is not markup, and a naive
# detector keeps most of the pages. The document's own red:
#   - orange \mkey / \fmkey f-shift key boxes, on nearly every page,
#   - a red draft watermark where a note has one,
#   - red figure callout circles.
#
# What works: latexdiff markup is bright red. An inserted word is \color{red}, pure red (255,0,0), and a
# changed key or box is wrapped in the \DIF@redback band of appnote-redline-preamble.tex, a light pink
# (255,153,153). Both render with the red channel near full. A document's own coloured boxes are a darker
# red: a manual C47-difference box is salmon (about 192,96,96) and a Caution box header is dark red (about
# 144,0,0). So a markup pixel is
#   R >= 216 and R - G >= 80 and |G - B| <= 30
# which keeps the bright markup and drops the darker boxes: a box fill is below 216, and its edge toward
# white drops below R - G >= 80 before it reaches 216, so a box leaves no pixel at all. The per-page minimum
# is the knob for a note whose own red is bright, a red callout circle or rectangle on a figure the colour
# test cannot tell from markup; a document with markup alone, like the manual, takes a low value such as 5.
#
# Needs poppler (pdftoppm, pdfseparate, pdfunite) and ghostscript (gs). The gs pass is essential:
# pdfunite copies the fonts per page and bloats the file (tens of MB); gs consolidates it to ~1 MB.
#
# Always eye-check the result: a genuine one-word change can sit near the minimum, and a new red
# element in the document would need the rule revisited. Lower --min to keep a thin change, raise it
# to drop stray red.
import sys, os, re, glob, subprocess, tempfile

def read_ppm(path):
  with open(path, "rb") as f:
    data = f.read()
  m = re.match(rb"P6\s+(\d+)\s+(\d+)\s+(\d+)\s", data)
  return data[m.end():]

def markup_pixels(raster):
  n = 0
  for i in range(0, len(raster) - 2, 3):
    r, g, b = raster[i], raster[i + 1], raster[i + 2]
    if r >= 216 and r - g >= 80 and abs(g - b) <= 30:
      n += 1
  return n

def main():
  src, out = sys.argv[1], sys.argv[2]
  dpi = int(_opt("--dpi", 30))
  minpx = int(_opt("--min", 5))
  extra = [int(x) for x in _opt("--extra", "1").split(",") if x]  # always-keep pages, default the front page
  tmp = tempfile.mkdtemp()
  pages = _opt("--pages", "")
  if pages and os.path.exists(pages):
    marked = [int(n) for n in open(pages).read().split()]
    print(f"pages from {pages}: {marked}")
  else:
    marked = scan(src, tmp, dpi, minpx)
  keep = sorted(set(extra) | set(marked))
  print("keep:", keep)
  subprocess.run(["pdfseparate", src, os.path.join(tmp, "p-%d.pdf")], check=True)
  joined = os.path.join(tmp, "joined.pdf")
  subprocess.run(["pdfunite", *[os.path.join(tmp, f"p-{n}.pdf") for n in keep], joined], check=True)
  subprocess.run(["gs", "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.5", "-dPDFSETTINGS=/printer",
                  "-dNOPAUSE", "-dBATCH", "-dQUIET", f"-sOutputFile={out}", joined], check=True)
  print("wrote", out)

def scan(src, tmp, dpi, minpx):
  subprocess.run(["pdftoppm", "-r", str(dpi), src, os.path.join(tmp, "pg")], check=True)
  marked = []
  for p in sorted(glob.glob(os.path.join(tmp, "pg-*.ppm")),
                  key=lambda p: int(re.search(r"pg-(\d+)", p).group(1))):
    num = int(re.search(r"pg-(\d+)", p).group(1))
    c = markup_pixels(read_ppm(p))
    if c >= minpx:
      marked.append(num)
      print(f"page {num}: markup={c}")
  return marked

def _opt(flag, default):
  return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else str(default)

if __name__ == "__main__":
  main()
