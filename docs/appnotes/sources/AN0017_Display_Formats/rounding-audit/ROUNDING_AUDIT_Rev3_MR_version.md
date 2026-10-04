# Merging Display-Rounding into MR 1830

This merge brings the Display-Rounding branch into MR 1830, `decimal-context-analysis`. The merge commit is `bb5ef2ea8` on
`decimal-context-analysis-trial-merge-with-display-rounding`, from `decimal-context-analysis` `90ebceed9` and Display-Rounding `046f700f9`.

## The Audit and the Bug Fixes

Display-Rounding comes with a full audit of rounding on master and on the branch. Both documents are in the merged tree:

- `docs/appnotes/sources/AN0017_Display_Formats/rounding-audit/ROUNDING_AUDIT_Rev2.md`: the audit, the bug list, and the repair of each bug. Its PDF is
  `ROUNDING_AUDIT_Rev2-GENERATED.pdf` beside it.
- `docs/appnotes/sources/AN0017_Display_Formats/rounding-audit/bugFix.pdf`: each bug reproduced key by key, with a capture of the screen after each step.

The bugs fixed are of two kinds:

- **Latent defects on master.** They were there before DRM, and the DRM work exposed them.
- **Faults that come with the rounding modes.** The display now rounds by any of seven modes, and some routes gave a wrong digit only under a mode other
  than the default.

## What Display-Rounding Adds

- **DRM, the display rounding mode.** A user setting beside RM, with the same seven modes.
  - RM rounds the result of a calculation.
  - DRM rounds what the screen, the printer and ROUND of a displayed value show.
  - DRM resets to ½↑, the rule master uses at every display site.
- **One rounding of the exact value.** A result rounded at one digit and again at a shorter one can end on a wrong digit: 0.2449 is 0.245 at three
  places and 0.25 at two, where one rounding gives 0.24. Display-Rounding repairs the routes that did this in functions, engines and the display.
- **TRL0.** The flag SIG0 is renamed TRL0. It also applies to ALL: with TRL0 set, ALL shows trailing zeros where the register has more digits than the
  line shows. The same change is a separate MR to master, !1945, head `b1f5d2191`.
- **Tests.** 71551 new cases in 19 new corpora and one extended corpus. The section Tests lists them.
- **AN0017**, the Display Formats note. It is in progress, and it records the cases this work adds.

## Commits Made Before the Merge

On MR 1830. Most of the cases they correct are in Display-Rounding's `accuracy_fix_cov.txt`, where MR 1830 alone fails them. With all five,
`make repeattest` on MR 1830 gives 19279 of 19279.

| Commit      | Change                                                                  |
|-------------|-------------------------------------------------------------------------|
| `14bd5d001` | odd functions of a tiny x round once (x below 1E-18)                    |
| `9d8de9451` | sine of exactly 30° in degrees is 1/2                                   |
| `47142ce8a` | arcsin and arccos return exact angles for ±1/2, ±1 and arccos 0         |
| `6e7275730` | √x and y^(1/2), y^(1/4) round once; (−0) to a non-integer power is real |
| `5eb23656d` | LOG and LB of an exact power of the base return the integer             |

On Display-Rounding:

- `8685597d8` renames SIG0 to TRL0 in 19 corpora, the generators, the probes and the comments. Without it 47304 of 85435 cases fail.
- `046f700f9` updates AN0017 and AN0020.

These commits make the merge correct. They do not remove the conflicts: both branches rewrote the same functions since their common base.

## The Conflicts

18 files, 41 conflict blocks. Where both sides changed a function, MR 1830's code is the base, and only what a test shows it lacks is added.

| Function or file                       | Resolution                                                                                               |
|----------------------------------------|----------------------------------------------------------------------------------------------------------|
| √, yˣ with exponent ½ or ¼             | MR 1830's exact root through `rootRegisterToReal34`; `realIntegerPowerExact` and `realExactRoot` dropped |
| LOG, LB                                | MR 1830's code with the exact-power test                                                                 |
| SIN and COS core, arcsin, arccos       | MR 1830's functions with the 30° test and `exactArcSinCosAngle`                                          |
| arsinh                                 | MR 1830's function with the tiny-x series of `14bd5d001`                                                 |
| 10ˣ, x-th root, ∛, Γ, artanh, x², tanh | MR 1830 unchanged                                                                                        |
| ROUND of a time, a b/c and a polar     | MR 1830's code, rounding by DRM                                                                          |
| RM and DRM keys, state file            | Display-Rounding's `fnSetRoundingMode`; DRM saved; both modes range-checked on restore                   |
| X×Y+Z view                             | `registerFMA` rounds by DRM at MR 1830's call sites                                                      |
| `testSuite.c` and 4 corpora            | both sides' tests kept; the new cases are listed under Tests                                             |

Five files merge without a conflict, and each is then given the resolution above:

