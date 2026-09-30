#!/usr/bin/env python3
# Report revision 1, part A. On the Display-Rounding build (runS), every case under RM 0..6, each in its own t47 --reset run with cwd runS, against an independent
# computation in Python decimal at 80 digits rounded once to 34 digits in the same mode. solvers.p47 is rev1_solvers.txt encoded by rejig.
import sys
from decimal import Decimal as D, getcontext, localcontext, ROUND_HALF_EVEN, ROUND_HALF_UP, ROUND_HALF_DOWN, ROUND_UP, ROUND_DOWN, ROUND_CEILING, ROUND_FLOOR

sys.path.insert(0, "/Users/jacomostert/c43/_Project_Improvements/rounding-audit/probe")
from rev1_drv import run

getcontext().prec = 80
MODES = [ROUND_HALF_EVEN, ROUND_HALF_UP, ROUND_HALF_DOWN, ROUND_UP, ROUND_DOWN, ROUND_CEILING, ROUND_FLOOR]
EPS = D(10) ** -78


def r34(v, mode):
  with localcontext() as c:
    c.prec = 34
    c.rounding = mode
    return +v


def newton(f, df, x):
  for _ in range(300):
    s = f(x) / df(x)
    x -= s
    if abs(s) < EPS * max(abs(x), D(1)):
      break
  return x


def ln(x):
  return x.ln()


def cnewton(z):
  # root of z^5 - z + 1 by Newton on (re, im) pairs
  def mul(a, b):
    return (a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0])
  for _ in range(300):
    z2 = mul(z, z)
    z4 = mul(z2, z2)
    z5 = mul(z4, z)
    f = (z5[0] - z[0] + 1, z5[1] - z[1])
    d = (5 * z4[0] - 1, 5 * z4[1])
    den = d[0] * d[0] + d[1] * d[1]
    s = ((f[0] * d[0] + f[1] * d[1]) / den, (f[1] * d[0] - f[0] * d[1]) / den)
    z = (z[0] - s[0], z[1] - s[1])
    if abs(s[0]) + abs(s[1]) < EPS:
      break
  return z


def iRate():
  f = lambda i: 700 * (1 - (1 + i) ** -360) / i - 100000
  lo, hi = D("0.001"), D("0.02")
  for _ in range(400):
    mid = (lo + hi) / 2
    if f(mid) > 0:
      lo = mid
    else:
      hi = mid
  return (lo + hi) / 2 * 100


def pmt():
  i = D("0.065") / 12
  return -250000 * i / (1 - (1 + i) ** -360)


REF = {
  "sqrt2_solve": D(2).sqrt(),
  "cubic_solve": newton(lambda x: x ** 3 - x - 1, lambda x: 3 * x * x - 1, D("1.3")),
  "tvm_ip": iRate(),
  "tvm_pmt": pmt(),
  "int_1_over_x": ln(D(2)),
  "ctl_2_3": D(2) / D(3),
  "ctl_1_3": D(1) / D(3),
  "ctl_sqrt2": D(2).sqrt(),
  "cpx_x2p1": (D(0), D(-1)),
  "cpx_x5": cnewton((D("-0.18"), D("-1.08"))),
}

CASES = [
  ("sqrt2_solve", 'readp solvers.p47; pgmslv FA; nim 1; nim 2; xeq SOLVE xx'),
  ("cubic_solve", 'readp solvers.p47; pgmslv FB; nim 1; nim 2; xeq SOLVE xx'),
  ("cpx_x2p1", 'readp solvers.p47; xeq CS1; nim 0.5; nim 0.5; cc; nim 1; nim 1; cc; menu {f Solve}; press F5; press F2'),
  ("cpx_x5", 'readp solvers.p47; xeq CS2; nim 0.2; chs; nim 1; cc; nim 0.1; chs; nim 1.5; cc; menu {f Solve}; press F5; press F2'),
  ("tvm_ip", 'var NPPER 360.; var PV 100000.; var PMT -700.; menu TVM; nim 0; press F5; press @f; press F2'),
  ("tvm_pmt", 'var NPPER 360.; var PV 250000.; var FV 0.; menu TVM; nim 6.5; press F2; press F4'),
  ("int_1_over_x", 'readp solvers.p47; pgmint FI; nim 2; sto "↑Lim"; nim 1; sto "↓Lim"; xeq "∫f d" "xx"'),
  ("ctl_2_3", 'nim 2; nim 3; ÷'),
  ("ctl_1_3", 'nim 1; nim 3; ÷'),
  ("ctl_sqrt2", 'nim 2; √Ϳ'),
]


def parse(s):
  s = s.strip()
  if " + ix" in s or " - ix" in s:
    sign = -1 if " - ix" in s else 1
    a, b = s.replace(" - ix", "|").replace(" + ix", "|").split("|")
    return (D(a), sign * D(b))
  return D(s)


def ulps(got, ref34):
  # distance in units of the last digit of the reference
  if ref34 == 0:
    return abs(got)
  q = D(1).scaleb(ref34.adjusted() - 33)
  return (got - ref34) / q


sel = sys.argv[1:]
for name, dsl in CASES:
  if sel and name not in sel:
    continue
  ref = REF[name]
  print("=== %s  DSL: nim <rm>; rm; %s; puts [reg X]" % (name, dsl))
  for rmv in range(7):
    out = run("S", 'nim %d; rm; %s; puts "P|X=[reg X]"' % (rmv, dsl))
    got = [l[4:] for l in out if l.startswith("P|X=")]
    if not got:
      print("    RM %d  (no reading) %s" % (rmv, out))
      continue
    g = parse(got[0])
    if isinstance(ref, tuple):
      r = (r34(ref[0], MODES[rmv]), r34(ref[1], MODES[rmv]))
      d = (ulps(g[0], r[0]) if r[0] != 0 else g[0], ulps(g[1], r[1]))
      verdict = "match" if g == r else "DIFFERS re %s ulp, im %s ulp" % (d[0], d[1])
      print("    RM %d  %-80s ref %s %s  %s" % (rmv, got[0], r[0], r[1], verdict))
    else:
      r = r34(ref, MODES[rmv])
      verdict = "match" if g == r else "DIFFERS by %s ulp" % ulps(g, r)
      print("    RM %d  %-40s ref %-40s %s" % (rmv, got[0], r, verdict))
