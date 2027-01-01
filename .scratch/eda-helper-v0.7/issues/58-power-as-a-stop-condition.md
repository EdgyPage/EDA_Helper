# 58 · Power as a stop condition

Type: research
Status: resolved
Blocked by: 53

Design decisions · [D55](../decisions.md#d55---when-one-model-replaces-another), [D65](../decisions.md#d65---patterns-and-segments-are-looked-for-on-every-training-row), [D77](../decisions.md#d77---what-judges-a-small-table), [D78](../decisions.md#d78---power-is-asked-once-at-the-final-check)

The scripts, marks and results named here are on the branch `claude/research-v07-dp-search-c589e7`, at `31de915d`.

## Answer

**The user's decision, 2026-12-31.** Asked whether the rule should be built at the final check only and on by default, or
dropped, with the figures below before them: **"Yes, final check only"**. Asked which level, with the two side by side:
**"80%"**.

**No form of the rule is shown to raise recovery.** At the final check it is a trade: far fewer models served on tables with nothing in them and a sentence that says how many rows would do, against some small true models sent back where rows are few. From 2,500 rows up it changed no table of 400.

*For 15, the router, where the search chooses what serves:*

1. **One more question at the final check.** Wherever a candidate would stand in place of the average, and for whatever
   is served at the very end, the search asks whether this table's Validation rows had the level's chance of confirming
   it. In 53's `judging.served` those are the calls of `beats` with the average as the model that stands: the plain
   reference, the slopes or the set for the average where the one model didn't prove itself, and the last call, what is
   served against the average. The candidate must still win on Validation by 32's rule; this is asked beside that.
2. **The formula, carried over as it is:** `power53.expected`. It reads the candidate's gain over the average on
   Training in twice the log likelihood (for a number, the fall in squared error over the candidate's own mean squared
   error on Training), less 2 for each constant the candidate has beyond the average's one, scaled to the Validation
   rows. `power53.Read.beats` is where it is asked, and `power53.read_of` gathers each candidate's loss on Training and
   its count of constants beside 53's evidence.
3. **Where the chance is under the level, the average is served,** and the Run log and the Report say so: what was
   stopped, the chance it was given, and how many times the rows it would take, from `power53.needed`.
4. **One switch, on by default.** Off is the search without the question. The name is the planning session's to give; I
   would call it `suite.enough_rows`. The level is 80%, the user's choice, a constant of the search and not a setting.
5. **Asked nowhere else.** Not of a step or of a split: `Powered.kept`, `Powered.ways` and `Rule.floors` are not carried
   over. Not of the slopes or the set against the model they would replace: the formula counts constants, and the
   slopes that vary are held back by more than their constants say.
6. **The sentence,** for the Report where it stopped a model: "Too few rows to tell. On rows like these a model as good
   as the one found would be confirmed about 6 times in 10, and the search asks for 8. The average is used in its place.
   About twice the rows would do." The three figures are the table's own: the chance the formula gave, the level, and
   `needed`. Where Training shows nothing to confirm once the constants are counted, `needed` gives no figure, and the
   last sentence is left out.
7. **Tests that hold it:** with the switch off, every answer is the search's to the byte. On a made table with four
   yeses the average is served with the sentence. A candidate whose gain on Training is 2 a constant has a chance of a
   half at no bar. On a table where nothing is under the level, on and off are the same to the byte.

*For 14, Segments found by the data:* nothing of power is built in growing or pruning. Its Comment of 2026-12-31 by D78,
"a stop for want of power is built here as a toggle", comes out, and 14 need not wait for 58. 53's two counts, 40 of the
rarer outcome before a branch is searched and 20 in each part of a split, stay as they are: the rule does not stand in
for them.

## What the user asked for

In their words, 2026-12-31, and what each asks of the work:

| | The user | What it asks | Where it stands |
|---|---|---|---|
| R1 | "Is Power used at all as a termination condition? If we don't have enough power, cut the node?" | A stop on a branch that follows from power, in place of counts set by hand | Built on 53's search (`power53.py`) and measured. **Stopping steps and splits by power lowers recovery** on both sets of tables and at both levels, so the node cut is not built, by the user's decision. The rule does not stand in for 53's two counts: without them it serves something beyond a line on 12 tables with plain lines against 10, and takes twice the CPU for a yes in 2% |
| R2 | "We can accept this as a limitation of the data instead of our design if we can show the program works better with more data." | Where the rule stops, the result says the rows were too few and how many it would take; and the same table at more rows bears it out | Borne out. The trace: 36.1 recovered at 600 rows, 95.8 at 10,000. And of 17 tables where the rule stopped the last look and named the rows, 15 serve a model of their own at the size named and 2 at the next. A sentence for the Report is proposed in 14.5 |
| R3 | "go ahead and measure the power rule as a stop condition as a ticket. I want that to be default behavior." | A ticket; the rule on by default | This ticket. On by default was said before any result was in, and **confirmed with the results before them, for the final check only:** "Yes, final check only" |
| R4 | "Build it and show the difference between using power to terminate and the full run condition tests we already ran." | The rule on and off on the same tables, paired | Shown on the trace at every size from 600 to 20,000 rows, on ticket 01's plans and on the 600 empty tables, for the rule with steps and splits stopped and for the final check at both levels. Picture: `06-search/power/on-off.svg`. Every run is in |
| R5 | "That's fine if the power rule does that." (that a level of 80% throws away real steps where rows are few) | A loss on small tables is accepted as the data's limit | Recorded. The loss is not on small tables only; and on small tables no form of the rule is shown to raise recovery |
| R6 | "Make it a toggle flag." | One switch: off is the search as it is | Built so in the research scripts (`power53.run(d, None)` is off), with the level and the places it is asked as settings of `Rule`. Proposed for the build: `suite.enough_rows`, on by default, with the level a constant of the search |
| R7 | "I want to see if performance on a high amount of rows is deprecated. I assumed it would happen on low rows." | Is a table with many rows worse off with the rule on? | For the rule to build, the final check at 80%: **no.** It serves the same model as the search without it, with the same figure of recovered, on every one of 100 tables at each of 2,500, 5,000, 10,000 and 20,000 rows. With steps and splits stopped at 80%, which is not built: worse off at 5,000 rows (-3.5), within a point at 10,000 (-0.3) and at 20,000 (-0.2, -0.9 to +0.6), where 33 of 100 tables still changed |
| R8 | "Make a 20k row as well" | A 20,000-row size | Done: 100 tables, the four Targets, without the rule, at 80% with steps and splits stopped, and with the final check at 80%, which changed none of them |

## Question

Should the search stop a step, a split or a replacement where the branch's Validation rows could not have
been expected to confirm it, and say that the rows were too few? At what level, and does it cost anything where rows are
many? It touches no product code.

## The rule

In 53's search as taken (`06-scripts/power53.py`, marks in `06-scripts/power53-marks.md`, committed at
`d8c2d54a` before the main run):

