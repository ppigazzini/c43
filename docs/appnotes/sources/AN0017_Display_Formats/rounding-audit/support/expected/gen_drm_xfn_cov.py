#!/usr/bin/env python3
# Writes drm_xfn_cov.txt: rounding of XFN values, up to 1071 digits. Every expected value is computed here with Python decimal from the rules below,
# never read from a build. Usage: gen_drm_xfn_cov.py <out folder> [mode]; mode "measure" writes zz_xfn_mode.txt, the RM-or-DRM measurement only.
#
# An XFN value is the triple X x Y + Z: X a real multiplier, Y a long integer mantissa, Z a real addition term. The input triples here are written with
# X a power of ten, Y every digit of the value and Z 0, which the firmware takes in exactly at 1071 digits (xfn.c readThreeRegisters). XFNV checks the
# value of the output triple at 1071 digits; RY checks the long integer mantissa exactly.
import decimal, os, sys
from decimal import Decimal as D
import drm_model as dm

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
MODE = sys.argv[2] if len(sys.argv) > 2 else "all"
CONTROL = MODE == "control"                        # the measurement file with DRM in place of RM, which must fail
decimal.getcontext().prec = 1300
CTX = decimal.getcontext()


def pi_digits(n):                                   # Machin's formula at n + 20 digits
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
    p = 16 * atan_inv(5) - 4 * atan_inv(239)
    return str(p).replace(".", "")[:n]


P = pi_digits(1080)
HEADER = "In: FL_SPCRES=0 FL_CPXRES=0 SD=0 RMODE=0 IM=2compl SS=8 WS=64 FL_FRACT=0"
POS = [1, 2, 3, 33, 34, 35, 50, 51, 52, 999, 1000, 1033, 1034]


def variants(n, L):                                 # L-digit coefficients, a tie after digit n, the last digit is digit L
  lead = P[:n]
  odd = P[:n - 1] + str((int(P[n - 1]) + 1) % 10)
  return [("digits", P[:L]),
          ("tie", lead + "5" + "0" * (L - n - 1)),
          ("tie+", lead + "5" + "0" * (L - n - 2) + "1"),
          ("tie-", lead + "4" + "9" * (L - n - 1)),
          ("tie other parity", odd + "5" + "0" * (L - n - 1)),
          ("nines", "9" * n + "5" + "0" * (L - n - 1))]


def value(digits, e, sign):                         # the value with these digits, the first digit at 10^e
  return D(sign + digits).scaleb(e - len(digits) + 1)


def triple(v):                                      # X a power of ten, Y every digit with the sign, Z 0
  t = v.as_tuple()
  y = "".join(str(d) for d in t.digits)
  return 'RZ=Real:"0" RY=LonI:"%s%s" RX=Real:"1E%d"' % ("-" if t.sign else "", y, t.exponent)


def plain(v):                                       # every digit of v as decimal text, no exponent, for XFNV
  return format(v, "f")


def rsd(v, n, mode):
  return v.quantize(D(1).scaleb(v.adjusted() - n + 1), rounding=mode)


def rdp(v, p, mode):
  return v.quantize(D(1).scaleb(-p), rounding=mode)


def length(n):
  return max(1034, n + 10)


def mode_cases(body, n, e, fn):                     # a tie after digit n, under all seven RM with DRM 1, then all seven DRM with RM 0
  L = length(n)
  vs = variants(n, L)
  for rm, drm in [(r, 1) for r in range(7)] + [(0, d) for d in range(7) if d != 1]:
    body.append("; RM %d, DRM %d" % (rm, drm))
    for name, digits in vs:
      for sign in ("", "-"):
        v = value(digits, e, sign)
        if fn == "RSD":
          r = rsd(v, n, dm.MODES[drm if CONTROL else rm])
        else:
          r = rdp(v, n - e - 1, dm.MODES[drm if CONTROL else rm])
        body.append("In:  RMODE=%d DRM=%d FL_ASLIFT=0 %s" % (rm, drm, triple(v)))
        body.append("Out: EC=0 XFNV=%s" % plain(r))


def measure():
  body = [HEADER, ""]
  for n in (3, 34, 51, 1000):
    body += ["Func: fnXXfn_RSD(%d)" % n]
    mode_cases(body, n, 0, "RSD")
    body += ["Func: fnXXfn_RDP(%d)" % (n - 1)]
    mode_cases(body, n, 0, "RDP")
  open(os.path.join(OUT, "zz_xfn_mode.txt"), "w", encoding="utf-8").write("\n".join(body) + "\n")
  print("measure cases", sum(1 for l in body if l.startswith("Out:")))


