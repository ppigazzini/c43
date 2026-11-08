# C47/R47 rules for contributed code

Code that ignores this file is rejected without review.

We are tired of repairing house style by hand in merge requests. Every rule below has been written out for a contributor at least once, and most of them many times
over. None of it is a preference and none of it is new. It is already true of the tree you are about to change, and the tracked `.clang-format` at the repository root
enforces the mechanical part of it. Read this file in full before your first edit.

This applies to human and automated contributors alike. If you are an agent, this file is your brief and it outranks your own habits.

## 1. The change itself

- **Minimal diff.** Change what the task requires and nothing else. Keep the surrounding names, spacing, brace placement and comment wording exactly as they are.
- **Never reformat a file you touch.** A whitespace change made across a functional merge request hides the real change. Formatting is its own merge request, on its own.
- **A LaTeX source line runs to at most 160 columns.** This applies to every LaTeX source file, `.tex` in the manual and `.ltx` in the notes. No one needs 80 or
  100 any more, but a line wider than an editor window is only readable through soft wrap, and then the reader no longer meets the file's own line breaks. Break
  a longer line at the last sentence end before column 160, or at the last space before it where the sentence runs on. A table row can stay on one long line:
  split, it no longer lines up with the rows around it.
- **Never reflow a LaTeX source file or .md note for a word correction.** Where an edit only corrects words, without restructuring a sentence or changing more than that,
  edit the words in place: remove them, replace them, add them, wherever they belong. Every line break that was in the file before stays where it was, the
  edited line is left as long or as short as the edit made it, and no neighbouring line is split, joined or re-measured, and no text is moved to another line to tidy the width. One edited line is one line in the
  diff. Such a line may grow past 160 up to 220 columns before it is split; past that, split it at the last sentence end before 220, or at the last space before
  it, and leave its neighbours alone. Restructuring a sentence or inserting a new topic may reflow the lines it touches, and no others.
  Despite any other indication in this document or anywhere else, for a LaTeX source file this rule overrides.
- **Documentation follows `docs/authoring.md`.** It is written for human contributors to the manual and the application notes, and it is equally the rule set
  for an agent editing them, e.g. sourcing every claim, the naming macros of `c47names.sty`, British spelling, and `\enquote` for quoted prose.
- **Never rewrite another author's local variables, comments, `printf` text or error strings.** If something reads badly, write a review remark instead of an edit.
- **Grep the tree for the precedent before you write a fix.** Search for the diagnostic text, the warning flag, the failing symbol and the idiom. A mature tree already
  contains the maintainers' answer to most problems, and a second pattern for the same problem is reworked. Report the precedent, or its absence, with the diagnosis.
- **Fresh idiomatic code only in large new blocks.** A new file or a new function follows this document from its first line. An edit inside existing code follows the
  code around it, even where that code is older than these rules.
- **No space in a file name.** A new file, and any file you rename, takes hyphens or underscores between the words. Both are accepted. A file whose name contains a space and which
  the task touches is reported to the maintainer with the name proposed for it, and it is renamed only once they agree. The references to it are corrected in the same change: the
  build scripts, the `.py` and `.ltx` sources, the makefiles and every other place the old name is written. Only the group of files the task touches is renamed. Renaming every other
  file in the tree is its own merge request and is not done along the way, unless the maintainer asks for it.
- **Never hand-edit a generated file.** Everything in `src/generated/` comes out of the generators in `src/generateConstants`, `src/generateCatalogs`,
  `src/generateTests` and `src/generateTestPgms`. Change the generator and regenerate.

## 2. Layout, enforced by .clang-format

The root `.clang-format` is the authority and `clang-format -i src/c47/<file>.c` applies it. These are the parts a reviewer keeps writing out by hand:

- Two-space indent. Spaces only, never a tab.
- Opening brace on the same line, functions included. `else` cuddles onto the closing brace.
- **Braces on every `if`, `else`, `for`, `while` and `do`, even for a single statement.** There is no exception for a one-line body, a `return`, a `goto` or an error
  exit. This is the most common single reason a merge request is sent back.
- One statement per line. No `if(x) return;` written on one line, and no comma operator used as two statements.
- No space before the parenthesis of a control keyword: `if(`, `for(`, `while(`, `switch(`.
- Pointer star against the name: `real_t *value`.
- `case` labels indented inside the `switch`.
- Include order is left as authored. The formatter does not sort it and neither do you.
- A hand-aligned table is protected with `// clang-format off` and `// clang-format on` fences.
- Code column limit is 180, however a code line is never wrapped for length. Not to be conflated with comment width in section 8.

## 3. Decimal arithmetic

The arithmetic is the whole point of this calculator. This section is not negotiable.

- **Never call decNumber, decQuad or decDouble directly.** Use the wrappers in `src/c47/realType.h`: `real34Add`, `real34Multiply`, `real34Compare`, `realDivide` and
  the rest. They type-check their operands through `TO_REAL34_T` and supply the correct context. A bare `decQuadAdd` in a merge request is rejected.
- Types: `real34_t` is the 34-digit result type, `real_t` is the wide working type of up to 75 digits.
- Declare a working real with `REAL_T_PTR` for a frame value or `REAL_T_ALLOC` for a heap value. Every `REAL_T_ALLOC` has its matching `REAL_T_FREE` on every exit
  route, the error routes included. State in the merge request where each one is freed.
- The contexts are `ctxtReal34`, `ctxtReal39`, `ctxtReal51` and `ctxtReal75`, declared in `src/c47/c47.h`. Intermediate work behind a 34-digit result is normally done at
  the mentioned context digits. Context can be changed for a reason and a function that changes any fixed context, saves and restores all four together before returning.
- Before increasing the context digits or using a wider context, perform an error analysis (either backwards or forwards) and try to determine if there is
  a numerically better approach that avoids the increase.
- **The accuracy margin is 34 digits.** A comparator width or a test tolerance is never evidence that a result is accurate: the test suite detects regression, it does
  not certify correctness. An unexplained digit difference is a blocker, reported plainly as unexplained, never sized against a threshold to make it acceptable.
- No `float` and no `double` anywhere on the route to a user-visible numeric result.
- Fixed values come from the generated `const_*` set, `const_1e_6` and `const_1e_24` for example. Never build a constant at run time by parsing a string.
- Long integers are GMP behind the `longInteger*` wrappers in `src/c47/longIntegerType.h`. Every `longIntegerInit` has its `longIntegerFree` on every exit route.

## 4. Radix, locale and files

- Configuration files are written with `.` as the radix mark, always, on every host.
- Display text and TSV output take the radix mark from `RADIX34_MARK_CHAR` and the radix helpers in `src/c47/defines.h`. Never from the host locale.
- Never `%f`, and never `strtof` or `strtod` on user text. The decimal route is the wrapper route.

## 5. Errors, guards and diagnostics

- The error idiom is `displayCalcErrorMessage(ERROR_..., ERR_REGISTER_LINE)` followed by the exit. `src/c47/mathematics/power.c` shows the form.
- Developer detail sits inside `#if (EXTRA_INFO_ON_CALC_ERROR == 1)` with `moreInfoOnError(...)`, and nowhere else.
- Conditional compilation uses `#if defined(X)` and `#if !defined(X)`, not `#ifdef`.
- Console output belongs behind a debug or PC build guard, never on a normal execution route.

## 6. Memory and the hardware

- Allocate through `allocC47Blocks` and `freeC47Blocks`, and GMP through `allocGmp` and `freeGmp`. A bare `malloc` in calculator code hides the allocation from the
  accounting in `src/c47/memory.c`.
