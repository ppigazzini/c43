#!/usr/bin/env python3
# Writes each drm_*_cov.txt of <src dir> to <out dir> with RMODE=0 changed to RMODE=1 on the header In: lines only, the In: lines before the first Func:
# or Item: line, and prints each changed line. Every other line is unchanged. Usage: rev1_rmode1.py <src dir> <out dir>
import os, sys

src_dir, out_dir = sys.argv[1], sys.argv[2]
os.makedirs(out_dir, exist_ok=True)
for name in sorted(f for f in os.listdir(src_dir) if f.startswith("drm_") and f.endswith("_cov.txt")):
  lines = open(os.path.join(src_dir, name), encoding="utf-8").read().split("\n")
  changed = []
  for i, l in enumerate(lines):
    if l.startswith("Func:") or l.startswith("Item:"):
      break
    if l.startswith("In:") and "RMODE=0" in l:
      lines[i] = l.replace("RMODE=0", "RMODE=1")
      changed.append(i + 1)
  open(os.path.join(out_dir, name), "w", encoding="utf-8").write("\n".join(lines))
  print("%-18s header lines changed: %s" % (name[:-4], changed))
