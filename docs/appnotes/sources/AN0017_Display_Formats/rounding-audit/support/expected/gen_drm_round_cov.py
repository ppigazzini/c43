#!/usr/bin/env python3
# Writes src/testSuite/tests/drm_round_cov.txt: ROUND of a real under each DRM mode, display format, SIG0 and ENGOVR setting and decade. ROUND keeps the digits
# the display shows, so each case checks the display rounding: RX the value, RXT the exact stored text, so every digit and the number of digits.
# Expected values are computed here with Python decimal from the rules below, never read from a build. Python prints a decimal with the same rule as
# decNumber, so str() is the text the calculator stores.
#
# Rules, each measured in the simulator before it was written here:
#   FIX n:  n decimals; SCI n instead when the value's exponent is below -n. Kept to 16 digits or fewer, below the display width.
#   SCI n and ENG n:  n+1 significant digits; ENG pads the mantissa to its integer digits (300.e-6 is stored 0.000300).
#   SIG n, SIG0 set:  n+1 significant digits, printed with max(n - exponent, 0) decimals after rounding (1235000, 2.000, 10.00).
#   SIG n, SIG0 clear:  FIX with max(n - exponent, 0) decimals, exponent taken before rounding, then zeros after the radix dropped (12346, 2, 10).
#   SIG, both:  SCI n instead when exponent < -3 or exponent - n > 3 (default grouping; SIG0 set takes the exponent after rounding), SIG0 clear\n#     then dropping trailing zeros. ENGOVR set: ENG instead of SCI, and the small-value switch at exponent < -2. FIX under ENGOVR switches to ENG too.
import decimal
from decimal import Decimal as D

decimal.getcontext().prec = 80
MODES = [decimal.ROUND_HALF_EVEN, decimal.ROUND_HALF_UP, decimal.ROUND_HALF_DOWN, decimal.ROUND_UP, decimal.ROUND_DOWN, decimal.ROUND_CEILING,
         decimal.ROUND_FLOOR]
NAMES = ["half even", "half up", "half down", "away from zero", "towards zero", "ceiling", "floor"]
import sys
OUT = sys.argv[1] if len(sys.argv) > 1 else "/Users/jacomostert/c43/src/testSuite/tests/drm_round_cov.txt"
M = "3141592653589793238462643383279503"   # 34 digits


def at(x, q, mode):
  return x.quantize(D(1).scaleb(q), rounding=mode)


def sig(x, n, mode):                          # n+1 significant digits, again after a carry to the next decade
  r = at(x, x.adjusted() - n, mode)
  if r != 0 and r.adjusted() > x.adjusted():
    r = at(r, r.adjusted() - n, mode)
  return r


def strip_fraction(r):
  while r.as_tuple().exponent < 0 and r.as_tuple().digits[-1] == 0:
    r = r.quantize(D(1).scaleb(r.as_tuple().exponent + 1))
  return r


