#!/usr/bin/env python3
# Writes each drm_*_cov.txt of <src dir> to <out dir> with the commented cases of every bug or fault block made active in place, so every line keeps its number.
# A block opens at a line "; Bug <id>," or "; Fault <id>," and ends at the first line that does not start with ';'. A commented case line inside it is ';'
# directly followed by Func:, In:, Out:, Item: or Acc:. Writes <out dir>/rev1_bugmap.json: per file, per id, the block's line range and, for every Out: line,
# its line number and the DRM value of the In: line before it (None when that In: line sets none). Also reports commented case lines outside every block.
# Usage: rev1_uncomment_bugs.py <src dir> <out dir>
import json, os, re, sys

src_dir, out_dir = sys.argv[1], sys.argv[2]
os.makedirs(out_dir, exist_ok=True)
head = re.compile(r"^; (Bug|Fault) ([A-Z]+[0-9]+),")
case = re.compile(r"^;(Func|In|Out|Item|Acc):", re.I)
result = {}
for name in sorted(f for f in os.listdir(src_dir) if f.startswith("drm_") and f.endswith("_cov.txt")):
  lines = open(os.path.join(src_dir, name), encoding="utf-8").read().split("\n")
  blocks, outside, cur, last_drm = {}, [], None, None
  for i, l in enumerate(lines):
    m = head.match(l)
    if m:
      cur = m.group(2)
      blocks.setdefault(cur, {"kind": m.group(1), "first": i + 1, "last": i + 1, "outs": []})
      continue
    if cur and not l.startswith(";"):
      cur = None
    if case.match(l):
      if cur is None:
        outside.append(i + 1)
        continue
      lines[i] = l[1:]
      blocks[cur]["last"] = i + 1
      if l[1:].upper().startswith("IN:"):
        d = re.search(r"\bDRM=(\d)", l)
        last_drm = d.group(1) if d else None
      if l[1:].upper().startswith("OUT:"):
        blocks[cur]["outs"].append([i + 1, last_drm])
  open(os.path.join(out_dir, name), "w", encoding="utf-8").write("\n".join(lines))
  if blocks or outside:
    result[name[:-4]] = {"blocks": blocks, "outside": outside}
  for bid, b in blocks.items():
    print("%-18s %-6s %-5s lines %5d-%5d  cases %3d  DRM=1 %3d" % (name[:-4], bid, b["kind"], b["first"], b["last"], len(b["outs"]),
                                                                  sum(1 for o in b["outs"] if o[1] == "1")))
  if outside:
    print("%-18s commented case lines outside every block: %s" % (name[:-4], outside))
json.dump(result, open(os.path.join(out_dir, "rev1_bugmap.json"), "w"), indent=1)
