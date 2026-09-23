#!/usr/bin/env python3
# Writes src/testSuite/tests/drm_tsv_cov.txt: the TSV row and the clipboard text of X. stackregister_csv_out (c47Extensions/textfiles.c) writes each register
# with copyRegisterToClipboardString2, then utf8ToString and stringToASCII; the TSX key runs the same three calls on X. Expected values come from the rules
# below with Python decimal, never from a build. Python prints a decimal with the same rule as decNumber, so str() of the reduced value is the text.
#
# Rules, read from screen.c copyRegisterToClipboardString and measured on the build:
#   Real:  the stored value reduced (trailing zeros dropped), decNumber text, a radix added when there is neither a radix nor an exponent; then the angle
#          unit: none, "deg", "d.ms", "r", "g", "pi" (STD_pi through stringToASCII).
#   Complex:  the real part as a real, then " + i" and the imaginary part, or " - i" and its magnitude; no angle unit.
#   Long integer:  every digit, in double quotes.
# The display format, DRM and RM do not reach any of these, so each case expects the same text under every setting.
import sys
from decimal import Decimal as D
import decimal

decimal.getcontext().prec = 80
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
M = "3141592653589793238462643383279503"


def variants(k):                              # the six points of drm_round_cov, rounding after digit k
  lead = M[:k]
  odd = M[:k - 1] + str((int(M[k - 1]) + 1) % 10)
  return [M, lead + "5" + "0" * (33 - k), lead + "5" + "0" * (32 - k) + "1", lead + "4" + "9" * (33 - k), odd + "5" + "0" * (33 - k),
          "9" * k + "5" + "0" * (33 - k)]


def real_text(x):
  t = str(x.normalize())
  if "." not in t and "E" not in t:
    t += "."
  return t


def quoted(t):
  return '"' + t.replace("\\", "\\\\").replace('"', '\\"') + '"'


FORMATS = [("FIX2", 1), ("SCI3", 1), ("ENG2", 1), ("SIG3", 1), ("SIG3", 0), ("ALL3", 1), ("UN2", 1)]
BOX = [
  "Coverage: the TSV row and the clipboard text of X. stackregister_csv_out writes each register through",
  "copyRegisterToClipboardString2, utf8ToString and stringToASCII; TSX runs the same three calls on X and checks the text. The",
  "row is the stored value with trailing zeros dropped, a radix added to an integer, then the angle unit: the display format,",
  "DRM and RM do not reach it, so each value expects the same text under every setting. FIX 2, SCI 3, ENG 2, SIG 3 with SIG0",
  "set, SIG 3 with SIG0 clear, ALL 3, UNIT 2; DRM 0 to 6, each with a different RM; the six points of drm_round_cov after",
  "digit 3 and 11, at exponents -12, 0 and 20; each positive and negative. Also a complex, long integers, and angles in DEG,",
  "D.MS, RAD, GRAD and MULTPI. Expected: Python decimal from the rules in probe/gen_drm_tsv_cov.py, not from a build.",
]
lines = [";" + "*" * 127] + [";** %-121s **" % t for t in BOX] + [";" + "*" * 127,
         "In: FL_SPCRES=0 FL_CPXRES=0 SD=0 RMODE=0 IM=2compl SS=4 WS=64 FL_FRACT=0",
         "",
         "Func: fnNop",
         ""]
count = 0
for drm in range(7):
  rm = (drm + 3) % 7
  lines.append("; DRM %d, RM %d" % (drm, rm))
  for fmt, sig0 in FORMATS:
    for k in (3, 11):
      for e in (-12, 0, 20):
        for digits in variants(k):
          for sign in ("", "-"):
            x = D(sign + digits).scaleb(e - 33)
            lines.append('In:  DSP=%s DRM=%d RMODE=%d FL_SIG0=%d FL_ENGOVR=0 FL_ASLIFT=0 RX=Real:"%s"' % (fmt, drm, rm, sig0, str(x)))
            lines.append("Out: EC=0 TSX=%s" % quoted(real_text(x)))
            count += 1
  lines.append("")

lines.append("; a complex: the real part, then + i or - i and the magnitude of the imaginary part, both reduced, no angle unit")
for drm in range(7):
  for re_, im in (("3.145000000000000000000000000000000", "-2.500000000000000000000000000000000"), ("-7080", "0.0001250"), ("1.5", "2.25E-12")):
    x, y = D(re_), D(im)
    text = real_text(x) + (" - i" + real_text(-y) if y < 0 else " + i" + real_text(y))
    lines.append('In:  DSP=FIX2 DRM=%d RMODE=%d FL_ASLIFT=0 RX=Cplx:"%s i %s"' % (drm, (drm + 3) % 7, re_, im))
    lines.append("Out: EC=0 TSX=%s" % quoted(text))
    count += 1
lines.append("")

lines.append("; long integers: every digit, in double quotes; the X line shows 16 digits of the longer ones")
for drm in range(7):
  for li in ("12345678901234567890", "-3141592653589793238462643383279503500000000000", "9" * 60):
    lines.append('In:  DSP=FIX2 DRM=%d RMODE=%d FL_ASLIFT=0 RX=LonI:"%s"' % (drm, (drm + 3) % 7, li))
    lines.append("Out: EC=0 TSX=%s" % quoted('"' + li + '"'))
    count += 1
lines.append("")

lines.append("; angles: the stored value, reduced, then the unit")
for drm in range(7):
  for value, mode, unit in (("12.50000", "DEG", "deg"), ("12.304595", "DMS", "d.ms"), ("-0.7853981633974483096156608458198757", "RAD", "r"),
                            ("99.99950", "GRAD", "g"), ("0.2500", "MULTPI", "pi")):
    lines.append('In:  DSP=FIX2 DRM=%d RMODE=%d FL_ASLIFT=0 RX=Real:"%s":%s' % (drm, (drm + 3) % 7, value, mode))
    lines.append("Out: EC=0 TSX=%s" % quoted(real_text(D(value)) + unit))
    count += 1
lines.append("")

lines += ["; back to the defaults, so the next file starts from them",
          'In:  DSP=ALL3 DRM=1 RMODE=0 FL_SIG0=1 FL_ENGOVR=0 FL_ASLIFT=0 RX=Real:"1"',
          'Out: EC=0 DRM=1 RX=Real:"1"',
          ""]
open(OUT + "/drm_tsv_cov.txt", "w", encoding="utf-8").write("\n".join(lines))
print("drm_tsv_cov", count + 1, "cases")
