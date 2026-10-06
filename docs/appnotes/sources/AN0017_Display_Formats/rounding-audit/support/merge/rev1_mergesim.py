# Three-way merge of step 2 (5774eeb30) into FIN-12C-RM-import (ae75880a9) over their base 348c34938, file by file, in scratch: git show of each version,
# then git merge-file on the copies. Reads git objects only; writes only under the scratch folder. Prints the conflict count per file.
import subprocess, os
repo = '/Users/jacomostert/c43'
out = '/Users/jacomostert/c43/_Project_Improvements/_scratch/rev1-merge'
base, ours, theirs = '348c34938', 'ae75880a9', '5774eeb30'
files = ['.gitignore', 'src/testSuite/testSuite.c', 'src/testSuite/tests/testSuiteList.txt', 'src/c47/display.c', 'src/testSuite/hal/print_ir.c',
         'src/testSuite/tests/graphs_cov.txt', 'res/SCRIPTS/cli_automation_examples.txt', 'docs/appnotes/sources/published.tsv']
def show(rev, f):
  r = subprocess.run(['git', '-C', repo, 'show', rev + ':' + f], capture_output=True)
  return r.stdout if r.returncode == 0 else b''
for f in files:
  tag = f.replace('/', '_')
  paths = []
  for name, rev in (('base', base), ('ours', ours), ('theirs', theirs)):
    p = os.path.join(out, tag + '.' + name)
    open(p, 'wb').write(show(rev, f))
    paths.append(p)
  merged = os.path.join(out, tag + '.merged')
  open(merged, 'wb').write(open(paths[1], 'rb').read())
  r = subprocess.run(['git', 'merge-file', '-L', 'FIN-12C-RM-import', '-L', 'base', '-L', 'step2', merged, paths[0], paths[2]], capture_output=True)
  print(f, 'conflicts:', r.returncode)
