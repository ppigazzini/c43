#!/usr/bin/env python3
# Report revision 1 measurements of the DRM user interface. F = ae75880a9 (FIN-12C-RM-import), S = 5774eeb30 (Display-Rounding).
# Every case runs in its own t47 process in the build's run folder under _scratch/rev1-sim. Usage: rev1_drv.py <group> [F|S ...]
import os, subprocess, sys

SIM = "/Users/jacomostert/c43/_Project_Improvements/_scratch/rev1-sim"
RUN = {"F": os.path.join(SIM, "runF"), "S": os.path.join(SIM, "runS")}
NOISE = ("gdk", "xpc", "nsxpc", "connection invalid", "listener")

# RD <tag>: RM# and DRM# read and dropped; on F the FRM getter F.FRM# as well
RD = {"S": 'proc RD {t} {rm#; set r [reg X]; dropx; drm#; set d [reg X]; dropx; puts "P|$t|RM=$r DRM=$d"}; ',
      "F": 'proc RD {t} {rm#; set r [reg X]; dropx; drm#; set d [reg X]; dropx; f.frm#; set f [reg X]; dropx; puts "P|$t|RM=$r DRM=$d FRM=$f"}; '}


def run(b, script, reset=True, allout=False):
  args = ["./t47"] + (["--reset"] if reset else []) + ["--exec", RD[b] + script]
  try:
    out = subprocess.run(args, cwd=RUN[b], capture_output=True, text=True, errors="replace", timeout=120)
    text = out.stdout + out.stderr
  except subprocess.TimeoutExpired:
    return ["TIMEOUT"]
  keep = []
  for line in text.splitlines():
    low = line.lower()
    if any(n in low for n in NOISE):
      continue
    if allout or line.startswith("P|") or "rror" in line or "not found" in line or "invalid" in line.lower() or "non-programmable" in line.lower() \
       or line.startswith("Register X") or "wrong" in line or "scriptable" in line or "annot" in line:
      keep.append(line)
  return keep


def cfglines(b, keys=("roundingMode:", "displayRoundingMode:")):
  p = os.path.join(RUN[b], "backup.cfg")
  if not os.path.exists(p):
    return ["CFG backup.cfg not written"]
  with open(p) as f:
    r = ["CFG " + l.strip() for l in f if l.startswith(keys)]
  return r


def rmcfg(b):
  p = os.path.join(RUN[b], "backup.cfg")
  if os.path.exists(p):
    os.remove(p)


def show(cid, b, dsl, res):
  print("=== %s [%s] %s" % (cid, b, dsl))
  for l in res:
    print("    " + l)


if __name__ == "__main__":
  import rev1_cases
  grp = sys.argv[1]
  builds = sys.argv[2:] or ["S", "F"]
  getattr(rev1_cases, "g_" + grp)(builds)
