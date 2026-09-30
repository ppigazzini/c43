# Rounding in the C47: master, display rounding step 1 and step 2

Rev 2, 2026-09-27. It replaces `ROUNDING_AUDIT_Rev1.md`, which is kept beside it as the record of 2026-09-23. Sections 1 to 14 are Rev 1 with the
corrections of section 15.1; sections 15 to 17 are new. Every fact in this revision belongs to a build named where it is stated, and every behaviour stated was
measured on that build in the simulator or the test suite unless the line states **reasoned**. Line numbers are those of the build named.

**What Rev 2 adds.** The Q4 rule revised to within 1 ulp with + − × ÷ exact (section 3.2), S2 relaxed, a defect found on Display-Rounding (RM does not reach
+ − × ÷ of two reals) with its repair prepared, the five plans forward with their to-dos (section 16), and the audit of the AN0017 guide (section 17).

## 1. Executive summary

- **State on 2026-09-27.** Display-Rounding `5328d1461` has every bug of section 7 repaired but A1, S1 partly. S2 is relaxed and its refinement removed in the
  working tree. RM does not reach + − × ÷ of two reals on Display-Rounding; MR 1830's `e7053b70b` repairs it, prepared and measured in scratch (section 15.2).

- **What DRM is.** DRM, the display rounding mode, is a user setting of its own beside RM. RM rounds the result of a calculation (RSD, RDP and the other rounding
  functions); DRM rounds what the screen, the printer and ROUND of a displayed value show. Both take the same seven modes, 0 to 6.
- **Step 1**, the user interface for DRM, is in both later builds: `5774eeb30` on Display-Rounding and `ae75880a9` on FIN-12C-RM-import. DRM is stored, saved,
  restored and recalled, and nothing in step 1 changes a displayed digit.
- **Step 2**, `5774eeb30`, makes the display round by DRM. Two helpers in `display.c` replace the hand-coded half-up tests. DM42 flash goes from 690040 to 690008
  bytes, 32 fewer.
- **The factory setting shows what master shows.** DRM resets to 1, half up, the rule master uses at every display site. On master `3244db3bd` the 17 DRM corpus
  files give 14939 of 14939 correct at DRM ½↑ with RM ½↑. With the RM ½E of the file headers, 282 differ, and every one is SIG with SIG0 set at a tie: master rounds
  that one format by RM, half even at reset, and step 2 rounds it by DRM like every other format. That is the only change at the factory setting, and it is
  intended.
- **Every mode is right.** At step 2 the suite gives 79999 of 79999 correct, and 263074 display strings under all seven DRM modes agree with an independent computation.
- **Every test can fail.** Each corpus file was run against a build with one rounding rule broken on purpose, and failed.
- **Rounding twice gives wrong digits, and every such route is to be repaired.** A value rounded at one digit and then again at a later, shorter digit can
  end on a digit that one rounding of the exact value never gives: 0.2449 is 0.245 at three places and 0.25 at two, where one rounding gives 0.24. Nine
  routes in master do this, section 7.1. Each is a bug, and each is repaired so that the exact value is rounded once, at the digit that is kept.
- **The bugs are recorded, not fixed.** Section 7 lists 30 rows: 28 bugs and 2 declared not bugs (7 and 8). 27 bugs are on master and older than DRM; 1 comes with step 1. Each defect with a defined correct result is in the corpus as
  commented cases; the next commit fixes the code and makes them active.
- **Decided:** the working contexts stay fixed at half even (`RM_SOLVERS`) and RM rounds only a command's final result. A result is within 1 ulp of the
  exact value; + − × ÷ of two reals and the store into a register are rounded once, by RM, and exact (Q4, revised 2026-09-27). **Open**, section 9: the complex
  solver's conjugate check, points 2 and 3; the root itself is the same under every RM since the solver repair (S1).

## 2. The three builds

| Name   | Commit      | Branch              | What it is                                                                                                                                                                                                   |
|--------|-------------|---------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| master | `3244db3bd` | `origin/master`     | The project master. RM, no DRM. Its rounding code is that of `d39a40f5b`: the 232 rounding sites are the same lines, and the only change in the rounding files is the two-argument `displayCalcErrorMessage` |
| step 1 | `ae75880a9` | `FIN-12C-RM-import` | DRM step 1 (`7ea28cdeb`) and the two RM TI branches, merged into the FIN-12C work, which adds FRM, the financial rounding mode                                                                               |
| step 2 | `5774eeb30` | `Display-Rounding`  | Master `d39a40f5b` with step 1, the two RM TI branches, and step 2. No FIN-12C code                                                                                                                          |

MR 1830 (Dr Paul Dale, `1b02d53`) is not in any of the three. Section 10 gives what it changes and where it meets this work.

## 3. Rounding on master, `3244db3bd`

### 3.1 RM

RM is `roundingMode`, a `uint8_t` containing a code 0 to 6 (`defines.h:1714-1720`):

| Code | Mode      | Name on the key | Rounds up when                                                                    |
|------|-----------|-----------------|-----------------------------------------------------------------------------------|
| 0    | HALF_EVEN | ½E              | the dropped part is more than a half, or exactly a half and the kept digit is odd |
| 1    | HALF_UP   | ½↑              | the dropped part is a half or more                                                |
| 2    | HALF_DOWN | ½↓              | the dropped part is more than a half                                              |
| 3    | UP        | ←0→             | the dropped part is not zero: away from zero                                      |
| 4    | DOWN      | →0←             | never: towards zero                                                               |
| 5    | CEIL      | ⌈x⌉             | the dropped part is not zero and the value is positive                            |
| 6    | FLOOR     | ⌊x⌋             | the dropped part is not zero and the value is negative                            |

"Rounds up" is in magnitude: the kept digit goes up by one and the sign is kept. `roundingModeTable[]` (`config.c:778`) converts the code to decNumber's
`enum rounding`, whose order differs. RM resets to 0, half even.

RM is read by the rounding functions and by the code that reaches them (group B of Table 3): RSD (`rsd.c:67`), RDP (`rdp.c:73`), every caller of
`roundToSignificantDigits`, ROUND of a time or a date (`round.c:75,95`), date plus a real, and the real inputs of the prime functions.

### 3.2 The result of a calculation

**The contexts.** The four contexts `ctxtReal34`, `ctxtReal39`, `ctxtReal51` and `ctxtReal75` round half even, from `decContextDefault`, and RM does not set
them. `config.c:964` `fnRoundingMode` would set `ctxtReal34.round` from RM and has no caller.

**The store of a result.** A result worked out at a wider precision is stored through `convertRealToReal34ResultRegister` (`registerValueConversions.c:361`).
It rounds the result to 34 digits, or to the SDIGS digit count when SDIGS is set, with `roundToSignificantDigits`, and so by RM. Division stores its quotient
that way (`division.c:388` and the lines like it), and so do about 40 other files, TVM, SOLVE and the integrator among them.

Table 1. Results under all seven RM modes at step 2, against an independent 80-digit computation rounded once to 34 digits in the same mode. One unit in the 34th digit
is written 1 ulp.

| Operation                             | What RM does                                                                                                                                                            |
|---------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 2 ÷ 3, 1 ÷ 3, √2                      | only the 34th digit moves, and every result equals the reference in its mode                                                                                            |
| TVM, solve PMT                        | only the 34th digit moves; every result equals the reference                                                                                                            |
| ∫ 1/x from 1 to 2, default ACC        | only the 34th digit moves; 1 ulp high at RM ←0→ and ⌈x⌉, equal to the reference in the other five                                                                       |
| SOLVE, x² − 2 and x³ − x − 1          | the result is the same 34 digits under every RM; 1 ulp below the reference at RM ←0→ and ⌈x⌉                                                                            |
| TVM, solve i%                         | the result is the same 34 digits under every RM, 0.6259557273970892083170000586410062; the true value rounds to …0626, so it is 1 ulp low at RM ½E, ½↑, ½↓, ←0→ and ⌈x⌉ |
| complex solver `cpxSlvˣᵧ`, x² + 1     | RM ½E, ½↑, ½↓ give 0 − i0.9999999999999999999999999999999999; RM →0← gives −i exactly; **RM ⌈x⌉ and ⌊x⌋ give the other root, +i**                                       |
| complex solver `cpxSlvˣᵧ`, x⁵ − x + 1 | 1 to 2 ulp from the reference under every RM; **RM ⌈x⌉ and ⌊x⌋ give the conjugate root**                                                                                |

- **Division, the functions, TVM PMT and the integrator:** RM reaches the last digit and nothing else. That is one rounding of the result in the chosen mode.
- **SOLVE and the TVM i% solve:** the result is taken from the iteration and is not rounded again, so RM does not reach it.
- **The complex solver:** RM changes more than the last digit. Under RM ⌈x⌉ and ⌊x⌋ it converges to a different root. The mechanism is not established. It is
  recorded as S1 in section 7. Table 1 is master and step 2; since the solver repair every RM gives the same root, 1 ulp from the correctly rounded one.
- **The TVM i% solve** is 1 ulp from the correctly rounded value at the factory setting. Recorded as S2, relaxed under Q4 point 4.

**Advice, agreed by Jaco (Q4), revised 2026-09-27.** Criterion: every result within 1 ulp of the exact value whatever RM is; + − × ÷ of two reals and the
store of a value into a register rounded once, by RM, and so exact. Points 4 and 5 are the revision.

1. **Keep the four contexts fixed at half even. Recommended and agreed.** The working precision of 39, 51 and 75 digits exists to take guard digits into the
   last rounding. Half even is unbiased and it is decNumber's default. The mode is to be named `RM_SOLVERS`, with a comment that keeps it at ½E (section 13).
   A directed mode in working precision pushes every
   intermediate the same way, and the error grows with the number of steps; the complex solver above shows what follows when a mode reaches an iteration.
