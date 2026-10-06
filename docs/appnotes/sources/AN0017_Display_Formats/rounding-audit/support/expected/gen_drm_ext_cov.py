#!/usr/bin/env python3
# Writes the DRM test extension corpus files into the folder given as the first argument. Every expected value is computed here from the rules in
# drm_model.py and the measured rules named at each writer, never read from a build. Usage: gen_drm_ext_cov.py <out folder> [file ...]
import os, sys
from decimal import Decimal as D
import drm_model as dm

OUT = sys.argv[1] if len(sys.argv) > 1 else "/Users/jacomostert/c43/_Project_Improvements/_scratch/drm-tests/tlist"
ONLY = sys.argv[2:]
HEADER_IN = "In: FL_SPCRES=0 FL_CPXRES=0 SD=0 RMODE=0 IM=2compl SS=4 WS=64 FL_FRACT=0"
RESTORE = ["; back to the defaults, so the next file starts from them",
           'In:  DSP=ALL3 DRM=1 FL_TRL0=1 FL_ENGOVR=0 FL_ASLIFT=0 RX=Real:"1"',
           'Out: EC=0 DRM=1 RX=Real:"1"']
COUNTS = {}
CLEAR_TI = ["; ROUND renders the X line, and a TI left by the reset or an earlier file replaces it: CLRMOD clears it first",
            "Item: ITM_CLRMOD",
            'In:  FL_ASLIFT=0 RX=Real:"1"',
            "Out: EC=0",
            ""]


def write(name, box, body, restore=None):     # the notes are written as given, each line wrapped by hand to 160-170 columns
  if ONLY and name not in ONLY:
    return
  assert all(len(l) <= 170 for l in body if l.startswith(";") and not l.startswith(";In") and not l.startswith(";Out")), \
         [l for l in body if l.startswith("; ") and len(l) > 170]
  lines = dm.box(box) + body + [""] + (restore or RESTORE) + [""]
  cases = sum(1 for l in lines if l.startswith("Out:"))
  COUNTS[name] = cases
  open(os.path.join(OUT, name + ".txt"), "w", encoding="utf-8").write("\n".join(lines))


def dsp(kind, n):
  return "%s%d" % (kind, n)


# 1. Stack lines. Measured 2026-09-23 with the probe build: X, Y, Z and T take the same width and the same digit count (FIX 15 of 7+16 digit values is
# cut to FIX 13 on all four lines), so each line follows the X rules. DVY, DVZ and DVT render that line and take the value it shows; DVX is the control.
def stack():
  sets = [("FIX", 2, 1, 0, [0, 5]), ("FIX", 6, 1, 0, [-1, 2]), ("FIX", 2, 1, 1, [-4]), ("SCI", 6, 1, 0, [-12, 4]), ("ENG", 2, 1, 0, [-5, 4]),
          ("SIG", 6, 1, 0, [2, 10]), ("SIG", 6, 0, 0, [2, 10]), ("SIG", 2, 1, 1, [-3])]
  markers = {"X": "7", "Y": "8", "Z": "9", "T": "6"}
  body = [HEADER_IN, "Func: fnNop", ""]
  for m, mode in enumerate(dm.MODES):
    body.append("; DRM %d, %s" % (m, dm.NAMES[m]))
    for kind, n, sig0, engovr, exps in sets:
      for e in exps:
        k = dm.kept(kind, n, sig0, e)
        for line in "YZTX":
          for name, digits in dm.variants(k):
            for sign in ("", "-"):
              x = D(sign + digits).scaleb(e - 33)
              r = dm.expect(x, kind, n, sig0, engovr, mode)
              regs = " ".join('R%s=Real:"%s"' % (l, str(x) if l == line else markers[l]) for l in "XYZT")
              body.append("In:  DSP=%s DRM=%d FL_TRL0=%d FL_ENGOVR=%d %s" % (dsp(kind, n), m, sig0, engovr, regs))
              body.append("Out: EC=0 DV%s=%s" % (line, str(r)))
    body.append("")
  write("drm_stack_cov", [
    "Coverage: display rounding under DRM on the stack lines. DVY, DVZ and DVT render the Y, Z or T line and check the text",
    "of the real that line shows; DVX checks the X line, the route ROUND takes, as the control. The other three lines take",
    "marker values. DRM 0 to 6; FIX 2 and 6, FIX 2 under ENGOVR, SCI 6, ENG 2, SIG 6 with TRL0 set and clear,",
    "SIG 2 with TRL0 set under ENGOVR. Per point: digits of pi, a tie, the tie plus and minus one in the 34th digit, a tie on",
    "the other parity, all nines; each positive and negative. Expected: Python decimal, probe/drm_model.py and",
    "probe/gen_drm_ext_cov.py.",
  ], body)


# 2. Complex numbers, rectangular. roundCplx parses the X line, which renders each part with real34ToDisplayString2 in the one format, so each part follows
# the X rules. The real part takes variant v and the imaginary part variant v+1, so every variant is tested on both parts. Exponents are chosen so the
# whole line fits the width; the width cut of complex34ToDisplayString is not in this file.
def cplx_cases(sets, m, mode, prefix=""):
  out = []
  for kind, n, sig0, engovr, exps in sets:
    for e in exps:
      k = dm.kept(kind, n, sig0, e)
      vs = dm.variants(k)
      for v in range(len(vs)):
        for sre, sim in (("", ""), ("-", ""), ("", "-"), ("-", "-")):
          re_ = D(sre + vs[v][1]).scaleb(e - 33)
          im_ = D(sim + vs[(v + 1) % len(vs)][1]).scaleb(e - 33)
          rr = dm.expect(re_, kind, n, sig0, engovr, mode)
          ri = dm.expect(im_, kind, n, sig0, engovr, mode)
          out.append('%sIn:  DSP=%s DRM=%d FL_TRL0=%d FL_ENGOVR=%d FL_ASLIFT=0 RX=Cplx:"%s i %s"' % (prefix, dsp(kind, n), m, sig0, engovr, str(re_), str(im_)))
          out.append("%sOut: EC=0 RXTP=%s,%s" % (prefix, str(rr), str(ri)))
  return out