- The DM42 stack is small and the calculator reaches deep call chains. That is what the frame and heap macros in `realType.h` are for. Do not declare a wide array or a
  long series of `real_t` values in a frame.
- Flash is for code. QSPI is for constant tables only, never for code.
- Every move of a value from the frame to the heap is a lifetime change. State where it is freed, confirm every exit route frees it, and confirm what a re-entrant
  call does with it. A `static` pointer allocated once behind a NULL check is not a cache. It is one buffer for the whole program, and a second call that starts before
  the first has finished writes over the first call's numbers.
- A hardware build is reported with its C47.pgm flash size.
- **Every set of new items, is gated by an `OPTION_` macro**, defined in the common list at the top of `src/c47/defines.h` and undefined under `//Options common
  to all hardware packages 1-4`, never inside one package block. `OPTION_INFSUMS` is the shape to copy, in `defines.h`, `items.c` and `solver/sumprod.c`: the item table
  row stays, its function becoming `itemToBeCoded`, so the item is struck through on its menu and in the catalogue.
- The merge request reports the package 4 flash figure with the option on and off, `make PKG=4 dmcp_pkg4` each time, and the difference replaces the `?` in the
  `defines.h` comment. The ARM cross toolchain is required for this. A merge request without the figure is rejected. Any other route is a proposal to the project
  owners, never a change.

## 7. Text, glyphs and items

- Display text is UTF-8 in the calculator's own code points. Measure it with `stringByteLength`, `stringGlyphLength` and `stringNextGlyph` from `src/c47/charString.h`.
  Never index a display string by byte and never assume one byte per glyph.
- Program listings and function names use the exact glyphs the calculator itself exports. An ASCII substitute is a defect.
- Item numbers move whenever another merge request is merged. Never hard-code one. Reach a function by its name.

## 8. Comments and written text

Everything about comment text is collected here: what a comment states, how it is laid out, and the words that are refused. The word rules apply equally to merge
request text and commit notes.

### 8.1 What a comment states

- Terse present-tense facts: what the code does, and what the reader cannot work out from the code in front of them. Nothing else.
- No history, no anecdote, no "this used to be", no record of who changed it or when. Git already records that.
- Describe the mechanism, never a metaphor for it. A comment that would be true of any code is not a comment.
- Never personify the calculator. A message is displayed and a test is true or false. The calculator does not want, decide or refuse anything of its own.
- A new function gets the Doxygen block used by the file around it.
- Every `#endif` repeats its condition as a trailing comment: `#endif // (EXTRA_INFO_ON_CALC_ERROR == 1)`.

### 8.2 How a comment is laid out

- Two spaces before a trailing comment.
- Fill toward 160 to 170 columns. Never break a comment at 80.
- A break earlier than that is permitted at about 150 columns, and only when punctuation ends that line. Anywhere else the break comes at 160 to 170.
- A line may run out to 170 to finish on its punctuation rather than break a phrase across the wrap.
- Existing comment text is never reflowed. Reflowing means rewriting the comment in place to these rules, and that is its own merge request.

### 8.3 Words that are refused

British English, plain and direct, present tense. No em-dashes. One idea, one word: a synonym introduced for variety is a defect in a reference document. When a word
below is refused, find the verb that states the mechanism instead of reaching for a synonym.

| Refused | Written instead |
|---|---|
| canon, and every form of it | verified reference |
| bless, and every form of it | verified reference |
| oracle | independent computation |
| dump | capture |
| stand, stands, standing | sits, is written, is at, comes at |
| carry, carries, carrying | shows, is printed with, takes |
| pin, pinned, pinning, in the sense of fixing an expected value | assert the value, the reference cfg, clamp |
| rest, in both senses | stops on, stays on, lands on; and the others, and so on |

The word `carry` is allowed only in the context of an actual `carry flag` and in no other case.

The word `rest` is refused as a word only. `restore`, `restart` and `register` are unaffected.

