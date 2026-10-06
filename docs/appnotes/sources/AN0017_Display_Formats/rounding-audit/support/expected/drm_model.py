#!/usr/bin/env python3
# The display rounding rules of probe/gen_drm_round_cov.py, as importable functions. That script writes its corpus when it is imported, so its rules are
# repeated here unchanged and not imported. Python decimal at 80 digits; str() of a Decimal is the text real34ToString stores.
import decimal
from decimal import Decimal as D

decimal.getcontext().prec = 80
MODES = [decimal.ROUND_HALF_EVEN, decimal.ROUND_HALF_UP, decimal.ROUND_HALF_DOWN, decimal.ROUND_UP, decimal.ROUND_DOWN, decimal.ROUND_CEILING,
         decimal.ROUND_FLOOR]
NAMES = ["half even", "half up", "half down", "away from zero", "towards zero", "ceiling", "floor"]
M = "3141592653589793238462643383279503"   # 34 digits


def at(x, q, mode):
  return x.quantize(D(1).scaleb(q), rounding=mode)


def sig(x, n, mode):                          # n+1 significant digits, again after a round-up into the next decade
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


def expect(x, kind, n, sig0, engovr, mode, grp1=3):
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
  if e < (-2 if engovr else -3) or (r.adjusted() if sig0 else e) - n > grp1:   # SIG shown in SCI, or ENG under ENGOVR; grp1 is GROUPWIDTH_LEFT1
    if not sig0:
      r = r.normalize()
    return eng(r, r.as_tuple().exponent) if engovr else r
  if sig0:
    return at(r, -max(n - r.adjusted(), 0), mode)
  return strip_fraction(at(x, -max(n - e, 0), mode))


def kept(kind, n, sig0, e, grp1=3):           # significant digits the format keeps for a value of exponent e
  if kind == "FIX":
    return n + 1 if e < -n else e + 1 + n
  if kind in ("SCI", "ENG") or e - n > grp1 or sig0:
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


def pi():                                     # Machin's formula at the working precision
  def atan_inv(n):
    x = D(1) / n
    s, t, k, x2 = x, x, 1, x * x
    while True:
      t = -t * x2
      k += 2
      term = t / k
      if abs(term) < D(10) ** -(decimal.getcontext().prec + 2):
        return s
      s += term
  return 16 * atan_inv(5) - 4 * atan_inv(239)


def sincos(x):                                # Taylor series, x in radians, |x| small enough for the series at 80 digits
  s, c, t, k = D(0), D(0), D(1), 0
  while True:
    if k % 2 == 0:
      c += t if (k // 2) % 2 == 0 else -t
    else:
      s += t if (k // 2) % 2 == 0 else -t
    k += 1
    t = t * x / k
    if k > 10 and abs(t) < D(10) ** -85:
      return s, c


def round_to(x, digits, mode=decimal.ROUND_HALF_EVEN):
  if x == 0:
    return x
  return x.quantize(D(1).scaleb(x.adjusted() - digits + 1), rounding=mode)


def box(lines):                               # corpus header box, 128 columns, the form drm_round_cov.txt uses
  assert all(len(t) <= 121 for t in lines), [t for t in lines if len(t) > 121]
  return [";" + "*" * 127] + [";** %-121s **" % t for t in lines] + [";" + "*" * 127]
