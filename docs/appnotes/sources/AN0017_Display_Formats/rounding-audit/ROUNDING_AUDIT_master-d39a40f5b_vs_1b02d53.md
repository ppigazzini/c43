# Rounding in the C47 tree: inventory, groups and merge check

## Executive summary

- **What changed.** DRM, the display rounding mode, is a setting of its own beside RM. Step 1, the user interface, is commit `7ea28cdeb`. Step 2 makes every
  real, complex and long integer display, the stack lines, the printer and ROUND of a displayed value round by DRM. It is in the work tree, uncommitted: `display.c`, two
  helpers, 32 bytes less DM42 flash.
- **The factory setting changes nothing.** DRM resets to 1, half up, the rule every display site used before. Measured three ways: 29518 display strings byte
  for byte against the build before step 2, 14939 corpus cases on the old firmware `591d82889`, and the full test suite. The one difference is intended: SIG
  with SIG0 set rounded a tie by RM (half even at reset) and now rounds it by DRM, like every other format.
- **Every mode is right.** DRM 0 to 6 give one rounding of the exact value in the chosen direction: 263074 display strings against an independent computation
  (Python `decimal`), 0 disagree, and 79999 of 79999 suite cases correct.
- **Every test can fail.** Each DRM corpus file was run against a deliberately broken build and failed, and the break was undone and compared byte for byte.
- **Bugs are recorded, not fixed.** This commit reproduces the firmware as it was. Section 13 lists 23 defects, most of them older than DRM. Where a correct result
  is defined it is in the corpus as a commented case; the next commit fixes the code, uncomments the cases and reruns the suite.
- **AN0017**, the display formats note, is published with DRM, RSD, RDP, XRSD and XRDP, every reading taken on the old and the new firmware.

## Testing summary

### How the tests were built

1. **Expected values come from the rule, never from a build.** Each corpus file is written by a generator in `probe/` that computes the displayed digits with
   Python `decimal` at 80 digits, from the format, the digit count and the rounding mode. The digit count is checked too: `RXT` compares the stored text, so
   FIX 3 of 234.5674 must be exactly `234.567`.
2. **Old firmware first.** The corpus files were run on `591d82889`, master before the rounding-mode work. That firmware has no DRM, so only the DRM 1 cases can
   run there, which is the factory setting. Result below.
3. **New firmware.** The whole suite on the work tree.
4. **Fault injection.** Each file was run against a build with one rounding rule broken on purpose. A file that did not fail was not a test.
5. **Probe A/B.** Independent of the suite: a probe in `display.c` wrote every display string, compared against Python `decimal`, section 11 and 12.

### Coverage: what is varied

| Dimension          | Values                                                                                                                                          |
|--------------------|-------------------------------------------------------------------------------------------------------------------------------------------------|
| DRM                | 0 to 6, all seven modes                                                                                                                         |
| RM                 | 0 in the display files, as the old tests set it; varied in the XFN and time files                                                               |
| Formats            | FIX 0 2 6 10; SCI 2 6 10; ENG 2 6 10; SIG 2 6 10 with SIG0 set and with SIG0 clear; ALL 3; UNIT 0 2 3 5; FRACT; HP35 profile; TDISP 0 to 5; DMS |
| ENGOVR             | set and clear, on FIX and on SIG with SIG0 set and clear                                                                                        |
| Magnitude          | exponents -30 to 30; the decades where the line width cuts the digits                                                                           |
| Where the cut is   | after digit 3, 7, 11, where FIX puts it (up to 16), and at the end of the line                                                                  |
| The dropped digits | digits of π, an exact tie, the tie plus and minus one unit in the 34th digit, a tie on the other parity, all nines                              |
| Sign               | every value positive and negative                                                                                                               |
| Grouping and radix | GAP 0 2 3 4, IPGRP1 1 and 5, comma as radix mark, left separator NONE for long integers                                                         |
| Long integers      | 20 to 400 digits                                                                                                                                |

### Results per channel

Cases are `Out:` lines, the setup and restore lines of each file included; the 17 files have 66162. *Old fw* is `591d82889` at DRM 1, RM 0: *OK/run*. *Fault* is the number of cases that failed on the broken build.

| Channel: what the user sees                              | Corpus file        | Cases   | Bug cases, commented | Old fw, DRM 1 | New fw      | Fault injected, failures                                          |
|----------------------------------------------------------|--------------------|---------|----------------------|---------------|-------------|-------------------------------------------------------------------|
| X line, real, ROUND of it                                | `drm_round_cov`    | 18986   | 0                    | 2606 / 2714   | all correct | half-even parity inverted: 1032                                   |
| X line, ALL cut by the line width                        | `drm_all_cov`      | 702     | 0                    | 102 / 102     | all correct | parity: 40                                                        |
| X line, other grouping and comma radix                   | `drm_group_cov`    | 3931    | 0                    | 517 / 571     | all correct | parity: 116                                                       |
| X line, HP35 profile                                     | `drm_hp35_cov`     | 667     | 32, H1               | 101 / 103     | all correct | parity: 64; HP35 step half up: 16, and the 32 H1 cases then agree |
| X line, UNIT, decimal prefixes                           | `drm_unit_cov`     | 734     | 66, F5 F6            | 104 / 104     | all correct | parity: 48                                                        |
| X line, UNIT, binary prefixes                            | `drm_unit2_cov`    | 1178    | 28, F5               | 170 / 170     | all correct | parity: 78                                                        |
| X line, FRACT: DRM must not reach it                     | `drm_fract_cov`    | 342     | 26, F3 F4            | 54 / 54       | all correct | fraction pick inverted: 63                                        |
| Y, Z and T stack lines, X as control                     | `drm_stack_cov`    | 4705    | 0                    | 649 / 673     | all correct | parity: 264                                                       |
| Complex X, rectangular, both parts                       | `drm_cplx_cov`     | 1850    | 35, F1 F2            | 250 / 266     | all correct | parity: 180                                                       |
| Complex X too wide for the line                          | `drm_cplxw_cov`    | 3444    | 0                    | 456 / 492     | all correct | parity: 320                                                       |
| Matrix elements, real and complex                        | `drm_matrix_cov`   | 226     | 28, F1               | 28 / 34       | all correct | parity: 26                                                        |
| DMS angle and time: own rounding, not DRM                | `drm_dms_time_cov` | 830     | 17, F7 T1 D1         | 84 / 84       | all correct | DMS half even, time half up: 273; DMS half down: 217              |
| Printer: X and all registers printed                     | `drm_print_cov`    | 1513    | 0                    | 211 / 217     | all correct | parity: 90                                                        |
| XFN: XRSD and XRDP, by RM                                | `drm_xfn_cov`      | 8361    | 356, X1 X2           | 6657 / 6657   | all correct | rsd.c half up: 1344; rdp.c half up: 832                           |
| XFN: view line, SHOW string, plain string, ⎙XFN, clip    | `drm_xfn_cov`      | (above) | (above)              | (above)       | all correct | fixed steps half even and the view by RM: 378                     |
| Graph corner label                                       | `graphs_cov`       | 1       | 0                    | not run       | all correct | not injected: the case sets DRM 0 and keeps its original hash     |
| TSV row and clipboard text: DRM and RM must not reach it | `drm_tsv_cov`      | 3606    | 0                    | 516 / 516     | all correct | `real34Reduce` replaced by a copy: 1785                           |
| Long integer: X line, and the text appended to a string  | `drm_longint_cov`  | 7661    | 1318, B1 B2 B3       | 1097 / 1097   | all correct | 48-digit step at 40: 80; sign inverted: 448                       |
| Matrix editor cells                                      | `drm_medit_cov`    | 7426    | 169, M1              | 1055 / 1085   | all correct | DRM forced to 1 around the cell: 2767                             |

**Old firmware, all 282 failures explained.** 14939 cases run at DRM 1, 14657 correct. Every failure is SIG with SIG0 set at a tie. The files set RM 0, so
the old firmware rounded that tie half even by RM, and the new one rounds it half up by DRM. Each failed case was recomputed with that one change
(`probe/old_failures.py`, 210, and `probe/old_failures2.py`, 72) and the old firmware's value agrees in all 282, digit for digit. Control: with RM set to 1 in
the file headers, the old firmware gives every case of all 17 files correct. The commented bug cases fail on the old firmware as well where DRM 1 reaches them
(F1 and F2 5, F3 and F4 17, F5 and F6 66, F7 1, B1 148, B3 112, D1 1), so those faults are older than DRM; B2 does not show under half up and M1 needs DRM 5
or 6. The `drm_hp35_cov` count rose from 95 to 103 run cases between the first and the last old-firmware run: the second test patch added 8 active DRM 1 cases, the H1
first-step ties 1.2345678925 and 1.2345678935 under SCI 9 and 12345.678925 and 12345.678935 under FIX 5, each of both signs; the first run used the file
before they went in. Counted from the patch files by `probe/hp35_count.py`.

**New firmware.** `make repeattest` on the work tree, 2026-09-23: 79999 cases, 79999 correct, 0 failed; the build log has only the known `ld` alignment warning.

**Probe A/B, beside the suite.**

| What                                                        | Compared | Result                                                       |
|-------------------------------------------------------------|----------|--------------------------------------------------------------|
| DRM 1 against the build before step 2, every display string | 29518    | 63 differ, every one SIG with SIG0 set at a tie, as intended |
| DRM 0 to 6 against Python `decimal`, FIX SCI ENG SIG ALL    | 263074   | 0 disagree                                                   |
| DRM 0 to 6, long integers of 20 to 400 digits               | 11900    | 249 disagree, all from bug B2, measured with a shift probe   |
| Old display rule against Python `decimal`, before step 2    | 39686    | 0 disagree, except DMS 80 (bug D1) and time 9 (bug D2)       |

**Not tested.** Polar complex beyond the F2 cases. SHOW of a real, which shows all 34 digits and rounds nothing. In the matrix editor: cells over 15 digits, the
editor's cap; integer matrices, shown in FIX 0; a 2 by 3 matrix at n = 10, too wide, where M.ALL falls back to SCI 3.

## Introduction

Source: master `d39a40f5b` (same as `origin/master`), exported with `git archive` to `_Project_Improvements/_scratch/rounding-audit/master/`. Merge target: `1b02d53`,
MR 1830 by Dr Paul Dale, merge base `b6271b355`. The working tree was not read.

Sections 1 to 8 are statements about the source text: which call uses which mode. Nothing in them was run in the simulator. Where a line there states what a
user would see, it is marked **reasoned, not measured**. Sections 9 to 13 are measured, in the simulator and in the test suite.