def cplx():
  sets = [("FIX", 2, 1, 0, [0, 3]), ("FIX", 4, 1, 0, [-1, 2]), ("FIX", 2, 1, 1, [-4]), ("ENG", 2, 1, 0, [-4, 4]), ("SIG", 3, 1, 0, [1]),
          ("SIG", 3, 0, 0, [1]), ("SIG", 3, 1, 1, [8]), ("SIG", 3, 0, 1, [8])]
  body = [HEADER_IN, ""] + CLEAR_TI + ["Func: fnRound", ""]
  for m, mode in enumerate(dm.MODES):
    body.append("; DRM %d, %s" % (m, dm.NAMES[m]))
    body += cplx_cases(sets, m, mode)
    body.append("")
  body += ["; Fault F1, not run: through the SCI route, SCI itself or FIX and SIG out of range, here SCI 3 and SIG 3 with TRL0 set, emitSciDigits (display.c) starts displayValueX",
           "; at index 0, so the imaginary part overwrites the real part and ROUND stores the imaginary value as the real part and NaN as the imaginary part. The cases below state",
           "; the correct result; they fail on the current build."]
  for m, mode in enumerate(dm.MODES):
    body += cplx_cases([("SCI", 3, 1, 0, [-7])], m, mode, ";")[:4] + cplx_cases([("SIG", 3, 1, 0, [8])], m, mode, ";")[:4]
  body += ["", "; Fault F2, not run: ROUND of a polar complex. The polar line writes the angle into displayValueX twice, by real34ToDisplayString2 and by angle34ToDisplayString2, so",
           "; roundCplx parses 3.j53.53. and stores NaN in both parts. The cases below state the value the line shows, 2.5 at 53.13 degrees under FIX 0, taken back to rectangular",
           "; in degrees at 39 digits then 34."]
  p = dm.pi()
  theta = D("53.13010235415597870")
  for m, mode in enumerate(dm.MODES):
    rho = dm.at(D("2.5"), 0, mode)
    th = dm.at(theta, 0, mode)
    s, c = dm.sincos(th * p / 180)
    re_ = dm.round_to(dm.round_to(rho * c, 39), 34)
    im_ = dm.round_to(dm.round_to(rho * s, 39), 34)
    body.append(';In:  DSP=FIX0 DRM=%d FL_TRL0=1 FL_ENGOVR=0 FL_ASLIFT=0 RX=Cplx:"2.5 ang %s":DEG' % (m, str(theta)))
    body.append(";Out: EC=0 RXTP=%s,%s" % (str(re_), str(im_)))
  write("drm_cplx_cov", [
    "Coverage: display rounding under DRM of a complex X, rectangular. ROUND keeps the digits the line shows on each part.",
    "RXTP checks the stored text of the real part, then of the imaginary part. DRM 0 to 6; FIX 2 and 4, FIX 2 under ENGOVR,",
    "ENG 2, SIG 3 with TRL0 set and clear, SIG 3 over range under ENGOVR with TRL0 set and clear; the imaginary part takes the",
    "next point of the six, so each point is on both parts; all four sign pairs. The SCI route is at the end, not run: see the",
    "fault note there. Expected: Python decimal, probe/drm_model.py and probe/gen_drm_ext_cov.py.",
  ], body)


# 3. Matrices. ROUND of a real matrix puts each element in X as a real and rounds it through the X line (elementwiseRema), and of a complex matrix each
# element as a rectangular complex (elementwiseCxma). The six points of one setting fill a 2 by 3 real matrix, signs alternating; the complex matrix is
# 2 by 2 of points v and v+1. The SCI route of a complex element is the fault of drm_cplx_cov and is left out.
def cxma_cases(csets, m, mode, prefix=""):
  out = []
  for kind, n, sig0, engovr, exps in csets:
    for e in exps:
      vs = dm.variants(dm.kept(kind, n, sig0, e))
      for first in ("", "-"):
        els, exp_ = [], []
        for v in range(4):
          sre = first if v % 2 == 0 else ("-" if first == "" else "")
          sim = "-" if sre == "" else ""
          re_ = D(sre + vs[v][1]).scaleb(e - 33)
          im_ = D(sim + vs[v + 1][1]).scaleb(e - 33)
          els.append("%si%s" % (str(re_), str(im_)))            # the In: CxMa parser takes no space around the i
          exp_ += [str(dm.expect(re_, kind, n, sig0, engovr, mode)), str(dm.expect(im_, kind, n, sig0, engovr, mode))]
        out.append('%sIn:  DSP=%s DRM=%d FL_TRL0=%d FL_ENGOVR=%d FL_ASLIFT=0 RX=CxMa:"M2,2[%s]"' % (prefix, dsp(kind, n), m, sig0, engovr, ",".join(els)))
        out.append("%sOut: EC=0 RXTP=%s" % (prefix, ",".join(exp_)))
  return out


def matrix():
  rsets = [("FIX", 2, 1, 0, [0, 3]), ("FIX", 6, 1, 0, [-1]), ("FIX", 2, 1, 1, [-4]), ("SCI", 3, 1, 0, [-7, 5]), ("ENG", 2, 1, 0, [-4, 4]),
           ("SIG", 3, 1, 0, [1, 8]), ("SIG", 3, 0, 0, [1, 8])]
  csets = [("FIX", 2, 1, 0, [0]), ("ENG", 2, 1, 0, [4]), ("SIG", 3, 1, 0, [1]), ("SIG", 3, 0, 1, [8])]
  body = [HEADER_IN, ""] + CLEAR_TI + ["Func: fnRound", ""]
  for m, mode in enumerate(dm.MODES):
    body.append("; DRM %d, %s" % (m, dm.NAMES[m]))
    for kind, n, sig0, engovr, exps in rsets:
      for e in exps:
        vs = dm.variants(dm.kept(kind, n, sig0, e))
        for first in ("", "-"):
          xs = [D((first if v % 2 == 0 else ("-" if first == "" else "")) + vs[v][1]).scaleb(e - 33) for v in range(6)]
          rs = [dm.expect(x, kind, n, sig0, engovr, mode) for x in xs]
          body.append('In:  DSP=%s DRM=%d FL_TRL0=%d FL_ENGOVR=%d FL_ASLIFT=0 RX=ReMa:"M2,3[%s]"' % (dsp(kind, n), m, sig0, engovr, ",".join(str(x) for x in xs)))
          body.append("Out: EC=0 RXTP=%s" % ",".join(str(r) for r in rs))
    body += cxma_cases(csets, m, mode)
    body.append("")
  body += ["; Fault F1, not run: a complex matrix element through the SCI route, SCI itself or SIG over range, here SCI 3 and SIG 3 with TRL0 set. elementwiseCxma rounds each",
           "; element with roundCplx, so the element meets the fault of drm_cplx_cov: emitSciDigits starts displayValueX at index 0. The cases below state the correct result."]
  for m, mode in enumerate(dm.MODES):
    body += cxma_cases([("SCI", 3, 1, 0, [-7]), ("SIG", 3, 1, 0, [8])], m, mode, ";")
  write("drm_matrix_cov", [
    "Coverage: display rounding under DRM of the elements of a matrix. ROUND rounds each element through the X line; RXTP",
    "checks the stored text of every element, row by row, real then imaginary part for a complex matrix. DRM 0 to 6.",
    "Real 2 by 3 of the six points of drm_round_cov, signs alternating: FIX 2 and 6, FIX 2 under ENGOVR, SCI 3, ENG 2,",
    "SIG 3 with TRL0 set and clear. Complex 2 by 2: FIX 2, ENG 2, SIG 3 with TRL0 set,",
    "SIG 3 over range under ENGOVR with TRL0 clear; the SCI route of a complex element is fault F1, at the end, not run.",
    "Expected: Python decimal, probe/drm_model.py and probe/gen_drm_ext_cov.py.",
  ], body)