def eng(r, q):                                # ENG pads the mantissa to its integer digits: the exponent is a multiple of 3 at most
  if r == 0:
    return r
  return r.quantize(D(1).scaleb(min(q, 3 * (r.adjusted() // 3))))


def expect(x, kind, n, sig0, engovr, mode):
  e = x.adjusted()
  if kind == "FIX":
    if e < -n:                                # FIX shown in SCI, or ENG under ENGOVR
      r = sig(x, n, mode)
      return eng(r, r.adjusted() - n) if engovr else r
    return at(x, -n, mode)
  if kind == "SCI":
    return sig(x, n, mode)
  if kind == "ENG":
    r = sig(x, n, mode)
    return eng(r, r.adjusted() - n)
  r = sig(x, n, mode)
  if e < (-2 if engovr else -3) or (r.adjusted() if sig0 else e) - n > 3:   # SIG shown in SCI, or ENG under ENGOVR
    if not sig0:
      r = r.normalize()
    return eng(r, r.as_tuple().exponent) if engovr else r
  if sig0:
    return at(r, -max(n - r.adjusted(), 0), mode)
  return strip_fraction(at(x, -max(n - e, 0), mode))


def kept(kind, n, sig0, e):                   # significant digits the format keeps for a value of exponent e
  if kind == "FIX":
    return n + 1 if e < -n else e + 1 + n
  if kind in ("SCI", "ENG") or e - n > 3 or sig0:
    return n + 1
  return max(n + 1, e + 1)


def variants(k):                              # 34 digit coefficients, rounding after digit k
  lead = M[:k]
  odd = M[:k - 1] + str((int(M[k - 1]) + 1) % 10)
  return [("digits", M),
          ("tie", lead + "5" + "0" * (33 - k)),
          ("tie+", lead + "5" + "0" * (32 - k) + "1"),
          ("tie-", lead + "4" + "9" * (33 - k)),
          ("tie other parity", odd + "5" + "0" * (33 - k)),
          ("nines", "9" * k + "5" + "0" * (33 - k))]


SETS = []
for n in (0, 2, 6, 10):
  for e in (-4, -3, -1, 0, 2, 5, 8, 12):
    if e + 1 + n <= 16 and (e >= -n or n <= 2):
      SETS.append(("FIX", n, 1, e))
for kind in ("SCI", "ENG"):
  for n in (2, 6, 10):
    for e in (-30, -12, -5, -1, 0, 1, 4, 9, 15, 30):
      SETS.append((kind, n, 1, e))
for n in (2, 6, 10):
  for sig0 in (1, 0):
    for e in (-12, -4, -3, -1, 0, 2, n + 3, n + 4, 20):
      if sig0 == 0 and e <= n + 3 and max(n + 1, e + 1) > 16:
        continue
      SETS.append(("SIG", n, sig0, e))

BOX = [
  "Coverage: display rounding under DRM. ROUND keeps the digits the display shows. RX checks the value, RXT the stored text,",
  "so every digit and how many. DRM 0 to 6; FIX 0 2 6 10; SCI and ENG 2 6 10; SIG 2 6 10 with SIG0 set and clear; ENGOVR set",
  "and clear on FIX, and on SIG with SIG0 set and clear. Exponents -30 to 30. Rounding after digit 3, 7, 11, or where FIX",
  "places it, to 16. Per point: digits of pi, a tie, the tie plus and minus one in the 34th digit, a tie on the other",
  "parity, all nines; each positive and negative. Expected: Python decimal from the rules in probe/gen_drm_round_cov.py, not",
  "from a build.",
]
lines = [";" + "*" * 127] + [";** %-121s **" % t for t in BOX] + [";" + "*" * 127,
         "In: FL_SPCRES=0 FL_CPXRES=0 SD=0 RMODE=0 IM=2compl SS=4 WS=64 FL_FRACT=0",
         "",
         "; ROUND renders the X line, and a TI left by the reset or an earlier file replaces it: CLRMOD clears it first",
         "Item: ITM_CLRMOD",
         'In:  FL_ASLIFT=0 RX=Real:"1"',
         "Out: EC=0",
         "",
         "Func: fnRound",
         ""]
count = 0
for k_mode, mode in enumerate(MODES):
  lines.append("; DRM %d, %s" % (k_mode, NAMES[k_mode]))
  for kind, n, sig0, e in SETS:
    k = kept(kind, n, sig0, e)
    for engovr in ((0, 1) if kind in ("FIX", "SIG") else (0,)):
      for name, digits in variants(k):
        for sign in ("", "-"):
          x = D(sign + digits).scaleb(e - 33)
          r = expect(x, kind, n, sig0, engovr, mode)
          lines.append('In:  DSP=%s%d DRM=%d FL_SIG0=%d FL_ENGOVR=%d FL_ASLIFT=0 RX=Real:"%s"' % (kind, n, k_mode, sig0, engovr, str(x)))
          lines.append('Out: EC=0 RX=Real:"%s" RXT=%s' % (str(r), str(r)))
          count += 1
  lines.append("")
lines += ["; back to the defaults, so the next file starts from them",
          'In:  DSP=ALL3 DRM=1 FL_SIG0=1 FL_ENGOVR=0 FL_ASLIFT=0 RX=Real:"1"',
          'Out: EC=0 DRM=1 RX=Real:"1"',
          ""]
open(OUT, "w", encoding="utf-8").write("\n".join(lines))
print("settings", len(SETS), "cases", count + 1, "written to", OUT)