## 1. How rounding is expressed in the code

- A decimal context field, `realContext_t.round`, sets how every decNumber operation rounds its result to the context's digits.
- `realToIntegralValue`, `real34ToIntegralValue`, `convertReal*ToLongInteger*` and `realToInt` take an explicit mode and round to an integer.
- `roundingMode` is the user setting RMODE, an `RM_*` code 0 to 6 (`defines.h:1714-1720`). `roundingModeTable[]` (`config.c:778`) maps it to `enum rounding`,
  because the two orders differ.
- The display code rounds its BCD digit string by hand with `>= 5`, outside decNumber.
- The graph and statistics plot code rounds `float` and `double` pixel values with `+ 0.5`.

The site list is `sites-master.tsv` in this folder, 232 hits by `sites.py`; `sites-mr1830.tsv` is the same list at `1b02d53`, 267 hits.

## 2. The use cases, grouped

Each group is one reason for rounding. Groups A to C and G to I are the ones a constant, and later a variable, can control. Groups D, E and F are fixed by the
mathematics of the function and must not follow any setting. Group J is screen geometry.

Table 1. Rounding groups on master, with the mode each site uses on master.

| Group | Use case                                                   | Mode on master                                        | Sites on master                                                                                                                                                                                                                                                                                                                                             |
|-------|------------------------------------------------------------|-------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| A     | Result of every arithmetic operation, the context          | HALF_EVEN, from `decContextDefault`                   | `config.c:1842-1864` (four contexts), `config.c:1923` (reset); `config.c:964` `fnRoundingMode` sets `ctxtReal34.round` from RMODE and has no caller                                                                                                                                                                                                         |
| B     | User rounding that follows RMODE                           | `roundingModeTable[roundingMode]`, reset to HALF_EVEN | RDP `rdp.c:73`; RSD `rsd.c:67`; SDIGS through `roundToSignificantDigits`: `registerValueConversions.c:363,369`, `addition.c` 8 sites, `subtraction.c` 8 sites, `atan2.c:104,146`, `xfn.c:1025,1029`, `display.c:563`; ROUND of time and date `round.c:75,95`; date plus real `addition.c:390,415`, `subtraction.c:366`; prime inputs `prime.c:726,727,1174` |
| C     | Display digit cut: FIX, SCI, ENG, ALL, and ROUND of a real | half away from zero, hand-coded `>= 5`                | `display.c:301,820,1011,1210,2641`; ⎙XFN contexts `xfn.c:233,527,547,733`; matrix noise trim `matrix.c:6348`; ROUND of real and complex `round.c` `roundReal`, `roundCplx` take `displayValueX`                                                                                                                                                             |
| D     | Integer part and unit decomposition                        | DOWN, by definition                                   | register and counter parameters, IP, FP, IDIV, IDIVR, string rotate counts, matrix dimensions, ISG/DSE, CASE, h/m/s and d/m/s splits: 94 `DEC_ROUND_DOWN` and 1 `DEC_ROUND_UP` (`rsd.c:140`)                                                                                                                                                                |
| E     | Floor and ceiling by definition                            | FLOOR or CEILING                                      | FLOOR, CEIL, Julian day and leap year, discrete distribution quantiles, histogram bin count `stats.c:929`, LINPOL, Gamma and Bessel reflections: 31 `DEC_ROUND_FLOOR` and 11 `DEC_ROUND_CEILING`                                                                                                                                                            |
| F     | Nearest integer of a value known to be an integer          | HALF_UP or HALF_EVEN, tie not reached                 | Cyx, Pyx `cpyx.c:37,80,121,157`; `cubeRoot.c:22`; `gamma.c:155`; `log10.c:133`; `wp34s.c:893`; `addons.c:3010`; `decomp.c:69-74`                                                                                                                                                                                                                            |
| G     | Last shown unit of a time, date or DMS value               | HALF_UP 4 sites, HALF_EVEN 2 sites                    | `display.c:1827,2891`; `dateTime.c:464`; `addons.c:2587`; timer input `timer.c:445,452` (HALF_EVEN)                                                                                                                                                                                                                                                         |
| H     | Monetary amounts, TVM amortisation                         | HALF_UP                                               | `tvm.c:1496,1510,1574`                                                                                                                                                                                                                                                                                                                                      |
| I     | ROUNDI                                                     | HALF_UP                                               | `roundi.c:85`                                                                                                                                                                                                                                                                                                                                               |
| J     | Pixel and label geometry, `float` and `double`             | `+ 0.5`                                               | `plotstat.c:133,391,407,791,1422`; `graphs.c:1389,1402`; `softmenus.c:2536`; `sci_fmt` `registerValueConversions.c:712`                                                                                                                                                                                                                                     |

### Inconsistencies found inside the groups

- Group C: `display.c:563`, the SIG route, rounds through `roundToSignificantDigits` and so follows RMODE. The other five display sites use a fixed `>= 5`.
- Group C and B: ROUND of a real takes the displayed digits and rounds half away from zero. ROUND of a time or a date follows RMODE. **Reasoned, not measured.**
- Group B: two numerical routines reach RMODE through `roundToSignificantDigits`: the normal quantile start value `normal.c:366`, and the HP-12C periodic rate
  rounding to 10 digits `tvm.c:1483`. Neither is a user rounding step. **Reasoned, not measured:** a user who sets RMODE to floor changes both.
- Group G: the timer rounds hours to milliseconds half to even, every other time route half up. One constant for the group changes the timer at an exact tie.
- Group I: ROUNDI ignores RMODE and ROUND of a date follows it.

## 3. The constants proposed for defines.h

The constants take `RM_*` codes, the same codes RMODE uses, and each site uses `roundingModeTable[RM_...]`. Replacing a constant by a `uint8_t` later is then a
change to `defines.h` and to the save, restore and RCLCFG routes, and none to the call sites.

Table 2. Proposed constants, next to `RM_FLOOR` at `defines.h:1720`.

| Constant          | Value          | Group | Edits on master                                                                                 |
|-------------------|----------------|-------|-------------------------------------------------------------------------------------------------|
| `RM_ARITHMETIC`   | `RM_HALF_EVEN` | A     | 5: `config.c:1923` and one `.round` line under each of the four context initialisations         |
| `RM_USER_DEFAULT` | `RM_HALF_EVEN` | B     | 1: `config.c:1636`, the reset value of `roundingMode`                                           |
| `RM_DISPLAY`      | `RM_HALF_UP`   | C     | 10: the five `>= 5` tests become a helper that takes the mode; `xfn.c` 4 sites; `matrix.c:6348` |
| `RM_SEXAGESIMAL`  | `RM_HALF_UP`   | G     | 6: `display.c:1827,2891`, `dateTime.c:464`, `addons.c:2587`, `timer.c:445,452`                  |
| `RM_FINANCIAL`    | `RM_HALF_UP`   | H     | 3: `tvm.c:1496,1510,1574`                                                                       |
| `RM_ROUNDI`       | `RM_HALF_UP`   | I     | 1: `roundi.c:85`                                                                                |

Group C is the only one that is more than a literal swap. The display code does not call decNumber to round, so a mode other than half up needs a helper that
returns round up or round down from the removed digits, the sign and the mode.

The FIN-12C branch already keeps a separate financial mode, `finRound` (`FIN-12C:src/c47/defines.h:2189`, `config.c:729`), read by git grep. `RM_FINANCIAL` would
meet that work.

## 4. Merge check against 1b02d53

Method: the 27 edits of Table 2 were applied to copies of the ten master files, then `git merge-file --diff3` ran each against the merge base `b6271b355` and
`1b02d53`. The control ran the same merge on the unedited master files. Script `mergesim.py`, results in `_scratch/rounding-audit/sim/`.

Table 3. Simulated merge conflicts, per file.

| File                     | Edits | Conflicts, unedited master | Conflicts, with edits |
|--------------------------|-------|----------------------------|-----------------------|
| `defines.h`              | 1     | 0                          | 0                     |
| `config.c`               | 6     | 0                          | 1                     |
| `display.c`              | 7     | 0                          | 0                     |
| `mathematics/xfn.c`      | 4     | 0                          | 0                     |
| `mathematics/matrix.c`   | 1     | 0                          | 0                     |
| `dateTime.c`             | 1     | 0                          | 1                     |
| `c47Extensions/addons.c` | 1     | 0                          | 0                     |
| `timer.c`                | 2     | 0                          | 0                     |
| `solver/tvm.c`           | 3     | 0                          | 0                     |
| `mathematics/roundi.c`   | 1     | 0                          | 1                     |

The three conflicts are three lines MR 1830 rewrote:

- `config.c:1636`: MR 1830 replaces `roundingMode = RM_HALF_EVEN;` with `setRoundingMode(RM_HALF_EVEN);`.
- `dateTime.c:464`: MR 1830 rewrites `fnJulianToDateTime`; the HALF_UP moves to its line 472.
- `roundi.c:85`: MR 1830 rewrites `roundiReal` to its line 93 and adds a matrix route with HALF_UP at line 68.

### The design clash

MR 1830 commit `e7053b70b` adds `setRoundingMode()` (`1b02d53:config.c:731-733`). It writes RMODE into `ctxtReal34.round` as well as into `roundingMode`, and the reset,
the JM profile and the state file restore all call it. Groups A and B become one setting: RMODE then sets the rounding of every result stored at 34 digits.
**Reasoned, not measured.**

MR 1830 also makes numerical code use RMODE:

- `wp34s.c:220` `WP34S_AdjustPositiveUnderflow`
- `hyper.c:434`
- `registerValueConversions.c:589` `rootLongIntegerToReal34Internal`
- `registerValueConversions.c:736` `addSubtractLongIntegerReal34`, through `ctxtReal34.round`

The `RM_ARITHMETIC` edits merge without a textual conflict, and `setRoundingMode` then overwrites `ctxtReal34.round` at the first RMODE change. A separate
arithmetic constant and MR 1830's design exclude each other.

### Sites MR 1830 adds

49 rounding lines at `1b02d53`, test suite excluded, have no identical line on master; some are master sites MR 1830 rewrote. The list is
`sitediff-master-vs-1b02d53.txt`. After the merge they need a group: new HALF_UP in `roundi.c:68` (I) and
`dateTime.c:472` (G), new HALF_EVEN `nearestContext` in `xthRoot.c:38` and `cubeRoot.c:24` (F), `stats.c:811` (A or F), `lnbeta.c:340,380` (F), and new floor and
ceiling sites in `hyper.c`, `poisson.c`, `uniform.c` (E).

## 5. Open questions