def halfup(v, n):
  return rsd(v, n, decimal.ROUND_HALF_UP)


def y_of(c):                                         # the long integer mantissa decomposeReal gives (xfn.c:203-260), trailing zeros of the coefficient counted
  t = c.as_tuple()
  if len(t.digits) <= 34:
    return "1"
  e = c.adjusted()                                   # realGetExponent, the adjusted exponent of the value before the 1000-digit rounding
  y = halfup(abs(c), 1000) if len(t.digits) > 1000 else abs(c)
  s = "".join(str(d) for d in y.as_tuple().digits)
  i = len(s) - 1
  while i >= 0 and s[i] == "0":                      # trailing zeros go, except that trimming stops at index e when 0 <= e <= 34 (measured: -10.000 keeps 10)
    if i == e and i <= 34:
      break
    i -= 1
  return s[:i + 1] or "0"


def plain_text(c):                                   # registerFMAOutputPlainString after its 1034-digit half up: d.ddd then E and the signed exponent
  t = c.normalize().as_tuple()
  ds = "".join(str(d) for d in t.digits)
  return "%s%s%s%sE%+d" % ("-" if t.sign else "", ds[0], "." if len(ds) > 1 else "", ds[1:], c.adjusted())


def show_text(c):                                    # registerFMAOutputString after its 1000-digit half up, reduced: d.ddd then E and the exponent when not 0
  t = c.normalize().as_tuple()
  ds = "".join(str(d) for d in t.digits)
  return "%s%s.%s%s" % ("-" if t.sign else "", ds[0], ds[1:], ("E%d" % c.adjusted()) if c.adjusted() != 0 else "")


def fmt_triple(x, y, z):
  return 'RZ=Real:"%s" RY=LonI:"%s" RX=Real:"%s"' % (str(z), y, str(x))


def split(v, ydigits=1000):                          # a triple as the firmware stores it: Y the first 1000 digits, X a power of ten, Z the remainder
  t = v.as_tuple()
  ds = "".join(str(d) for d in t.digits)
  y = ds[:ydigits]
  x = D(1).scaleb(t.exponent + len(ds) - len(y))
  z = v - D(("-" if t.sign else "") + y) * x
  return x, ("-" if t.sign else "") + y, z


LOOPS = [(r, 1) for r in range(7)] + [(0, d) for d in (0, 3, 4, 6)]


