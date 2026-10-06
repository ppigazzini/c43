#!/usr/bin/env python3
# Report revision 1, part B. AMORT with flag HP12C set, at factory settings (--reset, RM and FRM untouched), on FIN-12C before DRM step 1 (b51a749e6, runF0),
# master 3244db3bd (runM), and for comparison ae75880a9 (runF) and 5774eeb30 (runS). Every run is t47 --reset with cwd the build's run folder.
import subprocess

SIM = "/Users/jacomostert/c43/_Project_Improvements/_scratch/rev1-sim/"
NOISE = ("gdk", "xpc", "nsxpc", "connection invalid", "listener")
BUILDS = [("F0 b51a749e6", "runF0", True, True), ("M 3244db3bd", "runM", False, False), ("F ae75880a9", "runF", True, True), ("S 5774eeb30", "runS", False, False)]
CASES = [("1E13 / -7E10", "10000000000000.", "-70000000000."), ("100000 / -716.41", "100000.", "-716.41")]

for bname, folder, fin, frm in BUILDS:
  for tag, pv, pmt in CASES:
    for fl in (1, 0):
      rng = "nim 1; a.p1; nim 12; a.p2; " if fin else "nim 1; p1; nim 12; p2; "
      ops = ('bal; puts "P|BAL=[reg X]"; ' + ("a.sint" if fin else "Σint") + '; puts "P|INT=[reg X]"; ' + ("a.sprn" if fin else "Σprn")
             + '; puts "P|PRN=[reg X]"; rm#; puts "P|RM#=[reg X]"')
      if frm:
        ops += '; f.frm#; puts "P|FRM#=[reg X]"'
      dsl = ("flag HP12C %d; var NPPER 360.; var {I%%/a} 7.75; var {PPER/a} 12.; var {CPER/a} 12.; var PV %s; var PMT %s; var FV 0.; " % (fl, pv, pmt)) + rng + ops
      out = subprocess.run(["./t47", "--reset", "--exec", dsl], cwd=SIM + folder, capture_output=True, text=True, errors="replace").stdout
      keep = [l for l in out.splitlines() if l.startswith("P|") or ("rror" in l) or ("not found" in l) or ("invalid" in l.lower())]
      keep = [l for l in keep if not any(n in l.lower() for n in NOISE)]
      print("=== %s  %s  HP12C=%d\n    DSL: %s\n    %s" % (bname, tag, fl, dsl, "  ".join(keep)))
