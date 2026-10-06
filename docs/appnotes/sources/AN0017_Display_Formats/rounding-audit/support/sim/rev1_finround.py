#!/usr/bin/env python3
# Report revision 1, FIN display rounding: which mode rounds the displayed value while a FIN menu is open. Builds: F = ae75880a9 (runF, control),
# MG = the simulated merge tree rev1-suite/merged copied to rev1-sim/merged (runMG). Every run t47 --reset, cwd the build's run folder.
# Three mode sets separate the candidates: half even 0 gives 3.14/3.14 and 2.34/2.34, half up 1 gives 3.15/3.14 and 2.35/2.34, towards zero 4 gives 3.14/3.13 and
# 2.34/2.33. Each case writes an X line capture; the captures are stacked into one PNG per build for reading, and displayFormat is read from a savest.
import os, struct, subprocess, zlib

SIM = "/Users/jacomostert/c43/_Project_Improvements/_scratch/rev1-sim/"
CAP = SIM + "cap/X/"
BUILDS = [("F", "runF"), ("MG", "runMG")]
MODESETS = [("a", 0, 0, 1), ("b", 0, 4, 1), ("c", 4, 0, 1), ("d", 0, 0, 4), ("e", 4, 0, 0)]   # tag, FRM, RM, DRM
FORMATS = [("sig", "flag TRL0 1; sig 2", "flag TRL0 1; f.fsig 2", ("3.145", "3.135")),
           ("fix", "fix 2", "f.ffix 2", ("2.345", "2.335"))]


def run(folder, dsl):
  out = subprocess.run(["./t47", "--reset", "--exec", dsl], cwd=SIM + folder, capture_output=True, text=True, errors="replace")
  return [l for l in (out.stdout + out.stderr).splitlines() if l.startswith("P|") or "rror" in l or "not found" in l or "invalid" in l.lower()]


def bmp_rows(path):
  data = open(path, "rb").read()
  off, w, h, bpp = struct.unpack_from("<I", data, 10)[0], struct.unpack_from("<i", data, 18)[0], struct.unpack_from("<i", data, 22)[0], struct.unpack_from("<H", data, 28)[0]
  stride = ((w * bpp + 31) // 32) * 4
  rows = []
  for y in range(abs(h)):
    r = (abs(h) - 1 - y) if h > 0 else y
    rows.append([(data[off + r * stride + x // 8] >> (7 - x % 8)) & 1 for x in range(w)])
  return w, rows


def stack_png(paths, out):
  allrows, w = [], 400
  for p in paths:
    w, rows = bmp_rows(p)
    allrows += rows + [[1] * w]      # a ruled line between the bands
  raw = b"".join(b"\x00" + bytes(0 if b else 255 for b in r) for r in allrows)
  def chunk(t, d):
    return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
  png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, len(allrows), 8, 0, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
  open(out, "wb").write(png)


for bname, folder in BUILDS:
  order = []
  for mtag, frm, rm, drm in MODESETS:
    for menu in ("none", "TVM"):
      for ftag, plain, finfmt, vals in FORMATS:
        for v in vals:
          name = "%s_%s_%s_%s_%s" % (bname, mtag, menu, ftag, v.replace(".", ""))
          fmt = plain if menu == "none" else finfmt
          opener = "" if menu == "none" else "menu TVM; "
          sav = CAP + name + ".sav"
          dsl = ("nim %d; drm; nim %d; f.frm=; nim %d; rm; %s%s; nim %s; press ENTER; snapx %s%s; savest %s; rm#; puts \"P|RM#=[reg X]\"; dropx; drm#; puts \"P|DRM#=[reg X]\"; dropx; "
                 "f.frm#; puts \"P|FRM#=[reg X]\"; dropx; exitall; rm#; puts \"P|after_exitall RM#=[reg X]\"; dropx; drm#; puts \"P|DRM#=[reg X]\"; dropx; "
                 "f.frm#; puts \"P|FRM#=[reg X]\"" % (drm, frm, rm, opener, fmt, v, CAP, name, sav))
          out = run(folder, dsl)
          fmtline = ""
          if os.path.exists(sav):
            L = open(sav).read().split("\n")
            fmtline = "displayFormat %s digits %s" % (L[L.index("displayFormat") + 1], L[L.index("displayFormatDigits") + 1])
          print("%-26s FRM %d RM %d DRM %d  %s  | %s" % (name, frm, rm, drm, fmtline, " ".join(o[2:] for o in out if o.startswith("P|"))))
          order.append(CAP + name + ".bmp")
  print("DSL template: nim <drm>; drm; nim <frm>; f.frm=; nim <rm>; rm; [menu TVM;] <fmt>; nim <v>; press ENTER; snapx <cap>; savest <sav>; reads; exitall; reads")
  stack_png(order, CAP + "stack_%s.png" % bname)
  print("stack order for %s:" % bname)
  for i, p in enumerate(order):
    print("  %2d %s" % (i, os.path.basename(p)))
