# Supporting files for ROUNDING_AUDIT_Rev1.md

The scripts behind the figures of `../ROUNDING_AUDIT_Rev1.md`, for a reviewer who wants to check how a figure was reached. They are the working scripts as they
were run: their paths point at the author's scratch trees, so they document the method and are not a harness that runs as it is. The corpus they
generated is in the repository, `src/testSuite/tests/drm_*_cov.txt`, and is what the suite runs.

| Folder            | File                                                                 | What it does                                                                                                          | Rev 1    |
|-------------------|----------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------|----------|
| `expected/`       | `drm_model.py`                                                       | the display rule under each mode, in Python `decimal` at 80 digits: the independent computation                       | 6.1      |
| `expected/`       | `gen_drm_round_cov.py`                                               | writes `drm_round_cov.txt`: the X line of a real and ROUND of it, every format, DRM 0 to 6                            | 6.3      |
| `expected/`       | `gen_drm_ext_cov.py`                                                 | writes the stack, complex, matrix, FRACT, UNIT, ALL, grouping, HP35, DMS and time and printer files                   | 6.3      |
| `expected/`       | `gen_drm_xfn_cov.py`                                                 | writes `drm_xfn_cov.txt`: XRSD, XRDP, the XFN view, SHOW and plain strings                                            | 3.5, 6.3 |
| `expected/`       | `gen_drm_tsv_cov.py`                                                 | writes `drm_tsv_cov.txt`: the TSV row and the clipboard text                                                          | 3.6, 6.3 |
| `expected/`       | `gen_drm_longint_cov.py`                                             | writes `drm_longint_cov.txt`: the long integer on the X line and added to a string, bugs B1 to B3                     | 6.3, 7   |
| `expected/`       | `gen_drm_medit_cov.py`                                               | writes `drm_medit_cov.txt`: the matrix editor cells, bug M1                                                           | 6.3, 7   |
| `master-control/` | `old-firmware-591d82889-testSuite-4.patch`                           | the port of the suite that runs the DRM 1 cases on a build without DRM; applied to master `3244db3bd`                 | 6.1, 6.3 |
| `master-control/` | `rev1_run.py`                                                        | runs one test-suite process per corpus file and records each case                                                     | 6.3      |
| `master-control/` | `rev1_rmode1.py`                                                     | writes the copies with RM 1 in the file headers, the control run                                                      | 6.3      |
| `master-control/` | `rev1_explain.py`                                                    | recomputes each of the 282 cases master gets wrong with the one change, RM half even against DRM half up              | 6.3      |
| `master-control/` | `rev1_uncomment_bugs.py`, `rev1_bug_tally.py`, `rev1_compare_got.py` | make the commented bug cases active, count failures per bug id, compare master with step 2                            | 7        |
| `probes/`         | `addprobes2.py`, `addprobes_all.py`                                  | add the output probes to `display.c` in a scratch copy                                                                | 6.4      |
| `probes/`         | `dprobe.py`, `dprobe_li.py`, `dprobe_dms.py`, `step2ab.py`           | drive the probed build and compare every display string with Python `decimal`                                         | 3.3, 6.4 |
| `sim/`            | `rev1_drv.py`, `rev1_cases.py`, `rev1_genp47.py`                     | the simulator driver and the step 1 cases on `ae75880a9` and `5774eeb30`                                              | 4.1, 4.3 |
| `sim/`            | `rev1_rmsweep.py`, `rev1_solvers.txt`, `rev1_normref.py`             | RM 0 to 6 against an 80-digit reference: division, SOLVE, the complex solver, TVM, the integrator, the inverse normal | 3.2, 3.4 |
| `sim/`            | `rev1_amortref.py`                                                   | the HP-12C AMORT reference on master and on FIN-12C before the RM work                                                | 8, 12.1  |
| `sim/`            | `rev1_finround.py`                                                   | the display inside a FIN menu, before and after the simulated merge                                                   | 11       |
| `merge/`          | `rev1_mergesim.py`, `rev1_overlay.py`                                | the three-way text merge of step 2 into FIN-12C-RM-import and the merged tree built from it                           | 11       |
| `inventory/`      | `sites.py`, `sites-master-3244db3bd.tsv`                             | lists every rounding site of a source tree; the list for master                                                       | 3.4      |

Not included, on purpose: the test patches that delivered the corpus (20 MB, their content is the corpus in the repository), build trees, logs and captures.

## For an AI assistant rerunning a figure

**The builds.** Every figure was taken on one of these commits, each exported with `git archive <sha>` into a scratch folder, `dep/` and `subprojects/` copied in without
its `.git`, and built there, never in a working tree:

| Name in the scripts | Commit                                                      | Branch                        | Built with                                               |
|---------------------|-------------------------------------------------------------|-------------------------------|----------------------------------------------------------|
| M, master           | `3244db3bd`                                                 | `origin/master`               | `make simc47 t47`; the suite with the port patch applied |
| S, step 2           | `5774eeb30`                                                 | `Display-Rounding`            | `make simc47 t47`; `make test`                           |
| F, step 1 in FIN    | `ae75880a9`                                                 | `FIN-12C-RM-import`           | `make simc47 t47`                                        |
| F0, FIN-12C         | `b51a749e6`                                                 | `FIN-12C`, before the RM work | `make simc47 t47`                                        |
| MG, merged          | `ae75880a9` with step 2 overlaid by `merge/rev1_overlay.py` | none                          | `make simc47 t47`; `make test`                           |
| probe, before       | `348c34938` with the probes of `probes/addprobes_all.py`    | the rounding code of master   | `make simc47 t47`                                        |
| probe, after        | `5774eeb30` with the same probes                            | step 2                        | `make simc47 t47`                                        |

Set `GIT_CEILING_DIRECTORIES` to the scratch folder on the `make` line, so the build does not find the enclosing repository. A bare `make t47` builds the R47
front end; `make simc47 t47` is the C47 one. Every simulator run is `t47 --reset` with its working folder set to the build's run folder, so no `backup.cfg`
is read. The simulator's command language is described in `res/SCRIPTS/cli_automation_examples.txt` in the repository; read it before driving `t47`.

**What to change in each script.** The scripts take the author's paths as constants; replace them with your own before a run.

| Script                                                    | Constant or argument                                                    | Points at                                                                                        |
|-----------------------------------------------------------|-------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------|
| `expected/gen_drm_*.py`                                   | first argument, the output folder                                       | where the corpus file is written; compare it with `src/testSuite/tests/`                         |
| `expected/gen_drm_round_cov.py`                           | default output path, line 21                                            | the author's `drm_round_cov.txt`; give an argument instead                                       |
| `expected/gen_drm_ext_cov.py`                             | default output path, line 8                                             | the author's scratch folder; give an argument instead                                            |
| `master-control/rev1_run.py`                              | arguments: tree, test-suite binary, test folder, log folder, file names | the build of master or step 2 and its corpus copy                                                |
| `master-control/rev1_rmode1.py`, `rev1_uncomment_bugs.py` | arguments: source folder, output folder                                 | the corpus folder and a copy to write                                                            |
| `master-control/rev1_explain.py`                          | arguments: log folder, test folder, file names                          | the master run's logs and corpus                                                                 |
| `master-control/old-firmware-591d82889-testSuite-4.patch` | the file names in its header                                            | apply to `src/testSuite/testSuite.c` of the master export with `patch -p0` after correcting them |
| `probes/addprobes2.py`                                    | `p`, line 3                                                             | `src/c47/display.c` of the export to be probed                                                   |
| `probes/dprobe.py`, `dprobe_li.py`                        | `PROBE_T47` environment variable                                        | the probed `t47`                                                                                 |
| `probes/dprobe_dms.py`                                    | `T47`, `CWD`, lines 7-8                                                 | the probed `t47` and its run folder                                                              |
| `probes/step2ab.py`                                       | `PRE`, `POST`, lines 8-9                                                | the probed `t47` before and after step 2                                                         |
| `sim/rev1_drv.py`                                         | `SIM`, line 6; run folders `runS`, `runF`                               | a folder with one run folder per build, each containing its `t47`                                   |
| `sim/rev1_rmsweep.py`, `rev1_normref.py`                  | `sys.path` line 7                                                       | the folder containing `rev1_drv.py`, here `sim/`                                                 |
| `sim/rev1_genp47.py`, `rev1_cases.py`                     | `SIM`, `CAP`                                                            | the same run folders, and a folder for captures                                                  |
| `sim/rev1_amortref.py`                                    | `SIM`; run folders `runF0`, `runM`, `runF`, `runS`                      | the four builds F0, M, F and S                                                                   |
| `sim/rev1_finround.py`                                    | `SIM`; run folders `runF`, `runMG`                                      | builds F and MG                                                                                  |
| `merge/rev1_mergesim.py`, `rev1_overlay.py`               | `repo`, `out`, `merge`                                                  | a clone of the repository (read with `git show` only) and a scratch folder                       |
| `inventory/sites.py`                                      | arguments: source tree, output file                                     | `src/` of an export                                                                              |

**Expected results.** Each figure a script produces is in `../ROUNDING_AUDIT_Rev1.md`, in the section of the table above. A rerun that differs is a finding to
report, not a figure to replace.
