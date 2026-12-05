# Round 7: the performance work list, and the loose questions

Questions for ticket 09, then the questions left open by v1 build tickets 62 to 64. Each has a
recommendation. Answer "all else as you said" to take every recommendation you don't name.

## 09 - The performance work list (0.2)

Facts, from 08's profile at 1,000,899 rows by 40 columns (`research/08-profiling-at-size`):
explore took 4,754 s plain, at the suite's reduced resamples; at the default 2,000 it would take
about 4,300 s more. The hot spots:
- quantile regression's `QuantReg.fit`, refitted in three of explore's steps (`models`,
  `segments_and_leads` and `confirmation` refit through `_rows_and_fits_again_of`): about 3,000 s;
- Games-Howell calling `scipy.stats.studentized_range.ppf` once per pair of levels: about 1,770 s;
- the exact conditional odds-ratio interval: about 580 s for three yes/no Predictors;
- prepare's Raw-data profiling, about 40 million Python calls per string method
  (`column_types.py`, `read.py:299`): 412 s, the only row loops on a hot path;
- explore's `distributions` step writes a 91 MB JSON Checkpoint.

v1 build ticket 64 made every step fit the memory promise; this round is about time.
`docs/agents/standards.md`'s "Memory at size" now asks that a loop over a count (Predictors,
models, Segments) be tested as that count grows.

❓ **Q1 - The time target:** what does "fast enough" mean at 1,000,000 rows by 40 columns?
- (a) a budget per Workflow, such as explore under 30 minutes at the default 2,000 resamples on
  this machine;
- (b) each hot spot cut at least 5 times, with no overall budget;
- (c) no target: fix the four, measure, report.

➡️ (a) with explore under 30 minutes and every other Workflow under 10, measured with 08's
method. It gives the work a finish line, and the Run plan's estimate (07) can say it.

❓ **Q2 - Quantile regression:**
- (a) fit each quantile model once and reuse its coefficients in the Segment and Confirmation
  steps, which only predict from it;
- (b) a smaller sample for quantile fits (50,000 rows rather than 200,000);
- (c) both.

➡️ (a). The refits redo the same fit on the same rows, so reusing it changes no result and saves
about two-thirds of the 3,000 s. (b) only if (a) leaves explore over Q1's budget, and the Model
card says the sample.

❓ **Q3 - Games-Howell's critical values:**

➡️ Each pair's p-value comes from `studentized_range.sf` evaluated once for all pairs as an
array, its degrees of freedom rounded to a whole number and computed once per distinct value;
past 1,000 degrees of freedom the infinite-df value is used (the difference is under 0.1%).
Every p-value matches today's to the third decimal, held by a test against today's code.

❓ **Q4 - The odds ratio's interval:**
- (a) exact only when the table is small (any cell under 10), else Woolf's log interval;
- (b) always Woolf's log interval;
- (c) keep exact everywhere.

➡️ (a). With every cell at 10 or more the two intervals agree closely, and exact is what small
tables need. The Report says which interval each claim uses, and the guide entry says why.

❓ **Q5 - prepare's row loops:**

➡️ Profile each distinct value once, not each row: the string checks run on a column's levels
and the results are mapped back by the codes. A column of a million rows and 3,000 levels
does 3,000 checks. Where a column has nearly as many levels as rows (an id), the checks run on
a 200,000-row sample, as types are proposed from one already, and the Types form says so.

❓ **Q6 - The 91 MB Checkpoint:**

➡️ A Checkpoint keeps its arrays in a NumPy `.npz` file beside its JSON, which keeps only the
small fields. The fingerprint covers both. Loading reads the arrays only when asked.

❓ **Q7 - The scaling tests:**

➡️ Each fixed hot path gets a scaling test of two parts: doubling the rows (250,000 to 500,000)
takes at most 2.5 times as long, and doubling the count it loops over (Predictors, levels or
models) takes at most 2.5 times as long. Times carry `SHARED_RUNNER_ROOM` on CI, as today's
scaling tests do. A path fixed without one is a review finding.

❓ **Q8 - Where the tests run, and CI's time:**

➡️ On all four CI jobs, since library versions change speed, with a budget of 30 minutes a job
(today 22 to 38). The memory test's three runs after prepare now run at once, each in its own
copy of the Study; if a job still passes 30 minutes, the scaling tests move to one job.

## Left open by v1 build tickets 62 to 64

❓ **Q9 - A minimum size for "its 95% interval leaves out 0":** at a million rows nearly every
Pair's interval leaves out 0, however small the difference.
- (a) no minimum: each claim leads with its size in business units, and the ranking is by size;
- (b) a default minimum, such as a standardized effect of 0.1;
- (c) the person states a smallest difference that matters per Target (0.4 ticket 36's
  `smallest_difference`), brought forward to 0.2.

➡️ (a) for 0.2, and (c) as 36 plans it. A fixed standardized cutoff hides differences that
matter in business units, and the size already leads each claim.

❓ **Q10 - A Segment's bands on periods' Report:** ticket 64 moved a Segment's quantile bands
table from the page to its Data packet file, with a sentence saying where (the every-row
search's table stays on the page), as the control charts already were. Keep it?

➡️ Keep it.

❓ **Q11 - "bands":** the beginner reader asked whether "quantile bands" reads plainly to a
Green Belt. periods' Report uses it throughout.

➡️ Keep "bands", glossed once where the Report first uses it ("the 10th to 90th percentile
range of each week").

❓ **Q12 - The README's "your computer":** ticket 63 replaced "the work computer" with "your
computer". Or name the second machine: "the computer you analyse data on".

➡️ "your computer".

❓ **Q13 - "the Toolbox plans for":** guide entries now say "far more memory than the 1 GB (2 GB
at peak) the Toolbox plans for". Or "is built to use".

➡️ "is built to use", which says what was decided, not what is hoped.

❓ **Q14 - "Clusters of rows alike":** a guide entry is headed "Clusters of rows alike…" and the
Segments it finds are named "group N of rows alike", while the glossary avoids "clusters" for
Segments.

➡️ Head it "Groups of rows alike (hierarchical clustering)": the method's name stays in brackets,
as a Green Belt may search for it, and the Segments keep "group N of rows alike".

Not asked: `copilot/00-start-here.md`'s "0.1.0" is held to `eda_helper/version.txt` by
`tests/repo/test_copilot_files.py`, so it can't drift.