- `10pow.c`, `power.h`, `xthRoot.c`: Display-Rounding's `realIntegerPowerExact` and `realExactRoot` removed. The merge does not use them.
- `polar_display_cov.txt`: `FL_SIG0` becomes `FL_TRL0`.
- `roundB.txt`: the time cases set DRM, not RM.

## Tests

On the merge commit, after `make clean`:

- `make simc47 t47` with no warning.
- `make repeattest`: 90830 of 90830. MR 1830 has 19279; the merge adds 71551.

Table 1. The cases the merge adds, by what they check. Every display corpus runs its cases under all seven DRM modes. "Other" is the reset case at the
top of a file.

| Corpus                 | What it checks                                       | Cases | Split                                                             |
|------------------------|------------------------------------------------------|-------|-------------------------------------------------------------------|
| `drm_round_cov.txt`    | ROUND keeps the digits the X line shows              | 18986 | SIG 9072, FIX 4872, SCI 2520, ENG 2520, other 2                   |
| `drm_stack_cov.txt`    | the Y, Z and T lines                                 | 4705  | FIX 1680, SIG 1680, SCI 672, ENG 672, other 1                     |
| `drm_group_cov.txt`    | other digit grouping, comma as radix mark            | 3931  | SIG 2940, FIX 490, SCI 428, ENG 70, other 3                       |
| `drm_all_cov.txt`      | ALL 3 where the line width cuts the digits           | 702   | 100 per DRM mode                                                  |
| `drm_cplx_cov.txt`     | a complex number, rectangular                        | 2263  | FIX 917, SIG 840, ENG 336, SCI 168, other 2                       |
| `drm_cplxw_cov.txt`    | a complex line too wide for the screen               | 3444  | FIX 1400, ENG 1400, SIG 630, other 14                             |
| `drm_longint_cov.txt`  | a long integer too wide for its line                 | 9822  | line text 6440, after an addition 3374, grouping 8; 1402 per mode |
| `drm_matrix_cov.txt`   | the elements of a matrix                             | 254   |                                                                   |
| `drm_medit_cov.txt`    | the cells of the matrix editor                       | 7595  | SIG 2898, FIX 2008, SCI 1344, ENG 1344, other 1                   |
| `drm_xfn_cov.txt`      | XRSD, XRDP and the X×Y+Z view                        | 9045  | XFN functions run 7088, view line 1957                            |
| `drm_print_cov.txt`    | the printer route                                    | 1513  | FIX 588, SCI 420, ENG 252, SIG 252, other 1                       |
| `drm_tsv_cov.txt`      | the TSV row and the clipboard text                   | 3606  | SIG 1008, FIX 581, ALL 505, SCI 504, ENG 504, UNIT 504            |
| `drm_unit_cov.txt`     | the UNIT format, decimal prefixes                    | 2018  | 288 per DRM mode                                                  |
| `drm_unit2_cov.txt`    | the UNIT format, binary prefixes                     | 1318  | 188 per DRM mode                                                  |
| `drm_dms_time_cov.txt` | DMS angles and times                                 | 997   | ROUND 647, line text 337, TIME format 12, other 1                 |
| `drm_fract_cov.txt`    | ROUND under FRACT; DRM does not reach it             | 566   | 80 per DRM mode                                                   |
| `drm_hp35_cov.txt`     | the HP-35 profile, 10 digits shown                   | 667   | FIX 228, SCI 226, SIG 140, ENG 70, other 3                        |
| `accuracy_fix_cov.txt` | functions rounded once in every RM                   | 68    |                                                                   |
| `rm_iter_cov.txt`      | RM, and the engines that take no mode from it        | 46    |                                                                   |
| `pgm_solve_cov.txt`    | extended: Σ and Π counters step at ½E under every RM | 5     |                                                                   |

## Size

Package 4 `C47.pgm`, `make PKG=4 dmcp_pkg4`, each commit built from a clean export:

| Commit                       | Bytes  | Merge adds |
|------------------------------|--------|------------|
| MR 1830 `90ebceed9`          | 715540 | 2024       |
| Display-Rounding `046f700f9` | 692468 | 25096      |
| merge `bb5ef2ea8`            | 717564 |            |

Each build gives the same four toolchain warnings: `_gettimeofday` is not implemented, and a LOAD segment with RWX permissions, once each for
`C47_pre.elf` and `C47.elf`.

## Open

- `res/testPgms/testPgms.bin` is as git merged it. It is regenerated at publish time.
- RefDB47 `docs/refdb47/data/items.utf8.tsv` and `menus.utf8.tsv` still name SIG0. They are generated with `make refdb47-data`, `docs/refdb47/usage.md`.

## Detail: Every Conflict

The two count columns give the lines in which the resolved file differs from each side. Where a count is 0, the file is that side's file.