- From a step's gain on the branch's Training rows, less 2 for each constant it adds, scaled to the branch's Validation
  rows, one formula gives the chance that Validation confirms the step. That chance is its power.
- A step is kept only where Validation says it gains and its power reached the level. It is asked of every step of a
  branch's own model, of a split before its parts are grown (the node cut), and at the last look.
- Each step stopped is recorded with how many times the rows it would have taken.
- Off is 53's search unchanged.

## Measure

Rule on less rule off, paired by table:

- *Many rows:* at 5,000, 10,000 and 20,000 Training rows, on 46's 25 planted plans and the four Targets: no loss, a loss
  or not shown, by the marks.
- *Few rows:* the same at 600, 1,200 and 2,500 rows, with how many tables are served a default and how many a model
  worse than the average of their own rows.
- *False finds:* on 600 tables with nothing planted or only plain lines, no more with the rule than without.
- *The level:* a half and 80%.
- *The two counts set by hand* (40 and 20 of the rarer outcome): whether the rule can stand in for them.
- *"More data would do it":* where the rule names the rows a table would need, the same table at that size.
- *Cost:* CPU with the rule over CPU without.

## Tables

The ones the runs without the rule had, on their seeds, so that on and off are paired: the row-count trace
(first seed 5667), ticket 01's plans at 600 and 1,200 rows (5661), the empty tables of 14.2. 20,000 rows is a new draw of
the same plans. Made data only. Sealed plans stay sealed.

