#!/usr/bin/env python3
# Lists every rounding site in a src tree: explicit DEC_ROUND_ literals, roundingMode uses, context .round writes, float rounding calls.
# Output: TSV of tree-relative file, line, enclosing function, construct, mode, source line.
import os
import re
import sys

root = sys.argv[1]
out = sys.argv[2]

pats = [
  ("decRound", re.compile(r"DEC_ROUND_[A-Z_0-9]+")),
  ("roundingMode", re.compile(r"\broundingMode\b")),
  ("ctxRound", re.compile(r"\.round\s*=[^=]|decContextSetRounding|decContextGetRounding")),
  ("floatRound", re.compile(r"\b(l?lround|roundf?|floorf?|ceilf?|truncf?|rint|nearbyint)\s*\(")),
]
funcRe = re.compile(r"^[A-Za-z_][\w \*]*\b(\w+)\s*\([^;]*$")

rows = []
for d, _, files in os.walk(root):
  if "/generated" in d or "/decNumberICU" in d or "/gmp" in d:
    continue
  for f in files:
    if not (f.endswith(".c") or f.endswith(".h")):
      continue
    p = os.path.join(d, f)
    rel = os.path.relpath(p, root)
    func = ""
    with open(p, encoding="utf-8", errors="replace") as fh:
      for n, line in enumerate(fh, 1):
        m = funcRe.match(line)
        if m and not line.startswith(("if", "else", "for", "while", "switch", "return")):
          func = m.group(1)
        s = line.strip()
        if s.startswith(("//", "*", "/*")):
          continue
        for kind, rx in pats:
          for hit in rx.finditer(line):
            mode = hit.group(0) if kind == "decRound" else ""
            if kind == "floatRound":
              mode = hit.group(1)
            rows.append((rel, n, func, kind, mode, s[:200]))

with open(out, "w", encoding="utf-8") as fo:
  fo.write("file\tline\tfunction\tconstruct\tmode\tsource\n")
  for r in rows:
    fo.write("\t".join(str(x) for x in r) + "\n")
print(len(rows))
