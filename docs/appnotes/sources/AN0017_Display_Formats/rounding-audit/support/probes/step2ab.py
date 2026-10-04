#!/usr/bin/env python3
# Step 2 A/B at the default DRM: the same scripts on the baseline (pre, old display.c with probes) and on step 2 (post). Every probed display string is
# compared byte for byte, keyed by probe kind, input and format. The probe's fourth field is RM on pre and DRM on post, so it is left out of the key.
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
import dprobe, dprobe_li

PRE = "/Users/jacomostert/c43/_Project_Improvements/_scratch/rounding-audit/dprobe3/t47"
POST = "/Users/jacomostert/c43/_Project_Improvements/_scratch/rounding-audit/step2/post/t47"


def collect(t47, script):
  out = subprocess.run([t47, "--reset", "--exec", script], cwd=os.path.dirname(t47), capture_output=True, text=True, errors="replace",
                       env=dict(os.environ, C47PROBE="1"), timeout=1200).stdout
  got = {}
  for line in out.splitlines():
    p = line.split("|")
    if p[0] == "PROBE":
      got.setdefault(("R", p[1], p[2], p[3]), p[5])
    elif p[0] in ("PROBELI", "PROBEAN", "PROBETM"):
      got.setdefault((p[0],) + tuple(p[1:-1]), p[-1] if p[0] != "PROBELI" else p[2])
  return got


def scripts():
  vals = dprobe.values()
  vals += ["-" + s for s in vals[::3]]
  entries = []
  for s in vals:
    t = s.lstrip("-")
    entries += ["nim %s" % (t if ("." in t or "E" in t) else t + ".")] + (["chs"] if s.startswith("-") else []) + ["press ENTER", "snapx cap"]
  for fmt in ("fix 0", "fix 2", "fix 4", "fix 8", "sci 0", "sci 2", "sci 5", "eng 0", "eng 2", "eng 5", "all 0"):
    yield fmt, "; ".join([fmt] + entries)
  for fmt in ("sig 0", "sig 2", "sig 5"):
    for sig0 in (0, 1):
      yield "%s TRL0=%d" % (fmt, sig0), "; ".join(["flag TRL0 %d" % sig0, fmt] + entries)
  li = [s for s in dprobe_li.values() if dprobe_li.build(s) is not None]
  for c0 in range(0, len(li), 40):
    cmds = []
    for s in li[c0:c0 + 40]:
      cmds += dprobe_li.build(s) + ["press ENTER", "snapx cap"]
    yield "long integers %d" % c0, "; ".join(cmds)
  dms = []
  for d in ("0", "10", "359"):
    for m in ("00", "30", "59"):
      for sec in ("59995", "599949999", "29995", "00005", "30"):
        dms += ["nim %s.%s%s" % (d, m, sec), "⇒d.ms", "press ENTER", "snapx cap"]
  yield "DMS", "; ".join(["fix 2"] + dms)
  tm = ["nim 12.345995", "h.ms→ℸ", "press ENTER"]
  for k in (0, 2, 3, 4, 5):
    tm += ["tdisp %d" % k, "snapx cap"]
  yield "time", "; ".join(tm)


def main():
  total = diff = 0
  for name, script in scripts():
    a = collect(PRE, script)
    b = collect(POST, script)
    keys = set(a) | set(b)
    d = [k for k in keys if a.get(k) != b.get(k)]
    total += len(keys)
    diff += len(d)
    print("%-22s keys %5d  differ %d" % (name, len(keys), len(d)))
    for k in sorted(d)[:6]:
      print("    %s pre %s post %s" % (k[:3], bytes.fromhex(a.get(k, "")).decode("latin-1"), bytes.fromhex(b.get(k, "")).decode("latin-1")))
  print("compared %d, differ %d" % (total, diff))


if __name__ == "__main__":
  main()