## Done when

- Every requirement R1 to R8 has its figures or is marked as not done, with why. *All in.*
- The user has chosen: the rule on by default or not, and its level. *Chosen: the final check only, on by default, at
  80%.*
- If it is taken: its steps for 14 and 15, naming the functions to carry over; the option's name; and the sentence the
  Report writes where the rule stopped a search for want of rows. *Written in 14.5, "What it comes to for the build".*

## Limits

20,000 rows at most, by the user's word of 2026-12-31 ("Make a 20k row as well"); the map's limit is about
10,000. Two processes at Idle priority. No product code, no sealed plan.

## Comments

- 2026-12-31, **5,000 rows, all 100 tables,** rule on less rule off: at a half -0.74 (-1.41 to -0.19), 16 tables
  changed; at 80% -4.99 (-8.84 to -1.92), 34 tables changed. Both are a loss by the marks. At 80% real splits and real
  steps are stopped at this size too. At a half the whole loss was the last look stopping the set of Segments for the
  slopes that vary, a pair the formula isn't made for.
- 2026-12-31, **a change made after reading those tables,** commit `e0642aba`: at the last look the rule is asked only
  against the average. The 5,000-row tables can't test it; the marks name the tables that can.
- 2026-12-31, **that change at 5,000 rows, and 80% at 10,000,** 100 tables each: a half against the average -0.06
  (-0.35 to +0.20), 7 tables changed, no loss, on the tables the change was made from. 80% as first written at 10,000
  rows -2.42 (-5.18 to -0.72), a loss, of which about 210 of 242 points are the last look stopped in 15 tables. So
  from here the 80% level runs with the last look asked only against the average too (written into the marks before any
  table ran under it). R7 so far: at 80% the rule costs recovery at 5,000 and at 10,000 rows; at a half, with the last
  look mended, it cost nothing at 5,000.
- 2026-12-31, **the 80% level with the last look mended,** 100 tables a size: -3.52 (-6.79 to -0.94) at 5,000 rows, a
  loss, 26 tables changed; -0.29 (-0.83 to +0.12) at 10,000 rows, not shown either way, 23 tables changed. What it
  loses at 5,000 rows is real splits and real steps: two Segment splits with a yes in 2% given a power of 0.55 (-75 and
  -65), and the failing meter, where stopping one shape sent the search down another path (-109 and -47). At 10,000
  rows the largest losses are two splits with a yes in 2% (-17 and -14). R7: at 80% a table of 5,000 rows is worse off
  with the rule on, and at 10,000 rows the difference is within a point. Picture: `06-search/power/on-off.svg`.
- 2026-12-31, **20,000 rows, a number and a yes in 2%,** 25 tables each, without the rule and at 80% with the last
  look mended, on the same table: a number -0.06 (-0.17 to +0.00), no loss; a yes in 2% +0.40 (-1.50 to +3.22), not
  shown either way, with one table up 28.9 and one down 11.0; together +0.17 (-0.83 to +1.59), 14 of 50 changed. The
  rule took 0.82 of the CPU the search takes without it. R7 and R8: over 5,000, 10,000 and 20,000 rows the 80% level's
  cost fades (-3.5, -0.3, and +0.2 on the two Targets run), so a table with many rows is not seen to be worse off; the
  other two Targets at 20,000 rows are still to come.
