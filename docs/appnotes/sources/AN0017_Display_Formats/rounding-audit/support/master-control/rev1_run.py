#!/usr/bin/env python3
# Runs a testSuite binary on each named corpus file on its own: writes a one-line list file into <tests dir>, runs the binary from <tree root> (the workdir
# meson test uses), keeps the log in <logs dir>/<name>.log, and removes the list file. abortTest records a failed case and the run continues, so the log
# names every failed case by "in file <name>.txt line <n>". Prints per file: run, correct, failed, skipped (the skipped line exists only in the ported
# testSuite), and writes <logs dir>/rev1_results.json with the failed line numbers. Usage: rev1_run.py <tree root> <binary> <tests dir> <logs dir> name ...
import json, os, re, subprocess, sys

root, binary, tests, logs = sys.argv[1:5]
names = sys.argv[5:]
os.makedirs(logs, exist_ok=True)
lst = os.path.join(tests, "zz_rev1_list.txt")
res = {}
print("%-18s %7s %7s %7s %7s" % ("file", "run", "correct", "failed", "skipped"))
for n in names:
  open(lst, "w").write(n + "\n")
  p = subprocess.run([binary, lst], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
  os.remove(lst)
  log = p.stdout.decode("utf-8", "replace")
  open(os.path.join(logs, n + ".log"), "w").write(log)
  def num(pat):
    m = re.search(pat, log)
    return int(m.group(1)) if m else None
  r = {"run": num(r"NUMBER OF TESTS\s+(\d+)"), "correct": num(r"(\d+) TESTS? PASSED"), "failed": num(r"(\d+) TESTS? FAILED"),
       "skipped": num(r"(\d+) SKIPPED"), "exit": p.returncode,
       "failed_lines": sorted({int(x) for x in re.findall(r"in file %s line (\d+)" % re.escape(n + ".txt"), log)})}
  res[n] = r
  print("%-18s %7s %7s %7s %7s  exit %d  distinct failed lines %d" % (n, r["run"], r["correct"], r["failed"], r["skipped"], p.returncode, len(r["failed_lines"])))
json.dump(res, open(os.path.join(logs, "rev1_results.json"), "w"), indent=1)
