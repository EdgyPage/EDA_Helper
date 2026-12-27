# 01: The adversarial set, and what today's Toolbox makes of it

Type: research
Status: resolved
Blocked by: -

## Question

How often does explore find the shapes 0.7 is for, before anything is built?

[D03](../decisions.md#d03---what-counts-as-found-provisional) and [D23](../decisions.md#d23---pass-marks-for-the-adversarial-set). Extend 0.6's generator,
`tests/toolbox/shaped_studies.py`, and keep its columns of real shapes. Plant:

- one, two and three steps of transforms, each checked to be truly different from a shorter chain over the column's range;
- none, one, two and three breaks, bends and jumps, some past the 95th percentile, where rows are few;
- a queue, `r / (1 - r)`, and a load whose limit differs by site;
- one, two and three kinds of store, with different top Predictors, and a weekend that behaves differently;
- ratios with zeros, tiny and negative values below the line;
- nothing; ordinary lines; and lines with skewed or spreading errors, which must raise no alarm.

Number and yes/no Targets, with other Predictors present, and Studies with several rows a Unit. Signals of 5, 20 and 50%, at 1,200 and 5,000 rows.

## Done when

- The generator and its tests are in the repo, and wasn't changed after a result was seen.
- Today's Toolbox is scored on it: the curve (a correlation above 0.98 with the truth on fresh rows), the kind of shape, the
  breaks, the Segments and what is invented, with counts and intervals. What it has no way to say is marked so, not failed.
- The pass marks of D23 stand as written beforehand, and today's figures are beside them.

## Answer

Seldom, by D23's mark. At 5,000 rows and 20% signal explore nearly always picks a model (178 of 180 curved or broken tables), and the
pick catches 79% of what there is to find. It draws the right curve in 17 of 180, 9% (6 to 15), against a mark of 80%. It can't
say how many breaks there are, where, or of which kind, nor that a Segment follows its own Predictor. With nothing planted it
finds something in 4% of number Targets (1 to 13) and 22% of yes/no ones (13 to 35), against a mark of 5%.

The generator is `tests/toolbox/adversarial_studies.py`. The figures and what weakens them are in the last Comment.

## Comments

- 2026-12-26, measuring, **the rules, written before the main run.** Nothing in the Toolbox is changed, at `6647edf2`. The
  generator is `tests/toolbox/adversarial_studies.py` as of `bdf8fde9`, with 37 plans; it isn't changed from
  here on. Scripts are in `01-scripts` (on branch `research/v07-01-adversarial-set`): `cells.py` lists the Studies, `measure.py` runs one, and
  `summary.py`, also written now, scores them. Only five pilot Studies were looked at, for time and faults, and none is in the run.
  - **A Study** has Training rows as its cell says, a third as many for Validation, and 4,000 fresh rows, which sit in the
    Confirmation part, where the models and Segments steps never look. Explore's own steps run at a new Run file's
    defaults: the default models and search, no Proposal accepted, and the site or store named as the Grouping column. So
    this scores the first pass a person sees. The cards and curves made after the models are ranked are skipped, which
    changed no pick or Proposal in the pilots.
  - **Cells.** D23's: 5,000 rows, 20% signal, number and yes/no Targets, 618 Studies, with 50 of each Target type with
    nothing planted. In the same block: a yes in 10% of rows, 4 rows a Unit, and another column holding 10%. Then 196 at
    1,200 rows, and 184 at 5% and 50% signal, one a plan and Target type, so read only pooled. The run goes in that order and stops at 3.5
    hours if it isn't done.
  - **The pick** is the first model of the Validation Leaderboard. **A model is picked** where that isn't the baseline.
  - **Right curve** (the marked score): the pick's predictions and the true mean, or true chance of a yes, correlate above
    0.98 on the fresh rows. **Percent caught** is 100 times 1 less the mean squared gap between them, over the truth's variance.
    **Right in its own column** is the same 0.98 on the pick's average prediction at 40 percentiles of the planted column, the other
    columns held at 50 rows' values. It leaves out what other columns add, so it is the kinder score. It isn't the marked one.
  - **Naming the shape.** Today's words for it are few. "Ratio": the interaction stage keeps a ratio of the planted pair, either
    way round. "Not straight": a spline Proposal on a planted column, the one place with an interval behind it.
    "Line": a model is picked and neither of those. "None": the baseline is picked. A curve, a bend and a jump all count as noticed when
    "not straight" is said. **No way to say it today:** which of the three it is.
  - **Breaks. No way to say it today:** how many, where, and of which kind. The nearest thing is the plain shallow tree's
    splits on the planted column. As a yardstick, not a claim of the Toolbox's, they are scored as if they were breaks: as many
    as planted, each within 8 percentiles.
  - **Segments. No way to say it today:** that a Segment follows its own Predictor, which rows are in it, or how many there are. The nearest
    thing is a kept interaction between the store, or a column made from the date, and a Segment's top Predictor: "the split
    is noticed". A Lead that names the store or date is counted beside it, though a Lead is about misses.
  - **The ratio is kept:** as "ratio" above. Anything kept on the pair (a product or a rule) is counted beside it.
  - **Something found where nothing is planted** (the marked 5%): a model picked, an interaction kept, a spline proposed,
    or a Lead. Any one counts. Bins proposed are counted beside it and not in it, since today's bins need no interval above 0, and I
    expect them often.
  - **An alarm on a line:** a spline proposed or an interaction kept. It must be rare with skewed and spreading errors, on
    "bend faked by averaging", "store levels", "one kind of store" and "same every day". A Lead is shown apart: where errors spread, one can be true.
  - Counts have 95% Wilson intervals, means 95% bootstrap intervals over Studies. A mark is **met** where the count reaches it, **shown met**
    where the whole interval does.

- 2026-12-26, measuring, **an added check, its rules written before it ran but after the main results were seen.** In every store
  Study at 5,000 rows, OLS and Logit were refused and no bins or spline could be proposed: `store_size` has one value a store, so it
  is an exact combination of the store's own columns. "No spline" on "store levels" and "one kind of store" therefore says nothing. The
  same 70 Studies, same seeds, run again with `store_size` not offered to explore. Scored by the same rules, and shown beside the main
  run's figures, never in their place.

- 2026-12-26, **the baseline.** Nothing in the Toolbox was changed, at `6647edf2`. **In short: today's explore finds that something is
  there, and roughly what it looks like, but not its shape. The right curve comes in 9% of tables, mostly because the pick also
  reads columns that hold nothing: in the planted column alone its curve is right in 57%. Yes/no Targets have two problems of
  their own: splines are proposed where nothing is planted, and nearly every plain line gives Leads.**

  **What ran.** All 998 Studies, in 2.3 hours on 5 processes of 1 thread. Every table is in [01-tables](../research/01-tables/).
  - **A fault of mine.** 7 Studies, all "ratio with negatives", failed because `measure.py` couldn't read a typographic minus sign. I fixed
    that line and ran the same 7 seeds again. I had seen the main results by then. No rule changed.
  - **The generator** made nothing different after the rules were written. Names and docstrings changed later, from the code review; 185
    Studies, every plan in five settings, came out identical.

  **1. D23's marks**, 5,000 rows, 20% signal:

  | Mark | Number | Yes/no | Both | |
  |---|---|---|---|---|
  | Right curve in 80%, over chains and breaks | 11/90, 12% (7 to 21) | 6/90, 7% (3 to 14) | 17/180, 9% (6 to 15) | **missed** |
  | Right number of breaks in 80% | no way to say it | no way to say it | no way to say it | **missed** |
  | Something found in at most 5%, nothing planted | 2/50, 4% (1 to 13) | 11/50, 22% (13 to 35) | 13/100, 13% (8 to 21) | number met, not shown met; yes/no **missed** |

  **2. The curve**, both Target types together:

  | Planted | Correlation | Percent caught | Right curve | Right in its own column | "Not straight" said |
  |---|---|---|---|---|---|
  | A line | 0.98 (0.96 to 0.99) | 94 (92 to 96) | 19/30, 63% (46 to 78) | 27/30, 90% (74 to 97) | 0/30 |
  | 1 step | 0.94 (0.92 to 0.95) | 87 (84 to 89) | 1/30, 3% (1 to 17) | 10/30, 33% (19 to 51) | 8/30 |
  | 2 steps | 0.95 (0.94 to 0.96) | 88 (85 to 90) | 5/30, 17% (7 to 34) | 14/30, 47% (30 to 64) | 3/30 |
  | 3 steps | 0.94 (0.91 to 0.96) | 87 (83 to 90) | 1/30, 3% (1 to 17) | 17/30, 57% (39 to 73) | 16/30 |
  | 1 break | 0.81 (0.73 to 0.89) | 53 (26 to 74) | 7/40, 18% (9 to 32) | 28/40, 70% (55 to 82) | 5/40 |
  | 2 breaks | 0.95 (0.94 to 0.96) | 88 (84 to 90) | 2/30, 7% (2 to 21) | 23/30, 77% (59 to 88) | 24/30 |
  | 3 breaks | 0.94 (0.93 to 0.95) | 86 (82 to 90) | 1/20, 5% (1 to 24) | 10/20, 50% (30 to 70) | 11/20 |
  | Queue | 0.92 (0.89 to 0.94) | 83 (77 to 88) | 0/12, 0% (0 to 24) | 4/12, 33% (14 to 61) | 5/12 |
  | Limit by site | 0.81 (0.73 to 0.88) | 66 (55 to 76) | 0/12, 0% (0 to 24) | | 4/12 |

  - **The mark is hard even for a plain line** (63%). It asks for no more than about 4% of the prediction to be anything else.
  - **A late bend is the hardest:** correlation 0.55 (0.33 to 0.76), caught 31% (7 to 55).
  - **1 break's 53% rests on three yes/no "late jump" Studies** whose boosted chances were far worse than the baseline's (-235 to -275%).
  - The kind of shape: a spline Proposal notices a break in 40 of 90, 44% (35 to 55), and a curve in 27 of 90, 30% (22 to 40).
  - **The shallow tree's splits are no stand-in for breaks:** right in 16 of 90, 18% (11 to 27).

  **3. Nothing planted, by part:**

  | | A model picked | Interaction kept | Spline proposed | Lead | Bins proposed |
  |---|---|---|---|---|---|
  | Number (50) | 1 | 0 | 1 | 0 | 48 |
  | Yes/no (50) | 5 | 1 | 8, 16% (8 to 29) | 0 | 50 |
  | Yes in 10% (30) | 0 | 0 | 4, 13% (5 to 30) | 0 | 30 |
  | 4 rows a Unit (24) | 1 | 0 | 1 | 0 | 24 |
  | 1,200 rows: number (30), yes/no (30) | 0, 2 | 0, 1 | 0, 6 | 0, 0 | 29, 30 |

  - **Splines on yes/no Targets are the main invention.** Each number column gets its own test, with nothing for how many were
    tried [read in the code]. That would explain part of 16%, and not why number Targets show 2%.
  - **Bins are proposed nearly always:** 3.7 a Study (3.5 to 3.9), from 5 columns with nothing in them. The Proposal says they
    "improved on the unbinned fit", with no interval behind it. I left them out of the mark, as the rules say. Counted in, it is 98%.

  **4. Lines that must raise no alarm:** skewed errors 0 of 15, spreading errors 0 of 15 (each 0 to 20%), plain lines 0 of 30, averaging 1 of 16,
  "same every day" 1 of 10. Together 2 of 86, 2% (1 to 8).
  - **Leads are another matter.** A plain yes/no line gives one in 14 of 15; with "same every day" and averaging, 24 of 28, 86% (69 to
    94), against 4 of 28 for numbers. They name places where the chance is near a half, where any model must miss more [inferred]. With
    spreading errors, 15 of 15 numbers give a Lead, and those are true.

  **5. Ratios.** The planted ratio is kept in 17 of 40, 42% (29 to 58), at 5,000 rows, and 2 of 20 at 1,200. Plain 7 of 8, tiny values 6 of 8, with
  a bend 4 of 8, **with zeros 0 of 8 and with negatives 0 of 8**, as 0.6 makes none there. Something on the pair is kept in 30 of 40.

  **6. Kinds of rows**, 10 Studies each, 5,000 rows. "Without" is the added check, `store_size` not offered:

  | Planted | Percent caught | Without | Split noticed | Without |
  |---|---|---|---|---|
  | One kind of store | 93 (90 to 95) | 95 (92 to 97) | 0 | 0 |
  | Store levels only | 89 (85 to 93) | 93 (89 to 97) | 0 | 0 |
  | Two kinds | 70 (57 to 80) | 82 (79 to 86) | 8 | 7 |
  | Three kinds | 78 (76 to 79) | 77 (75 to 79) | 4 | 7 |
  | Two close kinds | 82 (80 to 85) | 85 (82 to 88) | 2 | 2 |
  | A weekend in one kind | 64 (55 to 71) | 66 (59 to 72) | 7 | 8 |
  | A ratio with a bend in one kind | 60 (55 to 64) | 58 (50 to 66) | 7 | 7 |
  | Same every day | 96 (94 to 98) | | 0 | |
  | Another weekend | 90 (85 to 95) | | 8 | |

  - At 1,200 rows: two kinds 35% (25 to 43), another weekend 58% (49 to 67), a weekend in one kind -1% (-53 to 31).
  - No Segment was invented: with and without `store_size`, no interaction was kept in the 20 Studies of one kind or levels only (0 to 16%).
  - **A column measured once a store switches off OLS and Logit,** with a warning, and with them every bins and spline check, with none that I
    found. It happened in all 70 store Studies at 5,000 rows. Without it, the pick caught 3.0 points more (0.7 to 5.6). I ran no
    pruning Decision, which might have dropped the column.

  **7. Other cells.** Right curve, chains and breaks together, 36 Studies a cell but 72 at 20% and 1,200:

  | Signal | 5,000 rows | 1,200 rows |
  |---|---|---|
  | 5% | 0 of 36 | 0 of 36 |
  | 20% | 17 of 180 | 0 of 72 |
  | 50% | 23 of 36 | 5 of 36 |

  Yes in 10% of rows: right curve in 4 of 10 lines, 1 of 10 bends, 2 of 10 jumps. 4 rows a Unit, one bend: 1 of 12. Another column holding 10%: 3 of 12.

  **8. Asked after the results.** The best ranked model, chosen by the truth itself, is right in 35 of 90 number Studies and 21 of 90 yes/no. So a
  better choice among today's models wouldn't reach 80%: the features are missing. The picks were boosting 80, the shallow tree 58,
  Logit 28, OLS 6, the median regression 6 and the baseline 2.

  **What weakens this.**
  - **It is the first pass.** No Proposal was accepted. Accepting a proposed spline may well raise the curve score. Not measured.
  - 10 Studies a plan are few. Read single plans as leads, and the pooled rows as findings.
  - **The truth of a ratio has a floor** under the column below the line, at its lowest 1%, even where nothing low is planted. So the plain ratio
    correlates 0.84 (distance over hours) to 0.98 with it: "right curve" is out of reach there for an exact ratio. Read "ratio kept".
  - Two chains lie near a shorter one on one column: "log, hinge" on hours (0.987) and "exp, inverse, square" on distance (0.980). They pass
    the 0.99 test I set, but a shorter chain can score as right there.
  - The added check came after the main results, and so did section 8.
  - Not run: prepare, the one-Predictor tests, pruning, Confirmation, missing values, Targets of several classes.

  **What 02, 03 and 04 should know.**
  - **Use:** `adversarial_study(seed, rows=, plan=, share=, target_type=, noise=, background=, rows_a_unit=, yes_share=)`. Ask for
    fresh rows in the same call and set them aside. `truth.expected_of(rows)` is the true mean or chance, and `truth.breaks` and `truth.segments` what to find.
    My seeds start with 2027: start with another number.
  - **02:** the zeros and negatives are the clear loss, 0 of 16. For the floor, compare with the ratio kept or the percent caught.
  - **03:** score the curve in its own column too, or noise from other columns hides a good break. "Limit by site" lists its one break once a site.
    Splines on yes/no Targets show what an uncounted search costs. The averaging trap raised 1 alarm in 16, but nothing today looks for breaks.
  - **04:** a column measured once a store must not stop the regressions. Today's nearest answer, one kept interaction, is seen in 24 of 40 with kinds planted
    (without `store_size`), and never says which stores.
  - **For the user, outside this map's tickets:** bins proposed with nothing there, Leads on plain yes/no lines, and the silent loss of
    the bins and spline checks.

  **Code review**, two readers. Standards: 11 of 11 fixed, and one minor. Spec: 7 findings. The ratio's floor, the sites' breaks, which columns `predictors` lists, the Unit's columns and
  what "spreading" follows are now said in the docstrings. The two close chains and the floor are above. In "bend faked by averaging" the days count for
  more than the load that the plan is about, on purpose. None changed what is made.