- Is RMODE meant to set the rounding of every result, as MR 1830 makes it, or only the user rounding functions, as master has it?
- Does ROUND of a real round half away from zero while RMODE is set to half even? A sim run with 2.5, FIX 0 and RMODE 0 answers it.
- Should ROUNDI follow RMODE, or keep its own constant?
- Should the timer's half to even join group G's half up?
- Should `normal.c:366` and `tvm.c:1483` take a fixed mode instead of RMODE?

Answer to the first question, given 2026-09-22: RMODE sets the rounding of every result, the MR 1830 route. Section 6 records that route and section 7 the display.

## 6. RMODE as the result rounding, the MR 1830 route

On this route groups A and B are one group. `RM_ARITHMETIC` is dropped and `RM_USER_DEFAULT` is the value the reset hands to `setRoundingMode()`.

**The variables.**

- `roundingMode`, `uint8_t`, declared `c47.c:163`, `extern` in `c47.h:422`. It contains the RM code 0 to 6.
- `ctxtReal34.round`, `enum rounding`. It is the decNumber mode of the 34-digit context, and at `1b02d53` it is the mirror of `roundingMode`.
- `roundingModeTable[7]`, `config.c:778`, converts the first into the second.
- `setRoundingMode(uint16_t RM)`, `1b02d53:config.c:731-734`, writes both. It is the only function that writes both.

Table 4. Writers of RMODE at `1b02d53`.

| Site                               | Route                                  | Writes `roundingMode`  | Writes `ctxtReal34.round`          |
|------------------------------------|----------------------------------------|------------------------|------------------------------------|
| `config.c:737` `fnSetRoundingMode` | RMODE, the RM menu, RM from a register | yes, `setRoundingMode` | yes                                |
| `config.c:1640` reset              | `resetOtherConfigurationStuff`         | yes, `setRoundingMode` | yes                                |
| `config.c:449` `fnSetJM`           | JM profile                             | yes, `setRoundingMode` | yes                                |
| `saveRestoreCalcState.c:2847`      | state file load                        | yes, `setRoundingMode` | yes                                |
| `config.c:1927` `doFnReset`        | RESET, after the reset at line 1870    | no                     | yes, `DEC_ROUND_HALF_EVEN` literal |
| `saveRestoreBackup.c:1088`         | `backup.cfg` restore                   | yes, direct            | no                                 |
| `recall.c:262`                     | RCLCFG                                 | yes, direct            | no                                 |

The last three rows break the mirror, read from the source and not run:

- `config.c:1927` sets half even after `resetOtherConfigurationStuff` has set `RM_USER_DEFAULT`. The two agree only while the default is `RM_HALF_EVEN`. A variable default
  needs this line to become `setRoundingMode(RM_USER_DEFAULT)` or to go.
- `saveRestoreBackup.c:1088` and `recall.c:262` restore `roundingMode` and leave `ctxtReal34.round` as it was. Both need `setRoundingMode(roundingMode)` after the restore.

Table 5. Readers of RMODE at `1b02d53`.

| Site                                                                   | What it rounds                                               | Uses                  |
|------------------------------------------------------------------------|--------------------------------------------------------------|-----------------------|
| every `real34*` wrapper and every `realToReal34`, through `ctxtReal34` | every result stored at 34 digits                             | `ctxtReal34.round`    |
| `registerValueConversions.c:736` `addSubtractLongIntegerReal34`        | sign of an exact zero from long integer ± real               | `ctxtReal34.round`    |
| `registerValueConversions.c:589` `rootLongIntegerToReal34Internal`     | integer root of a long integer to 34 digits                  | `roundingModeTable[]` |
| `wp34s.c:220` `WP34S_AdjustPositiveUnderflow`                          | a positive result below the smallest real34                  | `roundingModeTable[]` |
| `hyper.c:434`                                                          | hypergeometric boundary result                               | `roundingModeTable[]` |
| `rdp.c:73`, `rsd.c:67`                                                 | RDP, RSD, SDIGS, and every `roundToSignificantDigits` caller | `roundingModeTable[]` |
| `round.c:96,120`                                                       | ROUND of a time and of a date                                | `roundingModeTable[]` |
| `addition.c:420,445`, `subtraction.c:401`                              | date ± real                                                  | `roundingModeTable[]` |
| `prime.c:731,732,1179`                                                 | real inputs to the prime functions                           | `roundingModeTable[]` |

`ctxtReal39`, `ctxtReal51` and `ctxtReal75` keep half even from `decContextDefault` on both trees. On this route RMODE sets the last rounding to 34 digits and not the
working steps behind it.

**Edits on this route, against `1b02d53`.**

- `defines.h`: `RM_USER_DEFAULT`, `RM_DISPLAY`, `RM_SEXAGESIMAL`, `RM_FINANCIAL`, `RM_ROUNDI` after `RM_FLOOR`.
- `config.c:1640`: `setRoundingMode(RM_USER_DEFAULT);`. This is the line of the first conflict in section 4, so edits made on top of `1b02d53` have no conflict there.
- `config.c:1927`, `saveRestoreBackup.c:1088`, `recall.c:262`: as listed under Table 4.
- `dateTime.c:472` and `roundi.c:68,93` take the constants at their `1b02d53` lines, which removes the two other conflicts of section 4.
- Groups C, G and H: the sites of Table 2. The display lines are the same on both trees, section 7.

## 7. Display rounding by format

All real and complex display rounding is in `display.c`. The line numbers are the same on master and `1b02d53`, except the DMS, time and long integer lines, which
move by 4. `real34ToDisplayString2` (`display.c:409`) formats every real, each part of a complex (`display.c:1514,1524`) and each angle (`display.c:1855,1883,1887`).
Before it rounds, it expands the value into one decimal digit per byte, `bcd[]`, at line 649. Each format then rounds that digit string.

Table 6. Where each display format rounds, `display.c`.

| Format                     | Where                                              | Line, master   | Line, `1b02d53` | Rule                                                                                                                                                              |
|----------------------------|----------------------------------------------------|----------------|-----------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| FIX                        | `real34ToDisplayString2`, FIX and SIG block at 966 | 1011           | 1011            | `bcd[digitToRound+1] >= 5`, digit after the last shown decimal, `digitToRound = lastDigit` (1002)                                                                 |
| SIG, SIG0 set              | same block                                         | 563, 565, 1011 | 563, 565, 1011  | `roundToSignificantDigits` to n+1 digits with RMODE (563), to 34 digits with `ctxtReal34` (565), string cut to n+1 digits (588-609), then `>= 5` at digit n (999) |
| SIG, SIG0 clear            | same block                                         | 1011           | 1011            | `>= 5` at the last shown decimal; SIG is turned into FIX decimals at 987                                                                                          |
| SCI                        | `emitSciDigits` (289), called at 1196              | 301            | 301             | `bcd[digitToRound + 1] >= 5`, `digitToRound` set at 1194                                                                                                          |
| ENG and UNIT               | ENG block at 1203                                  | 1210           | 1210            | `bcd[digitToRound + 1] >= 5`, then the next two digits cleared (1215, 1216)                                                                                       |
| ALL                        | ALL block at 780                                   | 787, 820       | 787, 820        | first dropped digit 9 rounds up (787); else `>= 5` on the digit after the last kept (820)                                                                         |
| FIX, SIG, ALL out of range | switch to SCI (301) or ENG (1210) by ENGOVR        | 979, 815       | same            | the SCI or ENG rule                                                                                                                                               |
| HP35 mode (`checkHP`)      | before `bcd[]`                                     | 632            | 632             | `realPlus` at 10 digits with `ctxtReal39`, half even on both trees                                                                                                |
| long integer, too wide     | `longIntegerToDisplayString`                       | 2641           | 2645            | `lastRemovedDigit >= '5'`                                                                                                                                         |
| long integer as SCI        | `realSCIToDisplayString` (2423)                    | 301            | 301             | through `emitSciDigits`                                                                                                                                           |
| DMS angle                  | `angle34ToDisplayString2`                          | 1827           | 1831            | `DEC_ROUND_HALF_UP` on the last shown unit                                                                                                                        |
| time                       | `timeToDisplayString`                              | 2891           | 2895            | `DEC_ROUND_HALF_UP` at 0 decimals, `DEC_ROUND_DOWN` otherwise                                                                                                     |

The `>= 5` test works on the digit's magnitude, with the sign kept apart, so every hand-coded site is half away from zero, `DEC_ROUND_HALF_UP`. ROUND of a real and a
complex (`round.c` `roundReal`, `roundCplx`) parse `displayValueX`, which these same routes write, so ROUND takes the display rule of the current format.

`RM_DISPLAY` replaces the seven hand-coded tests: 301, 787, 820, 1011, 1210, and 2641 on master (2645 at `1b02d53`). Line 787 is a separate rule, a 9 in the first
dropped place, and it needs the same helper. The SIG0 route at 563 follows RMODE, not `RM_DISPLAY`, and needs a decision.

## 8. Display rounding helper, planned for after MR 1830

Agreed 2026-09-22: one `static` function in `display.c` rounds the digit string with RMODE and replaces every hand-coded test. Not started.

**MR 1830 in display.c.** `git diff -U0 b6271b355 1b02d53` changes `display.c` at base lines 1801-1820 (`angle34ToDisplayString2`, DMS) and 2807-2898
(`timeToDisplayString`), and nowhere else. The number core, lines 289 to 1240 and 2559 to 2700, is untouched. The DMS site 1827 and the time site 2891 sit 7 and 7 lines
from those hunks and wait for the merge.

**The helper.** It takes the digits, the index of the last kept digit, the index of the last valid digit, the sign, and a zero offset (`0` for `bcd[]`, `'0'` for text).
It returns true when the last kept digit goes up by one, from `roundingModeTable[roundingMode]`:

| Mode      | Rounds up when                                                          |
|-----------|-------------------------------------------------------------------------|
| HALF_UP   | first dropped digit is 5 or more                                        |
| HALF_DOWN | first dropped digit is more than 5, or 5 with a non-zero digit after it |
| HALF_EVEN | as HALF_DOWN, or 5 followed only by zeros and the kept digit is odd     |
| UP        | any dropped digit is non-zero                                           |
| DOWN      | never                                                                   |
| CEILING   | any dropped digit is non-zero and the value is positive                 |
| FLOOR     | any dropped digit is non-zero and the value is negative                 |

The increment and its propagation to the digits on the left stay at each site as they are.

Table 7. Callers of the helper.

