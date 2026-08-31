# Checker findings on the LaTeX application notes

**Run 2026-08-30**, against the six `.ltx` notes as they are on
!1776, using the C47/R47 manual's checkers and reference data parsed
from this firmware. Nothing was changed in this repository to produce
it, and the findings are usable whether or not the manual ever moves
here.

The checkers are `refdb47-check-commands` and `refdb47-check-keys`. They
validate `\cmd`, `\cmdmenu`, `\menu` and the `\key` / `\fkey` / `\gkey`
legends against `items.c`, `softmenus.c`, `assign.c` and `defines.h`.

## Summary

| note | real errors |
|---|---:|
| AN0023 1.2 Elliptical Functions | 7 keystroke + 3 glyph |
| AN0029 First Steps | 6 |
| AN0033 Polynomial Roots | 1 |
| AN0032 Template | 2 |
| AN0005 Programmed Sums | 0 |
| AN0023 1.0 Elliptical Functions | 0 |

Raw counts were higher. What is filtered out, and why, is below.

## The glyph error

AN0023 1.2 writes the elliptic soft keys as:

```latex
\fmkey{E($\phi$,m)}   \fmkey{F($\phi$,m)}   \fmkey{Z($\phi$,m)}
```

`$\phi$` renders **φ**, U+03C6. The firmware spells them with **ϕ**,
U+03D5:

```
'F(ϕ,m)'   U+03D5
'E(ϕ,m)'   U+03D5
'Ζ(ϕ,m)'   U+0396 U+03D5     <- Greek capital Zeta, not Latin Z
```

So `Z(ϕ,m)` is wrong twice. A reader searching the catalogue for what the
note prints will not find it. This is the class of error the checkers
exist for, because no amount of proofreading catches it.

## The keystroke errors

### Alpha entry enters the wrong case

Thirteen sites across AN0023 1.2 (lines 344-351), AN0029 (213, 256-258)
and AN0032 (423, 425) write:

```latex
\fkey{$\alpha$}\,\key{x}
```

That enters alpha mode and presses the key unshifted, which yields
**`X`**. The firmware:

* `keyboard.c:1651-1653` resolves an alpha-mode press without consulting
  case state: `shiftF ? fShiftedAim : shiftG ? gShiftedAim : primaryAim`
* `assign.c:38`, key 72: `primaryAim = ITM_X`, `fShiftedAim = ITM_x`
* `defines.h:1761`: `CAPS_AIM_DEFAULT AC_UPPER`, so alpha mode starts
  upper case
* `registers.c:914-953` compares variable names with `memcmp`, folding
  only sub- and superscripts, so `x` and `X` are different variables

None of the six notes toggles case anywhere. AN0023 1.2 documents the
elliptic functions, whose variables are the lowercase `u`, `m`, `x` the
firmware itself uses in `sn(u,m)` and `am(u,m)`, so a reader following
it literally ends up with different variables from the ones its prose
names.

`\fkey{x}` is the correct keystroke, or a case toggle once before the
run.

### Three legends on the wrong shift

`\key{i}` at AN0029:185 and :188, and `\key{$i$}` at AN0033:198. `ⅈ` is
g-shifted on C47 and f-shifted on R47. It is never a primary legend.

## What was filtered out, and why

**Single-machine perspective, 21 findings.** The notes describe both
machines. Run against R47 the checker reports 48 wrong-shift, against
C47 it reports 19, and only the 24 in the intersection are
machine-independent. Most of the difference is `\fkey{ADV}`, which is
right on C47 and g-shifted on R47. Those are not listed above.

**A naming question, 7 findings.** `\key{+/-}` at AN0029 (five sites)
and AN0033 (two). RefDB47 calls that item `CHS`, which is its catalogue
name, and the manual writes `\key{CHS}`. The notes use the bezel legend.
Both readings are defensible and nothing anywhere states which wins, so
this needs a decision rather than a fix. The same question applies to
`UNDO` versus `⎌`.

**Notation, 1 finding.** `\key{11}` at AN0029:282 is "type 11" written
as one keycap. Harmless, and not something a checker can judge.

**`\cmd` used as a code font, 178 findings.** AN0032 accounts for 120,
almost all of it the template documenting itself: `\cmd{authorblock}`,
`\cmd{ckeyboard}`, `\cmd{lualatex}`, `\cmd{--reset}`, even
`\cmd{00A099}` for a hex colour. `c47names.sty` defines `\cmd{X}` as *a
command as the catalogue names it*, and it writes an index entry, so these
assert that a LaTeX macro is a firmware command. `c47appnote.sty`
already has `\lit` for literal text. AN0023 does the same for
Mathematica names, and AN0005 and AN0033 for program labels the notes
define themselves (`HSQ`, `PSQ`, `PROOT`, `PSLV`). Not wrong about the
firmware, so not counted above, but worth a decision on what `\cmd`
means.

## Findings that were our bugs

Named because the run should not be cited as cleaner than it was. All
four are fixed.

* `\key{$\sqrt{x}$}` at AN0029:107 and :181 is **correct**. `√Ϳ` is a
  primary legend on both machines. Our alias table covered only the
  empty-argument `\sqrt{}`.
* `\fkey{$e^{x}$}` at AN0029:259 is **correct**. `ⅇˣ` is f-shifted on
  both. We normalised to an ASCII `e` instead of `ⅇ`, U+2147.
* Six unresolved in AN0033, all `R\textsubscript{Xnn}$\rightarrow$V` and
  its mirror, for the item spelled `Rⓧ⒩⒩→V`. Our parser did not know
  `\textsubscript`.

**One limit remains.** The key checker validates the default-state
legend and cannot see modal state. A note that legitimately toggled case
first would have its correct keystroke flagged. No note does today, but
that is a blind spot rather than a clean bill of health.

## Reproducing

```sh
LTX=(docs/appnotes/sources/*/*.ltx)
python3 tools/refdb47-check-commands.py \
  --items items.utf8.tsv --menus menus.utf8.tsv --tex "${LTX[@]}"
python3 tools/refdb47-check-keys.py \
  --keyboard keyboard.utf8.tsv --tex "${LTX[@]}" --strict --family C47
```

The checkers and the reference data live in the manual's repository
today. Where they would live if the manual moved here is the subject of
the proposal beside this file.
