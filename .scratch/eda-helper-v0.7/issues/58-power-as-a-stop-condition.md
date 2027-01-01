# 58 · Power as a stop condition

Type: research
Status: open
Blocked by: 53

Design decisions · [D55](../decisions.md#d55---when-one-model-replaces-another), [D65](../decisions.md#d65---patterns-and-segments-are-looked-for-on-every-training-row), [D77](../decisions.md#d77---what-judges-a-small-table), [D78](../decisions.md#d78---power-stops-the-search)

The scripts, marks and results named here are on the branch `claude/research-v07-dp-search-c589e7`.

## What the user asked for

In their words, 2026-12-31, and what each asks of the work:

| | The user | What it asks | Where it stands |
|---|---|---|---|
| R1 | "Is Power used at all as a termination condition? If we don't have enough power, cut the node?" | A stop on a branch that follows from power, in place of counts set by hand | Built on 53's search (`power53.py`); 53's two counts still stand beside it, and whether it can replace them is not measured yet |
| R2 | "We can accept this as a limitation of the data instead of our design if we can show the program works better with more data." | Where the rule stops, the result says the rows were too few and how many it would take; and the same table at more rows bears it out | The rule records the rows each stopped step would have taken. Not yet checked against the same table at that size, and no sentence for the Report is written |
| R3 | "go ahead and measure the power rule as a stop condition as a ticket. I want that to be default behavior." | A ticket; the rule on by default | This ticket. On by default is the user's decision, **made before the 5,000-row result below: it is theirs to confirm or change** |
| R4 | "Build it and show the difference between using power to terminate and the full run condition tests we already ran." | The rule on and off on the same tables, paired | Running. In at 5,000 rows; 10,000, 20,000 and the small sizes are not |
| R5 | "That's fine if the power rule does that." (that a level of 80% throws away real steps where rows are few) | A loss on small tables is accepted as the data's limit | Recorded. The loss has turned out not to be on small tables only |
| R6 | "Make it a toggle flag." | One switch: off is the search as it is | Built so in the research scripts (`power53.run(d, None)` is off). The build's option is not named yet |
| R7 | "I want to see if performance on a high amount of rows is deprecated. I assumed it would happen on low rows." | Is a table with many rows worse off with the rule on? | Answered at 5,000 rows: yes, at both levels. Open at 10,000 and 20,000 |
| R8 | "Make a 20k row as well" | A 20,000-row size | Written into the marks before any such table was run; queued, none read |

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

- Every requirement R1 to R8 has its figures or is marked as not done, with why.
- The user has chosen: the rule on by default or not, and its level.
- If it is taken: its steps for 14 and 15, naming the functions to carry over; the option's name; and the sentence the
  Report writes where the rule stopped a search for want of rows.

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
- 2026-12-31, **what development showed** (11 to 33 tables, seed 5660): the formula's standard error is Validation's
  own at the median; steps it gives under a half never truly gained (0 of 9); a yes in 2% at 600 rows, where the search
  without the rule serves a model far below the average, is mended at both levels.
- 2026-12-31, maintainer: filed from the research session's draft. The user's words were checked against what they typed there. The 5,000-row figures are the research session's and haven't been computed again yet.
- 2026-12-31, **the user's decision: "Yes, final check only"** ([D78](../decisions.md#d78---power-stops-the-search)). The marks for what is run from here are on the branch at `406099eb`: the final check at a half on the small tables, and at 80% from 5,000 to 20,000 rows. What is left is the level, the steps for 15, the option's name and the Report's sentence.
- 2026-12-31, **the level is 80%,** by the user. The rule to build is the branch's `Rule(level=0.8, steps=False, splits=False, against_average=True)`. The final check at 80% is still being run at 5,000, 10,000 and 20,000 rows.