| Line, master | Where                                 | Formats                                              | Sign from                 |
|--------------|---------------------------------------|------------------------------------------------------|---------------------------|
| 301          | `emitSciDigits`                       | SCI; FIX, SIG and ALL out of range; long integer SCI | parameter `sign`          |
| 787, 820     | `real34ToDisplayString2`, ALL         | ALL                                                  | local `sign`              |
| 1011         | `real34ToDisplayString2`, FIX and SIG | FIX, SIG                                             | local `sign`              |
| 1210         | `real34ToDisplayString2`, ENG         | ENG, UNIT; FIX, SIG, ALL out of range under ENGOVR   | local `sign`              |
| 2641         | `longIntegerToDisplayString`          | long integer wider than the display                  | `displayString[0] == '-'` |

**Points to settle before coding.**

- Default tie: RMODE resets to half even, and every display site on master is half up. At the default, 2.5 at FIX 0 and 0.125 at FIX 2 change from 3 and 0.13 to 2
  and 0.12. ROUND of a real follows, because it takes the displayed text. Reasoned, not measured.
- Dropped digits: every mode except HALF_UP needs all dropped digits, not only the first. In `real34ToDisplayString2` the digits after `lastDigit` stay in `bcd[]`,
  zeroed to `MAX_DIGITS`. In `longIntegerToDisplayString` the text is cut group by group and only `lastRemovedDigit` is kept, so the tail must be tested before the cut.
- SIG0: line 563 rounds to n+1 digits with RMODE, lines 588 to 609 cut the text, and line 1011 rounds again at digit n. That is two roundings, and the second has
  lost the dropped digits. One rounding at 1011 is the helper's route; it changes SIG0 output.
- ALL line 787 rounds up on a 9 in the first dropped place before the SCI decision. Under DOWN and FLOOR that is wrong; the helper replaces it.
- ENG clears the two digits after `digitToRound` after rounding (1215, 1216). That stays.
- Directed modes show a directed display: FLOOR shows 2.99 at FIX 0 as 2. The register keeps its value.

**Proof needed in the sim, per mode and per format:** 2.5, -2.5, 0.125, 2.51, -2.51, 9.995, a 40-digit long integer ending in 5000 and in 5001, at FIX, SIG, SIG0,
SCI, ENG, ALL, with a pre-change capture as the control.

## 9. Work done

### 9.1 DRM step 1, the user interface, 2026-09-22, second version

Status: in the work tree on master `d39a40f5b`, uncommitted, waiting for Jaco's test and his go. Step 2 is the display helper of section 8.

The tie of section 8 is settled by a second variable: `displayRoundingMode`, DRM, beside `roundingMode`, default `DRM_DFLT` = `RM_HALF_UP`. No code uses DRM
yet. DRM is built the way FRM is built on FIN-12C `b51a749`: the DRMODE menu contains the seven system `ITM_RM_*` keys, and `fnSetRoundingMode` and the `RB_RM`
radio case turn to DRM while `displayRoundActive()` is true, which is while DRMODE is the current menu. FRM does the same through `finRoundActive()`. The first
version gave DRM seven keys of its own; Jaco ruled that a duplication and they are gone.

Table 8. Files changed, 16.

| File                                            | Lines                                                                                                                                  | What for                                                                                         |
|-------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------|
| `c47.c`, `c47.h`                                | `displayRoundingMode`, before `roundingMode`                                                                                           | the variable                                                                                     |
| `defines.h`                                     | `DRM_DFLT` after `RM_FLOOR`; `TI_DISPLAY_ROUNDING_MODE` 153                                                                            | default and TI; FIN-12C uses TI 149 to 152                                                       |
| `items.h`, `items.c`                            | spares 1335 to 1337, menus 3156 and 3157, three stubs                                                                                  | pseudo `DRM`, `DRM` from X, `DRM#`                                                               |
| `config.c`, `config.h`                          | `displayRoundActive()` and three functions before `fnGetRoundingMode`; the DRM branch at the top of `fnSetRoundingMode`; reset default | routing, getter, setter refusing above 6, menu opener                                            |
| `softmenus.c`                                   | `menu_DRM` of the `ITM_RM_*` keys, `menu_RNDMODES`, `-MNU_RNDMODES` in MODE and PREF, INFO, table rows, pseudo list, label             | the menus                                                                                        |
| `items.c`, rows 1317 to 1323                    | the seven RM keys: `CAT_FNCT` to `CAT_NONE`, `PTP_NONE` to `PTP_DISABLED`                                                              | out of the catalogue and not programmable; `RM`, `RM#`, `DRM`, `DRM#` are the programmable route |
| `radioButtonCatalog.c`                          | `RB_RM` case routed to DRM; `ITM_SET_DRM` value                                                                                        | Radio button selection and the value on `DRM`                                                    |
| `screen.c`                                      | `_fnShowRModeTI2`, TI branch after TI_BATTV                                                                                            | the standard RM text, "←0→: round away from zero."                                               |
| `saveRestoreBackup.c`, `saveRestoreCalcState.c` | save and restore by name, no version bump                                                                                              | `backup.cfg` and the state file                                                                  |
| `typeDefinitions.h`, `store.c`, `recall.c`      | former `compatibility_byte14`, exclusive-ored with `DRM_DFLT`                                                                          | RCLCFG; an older descriptor recalls as the default                                               |

`radioButtonCatalog.h` is no longer changed. Comments were cut to what the code does not show: no new line has one except the `//  DRM setting`
of the config descriptor, in the form of its neighbours.

Names, confirmed by Jaco: `RMODES` is the catalogue name of the new top menu and RMODES is an ordinary menu on MODE page 2, labelled `RMODES`, so it opens in PEM; the RM menu row 3152 already
takes `RMODE` and sits next to lines FIN-12C changed. `DRMODE` is the DRM menu. The menu order is DRM, then RM.

Table 9. Sim readings, t47 built from the work tree, `--reset` unless stated. Rows marked 1 were measured on the first version, whose save, restore and RCLCFG code
is the same except for removed comments.

| Check                                         | Reading                                                                           |
|-----------------------------------------------|-----------------------------------------------------------------------------------|
| default                                       | `DRM#` 1, `RM#` 0                                                                 |
| DRMODE on open                                | Radio button selection on ½↑ while RM is ½E: the case is routed                   |
| DRMODE, F4                                    | `DRM#` 3, `RM#` 0; Radio button selection on ←0→; TI "←0→: round away from zero." |
| RMODE, F4, the control                        | `RM#` 3, `DRM#` 1                                                                 |
| RMODES after RMODE F2                         | `DRM ½↑` and `RM ½↑`                                                              |
| `5 DRM` then `7 DRM`                          | two `DRM#` after it push nothing, so 7 is refused                                 |
| PEM, MODE page 2, `RMODES`                    | opens; the program is unchanged                                                   |
| PEM, the RM screen, ←0→                       | records nothing; the control build with the old flags records a ←0→ step          |
| catalogue                                     | 1041 of 1087 functions registered, 1048 of 1094 before: the seven keys are out    |
| 1: MODE, `RMODES`, then `DRM` and `RM` by key | each opens its own menu                                                           |
| 1: INFO, last page                            | `DRM₁` and `DRM#` beside `RM₀` and `RM#`                                          |
| 1: savest, loadst                             | 5 back; a file without the line loads as 1                                        |
| 1: STOCFG, RCLCFG                             | 5 back; a descriptor stored at the default recalls as 1                           |
| 1: `backup.cfg`, OFF and restart              | 5 back; a backup without the line restores as 1                                   |

### 9.2 To do on FIN-12C after master is merged into it

`mergecheck.py`, base `d39a40f5b`, 15 files. Sharing the RM keys and taking them out of programs changes lines FIN-12C also changed, so the merge stops three times. All three are expected.

Table 10. Merge conflicts and their resolution.

| Merge into        | File                   | Conflict                                                                              | Resolution                                                                                                |
|-------------------|------------------------|---------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------|
| FIN-12C `b51a749` | `config.c`             | both insert a block at the top of `fnSetRoundingMode`                                 | keep both, the DRM block first                                                                            |
| FIN-12C `b51a749` | `radioButtonCatalog.c` | both change the `RB_RM` case                                                          | `rb_param = displayRoundActive() ? displayRoundingMode : (finRoundActive() ? finRndMode : roundingMode);` |
| FIN-12C `b51a749` | `items.c`              | FIN-12C changed rows 1313 to 1316, directly above the seven RM key rows               | FIN-12C's rows 1313 to 1316, then these rows 1317 to 1323                                                 |
| MR 1830 `1b02d53` | `config.c`             | DRM block above `roundingMode = RM;`, which MR 1830 turns into `setRoundingMode(RM);` | keep the DRM block, then `setRoundingMode(RM);`                                                           |

The FIN-12C merge resolved that way builds; see 9.4.

**Jaco's two merges into `Display-Rounding`, 2026-09-22.** Step 1 is commit `7ea28cdeb`. Merge `1cf75a37f` brings `Change-text-to-Import-Register/Flag-Data-File`
with `66577f03c`, the full stop off the rounding TI; merge `1287e5de8` brings `Fix-RMODE-Add-second-TI-mode-for-RMODE-eg-blank-mode-and-prefix-mode`, commit
`c14433b72`: RM keys give `TI_ROUNDING_MODE_ONLY` 149, X line blanked, and `RM` from X and `RM#` give `TI_ROUNDING_MODE` 148, prefixed; `RM` refuses a value
above 6. DRM was brought in line the same day: its keys give `TI_DISPLAY_ROUNDING_MODE_ONLY`, `DRM` and `DRM#` give `TI_DISPLAY_ROUNDING_MODE`, and
`_fnShowRModeTI2` lost its full stop. Measured, six captures: RM and DRM give the same text in both forms.

The merged RMODE TI work is FIN-12C's own TI work reached by another route, so the FIN-12C merge now stops five more times. Measured with `mergecheck.py` on the
work tree against `b51a749`: 8 conflicts. The three DRM ones are Table 10. The five from the two merged branches:

Table 11. Conflicts from the merged TI branches, FIN-12C `b51a749`.