# 4. Fractions. Under FRACT the X line shows the fraction fraction() finds, and roundReal parses it: a b/c gives a + b/c, n/d gives 0 + n/d, each division
# and addition at 34 digits, half even. fraction(), read in fractions.c and measured here: DENANY gives the closest fraction with a denominator up to DMX
# (Fraction.limit_denominator; no exact tie between two candidates is used); DENFIX gives n/DMX with n = IP(DMX x frac + 1/2); neither flag gives the
# denominator among the factors of DMX that is closest, the smaller denominator on a tie, except that a fraction part from 1/(2 DMX) up to 3/(2 DMX) gives
# 1/DMX (measured: 2.0078125 at DMX 64 gives 2 1/64, the tie going up). DRM is not used on this route.
def fract_value(x, dmx, how, propfr):
  import fractions
  sign = -1 if x < 0 else 1
  ax = abs(x)
  a = int(ax)
  f = fractions.Fraction(ax - a)
  if how == "ANY":
    q = f.limit_denominator(dmx)
  elif how == "FIX":
    q = fractions.Fraction(int(f * dmx + fractions.Fraction(1, 2)), dmx)
  elif f < fractions.Fraction(1, 2 * dmx):
    q = fractions.Fraction(0)
  elif f < fractions.Fraction(3, 2 * dmx):                     # measured: the first step up is 1/DMX, before the factor search, so its tie goes up
    q = fractions.Fraction(1, dmx)
  else:
    q = min((fractions.Fraction(int(f * i + fractions.Fraction(1, 2)), i) for i in range(1, dmx + 1) if dmx % i == 0), key=lambda c: abs(c - f))
  num, den = q.numerator, q.denominator
  if num == den:
    a, num = a + 1, 0
  import decimal as dc
  ctx = dc.Context(prec=34, rounding=dc.ROUND_HALF_EVEN)
  if propfr and a != 0:
    part = ctx.divide(D(num), D(den))
    v = ctx.add(D(a), part) if sign > 0 else ctx.subtract(D(-a), part)
  else:
    part = ctx.divide(D(num + a * den), D(den))
    v = ctx.add(D(0), part) if sign > 0 else ctx.subtract(D(0), part)
  return v, (a, num, den)


def fract():
  body = [HEADER_IN, ""] + CLEAR_TI
  cases = [("ANY", 9999, ["3.14159265358979323846264338327950", "2.718281828459045235360287471352662", "7.142857142857142857142857142857143",
                          "12.5", "1.414213562373095048801688724209698", "100.0001", "5.00004"]),
           ("FIX", 16, ["2.03125", "2.09375", "3.1", "4.96875", "6.5"]),
           ("FAC", 64, ["3.14159265358979323846264338327950", "2.0078125", "1.9921875", "5.5"])]
  faults = []
  for how, dmx, vals in cases:
    body += ["; DENANY %d DENFIX %d, DMX %d" % (how == "ANY", how == "FIX", dmx),
             "Func: fnDenMax", "In:  FARG=%d" % dmx, "Out: EC=0", "Func: fnRound"]
    for m in range(7):
      for propfr in (1, 0):
        for s in vals:
          for sign in ("", "-"):
            x = D(sign + s)
            v, (a, num, den) = fract_value(x, dmx, how, propfr)
            line_in = 'In:  DSP=FIX2 DRM=%d FL_FRACT=1 FL_PROPFR=%d FL_DENANY=%d FL_DENFIX=%d FL_ASLIFT=0 RX=Real:"%s"' % (m, propfr, how == "ANY", how == "FIX", str(x))
            line_out = "Out: EC=0 RXT=%s" % str(v)
            if sign == "-" and not (propfr and a != 0):
              if m == 1:
                faults.append((how, dmx, ";" + line_in, ";" + line_out))
              continue
            body += [line_in, line_out]
    body.append("")
  body += ["; Fault F3, not run: a negative value shown as n/d. roundReal converts the numerator with strtol, which keeps the minus sign, then subtracts n/d from 0 because the text",
           "; starts with a minus, so ROUND stores +n/d. The cases below state the value the line shows."]
  for how, dmx, a, b in faults:
    if (how, dmx) != (faults[faults.index((how, dmx, a, b)) - 1][0:2] if faults.index((how, dmx, a, b)) > 0 else None):
      body += [";Func: fnDenMax", ";In:  FARG=%d" % dmx, ";Out: EC=0", ";Func: fnRound"]
    body += [a, b]
  body += ["", "; Fault F4, not run: with PROPFR set, a value below 1 is shown as n/d without an integer part, and roundReal searches the text for the space that follows an integer",
           "; part, past the end of displayValueX. The measured result on t47 is NaN."]
  for m in range(7):
    body += [';In:  DSP=FIX2 DRM=%d FL_FRACT=1 FL_PROPFR=1 FL_DENANY=1 FL_DENFIX=0 FL_ASLIFT=0 RX=Real:"0.75"' % m, ";Out: EC=0 RXT=0.75"]
  write("drm_fract_cov", [
    "Coverage: ROUND under FRACT, and that DRM does not reach it. The X line shows the fraction fraction() finds and ROUND",
    "stores its value. RXT checks the stored text. DRM 0 to 6; PROPFR set and clear; DENANY with DMX 9999, DENFIX with DMX",
    "16, the factors of DMX 64; positive values, and negative values shown as a b/c. Negative n/d and PROPFR below 1 are",
    "at the end, not run: see the fault notes there. Expected: Python fractions and decimal, probe/gen_drm_ext_cov.py.",
  ], body, RESTORE_FRACT)


RESTORE_FRACT = ["; back to the defaults, so the next file starts from them",
                 "Func: fnDenMax", "In:  FARG=9999", "Out: EC=0", "Func: fnRound",
                 'In:  DSP=ALL3 DRM=1 FL_TRL0=1 FL_ENGOVR=0 FL_FRACT=0 FL_PROPFR=1 FL_DENANY=1 FL_DENFIX=1 FL_ASLIFT=0 RX=Real:"1"',
                 'Out: EC=0 DRM=1 RX=Real:"1"']

