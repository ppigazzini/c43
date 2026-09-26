# Removes every \revision row of a latexdiff output whose description was deleted. The redline drops
# deletions, so such a row would print as a revision number and a date with nothing beside them.
#
#   python3 drop-deleted-revisions.py redline.ltx
import re, sys

path = sys.argv[1]
s = open(path, encoding="utf-8").read()

def arg_end(s, i):
  # s[i] is '{'; returns the index after its matching '}', skipping comments and escaped braces
  depth = 0
  while i < len(s):
    c = s[i]
    if c == "\\":
      i += 2
      continue
    if c == "%":
      while i < len(s) and s[i] != "\n":
        i += 1
      continue
    if c == "{":
      depth += 1
    elif c == "}":
      depth -= 1
      if depth == 0:
        return i + 1
    i += 1
  return -1

def visible(t):
  # what the third argument prints once the deletions and the diff markup are gone
  t = re.sub(r"%[^\n]*", "", t)
  while True:
    m = re.search(r"\\DIFdel\{", t)
    if not m:
      break
    e = arg_end(t, m.end() - 1)
    t = t[:m.start()] + t[e:]
  t = re.sub(r"\\DIF(delbegin|delend|addbegin|addend)\b", "", t)
  # a wrapper such as \menu{} or \ctext{} is left behind when its text was deleted
  while True:
    t2 = re.sub(r"\\[A-Za-z]+\{\s*\}", "", t)
    if t2 == t:
      break
    t = t2
  return t.strip()

out = []
pos = 0
dropped = 0
while True:
  k = s.find("\\revision{", pos)
  if k < 0:
    out.append(s[pos:])
    break
  # latexdiff keeps a deleted row inside a %DIFDELCMD comment as well; that copy is not a row
  ls = s.rfind("\n", 0, k) + 1
  if re.search(r"(?<!\\)%", s[ls:k]):
    out.append(s[pos:k + 1])
    pos = k + 1
    continue
  i = k + len("\\revision")
  ends = []
  for _ in range(3):
    if i >= len(s) or s[i] != "{":
      break
    e = arg_end(s, i)
    ends.append((i, e))
    i = e
  if len(ends) == 3 and visible(s[ends[2][0] + 1:ends[2][1] - 1]) == "":
    out.append(s[pos:k])
    pos = i
    if pos < len(s) and s[pos] == "\n":
      pos += 1
    dropped += 1
  else:
    out.append(s[pos:i])
    pos = i

open(path, "w", encoding="utf-8").write("".join(out))
print("deleted revision rows dropped:", dropped)
