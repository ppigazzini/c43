#!/usr/bin/env python3
# Explains each failed case of a MASTER run of the DRM corpus (ported testSuite, DRM 1 only). The expectation: every failure is SIG with SIG0 set at a tie,
# which MASTER rounds under RM (RMODE 0 in the headers, half even) and STEP2 under DRM (DRM 1, half up). For each failed case this script takes the value
# of the register the Out: key checks (DVY checks RY, every other key RX; MEC the last element; every part of a complex or a matrix), rounds each part
# half up and half even at n+1 significant digits for SIG n or, where the line shows fewer (a complex at SIG 10), at the last digit of the expected text, and calls the case explained when: the In: line sets DSP=SIG and FL_SIG0=1, every part's half up
# value equals the expected part and its half even value equals what MASTER returned, expected and returned parts have the same exponent, and at least one
# part is a tie (half up and half even differ). Anything else is printed as UNEXPLAINED. Usage: rev1_explain.py <logs dir> <tests dir> name ...
import decimal, os, re, sys
from decimal import Decimal as D

decimal.getcontext().prec = 200
logs, tests = sys.argv[1], sys.argv[2]
PATS = (r"should be (\S+) but it is (\S+?)!", r"parts should be (\S+) but they are (\S+?)!", r"should show (\S+) but it shows (\S+) ",
        r"should have printed (\S+) but it printed (\S+?)!", r"text should be (\S+) but it is (\S+?)!")


def literal_numbers(v):                         # the reals of a Real, Cplx, ReMa or CxMa literal, in element order
  body = v.split('"')[1]
  if body.startswith("M"):
    body = body[body.index("[") + 1:body.index("]")]
  return [D(p) for p in re.findall(r"-?[0-9]+\.?[0-9]*(?:E[-+]?[0-9]+)?", body)]


def got_values(msg):
  for pat in PATS:
    m = re.search(pat, msg)
    if m:
      return m.group(1).strip('"').split(","), m.group(2).strip('"').split(",")
  return None, None


total = explained = 0
for name in sys.argv[3:]:
  log = open(os.path.join(logs, name + ".log"), errors="replace").read()
  src = open(os.path.join(tests, name + ".txt"), encoding="utf-8").read().split("\n")
  failed = {}
  for block in re.split(r"-{20,}", log):
    m = re.search(r"in file %s line (\d+)" % re.escape(name + ".txt"), block)
    if m:
      failed[int(m.group(1))] = block
  bad, last_in = [], ""
  for i, l in enumerate(src, 1):
    if l.startswith("In:"):
      last_in = l
    if i not in failed:
      continue
    total += 1
    want, got = got_values(failed[i])
    key = re.search(r"\b(DV[XYZT]|RXTP|RXT|MEC|PRX|TSX|DSX|DLX|DLA)=", l)
    reg = "R" + key.group(1)[2] if key and key.group(1).startswith("DV") else "RX"
    lit = re.search(r"\b%s=((?:Real|Cplx|ReMa|CxMa):\"[^\"]*\")" % reg, last_in)
    xs = literal_numbers(lit.group(1)) if lit else []
    if key and key.group(1) == "MEC":
      xs = xs[-1:]
    ok = want is not None and got is not None and len(want) == len(got) == len(xs) and "DSP=SIG" in last_in and "FL_SIG0=1" in last_in
    if ok:
      digits, tie = int(re.search(r"DSP=SIG(\d+)", last_in).group(1)) + 1, False
      for x, w, g in zip(xs, want, got):
        part = False
        for q in (D(1).scaleb(x.adjusted() - digits + 1) if x != 0 else D(1), D(1).scaleb(D(w).as_tuple().exponent)):
          up, even = x.quantize(q, rounding=decimal.ROUND_HALF_UP), x.quantize(q, rounding=decimal.ROUND_HALF_EVEN)
          if D(w) == up and D(g) == even and D(w).as_tuple().exponent == D(g).as_tuple().exponent:
            part, tie = True, tie or up != even
            break
        ok = ok and part
      ok = ok and tie
    if ok:
      explained += 1
    else:
      bad.append((i, last_in[:170], l[:120], want, got))
  print("%-18s failed %4d, SIG with SIG0 set at a tie, expected half up, MASTER half even: %4d" % (name, len(failed), len(failed) - len(bad)))
  for b in bad:
    print("  UNEXPLAINED line %d\n    %s\n    %s\n    expected %s, MASTER gave %s" % b)
print("total failed %d, explained %d, UNEXPLAINED %d" % (total, explained, total - explained))