| File        | Conflict                                                                                 | Resolution                                                                                                                                                                                                                                           |
|-------------|------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `defines.h` | `TI_ROUNDING_MODE` 148, `_ONLY` 149 against FIN-12C's `TI_FIN_RESULT` 148 and 149 to 152 | settled before the merge: the block on master is now FIN-12C's line for line, `TI_FIN_RESULT` 148 to `TI_FIN_ROUNDING_MODE_ONLY` 152 as placeholders; DRM's 153 and 154 sit after `SET_TI_TRUE_FALSE`; `defines.h` merges with 0 conflicts, measured |
| `screen.c`  | `_fnShowRModeTI` body: full stop removed against FIN-12C's `mode` parameter              | FIN-12C's side without its full stop; the `mode` parameter is already on master in the scratch tree, section 9.5                                                                                                                                     |
| `screen.c`  | the `_ONLY` branch                                                                       | FIN-12C's side: its RM branch is master's line for line, plus the FRM branch                                                                                                                                                                         |
| `screen.c`  | the first prefixed branch                                                                | FIN-12C's side: RM and FRM branches                                                                                                                                                                                                                  |
| `screen.c`  | the second prefixed branch                                                               | FIN-12C's side: RM and FRM branches                                                                                                                                                                                                                  |

To chop and rename at the FIN-12C merge:

- **TI helper.** Done in the scratch tree, section 9.5: `_fnShowRModeTI2` is deleted and every call is `_fnShowRModeTI(prefix, &prefixWidth, <mode>)`.
- **Menu table order.** The merged table is 216 RMODE, DRMODE, RMODES, then FRM, so FRM moves from position 217 to 219. The softmenu stack in `backup.cfg`
  stores that position. Move the FRM row above the two DRM rows and correct the terminator comment.
- **Setter from X.** `fnSetDisplayRoundingModeRegist` and FIN-12C's `finSetValue` do the same range check; use `finSetValue(regist, &displayRoundingMode, RM_FLOOR)`
  once `finSetValue` is on the branch.

### 9.3 Open points

- `OPTION_` gate: deferred by Jaco; FIN-12C gets its gates after development.
- Flag browser: DRM is on its own line under the RM line, `flagBrowser.c`, measured on the status screen. The earlier entry here said the line was full; that
  was read off the code, not measured, and was wrong.
- ULP of a real 0 is 10⁻⁶¹⁷⁶ in both `ULP` (`ulp.c:44`) and the status screen (`flagBrowser.c:199`), measured; Jaco expects 1E-34. Proposed, not made: a zero
  case in both. `ulp.c` clashes with MR 1830, which changes 21 of its lines. Withdrawn 2026-09-23, not a requirement, section 10.4.
- RM default, left for later by Jaco: align it with FRM and DRM. FRM takes `FIN_RND_DFLT` (FIN-12C `defines.h:2196`) and DRM takes `DRM_DFLT`, both `RM_HALF_UP`;
  RM's reset default is the literal `roundingMode = RM_HALF_EVEN;` at `config.c:1674`. An `RM_DFLT` there clashes with MR 1830, which rewrites that line to
  `setRoundingMode(RM_HALF_EVEN);`.
- After `5 DRM` then `7 DRM` the X line still shows the TI of the first `DRM` under "Out of range". Measured again 2026-09-23: not reachable by keys or by a program; the DSL `nim` left it. Section 10.4.
- `4 RM` run while DRMODE is the current menu sets DRM to 4 and leaves RM at 0, measured, because `RM` reaches the shared `fnSetRoundingMode`. FIN-12C's
  `fnSetRoundingMode` sends it to FRM the same way while a FIN menu is open, measured in section 10.3, where it is FRM's design. Keep it, or route `RM` from X
  past the DRM branch. Section 10.3, bug 1, fixed in the scratch tree, section 10.4.

### 9.4 Test suite and merged build, 2026-09-22

The FIN-12C merge with the two conflicts resolved as Table 10 states builds with 0 warnings and 0 errors (`_scratch/rounding-audit/finmerged/build2.log`). Its t47,
measured: DRMODE F4 gives `DRM#` 3; FRM F3 then gives `F.FRM#` 4 and leaves `DRM#` at 3; after EXITALL `RM#` is 0.

`make repeattest` on the second version: testSuite OK, 1 of 1, 0 failed, 215.15 s, log `_scratch/rounding-audit/suite-drm2.log`, with the same two `ld` alignment
warnings as the first run. The run rewrote the tracked `res/testPgms/testPgms.bin` at 21:57:23, 23126 to 23160 bytes, and wrote the untracked
`src/generated/constantsVerification.txt`, which was removed. `testPgms.bin` is not restored: that takes a git action, so Jaco discards it in Fork. Of the 34 bytes,
All 34 bytes are explained, measured 2026-09-23. The AllOps program of `generateTestPgms.c:2515` has one step per programmable item, 2 bytes for an item
above 127. The tracked file was written at `52b9b9b40`, 2026-09-10. Generated from the scratch trees: A 23156 bytes, B 23146. `probe/ptpdiff.py` lists the items whose
programmability changed:

| From        | To  | Items made programmable                                                                    | Items made non-programmable | Bytes | Commits                                                         |
|-------------|-----|--------------------------------------------------------------------------------------------|-----------------------------|-------|-----------------------------------------------------------------|
| `52b9b9b40` | A   | 1317 to 1323 RMODE keys, 1325 RM, 1328 to 1331 LP% DP%, 2844 to 2846 EXPFLn EXPLFLn EXPSFL | none                        | +30   | `2a0025f20`, `38087e574`, `b05e9ffba`, `6cf1b948b`, `0dd1577af` |
| A           | B   | 1336 DRM, 1337 DRM#                                                                        | 1317 to 1323                | -10   | `7ea28cdeb`                                                     |

The 23160 of the run is A plus 4, which fits a build with DRM and DRM# programmable and the seven keys still programmable; reasoned, the build is gone. The 30
bytes are master's, not DRM's. Still unexplained, and not
measurable after the fact: the first run also regenerated and copied the file, and `git status` after it did not list the file.

### 9.5 `screen.c` converted to FIN-12C's form, scratch tree, 2026-09-22

The working tree was copied to `_scratch/rounding-audit/tree/` with its three uncommitted files; work continues there and in this folder only. In the
copy, `screen.c`: `_fnShowRModeTI` takes FIN-12C's `mode` parameter, `_fnShowRModeTI2` is deleted, the three RM calls take `roundingMode` as FIN-12C writes them, the
three DRM calls take `displayRoundingMode`, and the two prefixed DRM branches moved one branch down, after `TI_THETA_RADIUS` and after `TI_SOLVER_VARIABLE`, so they
are apart from the lines FIN-12C inserts. Build 0 warnings. Measured, four captures: RM key, DRM key, `3 RM`, `3 DRM` give the same text as before.
`mergecheck.py` against `b51a749`: `screen.c` still stops 4 times, and no DRM line is in any of them. Each is FIN-12C's lines less its FRM branch, which
uses `finRndMode`, a variable master does not have; take FIN-12C's side, without the full stop in the helper.

### 9.6 Merge of `Display-Rounding` `841edbd58` into `FIN-12C-RM-import`, 2026-09-22

Jaco's merge stopped four times; committed as `1440405cf`, 2026-09-22 23:59. The branch had not taken section 9.5, so `screen.c` stopped once, on the helper body, and not four times. Resolved in the work tree,
not staged:

| File                   | Resolution                                                                                                                                                                                          |
|------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `config.c`             | Table 10: the DRM block, then FIN-12C's FRM block, in `fnSetRoundingMode`                                                                                                                           |
| `radioButtonCatalog.c` | Table 10: the `RB_RM` line as written there                                                                                                                                                         |
| `items.c`              | Table 10: FIN-12C's rows 1313 to 1316, then the branch's rows 1317 to 1323                                                                                                                          |
| `screen.c`             | master's two helpers, `_fnShowRModeTI` and `_fnShowRModeTI2`, as master has them; FIN-12C's changed `_fnShowRModeTI` deleted; the FRM calls use `_fnShowRModeTI2(prefix, &prefixWidth, finRndMode)` |
| `softmenus.c`          | Section 9.2: FRM back at 217, DRM 218, RMODES 219, terminator comment 220                                                                                                                           |

**The rule, from Jaco, 2026-09-22.** Master is the master. A clash is resolved by keeping master's function and deleting FIN-12C's. FIN-12C code uses
master's helpers and wrappers where they do the job reliably and save bytes, unchanged unless the change has gone back into master first. This replaces the
direction of sections 9.2 and 9.5, which converted master to FIN-12C's form.

**Why the `screen.c` deletion changed.** The first resolution followed section 9.2 and deleted master's `_fnShowRModeTI2`. It kept FIN-12C's `_fnShowRModeTI`, which
FIN-12C had changed to take a `mode` parameter, and it changed master's three RM calls and three DRM calls to fit that. The rule deletes the other one. Master's
`_fnShowRModeTI(prefix, &prefixWidth)` and `_fnShowRModeTI2(prefix, &prefixWidth, mode)` are back, unchanged, and so are master's six calls. FIN-12C's changed
`_fnShowRModeTI` is gone. Its three FRM calls now use master's `_fnShowRModeTI2` with `finRndMode`. It is the same body without the full stop, so FIN-12C gains no
function of its own. `git diff MERGE_HEAD -- src/c47/screen.c` now shows FIN-12C's lines only.

The other three conflicts were checked against master the same way. `config.c` keeps master's DRM block unchanged and adds FIN-12C's FRM block below it.
`radioButtonCatalog.c` keeps master's `RB_RM` expression and nests FIN-12C's `finRoundActive()` test inside it. `items.c` drops master's four rows 1313 to 1316,
which were `itemToBeCoded` placeholders whose comments reserve them for FIN12C PGUP, PGDN, PGTOP and PGBTM, and takes FIN-12C's rows for those keys.

**The setter from X of section 9.2 is dropped.** Master's `fnSetDisplayRoundingModeRegist` (`config.c:740`) is kept unchanged. Moving it onto FIN-12C's
`finSetValue` would change master's function to use FIN-12C's helper, which is the wrong direction.

Build `make clean`, `make simc47 t47`: 0 warnings, 0 errors, `_scratch/rounding-audit/build-finmerge.log`. Sim, `--reset`, one run: DRMODE F4 gives `DRM#` 3; FRM
F3 gives `F.FRM#` 4 and leaves `DRM#` at 3; after `exitall`, `RM#` 0; RMODE F2 gives `RM#` 1 and leaves `DRM#` at 3. The X line after each key is
`←0→: round away from zero`, `→0←: round towards zero`, `½↑: round half up`, with no full stop. FRM open, `off`, restart without `--reset`, F3: `F.FRM#` 4, so
the menu stack restores FRM at its position. Captures in `_scratch/rounding-audit/finmerge-sim/`.

After the `screen.c` change: `make simc47 t47`, 0 warnings, 0 errors, `_scratch/rounding-audit/build-finmerge2.log`; t47 is newer than `screen.c`. Sim, `--reset`,
one run, captures `b_*` in the same folder:

| Keys      | X line                                      |
|-----------|---------------------------------------------|
| RMODE F2  | `½↑: round half up`                         |
| DRMODE F4 | `←0→: round away from zero`                 |
| FRM F3    | `→0←: round towards zero`                   |
| `3 RM`    | `←0→: round away from zero`, 3 on the right |
| `4 DRM`   | `→0←: round towards zero`, 4 on the right   |

Then `RM#` 3, `DRM#` 4, `F.FRM#` 4.

## 10. A/B probe audit of DRM step 1, 2026-09-23

### 10.1 Method

- A: `841edbd58` with `5b5b4de45` and `7ea28cdeb` reversed, `_scratch/rounding-audit/treeA/`, sha256 `4ec50754…`. B: the scratch tree, `841edbd58` plus section 9.5,
  sha256 `a3803149…`. `diff -rq` of the two `src` trees lists the 16 DRM files and nothing else, so an A/B difference is DRM.
- B is built with section 9.5's `screen.c`, which section 9.6 sets aside. The TI captures below show the DRM text equal to the RM text byte for byte, so the
  helper form does not change a reading.
- One `t47 --reset` per case and side, a run, from `_scratch/rounding-audit/audit/pre` (A) and `audit/post` (B). Readings: `RM#` and `DRM#` pushed and read. After an error,
  `roundingMode` and `displayRoundingMode` are read from `backup.cfg` written by `off`, because a latched error stops `RM#` and `DRM#` pushing. Screens: `snapx`,
  `snapmenu` and `snap`, compared by sha256.
- Driver `probe/probe.py`, cases `probe/cases.py`, test program `probe/genp47.py`. Outputs `_scratch/rounding-audit/audit/out_*.txt`, captures `audit/pre/cap`,
  `audit/post/cap`.

### 10.2 Results

| Group                     | Runs | What was compared                                                            | Result                                                                                        |
|---------------------------|------|------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------|
| Defaults, `--reset`       | 2    | `RM#`, `DRM#`                                                                | RM 0 on A and B, DRM 1                                                                        |
| Setter from X, 0 to 6     | 21   | `n DRM` on B against `n RM` on A and B                                       | DRM = n, RM untouched; `n RM` gives RM = n on both, DRM untouched                             |
| Refusals and accepts      | 30   | 7, 99, -1, 2.5, 3.0, 1E3, string, complex, 6, 0, after mode 4                | DRM and RM agree on every input: 2.5 gives 2, 3.0 gives 3, the others refused and mode 4 kept |
| Keys, seven each          | 21   | DRMODE on B, RMODE on A and B                                                | F1..F6 and f F6 give 0, 1, 2, 3, 4, 6, 5 on both menus; the other mode untouched              |
| Menu routes               | 8    | RMODES F1 and F2 into the key menus, EXIT back                               | agree, except M3 and M6: bug 1                                                                |
| Getters and program steps | 9    | `DRM#` and `RM#` type, `5 DRM DRM#` and `3 RM RM#` in a program              | long integer; program steps set both modes and return them; old key step: bug 5               |
| UNDO                      | 3    | `5 DRM UNDO`, `5 RM UNDO`                                                    | neither mode is undone, A and B alike                                                         |
| RESET, YES on F2          | 3    | after `5 DRM 2 RM`                                                           | RM 0, DRM 1                                                                                   |
| STOCFG / RCLCFG           | 7    | round trip; an A config register recalled in B; a B one in A                 | round trip keeps DRM 5; A register in B gives DRM 1; B register in A loads, RM 2              |
| State files               | 8    | round trip; A file into B with DRM 5 set; B file into A; hostile 9           | round trip keeps DRM 5; A file sets DRM 1; B file loads in A; DRM 9 gives 1, RM 9: bug 4      |
| backup.cfg                | 6    | off and on; A cfg into B; B cfg into A; hostile 9                            | DRM 5 kept; A cfg gives DRM 1; B cfg loads in A, RM 2; DRM 9 gives 1, RM 9: bug 4             |
| TI, X line                | 45   | `n DRM` against `n RM`; DRMODE keys against RMODE keys; `DRM#` against `RM#` | identical sha256 in all 15 pairs; RM captures A equal B                                       |
| Refused 7, whole screen   | 3    | `4 DRM 7 DRM` against `4 RM 7 RM`                                            | identical on A and B: bug 2                                                                   |
| Radio button selection    | 23   | DRMODE band at DRM n against RMODE band at RM n; cross cases                 | identical pairs; RMODE selection follows RM only, DRMODE selection follows DRM only           |
| RMODES labels             | 14   | band at DRM 0..6 and at RM 0..6                                              | each key label shows its own mode; defaults band equal from both routes                       |
| MODE, INFO bands          | 8    | page 1, UP, DOWN; INFO last page                                             | MODE p1 and p3 equal; p2 f F5 `RM ½E` becomes `RMODES`; INFO gains `DRM₁` and `DRM#`          |
| INFO keys                 | 6    | f F5 and F5 on B, f F6 and F6 on A and B                                     | `DRM` from X and `DRM#` work; RM keys equal on A and B                                        |
| Flags screen              | 2    | `status` after `5 DRM`                                                       | extra line `DRM=⎡x⎤`; ULP of 0: bug 3                                                         |
| Arithmetic                | 21   | 2/3 at DRM 0..6 and at RM 0..6                                               | DRM leaves 34 digits alone; RM 4 and 6 give …666, the others …667, A equal B                  |
| X line under each format  | 180  | FIX 2, SCI 2, ENG 2, SIG 3, ALL 0 of 2.345, -2.345, 0.125, 0 at DRM 0..6     | 20 groups, each byte identical over A, B and DRM 0..6: step 1 does not move the display       |
| PEM                       | 8    | MODE p2 f F5, RMODES F1 and F2, empty keys; program size from `xportp`       | RMODES opens in PEM; its two keys do nothing; empty keys insert NOP: bugs 7, 8                |
| Command list              | 2    | `--dslcommands`                                                              | B loses the seven key names 1317 to 1323, gains `drm` and `drm#`                              |

### 10.3 Display bugs to fix

Origin: DRM means the DRM work brought it; master means A has it too.

| No  | Origin | Bug                                                                                                                                     | Where                                                                                  | Proof                                                                                             |
|-----|--------|-----------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------|
| 1   | DRM    | `RM` from X while DRMODE is the current menu sets DRM and leaves RM, typed or as a program step                                         | `config.c:783` calls `fnSetRoundingMode`, diverted at 767                              | M3 `menu DRMODE; 3 RM`: RM 0, DRM 3. M6 program `3 RM`: same. M5 with RMODE open: DRM 3, correct  |
| 2   | master | Withdrawn, section 10.4. A refused mode keeps the previous TI beside the refused 7, only after a DSL `nim`                              | `config.c:746-753` and `780-788`, no TI reset on refusal                               | TE and TE2, byte identical on A and B                                                             |
| 3   | master | Withdrawn, section 10.4, not a requirement. ULP of a real 0 is 10⁻⁶¹⁷⁶                                                                  | `ulp.c:44`, `flagBrowser.c:199-214`                                                    | F2 `fix 2; 0. ULP`: 1E-6176 on A and B; A's flags screen displays `10⁻⁶¹⁷⁶`                       |
| 4   | master | RM is restored without a range check: 9 is taken, and 2/3 then gives NaN                                                                | `saveRestoreBackup.c:1051`, `saveRestoreCalcState.c:2820`; `recall.c:262` not measured | backup.cfg RM 9 on A: `RM#` 9, 2/3 NaN. State file RM 9: `RM#` 9 on A and B. DRM 9: 1 in both     |
| 5   | DRM    | A program containing one of the seven key steps no longer runs: "non-programmable function"; A ran it                                   | `items.c` rows 1317 to 1323, `PTP_DISABLED`                                            | G5, step 1320 `←0→`: A RM 3; B stops                                                              |
| 6   | master | The listing of a non-programmable step repeats the text of the step before it                                                           | `decode.c:904`, `case PTP_DISABLED` leaves `tmpString`                                 | B `xportp` of G5 prints an empty 0012 and repeats the LBL line; A prints `0003: 0002: 5` for 1336 |
| 7   | master | In PEM an empty softkey inserts NOP; RMODES brings four more empty keys                                                                 | softkey path in PEM, not traced                                                        | Q4 MODE p1 f F3: 58 to 60 bytes, `NOP`, on A and B; Q1 RMODES F4 the same on B                    |
| 8   | DRM    | In PEM RMODES opens, and its DRM and RM keys do nothing                                                                                 | `ITM_DRM` and `ITM_ROUNDMM`, `PTP_DISABLED`                                            | Q2, Q3: band stays RMODES after F1 and F2; A's `RM ½E` on MODE p2 did nothing in PEM either       |
| 9   | master | FIX, SCI, ENG and SIG round a display tie half up whatever the RM setting: 0.125 under FIX 2 shows 0.13 at RM half even. This is step 2 | section 7, display.c                                                                   | X-line groups, equal over DRM 0..6 and A and B                                                    |

Notes, not bugs:

- MODE page 2 f F5 showed `RM ½E` on A, the mode on the key. `RMODES` shows no value, and the two values are on the RMODES keys one level down.
- `RM` from X with a FIN menu open sets FRM, measured on the merged FIN-12C build: TVM open, `3 RM`, then `F.FRM#` 3 and `RM#` 0. That is FRM's design,
  `finRoundActive()` is true while any FIN menu is open, `fin12c.c:420`. Section 9.3's "read from the code" is now measured.
- Softmenu table comments: `/* 216 */` RMODE, `/* 218 */` DRM and `/* 219 */` RMODES sit at indices 190, 191 and 192; the terminator is labelled `/* 189 */` at 193.
  Indices 0 to 189 match their comments. The labels are the fixed Wiki numbers, so not a fault.
- A state file without the DRM line sets DRM to 1, whatever it was before the load.

### 10.4 Decisions and follow-up, 2026-09-23

