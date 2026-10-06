#!/usr/bin/env python3
# Tallies a run of the uncommented bug corpus per bug id. Each Out: line of a block is classed by the DRM value its In: line sets: DRM=1, another DRM, or
# none (a setup case such as fnDisplayFormatTime FARG=2). Prints per id: cases in each class and the failed cases in each class, a failure being the Out:
# line's number named in the log. With --drm1-only (the MASTER port) a case of another DRM is skipped, so it is shown as not run. Failed lines outside every
# block are listed separately. Usage: rev1_bug_tally.py <bugmap.json> <rev1_results.json> [--drm1-only]
import json, sys

bm = json.load(open(sys.argv[1]))
rs = json.load(open(sys.argv[2]))
drm1_only = "--drm1-only" in sys.argv
print("%-18s %-4s %-5s %5s | %6s %6s | %6s %6s | %6s %6s" % ("file", "id", "kind", "cases", "DRM=1", "failed", "other", "failed", "noDRM", "failed"))
for name, v in bm.items():
  failed = set(rs[name]["failed_lines"])
  inside = set()
  for bid, b in v["blocks"].items():
    rng = set(range(b["first"], b["last"] + 1))
    inside |= {x for x in failed if x in rng}
    cls = {"1": [], "other": [], "none": []}
    for line, drm in b["outs"]:
      cls["1" if drm == "1" else ("none" if drm is None else "other")].append(line)
    f = {k: sum(1 for x in lst if x in failed) for k, lst in cls.items()}
    other_run = "skip" if drm1_only and cls["other"] else str(f["other"])
    print("%-18s %-4s %-5s %5d | %6d %6d | %6d %6s | %6d %6d" % (name, bid, b["kind"], len(b["outs"]), len(cls["1"]), f["1"], len(cls["other"]), other_run,
                                                                len(cls["none"]), f["none"]))
    stray = sorted(x for x in failed if x in rng and x not in {o[0] for o in b["outs"]})
    if stray:
      print("  failed lines in the block that are not an Out: line: %s" % stray)
  other = sorted(failed - inside)
  if other:
    print("%-18s failed lines outside every block: %d %s" % (name, len(other), other[:20]))
