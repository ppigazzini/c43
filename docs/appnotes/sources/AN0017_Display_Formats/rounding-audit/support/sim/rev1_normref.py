#!/usr/bin/env python3
# Inverse normal (M 0, S 1) by an independent computation in Python decimal at 80 digits, rounded to 34 significant digits under each rounding mode, against the
# sim's normlⅫⅡ under RM 0..6. A match under every mode means the only RM effect seen is the final rounding to 34 digits.
import sys
from decimal import Decimal as D, getcontext, localcontext, ROUND_HALF_EVEN, ROUND_HALF_UP, ROUND_HALF_DOWN, ROUND_UP, ROUND_DOWN, ROUND_CEILING, ROUND_FLOOR

sys.path.insert(0, "/Users/jacomostert/c43/_Project_Improvements/rounding-audit/probe")
from rev1_drv import run

getcontext().prec = 80
MODES = [ROUND_HALF_EVEN, ROUND_HALF_UP, ROUND_HALF_DOWN, ROUND_UP, ROUND_DOWN, ROUND_CEILING, ROUND_FLOOR]


def atan_inv(n):
  x = D(1) / n
  x2 = x * x
  s, t, k = D(0), x, 1
  while True:
    term = t / k
    if abs(term) < D(10) ** -85:
      break
    s += term if (k // 2) % 2 == 0 else -term
    t *= x2
    k += 2
  return s


PI = 16 * atan_inv(5) - 4 * atan_inv(239)


def erf(x):
  s, n, fact = D(0), 0, D(1)
  while True:
    term = x ** (2 * n + 1) / (fact * (2 * n + 1))
    if abs(term) < D(10) ** -85:
      break
    s += term if n % 2 == 0 else -term
    n += 1
    fact *= n
  return 2 / PI.sqrt() * s


def Phi(q):
  return (1 + erf(q / D(2).sqrt())) / 2


def quantile(p):
  q = D(0)
  for _ in range(200):
    f = Phi(q) - p
    d = (-(q * q) / 2).exp() / (2 * PI).sqrt()
    step = f / d
    q -= step
    if abs(step) < D(10) ** -75 * max(abs(q), D(10) ** -40):
      break
  return q


def r34(v, mode):
  with localcontext() as c:
    c.prec = 34
    c.rounding = mode
    return +v


for p in ("0.975", "0.3", "0.501", "0.5001", "0.50000001", "0.4999", "0.5000000000000000000000000001"):
  q = quantile(D(p))
  for b in sys.argv[1:] or ("S", "F"):
    for rmv in range(7):
      dsl = 'nim %d; rm; reg M 0; reg S 1; nim %s; normlⅫⅡ; puts "P|q=[reg X]"' % (rmv, p)
      got = [l[4:] for l in run(b, dsl) if l.startswith("P|q=")]
      got = got[0] if got else "(none)"
      ref = r34(q, MODES[rmv])
      ok = got != "(none)" and D(got) == ref
      print("%s p=%-31s RM %d sim %-42s ref %-42s %s" % (b, p, rmv, got, str(ref), "match" if ok else "DIFFERS"))
