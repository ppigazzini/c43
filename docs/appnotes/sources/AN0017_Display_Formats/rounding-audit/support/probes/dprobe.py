#!/usr/bin/env python3
# Display rounding audit. The probe in real34ToDisplayString2 (scratch display.c) prints each value's 34 digit input and the display string it produced.
# A: the calculator's display. B: the same value rounded by Python decimal at the precision the display shows, half up (the hand-coded rule), and under the
# seven RM modes for step 2. A case disagrees when the shown value differs from B half up.
import decimal, os, re, subprocess, sys
from decimal import Decimal as D

T47 = os.environ.get("PROBE_T47", "/Users/jacomostert/c43/_Project_Improvements/_scratch/rounding-audit/dprobe/t47")
CWD = os.path.dirname(T47)
DRM = int(os.environ.get("PROBE_DRM", "-1"))
decimal.getcontext().prec = 80
RMODES = [("½E", decimal.ROUND_HALF_EVEN), ("½↑", decimal.ROUND_HALF_UP), ("½↓", decimal.ROUND_HALF_DOWN), ("←0→", decimal.ROUND_UP),
          ("→0←", decimal.ROUND_DOWN), ("⎡x⎤", decimal.ROUND_CEILING), ("⎣x⎦", decimal.ROUND_FLOOR)]
SUP = {0xa160 + i: str(i) for i in range(10)}
UNKNOWN = set()
MODEDIFF, PERFMT = {}, {}


def decode(hexs):
  b = bytes.fromhex(hexs)
  out, exp, i, inexp = "", "", 0, False
  while i < len(b):
    c = b[i]
    if c < 0x80:
      ch = chr(c)
      if inexp:
        exp += ch
      elif ch in "0123456789.-":
        out += ch
      i += 1
      continue
    code = (c << 8) | b[i + 1]
    i += 2
    if code == 0x80d7:
      continue
    if code == 0xa47d:
      inexp = True
      continue
    if code in SUP and inexp:
      exp += SUP[code]
      continue
    if code == 0xa008 or code == 0xa00a:
      continue
    if inexp and code == 0xa16b:
      exp += "-"
      continue
    UNKNOWN.add("%04x" % code)
  return out, exp


def shown(hexs):
  mant, exp = decode(hexs)
  if mant in ("", ".", "-", "-."):
    return None
  m = mant.rstrip(".")
  q = len(m.split(".")[1]) if "." in m else 0
  val = D(m) * (D(10) ** int(exp or 0))
  quantum = D(1).scaleb(int(exp or 0) - q)
  return val, quantum, mant + ("e" + exp if exp else "")


def values():
  v = []
  for e in range(-6, 13, 3):
    for n in range(0, 9):
      for m in ("2.34", "9.99", "0.99", "1.00"):
        base = D(m) * D(10) ** e
        step = D(10) ** (e - n - 1)
        tie = base.quantize(D(10) ** (e - n)) + 5 * step if n >= 2 else base + 5 * step
        for dv in (tie, tie - D(10) ** (e - 33), tie + D(10) ** (e - 33), tie - step, tie + 4 * step):
          v.append(dv)
  seen, out = set(), []
  for x in v:
    s = format(x.normalize(), "f") if abs(x.adjusted()) < 20 else format(x.normalize(), "E")
    if len(s.replace("-", "").replace(".", "").lstrip("0")) > 34 or s in seen:
      continue
    seen.add(s)
    out.append(s)
  return out


def run(fmt, rm, sig0, vals):
  cmds = ["flag TRL0 %d" % sig0, "nim %d" % rm, "rm", fmt] + (["nim %d" % DRM, "drm"] if DRM >= 0 else [])
  for s in vals:
    neg = s.startswith("-")
    t = s.lstrip("-")
    cmds.append("nim %s" % (t if ("." in t or "E" in t) else t + "."))
    if neg:
      cmds.append("chs")
    cmds += ["press ENTER", "snapx cap"]
  out = subprocess.run([T47, "--reset", "--exec", "; ".join(cmds)], cwd=CWD, capture_output=True, text=True, errors="replace",
                       env=dict(os.environ, C47PROBE="1"), timeout=600).stdout
  res = {}
  for line in out.splitlines():
    if not line.startswith("PROBE|"):
      continue
    _, inp, f, dg, r, hx, _ = line.split("|", 6)
    try:
      key = D(inp)
    except decimal.InvalidOperation:
      continue
    if key != 0 and int(f) == FMTCODE[fmt.split()[0]]:
      res[key] = hx
  return res


FMTCODE = {"all": 0, "fix": 1, "sci": 2, "eng": 3, "sig": 4}


def main():
  vals = values()
  vals += ["-" + s for s in vals[::3]]
  fmts = sys.argv[1:] or ["fix 0", "fix 2", "fix 4", "fix 8", "sci 0", "sci 2", "sci 5", "eng 0", "eng 2", "eng 5", "sig 0", "sig 2", "sig 5", "all 0"]
  total = bad = 0
  rows = []
  for fmt in fmts:
    for rm, sig0 in ((0, 1), (0, 0), (4, 1), (6, 1)) if fmt.startswith("sig") else ((0, 1),):
      res = run(fmt, rm, sig0, vals)
      for s in vals:
        x = D(s)
        if x not in res:
          rows.append((fmt, rm, sig0, s, "NOT PROBED", "", ""))
          continue
        sh = shown(res[x])
        if sh is None:
          rows.append((fmt, rm, sig0, s, "UNPARSED " + res[x], "", ""))
          continue
        val, quantum, text = sh
        if fmt.startswith("eng") or (fmt.startswith("sig") and sig0 == 1):
          quantum = D(1).scaleb(x.adjusted() - int(fmt.split()[1]))
        total += 1
        want = x.quantize(quantum, rounding=RMODES[DRM][1] if DRM >= 0 else (RMODES[rm][1] if (fmt.startswith("sig") and sig0 == 1) else decimal.ROUND_HALF_UP))
        modes = "".join("1" if x.quantize(quantum, rounding=m) == val else "0" for _, m in RMODES)
        for k, ch in enumerate(modes):
          if ch == "0":
            MODEDIFF[(fmt, k)] = MODEDIFF.get((fmt, k), 0) + 1
        PERFMT[fmt] = PERFMT.get(fmt, 0) + 1
        if want != val:
          bad += 1
          rows.append((fmt, rm, sig0, s, text, str(want), modes))
  for r in rows:
    print("%-6s RM%d TRL0=%d  in %-40s shown %-28s half-up %-28s modes %s" % r)
  for fmt in fmts:
    print("%-6s compared %5d; shown value differs from each RM mode: %s" % (fmt, PERFMT.get(fmt, 0),
          "  ".join("%s %d" % (RMODES[k][0], MODEDIFF.get((fmt, k), 0)) for k in range(7))))
  print("compared %d, disagree %d, unknown glyphs %s" % (total, bad, sorted(UNKNOWN)))


if __name__ == "__main__":
  main()
