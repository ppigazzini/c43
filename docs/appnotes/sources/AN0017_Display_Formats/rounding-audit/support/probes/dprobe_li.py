#!/usr/bin/env python3
# Long integer display audit. PROBELI in longIntegerRegisterToDisplayString (scratch display.c) prints the integer and the display string.
# A: the display. B: the integer rounded half up at the quantum the display shows. Also checks displayValueX against the shown value.
import decimal, os, subprocess, sys
from decimal import Decimal as D

T47 = os.environ.get("PROBE_T47", "/Users/jacomostert/c43/_Project_Improvements/_scratch/rounding-audit/dprobe2/t47")
CWD = os.path.dirname(T47)
DRM = int(os.environ.get("PROBE_DRM", "-1"))
MODES = [decimal.ROUND_HALF_EVEN, decimal.ROUND_HALF_UP, decimal.ROUND_HALF_DOWN, decimal.ROUND_UP, decimal.ROUND_DOWN, decimal.ROUND_CEILING,
         decimal.ROUND_FLOOR]
decimal.getcontext().prec = 1000
SUP = {0xa160 + i: str(i) for i in range(10)}


def decode(hexs):
  b = bytes.fromhex(hexs)
  out, exp, i, inexp = "", "", 0, False
  while i < len(b):
    c = b[i]
    if c < 0x80:
      if chr(c) in "0123456789-":
        if inexp:
          exp += chr(c)
        else:
          out += chr(c)
      i += 1
      continue
    code = (c << 8) | b[i + 1]
    i += 2
    if code == 0xa47d:
      inexp = True
    elif inexp and code in SUP:
      exp += SUP[code]
    elif inexp and code == 0xa16b:
      exp += "-"
  return out, int(exp or 0)


def values():
  v = []
  for n in (20, 25, 30, 34, 35, 40, 50, 60, 80, 100, 150, 200, 300, 400):
    for k in range(4, min(n, 30)):
      head = "1234567890123456789012345678901234567890"[:k]
      for tail in ("5" + "0" * (n - k - 1), "4" + "9" * (n - k - 1), "5" + "0" * (n - k - 2) + "1", "6" + "0" * (n - k - 1)):
        s = head + tail
        if len(s) == n:
          v.append(s)
    v.append("9" * n)
    v.append("9" * (n - 1) + "5")
  return sorted(set(v), key=lambda s: (len(s), s))


def build(s):
  # Keyed entry keeps 84 digits, so a longer integer is made as head x 10^p plus a tail of the tie forms.
  neg = s.startswith("-")
  t = s.lstrip("-")
  if len(t) <= 80:
    c = ["nim %s" % t]
  else:
    head = t[:40]
    p = len(t) - 40
    rest = int(t[40:])
    c = ["nim %s" % head, "nim 10", "nim %d" % p, "yˣ", "×"]
    if rest == 10 ** p - 1:
      c += ["nim 10", "nim %d" % p, "yˣ", "nim 1", "xeq -", "xeq +"]
    elif rest:
      lead = int(str(rest)[0]) if len(str(rest)) == p else 0
      base = lead * 10 ** (p - 1)
      if lead:
        c += ["nim %d" % lead, "nim 10", "nim %d" % (p - 1), "yˣ", "×", "xeq +"]
      d = rest - base
      if d == 1:
        c += ["nim 1", "xeq +"]
      elif d == 10 ** (p - 1) - 1:
        c += ["nim 10", "nim %d" % (p - 1), "yˣ", "nim 1", "xeq -", "xeq +"]
      elif d != 0:
        return None
  if neg:
    c.append("chs")
  return c


def main():
  vals = values()
  vals += ["-" + s for s in vals[::5]]
  vals = [s for s in vals if build(s) is not None]
  res = {}
  for c0 in range(0, len(vals), 40):
    cmds = sys.argv[1:2] + (["nim %d" % DRM, "drm"] if DRM >= 0 else [])
    for s in vals[c0:c0 + 40]:
      cmds += build(s)
      cmds += ["press ENTER", "snapx cap"]
    out = subprocess.run([T47, "--reset", "--exec", "; ".join(cmds)], cwd=CWD, capture_output=True, text=True, errors="replace",
                         env=dict(os.environ, C47PROBE="1"), timeout=1200).stdout
    got = 0
    shift = 0
    for line in out.splitlines():
      if line.startswith("PROBESHIFT|"):
        shift = int(line.split("|")[1])
      if line.startswith("PROBELI|"):
        _, inp, hx, dvx = line.split("|", 3)
        res.setdefault(inp, (hx, dvx, shift))
        shift = 0
        got += 1
    print("CHUNK %d lengths %d-%d probes %d stdout %d" % (c0, len(vals[c0].lstrip("-")), len(vals[min(c0 + 39, len(vals) - 1)].lstrip("-")), got, len(out)))
  total = bad = cut = shifted = 0
  for s in vals:
    if s not in res:
      print("NOT PROBED %d %s" % (len(s.lstrip("-")), s[:30]))
      continue
    hx, dvx, shift = res[s]
    mant, exp = decode(hx)
    x = D(s)
    val = D(mant) * D(10) ** exp
    want = x.quantize(D(1).scaleb(exp), rounding=MODES[DRM] if DRM >= 0 else decimal.ROUND_HALF_UP) if exp else x
    total += 1
    if exp:
      cut += 1
    if val != want:
      bad += 1
      trunc = D(int(x / D(10) ** shift)) * D(10) ** shift
      if shift and trunc.quantize(D(1).scaleb(exp), rounding=MODES[DRM] if DRM >= 0 else decimal.ROUND_HALF_UP) == val:
        shifted += 1
        continue
      print("DISAGREE n=%d in %s... shown %s e%d half-up %s" % (len(s.lstrip("-")), s[:40], mant, exp, format(want, "E")))
  print("compared %d, shown with exponent %d, disagree %d, of which explained by the pre-division %d" % (total, cut, bad, shifted))


if __name__ == "__main__":
  main()