- 2026-12-31, **600, 1,200 and 2,500 rows,** 100 tables a size, rule on less rule off. At a half: -0.05 (-0.77 to
  +0.62), -1.52 (-3.00 to -0.39) and -0.31 (-0.69 to -0.04). At 80%: +4.87 (-3.01 to +15.31), -3.40 (-7.42 to -0.62)
  and -1.15 (-2.36 to -0.26). So the rule does not help where rows are few, but for one thing: at 80% and 600 rows with
  a yes in 2% it gains +29.55 (+0.94 to +67.27), and the tables served a model worse than the average fall from 8 of 25
  to 2. That gain rests on few tables, two of which are one table with its columns in another order.
- 2026-12-31, **where the rule pays and where it costs.** Split by what it stopped, all of the 80% level's gain is the
  last look (+655 points over the 100 tables at 600 rows) and nearly all of its loss is steps and splits (-236, -280,
  -115, -352 and -29 points at 600, 1,200, 2,500, 5,000 and 10,000 rows). At a half the steps and splits it stopped at
  1,200 rows were real ones, given 0.40 to 0.46. So R1's "cut the node" by power costs recovery as measured; what
  holds up is power at the last look, which is also the place that says "this table has too few rows".
- 2026-12-31, **a third arm, written into the marks before any table that tests it was read:** `power at 0.8, last look
  against the average`. The search is 53's unchanged; only the last look asks whether Validation had an 80% chance to
  confirm what would stand in place of the average. Its tests are ticket 01's plans at 600 and 1,200 rows and the 600
  empty tables, none of which I had opened. The queue was re-ordered to put it next, and the marks say how.
- 2026-12-31, **the third arm and every other on tables not read before:** ticket 01's plans, 184 tables, rule on
  less rule off: a half -0.73 (-1.96 to +0.11); 80% -2.97 (-4.72 to -1.48), a loss; 80% at the last look only -0.40
  (-1.30 to +0.34). The third arm's first mark, no loss there, is **not met**: six tables changed, one up 35 and five
  down by 67, 16, 15, 7 and 3. Its false-find mark is met: on 312 tables with nothing planted a model with at least a
  line is served on 17 without the rule and on 1 with it; beyond a line, 1 against 2, and 9 against 10 on plain lines.
  It is ahead of the whole 80% rule by +2.57 (+1.26 to +4.14). On the trace, which can't test it: +6.35 (-0.33 to
  +16.09) at 600 rows, -0.35 at 1,200, nothing changed at 2,500.
- 2026-12-31, **what this ticket's question comes to:** no form of the rule is shown to raise recovery. Stopping steps
  and splits by power lowers it. At the last look the rule is a trade: far fewer models served on tables with nothing
  in them, a stop on the rare model far worse than the average, and a sentence that says how many rows would do,
  against some small true models sent back where rows are few.
- 2026-12-31, **a fourth arm, the last look at a half,** written into the marks as a figure for choosing the level and
  not a test, with what I expect of it; it runs last.
- 2026-12-31, **seen in passing at 20,000 rows, for 53 and not for this ticket:** with a yes in 2%, 53's search as
  taken recovers 84.6 where the same plans at 10,000 rows (another draw) recovered 90.4. Two tables of the failing
  meter carry most of it: the rival without the column, served at 10,000 rows, is not served at 20,000, and the model
  recovers 37 and -22. It is the same with the rule on. 25 tables don't show the difference to be real (-5.8, -18.3 to
  +3.7), and I have not looked into why.
- 2026-12-31, **the user's decision,** asked with the third arm's marks and the false-find table before them: "Yes,
  final check only". The rule is built at the final check alone, on by default with one switch; no step and no split is
  stopped by power. Written into the marks with the order from here and committed (`406099eb`) before any table under
  it was read. For the planning session: D78's title, "Power stops the search", says more than the decision does; 14's
  Comment by D78 comes out and 14 need not wait for this ticket; 15 takes the steps of 14.5.
