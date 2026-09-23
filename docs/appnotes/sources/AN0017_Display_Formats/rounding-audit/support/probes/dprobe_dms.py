#!/usr/bin/env python3
# DMS display audit. PROBEAN in angle34ToDisplayString2 (scratch display.c) prints the angle in degrees and the display string.
# A: the display. B: the 34 digit angle in seconds, rounded half up at the seconds precision the display shows.
import decimal, os, subprocess, sys
from decimal import Decimal as D

T47 = "/Users/jacomostert/c43/_Project_Improvements/_scratch/rounding-audit/dprobe3/t47"
CWD = "/Users/jacomostert/c43/_Project_Improvements/_scratch/rounding-audit/dprobe3"
decimal.getcontext().prec = 80


def parse(hexs):
  b = bytes.fromhex(hexs)
  parts, cur, neg, i = [], "", False, 0
  while i < len(b):
    c = b[i]
    if c < 0x80:
      ch = chr(c)
      if ch == "-":
        neg = True
      elif ch in "0123456789.":
        cur += ch
      i += 1
      continue
    code = (c << 8) | b[i + 1]
    i += 2
    if code in (0x80b0, 0xa019, 0xa01d):
      parts.append(cur)
      cur = ""
  if len(parts) != 3:
    return None
  d, m, s = parts
  q = len(s.split(".")[1]) if "." in s else 0
  total = D(d) * 3600 + D(m) * 60 + D(s)
  return (-total if neg else total), D(1).scaleb(-q), "%s°%s′%s″" % (("-" if neg else "") + d, m, s)


def main():
  ins = []
  for d in ("0", "10", "359"):
    for m in ("00", "30", "59"):
      for s in ("59995", "599949999", "599950001", "29995", "00005", "599999999", "30"):
        ins.append("%s.%s%s" % (d, m, s))
  ins += ["-" + x for x in ins[::4]]
  fmts = sys.argv[1:] or ["all 0", "fix 0", "fix 2", "fix 4", "sci 2"]
  total = bad = 0
  for fmt in fmts:
    cmds = [fmt]
    for x in ins:
      cmds += ["nim %s" % x.lstrip("-"), "⇒d.ms"] + (["chs"] if x.startswith("-") else []) + ["press ENTER", "snapx cap"]
    out = subprocess.run([T47, "--reset", "--exec", "; ".join(cmds)], cwd=CWD, capture_output=True, text=True, errors="replace",
                         env=dict(os.environ, C47PROBE="1"), timeout=1200).stdout
    seen = {}
    for line in out.splitlines():
      if line.startswith("PROBEAN|"):
        p = line.split("|")
        seen.setdefault(p[1], p[5])
    for inp, hx in seen.items():
      r = parse(hx)
      if r is None:
        print("%-6s UNPARSED %s %s" % (fmt, inp, hx))
        continue
      val, quantum, text = r
      want = (D(inp) * 3600).quantize(quantum, rounding=decimal.ROUND_HALF_UP)
      total += 1
      if want != val:
        bad += 1
        print("%-6s DISAGREE in %s° shown %s half-up %s″" % (fmt, inp, text, want))
  print("compared %d, disagree %d" % (total, bad))


if __name__ == "__main__":
  main()
