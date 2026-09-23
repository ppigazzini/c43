# Using RefDB47 from a document

[RefDB47](https://gitlab.com/raprism/refdb47) keeps four classes of
data in sync with the c47 firmware: menu screenshots, function-catalog
names, keyboard legends, and verifiable RPN program listings. Each one
has a LaTeX macro that anyone can use without RefDB47 installed, plus a
checker that uses RefDB47 to validate what the macros produce.

[`README.md`](README.md) in this directory is the orientation: what the
tables are, where they come from, and how to refresh them. This file is
the long-form reference behind them.

The macros and `make` targets named below are the owner's manual's,
since it is the document that uses them today. The vocabulary they
check, `c47names.sty`, is shared with the application notes, so the
command and key checkers apply to a note unchanged; the paths do not.
The manual's own contributor recipes are in
[`../manual/doc/authoring.md`](../manual/doc/authoring.md).

For the RefDB47-side guide (the CLI, the schema) see
[`integration-latex-wiki.md`](https://gitlab.com/raprism/refdb47/-/blob/main/doc/integration-latex-wiki.md)
and
[`the CLI usage guide`](https://gitlab.com/raprism/refdb47/-/blob/main/doc/usage.md).

## Where each piece sits

| Path | Tracked? | Source | When to refresh |
|---|---|---|---|
| `tex/figures/menus/*.png` | yes | `make refdb47-stage-menu IMG=NAME` | when a new `\menuimage{NAME}` is added |
| `tex/programs/<NAME>/program.tex` | yes | `make refdb47-regen-programs` | when adding/changing a program |
| `tex/programs/<NAME>/meta.toml` | yes | hand-authored | with `program.tex` |
| `../refdb47/data/*.utf8.tsv` | yes | `make refdb47-data` | after a firmware change the manual should follow |
| `tex/firmware.tex` | yes | hand-maintained | on every firmware-tag bump |
| `tools/refdb47-*.py`, `../refdb47/tools/*.py` | yes | hand-authored | as needed |
| `../refdb47/tools/cmd-ignore.txt` | yes | hand-authored | when a typographic `\cmd{...}` use needs whitelisting |

Every file the PDF and the checkers use is tracked. RefDB47 itself is
needed only for `make refdb47-data`, which rewrites the five tables, and
for `make refdb47-stage-menu`, which copies a menu PNG out of RefDB47's
own `output/tsv/menu_images/`.

## `\menuimage{NAME}[page][width]`: calculator screenshots

Inline rendering of a static softmenu screenshot inside prose.

```latex
\par\noindent\centerline{\menuimage{TRIG}}
```

The macro family is defined in `tex/C47_R47_calc.tex` near `\rpntab`:

* `\menuimage{NAME}`: page 1, default width (`0.45\linewidth`)
* `\menuimagep{NAME}{2}`: explicit page
* `\menuimagepw{NAME}{1}{0.7\linewidth}`: full control

PNGs are read from `tex/figures/menus/<NAME>.<page>.png`. When the
PNG is missing (typo, or contributor without staged data), the macro
renders a framed placeholder noting which menu would appear, and the
build still succeeds.

### Adding a new menu image

```sh
# 1. Make sure refdb47 has the BMP/PNG sidecars.
make refdb47-data

# 2. Stage the specific image into the tracked tree.
make refdb47-stage-menu IMG=FOO       # copies RefDB47's output/tsv/menu_images/FOO.1.png
                                      # → tex/figures/menus/FOO.1.png

# 3. Use it in a chapter.
$EDITOR tex/XX-something.tex          # add \menuimage{FOO}

# 4. Commit FOO.1.png alongside the chapter edit.
git add tex/figures/menus/FOO.1.png tex/XX-something.tex
```

Dynamic softmenus (HOME, MyMenu, the catalog menus) are *not* in the
RefDB47 static export, the c43 capture skips entries with
`numItems == 0`. There's no PNG to stage; either describe the menu
in prose or use a hand-cropped screenshot via plain
`\includegraphics`.

### What menus exist

RefDB47's `output/tsv/menu_images.tsv` (after `make refdb47-data`)
lists every available menu name and page count, one BMP and one PNG
each, 289 of them for the firmware the tables describe. The count moves
with the firmware, so recount rather than trusting this number:
`wc -l < $REFDB47_DIR/output/tsv/menu_images.tsv` (minus the header
row).

## `\cmd{NAME}` + the command checker

Six macros name an on-device verb, declared together in
`docs/styles/c47names.sty`, the naming layer the manual shares with
the application notes.
`tex/C47_R47_calc.tex` loads it and supplies the two index hooks,
since the appnotes have no index:

| macro | renders | index entry | checked against |
|---|---|---|---|
| `\cmd{X}` | `\texttt{X}` | `X` | catalog ∪ softmenu |
| `\cmdi{KEY}{X}` | `\texttt{X}` | `KEY` | catalog ∪ softmenu |
| `\cmdmenu{X}` | soft-key cap (`\mkey`) | `X (menu)` | softmenu only |
| `\cmdmenui{KEY}{X}` | soft-key cap | `KEY (menu)` | softmenu only |

The `M` forms exist only to suppress index emission for math-mode
arguments, since the index cannot take `$…$` in a key.

The `i` forms decouple the index key from what is typeset. Reach for
them when a name contains one of makeindex's four metacharacters ---
`|` `!` `"` `@` --- which several C47 names do: `|x|`, `x!`, `f"`.
Each fails *silently* and differently when left unquoted: a rejected
entry, a stray sub-entry, or a literal `NAME|hyperpage` with a dead
page number. So the gate for these is `tex/commands.ilg`, not this
checker --- the names are right, only the key is wrong. Quote by
doubling behind a `"`: `\cmdi{x"!}{x!}`, `\cmdi{"|x"|}{|x|}`,
`\cmdi{f""}{f"}`. The checker takes the second group and treats the
call exactly as the base macro, so coverage is unchanged. The full
rationale --- including why these take two mandatory arguments rather
than an optional key --- is in the macro comment.

`tools/refdb47-check-commands.py` scans every such call in a chapter,
standardises LaTeX-math markup (`$\alpha$` → α, `$\bar{x}$` → x̄,
`^{-1}` → ⁻¹, etc.), and looks the result up in
`docs/refdb47/data/items.utf8.tsv`.

Three parts of that standardisation are worth knowing, because they
decide how you write a name in the first place:

* **Subscript letters come in two glyph families**, and the firmware
  picks per item: lower case maps to the parenthesised block
  (`$_p$` → ⒫), upper case to the circled one (`$_B$` → ⓑ). Write the
  subscript the ordinary LaTeX way in either case; a mixed run lands
  exactly as firmware spells it, e.g. `r$_{Bohr}$` → `rⓑ⒪⒣⒭`. A
  fallback also tries the other family when a name uses one uniformly.
* **Superscript letters split the same way** one block lower, and here
  the ordinary LaTeX spelling and the firmware spelling differ: write
  `1024$^n$` and the standardised form is `1024ⁿ` (U+207F), while
  firmware's `STD_SUP_n` decodes to `1024⒏` (U+248F). rejig leaves
  that codepoint alone: `charset.go`'s `unicodeExtensions` only
  records that the C47 paints a superscript n in a slot Unicode calls
  "digit eight full stop", so the same fallback covers it, and the
  prose stays readable.
* **Stacked markers**: the single codepoint written for a whole
  cluster on `Draw`, `cpxSlv`, `realSlv`, `∫`, `HOME` and `MyM`, are
  matched from the idioms the manual writes,
  `\cmd{cpxSlv$^x_y$}` and `\cmd{Draw\(_\mathrm{y}^\mathrm{x}\)}`.
  RefDB47 exports these as the literal ASCII cluster rejig uses
  (`Draw_y^x`), so without the translation the prose would have to
  contain the ASCII too.
* **`\_` and `\^` are literal characters**, not sub/superscript
  markers. Firmware names really do contain them, `TRG_C47`,
  `SIM_EQ`, `'γ_Brent'` among them, so they are parked on sentinels while the
  sub/superscript steps run.

Usage:

```sh
make refdb47-data                                 # populate items.utf8.tsv
make refdb47-check-commands                       # default chapter: tex/30-fnref.tex
make refdb47-check-commands CHAPTER=tex/12-stats.tex
```

The checker reports seven kinds of finding:

* **UNKNOWN**: resolved standardised form not in the catalog, and no
  recognised trailing-argument shape rescues it either (see ARG,
  below). Likely typo, rename, or notation drift. Exits 1.
* **MENU-ARRAY**: a `\menu{}` / `\menuat{}` argument that names a
  `softmenus.c` array identifier instead of the name the menu is
  *displayed* under. The message gives the display name to use.
  Exits 1. See *Two namespaces for one menu* below.
* **MENU-UNKNOWN**: a `\menu{}` / `\menuat{}` argument that is
  neither a display name nor a known array identifier. Exits 1.
* **FLAG-UNKNOWN**: a `\flag{}` argument naming neither a flag nor a
  setting a flag backs. Exits 1. See *The flag namespace* below.
* **UNRESOLVED**: standardisation met LaTeX it does not cover
  (e.g. `\lceil`). Extend the `_LATEX_MAP` /
  `_COMBINING` / `_MATHBB` dicts in
  `tools/refdb47-check-commands.py`. Informational only.
* **ARG**: the argument is a known name plus a recognised
  trailing-argument shape (`\cmd{FIX\,n}`, `\cmd{D.MAX = 64}`,
  `\cmd{IPGRP1\,3}`), the manual's own documented idiom for writing a
  command that takes a value, not an error. See `strip_arg_suffix` in
  `tools/refdb47-check-commands.py`. Informational only.
* **GAP**: catalog name never referenced in any scanned chapter.
  Informational; the manual is a tutorial, not a complete catalogue.
* **CANDIDATE** (`--strict-cmd` only): a `\cmd{}` whose
  argument matches a softmenu name but no catalog name, i.e. it
  should probably be `\cmdmenu{}`. Off by default, because the
  lenient mode deliberately accepts the union.

`tools/cmd-ignore.txt` whitelists `\cmd{...}` calls that should be
excluded from the check (typographic uses that have no firmware
counterpart). One standardised form per line, `#` for comments.
`tools/menu-ignore.txt` does the same for `\menu{}` / `\menuat{}`, and
`tools/flag-ignore.txt` for `\flag{}`. Three files on purpose:
exempting a string as a menu or flag name must not also exempt it as a
command name.

### A finding is a question, not a verdict

When the checker reports a name, two things can be wrong: the document
or the checker. Its tables were written by hand, and a hand-written
table has holes, so the second is as likely as the first.

Before any prose changes, trace the name to the firmware and quote a
path and line: `items.c` for what an item is called, `fonts.h` for what
a glyph is, `defines.h` for a flag. If the source supports the prose,
the **checker** is what changes.

Do not settle it from `items.utf8.tsv`. That file is the decoded
string, and the decode is lossy about intent: the firmware expresses
"subscript" by picking a different codepoint, so a name that reads
`ⅈ⊚` says nothing about whether the ring is lowered. `STD_SUB_SUN` in
`fonts.h` does.

One signal is worth watching. A round of corrections that changes
several documents and no tool is suspect, because the tool is the part
built by hand. On 2026-09-23 a round changed five chapters and nothing
else, and one of the five was wrong: `\cmd{$\bm{i}_\odot$}` was
flattened to `$\bm{i}\odot$` on the strength of the decoded string,
against `items.c:3903`, which builds the name from `STD_op_i
STD_SUB_SUN`. The contributor who reported it had the calculator in
front of him.

### The flag namespace

`\flag{}` is checked against a third set, built from the item rows
through which the firmware reaches a flag: `fnGetSystemFlag` for a
system flag (the `SFL_` items, `CAT_SYFL`), `SetSetting` and
`fnFlipFlag` for the settings a flag backs, `fnLongPressSwitches` for
the shift-cycle choices, plus the lettered flags from
`data/flags.utf8.tsv`, which no item names.

A flag therefore often has two spellings, and both are accepted: the
system-flag item and the setting item give `FLAG_PRTACT` the names
`⎙ACT` and `PRNTR`. What is *not* accepted is a name the firmware
never shows. The first run over the manual corrected nine such
arguments, among them a `PRINTS` that should have been `PRNTR`, an
`fg.OFF` where the third long-press choice is `fg.GR`, a `RADIX,` /
`RADIX.` pair that is the `RADIX` soft menu, and a `RUNIO` engaging a
serial subsystem that no flag and no command engages.

Two arguments that fail are commands rather than flags. `HIDE` and
`LEAP?` both appear in ch. 29's flag tables, and both are items
(`fnHide` takes a value, `fnIsLeap` is a predicate). `\cmd{}` is the
macro for those.

### Two namespaces for one menu

RefDB47's `menu.name` is the firmware's **C array identifier**, taken
from the `menu_FOO[]` arrays in `softmenus.c`. It is the correct key
for looking up pages and slots, and the wrong string to print in the
manual. The displayed name is on the matching `MNU_FOO` item row,
in `softmenu_name`:

| array (`menu.name`) | displayed (`MNU_*` item) |
|---|---|
| `PARTS` | `REAL` |
| `IO` | `I/O` |
| `CONST` | `CNST` |
| `Misc` | `Misc:` |
| `PLOTTING` | `PLOT` |
| `TRI` | `TRIG` |

**35 of the 140 arrays differ.** The join needs `UPPER()` on both
sides, since the `MNU_` item is frequently uppercased relative to its array
(`Misc` takes `MNU_MISC`), but exact match must win first, or the
genuinely distinct `MNU_ALPHA_OMEGA` (`Α…Ω`) and `MNU_alpha_omega`
(`α…ω`) get conflated.

Two consequences worth internalising:

1. Naming a menu by its array identifier is a **silent** error. The
   PDF builds, the prose is fine, and the reader hunts for a label
   that is nowhere on the machine. This check exists because exactly
   that shipped: `\menu{IO}` and `\menu{CONST}` ×2 were live in the
   manual until 2026-08-15.
2. An empty result from `WHERE name LIKE '%FOO%'` proves only that no
   *array* is called FOO. It is not evidence that the menu does not
   exist. Check both columns before concluding anything is absent.

### Future starred form

`\cmd*{ITM_FOO}` is reserved as an escape hatch for citing C-source
enum names directly in prose. Not yet implemented in the macro;
when added it will use xparse's `\NewDocumentCommand{\cmd}{s m}`
and the checker already extracts the starred form for `enum_name`
lookup.

### Source inside a comment

A `\cmd`, `\menu`, `\key` or `\msg` on a commented line is reported
under **COMMENTED** and never fails the run. A comment is what LaTeX
takes as one: the first `%` that a backslash does not escape, with
`\\` counted as a line break rather than an escape.

That is what a comment is for. A chapter may park the wording for a
change the firmware has not made yet, or keep an example of a name the
document deliberately does not use, and neither is a defect in the
document as it is typeset. The names still appear in the run, so nobody
loses sight of them, and the count is in both STATS lines.

### A manual branch that follows a feature firmware

`LaTeX-Units` and `LaTeX-FIN` export their tables from the firmware they
document, not from master, so each lags master by whatever has merged
since it forked. The text they inherit from master then names things
their own tables cannot resolve.

Those names go in `tools/cmd-ignore-feat.txt` and
`tools/menu-ignore-feat.txt`, one per line with the merge request that
added them upstream after the `#`:

```
EXPFLn   # 0dd1577af, flags in .d47 files; absent from units/algebra
```

The checker reports them under **FEAT** with that note and does not count
them as unknown, so the branch keeps a green gate and a new mistake in
its own text is still visible. An entry whose name the firmware does
provide is reported under **STALE-FEAT**: the branch has caught up and
the entry belongs deleted.

Both files are empty on master and stay so. They are statements about one
branch's firmware lag, never about the manual, so they are not merged
back.

## `\key{}` / `\fkey{}` / `\gkey{}` + the key checker

The command checker validates command *names*, it states nothing about
key *legends*. That gap is how a mis-decoded `\fkey{xⅢ}` (for `x²`)
and a set of C47-only trig keys both reached the PDF.
`tools/refdb47-check-keys.py` closes it against
`docs/refdb47/data/keyboard.utf8.tsv`.

```sh
make refdb47-check-keys                  # scans every tex/*.tex
```

**The semantics are easy to get backwards.** `\fkey{ENTER}` means
"press **f**, then the key legended ENTER", so the argument names the
key's *primary* legend and the macro name states which shift precedes
it. So an argument being a primary legend is correct, not a mismatch.
What the checker therefore asks is whether the named key exists on the
keyboard the manual is written for. Since `01-introduction.tex` states
the manual is written primarily from the R47's perspective, it
defaults to the R47 family.

* **C47ONLY**: the legend is primary on C47/DM42 but absent from the
  R47, i.e. an instruction the reader cannot follow on the machine the
  book is about. Exits 1.
* **UNKNOWN** (`--strict` only): the legend matches no keyboard at
  all. Off by default because many legitimate arguments are not
  keyboard legends (`F1`…`F6` soft-keys, prose like
  `\key{any key}`, maths symbols).

A deliberate cross-family reference, "on the C47 this is g+SIN", is
legitimate. Whitelisting it *by legend* would hide every genuine
C47-ism on that key, so it is marked **per line** instead, where the
intent is visible to a reader:

```latex
the rectangular constructor is \gkey{SIN}; ...  % keys-ok: C47 difference
```

## `tex/firmware.tex`: which firmware this edition describes

A released PDF outlives the checkout that built it, so "which firmware
does this document describe?" has to be answerable from the document
itself. `tex/firmware.tex` defines three hand-maintained macros:

```latex
\newcommand{\fwVersion}{00.109.04.00b0}
\newcommand{\fwCommit}{057b62fc06}
\newcommand{\fwDate}{2026-08-03}
```

They are stamped on page 2 under the *About this manual* box, and
*Reference-data provenance* in `tex/33-resources.tex` repeats them.

**Refresh them whenever RefDB47 re-ingests a new firmware tag**, from
the `dep/c47` submodule:

```sh
cd <refdb47>/dep/c47
git describe --tags                    # -> \fwVersion
git log -1 --format=%h                 # -> \fwCommit
git log -1 --format=%cd --date=short   # -> \fwDate
```

### `make refdb47-check-stamp`: is the stamp still true?

A stale stamp builds cleanly and misidentifies the release, which is
the one real cost of hand-maintaining it. This catches that:

```sh
make refdb47-check-stamp
```

It takes the facts from RefDB47's `db_meta`, what was *ingested*,
so it matches the exported TSVs, and dates that commit from the
`dep/c47` submodule. It needs a RefDB47 checkout; without one it exits
2 with a message.

* **STALE**: a macro disagrees with RefDB47. Exits 1.
* **INFO**: something could not be checked, or `db_meta` and the
  submodule's current HEAD disagree. The latter means *RefDB47* needs a
  re-ingest and is not a stamp problem, so it does not fail the run.
* Exit 2 is a setup error: neither source reachable, or the macros are
  missing from `tex/firmware.tex`.

Local-only. `make pdf` never needs RefDB47, and this target is
deliberately not wired into it.

## `\rpnprogram{NAME}` + the program checker

RPN programs that should be verified live under `tex/programs/<NAME>/`:

```
tex/programs/SQ/
├── program.tex        # listing in rejig's own spelling, from `rejig -t latex`
└── meta.toml          # name, description, mode, [[case]]s with stack_in/expect_stack
```

In a chapter:

```latex
\rpnprogram{SQ}
```

The macro `\input`s `programs/<NAME>/program.tex` inside an `rpncode`
environment. Unlike an inline `rpncode` block it is generated, not
transcribed: `rejig -f p47 -t latex` emits exactly this shape, so the
listing shows rejig's own op spelling and one program step per
line. Regenerate with `make refdb47-regen-programs`.

Running the checker:

```sh
make refdb47-check-programs              # default: tex/programs/
make refdb47-check-programs              # restrict via the script's --only flag
```

The driver `tools/refdb47-check-programs.py`:

1. Strips LaTeX wrapping from `program.tex` (`\\`, `\rpntab`, `%`
   comments) via `tools/lib/rpn_strip.py`.
2. Runs `rejig -f utf8 -t p47 - -o /tmp/<NAME>.p47`.
3. For each `[[case]]`: generates a Jim Tcl `.d47` script that sets
   DRG mode, preloads the stack, `readp`s the .p47, `xeq`s the
   program, and captures the X register via `tsvfn` + `xeq ⎙x`.
4. Runs `t47 --headless --script <file>` from the c43 source root
   (it needs `res/c47_pre.css` relative to cwd).
5. Takes the TSV from t47's cwd, parses X, compares to
   `expect_stack[0]` within the per-case `tolerance`.

### meta.toml schema

```toml
name = "SQ"
description = "Square the X register without touching Y."

[mode]
drg = "DEG"            # DEG | RAD | GRAD

[[case]]
name = "two-squared"
stack_in = [2]              # X, Y, Z, T preload (last = top)
expect_stack = [4.0]        # X, Y after run (shorter list allowed)
tolerance = 1e-30
```

### Prerequisites for the checker

* `rejig` on `$PATH`: the RPN translator
  ([source](https://tangentsoft.com/rpn/)).
* The c43 `t47` headless build, on `PATH` as `t47` or `t47.sh`, at the
  repository root, or given via `T47_BINARY` or `--t47 PATH`.

Without those, the checker exits 2 (setup error). The PDF build is
unaffected, `\rpnprogram{NAME}` always renders.

### Prototype limitations

* **Stack-in / stack-out only.** `INPUT 'a'`-style interactive
  prompts aren't supported (they don't drive cleanly from a headless
  Tcl script). Restructure programs to take stack arguments.
* **X register comparison only.** Multi-register output checks
  (Y, Z, T) aren't implemented yet; extend the driver if needed.
* **`tsvfn` 10-char filename limit.** Internal detail handled by the
  driver: the TSV is written to t47's cwd with a short name and
  copied into the per-case tempdir.

## `tools/refdb47-emit-tex.py`: LaTeX snippet generation

The checkers above *validate* the manual against RefDB47 data. The
emit tool *generates* LaTeX snippets from the same TSVs so chapter
authors do not hand-write tables that RefDB47 already defines.

Four sub-commands:

```sh
# Per-layout key bindings for a verb (default: all 10 layouts).
tools/refdb47-emit-tex.py key-reach .d
tools/refdb47-emit-tex.py key-reach SOLVE --layouts C47,R47f_g

# Side-by-side menu page comparison.
tools/refdb47-emit-tex.py menu-pages TRG_C47 TRG

# Per-key reference table for one layout (37+ rows).
tools/refdb47-emit-tex.py layout C47 --style table

# TikZ keyboard sketch scaffold (coordinates need hand-tuning).
tools/refdb47-emit-tex.py layout C47 --style sketch

# Compact "everywhere this verb appears" summary.
tools/refdb47-emit-tex.py verb-card SOLVE
```

Each writes a ready-to-`\input` tabularx / TikZ snippet to stdout
(or to `-o FILE`). Output is preceded by a `% Auto-generated by …`
comment so a future reader can re-run the same command to refresh.

Cache modes:

- **default**: the tracked `docs/refdb47/data/*.utf8.tsv`.
- `--refresh`: run `make refdb47-data` first, which rewrites those
  tables.
- `--source firmware`: a fresh `tools/refdb47 export tsv` in a tempdir,
  leaving the tracked tables alone.

Makefile aliases (matching the checker rules):

```sh
make refdb47-emit-key-reach VERB=.d
make refdb47-emit-menu-pages MENU_A=TRG_C47 MENU_B=TRG
make refdb47-emit-layout LAYOUT=C47 STYLE=table
make refdb47-emit-verb-card VERB=SOLVE
# pass extra flags via EMITFLAGS, e.g.
make refdb47-emit-layout LAYOUT=C47 STYLE=sketch \
  EMITFLAGS='--output=tex/figures/c47-keyboard.tex'
```

Tracked vs. ephemeral output: snippets are emitted to stdout by
default and intended to be **pasted into prose** (the
`% Auto-generated …` comment surfaces the regeneration recipe at
the use site). Long-lived snippets, a keyboard sketch for one, can
be staged to a tracked path via `-o` and committed alongside the
chapter edit, paralleling the `\menuimage{}` PNG-staging convention.

## CI

The `manual` job in the repository's `.gitlab-ci.yml` runs `make -C
docs/manual pdf` for merge requests and branch pushes that touch
`docs/manual/`, `docs/styles/` or `docs/refdb47/data/` (the
`.manual-source-changes` anchor), and keeps the PDF as an artifact for
a week. It needs TeX Live and nothing else: the fonts come from
`res/fonts/`, and every file the PDF needs is tracked.

The checkers are not run in CI. `refdb47-check-commands` and
`refdb47-check-keys` need only Python and the tracked tables;
`refdb47-check-programs` needs `rejig` and a `t47` build, and
`refdb47-check-stamp` a RefDB47 checkout.

## See also

* [`the CLI usage guide`](https://gitlab.com/raprism/refdb47/-/blob/main/doc/usage.md): the RefDB47 CLI reference.
* [`integration-latex-wiki.md`](https://gitlab.com/raprism/refdb47/-/blob/main/doc/integration-latex-wiki.md): the matching consumer guide on the RefDB47 side.
* [`../manual/doc/authoring.md`](../manual/doc/authoring.md): the manual's contributor orientation, with the short-form recipes for everything above.
* [`../manual/README.md`](../manual/README.md): the manual's build and file inventory.
* [`../authoring.md`](../authoring.md): the writing conventions both document families share.