| File                            | Blocks | Lines differing from MR 1830 | Lines differing from Display-Rounding | Taken               |
|---------------------------------|--------|------------------------------|---------------------------------------|---------------------|
| `mathematics/wp34s.c`           | 7      | 0                            | 1541                                  | MR 1830             |
| `mathematics/round.c`           | 5      | 15                           | 122                                   | MR 1830, 7 changes  |
| `testSuite/testSuite.c`         | 5      | 495                          | 1058                                  | both, all kept      |
| `screen.c`                      | 4      | 43                           | 12                                    | Display-Rounding, 3 |
| `config.c`                      | 2      | 67                           | 0                                     | Display-Rounding    |
| `mathematics/cubeRoot.c`        | 2      | 0                            | 73                                    | MR 1830             |
| `mathematics/power.c`           | 2      | 0                            | 252                                   | MR 1830             |
| `tests/display_cov.txt`         | 2      | 2                            | 0                                     | Display-Rounding    |
| `tests/serialize_state_cov.txt` | 2      | 2                            | 53                                    | MR 1830, 2 lines    |
| `tests/xfn.txt`                 | 2      | 29                           | 0                                     | Display-Rounding    |
| `mathematics/arcsin.c`          | 1      | 0                            | 138                                   | MR 1830             |
| `mathematics/arcsin.h`          | 1      | 0                            | 1                                     | MR 1830             |
| `mathematics/arctanh.c`         | 1      | 0                            | 79                                    | MR 1830             |
| `mathematics/log10.c`           | 1      | 0                            | 82                                    | MR 1830             |
| `mathematics/squareRoot.c`      | 1      | 0                            | 123                                   | MR 1830             |
| `saveRestoreCalcState.c`        | 1      | 13                           | 39                                    | MR 1830, 3 changes  |
| `screen.h`                      | 1      | 0                            | 1                                     | MR 1830             |
| `tests/config_cov.txt`          | 1      | 2                            | 19                                    | MR 1830, 2 lines    |

**The functions.** `wp34s.c`, `power.c`, `squareRoot.c`, `cubeRoot.c`, `log10.c`, `arcsin.c`, `arcsin.h` and `arctanh.c` are each MR 1830's file as it
is on `90ebceed9`. What Display-Rounding corrected in these functions is in MR 1830 through the five commits above:

- √ of a real rounds once, through `rootRegisterToReal34`.
- √ of a long integer is MR 1830's `rootLonI`; the 75-digit block of Display-Rounding is not taken.
- yˣ with an exponent ½ or ¼ is the root rounded once; 4^0.5 and 16^0.25 give 2 under →0← and ⌊x⌋, where MR 1830 alone gives 1.999…9.
- (−0) to a non-integer power is a real 0.
- LOG and LB of an exact power of the base return the integer, tested on MR 1830's `realPower10` and `realPower2`.
- SIN and COS: the 30° test inside MR 1830's function; sin 30° and cos 60° are 1/2.
- arcsin and arccos in degrees: `exactArcSinCosAngle`, called once in each of MR 1830's functions.
- arsinh, tan, arcsin, sin, sinh, tanh, arctan and artanh of an x below 1E-18: the tiny-x series of `14bd5d001`.
- 10ˣ, the x-th root, ∛, Γ, artanh, x² and tanh are MR 1830's code unchanged.

**ROUND, `round.c`.** MR 1830's 39-digit code with seven changes, which Display-Rounding's time, fraction and polar cases need:

- A time rounds its last unit by DRM, as ROUND rounds a number.
- The minutes of a time are multiplied by an integer 60, so the seconds keep exponent 0.
- A b/c is used only where the line shows a space; below 1 the line shows d/c.
- The numerator of a negative fraction is read after its minus sign.
- A b/c is formed as (a c + b)/c from exact integers and divided once.
- That division is at 34 digits.
- A complex in polar form converts its angle from the register's own unit.

**The RM and DRM keys, `config.c`.** Display-Rounding's file: `fnSetRoundingMode` and `fnRoundingMode` for the RM and DRM keys.

**The state file, `saveRestoreCalcState.c`.** MR 1830's file with three changes:

- DRM is saved.
- RM above ⌊x⌋ restores as ½E.
- DRM above ⌊x⌋ restores as its default.

**The X×Y+Z view, `screen.c` and `screen.h`.**

- `screen.c` is Display-Rounding's file without `xfnViewValue`.
- Its two callers call `registerFMA` directly, as MR 1830 does.
- `screen.h` is MR 1830's file, without the `xfnViewValue` declaration.

**The test program, `testSuite.c`.** Every coverage function of both sides is kept.

- MR 1830 has 15 that Display-Rounding lacks, among them the comparison, check-value, real-type, backup, data file, register parameter and integrator
  functions.
- Display-Rounding adds `covRmIteration` and the table entries of its corpora.

**The corpora.**

- `display_cov.txt`: Display-Rounding's file, the display cases under DRM.
- `xfn.txt`: Display-Rounding's file, the X×Y+Z view by DRM.
- `config_cov.txt` and `serialize_state_cov.txt`: MR 1830's files with Display-Rounding's two `Acc:` lines, which set the digits a case compares.
