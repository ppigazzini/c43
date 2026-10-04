#!/usr/bin/env python3
# Writes src/testSuite/tests/drm_longint_cov.txt: a long integer too wide for its line, on the X line (DLX) and as the text it appends to a string (DLA).
# Expected values come from the rules below with Python decimal and integers, never from a build.
#
# Layout, from the code with the glyph widths of the fonts (measured through stringWidth: leading columns, glyph columns, trailing columns):
#   longIntegerToDisplayString (display.c): the integer is divided by 10^shift with truncation first (base bug B2), shift from its bit length; the
#   text is grouped; when it is wider than the line, whole groups are cut until the text and the exponent fit, and the kept digits are rounded
#   under DRM from the dropped text digits. With the left separator NONE the cut writes a NUL over every dropped digit, so no digit is seen and the
#   kept digits are never rounded (base bug B1). A round-up to a new leading digit adds a group separator where one is due and cuts one more group when
#   the text no longer fits.
#   The X line (screen.c) keeps that text only when it has no exponent. Otherwise it shows the integer as a real: read at 75 digits and added at 48,
#   both half even whatever RM and DRM are, then rounded under DRM to 16 digits (15 when negative), one fewer when the exponent has three digits.
#   Rounding twice gives a wrong last digit where the 48-digit step makes or breaks a tie: bug B3, new. Measured: 22 digits and up go to the real
#   form with the separator on, 25 and up with NONE; 16 and 15 digits kept, 15 and 14 from exponent 100.
# Correct results, in the commented cases: the exact integer rounded once under DRM at the digit the line keeps today.
import decimal, sys
from decimal import Decimal as D

decimal.getcontext().prec = 500
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
MODES = [decimal.ROUND_HALF_EVEN, decimal.ROUND_HALF_UP, decimal.ROUND_HALF_DOWN, decimal.ROUND_UP, decimal.ROUND_DOWN, decimal.ROUND_CEILING,
         decimal.ROUND_FLOOR]
NAMES = ["half even", "half up", "half down", "away from zero", "towards zero", "ceiling", "floor"]


def pi_digits(n):                              # Machin's formula at n + 20 digits
  with decimal.localcontext() as c:
    c.prec = n + 20
    def atan_inv(k):
      x = D(1) / k
      s, t, j, x2 = x, x, 1, x * x
      while True:
        t = -t * x2
        j += 2
        term = t / j
        if abs(term) < D(10) ** -(n + 18):
          return s
        s += term
    return str(16 * atan_inv(5) - 4 * atan_inv(239)).replace(".", "")[:n]


P = pi_digits(420)
# glyph widths (leading, glyph, trailing columns), measured with stringWidth
STD = {"d": (0, 6, 2), "1": (1, 4, 3), "-": (0, 6, 2), "sep": (0, 0, 4), "x": (0, 7, 2), "10": (0, 11, 2), "hair": (0, 0, 1)}
NUM = {"d": (0, 13, 3), "1": (2, 9, 5), "-": (0, 13, 3), "sep": (0, 0, 8)}


def width(glyphs, font, lead, end):
  m = [font[g if g in font else "d"] for g in glyphs]
  w = sum(c + a for b, c, a in m) + sum(b for b, c, a in m[1:]) + (m[0][0] if lead else 0)
  return w - (0 if end else m[-1][2])


def group(text, none):                         # text is sign and digits; a separator every 3 digits from the right, none after the sign
  if none:
    return list(text)
  sign, digits = ("-", text[1:]) if text.startswith("-") else ("", text)
  out = []
  for i, d in enumerate(digits):
    if i > 0 and (len(digits) - i) % 3 == 0:
      out.append("sep")
    out.append(d)
  return ([sign] if sign else []) + out


def exponent_glyphs(e):
  return ["x", "10"] + (["-"] if e < 0 else []) + list(str(abs(e))) + ["hair"]


def drm_up(kept_last, dropped, negative, mode):  # roundUpDrm: dropped are the digits the scan takes, in order
  nxt = dropped[0] if dropped else 0
  tail = any(d != 0 for d in dropped[1:])
  if mode >= 3:
    return (nxt != 0 or tail) and (mode == 3 or (mode == 5 and not negative) or (mode == 6 and negative))
  return nxt > 5 or (nxt == 5 and (mode == 1 or tail or (mode == 0 and kept_last % 2 == 1)))


