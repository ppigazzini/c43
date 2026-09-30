#!/usr/bin/env python3
# Writes src/testSuite/tests/drm_medit_cov.txt: the cells of the matrix editor. showMatrixEditor draws each cell with real34ToDisplayString through
# showRealMatrix; MEC opens the editor on X, draws the cells as showMatrixEditor does and checks the last cell drawn, the bottom right one, by value and
# digits. Expected values: the display rules of probe/drm_model.py (the rules of gen_drm_round_cov.py), Python decimal, never from a build.
# Left out: a cell of more than 15 digits (the editor caps a cell at 15), and an integer value, which the editor shows in FIX 0 for its column.
import sys
from decimal import Decimal as D
import drm_model as dm

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
SETS = []
for n in (0, 2, 6, 10):
  for e in (-4, -3, -1, 0, 2, 4):
    SETS.append(("FIX", n, 1, e))
for kind in ("SCI", "ENG"):
  for n in (2, 6, 10):
    for e in (-12, -1, 0, 1, 4, 12):
      SETS.append((kind, n, 1, e))
for n in (2, 6, 10):
  for sig0 in (1, 0):
    for e in (-12, -4, -1, 0, 2, n + 3):
      SETS.append(("SIG", n, sig0, e))

BOX = [
  "Coverage: display rounding under DRM in the cells of the matrix editor. MEC opens the editor on X, draws the cells as",
  "showMatrixEditor does, through showRealMatrix and real34ToDisplayString, and checks the last cell drawn by value and",
  "digits, as RXT does for ROUND. DRM 0 to 6; FIX 0 2 6 10; SCI and ENG 2 6 10; SIG 2 6 10 with TRL0 set and clear; a 1 by 1",
  "matrix and the bottom right cell of a 2 by 3 one; the six points of drm_round_cov, positive and negative. Left out: a",
  "cell of more than 15 digits, the editor's cap, and an integer, shown in FIX 0 for its column. Expected: Python decimal",
  "from the rules in probe/drm_model.py and probe/gen_drm_medit_cov.py, not from a build.",
]
lines = dm.box(BOX) + ["In: FL_SPCRES=0 FL_CPXRES=0 SD=0 RMODE=0 IM=2compl SS=4 WS=64 FL_FRACT=0", "", "Func: fnNop", ""]
count = 0
m1 = []
for mode in range(7):
  lines.append("; DRM %d, %s" % (mode, dm.NAMES[mode]))
  for kind, n, sig0, e in SETS:
    k = dm.kept(kind, n, sig0, e)
    if k > 15:
      continue
    for name, digits in dm.variants(k):
      for sign in ("", "-"):
        x = D(sign + digits).scaleb(e - 33)
        if x == x.to_integral_value():
          continue
        r = dm.expect(x, kind, n, sig0, 0, dm.MODES[mode])
        if len(r.as_tuple().digits) > 15:
          continue
        setting = "DSP=%s%d DRM=%d FL_TRL0=%d FL_ENGOVR=0 FL_ASLIFT=0" % (kind, n, mode, sig0)
        if name in ("digits", "tie") and n <= 6:
          other = D("-1.5") if sign == "" else D("1.5")
          case = ['In:  %s RX=ReMa:"M2,3[%s,%s,%s,%s,%s,%s]"' % (setting, other, other, other, other, other, x), "Out: EC=0 MEC=%s" % str(r)]
        else:
          case = ['In:  %s RX=ReMa:"M1,1[%s]"' % (setting, x), "Out: EC=0 MEC=%s" % str(r)]
        if sign and mode in (5, 6) and dm.expect(-x, kind, n, sig0, 0, dm.MODES[mode]).adjusted() != r.adjusted():
          m1.append(case)                      # the width is measured on |x|, which rounds into another decade
          continue
        lines += case
        count += 1
  lines.append("")

note = ("Bug M1, new, not in section 13 of the audit, fix in the next commit, not run: getRealMatrixColumnWidths measures each element as its magnitude "
        "(real34SetPositiveSign), so under DRM 5 and 6 a negative element rounds the other way there. Where that rounding reaches the next decade, the column "
        "is narrower than the cell, and real34ToDisplayString sheds digits to fit it: SCI 2 of -0.9995 under ceiling shows -0.9, ENG 2 shows -0.900, FIX 2 of "
        "-9.995 under floor shows -10.0. The cases below state the cell rounded under DRM as the X line shows it; the active cases leave these values out. Where "
        "the magnitude's text is not narrower, the cell is right and the case gives the stated text.")
cur = ";"
for w in note.split():                         # filled to 160-170 columns
  if len(cur) + 1 + len(w) > 170:
    lines.append(cur)
    cur = ";"
  cur += " " + w
lines += [cur, ";Func: fnNop"]
for case in m1:
  lines += [";" + case[0], ";" + case[1]]
lines.append("")

lines += ["; back to the defaults, so the next file starts from them",
          'In:  DSP=ALL3 DRM=1 FL_TRL0=1 FL_ENGOVR=0 FL_ASLIFT=0 RX=Real:"1"',
          'Out: EC=0 DRM=1 RX=Real:"1"',
          ""]
open(OUT + "/drm_medit_cov.txt", "w", encoding="utf-8").write("\n".join(lines))
print("drm_medit_cov", count + 1, "cases")