Three fixed terms. The helper in `conversionUnits.c` is `conversionPartner()` and its callers use that name. Reactive power is `Mvar`, capital M and lower case var, never
MVAr or MVAR, except in a marked quotation. `canonical` in an identifier is `standardise`, as in `standardiseComplex`, with `stdTmp` for a scratch buffer.

These words are refused in prose, that is in merge request text, commit notes and documents. Each one is accepted in a code comment, where it names the construct in
front of the reader.

| Refused in prose | Written instead |
|---|---|
| loop, loops, looping | iterate over, repeat, the iteration |
| pass, passes | reading, round, hand to |
| opener, closer | the opening step, the closing step |
| hold, holds, holding | contains, takes, keeps, is written in |
| say, says | states, reports, is displayed |
| walk, walks, walking | read every entry of, step through |
| sweep, sweeps, sweeping | search, searches, a reading of every entry |

Filler to delete on sight: simply, just, of course, note that, it is worth remembering, better still, actually, basically.

Verbs a machine cannot do, refused wherever the calculator, the code or a register is the subject. Grep for them, do not judge them by impression:

`reads  tells  says  knows  thinks  believes  sees  wants  expects  lives  looks for  hold  holds  holding  carries  learns  decides  understands  lies`

A register contains a value and a person reads it. Where the machine has to be the subject, write what it does mechanically: takes, returns, displays, refuses, reports,
searches, uses, consumes, writes.

## 9. The simulator DSL and the command line

**Use of the `t47` and `c47` command line is expressly forbidden until you have read `res/SCRIPTS/cli_automation_examples.txt` in full, and it is read again, freshly,
at the start of every session.** Not skimmed, not grepped, not recalled from a previous session. Every recurring mistake in scripted runs is already written down in
that file, and a run driven from a memory of it produces a result nobody can trust.

- Drive functions by name: the bare lowercase command, or `xeq` with the catalogue's own case. `item <n>` is the fallback only, for a name that cannot be typed.
- Build the harness with `make simc47 t47`. A bare `make t47` builds the R47 front end instead, which has a different key layout.
- **R47 is for those who have mastered `t47` and `c47` first.** The examples file is C47 flavoured and gives no model table for R47, so every key position in it has
  to be re-derived before a single R47 run means anything. Learn the C47 harness, then move.
- The simulator starts from `backup.cfg` in the working folder unless you give `--reset`, so a run without it measures whatever state was left behind.
- A toggle has no DSL name and never gets one. Drive its system flag instead, with `flag <name> <0|1>`.

## 10. Proof, before you submit

- **Never state runtime behaviour from reading the code.** Build the simulator and prove it. `make simc47 t47`, drive the function by its name, capture the screen.
  `BUILD.md` documents every target.
- Decide an expected value first, then store it. Never store what today's build happens to print.
- A case that cannot be made to fail is not a test. Break the code, watch the case fail, restore the code, rebuild.
- Run the test suite once, at the end of settled work: `make test`, or `make repeattest` while iterating.
- `make test`, `make repeattest` and `make test_asan` regenerate `res/testPgms/testPgms.bin` and write it over the tracked copy. The file's AllOps program contains
  every programmable item, so a new item, a changed parameter type or range, a moved item number or an edit to `src/generateTestPgms` changes it. Commit the
  regenerated file in the same commit as that change, and resolve a conflict on it by running `make testPgms`, never by taking one side. Where the file changes
  although the commit touches neither the item table nor the generator, the tracked copy is stale from an earlier merge: leave the refresh to a merge request of its
  own and restore the file with `git checkout -- res/testPgms/testPgms.bin`.
- - **`src/generated/constantsVerification.txt` is committed only by a project owner, and only at a release tag.** The file is the audit certificate of the
  conversion constants, generated by `src/generateTests/constantsCheck.py` on every testSuite build. It regenerates on every `make test` and its header stamp
  changes each run, so the working copy reads as modified even when nothing it certifies has changed. That is not a change to commit: a contributor restores it
  with `git checkout -- src/generated/constantsVerification.txt` and never commits it. No commit of it is accepted except an owner's at their discression at a release tag or otherwise.