def full():
  body = [HEADER, ""]
  body.append("; XRSD n and XRDP n round by RM (roundToSignificantDigits, roundToDecimalPlace), measured: a tie at digit n under RM 0 to 6 with DRM 1, and under DRM 0 and 2 to 6 with")
  body.append("; RM 0. The input X x Y + Z is read exactly at 1071 digits; the output value is the rounded value, every digit.")
  for n in POS:
    L = length(n)
    for fn in ("RSD", "RDP"):
      for e in ((0, -5, 20) if fn == "RSD" else (0, -5)):
        p = n - e - 1
        if fn == "RDP" and (p < 0 or p > 1034):
          continue
        body.append("Func: fnXXfn_%s(%d)" % (fn, n if fn == "RSD" else p))
        for rm, drm in (LOOPS if n in (3, 34, 51, 1000) else [(r, 1) for r in range(7)]):
          for name, digits in variants(n, L):
            for sign in ("", "-"):
              v = value(digits, e, sign)
              r = rsd(v, n, dm.MODES[rm]) if fn == "RSD" else rdp(v, p, dm.MODES[rm])
              body.append("In:  RMODE=%d DRM=%d FL_ASLIFT=0 %s" % (rm, drm, triple(v)))
              body.append("Out: EC=0 XFNV=%s" % plain(r))
        body.append("")

  body += ["; The clip to 1034 digits (xfn.c:733), half up whatever RM and DRM: XCHS of a 1044-digit value, 3.14..., 3.14...E-7 and 3.14...E+30, a tie after digit 1034. The product",
           "; with -1 at 1071 digits is exact, so the clip is the only rounding. RY checks the long integer mantissa, the first 1000 digits of the clipped value rounded half up",
           "; (xfn.c:233). X to XFN of a long integer cannot reach the clip: a long integer of more than 1001 digits has an exponent above 1000 and is refused with error 1",
           "; (xfn.c validateExponent), by design.",
           "Func: fnXXfn(%d)" % 2580]
  for rm, drm in LOOPS:
    for name, digits in variants(1034, 1044):
      for sign in ("", "-"):
        for e in (0, -7, 30):
          v = value(digits, e, sign)
          c = -halfup(v, 1034)
          body.append("In:  RMODE=%d DRM=%d FL_ASLIFT=0 %s" % (rm, drm, triple(v)))
          body.append('Out: EC=0 XFNV=%s RY=LonI:"%s"' % (plain(c), y_of(c)))

  body += ["", "; The long integer mantissa (xfn.c:233), half up whatever RM and DRM: XCHS of a 1034-digit value, a tie after digit 1000. The value is kept in full, Y takes the first",
           "; 1000 digits rounded half up and Z the remainder, negative when Y went up.",
           "Func: fnXXfn(%d)" % 2580]
  for rm, drm in LOOPS:
    for name, digits in variants(1000, 1034):
      for sign in ("", "-"):
        for e in (0, -7, 30):
          v = value(digits, e, sign)
          body.append("In:  RMODE=%d DRM=%d FL_ASLIFT=0 %s" % (rm, drm, triple(v)))
          body.append('Out: EC=0 XFNV=%s RY=LonI:"%s"' % (plain(-v), y_of(-v)))

  body += ["", "; The plain string (xfn.c:547) that the XFN print, the TSV row and the .d47 export write: every digit of X x Y + Z at 1034 digits half up, whatever RM and DRM. The",
           "; triples are written with a 1044-digit Y, a tie after digit 1034.",
           "Func: fnNop"]
  for rm, drm in LOOPS:
    for name, digits in variants(1034, 1044):
      for sign in ("", "-"):
        for e in (0, -7, 30):
          v = value(digits, e, sign)
          body.append("In:  RMODE=%d DRM=%d FL_ASLIFT=0 %s" % (rm, drm, triple(v)))
          body.append("Out: EC=0 XFNP=%s" % plain_text(halfup(v, 1034)))

  body += ["", "; The SHOW string (xfn.c:527): every digit of X x Y + Z at 1000 digits half up, whatever RM and DRM; the display step after it keeps all 1000 digits, so DRM takes",
           "; nothing further off. The triples are the form the firmware stores: Y 1000 digits, X a power of ten, Z the remainder.",
           "Func: fnNop"]
  for rm, drm in LOOPS:
    for name, digits in variants(1000, 1034):
      for sign in ("", "-"):
        for e in (0, -7, 30):
          v = value(digits, e, sign)
          x, y, z = split(v)
          body.append("In:  RMODE=%d DRM=%d FL_ASLIFT=0 %s" % (rm, drm, fmt_triple(x, y, z)))
          body.append("Out: EC=0 XFNS=%s" % show_text(halfup(v, 1000)))

  body += ["", "; The XFN print, PRN_XFN of the print function with the print flag set: the plain string sent to the printer, the + of the exponent dropped by PRX.",
           "Func: fnP_All_Regs"]
  for rm, drm in [(0, 1), (4, 6), (6, 0)]:
    for name, digits in variants(1034, 1044):
      for sign in ("", "-"):
        v = value(digits, 0, sign)
        body.append("In:  FARG=9 FL_0xC020=1 RMODE=%d DRM=%d FL_ASLIFT=0 %s" % (rm, drm, triple(v)))
        body.append("Out: EC=0 PRX=%s" % plain_text(halfup(v, 1034)).replace("+", ""))

  body += ["", "; The XFN viewer's top line, X x Y + Z on the XFCNS menu, 34 digits (screen.c registerFMA, then real34ToDisplayString). Measured with markers: it goes through none of",
           "; the four xfn.c contexts; Y is read at 75 digits (ctxtReal75), the product and the sum at 39 (ctxtReal39), then 34 (ctxtReal34), each half even whatever RM and DRM;",
           "; the display shows all 34 digits. RM is set here with fnSetRoundingMode, the RM function of the calculator, which leaves the 34-digit context alone; the corpus RMODE",
           "; key also sets that context, so each block starts from RMODE 0. Ties after digit 34 and after digit 39, the triples in the stored form."]
  x1 = []
  for rm in range(7):
    body += ["Func: fnSetRoundingMode", "In:  RMODE=0 FARG=%d" % rm, "Out: EC=0", "Func: fnNop"]
    x1 += [";Func: fnSetRoundingMode", ";In:  RMODE=0 FARG=%d" % rm, ";Out: EC=0", ";Func: fnNop"]
    for drm in ((0, 1, 3, 6) if rm == 0 else (1,)):
      for n in (34, 39):
        for L in (48, 1034):
          for name, digits in variants(n, L):
            for sign in ("", "-"):
              v = value(digits, 0, sign)
              x, y, z = split(v)
              with decimal.localcontext() as c:
                c.rounding = decimal.ROUND_HALF_EVEN
                c.prec = 75
                yv = +D(y)
                c.prec = 39
                s = +(x * yv)
                s = +(s + z)
                c.prec = 34
                now = +s
                c.rounding = dm.MODES[rm]
                by_rm = +v
              body.append("In:  DRM=%d FL_ASLIFT=0 %s" % (drm, fmt_triple(x, y, z)))
              body.append("Out: EC=0 XFNW=%s" % str(now))
              if drm == 1:
                x1 += [";In:  DRM=%d FL_ASLIFT=0 %s" % (drm, fmt_triple(x, y, z)), ";Out: EC=0 XFNW=%s" % str(by_rm)]
  body += ["Func: fnSetRoundingMode", "In:  FARG=0", "Out: EC=0"]
  body += ["", "; Bug X1, fix in the next commit, not run: the top line is to round by RM. It rounds half even, and twice, at 39 digits and then at 34, so a value below or above a",
           "; tie after digit 34 whose 39-digit rounding lands on the tie is shown wrong even under half even: ...233 49999 9 shows ...234, ...234 50000 00001 shows ...234. The",
           "; cases below state one rounding of the exact value to 34 digits by RM, for RM 0 to 6; they replace the cases above."] + x1 + [";Func: fnSetRoundingMode", ";In:  FARG=0", ";Out: EC=0"]

  body += ["", "; Bug X2, fix in the next commit, not run: the SHOW string and the plain string round twice when X x Y has more digits than their context. readThreeRegisters rounds the",
           "; product X x Y to 1000 (SHOW) or 1034 (plain) digits half up, then rounds again after adding Z. A triple the firmware writes has X a power of ten and Y at most 1000",
           "; digits, so the product is exact; a triple entered by hand, X = 3 here, meets the double rounding. The product 3 x Y ends in a 5 at digit 1001 (SHOW) or 1035 (plain);",
           "; Z = -1 in a later digit puts the exact value below the tie, which one rounding takes down. The cases below state that result.", ";Func: fnNop"]
  y1 = "5" + P[1:999] + "5"
  y2 = "5" + P[1:1033] + "5"
  for rm, drm in [(0, 1), (1, 1), (6, 3)]:
    for sign in ("", "-"):
      x = D(sign + "3E-1000")
      z = -D(sign + "1E-1012")
      v = x * D(y1) + z
      body.append(";In:  RMODE=%d DRM=%d FL_ASLIFT=0 %s" % (rm, drm, fmt_triple(x, y1, z)))
      body.append(";Out: EC=0 XFNS=%s" % show_text(halfup(v, 1000)))
      x = D(sign + "3E-1034")
      z = -D(sign + "1E-1046")
      v = x * D(y2) + z
      body.append(";In:  RMODE=%d DRM=%d FL_ASLIFT=0 %s" % (rm, drm, fmt_triple(x, y2, z)))
      body.append(";Out: EC=0 XFNP=%s" % plain_text(halfup(v, 1034)))
  box = [
    "Coverage: XFN rounding. XRSD n and XRDP n round by RM, measured; DRM is not used on XFN values. A tie after digit n at",
    "digits 1 to 3, 33 to 35, 50 to 52, 999, 1000, 1033 and 1034, values of 1034 or 1044 digits; the tie plus and minus one in",
    "the last digit, the other parity, all nines, the digits of pi; each positive and negative. The fixed half up steps: the",
    "clip to 1034 digits, the 1000-digit mantissa, the SHOW string at 1000 and the plain string at 1034 digits, and the XFN",
    "print; each under RM and DRM varied. XFNV checks the value of X x Y + Z at 1071 digits, XFNP the plain string, XFNS the",
    "SHOW string reduced to digits and exponent, RY the mantissa. Expected: Python decimal, probe/gen_drm_xfn_cov.py.",
  ]
  lines = dm.box(box) + body + ["", "; back to the defaults, so the next file starts from them", "Func: fnNop",
                                'In:  RMODE=0 DRM=1 SS=4 FL_0xC020=0 FL_ASLIFT=0 RX=Real:"1"', "Out: EC=0 DRM=1", ""]
  open(os.path.join(OUT, "drm_xfn_cov.txt"), "w", encoding="utf-8").write("\n".join(lines))
  print("drm_xfn_cov", sum(1 for l in lines if l.startswith("Out:")), "cases,", sum(1 for l in lines if l.startswith(";Out:")), "commented")


if MODE in ("measure", "control"):
  measure()
else:
  full()
