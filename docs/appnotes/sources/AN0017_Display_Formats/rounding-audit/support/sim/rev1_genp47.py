#!/usr/bin/env python3
# Writes rev1prog.p47 into runF and runS: one program, routines PQ PR PK PJ PP, one END. Hand-built because rejig has no op for items 1317..1325, 1336 and 1337.
import os

SIM = "/Users/jacomostert/c43/_Project_Improvements/_scratch/rev1-sim"


def lbl(name):
  return [1, 253, len(name)] + [ord(c) for c in name]


def lit(n):
  s = str(n)
  return [114, 8, len(s)] + [ord(c) for c in s]


def op(item):
  return [item] if item < 128 else [128 + (item >> 8), item & 255]


RTN = [4]
DRM, DRMQ, RM, RMQ, KEY_DOWN, KEY_CEIL = 1336, 1337, 1325, 2019, 1321, 1322

body = []
body += lbl("PQ") + lit(5) + op(DRM) + op(DRMQ) + RTN                        # DRM from a program, DRM# back to X: expect 5
body += lbl("PR") + lit(3) + op(RM) + op(RMQ) + RTN                          # RM from a program, RM# back to X: expect 3
body += lbl("PK") + lit(1) + op(RM) + op(KEY_DOWN) + op(RMQ) + RTN           # RMODE key towards zero as a step: RM# gives 4 if the step ran, nothing if the run stops
body += lbl("PJ") + lit(2) + op(RM) + op(KEY_CEIL) + op(RMQ) + RTN           # RMODE key ceiling as a step: 5 if it ran
body += lbl("PP") + RTN                                                      # empty routine for the PEM insert count
body += [133, 178]

for side in ("runF", "runS"):
  with open(os.path.join(SIM, side, "rev1prog.p47"), "w") as f:
    f.write("PROGRAM_FILE_FORMAT\n0\nC47_program_file_version\n1\nPROGRAM\n%d\n" % len(body))
    for b in body + [255, 255]:
      f.write("%d\n" % b)
print(len(body), "bytes")
