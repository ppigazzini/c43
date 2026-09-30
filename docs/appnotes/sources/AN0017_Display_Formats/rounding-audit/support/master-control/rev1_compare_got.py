#!/usr/bin/env python3
# Compares the failure messages of two runs of the uncommented bug corpus, per bug id: for each Out: line that failed in both runs, whether the message
# text (expected and returned value) is the same. Prints per id: failed in A, failed in B, failed in both, same message, different message, with the first
# different pair. Usage: rev1_compare_got.py <bugmap.json> <logs A> <logs B>
import json, os, re, sys

bm = json.load(open(sys.argv[1]))


def messages(logs, name):
  out = {}
  log = open(os.path.join(logs, name + ".log"), errors="replace").read()
  for block in re.split(r"-{20,}", log):
    m = re.search(r"in file %s line (\d+)" % re.escape(name + ".txt"), block)
    if m:
      lines = block.split("\n")
      k = max(i for i, l in enumerate(lines) if l.startswith("IN: "))
      text = [l for l in lines[:k] if l.strip()]
      out[int(m.group(1))] = text[-1].strip() if text else ""  # the message line printed before the In: line
  return out


print("%-18s %-4s %6s %6s %6s %6s %6s" % ("file", "id", "A", "B", "both", "same", "differ"))
for name, v in bm.items():
  a, b = messages(sys.argv[2], name), messages(sys.argv[3], name)
  for bid, blk in v["blocks"].items():
    outs = [o[0] for o in blk["outs"]]
    fa, fb = [x for x in outs if x in a], [x for x in outs if x in b]
    both = [x for x in fa if x in b]
    same = [x for x in both if a[x] == b[x]]
    diff = [x for x in both if a[x] != b[x]]
    print("%-18s %-4s %6d %6d %6d %6d %6d" % (name, bid, len(fa), len(fb), len(both), len(same), len(diff)))
    if diff:
      print("   line %d\n     A: %s\n     B: %s" % (diff[0], a[diff[0]][:200], b[diff[0]][:200]))
