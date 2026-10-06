#!/usr/bin/env python3
# Overlays the three-way merge results of _scratch/rev1-merge onto an archive of ae75880a9, and copies in every file under src that 5774eeb30 adds against the
# base 348c34938 and the tree lacks, read from git with git show. Prints each file written with its size. Usage: rev1_overlay.py <tree root>
import os, shutil, subprocess, sys

root = sys.argv[1]
repo = "/Users/jacomostert/c43"
merge = "/Users/jacomostert/c43/_Project_Improvements/_scratch/rev1-merge"
for path in (".gitignore", "src/testSuite/testSuite.c", "src/testSuite/tests/testSuiteList.txt", "src/c47/display.c", "src/testSuite/hal/print_ir.c",
             "src/testSuite/tests/graphs_cov.txt"):
  src = os.path.join(merge, path.replace("/", "_") + ".merged")
  shutil.copyfile(src, os.path.join(root, path))
  print("merged  %-45s %7d" % (path, os.path.getsize(os.path.join(root, path))))
ns = subprocess.run(["git", "-C", repo, "diff", "--name-status", "348c34938", "5774eeb30", "--", "src"], stdout=subprocess.PIPE, check=True).stdout.decode()
for line in ns.splitlines():
  st, path = line.split("\t", 1)
  if st != "A":
    continue
  dst = os.path.join(root, path)
  if os.path.exists(dst):
    print("exists  %s, left as it is" % path)
    continue
  data = subprocess.run(["git", "-C", repo, "show", "5774eeb30:" + path], stdout=subprocess.PIPE, check=True).stdout
  open(dst, "wb").write(data)
  print("added   %-45s %7d" % (path, len(data)))