- `make clean` first, then the target, after any branch switch or merge. Stale generated files in `src/generated/` are the usual cause of a build that fails for no
  visible reason, and hand-installing them over the top is not the fix.
- Force no state in a test unless the forced value is what the test is about. State the code establishes itself is left alone: an unforced value is what exposes a
  leak from elsewhere.
- Read the build log for `warning:` as well as for errors.
- The merge request states what changed, where, what proves it, and which claims are measured and which are reasoned.

## 11. What is rejected without review

1. A missing brace on a single-statement `if`.
2. A direct decNumber or decQuad call where a wrapper exists.
3. Reformatting, renaming or comment rewriting outside the task.
4. An edit to a generated file.
5. A behaviour claim with no simulator evidence behind it.
6. An expected value captured from the current build.
7. `float`, `double`, `%f`, `strtod` or the host locale on a numeric route.
8. A hard-coded item number.
9. Tabs, four-space indent, or an opening brace on its own line.
10. A banned word in a comment or in the merge request text.
11. A new item without its `OPTION_` gate, or without its measured package 4 flash figure.

## 12. Git and the merge request history

- **A draft is its author's to fold until review starts.** While a merge request is in first draft, before review comments, the author may fold fixup, amend and reword commits in at any time,
  with `git rebase --autosquash --rebase-merges --keep-base <target>`, and push with `--force-with-lease`. State the new head in the merge request. This applies
  to manual and AI-assisted work alike, since both can happen in the same commit. The rules below apply once the merge request is marked ready for the first time.
- **Commits are not rewritten until the reviewer approves the merge request, and then only to fold in the fixups.** Commits are added during review, and the reviewer
  reads one history from the first reading to the last. A correction to a commit belongs in that commit, and a new decision is a commit of its own.
- **The kind of commit follows from what the correction is.** The test is whether the original commit would have been written so, if the point had been known then.

| The correction | Commit with |
|---|---|
| A fault in a commit's content, and its subject and note are still true | `git commit --fixup=<sha>` |
| A change that makes the commit's subject or note untrue | `git commit --fixup=amend:<sha>`, with the corrected subject and note |
| The subject or note alone is wrong | `git commit --fixup=reword:<sha>` |
| A new decision, a change of approach, a correction across several commits, an adaptation to a newer target branch | an ordinary commit with its own subject and note |
| A whole commit is withdrawn | an ordinary commit that undoes it, with its own subject and the reason in the note; never `git revert` |

- **A merge request with a fixup, amend or reword commit is marked draft** from the push of the first one until they are folded in. The draft mark blocks the merge,
  and review continues on a draft as before.
- **The branch is not force pushed, and the target branch is not merged into it, while a review is open.** The next reading then covers only what changed since the
  last one, and the reading already done still applies. A merge of the target branch makes the fold-in recreate that merge, conflicts included.
- **The author folds the fixups in once the reviewer approves**, with `git rebase --autosquash --rebase-merges --keep-base <target>`, where `<target>` is the merge
  request's target branch as fetched, such as `upstream/master`. The branch keeps its base, and a merge commit in it is recreated. Git before 2.44 needs `-i` as
  well. Then `git push --force-with-lease`, the one force push this section permits. Check that the merge request's comparison with the previous version shows no
  change, state so in the merge request, and mark it ready.
- **An owner folds them in before the merge where the author has not**, on the merge request branch, when the author allowed commits from members who can merge.
  The target branch is never rewritten after a merge: a fixup that reaches it stays there.
- **Never replace a commit with a new one.** Dropping a commit and pushing a fresh one in its place discards the reading already done against it, and the merge
  request then shows a diff nobody has looked at.