2. **RM rounds a command's final result, once, when it is written into a register.** That is what `convertRealToReal34ResultRegister` does on master. Every
   operation inside the command, each decNumber add, multiply and divide included, rounds in its working context, half even, even where it writes its output to
   a variable of its own. Iterations (SOLVE, the complex solver, TVM's search, the integrator) take no mode from RM at any step; their result is rounded once, by
   RM, when it is written into X.
3. **Half up for the contexts. Not recommended.** It is biased at every tie, and it is the rule of a display or of money, not of arithmetic.
4. **A result is within 1 ulp of the exact value. Agreed 2026-09-27.** Point 2 rounds a value that point 1 has already rounded: half even at 39 digits in the
   working context, then RM at 34 digits in the store. Where the 39-digit value is exactly a 34-digit step, or exactly half way between two, the store rounds
   that value and not the exact one, and keeps a digit that one rounding of the exact value does not give.
   - **The case**, measured on Display-Rounding `5328d1461` and on the MR 1830 tip `053df902a` alike: √1.000000000000000000000000000000002 is
     1.000000000000000000000000000000000|99999 99999…, the bar after the 34th digit. Half even at 39 digits gives 1.000000000000000000000000000000001|00000.
     With RM set to towards zero, the store then keeps …001. One rounding of the exact value gives …000.
   - **Why it stays within 1 ulp.** decNumber rounds the square root correctly at 39 digits, so the 39-digit value is within half a unit of the 39th digit and
     cannot move past a 34-digit step. The stored result is one of the two 34-digit numbers either side of the exact value.
   - **Why no shared rounder repairs it.** The store receives the 39-digit value, not the side of the exact value it was rounded from, and a function computed
     in several steps does not keep that side either. Correct rounding in every mode needs a method per function: the squares check of Hull and Abrham for the
     square root (`decNumber.c:2841-2855`), Ziv's test with a known error bound for eˣ, ln and the others. That is every function of C47, real and complex, the
     cube root and the cubic solver at 159 digits among them, and the error bound of none of them is known.
   - **The standard.** IEEE 754-2008 requires correct rounding for + − × ÷ and the square root, and recommends it for the other functions without requiring
     it (clauses 5.4.1 and 9.2). decNumber's own eˣ, which the eˣ key of C47 uses, may be 1 ulp in error in rare cases at half even (`decNumber.c:1087-1089`). C47 keeps
     correct rounding for + − × ÷, point 5, and takes the square root with the functions.
   - **The rule.** A result further than 1 ulp from the exact value is a bug. A result 1 ulp from it, on either side, is not.
5. **+ − × ÷ of two reals, and the store, are rounded once. Agreed 2026-09-27.** Each is one decNumber operation at 34 digits in `ctxtReal34`, which MR 1830
   sets from RM (`setRoundingMode`, section 10). One operation rounds once, so the result is the exact value rounded by RM. Table 1a gives the cases, each built
   so that rounding twice lands on another digit; the expected values are Python `decimal` at 200 digits, rounded once and twice.
   - **Display-Rounding up to `abc558ceb`.** RM did not reach the four operations on two reals: `fnSetRoundingMode` set `roundingMode` and left
     `ctxtReal34` at half even (`config.c:772`, `1967`). Measured: 2.0 ÷ 3.0 with RM towards zero gave …667, where 2 ÷ 3 of two integers gives …666. Repaired by
     `2909e3b61`, MR 1830's `e7053b70b` taken onto Display-Rounding, and `2468c4309`, section 15.2. Measured on `eace5c9c4`: 2.0 ÷ 3.0 with RM towards zero gives …666.
   - **One operation only.** A command that chains several 34-digit operations rounds each of them by RM; section 13 gives the question this leaves.

Table 1a. One operation under RM, on the MR 1830 tip `053df902a` and on Display-Rounding before the repair, `5328d1461`, and after it, `eace5c9c4`.

| Case              | RM           | Rounded once, correct | Rounded twice | MR 1830 tip | `5328d1461` | `eace5c9c4` |
|-------------------|--------------|-----------------------|---------------|-------------|-------------|-------------|
| 1.000…001²        | ceiling      | 1.000…003             | 1.000…002     | 1.000…003   | 1.000…002   | 1.000…003   |
| 1.0 ÷ 1.000…001   | ceiling      | 0.999…991             | 0.999…990     | 0.999…991   | 0.999…990   | 0.999…991   |
| 1.0 + 1E-50       | ceiling      | 1.000…001             | 1.000…000     | 1.000…001   | 1.000…000   | 1.000…001   |
| 1.0 − 1E-50       | towards zero | 0.999…999             | 1.000…000     | 0.999…999   | 1.000…000   | 0.999…999   |
| integer 1 + 1E-50 | ceiling      | 1.000…001             | 1.000…000     | 1.000…001   | 1.000…000   | 1.000…000   |
| √1.000…002        | towards zero | 1.000…000             | 1.000…001     | 1.000…001   | 1.000…001   | 1.000…001   |

Integer + real on `eace5c9c4` is rounded twice, 1 ulp from the exact value, which point 4 allows; the MR 1830 tip rounds it once.

Every number written 1.000…d or 0.999…d has 34 digits: 1.000…001 is 1.000000000000000000000000000000001 and 0.999…991 is 0.9999999999999999999999999999999991.

The contexts are half even, not half up: a solver that ignores RM therefore works half even, not half up.

### 3.3 The display

The display rounds its own digit string. `real34ToDisplayString2` expands the value into one decimal digit per byte, `bcd[]`, and each format cuts that string.

Table 2. Display rounding on master.

| Format                                      | Where, `display.c`                      | Rule on master                                                                                                    |
|---------------------------------------------|-----------------------------------------|-------------------------------------------------------------------------------------------------------------------|
| FIX, and SIG with SIG0 clear                | FIX and SIG block, line 1011            | half up: the first dropped digit is 5 or more                                                                     |
| SIG with SIG0 set                           | lines 563 and 565, then 1011            | `roundToSignificantDigits` to n+1 digits **by RM**, then the text is cut; the only display format that follows RM |
| SCI, and FIX, SIG or ALL out of range       | `emitSciDigits`, line 301               | half up                                                                                                           |
| ENG and UNIT, and out of range under ENGOVR | ENG block, line 1210                    | half up; the two digits after the kept one are cleared                                                            |
| ALL                                         | lines 787 and 820                       | a 9 in the first dropped place rounds up first; then half up                                                      |
| HP35 profile                                | line 632, before `bcd[]`                | the value is first rounded to 10 digits half even (`realPlus` in `ctxtReal39`), then the format rule              |
| long integer too wide for the line          | `longIntegerToDisplayString`, line 2641 | half up on the last removed digit of the text                                                                     |
| DMS angle                                   | `angle34ToDisplayString2`, line 1827    | half up on the last shown unit                                                                                    |
| time                                        | `timeToDisplayString`, line 2891        | half up at TDISP 0; truncated at every other TDISP                                                                |

ROUND of a real or a complex (`round.c`, `roundReal`, `roundCplx`) parses `displayValueX`, the text the X line shows, so ROUND takes the display rule of the
current format. RSD and RDP do not; they round the stored value by RM.

The display rule on master was measured with probes on the output of each display function, compared against Python `decimal` at 80 digits: 39686 strings
under FIX, SCI, ENG, SIG with SIG0 set and clear, ALL, long integers, DMS and time. All agree with the rule of Table 1 except DMS (80, bug D1) and time
(truncation, bug D2). The probes ran on `348c34938`, whose rounding code is master's line for line.

### 3.4 All rounding sites, by reason

Table 3. Every rounding site on master, by reason. `sites-master-3244db3bd.tsv` lists all 232. Group B follows RM, group C the display rule (DRM from step 2),
and groups A and D to J are fixed: no setting reaches them.

| Group | Use                                                                                  | Mode                                       | Sites                                                                                                   |
|-------|--------------------------------------------------------------------------------------|--------------------------------------------|---------------------------------------------------------------------------------------------------------|
| A     | Working precision and results formed at 34 digits                                    | HALF_EVEN, `decContextDefault`             | `config.c:1842-1864` (the four contexts), `config.c:1923` (RESET)                                       |
| B     | User rounding, and results stored through `convertRealToReal34ResultRegister`, by RM | `roundingModeTable[roundingMode]`          | RSD, RDP, `roundToSignificantDigits` and its callers, ROUND of time and date, date ± real, prime inputs |
| C     | Display digit cut, and ROUND of a real                                               | half up, hand-coded                        | Table 1; the XFN steps of section 3.5; matrix noise trim `matrix.c:6348`                                |
| D     | Integer part, unit decomposition                                                     | DOWN, by definition                        | IP, FP, IDIV, register and counter operands, h/m/s and d/m/s splits: 94 sites                           |
| E     | Floor and ceiling by definition                                                      | FLOOR, CEILING                             | FLOOR, CEIL, Julian day, distribution quantiles, histogram bins: 42 sites                               |
| F     | Nearest integer of a value known to be an integer                                    | HALF_UP or HALF_EVEN, a tie is not reached | `cpyx.c`, `cubeRoot.c`, `gamma.c`, `log10.c`, `wp34s.c`, `addons.c`, `decomp.c`                         |
| G     | Last shown unit of a time, date or DMS                                               | HALF_UP 4 sites, HALF_EVEN 2               | `display.c:1827,2891`, `dateTime.c:464`, `addons.c:2587`; the timer `timer.c:445,452` is HALF_EVEN      |
| H     | Money, TVM amortisation                                                              | HALF_UP                                    | `tvm.c:1496,1510,1574`                                                                                  |
| I     | ROUNDI                                                                               | HALF_UP                                    | `roundi.c:85`                                                                                           |
| J     | Pixel and label geometry, `float` and `double`                                       | `+ 0.5`                                    | plots, graphs, softmenus                                                                                |

Two numerical routines reach RM through `roundToSignificantDigits`. Both were measured at step 2, whose code is master's here:

- `normal.c:366`, the start value of the normal quantile. The inverse normal at seven probabilities under all seven RM modes moves only in the 34th digit, and all 98
  readings equal an independent 80-digit computation rounded once in that mode. No effect of the start value was seen.
- `tvm.c:1483`, the HP-12C periodic rate, rounded to 10 digits. In HP-12C mode it changes an AMORT result: PV 1E13, PMT −7E10, 7.75 %, 12 payments a year,
  periods 1 to 12 give a balance of 9932640711504.09 at RM ½E, →0← and ⌊x⌋ and 9932640711628.08 at RM ←0→ and ⌈x⌉; ΣINT and ΣPRN move with it. PV 100000 and PMT
  −716.41 show no change. **Reasoned:** the split follows 7.75/1200 = 0.006458333333|33… being cut at the tenth digit or raised. Decided: the HP-12C mode takes a
  fixed mode, section 8.

### 3.5 XFN

XFN keeps X × Y + Z exactly, to 1071 digits. Its rounding on master, measured by `drm_xfn_cov`:

- XRSD n and XRDP n round by RM (`rsd.c:67`, `rdp.c:73`).
- The clip to 1034 digits (`xfn.c:733`), the 1000-digit mantissa (`xfn.c:233`), the SHOW string (`xfn.c:527`) and the plain string written by ⎙XFN, TSV and
  `.d47` (`xfn.c:547`) are fixed half up.
- The XFN view, the X × Y + Z line over the stack on the XFCNS menu, comes from `screen.c` `registerFMA`: it rounds at 75, then 39, then 34 digits, half even at
  each step, whatever RM and DRM are. Rounding three times can land on the wrong digit: a value ending …233 followed by 49999 9 shows …234. Bug X1.

### 3.6 TSV rows and the clipboard

A TSV row (`stackregister_csv_out`, `textfiles.c:71`) and the clipboard text are built by `copyRegisterToClipboardString2`. A real is written as its stored
value with trailing zeros dropped, and a radix mark is added to an integer: under FIX 2, 2.345678 is written 2.345678, and 7080 as a real is written 7.08E+3.
The display format, RM and DRM do not reach it. Measured by `drm_tsv_cov`, 3606 cases, on master and at step 2.

## 4. Step 1: the DRM user interface

Step 1 is commit `7ea28cdeb`. It is in step 2 unchanged, and in `ae75880a9` merged into FIN-12C-RM-import. Nothing in it changes a displayed digit.

### 4.1 What the user gets

- **The setting.** `displayRoundingMode`, `c47.c:163`, a code 0 to 6 with the meanings of the RM table. It resets to `DRM_DFLT`, `RM_HALF_UP` (`defines.h:1721`).
- **DRMODE**, the DRM menu. It contains the seven RM keys themselves (items 1317 to 1323). A key sets DRM while DRMODE is the current menu and RM otherwise
  (`displayRoundActive()`, `config.c:727`). Measured on both builds: F1 to F6 set 0, 1, 2, 3, 4, 6 and f F6 sets 5, in DRMODE into DRM and in RMODE into RM; the
  other mode is left as it was.
- **RMODES**, a menu on MODE page 2, f F5. Its F1 opens DRMODE and its F2 opens RMODE.
- **Commands.** `DRM` sets DRM from X (item 1336), `DRM#` returns it (item 1337), the pair of `RM` and `RM#`. `DRM` refuses 7, −1 and a string, and takes 2.5
  and 2.7 as 2: the fraction is cut, as `RM` does. `RM` typed with DRMODE open sets RM (`config.c:783`); the getters and setters from X do not depend on the menu.
- **The message.** A DRMODE key, `DRM` and `DRM#` show the same text as the matching RM route, for example "←0→: round away from zero", with the value on the
  right after `DRM` and `DRM#`. The captures of the DRM and RM routes are byte identical, so the message does not state which mode was set. TIs 153 and 154
  (`defines.h:1972-1973`) against RM's 149 and 150.
- **Where it shows.** INFO has `DRM₁` and `DRM#` beside `RM₀` and `RM#`. The status screen has a line `DRM=` under `RM=`.
- **Kept.** DRM ⌈x⌉ with RM ½↓ survives SAVEST and LOADST, STOCFG and RCLCFG, and OFF with a restart. RESET gives RM ½E and DRM ½↑. A state file or `backup.cfg`
  without the DRM line, and a configuration register stored before DRM existed, give DRM ½↑. A DRM of 9 in any of them is replaced by 1.
- **Programs.** `5 DRM DRM#` and `3 RM RM#` as program steps run and return 5 and 3. The seven RM keys are not programmable: keyed in PEM they record nothing,
  and a program that contains one stops with "Non-programmable command, please remove" (bug 5).

### 4.2 How step 1 is built, line numbers of step 2 (`5774eeb30`)

| File                                            | Lines                             | What                                                                                                         |
|-------------------------------------------------|-----------------------------------|--------------------------------------------------------------------------------------------------------------|
| `c47.c`, `c47.h`                                | 163, 422                          | the variable                                                                                                 |
| `defines.h`                                     | 1721, 1972-1973                   | `DRM_DFLT`; the two TIs                                                                                      |
| `items.h`, `items.c`                            | 1335 to 1337; menus 3156, 3157    | `DRM` menu opener, `DRM`, `DRM#`; `MNU_DRM` (DRMODE), `MNU_RNDMODES` (RMODES)                                |
| `items.c`                                       | rows 1317 to 1323                 | the seven RM keys: `CAT_NONE`, `PTP_DISABLED`                                                                |
| `config.c`, `config.h`                          | 727 to 755, 765, 783, 1676        | `displayRoundActive`, getter, setter, menu opener; the DRM branch of `fnSetRoundingMode`; `RM` from X; reset |
| `softmenus.c`                                   | `menu_DRM`, `menu_RNDMODES`, 2776 | the menus and the key label                                                                                  |
| `radioButtonCatalog.c`                          | 425, 608                          | the Radio button selection of DRMODE and RMODE; the value on `DRM`                                           |
| `screen.c`                                      | 3592, 4298, 5336                  | the message                                                                                                  |
| `flagBrowser.c`                                 | 226                               | the status line                                                                                              |
| `saveRestoreBackup.c`, `saveRestoreCalcState.c` | 340, 1046-1049; 1288, 2822-2824   | `backup.cfg` and the state file, by name, range checked                                                      |
| `typeDefinitions.h`, `store.c`, `recall.c`      | 377; 437; 311-313                 | the configuration register, stored exclusive-or `DRM_DFLT`, so an older register recalls as the default      |

### 4.3 Step 1 in FIN-12C-RM-import, `ae75880a9`

**The branches.** FIN-12C is the financial package branch (`b51a749e6`). FIN-12C-RM-import is a branch off it that takes master's rounding-mode work, step 1
included (`ae75880a9`). FIN-12C itself does not have step 1. FIN-12C-RM-import imports step 1 and is not yet adjusted to it.

**The FIN-12C design.** One financial mode, FRM (`finRndMode`, default `FIN_RND_DFLT`, half up), overrides the global RM while a FIN menu is open. Once the
branch is adjusted, FRM overrides DRM as well. On `ae75880a9` the first half is built and the second is not:

- `finFormatCheck` (`fin12c.c:390`) runs when a FIN menu enters or leaves the first three menu slots. On entry it saves the display format, the digit count and
  RM (`finFmtSavedRound`), sets the FIN format, and sets `roundingMode` to FRM (`finRoundOutput`). On leaving it puts the three back.
- `fnSetRoundingMode` (`config.c:760`) sends a mode key to DRM while DRMODE is the current menu, else to FRM while a FIN menu is open, else to RM.
- `finRoundPack` keeps FRM in bits 0 to 2 and the saved RM in bits 8 to 10 for `backup.cfg`.
- DRM is neither saved, set nor restored by any of it.

**Measured on `ae75880a9`.** With TVM open, `RM#` returns FRM, and `3 RM` sets FRM to 3 and leaves RM; after EXITALL, `RM#` returns RM again. Every step 1 reading
of section 4.1 is the same on `ae75880a9` and `5774eeb30`.

**The merge rule, from Jaco.** Master is the master. Where the branches clashed, master's function was kept and FIN-12C's deleted, and FIN-12C code uses
master's helpers. `RB_RM` takes DRM while DRMODE is open, then FRM while a FIN menu is open, then RM.

## 5. Step 2: the display rounds by DRM, `5774eeb30`

### 5.1 The change

- `roundUpDrm(d, kept, last, sign, zero)`, `display.c:298`, returns true when the kept digit goes up by one under DRM. It takes the first dropped digit, whether
  any later dropped digit is non-zero, the parity of the kept digit and the sign, and applies the rule of the RM table in section 3.1. `zero` is 0 for `bcd[]`
  and `'0'` for text; a byte that is not a digit is skipped.
- `roundBcdAt(bcd, d, last, sign)`, `display.c:330`, rounds `bcd[]` at `d`: a digit that reaches 10 becomes 0 and adds one on its left. It returns the index of
  the leftmost digit changed.

Table 3. The display at step 2.

| Format                       | Line, step 2 | Master line | Rule at step 2                                                                                    |
|------------------------------|--------------|-------------|---------------------------------------------------------------------------------------------------|
| SCI, and out of range        | 354          | 301         | `roundBcdAt` by DRM                                                                               |
| ALL, the final 9s            | 838          | 787         | by DRM; every dropped digit is cleared, so a directed mode cannot round the same digit twice      |
| ALL, fixed                   | 865          | 820         | by DRM                                                                                            |
| FIX, and SIG with SIG0 clear | 1049         | 1011        | by DRM                                                                                            |
| ENG and UNIT                 | 1241         | 1210        | by DRM; the two digits after the kept one are cleared                                             |
| SIG with SIG0 set            | 610 to 613   | 563         | `roundingMode` is set to DRM around `roundToSignificantDigits` and put back: one rounding, by DRM |
| long integer text            | 2664         | 2641        | `roundUpDrm` on the text                                                                          |
| HP35 profile                 | 682          | 632         | unchanged: 10 digits half even first (bug H1), then DRM                                           |
| DMS angle, time              | 1852, 2914   | 1827, 2891  | unchanged, their own rules; MR 1830 changes the lines beside both                                 |

The digits ALL and FIX cut off stay in the scan: `digitsToTruncate` starts at 0 and `emitSciDigits` receives `lastDigit + digitsToTruncate`. RSD, RDP, XRSD and
XRDP are not changed and round by RM.

### 5.2 What DRM reaches, and the status of each

*OK* means correct at step 2, by DRM or by the rule the channel keeps by design. A bug id means the channel keeps a fault of section 7.

| Channel                                                   | Rounds by                                               | Status                             |
|-----------------------------------------------------------|---------------------------------------------------------|------------------------------------|
| X, Y, Z and T lines, a real                               | DRM                                                     | OK                                 |
| X line, a complex, rectangular, and too wide for the line | DRM, each part                                          | OK                                 |
| ROUND of a real, a complex or a matrix element            | DRM, through the displayed text                         | OK; the SCI route of a complex: F1 |
| ROUND of a polar complex                                  | DRM                                                     | F2                                 |
| UNIT, decimal and binary prefixes; grouping; comma radix  | DRM                                                     | OK; ROUND under UNIT: F5, F6       |
| the printer, X and all registers                          | DRM                                                     | OK                                 |
| the graph corner label                                    | DRM                                                     | OK                                 |
| matrix editor cells                                       | DRM                                                     | M1 under CEIL and FLOOR            |
| long integer with an exponent on the X line               | half even at 75 and at 48 digits, then DRM to 16 digits | B3                                 |
| long integer added to a string                            | DRM on the text                                         | B1, B2                             |
| HP35 profile                                              | 10 digits half even, then DRM                           | H1                                 |
| FRACT, and ROUND under it                                 | the fraction the display finds; DRM does not reach it   | OK by design; F3, F4               |
| DMS angle                                                 | half up on the last unit; DRM does not reach it         | D1; ROUND of an angle: F7          |
| time                                                      | truncation, half up at TDISP 0; DRM does not reach it   | D2; ROUND at TDISP: T1             |
| TSV row and clipboard                                     | the stored value; DRM and RM do not reach it            | OK by design                       |
| XFN view                                                  | half even at 75, 39 and 34 digits                       | X1                                 |
| XFN SHOW string, plain string, ⎙XFN                       | fixed half up                                           | X2                                 |
| arithmetic, RSD, RDP, XRSD, XRDP                          | RM, section 3.2                                         | OK by design                       |

### 5.3 Size

DM42 flash 690040 bytes before step 2 and 690008 after, on the same scratch tree, `make` of the DM42 image. The linker notes are the same on both sides.

## 6. Testing

### 6.1 How the tests are built

**The control case is master.** The 17 DRM corpus files were run first on master `3244db3bd`, which has no DRM. The suite on master was given a port: the DRM
cases at DRM ½↑ run, the others are skipped, and the check keys the corpus uses (the stored text, each stack line, the printer bytes, the TSV row, the matrix
editor cell) report what master shows. DRM ½↑ is half up, master's display rule, so master must give every case correct except where it rounds by RM.

**The expected values are independent.** No value was taken from a build. A generator in `support/expected/` computes each expected display with Python `decimal` at 80
digits, from the format, the digit count and the mode. The key `RXT` compares the stored text, so FIX 3 of 234.5674 must be exactly `234.567`: the digits and
their count, not only the rounding.

**The later commits are tested against the same cases.** Step 2 must give every case correct under all seven DRM modes. Because master gives the DRM ½↑ cases correct,
the step 2 run proves that the new rounding does not change what master shows at the factory setting, digits and digit count alike, and that each
other mode rounds once in its own direction.

**Bugs are commented cases.** A fault found in master is not fixed in this commit. Its correct result is written into the corpus as commented cases carrying
the bug id of section 7 (F1 to F7, H1, D1, T1, X1, X2, B1 to B3, M1). The commit that fixes a bug makes its cases active, and the suite then proves the fix.

**Every file can fail.** Each file was run against a build with one rounding rule broken on purpose. The break was undone and the source compared byte for
byte before the next.

### 6.2 What is varied

| Dimension          | Values                                                                                                                                          |
|--------------------|-------------------------------------------------------------------------------------------------------------------------------------------------|
| DRM                | 0 to 6                                                                                                                                          |
| RM                 | 0 in the display files; varied in the XFN, time and TSV files                                                                                   |
| Formats            | FIX 0 2 6 10; SCI 2 6 10; ENG 2 6 10; SIG 2 6 10 with SIG0 set and with SIG0 clear; ALL 3; UNIT 0 2 3 5; FRACT; HP35 profile; TDISP 0 to 5; DMS |
| ENGOVR             | set and clear, on FIX and on SIG with SIG0 set and clear                                                                                        |
| Magnitude          | exponents −30 to 30; the decades where the line width cuts the digits; long integers of 20 to 400 digits                                        |
| Where the cut is   | after digit 3, 7, 11, where FIX puts it (up to 16), and at the end of the line                                                                  |
| Dropped digits     | the digits of π, an exact tie, the tie plus and minus one unit in the 34th digit, a tie on the other parity, all nines                          |
| Sign               | every value positive and negative                                                                                                               |
| Grouping and radix | GAP 0 2 3 4, IPGRP1 1 and 5, the comma radix, left separator NONE for long integers                                                             |

### 6.3 Results per channel

Cases are the `Out:` lines of the file, setup lines included. *Master* is *correct / run* at DRM ½↑ with the file's RM ½E; *RM ½↑* is the same run with RM ½↑
in the header. *Fault* is the number of cases that failed on the broken build.

| Channel                                          | File               | Cases | Master        | RM ½↑         | Step 2                    | Fault injected: failures                                           |
|--------------------------------------------------|--------------------|-------|---------------|---------------|---------------------------|--------------------------------------------------------------------|
| X line, real, and ROUND of it                    | `drm_round_cov`    | 18986 | 2606 / 2714   | 2714 / 2714   | all correct               | half-even parity inverted: 1032                                    |
| X line, ALL cut by the line width                | `drm_all_cov`      | 702   | 102 / 102     | 102 / 102     | all correct               | parity: 40                                                         |
| X line, grouping and comma radix                 | `drm_group_cov`    | 3931  | 517 / 571     | 571 / 571     | all correct               | parity: 116                                                        |
| X line, HP35 profile                             | `drm_hp35_cov`     | 667   | 101 / 103     | 103 / 103     | all correct               | parity: 64; HP35 step half up: 16                                  |
| X line, UNIT, decimal prefixes                   | `drm_unit_cov`     | 734   | 104 / 104     | 104 / 104     | all correct               | parity: 48                                                         |
| X line, UNIT, binary prefixes                    | `drm_unit2_cov`    | 1178  | 170 / 170     | 170 / 170     | all correct               | parity: 78                                                         |
| X line, FRACT: DRM must not reach it             | `drm_fract_cov`    | 342   | 54 / 54       | 54 / 54       | all correct               | fraction pick inverted: 63                                         |
| Y, Z and T lines, X as control                   | `drm_stack_cov`    | 4705  | 649 / 673     | 673 / 673     | all correct               | parity: 264                                                        |
| Complex X, both parts                            | `drm_cplx_cov`     | 1850  | 250 / 266     | 266 / 266     | all correct               | parity: 180                                                        |
| Complex X too wide for the line                  | `drm_cplxw_cov`    | 3444  | 456 / 492     | 492 / 492     | all correct               | parity: 320                                                        |
| Matrix elements through ROUND                    | `drm_matrix_cov`   | 226   | 28 / 34       | 34 / 34       | all correct               | parity: 26                                                         |
| Matrix editor cells                              | `drm_medit_cov`    | 7426  | 1055 / 1085   | 1085 / 1085   | all correct               | DRM forced to 1 around the cell: 2767                              |
| Long integer: X line and added to a string       | `drm_longint_cov`  | 7661  | 1097 / 1097   | 1097 / 1097   | all correct               | 48-digit step at 40: 80; sign inverted: 448                        |
| DMS and time: their own rules, not DRM           | `drm_dms_time_cov` | 830   | 84 / 84       | 84 / 84       | all correct               | DMS half even and time half up: 273; DMS half down: 217            |
| Printer: X and all registers                     | `drm_print_cov`    | 1513  | 211 / 217     | 217 / 217     | all correct               | parity: 90                                                         |
| TSV row and clipboard: DRM and RM must not reach | `drm_tsv_cov`      | 3606  | 516 / 516     | 516 / 516     | all correct               | the stored value copied instead of reduced: 1785                   |
| XFN: XRSD, XRDP, view, SHOW, plain string, print | `drm_xfn_cov`      | 8361  | 6657 / 6657   | 6657 / 6657   | all correct               | rsd.c half up: 1344; rdp.c half up: 832; fixed steps and view: 378 |
| Graph corner label                               | `graphs_cov`       | 1     | not run       | not run       | all correct               | not injected; the case sets DRM ½E and keeps its original hash     |
| **Total, the 17 DRM files**                      |                    | 66162 | 14657 / 14939 | 14939 / 14939 | 79999 / 79999 whole suite |                                                                    |

**The 282 cases master gets wrong** are the difference between the *Master* column and its total, 14939 run and 14657 correct. They are in nine files:

| File             | Master, wrong | What they are                                      |
|------------------|---------------|----------------------------------------------------|
| `drm_round_cov`  | 108           | SIG with SIG0 set at a tie, X line                 |
| `drm_group_cov`  | 54            | the same, under other grouping and the comma radix |
| `drm_cplxw_cov`  | 36            | the same, a complex part too wide for the line     |
| `drm_medit_cov`  | 30            | the same, a matrix editor cell                     |
| `drm_stack_cov`  | 24            | the same, on the Y, Z and T lines                  |
| `drm_cplx_cov`   | 16            | the same, a complex part                           |
| `drm_matrix_cov` | 6             | the same, a matrix element                         |
| `drm_print_cov`  | 6             | the same, printed                                  |
| `drm_hp35_cov`   | 2             | the same, in the HP35 profile                      |
| **Total**        | **282**       |                                                    |

Every one is SIG with SIG0 set at a tie. Master rounds that format by RM, and the file headers set RM ½E, half even; the corpus asserts DRM ½↑, half up. Each case
was recomputed with that one change and agrees digit for digit with what master shows (`support/master-control/rev1_explain.py`). The *RM ½↑* column is the control: with RM ½↑
in the headers master gives all 14939 correct.

**Step 2**, `make test` on `5774eeb30` in a scratch copy: 79999 of 79999 correct, 0 compiler warnings.

### 6.4 Probes beside the suite

| What                                                                       | Compared | Result                                                       |
|----------------------------------------------------------------------------|----------|--------------------------------------------------------------|
| Master's display rule against Python `decimal` (section 3.3)               | 39686    | agree, except DMS 80 (bug D1) and time (bug D2)              |
| Step 2 at DRM ½↑ against the build before it, every display string         | 29518    | 63 differ, every one SIG with SIG0 set at a tie, as intended |
| Step 2, all seven DRM modes, FIX SCI ENG SIG ALL, against Python `decimal` | 263074   | 0 disagree                                                   |
| Step 2, all seven DRM modes, long integer text of 20 to 400 digits         | 11900    | 249 disagree, all bug B2                                     |

### 6.5 Not tested

| Not tested                                                    | Rounds by DRM | Plan                                                 |
|---------------------------------------------------------------|---------------|------------------------------------------------------|
| the X line of a polar complex, beyond the F2 ROUND cases      | yes           | none: 77 F2 cases in five units are active           |
| matrix editor cells over 15 digits, the editor's cut          | yes           | cases in the next commit                             |
| a 2 by 3 matrix at n = 10, which falls to SCI 3 under M.ALL   | yes, as SCI   | cases in the next commit                             |
| integer matrices, shown in FIX 0                              | no: integers  | none needed                                          |
| SHOW of a real, all 34 digits                                 | no: no cut    | none needed                                          |
| statistics plot labels and graph axes other than `graphs_cov` | not examined  | measured before the next commit, cases if they round |

## 7. Bugs to fix in the next commit

### 7.1 The rule: one rounding of the exact value

A result is correct when it equals the exact value rounded once, in the mode in force, at the digit that is kept. Rounding it first at one digit and then again
at a shorter one is not the same operation and gives wrong digits:

- **It can make a tie that was not there.** 0.2449 rounded half up at three places is 0.245, and 0.245 at two places is 0.25. One rounding gives 0.24.
- **It can turn a value next to a tie into a tie.** 0.2450001 rounded at four places is 0.2450, an exact tie, and half even at two places then gives 0.24.
  One rounding gives 0.25, because the value is above the tie.
- **Truncating first is the same fault.** Digits cut off before the rounding can never raise the kept digit, so every mode that looks past the first dropped
  digit (half down, half even at a tie, up, ceiling, floor) is decided on a value that is not the one the calculator contains.

The accuracy margin is 34 digits and a displayed digit is a result. Every route that rounds the same value at two different digits before it reaches the user
is a bug and is repaired, whatever the size of the error it makes.

Table 7a. The nine routes in master that round twice at different digits. The last column counts the commented bug cases whose correct result, one rounding,
differs from what step 2 shows: 120 of 336 means 336 cases were written for X1 and in 120 of them the two roundings land on a different digit from one.

| Id  | Route                                              | First rounding                                         | Then                              | Commented cases wrong at step 2, of those written |
|-----|----------------------------------------------------|--------------------------------------------------------|-----------------------------------|---------------------------------------------------|
| X1  | the XFN view                                       | half even at 75 digits, then at 39                     | half even at 34                   | 120 of 336 cases wrong                            |
| X2  | the XFN SHOW string and plain string               | to the context of the string, half up                  | at the shown digit, half up       | 12 of 12 cases wrong                              |
| X3  | XFN with a long integer Y of more than 1000 digits | half up to 1000 digits (reasoned)                      | the product, then the shown digit | no cases yet; measured by keys                    |
| B3  | a long integer with an exponent on the X line      | half even at 75 digits, then at 48                     | DRM at 16 digits                  | 560 of 560 cases wrong                            |
| B4  | a long integer on the X line with flag dℤ.0 set    | half even at 34 digits                                 | DRM at the shown digit            | no cases yet; measured                            |
| B5  | UNIT with binary prefixes, 1024 and up             | half even at 34 digits after the (1000/1024)^k scaling | DRM at the shown digit            | 20 of 84 cases wrong                              |
| B2  | a long integer added to a string                   | truncated by a power of ten                            | DRM on the text                   | 50 of 50 cases wrong                              |
| D1  | a DMS angle                                        | to 34 digits in the D.MS conversion                    | half up at the shown unit         | 7 of 7 cases wrong; 80 of 395 probe strings       |
| H1  | the HP35 profile                                   | half even at 10 digits                                 | DRM at the shown digit            | 16 of 32 cases wrong                              |

**H1, decided (Q5).** When fewer than 10 digits are shown, the HP35 profile rounds the exact value once, at the shown digit, in DRM, and the 10-digit step is not
applied first. The 10-digit value is what the profile shows when 10 digits are shown; its tie is decided half away from zero.

X3 was found by the keyboard reproduction and B4 by the repair, after the corpus was written. The next commits repair all nine and make their cases active.

### 7.2 The bug list

This commit reproduces master's behaviour. Every bug below is kept. Where a correct result is defined it is in the corpus as commented cases stating it; the
next commit fixes the code, makes the cases active and runs the suite. *Origin* is the first build that has the fault. *Cases* is the commented cases and how
many fail at step 2 when made active; *master* is how many of the DRM ½↑ ones fail on master with the same value.

| Id  | Origin | Bug                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | Where                                                            | Cases: step 2              | Master                                      |
|-----|--------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------|----------------------------|---------------------------------------------|
| F1  | master | **SOLVED** in the ROUND repair: `emitSciDigits` appends to `displayValueX`; 364 active cases, 336 complex and 28 complex matrix. ROUND of a complex on the SCI route puts NaN in the imaginary part                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | the SCI route of a complex part, `display.c`; line not re-read   | 56 of 56                   | 8 of 8                                      |
| F2  | master | **SOLVED** in the ROUND repair: the angle is written into `displayValueX` once and converted from the unit of the register; 77 active cases in degrees, D.MS, radians, grads and multiples of pi. ROUND of a polar complex gives NaN                                                                                                                                                                                                                                                                                                                                                                                                                                                          | the polar complex route, `display.c`; line not re-read           | 7 of 7                     | 1 of 1                                      |
| F3  | master | **SOLVED** in the ROUND repair: the numerator is taken after the minus sign; with F4, 224 new active cases, 196 of them failing before the fix. ROUND under FRACT of a negative value comes back positive                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | `round.c:142-145`                                                | 16 of 16                   | 16 of 16                                    |
| F4  | master | **SOLVED** in the ROUND repair: a text without an integer part is taken as n/d; cases with F3. ROUND under FRACT with PROPFR set gives NaN below 1                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | `round.c:129`                                                    | 7 of 7                     | 1 of 1                                      |
| F5  | master | **SOLVED** in the ROUND repair: the SI power of ten is written into `displayValueX`, and a binary prefix is multiplied into the mantissa; with F6, 1284 new active cases in `drm_unit_cov` and 56 in `drm_unit2_cov`. ROUND under UNIT drops the power of ten of the prefix: 12345.678 gives 12.35                                                                                                                                                                                                                                                                                                                                                                                            | `addons.c:2170-2176`                                             | 58 of 58                   | 34 of 34                                    |
| F6  | master | **SOLVED** in the ROUND repair: the exponent follows an e; cases with F5. ROUND under UNIT beyond the prefixes gives a wrong value or NaN                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | `addons.c:2197`                                                  | 36 of 36                   | 36 of 36                                    |
| F7  | master | **SOLVED** in the ROUND repair: the angle the line shows is written into `displayValueX` in degrees, rounded once under RM; 70 active cases, all seven RM modes. ROUND of a DMS angle keeps whole degrees                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | the DMS route of ROUND; line not re-read                         | 1 of 1                     | 1 of 1                                      |
| H1  | master | **SOLVED** in the double-rounding repair. **Double rounding, 7.1.** HP35 profile: the 10-digit first step rounds half even. Decided: half away from zero                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | `display.c:679-682` (master 629-632)                             | 16 of 32                   | 4 of 8                                      |
| D1  | master | **SOLVED** on `0cb152c87` by the cherry-pick of MR 1830's `f257ca256`. **Double rounding, 7.1.** A DMS angle keyed at a seconds tie, 0°0′29.995″, is stored below it and shows 30.00″: the D.MS conversion rounds to 34 digits, then the display rounds half up. Correct: 29.99″                                                                                                                                                                                                                                                                                                                                                                                                              | `display.c`, `real34FromDegToDms` then line 1852                 | 7 of 7                     | 1 of 1                                      |
| D2  | master | **SOLVED** in the time repair: at TDISP 3 to 5 the time line rounds its last shown unit half up and ROUND stores the same, whatever RM and DRM are; 135 cases changed, measured by keys and in the suite. The time line truncates at TDISP 1 to 5, while ROUND of a time rounds by RM                                                                                                                                                                                                                                                                                                                                                                                                         | `display.c:2914`, `round.c:75`                                   | no cases                   |                                             |
| T1  | master | **SOLVED** in the time repair: `roundTime` multiplies by a 60 of exponent 0; 192 cases at TDISP 1 and 2. ROUND at TDISP 2 stores 45240 as `4.524E+4`: `const34_60` is `6E+1` at run time, because `generateConstant34` reduces every constant (`generateConstants.c:123`), and `round.c:66` multiplies by it. The value is right, the stored form is not                                                                                                                                                                                                                                                                                                                                      | `round.c:66`                                                     | 8 of 8                     | 8 of 8                                      |
| X1  | master | **SOLVED** in the double-rounding repair: the view rounds once by DRM, and a long integer Y is converted in full. **Double rounding, 7.1.** The XFN view rounds half even at 75, 39 and 34 digits, whatever RM and DRM are, and can land on the wrong digit. Decided: one rounding of the exact value, by DRM                                                                                                                                                                                                                                                                                                                                                                                 | `screen.c`, `registerFMA`                                        | 120 of 336                 | 120 of 336                                  |
| X2  | master | **SOLVED** in the double-rounding repair. **Double rounding, 7.1.** The SHOW string and the plain string round twice when X × Y has more digits than their context                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | `xfn.c:527`, `547`                                               | 12 of 12                   | 8 of 8                                      |
| X3  | master | **SOLVED** in the double-rounding repair. **Double rounding, 7.1.** XFN takes a long integer Y wider than its string at the string's width, so Y is rounded before the product: for Y = 10¹⁰⁰⁰ + 4, X = 3E-1000 and Z = 0 the string shows `3.`; with one rounding it ends …001, measured on the fix build                                                                                                                                                                                                                                                                                                                                                                                    | `xfn.c`, `readThreeRegisters`                                    | 256 new cases, in the fix  | measured by keys and in the suite on step 2 |
| B1  | master | **SOLVED** in the double-rounding repair. Long integer, left separator NONE: the cut writes a NUL over a dropped digit. Master then rounds on the wrong digit; step 2 skips the NUL and every digit after it, so the kept digits are never rounded. Seen where a long integer is added to a string                                                                                                                                                                                                                                                                                                                                                                                            | `longIntegerToDisplayString`, the cut                            | 704 of 704                 | 148 of 148                                  |
| B2  | master | **SOLVED** in the double-rounding repair. **Double rounding, 7.1.** Long integer: divided by powers of ten with truncation before its text is made, so dropped digits past the text never reach the rounding. Shows under DRM other than ½↑                                                                                                                                                                                                                                                                                                                                                                                                                                                   | `longIntegerToDisplayString`, `exponentShift`                    | 50 of 50                   | no DRM ½↑ case                              |
| B3  | master | **SOLVED** in the double-rounding repair. **Double rounding, 7.1.** Long integer with an exponent on the X line: rounded half even at 75 and at 48 digits before DRM. The 48-digit step makes or breaks a tie; all nines past digit 48 show `1.` where one rounding shows `1.000000000000000`                                                                                                                                                                                                                                                                                                                                                                                                 | `display.c`, long integer route of the X line                    | 560 of 560                 | 112 of 112                                  |
| B4  | master | **SOLVED** in the double-rounding repair. **Double rounding, 7.1.** With flag dℤ.0 set, a long integer on the X line goes through the real route at 34 digits, half even, then DRM: 3141592653589793 4 999… shows …794 where one rounding shows …793. The UNIT 2¹⁰ route uses the same branch                                                                                                                                                                                                                                                                                                                                                                                                 | `display.c`, the dℤ.0 branch of the long integer route           | 2156 new cases, in the fix | measured on step 2 and on the fix build     |
| B5  | master | **SOLVED** in the UNIT repair: the scaled value is taken to 34 digits by 05UP, so the display rounds it once; 84 new cases in `drm_unit2_cov`, 20 of them failing before the fix. By keys, 2305843873904792892344.714064717414 under UNIT 13 showed `1.953 125 732 421 9 Zi`; the exact scaled value is 1.9531257324218499…, shown `…421 8 Zi` after the fix. **Double rounding, 7.1.** UNIT with binary prefixes, 1024 and up: the value scaled by (1000/1024)^k is rounded to 34 digits half even before the DRM rounding. A shown boundary with at least 3k zeros after it on the 34-digit grid is reached only by an exact scaled value, so only 1024⁷ with UNIT 13 to 15 shows the fault | `display.c`, `real34ToDisplayString2`, the UNIT 2¹⁰ scaling      | 84 new cases, in the fix   | measured by keys before and after the fix   |
| A1  | master | Closing number entry holding a long integer of 1017 digits or more ends the simulator with SIGABRT: ENTER, CLRMOD or EXIT after 1017 to 1020 keyed digits. 1016 digits close normally, and entry takes no more than 1020. The HP35 profile is not the cause: its key closes the entry. Same on master `103464c38`. Not traced. Not rounding. For another branch                                                                                                                                                                                                                                                                                                                               | `closeNim`, the long integer route; not traced                   | no cases                   | measured in t47 on master and on the branch |
| M1  | master | **SOLVED** in the ROUND repair: each element is measured with its sign, its minus sign counted as the front space; 169 active cases, 45 of them failing before the fix. The matrix editor sizes a column from the magnitude of its elements. Under CEIL or FLOOR a negative element rounds the other way and the cell loses digits: SCI 2 of −0.9995 under CEIL shows −0.9. Shows under DRM ⌈x⌉ and ⌊x⌋                                                                                                                                                                                                                                                                                       | `getRealMatrixColumnWidths`                                      | 45 of 169                  | no DRM ½↑ case                              |
| C1  | master | **SOLVED**: the comment states the switch measured with SIG 3: with ENGOVR 0.012 30 is the last plain form and 0.00123 goes to SCI; without it 0.001 230 and 0.000123. Comment only. The SIG switch comment gives ".001" with ENGOVR and ".0001" without; the code switches one zero earlier in both                                                                                                                                                                                                                                                                                                                                                                                          | `display.c`, `real34ToDisplayString2`, the `DF_SF` exponent test | no cases                   |                                             |
| 4   | master | **SOLVED** in the restore repair: each of the three restores sets an RM above 6 to 0, measured by all three routes, RM# 9 before and 0 after. A restored RM is not range checked, through `backup.cfg`, a state file and RCLCFG. At RM 9, `RM#` raises the firmware bug screen "rounding mode 9 is not defined" and 1 ÷ 3 gives …334. Decided: a restored RM above 6 is set to its default, 0, as DRM above 6 is set to 1                                                                                                                                                                                                                                                                     | `saveRestoreBackup.c`, `saveRestoreCalcState.c`, `recall.c`      | no cases                   |                                             |
| S1  | master | **PARTLY SOLVED**: the iteration and the conjugate check run at half even and the results are stored by RM, so every RM gives the same root, measured on x² + 1 and x⁵ − x + 1; open: the root is 1 ulp from the correctly rounded one under every RM, because the formula is evaluated at 34 digits. The complex solver `cpxSlvˣᵧ` depends on RM beyond the last digit: under RM ⌈x⌉ and ⌊x⌋ it converges to the conjugate root, and its results are 1 to 2 ulp from the correctly rounded root under every RM. Cause not established                                                                                                                                                        | `graph.c:2123`, `complexSolver`                                  | no cases                   | measured on step 2                          |
| S2  | master | **RELAXED** under Q4 point 4: 1 ulp is within the rule. The Newton refinement of the solver repair is removed, and `tvm.c` is as before it; I%/a and i% are the solver's own. Measured without it: the 14 I%/a cases of `rm_tvm_cov` agree with the correctly rounded rate and 7 of its 14 i% cases are 1 ulp from it, so `rm_tvm_cov` is removed. The TVM i% solve returns 0.6259557273970892083170000586410062; the true value rounds to …0626 at the factory setting                                                                                                                                                                                                                       | `tvm.c`, the i% search                                           | no cases                   | measured on step 2                          |
| 5   | step 1 | **NOT A BUG**, decided by Jaco: programmability of the seven mode keys is removed, for the reasons at bug 8, and nothing may allow such a step. The stop is right; the listing names the step to remove (bug 6). A program holding one of the seven RM key steps stops with "Non-programmable command, please remove"; such a step could be keyed only on the builds of 2026-09-20 to 2026-09-22                                                                                                                                                                                                                                                                                              | `items.c` rows 1317 to 1323, `PTP_DISABLED`                      | no cases                   |                                             |
| 6   | master | **SOLVED** in the restore repair: the step is listed by its name, `½E`, measured in PRGM and in an XPORTP export. The listing of a non-programmable step repeats the text before it: in PRGM the step number, in an export the line of the step before                                                                                                                                                                                                                                                                                                                                                                                                                                        | `decode.c`, `case PTP_DISABLED`                                  | no cases                   |                                             |
| 7   | master | **NOT A BUG**, decided by Jaco: RMODES has no use in PEM, so what its empty key does there needs no change. In PEM an empty softkey inserts NOP                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | the PEM softkey route                                            | no cases                   |                                             |
| 8   | step 1 | **NOT A BUG**, decided by Jaco: the seven mode keys are not programmable. They set RM only, they cannot set DRM or FRM, and fourteen more keys are not wanted; a program sets the modes with DRM, DRM#, RM and RM#. So the two RMODES keys doing nothing in PEM is right. In PEM the two keys of RMODES do nothing, so DRMODE and RMODE cannot be reached by key there                                                                                                                                                                                                                                                                                                                        | `ITM_DRM`, the RM menu item                                      | no cases                   |                                             |
| 7a  | master | **SOLVED** in the key repair: a key that inserts no step leaves the cursor where it was. In PEM with the cursor on step 0000, a key that cannot be programmed, such as CFLG or RM, inserts nothing and moves the cursor to step 0001                                                                                                                                                                                                                                                                                                                                                                                                                                                          | `manage.c`, `addStepInProgram`                                   | no cases                   | measured by keys before and after the fix   |

Cases that do not fail at step 2 state the result the fix must give, but cannot show the fault:

| Id  | Do not fail | Why                                                                                                              |
|-----|-------------|------------------------------------------------------------------------------------------------------------------|
| H1  | 16          | measured: all are `…35` inputs; **reasoned**: half even and half away from zero agree when the kept digit is odd |
| X1  | 216         | **reasoned**: rounding three times lands on the same digit as rounding once                                      |
| M1  | 124         | **reasoned**: the text of the magnitude is not narrower, so the cell is right                                    |

## 8. Decisions recorded

| Decision, Jaco                                                                                                                                                                                                                                               | Where it applies              |
|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------|
| DRM is a setting of its own; the DRMODE menu shares the seven RM keys                                                                                                                                                                                        | step 1                        |
| The getters and setters from X do not depend on the open menu                                                                                                                                                                                                | step 1                        |
| One FRM overrides RM while a FIN menu is open, and once FIN-12C-RM-import is adjusted, DRM as well                                                                                                                                                           | FIN-12C-RM-import, section 12 |
| Master is the master: in a clash master's function is kept and FIN-12C uses master's helpers                                                                                                                                                                 | FIN-12C-RM-import             |
| This commit reproduces master; the bugs are fixed in the next commit                                                                                                                                                                                         | section 7                     |
| H1 (Q5): with fewer than 10 digits shown, the HP35 profile rounds the exact value once at the shown digit; at 10 digits the tie is half away from zero                                                                                                       | next commit                   |
| X1: the XFN view rounds the exact value once, by DRM                                                                                                                                                                                                         | next commit                   |
| D2: the time line rounds its last shown unit half up at TDISP 3 to 5, and ROUND of a time stores what the line shows; RM and DRM do not reach time                                                                                                           | next commit                   |
| Bug 4: a restored RM above 6 is set to its default, 0                                                                                                                                                                                                        | next commit                   |
| The DRM and RM messages stay the same text                                                                                                                                                                                                                   | step 1                        |
| The HP-12C compatibility rounding of AMORT and DEPR (the 10-digit rate, each 10-digit value reported, and the accumulated sums) keeps the rounding it was model tested with on FIN-12C before the RM work, `b51a749e6`; it takes no mode from RM, FRM or DRM | FIN-12C work, section 12.1    |
| Q4: the four working contexts stay fixed at half even, named `RM_SOLVERS`; RM rounds only a command's final result when it is written into a register. Revised: within 1 ulp; + − × ÷ of two reals and the store exact (section 3.2)                         | step 3, section 13            |
| `graphs_cov` sets DRM ½E and keeps its hash                                                                                                                                                                                                                  | step 2                        |
| The seven mode keys are not programmable: they set RM only; a program sets the modes with DRM, DRM#, RM and RM#. Bugs 5, 7 and 8 are not bugs                                                                                                                | step 1, section 7             |

**The HP-12C reference, measured at the factory setting**, flag HP12C set, 7.75 %, 12 a year, periods 1 to 12. RM is ½E and FRM ½↑ on both:

| Build               | PV 100000, PMT −716.41: BAL, ΣINT, ΣPRN | PV 1E13, PMT −7E10: BAL           |
|---------------------|-----------------------------------------|-----------------------------------|
| master `3244db3bd`  | 99122.32, −7719.24, −877.68             | 9932640711504.09                  |
| FIN-12C `b51a749e6` | 99122.32, −7719.24, −877.68             | 9.932640710E+12, cut to 10 digits |

The fixed rounding of section 12.1 must reproduce these. RM ½E, half even, is the mode both ran at. The two builds differ on the 1E13 case because FIN-12C also cuts the balance and the
totals to 10 digits (`tvm.c:1761`, `1776-1777` on `ae75880a9`); which a real HP-12C shows is not measured.

## 9. Open questions

- **S1. The complex solver and RM.** Measured: under RM ⌈x⌉ and ⌊x⌋ the root returned in X is the conjugate one (section 3.2).
  - **What the conjugate check does, read from the source.** After the iteration, `graph.c:2618-2634` evaluates the formula at the conjugate of the best root
    and sets `conjugates` when |f(x̄)| is below `tolClose`. `tolClose` is an absolute 1E-27 when SDIGS is 0 or 34 (`graph.c:2217-2218`). The flag sets only the
    result code in T (`graph.c:2656`); it never changes the root in X.
  - **So the returned root comes from the iteration.** **Reasoned:** every step of the formula stores its result through `convertRealToReal34ResultRegister`, by
    RM, so a directed mode pushes every evaluation of f the same way and moves the secant path to the other root.
  - **And the check is fragile.** An absolute 1E-27 on |f| depends on the scale of f and on how f was rounded. Under a directed RM, |f(x̄)| of a true conjugate
    pair can exceed it, and the pair is then not reported.
  - **Proposed at `graph.c:2630-2634`:**
    1. evaluate f for the check with the working mode kept at `RM_SOLVERS`, half even, whatever RM is, so the test is independent of the user's mode (Q4);
    2. compare |f(x̄)| with the residual the solver reached at the root, not with a fixed number: report a conjugate when |f(x̄)| is at most
       max(10 × |f(x̂)|, `tolClose` × (1 + |x̂| × |f′(x̂)|)), with f′ taken from the last secant slope, so the bound follows the scale of the function;
    3. confirm the pair by symmetry: a function with real coefficients gives f(x̄) equal to the conjugate of f(x̂), so test |f(x̄) − conj(f(x̂))| against the
       same bound. This separates a true conjugate pair from a second root that happens to lie near x̄.
  - The same `RM_SOLVERS` mode kept during the iteration removes the root switch itself; the test is then needed only to report the pair.
  - **Done in the solver repair:** point 1, and half even kept for the whole iteration. Measured: every RM gives the same root. Points 2 and 3 are not done.

## 10. MR 1830, not merged

MR 1830 (`1b02d53`, merge base `b6271b355`) is in none of the three builds. Read from its source, not run:

- **RM sets every stored result.** `setRoundingMode()` (`1b02d53:config.c:731-733`) writes RM into `ctxtReal34.round` as well as into `roundingMode`. Every
  result stored at 34 digits then follows RM, not only the rounding functions of group B. The reset, the JM profile and the state file restore call it.
- **Three restore routes miss it.** `backup.cfg` (`saveRestoreBackup.c:1088`), RCLCFG (`recall.c:262`) and RESET's `DEC_ROUND_HALF_EVEN` literal
  (`config.c:1927`) set `roundingMode` without `setRoundingMode`, and each leaves the two out of step.
- **Numerical code that starts to use RM.** `wp34s.c:220`, `hyper.c:434`, `registerValueConversions.c:589` and `:736`.
- **The display lines it touches.** In `display.c` only the DMS lines 1801 to 1820 and the time lines 2807 to 2898 of its base, beside bugs D1 and D2. Step 2 left
  DMS and time alone for that reason.
- **The merge onto step 2.** `config.c` stops once: the DRM block sits above `roundingMode = RM;`, which MR 1830 turns into `setRoundingMode(RM);`. Keep the DRM
  block, then `setRoundingMode(RM);`.
- **Section 3.2 and MR 1830.** MR 1830 sets `ctxtReal34.round` from RM. For the conversion to 34 digits that is Q4 point 2. For a command that chains several
  34-digit arithmetic operations it also rounds the intermediate ones by RM; section 13 gives the question this leaves.

## 11. Expected issues when step 2 is merged into FIN-12C-RM-import

Measured by a simulated merge in scratch: the three-way text merge of every file both sides change over their base `348c34938`, then the whole tree built,
the suite run, and the simulator driven with a FIN menu open. Scripts in `support/merge/`.

**Text.** Eight files change on both sides: `.gitignore`, `display.c`, `testSuite.c`, `print_ir.c`, `testSuiteList.txt`, `graphs_cov.txt`,
`cli_automation_examples.txt` and `published.tsv`. All eight merge with 0 conflicts. No check key of the suite is defined twice: FIN-12C-RM-import adds `CRCENT`
and `FRM`, step 2 adds its own.

**Build and suite.** The merged tree builds with 0 compiler warnings and gives 91134 of 91134 correct: FIN-12C-RM-import's 24972 and the 66162 DRM cases. No FIN
test (`amort2`, `depr`, `tvm`, `tvm_cov`) and no DRM test changes its result.

**`testPgms.bin`.** Binary and changed on both sides, so git cannot merge it. Regenerate it with `make clean` and `make dist_macos` after the merge: the merged
tree gives 23524 bytes, the same file as FIN-12C-RM-import regenerated, because step 2 changes nothing the generator uses. **Unexplained:** the file committed
at `ae75880a9` is 23490 bytes, and regenerating from that commit gives 23524. The 34 bytes are not traced; the cause is on FIN-12C-RM-import, not in step 2.

**The display inside a FIN menu.** The suite cannot show it: `finMenuOpen()` is false in the test-suite build (`fin12c.c:378`), so no case runs with a FIN menu
open. Measured in the simulator instead, with TVM open and FFIX 2 or FSIG 2 (SIG0 set) in force, ties 2.345 and 3.145:

| Build                    | FIX and FFIX                     | SIG and FSIG, SIG0 set          |
|--------------------------|----------------------------------|---------------------------------|
| `ae75880a9`, no FIN menu | half up, whatever RM, FRM or DRM | RM                              |
| `ae75880a9`, TVM open    | half up, whatever RM, FRM or DRM | FRM, because FIN sets RM to FRM |
| merged, no FIN menu      | DRM                              | DRM                             |
| merged, TVM open         | DRM; FRM does not reach it       | DRM; FRM does not reach it      |

So the merge takes FRM off the one display route it reached. That breaks the FIN-12C design of section 4.3, in which FRM overrides the display. Merge step 2
together with the adaptation of section 12, which sets DRM to FRM while a FIN menu is open, or FIN-12C-RM-import shows DRM's rounding on its money.

**The getters.** Identical on both builds: with TVM open `RM#` returns FRM and `DRM#` returns DRM; after EXITALL `RM#` returns RM again.

**Observed, not explained.** One capture taken with TVM open before any value was keyed shows the RM message of FRM's mode, "→0←: round towards zero", after
`nim 0; rm`. Whether this is the TI shown from the RM that TVM had replaced with FRM, or an effect of the DSL, is not established.

**`config.c`.** `fnSetRoundingMode` and `fnSetRoundingModeRegist` are the same on both sides and are not touched by step 2.

**What to do at the merge, in order.** For whoever merges step 2 into FIN-12C-RM-import:

1. Merge `5774eeb30` into FIN-12C-RM-import. The text merges without a conflict.
2. Take neither committed `testPgms.bin`. Run `make clean`, then `make dist_macos`, and commit the regenerated `testPgms.bin` and `testPgms.zip`.
3. Do not stop there: after the merge, FRM no longer reaches the display in a FIN menu (the table above). In the same work, make the changes of section 12:
   `finFormatCheck` saves DRM beside RM and `finRoundOutput` sets DRM to FRM as well as RM while a FIN menu is open; on leaving the FIN menus RM and DRM are each
   put back from their own saved value; `finRoundPack` keeps the saved DRM for `backup.cfg`, with the range check to its default on restore.
4. Prove it in the simulator, not in the suite, which cannot open a FIN menu (`fin12c.c:378`): with TVM open, FRM ½E and DRM ½↑, the ties 2.345 under FFIX 2 and
   3.145 under FSIG 2 with SIG0 set must show 2.34 and 3.14, by FRM; after EXITALL they must show 2.35 and 3.15, by DRM, and `RM#`, `DRM#` and `F.FRM#` must give
   back the values set before TVM was opened. Run the same cases on the build before the change as the control.
5. Run `make repeattest`: 91134 cases must stay correct.

## 12. Adaptations needed in FIN-12C-RM-import

The branch imports step 1 and is not yet adjusted. What the design of section 4.3 needs:

| Adaptation                          | Now, `ae75880a9`                                                 | Needed                                                                                              |
|-------------------------------------|------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------|
| FRM overrides DRM                   | DRM is untouched while a FIN menu is open                        | `finFormatCheck` saves DRM beside RM, and `finRoundOutput` sets DRM to FRM as well as RM            |
| Restore on leaving the FIN menus    | RM only, from `finFmtSavedRound`                                 | RM and DRM, each from its own saved value                                                           |
| `backup.cfg`                        | `finRoundPack`: FRM in bits 0 to 2, the saved RM in bits 8 to 10 | the saved DRM as well, in bits of its own, with the same range check to its default on restore      |
| A mode key while a FIN menu is open | DRMODE open sets DRM, else FRM, else RM (`config.c:760`)         | decide what DRMODE sets while FRM is in force: DRM is overridden, so a DRM key there would not show |
| `DRM#` while a FIN menu is open     | returns DRM                                                      | returns what the display rounds by, FRM, as `RM#` returns FRM now                                   |
| The HP-12C compatibility rounding   | AMORT's 10-digit steps round by RM                               | section 12.1                                                                                        |
| Tests                               | FIN tests set `FRM`; DRM files run without a FIN menu            | cases with a FIN menu open, showing FRM on the display, and the restore of RM and DRM on leaving    |

### 12.1 HP-12C compatibility rounding, FIN-12C work

The HP-12C compatibility mode (flag HP12C, `FLAG_AMORT_HP12C`) models an HP-12C, which keeps 10 digits. AMORT was first built on master and remodelled on
FIN-12C; DEPR has its own HP-12C model. Both were model tested on FIN-12C before the RM work, `b51a749e6`, and their test files set RM ½E (`amort2.txt`,
`tvm.txt`, `tvm_cov.txt`) and, for DEPR, FRM ½E as well (`depr.txt`). The rounding they were tested with is the rounding they keep: no step of the HP-12C mode
takes its mode from RM, FRM or DRM.

The model rounds three kinds of value: the periodic rate held in a 10-digit register, every value it reports, and the sums it accumulates. The sites, the same
lines on `b51a749e6` and `ae75880a9`, read from the source:

| Package | Value                                                                                                   | Where, FIN-12C                           | Rounding now                                     | As tested, and to keep            |
|---------|---------------------------------------------------------------------------------------------------------|------------------------------------------|--------------------------------------------------|-----------------------------------|
| AMORT   | the periodic rate, 10 digits                                                                            | `tvm.c:1707`, `roundToSignificantDigits` | RM                                               | half even, the RM ½E of the tests |
| AMORT   | the balance after each period, 10 digits                                                                | `tvm.c:1761`                             | RM                                               | half even                         |
| AMORT   | ΣINT and ΣPRN after each period, 10 digits                                                              | `tvm.c:1776-1777`                        | RM                                               | half even                         |
| AMORT   | PMT, FV, each period's interest and extra payment, to the currency's places                             | `tvm.c:1675`, `amortRoundMoney`          | half up, fixed                                   | half up                           |
| DEPR    | the depreciation rate, 10 digits                                                                        | `finDepr.c:189`, `deprSig10`             | half up, fixed                                   | half up                           |
| DEPR    | the remaining depreciable value before and after each period, 10 digits; the charge is their difference | `finDepr.c:288`, `301`                   | half up, fixed                                   | half up                           |
| DEPR    | ΣDep over P1 to P2                                                                                      | `finDepr.c`, `fnDeprSumDep`              | the charges added at 39 digits; no 10-digit step | to confirm against the model      |

The work, on FIN-12C:

- **The three AMORT steps that follow RM** take a fixed mode instead, the half even they were tested at. A user who sets RM, FRM or DRM then no longer changes
  an HP-12C schedule. Measured now: RM ←0→ or ⌈x⌉ moves the balance of a PV 1E13 schedule from 9932640711504.09 to 9932640711628.08 on master's route (section 3.4).
- **The fixed half-up steps stay as they are.**
- **ΣDep, an open question, reasoned only.** ΣDep adds the charges at 39 digits, where an HP-12C keeps 10. Nothing measured shows a difference, and no
  change is decided. It is confirmed against the model and the hardware results on file in `docs/appnotes/sources/AN0035_FIN-12C/Specifications/`
  `05 HP12C model conf and flag test/` on FIN-12C: `Tests Sources/HP-12C DB Tests.md`, `HP-12C DB Raw tests.md`, `HP-12C AMORT Tests*.md` and
  `HP-12C AMORT Raw Tests historical.md`, with `HP-12C DB Rounding Analysis.md`, `HP-12C AMORT Rounding Analysis.md` and the `AMORT model harness/`.
- **Master's AMORT** (`tvm.c:1483`: the rate to 10 digits by RM; PMT and the balance to cents half up) is the model FIN-12C remodelled. It is replaced by FIN-12C's
  when the package is merged, so its RM step is corrected on FIN-12C, not on master.
- **The tests.** The FIN-12C suite sets RM ½E in every file, so it cannot show a mode leaking in. Cases with the HP12C flag set under RM ½↑ to ⌊x⌋, FRM ½↑ to ⌊x⌋ and
  all seven DRM modes must give the RM ½E figures.

## 13. Step 3, after MR 1830: the rounding constants

Planned once MR 1830 is merged. Adapted from the constants of the earlier report: the display constant is replaced by DRM, the financial one by FRM, and the
arithmetic one returns as `RM_SOLVERS` (Q4). Lines are those of `1b02d53`.

**What `ctxtReal34` does, and the one question for the MR 1830 merge.** Read from master's source, `ctxtReal34` has two uses:

| Use                                                                                                                       | Where                                              | With RM in `ctxtReal34.round`, as MR 1830 sets it          |
|---------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------|------------------------------------------------------------|
| the conversion to 34 digits for storage, `realToReal34`, `stringToReal34`                                                 | `realType.h:144`, `183`                            | the stored value is rounded by RM: Q4 point 2, no conflict |
| the 34-digit arithmetic wrappers, `real34Add`, `real34Subtract`, `real34Multiply`, `real34Divide`, `real34FMA` and others | `realType.h:102-139`, about 250 calls in `src/c47` | each such operation rounds by RM                           |

A command that does one `real34*` operation and stores it rounds its final result by RM, which Q4 allows. A command that chains several `real34*` operations
would round the intermediate ones by RM as well, where Q4 point 2 keeps them half even. Which commands chain them is not yet listed; that list, and whether those
intermediate operations move to a half-even context, is the question for the MR 1830 merge.

| Constant          | Value          | Replaces                                                                                                                  | Sites                                                                                                              | Status                     |
|-------------------|----------------|---------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------|----------------------------|
| `RM_USER_DEFAULT` | `RM_HALF_EVEN` | the reset literal of RM, and the restore default of bug 4                                                                 | `config.c:1640` `setRoundingMode(RM_USER_DEFAULT)`; `config.c:1927`; the three restore routes                      | planned                    |
| `RM_SOLVERS`      | `RM_HALF_EVEN` | the rounding of the four working contexts, and the mode kept during an iteration; keep at ½E, recommended and agreed (Q4) | `config.c:1842-1864`, `config.c:1923`; the solver, complex solver, TVM search and integrator iterations            | planned                    |
| `DRM_DFLT`        | `RM_HALF_UP`   | the display constant of the earlier report                                                                                | exists from step 1, `defines.h:1721`                                                                               | done                       |
| `FIN_RND_DFLT`    | `RM_HALF_UP`   | the financial constant of the earlier report                                                                              | exists on FIN-12C; TVM money `tvm.c:1496,1510,1574` on master move to FRM                                          | on FIN-12C                 |
| `RM_HP12C`        | `RM_HALF_EVEN` | RM in the HP-12C 10-digit steps: rate, balance, ΣINT, ΣPRN                                                                | `tvm.c:1483` on master; `tvm.c:1707`, `1761`, `1776-1777` on FIN-12C; the fixed half-up steps of section 12.1 stay | FIN-12C work, section 12.1 |
| `RM_SEXAGESIMAL`  | `RM_HALF_UP`   | the last shown unit of a time, date or DMS                                                                                | `display.c:1831,2895`, `dateTime.c:472`, `addons.c:2587`; D1 and D2 are fixed, with the literal half up for now    | planned                    |
| `RM_TIMER`        | `RM_HALF_EVEN` | the timer's own half even                                                                                                 | `timer.c:445,452`; join `RM_SEXAGESIMAL` or keep its own: to decide                                                | to decide                  |
| `RM_ROUNDI`       | `RM_HALF_UP`   | ROUNDI                                                                                                                    | `roundi.c:68,93`                                                                                                   | planned                    |
| `RM_XFN_OUT`      | `RM_HALF_UP`   | the fixed XFN output steps                                                                                                | `xfn.c:233,527,547,733`; X2 is fixed with it                                                                       | to decide                  |


## 14. Files

The scripts behind the figures of this revision are in `support/` beside it, grouped by the section they support; `support/README.md` lists each one. They
are the scripts as they were run, and their paths point at the author's scratch trees. The corpus they generated is in `src/testSuite/tests/drm_*_cov.txt`.
The report before this revision, `ROUNDING_AUDIT_master-d39a40f5b_vs_1b02d53.md`, is kept beside it as the working record.

## 15. Changes since Rev 1

### 15.1 Corrections to the text of Rev 1

- **S1.** Rev 1 states in section 1 and in section 3.2 that the complex solver lands on another root under RM ⌈x⌉ and ⌊x⌋. That is master and step 2. Since the solver
  repair (`eaa8fc614`) every RM gives the same root, 1 ulp from the correctly rounded one; section 7 records it. Both places are corrected in this revision.
- **S2.** Relaxed under Q4 point 4. The Newton refinement is removed and `tvm.c` is byte identical to `eaa8fc614~1`. Measured without it: 85322 of 85329, the 7
  failures being the i% cases of `rm_tvm_cov`, each 1 ulp from the correctly rounded rate. `rm_tvm_cov` is removed.
- **Q4.** Revised: every result within 1 ulp of the exact value; + − × ÷ of two reals and the store rounded once, by RM. Section 3.2, points 4 and 5.
- **ΣDep.** Rev 1 section 12.1 stated that ΣDep is wrong at 39 digits and planned a rework. That was reasoned, not measured, and nothing measured supports it;
  section 12.1 now gives it as an open question, and no rework is planned.
- **Words.** Three refused words of Rev 1 are replaced: "expects" in section 6, "reads" in row X3 of section 7, "the rest" in section 13.

### 15.2 RM does not reach + − × ÷ of two reals on Display-Rounding

- **What.** + − × ÷ of two reals are one `real34*` operation in `ctxtReal34`. On Display-Rounding `fnSetRoundingMode` sets `roundingMode` and leaves
  `ctxtReal34.round` at half even (`config.c:772`, `1967`), so these four round half even whatever RM is.
- **Measured** on `5328d1461`: 2.0 ÷ 3.0 at RM →0← gives …667, and 2 ÷ 3 of two integers gives …666. Table 1a gives the four operations.
- **The repair.** MR 1830's `e7053b70b` (Dr Paul Dale, "Synchronise configuration rounding context") adds `setRoundingMode()`, which sets both. A cherry-pick
  onto Display-Rounding stops in three files: `config.c` (`fnSetRoundingMode`, our DRM block kept), `saveRestoreCalcState.c` (our bug 4 range check kept, then
  `setRoundingMode`), and `serialize_state_cov.txt` (RMODE added to the round-trip case). Two lines that apply cleanly need adapting: the error call in
  `fnSetISM` takes two arguments since master's `ff1fa90ee`, and the test setter `fnRoundingMode` calls `setRoundingMode`, not the key handler, which sets a TI
  and blanks the X line: 71 cases of `drm_dms_time_cov` gave NaN until it was changed.
- **The follow-up** the commit does not cover: RCLCFG (`recall.c`), `backup.cfg` (`saveRestoreBackup.c`), RM from X with DRMODE open (`config.c`) and the
  complex solver (`graph.c`) call `setRoundingMode`.
- **Measured** in scratch on Display-Rounding with the S2 removal, the cherry-pick and the follow-up: the four cases of Table 1a are rounded once; RM set to ceiling and restored
  from `backup.cfg` gives 1.0 ÷ 3.0 = …334; the suite gives 85316 of 85316. Integer + real still rounds twice, 1 ulp, within the rule.
- **Committed** on Display-Rounding: the cherry-pick as `2909e3b61`, author Dr Paul Dale, the follow-up as `2468c4309`, and the status clear in the XFN
  mantissa as `eace5c9c4`. The suite on `eace5c9c4` gives 85316 of 85316, and Table 1a is measured on it.

## 16. Plans forward

The heads on 2026-09-27: master `103464c38`, Display-Rounding `5328d1461`, MR 1830 `053df902a` (open; GitLab reports it can be merged into master), FIN-12C
`88e29ad49` on origin, FIN-12C-RM-import `ae75880a9`. The plans are in the order they are done. Every git step is Jaco's, in Fork.

### 16.1 Settle Display-Rounding first

Steps 1 to 6 are done: `c3a71a604`, then master merged as `abc558ceb` (16.2), then `2909e3b61`, `2468c4309` and `eace5c9c4`; the suite on `eace5c9c4` gives
85316 of 85316. FIN-12C-RM-import took `abc558ceb` as `a5cfd6a14` (16.6).

1. **DONE** Commit the working tree: the S2 removal (`tvm.c`, `testSuiteList.txt`, `rm_tvm_cov.txt` deleted), Rev 1 and Rev 2 of this report, `bugFix`, and AN0017.
2. **DONE** Cherry-pick `e7053b70b`. Resolve the three files as prepared in scratch, with the two adapted lines of section 15.2. Commit.
3. **DONE** Commit the follow-up of section 15.2: `config.c`, `recall.c`, `saveRestoreBackup.c`, `graph.c`.
4. **DONE** Add the status clear in `decomposeReal` (`xfn.c`), proved on the trial merge of MR 1830, where 1286 `drm_xfn_cov` cases failed without it. Run the suite on
   Display-Rounding with it before committing.
5. **DONE** Correct the author note of AN0017 section 6.1 and Q4 point 5: the defect of section 15.2 is repaired. Measure Table 1a again on the committed branch.
6. **DONE** `make repeattest`.

### 16.2 Merge master into Display-Rounding

Done: master `969fe11a5` merged as `abc558ceb`, without a conflict.

- **Facts.** Merge base `e2bfd63dc`. Master has changed 55 files since, every one under `docs/`; Display-Rounding 198. No file is changed on both sides, so the
  text merges without a conflict (**reasoned** from the two file lists; no trial merge). Master changes `docs/styles/c47appnote.sty` and `c47names.sty`,
  which AN0017 uses.

1. **DONE** Merge master into Display-Rounding.
2. **DONE** `make clean`, `make simc47 t47`, `make repeattest`: the suite on `eace5c9c4`.
3. **DONE** `make AN0017 stdcrop`: no error, no overfull box, no missing character.

### 16.3 Our commit on the MR 1830 tip

- **Facts.** `PLAN_1830.md`: one commit on `053df902a`, 9 files, 76 lines: RM restores with `setRoundingMode`, time rounded half up (D2, T1), the Boost licence
  text, the status clear in `decomposeReal`, the test setter. The tip's suite gives 19147 of 19147 with it. The tip already sets `ctxtReal34` from RM, so
  sections 15.1 and 15.2 add nothing to the commit. The square root 1 ulp on the tip is within the Q4 rule.

1. Push the commit to the MR branch `decimal-context-analysis`, under the authority Jaco has for it.
2. In the MR discussion: the correction of our note item 2 (with SPCRES set the tip shows NaN and no error), and note item 3 as a line in the MR description.

### 16.4 Merge MR 1830 into Display-Rounding

- **Facts.** Trial merge of `053df902a` into `5328d1461`: `display.c`, `screen.c` and `xfn.txt` take ours, `testSuite.c` takes both, `config.c`,
  `saveRestoreCalcState.c` and `round.c` are combined; `roundB.txt` takes the D2 values; `fnSetRoundingModeRegist` and the S1 lines of `graph.c` call
  `setRoundingMode`; the status clear in `decomposeReal`. Full suite 90608 of 90608. After 16.1 the hunks of `e7053b70b` are on both sides, so `config.c` and
  `saveRestoreCalcState.c` conflict less (**reasoned**).
- **The criterion for when:** the Display-Rounding MR into master shows only our work. Waiting for MR 1830 to land in master and then repeating 16.2 keeps that.
  Merging the tip now brings MR 1830's commits into our MR if ours is merged first.

1. Decide: wait for MR 1830 in master (recommended), or merge the tip now.
2. Repeat the trial merge after 16.1, in scratch.
3. Merge, resolve as above, `make repeattest`, Table 1a and the square root case again.

### 16.5 Display-Rounding into master

1. 16.1 and 16.2 done; 16.4 decided.
2. **The option gate.** AGENTS.md section 6 requires every new set of items to be gated by an `OPTION_` macro, with the package 4 flash figure on and off.
   `DRM`, `DRM#`, the DRM menu opener and the menus DRMODE and RMODES are new items, and `defines.h` has no gate for them, only `DRM_DFLT`. Gate them, or ask
   the project owners for an exception.
3. `make PKG=4 dmcp_pkg4` with the option on and off; the figure goes into the `defines.h` comment and the MR.
4. The history as it is; any fixup folded with `git rebase --autosquash` before the merge (AGENTS.md section 12).
5. MR text: what changed, where, what proves it, which claims are measured and which are reasoned.
6. `make test` once, at the end.

### 16.6 Display-Rounding into FIN-12C

- **Facts.** FIN-12C `88e29ad49` does not contain FIN-12C-RM-import (`git merge-base --is-ancestor`). The merge base with Display-Rounding is `d39a40f5b`. 26
  files are changed on both sides. A three-way text merge of each, read from the git objects and written to scratch only, gives 15 conflicts in 6 files:
  `tvm.c` 6, `screen.c` 4, `config.c` 2, `radioButtonCatalog.c` 1, `items.c` 1, `softmenus.c` 1; `testPgms.bin` is binary. Before S2, Display-Rounding
  changed `tvm.c` only by master's `ff1fa90ee`, which FIN-12C does not have yet.
- **The `config.c` conflicts** are the mode keys: FIN-12C sends a key to FRM while a FIN menu is open, Display-Rounding to DRM while DRMODE is open. The rule of
  section 4.3 settles them: DRM while DRMODE is open, then FRM while a FIN menu is open, then RM.
- **Decided by Jaco:** FIN-12C-RM-import is brought up to date first, directly after the commit of 16.1 step 1. Its merge base with Display-Rounding is
  `348c34938`; 23 files are changed on both sides. The same three-way text merge, with `tvm.c` as after the S2 removal, gives 4 conflicts: `tvm.c` 3, each the
  `amortCompute` call (keep FIN-12C-RM-import's `&payoff` argument, take master's two-argument error call), and `softmenus.c` 1 (keep both `case` blocks,
  `ITM_FIN_RM_M` and `ITM_SET_42ALPHA`); `testPgms.bin` is regenerated.

1. **DONE** Merge Display-Rounding into FIN-12C-RM-import: repeat the trial merge on the committed head, resolve the 4 conflicts as above. Done as `a5cfd6a14`, from
   `abc558ceb`: the 4 conflicts resolved, and 18 error calls of FIN-12C-RM-import's own code take two arguments, as master's `ff1fa90ee` requires. The suite
   gives 96435 of 96435. The committed `testPgms.bin` is 23146 bytes and the tree generates 23584; the regenerated `testPgms.bin` and `testPgms.zip` are to
   be committed at publish time. The second merge, `555a3a70a`, brings `2909e3b61`, `2468c4309`, `eace5c9c4` and `a1fd5ac60`; its one conflict, in
   `fnSetRoundingMode`, keeps FIN-12C-RM-import's FRM branch and then calls `setRoundingMode`.
2. Repeat the trial merge into FIN-12C after 16.1, then merge and resolve the 15 conflicts; `config.c` by the rule above.
3. **DONE** `finRoundOutput` and the restore on leaving the FIN menus call `setRoundingMode`, so that `ctxtReal34` follows FRM while a FIN menu is open
   (new with 16.1). Committed as `c7719d289` on FIN-12C-RM-import. Measured with TVM open and FRM ⌈x⌉: 1.000…001 × 1.000…001 gives 1.000…002 on
   `555a3a70a` and 1.000…003, rounded once, with the change; after EXITALL, RM ½E gives 1.000…002 on both. The suite gives 96451 of 96451.
4. The adaptations of section 12: FRM overrides DRM, `finFormatCheck` and `finRoundPack` keep DRM, `DRM#` in a FIN menu, the DRMODE key in a FIN menu.
5. Section 12.1: the three AMORT steps that follow RM take a fixed mode, `RM_HP12C`, ½E; ΣDep is confirmed against the model, no change decided.
6. At publish time only: `make clean`, `make dist_macos`, and commit the regenerated `testPgms.bin`.
7. Prove in the simulator, which the suite cannot (`fin12c.c:378`): with TVM open, FRM ½E and DRM ½↑, 2.345 under FFIX 2 and 3.145 under FSIG 2 show 2.34 and
   3.14; after EXITALL 2.35 and 3.15; `RM#`, `DRM#` and `F.FRM#` give back the values set before. The same on the build before the change as the control.
8. `make repeattest`: the FIN suite and the DRM corpus.
9. AN0017 and AN0035 gain FRM, section 17.

## 17. The AN0017 guide, audited for the user

AN0017 `2026-09-23` was read in full on 2026-09-27, against sections 4.1, 5.2 and 7 of this report.

**Stated.** RM and DRM and their seven modes with the keys; the factory settings; the RMODES menu; `DRM`, `DRM#`, `RM` and `RM#`; DRM on the X line with a
table; the register kept; the SIG tie; RM on a result; ROUND by DRM; the time line; RSD and RDP by RM; XRSD and XRDP by RM; the accuracy of a result.

**Not stated,** each a fact the user meets:

1. The seven mode keys are not programmable; a program sets the modes with `DRM`, `DRM#`, `RM` and `RM#` (bugs 5 and 8, decided).
2. Where DRM applies beyond the X line: the Y, Z and T lines, a complex part, the printer, the graph corner label, the matrix editor cells, UNIT, a long
   integer on the X line, the XFN view (section 5.2, X1 and B1 to B4 repaired).
3. The HP35 profile: with fewer than 10 digits shown, one rounding by DRM; at 10 digits a tie goes away from zero (H1, Q5).
4. What DRM does not reach: a TSV row and the clipboard (the stored value), FRACT, and the DMS angle, which rounds its last unit by its own rule: 0°0′29.995″
   shows 29.99″ (D1).
5. RM and DRM are kept through OFF, SAVEST and LOADST, STOCFG and RCLCFG; RESET gives RM ½E and DRM ½↑; a stored mode above 6 is replaced by the default.
6. INFO and the status screen show both modes.
7. FRM, the financial mode, is not on Display-Rounding; it arrives with FIN-12C (16.6).
8. **DONE** The author note of section 6.1: corrected with 16.1, measured on `eace5c9c4`.

To do: add items 1 to 6 to section 6 of AN0017, each measured on the committed branch before it is written, and rebuild; item 7 with 16.6; item 8 with 16.1.