| No  | Decision (Jaco)                                                           | Done                                                                                                                                                                                                                                                                   |
|-----|---------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 1   | The getters and setters do not depend on the open menu. FIN is different. | Fixed in the scratch tree, `config.c:783` `fnSetRoundingMode(value);` becomes `roundingMode = value;`. Taken to `Display-Rounding` by Jaco. At the FIN-12C merge, keep FIN-12C's `fnSetRoundingMode(value);` in `fnSetRoundingModeRegist`: FRM routing is FIN's design |
| 2   | Must be cleared                                                           | Measured first: not reachable by a user, so no code change; see below                                                                                                                                                                                                  |
| 3   | Never a requirement                                                       | Withdrawn from the list                                                                                                                                                                                                                                                |
| 4   | Accepted                                                                  | On the list for later fixing                                                                                                                                                                                                                                           |
| 5   | Which items used those codes before                                       | Answered, history below                                                                                                                                                                                                                                                |
| 6   | Explain                                                                   | Answered, explanation below                                                                                                                                                                                                                                            |
| 7   | Accepted                                                                  | On the list for later fixing                                                                                                                                                                                                                                           |
| 8   | Accepted                                                                  | On the list for later fixing                                                                                                                                                                                                                                           |
| 9   | Pending step 2                                                            | Waits for step 2                                                                                                                                                                                                                                                       |

**Bug 1 fix, measured.** Build 0 warnings, `_scratch/rounding-audit/tree-build2.log`, t47 newer than `config.c`. `probe/fix1.py` runs seven cases and one capture pair on
`audit/fix1/pre/t47` (before) and `audit/fix1/post/t47` (after). Before: `menu DRMODE; 3 RM` gives RM 0 DRM 3, the program `3 RM` with DRMODE open the same, and
the X line differs from `3 RM` with no menu. After: both give RM 3 DRM 1, and the X line is byte identical to `3 RM` with no menu. `3 DRM` with RMODE or DRMODE
open gives DRM 3 on both builds. The DRMODE and RMODE keys still follow the menu: F4 gives DRM 3 and RM 3 respectively, on both builds.

**Bug 2, measured on the key route and the program route.** `4 RM`, then 7 typed on its key and RM on INFO f F6: the X line shows "Out of range" and the stack,
with no mode text, on A. The same with DRM on INFO f F5 on B. A program `4 RM 7 RM`, routine PT, run on B: "Out of range", no mode text. The text in TE and TE2
appeared because `nim` enters a number without a key press, and a key press clears the TI. Captures `audit/pre/cap/k7rm`, `audit/post/cap/k7drmf`, `audit/post/cap/pt`.

**Bug 5, the history of items 1317 to 1323.**

| Period                   | Commit      | Items 1317 to 1323                                           | Programmable |
|--------------------------|-------------|--------------------------------------------------------------|--------------|
| up to 2026-08-16         | `1730b4501` | menus BITS, CATALOG, CHARS, CLK, CLR, CNST, CPX, `CAT_MENU`  | no           |
| 2026-08-16 to 2026-09-20 | `dceaf2a74` | free, `itemToBeCoded`, `CAT_FREE`                            | no           |
| 2026-09-20 to 2026-09-22 | `2a0025f20` | the seven RMODE keys, `fnSetRoundingMode` 0 to 6, `CAT_FNCT` | yes          |
| from 2026-09-22          | `7ea28cdeb` | the same keys, `CAT_NONE`                                    | no           |

A program step with one of these codes can only have been keyed on a build of the three days from `2a0025f20`. `origin/master` contains `2a0025f20`; no tag does.

**Bug 6, the mechanism.** An export builds each step's text in `tmpString`. For a step whose item is `PTP_DISABLED`, `decodeOneStep` (`decode.c:904-909`) prints a
console note and writes nothing into `tmpString`, so the export prints whatever the buffer still contains. Measured twice. On A, step 1336 is exported as
`0003:    0002:    5`, which is the whole line of step 0002 again. On B, step 1320 is exported as an empty step 0012, followed by a second copy of `0011: LBL 'PK'`.

## 11. Display rounding, probe audit, 2026-09-23

### 11.1 Method

- Build: `_scratch/rounding-audit/tree/`, source identical to your `Display-Rounding` tree, measured with `diff -rq`, then probes added to its `display.c` only.
- Probes on the output, printed when `C47PROBE` is set: `real34ToDisplayString2` (every real, each complex part, each angle part), `longIntegerRegisterToDisplayString`,
  `angle34ToDisplayString2` and `timeToDisplayString`. Each prints the 34 digit input and the display string. Each function is renamed `_inner` and wrapped.
- A: the display string. B: the same input rounded by Python `decimal`, 80 digits, at the precision the display shows: half up, the hand-coded rule, except SIG
  with SIG0 set, which rounds with RM (`display.c:563`). ENG and SIG keep n+1 significant digits and pad with zeros, so their precision is taken from the value.
- Values: ties at every shown digit from 10⁻⁶ to 10¹², one unit of the 34th digit either side of each tie, roll-overs such as 9.995 and 0.995, negatives. Long
  integers of 20 to 400 digits with the same tail forms and all nines; above 80 digits they are built as head × 10ᵖ plus tail, as keyed entry keeps 84 digits.
- Scripts: `probe/dprobe.py`, `probe/dprobe_li.py`, `probe/dprobe_dms.py`, `probe/addprobes2.py`. Outputs in `_scratch/rounding-audit/dprobe*/`.

### 11.2 Results

| Format                         | Settings                  | Compared | Disagree | Notes                                                           |
|--------------------------------|---------------------------|----------|----------|-----------------------------------------------------------------|
| FIX 0, 2, 4, 8                 | RM 0                      | 6536     | 0        | half even would differ on 64 of them, so the check is sensitive |
| SCI 0, 2, 5                    | RM 0                      | 4902     | 0        |                                                                 |
| ENG 0, 2, 5                    | RM 0                      | 4902     | 0        | ENG 0 of 15.5 is `20.`, of 95 is `100.`, of 999.5 is 1.×10³     |
| SIG 0, 2, 5, SIG0 clear        | RM 0                      | 4902     | 0        | rounds half up whatever RM                                      |
| SIG 0, 2, 5, SIG0 set          | RM 0, 4, 6                | 14706    | 0        | rounds with RM, once: no value is rounded twice                 |
| ALL 0                          | RM 0                      | 1634     | 0        |                                                                 |
| long integer, 20 to 400 digits | default                   | 1700     | 0        | 1622 shown with an exponent                                     |
| DMS angle                      | ALL 0, FIX 0, 2, 4, SCI 2 | 395      | 80       | bug D1                                                          |
| time                           | TDISP 0, 2, 3, 4, 5       | 9        | see D2   | truncates                                                       |

Not measured: complex values, fractions, UNIT (`DF_UN`), the HP35 profile (`checkHP`), SHOW.

### 11.3 Display bugs to fix

| No  | What                                                                                                                                      | Where                                              | Proof                                                                                                                                       |
|-----|-------------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------|
| D1  | A DMS angle within one unit of the 34th digit of a seconds tie is rounded twice: first to 34 digits in the D.MS conversion, then half up  | `display.c:1821` `real34FromDegToDms`, then `1844` | 0°0′29.995″ is stored as 0.0083319444…4°, 29.99499…″; the conversion gives 0.0029995 exactly; shown 30.00″, half up gives 29.99″. 80 of 395 |
| D2  | Times are truncated at the shown digit, numbers are rounded half up. Decide whether that is the rule                                      | `display.c:2932`, `2943` `DEC_ROUND_DOWN`          | 12:34:59.95 shows 12:34 at TDISP 2, 12:34:59 at TDISP 3, 12:34:59.9 at TDISP 4; negatives the same                                          |
| D3  | SIG with SIG0 set rounds with RM; FIX, SCI, ENG, ALL, SIG0 clear and long integers round half up whatever RM. One setting governs neither | `display.c:563` against 301, 820, 1011, 1210, 2658 | SIG0 set: 14706 cases equal a single rounding under RM 0, 4 and 6; the other formats equal half up                                          |

D1 shows what a user who keyed 29.995″ expects, and the stored angle is below the tie. D3 is what step 2 settles with DRM.

Found on the way, not a display rounding fault: keyed entry of an integer keeps 84 digits. The first `nim` of a run keeps more, later ones 84.

## 12. Step 2: display rounding follows DRM, 2026-09-23

Done in the work tree, `Display-Rounding` at `348c34938`, not committed. `src/c47/display.c` 67 lines in, 60 out, and one expected hash in
`src/testSuite/tests/graphs_cov.txt`.

### 12.1 The change

- `roundUpDrm(d, kept, last, sign, zero)` decides whether the kept digit goes up under `displayRoundingMode`, from the first dropped digit, any later non-zero
  dropped digit, the parity of the kept digit and the sign. `zero` is 0 for `bcd[]` and `'0'` for text, where a byte that is not a digit is skipped.
- `roundBcdAt(bcd, d, last, sign)` rounds `bcd[]` at `d`: a digit that reaches 10 becomes 0 and adds one on its left. It returns the index of the last digit changed,
  and replaces the five blocks that did this at each site.
- Names: the index is `roundedAt`, the later dropped digits `tail`. Sites: `emitSciDigits` (SCI, and FIX, SIG, ALL out of range), ALL (the final 9s and the fixed branch), FIX and SIG, ENG and UNIT, long integers. The ALL
  final-9 branch now clears every dropped digit, not only the first, so a directed mode cannot round the same digit twice. `digitsToTruncate` starts at 0, and
  the digits cut by ALL and FIX stay in the scan through `lastDigit + digitsToTruncate`; `emitSciDigits` receives that as its `lastDigit`, a parameter it did
  not use before.
- SIG with SIG0 set rounds with DRM: `roundingMode` is set to `displayRoundingMode` around `roundToSignificantDigits`, and put back. `rsd.c` is untouched.
- DMS (`real34FromDegToDms` route) and time are not changed: MR 1830 edits the lines beside both (section 8).

### 12.2 Measured

| Check                                                                                          | Result                                                                                            |
|------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------|
| Default DRM against `348c34938`, every probed display string, byte for byte                    | 29518 compared; 63 differ, all SIG with SIG0 set at a tie: RM 0 half even before, DRM half up now |
| DRM 0 to 6, FIX 0 2 4 8, SCI 0 2 5, ENG 0 2 5, SIG 0 2 5 (SIG0 set and clear, RM 0 4 6), ALL 0 | 263074 compared, 0 disagree with a single rounding under the mode                                 |
| DRM 0 to 6, long integers 20 to 400 digits                                                     | 11900 compared; 249 disagree, every one from base bug B2, measured with a shift probe             |
| Fault injection: half-even parity inverted                                                     | 27 disagreements on FIX 2 under DRM 0; copy restored, binary byte identical to the verified one   |
| `make simc47 t47` in the work tree                                                             | 0 warnings, 0 errors                                                                              |
| DM42 flash, same scratch tree before and after                                                 | 690040 to 690008 bytes, 32 fewer; work tree build 690008; linker notes the same both sides        |
| `make repeattest`                                                                              | first run: `graphs_cov.txt` line 32 failed; with `DRM=0` in its In: line: OK, original hash       |
| FIX 2 of 2.345 at DRM 0, work tree binary                                                      | `2.34`                                                                                            |