def dla(v, none, mode, fix_b1=False, fix_b2=False):
  negative, a = v < 0, abs(v)
  max_width = 400 if negative else 392
  step = 1 if none else 3
  shift = int((a.bit_length() - 1) * 0.3010299956639811952137)
  shift = (shift // step + 1) * step
  limit = ((50 - step) // step + 1) * step
  if shift > limit:
    shift -= limit
  else:
    shift = 0
  t = str(a // 10 ** shift)
  exact = str(a)                               # t is a prefix of exact: the truncation drops the last shift digits
  text = ("-" if negative else "") + t
  if width(group(text, none), STD, False, False) <= max_width:
    return text
  kept = len(t) - step
  e = step + shift
  while width(group(("-" if negative else "") + t[:kept], none), STD, False, True) + width(exponent_glyphs(e), STD, True, False) > max_width:
    kept -= step
    e += step
  digits = [int(c) for c in t[:kept]]
  if none and not fix_b1:
    seen = []                                  # B1: every dropped digit is blanked
  else:
    seen = [int(c) for c in (exact[kept:] if fix_b2 else t[kept:])]
  if drm_up(digits[-1], seen, negative, mode):
    i = kept - 1
    digits[i] += 1
    while digits[i] == 10:
      digits[i] = 0
      if i == 0:
        digits.insert(0, 1)
        if width(group(("-" if negative else "") + "".join(map(str, digits)), none), STD, False, True) + width(exponent_glyphs(e), STD, True, False) > max_width:
          digits = digits[:-step]
          e += step
        break
      i -= 1
      digits[i] += 1
  return ("-" if negative else "") + "".join(map(str, digits)) + "E" + str(e)


def dlx(v, none, mode, fix_b3=False):
  negative, a = v < 0, abs(v)
  if width(group(str(v), none), NUM, False, False) <= (400 if negative else 392):
    return str(v)
  x = D(v)
  if not fix_b3:
    with decimal.localcontext() as c:
      c.rounding = decimal.ROUND_HALF_EVEN
      c.prec = 75
      x = +x
      c.prec = 48
      x = +x
  x = x.normalize()                            # the real form shows the significant digits only, up to k; a round-up to a new leading digit keeps its zeros
  for exponent_digits in (2, 3):
    k = (16 if not negative else 15) - (exponent_digits - 2)
    if len(x.as_tuple().digits) <= k:
      k = len(x.as_tuple().digits)
      r = x
    else:
      r = x.quantize(D(1).scaleb(x.adjusted() - k + 1), rounding=MODES[mode])
    if len(str(abs(r.adjusted()))) <= exponent_digits:
      break
  digits = "".join(map(str, r.as_tuple().digits))[:k]
  return ("-" if negative else "") + digits[0] + "." + digits[1:] + "E" + str(r.adjusted())


def forms(n, k):                               # the six points of drm_round_cov after digit k of n, plus all nines
  if k >= n:
    return [("digits", P[:n]), ("nines", "9" * n)]
  lead = P[:k]
  odd = P[:k - 1] + str((int(P[k - 1]) + 1) % 10)
  return [("digits", P[:n]),
          ("tie", lead + "5" + "0" * (n - k - 1)),
          ("tie+", lead + "5" + "0" * (n - k - 2) + "1"),
          ("tie-", lead + "4" + "9" * (n - k - 1)),
          ("tie other parity", odd + "5" + "0" * (n - k - 1)),
          ("nines", "9" * k + "5" + "0" * (n - k - 1)),
          ("all nines", "9" * n)]


def kept_digits(text):
  body = text.lstrip("-").split("E")[0]
  return len(body.replace(".", ""))


LENGTHS = [20, 21, 22, 24, 25, 30, 34, 40, 47, 48, 49, 50, 51, 52, 60, 75, 76, 80, 100, 101, 150, 200, 300, 400]
BOX = [
  "Coverage: display rounding under DRM of a long integer too wide for its line. DLX checks the X line, DLA the text a long",
  "integer appends to a string (Y string + X long integer, longIntegerToDisplayString), each reduced to sign, digits and",
  "exponent. The X line keeps the grouped integer while it fits (21 digits with the separator, 24 with NONE) and shows a",
  "wider one as a real: 16 digits, 15 when negative, one fewer from exponent 100, rounded under DRM after two half even",
  "steps at 75 and 48 digits (bug B3). The appended text cuts whole groups and rounds the kept digits from the dropped text,",
  "after a truncating division (bug B2); with the left separator NONE it never rounds (bug B1). DRM 0 to 6; 20 to 400",
  "digits; the six points of drm_round_cov at the digit the line keeps, plus all nines; each positive and negative;",
  "separator on and NONE. Expected: Python decimal from the rules in probe/gen_drm_longint_cov.py, not from a build.",
]
lines = [";" + "*" * 127] + [";** %-121s **" % t for t in BOX] + [";" + "*" * 127,
         "In: FL_SPCRES=0 FL_CPXRES=0 SD=0 RMODE=0 IM=2compl SS=4 WS=64 FL_FRACT=0",
         ""]
active = 0
bugs = {"B1": [], "B2": [], "B3": []}
for none in (False, True):
  lines += ["; the left separator %s" % ("NONE" if none else "on, a punctuation space every 3 digits"),
            "Item: ITM_GAPNIL_L" if none else "Item: ITM_GAPSPC_L",
            'In:  FL_ASLIFT=0 RX=Real:"1"',
            "Out: EC=0",
            ""]
  for key in ("DLX", "DLA"):
    lines += ["Func: fnNop" if key == "DLX" else "Func: fnAdd", ""]
    for mode in range(7):
      lines.append("; %s, DRM %d, %s" % (key, mode, NAMES[mode]))
      for n in LENGTHS:
        for sign in ("", "-"):
          twin = int(sign + P[:n])
          k = kept_digits(dlx(twin, none, 1) if key == "DLX" else dla(twin, none, 1))
          for name, digits in forms(n, k):
            v = int(sign + digits)
            y = 'RY=Stri:"" ' if key == "DLA" else ""
            case_in = 'In:  DRM=%d FL_ASLIFT=0 %sRX=LonI:"%d"' % (mode, y, v)
            if key == "DLX":
              today, right, ids = dlx(v, none, mode), dlx(v, none, mode, True), ["B3"]
            else:
              today, right = dla(v, none, mode), dla(v, none, mode, True, True)
              ids = [b for b, t in (("B1", dla(v, none, mode, fix_b1=True)), ("B2", dla(v, none, mode, fix_b2=True))) if t != today] or ["B1", "B2"]
            lines += [case_in, "Out: EC=0 %s=%s" % (key, today)]
            active += 1
            if right != today:
              bugs[ids[0]].append((none, key, "Func: fnNop" if key == "DLX" else "Func: fnAdd", case_in, "Out: EC=0 %s=%s" % (key, right), ids))
      lines.append("")

def fill(text, width=170):                      # a note paragraph, filled to 160-170 columns
  out, cur = [], ";"
  for w in text.split():
    if len(cur) + 1 + len(w) > width:
      out.append(cur)
      cur = ";"
    cur += " " + w
  return out + [cur]


NOTES = {
  "B1": fill("Bug B1, fix in the next commit, not run: with the left separator NONE, longIntegerToDisplayString writes a NUL at each cut, one digit at a time, so "
             "every dropped digit is blank and roundUpDrm never rounds the kept digits up. The cases below state the exact integer rounded once under DRM at the "
             "digit kept today; they replace the active cases above with the same In: line."),
  "B2": fill("Bug B2, fix in the next commit, not run: longIntegerToDisplayString divides by 10^shift with truncation before it makes the text, so a dropped digit "
             "past the text never reaches the rounding. The cases below state the exact integer rounded once under DRM at the digit the code keeps; they replace the "
             "active cases above with the same In: line."),
  "B3": fill("Bug B3, new, not in section 13 of the audit, fix in the next commit, not run: the X line shows a long integer too wide for it as a real, read at 75 "
             "digits and added at 48, both half even, then rounded under DRM. A 48-digit step that makes or breaks a tie gives a wrong last digit, and all nines "
             "past digit 48 become 1 exactly, shown as 1. where one rounding shows 1.000000000000000. The cases below state the exact integer rounded once under "
             "DRM; they replace the active cases above with the same In: line."),
}
commented = 0
for b in ("B1", "B2", "B3"):
  if not bugs[b]:
    continue
  lines += NOTES[b]
  current = None
  for none, key, func, case_in, case_out, ids in bugs[b]:
    if (none, func) != current:
      lines += [";Item: ITM_GAPNIL_L" if none else ";Item: ITM_GAPSPC_L", ';In:  FL_ASLIFT=0 RX=Real:"1"', ";Out: EC=0", ";" + func]
      current = (none, func)
    lines += [";" + case_in, ";" + case_out]
    commented += 1
  lines.append("")

lines += ["; back to the defaults, so the next file starts from them",
          "Item: ITM_GAPSPC_L",
          'In:  DRM=1 FL_ASLIFT=0 RX=Real:"1"',
          "Out: EC=0 DRM=1",
          ""]
open(OUT + "/drm_longint_cov.txt", "w", encoding="utf-8").write("\n".join(lines))
print("drm_longint_cov %d active cases, commented B1 %d B2 %d B3 %d" % (active, len(bugs["B1"]), len(bugs["B2"]), len(bugs["B3"])))