- 2026-12-31, **20,000 rows, all four Targets,** 100 tables, without the rule and at 80% with steps and splits stopped:
  -0.20 (-0.90 to +0.64), not shown either way, 33 tables changed; a number -0.06, a yes in 50% -0.26, in 10% -0.87, in
  2% +0.40. At the bar 81 with the rule and 86 without. No last look was stopped at this size; every change is a step or
  a split, and real splits are still among them (-13.6 and -11.6 with a yes in 10%). The search without the rule
  recovers 94.8 of a possible 99.5 and takes 58 to 128 CPU seconds a table.
- 2026-12-31, **what is run from here,** by the marks: the final check at a half on the small sets, for the level; the
  final check at 80% at 5,000, 10,000 and 20,000 rows, which is R7 asked of the form to be built; and a check that on a
  table where the 80% arm stopped nothing the arm at a half serves exactly what the search without the rule serves.
- 2026-12-31, **the final check at a half, for the level** (a figure, not a test), beside the final check at 80%, rule
  on less rule off: the trace's 600 rows -0.02 (-0.60 to +0.54) against +6.35 (-0.33 to +16.09); 1,200 rows -0.35 for
  both; 2,500 rows nothing for both; ticket 01's plans -0.08 (-0.42 to +0.24) against -0.40 (-1.30 to +0.34). Tables
  with nothing planted that are served a model: 17 without the rule, 2 at a half, 1 at 80%, of 312. Tables with a true
  plain line that are served a model: 265, 256 and 255 of 288. Only 80% stops the three tables where the plain
  reference recovers -322 (twice) and -38; only 80% sends back a right set of Segments (-66.6) and a one model (-12.9).
- 2026-12-31, **a count corrected:** the empty tables are 600, 312 with nothing planted, and not 599 and 311. One table
  had been left out for lacking an arm of another measurement. No count of tables served a model changes.
- 2026-12-31, **the check of the argument holds:** on all 967 small tables where the 80% arm stopped nothing, the arm
  at a half serves exactly what the search without the rule serves.
- 2026-12-31, **the user's choice of level,** asked with the two side by side: "80%". What is built is the third arm as
  measured, `Rule(level=0.8, steps=False, splits=False, against_average=True)`. Its first mark was not met and the user
  chose it knowing that. The arm at a half is not run at 5,000 rows and up.
- 2026-12-31, **the rule to build at 5,000 and 10,000 rows,** 100 tables a size: no table changed at either. The same
  model is served with the same figure of recovered on all 200. Mark 1, no loss where rows are many, is met for it at
  both sizes. One stop was recorded at 5,000 rows (a one model given 0.79 against the average), in a reading that did
  not decide what is served. 20,000 rows is running.
- 2027-01-01, **the rule to build at 20,000 rows,** 100 tables: no table changed and nothing was stopped. Over 2,500,
  5,000, 10,000 and 20,000 rows, 400 tables, the final check serves what the search without it serves. Its CPU is the
  search's own (one table, four runs in one process: 30.2 and 29.6 seconds without, 30.2 and 30.2 with). Every run of
  this ticket is in, and both of its decisions are made: its "Done when" is met. What is left is the planning
  session's: D78's wording, 14's Comment, and 15's steps.
- 2026-12-31, **what development showed** (11 to 33 tables, seed 5660): the formula's standard error is Validation's
  own at the median; steps it gives under a half never truly gained (0 of 9); a yes in 2% at 600 rows, where the search
  without the rule serves a model far below the average, is mended at both levels.
- 2027-01-01, maintainer: taken over from the research session and closed. The user's words were checked against what they typed there. These were computed again by separate code and match: the trace at every size, 01's plans, and the empty tables. The step list is 15's; the Report's sentence is a proposal and goes by the beginner reader.
- 2027-01-01, from the research session, by the user's word there: **[61](61-enough-rows-and-the-split-as-settings.md) builds this ticket's rule,** ahead of 15. Two things differ from the Answer above. The level is a setting (`suite.enough_rows_level`, 0.8 by default), where step 4 made it a constant, since the user asked for "configurable parameters". And until 15 the question is asked where today's search judges a model against the baseline, a pairing this ticket did not measure: 61 measures it before it is done.