**The `graphs_cov.txt` hash.** The X² plot corner label is 26.25 under SIG with SIG0 set. The test sets RM 0, so before step 2 it showed `26.2`; with DRM half up
it shows `26.3`. The two bitmaps differ in rows 72 to 81, x 144 to 151, that digit only. Decided by Jaco: the test sets `DRM=0`, which gives the old rounding, and
keeps its original hash `5907951D…`.

`testPgms.bin` and `testPgms.zip` are regenerated by `make clean` then `make dist_macos`: 23146 bytes, the B figure of section 9.4.
`src/generated/constantsVerification.txt` is removed after every suite run.

### 12.3 Base code bugs for later, replicated on the build before step 2

| No  | What                                                                                                                                                                                                  | Where                                                      | Proof                                                                                                                                          |
|-----|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------|
| B1  | With the left digit separator set to NONE, a long integer too wide for the line rounds on the wrong digit. The cut writes a 0 over a digit, and the old code took the digit 1 or 2 bytes past the cut | `longIntegerToDisplayString`, the cut                      | `inone`, 1700 long integers: 332 wrong on the old build, 0 with grouping on. After step 2 the kept digits are not rounded at all, section 13   |
| B2  | A long integer is divided by powers of 10 with truncation before its text is made, so dropped digits past the text never reach the rounding. Invisible under half up                                  | `longIntegerToDisplayString`, the `exponentShift` division | 50 digits, 12345 then zeros then 1, DRM 3: shift 3, text 47 digits, shown without rounding up. Under DRM 0 2 3 5 6: 3, 10, 118, 99, 19 of 1700 |
| D1  | DMS seconds at a tie rounded twice, section 11.3                                                                                                                                                      | `display.c`, D.MS route                                    | section 11.3                                                                                                                                   |
| D2  | Times truncate at the shown digit, section 11.3                                                                                                                                                       | `timeToDisplayString`                                      | section 11.3                                                                                                                                   |

Not replicated, so not listed: the ALL final-9 pre-rounding on the X line, which shows all 17 digits of the values tried, so no digit was dropped.

## 13. Bugs to fix in the next commit, 2026-09-23

This commit replicates the firmware as it was: every bug below is kept, and where a correct result is defined it sits in the corpus as a commented case. The next
commit fixes them, uncomments the cases and reruns the suite. ROUND is item 1868, `fnRound`, catalogue name ROUND.

| No  | Bug                                                                                                                                                                                                                                                                                                                                          | Where                                                            | Reproduced in the sim                                                                                                          |
|-----|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------|
| F1  | ROUND of a complex on the SCI route puts NaN in the imaginary part                                                                                                                                                                                                                                                                           | `display.c:330`                                                  | yes, `3.142E-7 + ixNaN`                                                                                                        |
| F2  | ROUND of a polar complex gives NaN                                                                                                                                                                                                                                                                                                           | `display.c:1533`, `1558`                                         | by the test agent only                                                                                                         |
| F3  | ROUND under FRACT of a negative value comes back positive                                                                                                                                                                                                                                                                                    | `round.c:142-145`                                                | yes, `3.140625`                                                                                                                |
| F4  | ROUND under FRACT with PROPFR set gives NaN below 1                                                                                                                                                                                                                                                                                          | `round.c:129`                                                    | yes, `NaN`                                                                                                                     |
| F5  | ROUND under UNIT drops the prefix's power of ten                                                                                                                                                                                                                                                                                             | `addons.c:2170-2176`                                             | yes, `12.35` for 12345.678                                                                                                     |
| F6  | ROUND under UNIT beyond the prefixes: wrong value or NaN                                                                                                                                                                                                                                                                                     | `addons.c:2197`                                                  | by the test agent only                                                                                                         |
| F7  | ROUND of a DMS angle keeps whole degrees                                                                                                                                                                                                                                                                                                     | `display.c:1864`                                                 | yes, `12 d.ms`                                                                                                                 |
| H1  | HP35 profile: the 10-digit first step rounds half even; change it to half away from zero (half up)                                                                                                                                                                                                                                           | `display.c:663-668`                                              | by the test agent                                                                                                              |
| D1  | DMS seconds at a tie rounded twice                                                                                                                                                                                                                                                                                                           | D.MS route, section 11.3                                         | yes, section 11                                                                                                                |
| D2  | The time line truncates, ROUND of a time rounds by RM; direction of the fix not decided                                                                                                                                                                                                                                                      | `timeToDisplayString`, `round.c:75`                              | yes, section 11                                                                                                                |
| T1  | ROUND at TDISP 2 stores 45240 as `4.524E+4`: `const34_60` is `6E+1` at run time, because `generateConstant34` reduces every constant (`generateConstants.c:123`), and `round.c:66` multiplies by it. The value is right, the stored form is not                                                                                              | `round.c:66`, `generateConstants.c:123`                          | measured by the test agent with a print in `roundTime`; 8 commented cases                                                      |
| X1  | The XFN viewer's top line (34 digits) rounds half even three times, at 75, 39 and 34 digits, whatever RM and DRM are: a double rounding, …233 followed by 49999 9 shows …234. Decided 2026-09-23: one rounding of the exact value, by RM                                                                                                     | `screen.c`, `registerFMA`                                        | measured by the test agent; 336 commented cases, 120 fail now                                                                  |
| X2  | The SHOW string and the plain string round twice when X×Y has more digits than their context                                                                                                                                                                                                                                                 | `xfn.c:527`, `547`                                               | measured by the test agent; 12 commented cases                                                                                 |
| B1  | Long integer with the left separator NONE. The cut writes a NUL over a dropped digit, and `roundUpDrm` skips it and every digit after it, so the kept digits are never rounded; the build before step 2 rounded on the wrong digit. Seen where a long integer is appended to a string, not on the X line, which takes the real route         | `longIntegerToDisplayString`, the cut                            | measured, `drm_longint_cov`, key `DLA`: 704 commented cases, all fail                                                          |
| B2  | Long integer divided with truncation before rounding, so digits past the text never reach DRM. Seen where a long integer is appended to a string, not on the X line                                                                                                                                                                          | `longIntegerToDisplayString`, `exponentShift`                    | section 12.3; `drm_longint_cov`, key `DLA`: 50 commented cases, all fail                                                       |
| B3  | A long integer that needs an exponent on the X line is shown through the real route: taken at 75 digits and at 48 digits, both half even, then rounded by DRM to 16 digits. The 48-digit step makes or breaks a tie before DRM rounds, and all nines past digit 48 become exactly 1, shown `1.` where one rounding shows `1.000000000000000` | `display.c`, the long integer route of the X line                | measured, `drm_longint_cov`, key `DLX`: 560 commented cases, all fail                                                          |
| M1  | The matrix editor measures a column on the magnitude of its elements (`real34SetPositiveSign`). Under CEIL or FLOOR a negative element rounds the other way, the column is too narrow and the cell loses digits: SCI 2 of −0.9995 under CEIL shows −0.9                                                                                      | `getRealMatrixColumnWidths`                                      | measured, `drm_medit_cov`, key `MEC`: 168 commented cases, 45 fail; in the other 123 the text of the magnitude is not narrower |
| 4   | RM restored without a range check: 9 accepted, 2/3 then NaN                                                                                                                                                                                                                                                                                  | `saveRestoreBackup.c`, `saveRestoreCalcState.c`                  | yes, section 10                                                                                                                |
| 5   | Old programs containing one of the seven RM key steps stop with "non-programmable function"                                                                                                                                                                                                                                                  | `items.c` rows 1317 to 1323                                      | yes, section 10                                                                                                                |
| 6   | A listing repeats the previous step's text for a non-programmable step                                                                                                                                                                                                                                                                       | `decode.c:904`                                                   | yes, section 10                                                                                                                |
| 7   | In PEM an empty softkey inserts NOP                                                                                                                                                                                                                                                                                                          | softkey path in PEM                                              | yes, section 10                                                                                                                |
| C1  | Comment only. The SIG switch comment states "in SIG & ENGOVR, allow 2 zero digits .001 then jump, in SIG & !ENGOVR, allow 3 zero digits .0001 then jump". The code switches at exponent -3 with ENGOVR and -4 without: 0.00123 under SIG 2, SIG0 set, ENGOVR set shows 1.23×10⁻³. The comment is one zero out in both cases                  | `display.c`, `real34ToDisplayString2`, the `DF_SF` exponent test | AN0017 audit captures `sigs-2`, `sg11`, both firmwares                                                                         |
| 8   | In PEM the DRM and RM keys on RMODES do nothing                                                                                                                                                                                                                                                                                              | `ITM_DRM`, `ITM_ROUNDMM`                                         | yes, section 10                                                                                                                |

Documentation corrected 2026-09-23: `res/SCRIPTS/cli_automation_examples.txt` and the DSL reference said a TSV row goes through the display format. Measured on the
work tree binary under FIX 2 and SCI 3: the row is the stored value with trailing zeros dropped (2.345678 stays 2.345678 under FIX 2; 2.50 is written 2.5).

## Files in `_Project_Improvements/rounding-audit/`

Paths written `_scratch/…` and `probe/…` in this report are under `_Project_Improvements/` and `_Project_Improvements/rounding-audit/`, which git does not track.

| File                                   | What it is                                                                        |
|----------------------------------------|-----------------------------------------------------------------------------------|
| `sites.py`                             | lists every rounding site in a `src` tree                                         |
| `sites-master.tsv`, `sites-mr1830.tsv` | the site lists for master and `1b02d53`                                           |
| `sitediff.py`                          | compares the two lists, ignoring line numbers                                     |
| `mergesim.py`                          | applies the Table 2 edits and runs the three-way merge and control                |
| `sitediff-master-vs-1b02d53.txt`       | the output of `sitediff.py`                                                       |
| `mergesim-output/`                     | edited copies and merged results from `mergesim.py`, conflict blocks included     |
| `resolve.py`                           | resolves the two FIN-12C conflicts as Table 10 states, into the merged-build tree |
| `mergecheck.py`                        | merges the work-tree files three ways against a target tree, section 9.1          |
| `probe/probe.py`                       | runs each probe case on A and B, section 10                                       |
| `probe/cases.py`                       | the probe cases, section 10.2                                                     |
| `probe/genp47.py`                      | writes the probe program `prog.p47`, routines PQ PR PK PP PM PT PU                |
| `probe/fix1.py`                        | bug 1 check, before and after the fix, section 10.4                               |
