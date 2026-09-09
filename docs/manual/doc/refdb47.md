# RefDB47 integration

This wiki uses [RefDB47](https://gitlab.com/raprism/refdb47) to keep
four classes of data in sync with the c47 firmware: menu screenshots,
function-catalog names, keyboard legends, and verifiable RPN program
listings. Each one has a LaTeX macro that anyone can use without
RefDB47 installed, plus a checker tool that uses RefDB47 to validate
what the macros produce.

Contributor-facing recipes (the short version of each workflow, in the
order you meet them while writing a chapter) are in
[`AUTHORS-manual.md`](authoring.md); this file is the long-form
reference behind them.

For the RefDB47-side guide (the CLI, the schema) see
[`refdb47/doc/integration-latex-wiki.md`](https://gitlab.com/raprism/refdb47/-/blob/main/doc/integration-latex-wiki.md)
and
[`refdb47/doc/usage.md`](https://gitlab.com/raprism/refdb47/-/blob/main/doc/usage.md).

## What lives where

| Path | Tracked? | Source | When to refresh |
|---|---|---|---|
| `tex/figures/menus/*.png` | yes | `make refdb47-stage-menu IMG=NAME` | when a new `\menuimage{NAME}` is added |
| `tex/programs/<NAME>/program.tex` | yes | `make refdb47-regen-programs` | when adding/changing a program |
| `tex/programs/<NAME>/meta.toml` | yes | hand-authored | with `program.tex` |
| `input/refdb47/*` | **no** (gitignored) | `make refdb47-data` | optional — only contributors who run the checkers locally need this |
| `input/provenance.tex` | **no** (gitignored) | `make refdb47-data` | optional — adds the database and app-note revisions to *Reference-data provenance*; without it that section falls back to `tex/firmware.tex` |
| `tex/firmware.tex` | yes | hand-maintained | on every firmware-tag bump — it is the only provenance a CI-built release carries |
| `tools/refdb47-check-*.py` | yes | hand-authored | as needed |
| `tools/refdb47-emit-*.py` | yes | hand-authored | as needed |
| `tools/cmd-ignore.txt` | yes | hand-authored | when a typographic `\cmd{...}` use needs whitelisting |

Tracked files build the PDF; the gitignored ones under `input/` feed
the local-only checkers, plus the one optional PDF ingredient
(`provenance.tex`, which the build degrades gracefully without —
see *`input/provenance.tex`* below for what replaces it).

`input/refdb47` is a **symlink** into the sibling RefDB47 checkout's
`output/tsv`, created by `make refdb47-data`; `make refdb47-data-clean`
removes the link and leaves RefDB47 itself alone.

## `\menuimage{NAME}[page][width]` — calculator screenshots

Inline rendering of a static softmenu screenshot inside prose.

```latex
\par\noindent\centerline{\menuimage{TRIG}}
```

The macro family lives in `tex/C47_R47_calc.tex` near `\rpntab`:

* `\menuimage{NAME}` — page 1, default width (`0.45\linewidth`)
* `\menuimagep{NAME}{2}` — explicit page
* `\menuimagepw{NAME}{1}{0.7\linewidth}` — full control

PNGs are read from `tex/figures/menus/<NAME>.<page>.png`. When the
PNG is missing (typo, or contributor without staged data), the macro
renders a framed placeholder noting which menu would appear — the
build still succeeds.

### Adding a new menu image

```sh
# 1. Make sure refdb47 has the BMP/PNG sidecars.
make refdb47-data

# 2. Stage the specific image into the tracked tree.
make refdb47-stage-menu IMG=FOO       # copies input/refdb47/menu_images/FOO.1.png
                                      # → tex/figures/menus/FOO.1.png

# 3. Use it in a chapter.
$EDITOR tex/XX-something.tex          # add \menuimage{FOO}

# 4. Commit FOO.1.png alongside the chapter edit.
git add tex/figures/menus/FOO.1.png tex/XX-something.tex
```

Dynamic softmenus (HOME, MyMenu, the catalog menus) are *not* in the
RefDB47 static export — the c43 dumper skips entries with
`numItems == 0`. There's no PNG to stage; either describe the menu
in prose or use a hand-cropped screenshot via plain
`\includegraphics`.

### What menus exist

`input/refdb47/menu_images.tsv` (after `make refdb47-data`) lists
every available menu name and page count — one BMP and one PNG each,
289 of them as of the current pinned c43 baseline. The count moves
with the firmware, so recount rather than trusting this number:
`wc -l < input/refdb47/menu_images.tsv` (minus the header row).

## `\cmd{NAME}` + the command checker

Six macros name an on-device verb, declared together in
`tex/c47names.sty` — the naming layer the manual shares with the c47
application notes, vendored from the c47 repository
(see [`c47names.md`](c47names.md)).
`tex/C47_R47_calc.tex` loads it and supplies the two index hooks,
since the appnotes have no index:

| macro | renders | index entry | checked against |
|---|---|---|---|
| `\cmd{X}` | `\texttt{X}` | `X` | catalog ∪ softmenu |
| `\cmdi{KEY}{X}` | `\texttt{X}` | `KEY` | catalog ∪ softmenu |
| `\cmdM{$…$}` | `\texttt{…}` | none (math-safe) | catalog ∪ softmenu |
| `\cmdmenu{X}` | soft-key cap (`\mkey`) | `X (menu)` | softmenu only |
| `\cmdmenui{KEY}{X}` | soft-key cap | `KEY (menu)` | softmenu only |
| `\cmdmenuM{$…$}` | soft-key cap | none (math-safe) | softmenu only |

The `M` forms exist only to suppress index emission for math-mode
arguments — the index cannot take `$…$` in a key.

The `i` forms decouple the index key from what is typeset. Reach for
them when a name contains one of makeindex's four metacharacters ---
`|` `!` `"` `@` --- which several C47 names do: `|x|`, `x!`, `f"`.
Each fails *silently* and differently when left unquoted: a rejected
entry, a stray sub-entry, or a literal `NAME|hyperpage` with a dead
page number. So the gate for these is `tex/commands.ilg`, not this
checker --- the names are right, only the key is wrong. Quote by
doubling behind a `"`: `\cmdi{x"!}{x!}`, `\cmdi{"|x"|}{|x|}`,
`\cmdi{f""}{f"}`. The checker reads the second group and treats the
call exactly as the base macro, so coverage is unchanged. The full
rationale --- including why these take two mandatory arguments rather
than an optional key --- is in the macro comment.

`tools/refdb47-check-commands.py` reads every such call in a chapter,
canonicalises LaTeX-math markup (`$\alpha$` → α, `$\bar{x}$` → x̄,
`^{-1}` → ⁻¹, etc.), and looks the result up in
`input/refdb47/items.utf8.tsv`.

Three parts of that canonicalisation are worth knowing, because they
decide how you write a name in the first place:

* **Subscript letters come in two glyph families**, and the firmware
  picks per item — lower case maps to the parenthesised block
  (`$_p$` → ⒫), upper case to the circled one (`$_B$` → ⓑ). Write the
  subscript the ordinary LaTeX way in either case; a mixed run lands
  exactly as firmware spells it, e.g. `r$_{Bohr}$` → `rⓑ⒪⒣⒭`. A
  fallback also tries the other family when a name uses one uniformly.
* **Stacked markers** — the single codepoint standing for a whole
  cluster on `Draw`, `cpxSlv`, `realSlv`, `∫`, `HOME` and `MyM` — are
  matched from the idioms the manual actually writes,
  `\cmdM{cpxSlv$^x_y$}` and `\cmd{Draw\(_\mathrm{y}^\mathrm{x}\)}`.
  RefDB47 exports these as the literal ASCII cluster rejig uses
  (`Draw_y^x`), so without the translation the prose would have to
  carry the ASCII too.
* **`\_` and `\^` are literal characters**, not sub/superscript
  markers. Firmware names really do contain them — `TRG_C47`,
  `SIM_EQ`, `'γ_Brent'` — so they are parked on sentinels while the
  sub/superscript passes run.

Usage:

```sh
make refdb47-data                                 # populate items.utf8.tsv
make refdb47-check-commands                       # default chapter: tex/30-fnref.tex
make refdb47-check-commands CHAPTER=tex/12-stats.tex
```

The checker reports seven kinds of finding:

* **UNKNOWN** — resolved canonical form not in the catalog, and no
  recognised trailing-argument shape rescues it either (see ARG,
  below). Likely typo, rename, or notation drift. Exits 1.
* **MENU-ARRAY** — a `\menu{}` / `\menuat{}` argument that names a
  `softmenus.c` array identifier instead of the name the menu is
  *displayed* under. The message gives the display name to use.
  Exits 1. See *Two namespaces for one menu* below.
* **MENU-UNKNOWN** — a `\menu{}` / `\menuat{}` argument that is
  neither a display name nor a known array identifier. Exits 1.
* **UNRESOLVED** — canonicalisation hit LaTeX it doesn't know
  (e.g. `\lceil`). Extend the `_LATEX_MAP` /
  `_COMBINING` / `_MATHBB` dicts in
  `tools/refdb47-check-commands.py`. Informational only.
* **ARG** — the argument is a known name plus a recognised
  trailing-argument shape (`\cmd{FIX\,n}`, `\cmd{D.MAX = 64}`,
  `\cmd{IPGRP1\,3}`) — the manual's own documented idiom for writing a
  command that takes a value, not an error. See `strip_arg_suffix` in
  `tools/refdb47-check-commands.py`. Informational only.
* **GAP** — catalog name never referenced in any scanned chapter.
  Informational; the wiki is a tutorial, not a complete catalogue.
* **CANDIDATE** — `--strict-cmd` only: a `\cmd{}`/`\cmdM{}` whose
  argument matches a softmenu name but no catalog name, i.e. it
  should probably be `\cmdmenu{}`. Off by default, because the
  lenient mode deliberately accepts the union.

`tools/cmd-ignore.txt` whitelists `\cmd{...}` calls that should be
excluded from the check (typographic uses that have no firmware
counterpart). One canonicalised form per line, `#` for comments.
`tools/menu-ignore.txt` does the same for `\menu{}` / `\menuat{}`, and
is a separate file on purpose — exempting a string as a menu name must
not also exempt it as a command name.

### Two namespaces for one menu

RefDB47's `menu.name` is the firmware's **C array identifier**, taken
from the `menu_FOO[]` arrays in `softmenus.c`. It is the correct key
for looking up pages and slots, and the wrong string to print in the
manual. The displayed name lives on the matching `MNU_FOO` item row,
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
sides — the `MNU_` item is frequently uppercased relative to its array
(`Misc` carries `MNU_MISC`) — but exact match must win first, or the
genuinely distinct `MNU_ALPHA_OMEGA` (`Α…Ω`) and `MNU_alpha_omega`
(`α…ω`) get conflated.

Two consequences worth internalising:

1. Naming a menu by its array identifier is a **silent** error. The
   PDF builds, the prose reads fine, and the reader hunts for a label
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

## `\key{}` / `\fkey{}` / `\gkey{}` + the key checker

The command checker validates command *names*; it says nothing about
key *legends*. That gap is how a mis-decoded `\fkey{xⅢ}` (for `x²`)
and a set of C47-only trig keys both reached the PDF.
`tools/refdb47-check-keys.py` closes it against
`input/refdb47/keyboard.utf8.tsv`.

```sh
make refdb47-check-keys                  # scans every tex/*.tex
```

**The semantics are easy to get backwards.** `\fkey{ENTER}` means
"press **f**, then the key legended ENTER" — the argument names the
key's *primary* legend and the macro name says which shift precedes
it. So an argument being a primary legend is correct, not a mismatch.
What the checker therefore asks is whether the named key exists on the
keyboard the manual is written for. Since `01-introduction.tex` states
the manual is written primarily from the R47's perspective, it
defaults to the R47 family.

* **C47ONLY** — the legend is primary on C47/DM42 but absent from the
  R47, i.e. an instruction the reader cannot follow on the machine the
  book is about. Exits 1.
* **UNKNOWN** — `--strict` only: the legend matches no keyboard at
  all. Off by default because many legitimate arguments are not
  keyboard legends (`F1`…`F6` soft-keys, prose like
  `\key{any key}`, maths symbols).

A deliberate cross-family reference — "on the C47 this is g+SIN" — is
legitimate. Whitelisting it *by legend* would hide every genuine
C47-ism on that key, so it is marked **per line** instead, where the
intent is visible to a reader:

```latex
the rectangular constructor is \gkey{SIN}; ...  % keys-ok: C47 difference
```

## `input/provenance.tex` — what the reference data is made of

A released PDF outlives the checkout that built it, so "which firmware
does this document describe?" has to be answerable from the document
itself. `tools/refdb47-emit-provenance.py` (run automatically by
`make refdb47-data`) writes a small LaTeX snippet recording the c43
commit and tag the firmware tables were parsed from, the RefDB47
commit whose parsers produced the data, and the date of the RJvM
AppNotes xlsx drop the curated descriptions came from.

The c43/RefDB47 pair is read from RefDB47's own `db_meta` singleton
rather than from whatever the sibling checkout happens to have checked
out now — `db_meta` records what was actually ingested, which is what
the exported TSVs reflect.

`tex/33-resources.tex` `\input`s it under *Reference-data provenance*
behind an `\IfFileExists`.

**The gitignored snippet is absent from every CI build**, and every
release is a CI build — so the generated version is a local-only
luxury. What a released PDF actually shows comes from
**`tex/firmware.tex`**, three hand-maintained macros that are tracked:

```latex
\newcommand{\fwVersion}{00.109.04.00b0}
\newcommand{\fwCommit}{057b62fc06}
\newcommand{\fwDate}{2026-08-03}
```

They are stamped on page 2 under the *About this manual* box, and they
are what *Reference-data provenance* falls back to — reporting the
firmware and saying plainly that the database and app-note revisions
are unrecorded, rather than printing nothing.

**Refresh them whenever RefDB47 re-ingests a new firmware tag**, from
the `dep/c47` submodule:

```sh
cd <refdb47>/dep/c47
git describe --tags                    # -> \fwVersion
git log -1 --format=%h                 # -> \fwCommit
git log -1 --format=%cd --date=short   # -> \fwDate
```

### `make refdb47-check-stamp` — is the stamp still true?

A stale stamp builds cleanly and misidentifies the release, which is
the one real cost of hand-maintaining it. This catches that:

```sh
make refdb47-check-stamp
```

It reads truth from RefDB47's `db_meta` — what was actually *ingested*,
so it matches the exported TSVs — and dates that commit from the
`dep/c47` submodule. With RefDB47 unreachable it falls back to
`input/provenance.tex`, which carries the version and commit but no
date, so `\fwDate` goes unchecked and the run says so.

* **STALE** — a macro disagrees with RefDB47. Exits 1.
* **INFO** — something could not be checked, or `db_meta` and the
  submodule's current HEAD disagree. The latter means *RefDB47* wants a
  re-ingest and is not a stamp problem, so it does not fail the run.
* Exit 2 is a setup error: neither source reachable, or the macros are
  missing from `tex/firmware.tex`.

Local-only, like the other checkers. `make pdf` never needs RefDB47 —
verified by building with `input/` removed entirely: 220 pages, stamp
intact — and this target is deliberately not wired into it.

## `\rpnprogram{NAME}` + the program checker

RPN programs that should be verified live under `tex/programs/<NAME>/`:

```
tex/programs/SQ/
├── program.tex        # rejig-canonical listing, generated by `rejig -t latex`
└── meta.toml          # name, description, mode, [[case]]s with stack_in/expect_stack
```

In a chapter:

```latex
\rpnprogram{SQ}
```

The macro `\input`s `programs/<NAME>/program.tex` inside an `rpncode`
environment. Unlike an inline `rpncode` block it is generated, not
transcribed: `rejig -f p47 -t latex` emits exactly this shape, so the
listing carries rejig's canonical op spelling and one program step per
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
   program, and dumps the X register via `tsvfn` + `xeq ⎙x`.
4. Runs `t47 --headless --script <file>` from the c43 source root
   (it needs `res/c47_pre.css` relative to cwd).
5. Reads the TSV from t47's cwd, parses X, compares to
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

* `rejig` on `$PATH` — the RPN translator
  ([source](https://tangentsoft.com/rpn/)).
* The c43 `t47` headless build accessible at
  `../rpncalculators--c43-worktree-branch/t47` (or via `--t47 PATH`).

Without those, the checker exits 2 (setup error). The PDF build is
unaffected — `\rpnprogram{NAME}` always renders.

### Prototype limitations

* **Stack-in / stack-out only.** `INPUT 'a'`-style interactive
  prompts aren't supported (they don't drive cleanly from a headless
  Tcl script). Restructure programs to take stack arguments.
* **X register comparison only.** Multi-register output checks
  (Y, Z, T) aren't implemented yet; extend the driver if needed.
* **`tsvfn` 10-char filename limit.** Internal detail handled by the
  driver — the TSV is written to t47's cwd with a short name and
  copied into the per-case tempdir.

## `tools/refdb47-emit-tex.py` — LaTeX snippet generation

The checkers above *validate* the manual against RefDB47 data. The
emit tool *generates* LaTeX snippets from the same TSVs so chapter
authors don't hand-write tables that RefDB47 already pins down.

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

- **default** — read `input/refdb47/*.utf8.tsv` (run `make
  refdb47-data` first if the cache is missing).
- `--refresh` — run `make refdb47-data` first, then read.
- `--source firmware` — bypass the cache: shell out to
  `tools/refdb47 export tsv` into a tempdir and read from there.
  Use when c43 has just been pulled and the cache is stale.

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
the use site). Long-lived snippets — like a keyboard sketch — can
be staged to a tracked path via `-o` and committed alongside the
chapter edit, paralleling the `\menuimage{}` PNG-staging convention.

## CI

GitLab CI builds the PDF on `LaTeX` pushes, MR events, and `main`
pushes (the last also uploads a package and cuts a Release), gated on
diffs touching PDF-relevant paths — the `.pdf-source-changes` anchor
in `.gitlab-ci.yml` is the source of truth for that gate:
`tex/**/*.tex`, `tex/**/*.sty`, `tex/.latexmkrc`, `tex/figures/**/*`,
`tex/programs/**/*`, `Makefile`, `.gitlab-ci.yml`. Note what is *not*
listed: a commit touching only `*.md`, `docs/`, or `tools/` skips the
pipeline entirely, so documentation work never cuts a PDF release.

CI uses the texlive base image plus a c43 clone for the display fonts;
no Python / pixi / RefDB47 needed, because every PDF-required file is
tracked in git.

The checkers (`refdb47-check-commands`, `refdb47-check-keys`,
`refdb47-check-programs`) are local-only — running them in CI would
require pixi + RefDB47 + the c43 t47 binary, which isn't worth the
image bloat for a content-quality lint that contributors already run
locally. `refdb47-emit-provenance` is in the same position: `input/` is
gitignored, so CI never has `input/provenance.tex`. That is why
`tex/firmware.tex` is tracked and hand-maintained — a CI-built PDF
still names its firmware, and only a local `make refdb47-data && make
pdf` adds the database and app-note revisions on top.

## See also

* [`refdb47/doc/usage.md`](https://gitlab.com/raprism/refdb47/-/blob/main/doc/usage.md) — RefDB47 CLI reference.
* [`refdb47/doc/integration-latex-wiki.md`](https://gitlab.com/raprism/refdb47/-/blob/main/doc/integration-latex-wiki.md) — the matching wiki-consumer guide on the RefDB47 side.
* [`AUTHORS-manual.md`](authoring.md) — contributor orientation; the short-form recipes for everything above.
* [`../tex/README.md`](../README.md) — build, file inventory, CI.
* [`../tex/CLAUDE.md`](https://gitlab.com/h2x/c47-wiki/-/blob/main/tex/CLAUDE.md) — wiki contributor conventions.
* [`../tex/TODO.md`](https://gitlab.com/h2x/c47-wiki/-/blob/main/tex/TODO.md) — open tasks.