# 5. UNIT. DSP=UN n rounds in the ENG block, so the digits follow the ENG rule. Measured on t47 2026-09-23: a value shown with an SI prefix (ENG exponent
# -15 to 15 but not 0) loses the prefix in displayValueX, so ROUND stores the mantissa alone: UNIT 3 of 12345.678 gives 12.35. Beyond the prefixes the
# exponent digits reach displayValueX with no e: UNIT 2 of 3.14159E18 gives 3.1418, of 3.14159E-21 NaN. So the run cases are those whose rounded ENG
# exponent is 0.
def unit():
  body = [HEADER_IN, ""] + CLEAR_TI + ["Func: fnRound", ""]
  faults = []
  for m, mode in enumerate(dm.MODES):
    body.append("; DRM %d, %s" % (m, dm.NAMES[m]))
    for n in (0, 2, 5):
      for e in (-21, -2, 0, 1, 2, 5, 18, 22):
        for name, digits in dm.variants(n + 1):
          for sign in ("", "-"):
            x = D(sign + digits).scaleb(e - 33)
            r = dm.expect(x, "ENG", n, 1, 0, mode)
            ex = 3 * (r.adjusted() // 3) if r != 0 else 0
            li = 'In:  DSP=UN%d DRM=%d FL_ASLIFT=0 RX=Real:"%s"' % (n, m, str(x))
            lo = "Out: EC=0 RXT=%s" % str(r)
            if ex == 0:
              body += [li, lo]
            elif m == 1 and name in ("tie", "nines"):
              faults.append((abs(ex) >= 18, ";" + li, ";" + lo))
    body.append("")
  body += ["; Fault F5, not run: a value shown with an SI prefix. exponentToUnitDisplayString (addons.c) writes the prefix into the display string only, so displayValueX takes the",
           "; mantissa without its power of ten and ROUND stores the mantissa: 12.35 for 12345.678 under UNIT 3."]
  for big, a, b in faults:
    if not big:
      body += [a, b]
  body += ["", "; Fault F6, not run: a value beyond the prefixes. exponentToUnitDisplayString hands displayValueX to supNumberToDisplayString, which writes the exponent digits with no e,",
           "; so 3.14 x 10^18 is parsed as 3.1418 and 3.14 x 10^-21 as NaN."]
  for big, a, b in faults:
    if big:
      body += [a, b]
  write("drm_unit_cov", [
    "Coverage: display rounding under DRM in the UNIT format. UNIT rounds in the ENG block and ROUND keeps what the line",
    "shows; RXT checks the stored text. DRM 0 to 6; UNIT 0, 2 and 5; values shown without a prefix and without a power of",
    "ten, the six points of drm_round_cov, positive and negative. Values shown with a prefix or a power of ten are at the end,",
    "not run: see the two fault notes there. Expected: Python decimal, probe/drm_model.py and probe/gen_drm_ext_cov.py.",
  ], body, RESTORE_UNIT)


# 5b. UNIT with binary prefixes, FLAG_2TO10 (0x803D, set by the corpus key FL_0x803D; its catalog name is a glyph). Measured 2026-09-23 on t47 with
# flag 1024⒏ 1: a value below 1024 in size takes the FIX block with the UNIT digit count (display.c, flag2To10_baseunit_integer), so UNIT 3 of 12.5 shows
# 12.500 and of 0.0125 shows 0.013, and the FIX rules apply, the switch to SCI below exponent -n included. From 1024 the value is scaled by
# (1000/1024)^k, k = IP(log1024 |x|), and shown in ENG with the exponent 3k written as Ki, Mi and so on: 2000.5 shows 1.954 Ki and ROUND stores 1.954, the
# prefix dropped as in F5. 1000/1024 is 0.9765625 exactly, so a tie in the scaled value comes from x = tie x 1.024^k exactly.
B1017 = "1017592653589793238462643383279503"


def unit2():
  body = [HEADER_IN, ""] + CLEAR_TI + ["Func: fnRound", ""]
  for m, mode in enumerate(dm.MODES):
    body.append("; DRM %d, %s" % (m, dm.NAMES[m]))
    for n in (0, 3, 5):
      for e in (-5, -2, 0, 2):
        if e < -n and e == -5 and n == 5:
          continue
        for name, digits in dm.variants(dm.kept("FIX", n, 1, e)):
          for sign in ("", "-"):
            x = D(sign + digits).scaleb(e - 33)
            body.append('In:  DSP=UN%d DRM=%d FL_0x803D=1 FL_ASLIFT=0 RX=Real:"%s"' % (n, m, str(x)))
            body.append("Out: EC=0 RXT=%s" % str(dm.expect(x, "FIX", n, 1, 0, mode)))
      k = 3 + 1 + n                               # 1017.59... below 1024: FIX with 4 integer digits
      lead = B1017[:k]
      for name, digits in (("digits", B1017), ("tie", lead + "5" + "0" * (33 - k)), ("tie+", lead + "5" + "0" * (32 - k) + "1"),
                           ("tie-", lead + "4" + "9" * (33 - k))):
        for sign in ("", "-"):
          x = D(sign + digits).scaleb(3 - 33)
          body.append('In:  DSP=UN%d DRM=%d FL_0x803D=1 FL_ASLIFT=0 RX=Real:"%s"' % (n, m, str(x)))
          body.append("Out: EC=0 RXT=%s" % str(dm.expect(x, "FIX", n, 1, 0, mode)))
    body.append("")
  body += ["; Fault F5, not run: from 1024 up the line shows the scaled mantissa with a binary prefix, and ROUND stores the mantissa without it. The cases below state the value the",
           "; line shows, the ENG mantissa of x (1000/1024)^k times 1024^k: UNIT 3 of 2000.384, a tie at 1.9535 Ki."]
  for m, mode in enumerate(dm.MODES):
    for t, kk in (("1953.5", 1), ("1953.4999", 1), ("1234.5", 2), ("-1953.5", 1)):
      tie = D(t) * D(1000) ** (kk - 1)
      x = tie * D("1.024") ** kk
      shown = dm.expect(tie, "ENG", 3, 1, 0, mode)
      want = shown / D(1000) ** kk * D(1024) ** kk
      body.append(';In:  DSP=UN3 DRM=%d FL_0x803D=1 FL_ASLIFT=0 RX=Real:"%s"' % (m, str(x)))
      body.append(";Out: EC=0 RXT=%s" % str(want))
  write("drm_unit2_cov", [
    "Coverage: display rounding under DRM in UNIT with binary prefixes (flag 1024^n, set by its number, FL_0x803D). Below",
    "1024 the value is shown by the FIX rules with the UNIT digit count. RXT checks the stored text. DRM 0 to 6; UNIT 0, 3",
    "and 5; exponents -5 to 2 and 1017.59...; the six points of drm_round_cov, both signs. From 1024 up, shown with Ki, Mi,",
    "fault F5 of drm_unit_cov applies: at the end, not run. Expected: Python decimal, probe/gen_drm_ext_cov.py.",
  ], body, RESTORE_UNIT2)


RESTORE_UNIT2 = ["; back to the defaults, so the next file starts from them",
                 'In:  DSP=ALL3 DRM=1 FL_TRL0=1 FL_ENGOVR=0 FL_0x803D=0 FL_ASLIFT=0 RX=Real:"1"',
                 'Out: EC=0 DRM=1 RX=Real:"1"']

# 10b. The printer route. With PRTACT set (0xC020, FL_0xC020) the printing of X (fnP_All_Regs, PRN_Xr) formats the real through real34ToDisplayString
# with grouping off and 16 digits (print.c _real34ToPrintString) and sends the text byte by byte; the testSuite HAL keeps the bytes and PRX= compares the
# number in them. Measured 2026-09-23 with the scratch testSuite: four prints in one file gave 2.35, 2.34, -1.24 and 12345678.13. The text: FIX with its
# decimals and the radix mark always written; SCI and ENG as the mantissa, then E and the exponent with no + and none at exponent 0. Kept to 12 glyphs.
# With grouping off GROUPWIDTH_LEFT1 is 0, so SIG goes to SCI once the exponent is above n: measured, 9999.5 at SIG 3 under DRM 1 prints 1.000E4.
def print_text(r, kind, n):
  if kind in ("FIX", "SIG"):
    t = format(r, "f")
    return t if "." in t else t + "."
  e = r.adjusted()
  ex = e if kind == "SCI" else 3 * (e // 3)
  mant = r.scaleb(-ex)
  t = format(mant, "f")
  if "." not in t:
    t += "."
  return t + ("E%d" % ex if ex != 0 else "")


def print_cov():
  body = [HEADER_IN, "Func: fnP_All_Regs", ""]
  sets = [("FIX", 0, 1, [0, 3]), ("FIX", 2, 1, [-1, 2, 6]), ("FIX", 6, 1, [0, 3]), ("SCI", 2, 1, [-12, 0, 5]), ("SCI", 6, 1, [-3, 8]),
          ("ENG", 2, 1, [-5, 1, 7]), ("SIG", 3, 1, [0, 2, 3])]
  for m, mode in enumerate(dm.MODES):
    body.append("; DRM %d, %s" % (m, dm.NAMES[m]))
    for kind, n, sig0, exps in sets:
      for e in exps:
        for name, digits in dm.variants(dm.kept(kind, n, sig0, e)):
          for sign in ("", "-"):
            x = D(sign + digits).scaleb(e - 33)
            r = dm.expect(x, kind, n, sig0, 0, mode, 0)       # grouping off: the first group width is 0
            body.append('In:  FARG=6 FL_0xC020=1 DSP=%s DRM=%d FL_TRL0=%d FL_ENGOVR=0 RX=Real:"%s"' % (dsp(kind, n), m, sig0, str(x)))
            sci = kind == "SIG" and (e < -3 or r.adjusted() - n > 0)   # the SIG switch of drm_model.expect with TRL0 set and a first group width of 0
            body.append("Out: EC=0 PRX=%s" % print_text(r, "SCI" if sci else kind, n))
    body.append("")
  write("drm_print_cov", [
    "Coverage: display rounding under DRM on the printer route, several prints in one run. With the print flag set, the",
    "printing of X formats it as the display does, without grouping; the testSuite HAL keeps the bytes and PRX checks the",
    "number printed. DRM 0 to 6; FIX 0, 2 and 6, SCI 2 and 6, ENG 2, SIG 3 with TRL0 set; the six points of drm_round_cov,",
    "both signs. Expected: Python decimal, probe/drm_model.py and probe/gen_drm_ext_cov.py.",
  ], body, RESTORE_PRINT)


RESTORE_PRINT = ["; back to the defaults, so the next file starts from them",
                 "Func: fnNop",
                 'In:  DSP=ALL3 DRM=1 FL_TRL0=1 FL_ENGOVR=0 FL_0xC020=0 FL_ASLIFT=0 RX=Real:"1"',
                 "Out: EC=0 DRM=1"]

RESTORE_UNIT = ["; back to the defaults, so the next file starts from them",
                'In:  DSP=ALL3 DRM=1 FL_TRL0=1 FL_ENGOVR=0 FL_ASLIFT=0 RX=Real:"1"',
                'Out: EC=0 DRM=1 RX=Real:"1"']

# 6. ALL where the width cuts the digits. Measured 2026-09-23 on t47 with probe/measure_all.py, ALL 3, 34 digit values of pi, both signs, the text ROUND
# parses: fixed notation for exponents -6 to 19, SCI below and above; the most significant digits that fit the X line are 17 for exponent -6 to -3, 18 for
# -2, 19 for -1, 20 (the NUMBER_OF_DISPLAY_DIGITS cap, not the width) for 0 to 19, 17 for SCI exponents -9 to -7 and 20 upwards, 16 for -10 downwards.
# numericFont draws every digit 16 columns wide (rasterFontsData.c), so the fit depends on the digit count only. real34ToString shrinks the digit count
# from 20 until the string fits, and in fixed notation the trailing zeros are dropped before the fit is tested, so a rounding that ends in zeros can be
# accepted at a longer count: the rule below tries each count from 20 down, as the code does.
ALL_FIT = {-12: 16, -8: 17, -6: 17, -5: 17, -4: 17, -3: 17, -2: 18, -1: 19, 5: 20, 22: 17}


def all_expect(x, mode):
  e = x.adjusted()
  fixed = -6 <= e <= 19
  have = len(x.normalize().as_tuple().digits)
  for count in range(20, 1, -1):
    r = dm.sig(x, count - 1, mode)
    if r.adjusted() != e:
      return None                               # a round-up into the next decade moves the fit; not used
    if fixed:
      shown = dm.strip_fraction(r)
      digits = len(shown.as_tuple().digits)
      if r != x:
        shown = r                               # TRL0 set and the value cut: the zeros the rounding leaves are shown digits
    else:
      shown = dm.sig(x, min(count, have) - 1, mode)
      digits = min(count, have)
    if digits <= ALL_FIT[e]:
      return shown
  return None


def all_cov():
  body = [HEADER_IN, ""] + CLEAR_TI + ["Func: fnRound", ""]
  for m, mode in enumerate(dm.MODES):
    body.append("; DRM %d, %s" % (m, dm.NAMES[m]))
    for e, fit in sorted(ALL_FIT.items()):
      for name, digits in dm.variants(fit)[:5]:
        for sign in ("", "-"):
          x = D(sign + digits).scaleb(e - 33)
          r = all_expect(x, mode)
          if r is None:
            continue
          body.append('In:  DSP=ALL3 DRM=%d FL_ASLIFT=0 RX=Real:"%s"' % (m, str(x)))
          body.append("Out: EC=0 RXT=%s" % str(r))
    body.append("")
  write("drm_all_cov", [
    "Coverage: display rounding under DRM in ALL 3 where the X line width cuts the digits. ROUND keeps what the line shows;",
    "RXT checks the stored text. DRM 0 to 6; exponents -12, -8, -6 to -1 and 22, where the width cuts 16 to 19 digits, and",
    "5, where the 20 digit cap cuts. Points rounding at the cut: digits of pi, a tie, the tie plus and minus one in the 34th",
    "digit, a tie on the other parity; positive and negative. The cut per exponent was measured on t47 with the digits of pi;",
    "see probe/gen_drm_ext_cov.py. Expected: Python decimal from that rule.",
  ], body)


# 7. Grouping and the radix. SIG switches to SCI (ENG under ENGOVR) when exponent - n exceeds GROUPWIDTH_LEFT1, which is IPGRP1 when set and else IPGRP
# (defines.h), so GAP (IPGRP and FPGRP together) and IPGRP1 move the switch; the rule is drm_model.expect with grp1. FIX and SCI are the controls, which
# the grouping does not reach. With the comma as the radix mark the line shows a comma and displayValueX a period, so ROUND is unchanged.
def group():
  body = [HEADER_IN, ""] + CLEAR_TI
  groups = [("GAP=2", None, 2), ("GAP=4", None, 4), ("GAP=0", None, 0), ("GAP=3", 1, 1), ("GAP=3", 5, 5)]
  for gap, grp1, g in groups:
    body += ["; %s%s" % (gap, "" if grp1 is None else ", IPGRP1 %d" % grp1),
             "Func: fnSettingsDispFormatGrp1L", "In:  FARG=%d" % (grp1 or 0), "Out: EC=0", "Func: fnRound"]
    for m, mode in enumerate(dm.MODES):
      for kind, n, sig0, engovr, exps in [("SIG", 2, 1, 0, [g + 1, g + 2, g + 3]), ("SIG", 2, 0, 0, [g + 1, g + 2, g + 3]), ("SIG", 3, 1, 1, [g + 3, g + 4]),
                                          ("FIX", 2, 1, 0, [4]), ("SCI", 3, 1, 0, [6])]:
        for e in exps:
          for name, digits in dm.variants(dm.kept(kind, n, sig0, e, g))[:5]:
            for sign in ("", "-"):
              x = D(sign + digits).scaleb(e - 33)
              r = dm.expect(x, kind, n, sig0, engovr, mode, g)
              body.append('In:  %s DSP=%s DRM=%d FL_TRL0=%d FL_ENGOVR=%d FL_ASLIFT=0 RX=Real:"%s"' % (gap, dsp(kind, n), m, sig0, engovr, str(x)))
              body.append("Out: EC=0 RXT=%s" % str(r))
    body.append("")
  body += ["; comma as the radix mark, IPGRP1 back to 0", "Func: fnSettingsDispFormatGrp1L", "In:  FARG=0", "Out: EC=0",
           "Item: ITM_GAPCOM_RX", 'In:  FL_ASLIFT=0 RX=Real:"1"', "Out: EC=0", "Func: fnRound"]
  for m, mode in enumerate(dm.MODES):
    for kind, n, sig0, engovr, exps in [("FIX", 2, 1, 0, [0, 3]), ("SIG", 3, 1, 0, [1, 7]), ("ENG", 2, 1, 0, [4]), ("SCI", 3, 1, 0, [-5])]:
      for e in exps:
        for name, digits in dm.variants(dm.kept(kind, n, sig0, e))[:5]:
          for sign in ("", "-"):
            x = D(sign + digits).scaleb(e - 33)
            r = dm.expect(x, kind, n, sig0, engovr, mode)
            body.append('In:  GAP=3 DSP=%s DRM=%d FL_TRL0=%d FL_ENGOVR=%d FL_ASLIFT=0 RX=Real:"%s"' % (dsp(kind, n), m, sig0, engovr, str(x)))
            body.append("Out: EC=0 RXT=%s" % str(r))
  body += ["", "; the period back as the radix mark", "Item: ITM_GAPPER_RX", 'In:  FL_ASLIFT=0 RX=Real:"1"', "Out: EC=0"]
  write("drm_group_cov", [
    "Coverage: display rounding under DRM with other grouping and the comma as radix mark. SIG, TRL0 set or clear, switches to",
    "SCI, or ENG under ENGOVR, where exponent - n exceeds the first group width: IPGRP1 when set, else IPGRP. GAP 2, 4 and 0,",
    "and GAP 3 with IPGRP1 1 and 5: SIG 2 with TRL0 set and clear and SIG 3 with TRL0 set under ENGOVR on both sides of the",
    "switch; FIX 2 and SCI 3 as controls. Comma radix: FIX 2, SIG 3 with TRL0 set, ENG 2, SCI 3. DRM 0 to 6; five points of",
    "drm_round_cov, both signs. RXT checks the stored text. Expected: Python decimal, probe/drm_model.py and",
    "probe/gen_drm_ext_cov.py.",
  ], body, RESTORE_GROUP)


RESTORE_GROUP = ["; back to the defaults, so the next file starts from them",
                 "Func: fnSettingsDispFormatGrp1L", "In:  FARG=0", "Out: EC=0", "Func: fnRound",
                 'In:  GAP=3 DSP=ALL3 DRM=1 FL_TRL0=1 FL_ENGOVR=0 FL_ASLIFT=0 RX=Real:"1"',
                 'Out: EC=0 DRM=1 RX=Real:"1"']

# 8. The HP35 profile. With checkHP true (defines.h: SDIGS 16 or fewer, DSTACK 1, RNG 99, input DP) real34ToDisplayString2 first rounds the value to 10
# significant digits with ctxtReal39, half even and not DRM (display.c, the realPlus at 10 digits), then rounds the display under DRM. So a point one unit
# below a tie in the 34th digit becomes a tie at 10 digits: SCI 3 of 3.141499..9 is 3.142 under DRM 1. SIG with TRL0 set is the exception, measured: its
# roundToSignificantDigits under DRM comes first (display.c, the DF_SF block before the checkHP block), so the 10 digit step finds nothing to round and
# SIG 3 of 31.41499..9 is 31.41 under DRM 0. fnSetHP35 stores the configuration in R35 and fnSetC47 recalls it.
def hp35():
  body = [HEADER_IN, ""] + CLEAR_TI + ["; the HP35 profile", "Func: fnSetHP35", 'In:  FL_ASLIFT=0 RX=Real:"1"', "Out: EC=0", "Func: fnRound", ""]
  for m, mode in enumerate(dm.MODES):
    body.append("; DRM %d, %s" % (m, dm.NAMES[m]))
    for kind, n, sig0, engovr, exps in [("FIX", 2, 1, 0, [0, 3]), ("FIX", 5, 1, 0, [1]), ("SCI", 3, 1, 0, [-5, 4]), ("SCI", 7, 1, 0, [2]),
                                        ("ENG", 2, 1, 0, [4]), ("SIG", 3, 1, 0, [1]), ("SIG", 3, 0, 0, [1])]:
      for e in exps:
        for name, digits in dm.variants(dm.kept(kind, n, sig0, e))[:5]:
          for sign in ("", "-"):
            x = D(sign + digits).scaleb(e - 33)
            r = dm.expect(x if (kind == "SIG" and sig0) else dm.round_to(x, 10), kind, n, sig0, engovr, mode)
            body.append('In:  DSP=%s DRM=%d FL_TRL0=%d FL_ENGOVR=%d FL_ASLIFT=0 RX=Real:"%s"' % (dsp(kind, n), m, sig0, engovr, str(x)))
            body.append("Out: EC=0 RXT=%s" % str(r))
    body.append("")
  # A tie at the 10 digit step itself: 11 significant digits, the 11th a 5. Shown with 10 digits (SCI 9, FIX 5 of a 5 digit integer part), so the
  # display rounding under DRM takes nothing further off and the case isolates the 10 digit step.
  ties = [("SCI", 9, "1.2345678925"), ("SCI", 9, "1.2345678935"), ("FIX", 5, "12345.678925"), ("FIX", 5, "12345.678935")]
  body.append("; the 10 digit step at a tie: half even (bug H1, to round half away from zero; the half up cases are at the end)")
  later = []
  for m in (0, 1, 4, 6):
    for kind, n, s in ties:
      for sign in ("", "-"):
        x = D(sign + s)
        now = dm.expect(dm.round_to(x, 10, dm.MODES[0]), kind, n, 1, 0, dm.MODES[m])
        fixed = dm.expect(dm.round_to(x, 10, dm.MODES[1]), kind, n, 1, 0, dm.MODES[m])
        line = 'In:  DSP=%s DRM=%d FL_TRL0=1 FL_ENGOVR=0 FL_ASLIFT=0 RX=Real:"%s"' % (dsp(kind, n), m, str(x))
        body += [line, "Out: EC=0 RXT=%s" % str(now)]
        later += [";" + line, ";Out: EC=0 RXT=%s" % str(fixed)]
  body += ["", "; Bug H1, fix in the next commit, not run: the 10 digit step (display.c, realPlus with ctxtReal39 at 10 digits) rounds half even. It is to round half away from zero. The",
           "; cases below state that result; they replace the cases above that assert half even."] + later + [""]
  body += ["; back to the C47 profile, which recalls the configuration from R35; R35 cleared",
           "Func: fnSetC47", 'In:  FL_ASLIFT=0 RX=Real:"1"', "Out: EC=0", "Func: fnRound", 'In:  R35=Real:"0" FL_ASLIFT=0 RX=Real:"1"', "Out: EC=0"]
  write("drm_hp35_cov", [
    "Coverage: display rounding under DRM in the HP35 profile. The value is rounded to 10 digits half even first, then the",
    "display rounds under DRM, so a point one unit below a tie in the 34th digit is shown as a tie. RXT checks the stored",
    "text; SIG with TRL0 set rounds once, under DRM, before the 10 digit step. DRM 0 to 6; FIX 2 and 5, SCI 3 and 7, ENG 2,",
    "SIG 3 with TRL0 set and clear; five points of drm_round_cov, both signs. fnSetHP35 and fnSetC47 enter and leave the",
    "profile. Expected: Python decimal, probe/drm_model.py and probe/gen_drm_ext_cov.py.",
  ], body)


# 11. DMS angles and times keep their own rounding, not DRM; MR 1830 edits those lines. These cases assert the present behaviour.
# DMS line (angle34ToDisplayString2, read in display.c and measured): the angle goes to D.MS through real34FromDegToDms at 34 digits, then the seconds are
# shown with two decimals rounded half up (DEC_ROUND_HALF_UP) on the magnitude, whatever DSP and DRM. The values below are exact in decimal degrees, so the
# conversion adds no rounding and the rule is round half up of the hundredths. The one exception is the known double rounding: 29.995 seconds keyed as
# D.MS is stored below the tie, 0.0083319444..4 degrees, the 34 digit conversion gives 0.0029995 exactly, and the line shows 30.00 where one rounding of
# the stored value gives 29.99.
# Time line (timeToDisplayString, measured on t47): TDISP 1 and 2 show hours and minutes, truncated; TDISP 3 and up show seconds with TDISP - 3 decimals,
# truncated; TDISP 0 shows every decimal. ROUND of a time (roundTime, round.c): TDISP 0 leaves it, TDISP 1 and 2 truncate to minutes, TDISP 3 and up round
# the seconds to TDISP - 3 decimals under RM, not DRM; so at TDISP 3 the line shows 12:34:59 and ROUND of 12:34:59.95 gives 12:35:00 under RM 0.
def dms_line(deg):
  import decimal as dc
  neg = deg < 0
  hs = (abs(deg) * 360000).quantize(D(1), rounding=dc.ROUND_HALF_UP)
  d, rem = divmod(int(hs), 360000)
  mnt, rem = divmod(rem, 6000)
  return "%s%dD%dM%d.%02dS" % ("-" if neg else "", d, mnt, rem // 100, rem % 100)


def time_line(sec, t):
  import decimal as dc
  neg = sec < 0
  a = abs(sec)
  if t in (1, 2):
    mins = int(a // 60)
    return "%s%d:%02d" % ("-" if neg else "", mins // 60, mins % 60)
  whole = int(a)
  h, rem = divmod(whole, 3600)
  mnt, s = divmod(rem, 60)
  frac = a - whole
  if t == 0:
    fd = str(frac.normalize())[2:] if frac != 0 else ""
  else:
    fd = str((frac * D(10) ** (t - 3)).to_integral_value(rounding=dc.ROUND_DOWN)).zfill(t - 3) if t > 3 else ""
  return "%s%d:%02d:%02d%s" % ("-" if neg else "", h, mnt, s, ("." + fd) if fd else "")


def time_rnd(sec, t, rmode):
  import decimal as dc
  if t == 0:
    return sec
  if t in (1, 2):                                               # bug T1: const34_60 is 6E+1, so 754 x 60 is stored 4524E+1, the text 4.524E+4
    ctx = dc.Context(prec=34, rounding=dm.MODES[rmode])
    return ctx.multiply(ctx.divide(sec, D(60)).to_integral_value(rounding=dc.ROUND_DOWN), D("6E+1"))
  n = t - 3
  return sec.scaleb(n).to_integral_value(rounding=dm.MODES[rmode]).scaleb(-n)


def dms_time():
  body = [HEADER_IN, ""] + CLEAR_TI + ["; DMS line: the seconds rounded half up to two decimals, whatever DSP and DRM", "Func: fnNop"]
  degs = ["12.0003125", "12.2509375", "0.5015625", "45.7521875", "359.9996875"]
  for m in range(7):
    for fmt in ("FIX2", "ALL3", "SCI6"):
      for s in degs:
        for sign in ("", "-"):
          x = D(sign + s)
          body.append('In:  DSP=%s DRM=%d AM=DMS FL_ASLIFT=0 RX=Real:"%s":DMS' % (fmt, m, str(x)))
          body.append('Out: EC=0 DSX="%s"' % dms_line(x))
  body += ["", "; the known double rounding, bug D1: 29.995 seconds keyed as D.MS, stored below the tie, shown as 30.00 (one rounding gives 29.99)"]
  for m in range(7):
    body.append('In:  DSP=FIX2 DRM=%d AM=DMS FL_ASLIFT=0 RX=Real:"0.008331944444444444444444444444444444":DMS' % m)
    body.append('Out: EC=0 DSX="0D0M30.00S"')
  body += ["; Bug D1, fix in the next commit, not run: the stored angle is 29.99499... seconds, below the tie, and the D.MS route rounds it twice, so the line shows 30.00. The",
           "; cases below state one rounding of the stored angle, the seconds half up to two decimals whatever DRM: 29.99; they replace the cases above."]
  for m in range(7):
    x = D("0.008331944444444444444444444444444444")
    body.append(';In:  DSP=FIX2 DRM=%d AM=DMS FL_ASLIFT=0 RX=Real:"%s":DMS' % (m, str(x)))
    body.append(';Out: EC=0 DSX="%s"' % dms_line(x))
  body += ["", "; time line: truncated at TDISP 1 to 5, every decimal at TDISP 0"]
  secs = ["45299.95", "3599.999", "45299.5", "86399.9999"]
  for t in (0, 2, 3, 4, 5):
    body += ["Func: fnDisplayFormatTime", "In:  FARG=%d" % t, "Out: EC=0", "Func: fnNop"]
    for m in (0, 1, 4):
      for s in secs:
        for sign in ("", "-"):
          x = D(sign + s)
          body.append('In:  DRM=%d FL_ASLIFT=0 RX=Time:"%s"' % (m, str(x)))
          body.append('Out: EC=0 DSX="%s"' % time_line(x, t))
  body += ["", "; ROUND of a time: TDISP 1 and 2 truncate to minutes, TDISP 3 and up round under RM; DRM is not used"]
  for t in (0, 2, 3, 4, 5):
    body += ["Func: fnDisplayFormatTime", "In:  FARG=%d" % t, "Out: EC=0", "Func: fnRound"]
    for rmode in (0, 1, 4, 6):
      for m in (0, 3, 5):
        for s in secs:
          for sign in ("", "-"):
            x = D(sign + s)
            body.append('In:  RMODE=%d DRM=%d FL_ASLIFT=0 RX=Time:"%s"' % (rmode, m, str(x)))
            body.append("Out: EC=0 RXTP=%s" % str(time_rnd(x, t, rmode)))
  body += ["", "; Fault F7, not run: ROUND of a DMS angle. The DMS line writes only the whole degrees into displayValueX, from the degree part it formats with real34ToDisplayString2,",
           "; so ROUND stores 12 for 12 degrees 0 minutes 1.13 seconds. The case states the value the line shows.",
           ";Func: fnRound",
           ';In:  DSP=FIX2 DRM=1 AM=DMS FL_ASLIFT=0 RX=Real:"12.0003125":DMS',
           ";Out: EC=0 RXT=%s" % str(dm.round_to(D(12) + D("1.13") / 3600, 34))]
  body += ["", "; Bug T1, fix in the next commit, not run: ROUND of a time at TDISP 1 and 2 stores the minutes times 60 with exponent +1, 45240 as 4524E+1, written 4.524E+4. Measured",
           "; with a probe in roundTime: const34_60 is 6E+1 at run time, because generateConstant34 reduces every constant it writes (generateConstants.c:123), and round.c:66",
           "; multiplies by it. The value is right, the stored form is not the whole seconds with exponent 0. The cases below state that form; they replace the TDISP 2 cases above.",
           ";Func: fnDisplayFormatTime", ";In:  FARG=2", ";Out: EC=0", ";Func: fnRound"]
  for s in secs:
    for sign in ("", "-"):
      x = D(sign + s)
      body.append(';In:  RMODE=0 DRM=1 FL_ASLIFT=0 RX=Time:"%s"' % str(x))
      body.append(";Out: EC=0 RXTP=%s" % str(time_rnd(x, 2, 0).quantize(D(1))))
  body += ["", "; Bug D2, fix in the next commit, direction not decided, so no expected result is stated: at TDISP 3 to 5 the time line truncates the seconds (display.c,",
           "; timeToDisplayString, DEC_ROUND_DOWN) while ROUND rounds them under RM (round.c:75). 12:34:59.95 at TDISP 3 shows 12:34:59 and ROUND stores 12:35:00 under RM 0. The",
           "; two sections above assert both as they are."]
  write("drm_dms_time_cov", [
    "Coverage: DMS angles and times, which keep their own rounding and not DRM. DSX checks the X line text, compacted:",
    "degree D, minute M, second S, spaces dropped. DMS: the seconds half up to two decimals under FIX 2, ALL 3 and SCI 6",
    "and DRM 0 to 6, and the known double rounding of 29.995 seconds. Time: the line truncated at TDISP 2 to 5; ROUND at",
    "TDISP 0 to 5 under RM 0, 1, 4 and 6 and DRM 0, 3 and 5. ROUND of a DMS angle is at the end, not run: see the fault",
    "note there. Expected: Python decimal from the rules in probe/gen_drm_ext_cov.py.",
  ], body, RESTORE_TIME)


RESTORE_TIME = ["; back to the defaults, so the next file starts from them",
                "Func: fnDisplayFormatTime", "In:  FARG=0", "Out: EC=0", "Func: fnRound",
                'In:  RMODE=0 AM=DEG DSP=ALL3 DRM=1 FL_TRL0=1 FL_ENGOVR=0 FL_ASLIFT=0 RX=Real:"1"',
                'Out: EC=0 DRM=1 RX=Real:"1"']

# 2b. The narrower complex line. complex34ToDisplayString (display.c:1397-1436) renders both parts on one line and, while the line is too wide, cuts FIX
# decimals or the SCI, ENG and SIG digits (SCI, ENG and SIG become ALL at 3), or the ALL digit count. Measured 2026-09-23 on t47 with probe/measure_cplx.py:
# ROUND of a complex whose parts are both the 34 digits of pi at exponent e, all three sign pairs giving the same cut. CPLX_CUT is the significant digits kept
# per part where the cut took digits off; exponents where the format goes to SCI are fault F1 and left out, and ENG and SIG below exponent 0 are left out
# because the loop turns them into ALL there. Every digit is 16 columns wide in numericFont, so a value of the same exponent and digit count has the same
# width: the points below are those of drm_round_cov less the all-nines point, whose round-up adds a digit.
CPLX_CUT = {("FIX", 2): {7: 9, 8: 9},
            ("FIX", 6): {3: 9, 4: 9, 5: 9, 6: 9, 7: 9, 8: 9},
            ("FIX", 10): {-3: 6, -2: 7, -1: 8, 0: 9, 1: 9, 2: 9, 3: 9, 4: 9, 5: 9, 6: 9, 7: 9, 8: 9},
            ("ENG", 6): {12: 6, 13: 6, 14: 6, 15: 6},
            ("ENG", 10): {0: 9, 1: 9, 2: 9, 3: 7, 4: 7, 5: 7, 6: 7, 7: 7, 8: 7, 9: 7, 10: 7, 11: 7, 12: 6, 13: 6, 14: 6, 15: 6},
            ("SIG", 10): {0: 9, 1: 9, 2: 9, 3: 9, 4: 9, 5: 9, 6: 9, 7: 9, 8: 9},
            ("ALL", 3): {-3: 6, -2: 7, -1: 8, 0: 9, 1: 9, 2: 9, 3: 9, 4: 9, 5: 9, 6: 9, 7: 9, 8: 9}}


def cut_expect(x, kind, e, k, mode):
  if kind == "FIX":
    return dm.expect(x, "FIX", k - e - 1, 1, 0, mode)
  if kind in ("ENG", "SIG"):
    return dm.expect(x, kind, k - 1, 1, 0, mode)
  for count in range(20, k, -1):                # ALL drops trailing zeros before the width test: a longer count must not end in a zero
    r = dm.sig(x, count - 1, mode)
    if r.adjusted() != e or len(dm.strip_fraction(r).as_tuple().digits) < count:
      return None
  r = dm.sig(x, k - 1, mode)
  return r if r != x else dm.strip_fraction(r)  # TRL0 set and the value cut: the zeros the rounding leaves are shown digits


def cplx_narrow():
  body = [HEADER_IN, ""] + CLEAR_TI + ["Func: fnRound", ""]
  for m, mode in enumerate(dm.MODES):
    body.append("; DRM %d, %s" % (m, dm.NAMES[m]))
    for (kind, n), cuts in CPLX_CUT.items():
      for e, k in sorted(cuts.items()):
        vs = dm.variants(k)[:5]
        for v in range(5):
          for sre, sim in (("", ""), ("-", "")):
            re_ = D(sre + vs[v][1]).scaleb(e - 33)
            im_ = D(sim + vs[(v + 1) % 5][1]).scaleb(e - 33)
            rr, ri = cut_expect(re_, kind, e, k, mode), cut_expect(im_, kind, e, k, mode)
            if rr is None or ri is None:
              continue
            body.append('In:  DSP=%s DRM=%d FL_TRL0=1 FL_ENGOVR=0 FL_ASLIFT=0 RX=Cplx:"%s i %s"' % (dsp(kind, n), m, str(re_), str(im_)))
            body.append("Out: EC=0 RXTP=%s,%s" % (str(rr), str(ri)))
    body.append("")
  write("drm_cplxw_cov", [
    "Coverage: display rounding under DRM where the complex line is too wide and complex34ToDisplayString cuts the digits.",
    "ROUND keeps what the line shows; RXTP checks both parts. FIX 2, 6 and 10, ENG 6 and 10, SIG 10 with TRL0 set and ALL 3,",
    "at the sizes where the cut takes digits off, 6 to 9 digits kept per part, measured on t47 with the digits of pi.",
    "DRM 0 to 6; five points of drm_round_cov, the imaginary part on the next point; real part positive and negative.",
    "Expected: Python decimal from the measured cut, probe/gen_drm_ext_cov.py.",
  ], body)


stack()
cplx()
cplx_narrow()
matrix()
fract()
unit()
unit2()
print_cov()
all_cov()
group()
hp35()
dms_time()
for k, v in COUNTS.items():
  print("%-24s %6d cases" % (k, v))
