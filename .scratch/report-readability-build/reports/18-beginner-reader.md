# Beginner reader's report: ticket 18, the sweep's four faults

The beginner reader (Opus), on 18's first draft: the uncommitted diff in the rrb18 worktree.
It ran `report_claims` on the example's numbers. For the other changes it took its numbers from
12's sweep (`12-sweep.md`, `sweep-7.md`). It wrote no files. Its report as given, cleaned
lightly; [what 18 did](#what-18-did) follows.

## Change 1: a difference keeps its sign (`report_claims.py`)

The example's Effects finding now reads: "…the change in late with staff (Node "staff") from 4
to 6, its 25th to 75th percentile, on the Training and Validation parts: lower, at −0.9279
percentage points (95% interval −1.6013 to −0.2546). Held up on the rows set aside for
checking: −1.885 percentage points (95% interval −3.044 to −0.727)." Decide's line under it
gives the same signs. All three now carry the same sign. That was the fault, and it is fixed.

1. **"lower, at −0.9279"**: "lower" then a minus sign read briefly as a double negative. "The
   change …: lower" also reads as if the change is lower, when late is. "at" rather than "by",
   and the all-negative interval, got me going. A moment.
2. **"Held up …: −1.885 (−3.044 to −0.727)" beside −0.9279**: the check is twice the claim,
   yet "held up". I had to look up "Held up" in `CONTEXT.md`. A few words on the line would
   help. This was there before the diff.
3. **Four decimals beside three on one line.** This was there before the diff.
4. **Within groups**: two forms per site ("north at" and "north lower, at"). No Report prints
   either today (A2).

## Change 2: the unusual-rows caption (`steps_explore.py`)

Describe: "Isolation forest scored 19,665 of the eligible Training rows, leaving out 1,122
with unusable values, and marked the highest-scoring 1% of the rows it scored, rounded up: 197
rows." This answers the sweep's "208 or 197" directly.

5. **"leaving out 1,122 with unusable values"**: "unusable" is undefined, and the Statistics
   guide says "The Toolbox scores all eligible Training rows" (`docs/guide/isolation-forest.md`).
   "Eligible" means complete rows in the outliers module but includes incomplete ones in the
   caption.
6. **Explore's version of the table** lists the later parts' marked rows too, with a `part`
   column. So it holds more than 197 rows, and the caption never gives the later count. The
   number the fix adds disagrees with the table it captions. Stuck, for a reader who counts.
7. **"All rows remain in that dataset. It scored 13,940 later rows."**: "It" follows "that
   dataset" but means the scorer.

## Change 3: "About this run" after the findings (`report_overview.py`)

8. **"What the run read, and its notices"**: "notices" is unknown here, and the summary says
   it on runs with none.
9. **What moved under the findings**: the opening holds qualifiers of the findings above it,
   such as "The Confirmation part was opened more than once, so a score read from it may not
   be a fair check", the "comes first" sentence, and the open Proposals. In Evidence I now read
   "Held up" before learning those rows may not be a fair check. In Brief and Decide I never
   see the caveat unless I open a fold whose summary doesn't say a caveat is inside.

## Change 4: the `ranked_for_first` column (`steps_explore_confirmation.py`, `winner_checks.py`)

10. **`ranked_for_first` = True on six rows**: read as "ranked first?". The explanation is the
    last of about seven caption sentences.
11. **"the models the overview ranks when it says which comes first"**: that sentence is
    printed only when the two parts' winners differ, and is folded in Brief and Decide. The
    same sentence is on the Models page, and the graph "How often each model ranks first"
    ranks the same set; the caption names neither.
12. **"each leaderboard's picks"**: a new word. The caption's own first sentence says "each
    leaderboard's winner and the best of each other family in its top slots".
13. **The overview sentence names no column.**

## Things the code doesn't do as described

- **A1.** The brief's sample lines aren't what the Report prints: the how-sure line gives the
  claim's unit and the example's full precision.
- **A2.** `within_groups_text` has no caller in `eda_helper/`; no Report prints it.
- **A3.** Explore's caption miscounts its own table (stop 6). The new test covers only Describe.
- **A4.** The caption can print "1 rows". `wording.count_of` is the one function that writes a
  count with its noun.
- **A5.** The column appears even when no model was checked, while its sentence is added only
  when one was.
- **A6.** "the overview ranks" is narrower than the code: the sentence is on the Models page too.
- **A7.** The overview sentence says only a Segment's best isn't ranked; models scored for the
  Leads aren't either. This was there before the diff.
- **A8.** `tools/copilot_tasks/25-a-report-s-views.toml`'s samples repeat a non-% unit after
  the interval and put n inside it, which `estimate_text` never does. This was there before
  the diff.
- **A9.** `difference_text`'s docstring says "6 staff minus 4 staff"; the tests say "6 staff
  less 4".

## The three costliest stops

1. Stop 6 / A3: Explore's caption counts 197 over a table that holds more.
2. Stop 9: the run's caveats now follow the findings they qualify, folded in Brief and Decide.
3. Stops 10–11: `ranked_for_first` reads as "ranked first", and its caption points to a
   sentence that is often absent.

## Verdict per change

1. Signed difference: fixed. The within-groups half reaches no Report.
2. Unusual-rows caption: fixed for Describe; Explore's count disagrees with its table.
3. "About this run" after the findings: the findings come first, but the run's caveats now
   follow the findings they qualify.
4. `ranked_for_first`: helps a reader who finds the caption; the name and the caption's pointer
   need work.

## What 18 did

- **Stop 9, the costliest**: the move was undone. "About this run" stays before the Principal
  findings, since its notices qualify them, and gets the id `about`, which answers the sweep's
  complaint that it couldn't be cited. Stop 8 goes with it: the summary stays "About this run".
- **Stop 6 / A3 and A4**: Explore's caption also counts the later rows marked, "The scorer
  scored N later rows and marked M of them, listed here too", which answers stop 7's "It" too.
  Both counts go through `count_of`. A test in `test_steps_explore_drift.py` holds it.
- **Stops 10–13, A5 and A6**: the column is now `compared_for_first`, added only with its
  caption sentence. The sentence names the graph and the "comes first" sentence, and uses the
  first sentence's words for the picks. The overview's sentence names the column and says
  "for another reason, such as a Segment's best" (A7).
- **A8**: 25's sample lines changed only where 18's wording changed. The unit and n inside the
  interval are a Copilot eval prompt's hand-written samples, not the Toolbox's output, and stay.
- **A2**: `within_groups_text` is D30's template, built ahead of its caller; it stays.
- **Stops 1–5 and A9**: stops 2, 3 and 5 and A9 were there before the diff and are out of 18's
  scope; stop 1 the reader passed on its own. Stop 5's two senses of "eligible" are noted in
  18's Comments for a later ticket.

## Second read, on the revised wording

The reader read the revised diff and the README fix. First-report stops 6–10, 12, 13 and
A3–A7 are resolved. Its new stops, and what 18 did:

- **"…rounded up, 197 rows."** reads loosely. The colon is back: "rounded up: 197 rows."
- **"marked 151 rows of them"** and **"later rows"**. Now: "The scorer also scored 13,940
  later rows, 151 of them marked and listed here too." The next sentence names the later
  parts.
- **"in the graph of how often each model ranks first"** points to a graph only the Data
  packet holds (stuck). The pointer is gone. The sentence now says the "comes first" sentence
  ranks these where the two parts' winners differ.
- **"the Confirmation scores table"** is no title a reader sees. The overview's sentence now
  says "the compared_for_first column of the Confirmation Topic's table of chosen models", and
  so does CHANGES.
- **"Every compared model is scored here"** beside "compared for first place". It is now
  "Every model fitted is scored here".
- **Not true of the code:** the list left out the best plain fit, which `segments.py` also
  marks where a guided search ran. `RANKED_SENTENCE` now lists it.
- **The 60-word sentence** is split into the list and its pointer.
- **CHANGES over-claimed:** a difference names its direction only where its interval leaves
  out zero. Reworded.
- **README, "those Segments and the Leads they suggest"** read as circular. Now: "the Segments
  the run found and the Leads among them".
- **Kept:** `id="about"` has no visible link to it. The sweep asked for an id to cite, and a
  link is the views' business. The fold's summary not saying caveats are inside, and the
  outliers docstring's "eligible", are out of scope (noted in 18's Comments).

Verdicts: the caption is fixed and its counts agree with the table. "About this run" is fixed.
`compared_for_first` is fixed, with the pointer and list corrected. CHANGES is accurate in
substance. The README line fixes the test.
