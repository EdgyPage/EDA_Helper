# Associations and collinearity

Type: task
Status: resolved
Blocked by: 01

## What to build

`eda_helper/associations.py`: one association matrix across column types, each cell labelled
with its measure (Pearson and Spearman for numbers, the correlation ratio η for a number and a
category, Cramér's V bias-corrected for two categories, the point-biserial for a yes/no column),
each with its interval, computed column by column from the cache.

`eda_helper/collinearity.py`: VIF as the inverse correlation matrix's diagonal, GVIF (Fox and
Monette) for categoricals, Belsley condition indices on scaled columns (never statsmodels'
unscaled condition-number warning as the verdict). The pruning Proposal: per collinear group,
drop the highest-VIF Predictor in turn until every VIF is under 10, those over 5 flagged, each
threshold shown with its source; the Decision may keep another member; never pooled into a
principal component; Target-blind.

## Files

- `eda_helper/associations.py`, `eda_helper/collinearity.py`
- `tests/toolbox/test_associations.py`, `tests/toolbox/test_collinearity.py`
- `docs/guide/` one entry per measure (each correlation, η, Cramér's V, VIF, GVIF, condition
  indices) and for pruning; Cramér's V's bias correction starts "source checked: no" (v1-29
  Q120)

## Implements

v1-10 (association measures; VIF, GVIF, Belsley; Target-blind pruning keeps inference valid);
v1-17 Accept B (one matrix, each cell labelled with its measure, Cramér's V bias-corrected; VIF
flags at 5 and 10 with sources) and Q84 (drop the highest VIF in turn under 10, the Decision may
keep another, no principal component).

## Done when

- Tests hold each measure against SciPy or a worked value, GVIF against a hand-computed case,
  the pruning order on a synthetic collinear group, and that the Target is never read.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The guide entries and the
  pruning Proposal's wording are what a user sees: the beginner reader reads them.

## Answer

Done, 2026-12-03, with `tdd` (both test files red on missing functions, then green), on
synthetic data each test makes. 35 tests in `tests/toolbox/test_associations.py` and
`test_collinearity.py`.

- **`associations.py`**: an `Association` record (first, second, measure, estimate, interval,
  interval_method, n, note) and five measures, each on the rows both columns have:
  `pearson` (SciPy's r and Fisher's z interval, held to `pearsonr`), `spearman` (SciPy's rho,
  Fisher's z at Fieller's 1.06 / (n - 3), held to the formula), `point_biserial` (Pearson on
  0/1, held to `pointbiserialr`), `correlation_ratio` (eta, the root of
  `effect_sizes.eta_squared` and its interval, held to statsmodels' one-way OLS R squared), and
  `cramers_v` (Bergsma-corrected, held to a table worked by hand, 0.426184, and to 1 for a
  perfect table; its percentile bootstrap covers the truth 94 in 100). `association_matrix`
  measures every pair of the columns it is given as a long table, one row per pair and measure,
  each labelled. A cell that can't be measured is NaN with a note; a date is refused.
- **`collinearity.py`**: `vif_table` (VIF as the inverse correlation matrix's diagonal, held to
  statsmodels' `variance_inflation_factor`; GVIF as det(R11) times the determinant of R's
  inverse block, held to Fox and Monette's det(R11) det(R22) / det(R) worked in the test, the
  same whichever level is left out; endless for an exact copy or sum, from the pseudo-inverse),
  `condition_indices` (Belsley on columns scaled with the intercept, held to the SVD of the
  scaled design; unscaled units don't move it), and `pruning_proposals` (drop the highest VIF of
  10 or more not kept, measure again, until every VIF is under 10; flags over 5; one Proposal
  per collinear group, id `prune:<members sorted>`, change `{"drop": [...], "keep": [...]}`;
  the order held to a VIF loop over statsmodels written in the test). The Predictors are read in
  two passes of chunks of rows, a p x p cross-product kept; a test holds the same VIFs at 7
  rows a chunk. A test holds that the Target is never read (a stand-in that fails when touched).
  At a million rows and 18 Predictors each table takes about half a second and 50 MB.
- **Nine guide entries**, each `Runs as:` its function (G5), each citing only freely readable
  sources (Wikipedia, ISLR 2nd ed., the SAS/STAT and CRAN `car` manuals, SciPy's and
  statsmodels' docs), each `Source checked: no`: pearson-r, spearman-rho, point-biserial,
  correlation-ratio, cramers-v, vif, gvif, condition-indices, vif-pruning. A test holds that
  vif-pruning quotes the Proposal as the Toolbox writes it.

### Readings this ticket took (confirm or correct)

- **Which measure in which cell**: number-number Pearson and Spearman; number-yes/no
  point-biserial; number-category eta; ordered against a number, yes/no or ordered: Spearman by
  the levels' order; any pair with an unordered category, and yes/no-yes/no: Cramér's V.
- **"From the cache"** read as pair by pair: `association_matrix` takes the columns as
  `open_clean_dataset` gives them (memory-mapped) and holds two whole columns at a time (about
  130 MB peak at a million rows), so step 41 passes the same `StepInputs.columns`. Collinearity
  reads in chunks, as it holds many columns at once.
- **Cramér's V's interval draws tables, not rows**: a multinomial draw of the table's counts is
  the same resampling as `intervals.bootstrap_interval`'s rows, at the cost of the cells (a
  million rows: an estimated 30 s a pair through rows against well under 1 s). Its percentile step repeats
  `intervals._percentile_interval`'s three lines, which is private to ticket 11's file.
- **The collinear group** (Q84 named none): flagged Predictors linked when, alone together,
  their VIFs pass 5, or dropping one cuts the other's VIF to a fifth or less; the drops are the
  global highest-VIF loop, then shown in their groups (the same drops as a loop per group, since
  each drop is the highest VIF left). A group whose members over 10 are all kept still gets a
  Proposal that drops nothing.
- **A category's VIF for the thresholds** is GVIF^(1/df), the square of Fox and Monette's
  GVIF^(1/(2 df)); holding it to 5 and 10 is convention, as gvif.md says. Yes/no and ordered
  columns are categories in collinearity. A row any Predictor lacks is left out of every VIF.
- **Thresholds' source**: ISLR 2nd ed., section 3.3.3, which gives both 5 and 10 and is freely
  readable, in place of research v1-10's statsmodels docs and Marquardt (1970, paywalled).
- **Every entry stays "Source checked: no"**: the sources were not read first-hand. A web read
  confirmed Wikipedia's Cramér's V correction, its VIF thresholds, the Spearman 1.06 factor,
  the correlation ratio and point-biserial definitions, Freedman's paradox, the `car` manual's
  GVIF, and that ISLR is free; the SAS page wasn't reached. Ticket 53 checks all nine before the
  first export.

## Comments

**For the next tickets.**
- **Possible recurring-task row** (R5, for ticket 26 or 41 to decide): a public percentile step
  in `intervals.py` (`_percentile_interval` today) would let `associations._table_bootstrap_
  interval` call it instead of repeating it. `intervals.py` is ticket 11's, so not changed here.
- **Step 41** calls `association_matrix(inputs.columns subset, seed)` for the Targets and
  Predictors, and `vif_table`, `condition_indices` and `pruning_proposals(columns, predictors,
  keep, artifact_id)` on the Predictors, with `keep` from the Decision's changed value; it writes
  the VIF table as the Artifact `artifact_id` names, and the Lineage entry for each accepted
  drop or kept member.
- No new word, no ADR, no new `ALLOWED` entry.

**Code review** (2026-12-03, `review-standards` and `review-spec` on Sonnet, fixed point
`14691ea`, the change uncommitted).

Standards axis, fixed:
- the evidence: a group of one now reads "its VIF is"; built once with if/else; three drops read
  "a, then b, then c"; the boilerplate cut to the threshold sentence, the keep sentence and one
  line on pooling and the Target; the guide's example now quotes the Proposal word for word, and
  a test holds it;
- names: `held` (three meanings) now `has_one_value`, `occupied`, `shares_over_half`; `kept`
  now `present_values` or `members_kept`; `first`/`final` now `vifs_before`/`vifs_after`;
  `_scaled` now `_vif_of_gvif`; `_cell`, `_against_number`, `_unmeasurable`, `_rows_both_have`
  now `_associations_of_pair`, `_association_with_number`, `_unmeasurable_association`,
  `_values_both_have`; the kinds loop commented;
- "slice", a word the glossary avoids: "chunk" in text and names (`cache.SLICE_ROWS` keeps its
  name, ticket 04's);
- `point_biserial` no longer relabels `pearson`'s record: both call `_pearson_as`;
- `_why_unmeasurable` returns `str | None`, tested with `is not None`;
- `Association.n` documented as the rows measured on, less any the note says were left out;
- `vif_table` and `condition_indices` docstrings: a plain sentence and their guide entries.

Standards axis, answered and left:
- the table bootstrap's own percentile step: see Readings and "For the next tickets";
- loose sizes in entries ("clearly larger", "a little larger"): reworded.

Spec axis: nothing missing. Answered as Readings above: reading "from the cache" pair by pair,
the grouping rule, the global drop loop, every entry at "no", the cell measures, the table
bootstrap, ISLR as the thresholds' source. Beyond the spec and kept: `kind_of`, `FEWEST_ROWS`,
the NaN-with-note cells, the three GVIF columns, the near-dependency flag (Belsley's own rule),
the refusals.

**Beginner reader** (2026-12-03, Opus, on the nine entries, the docstrings and generated
Proposals). Every worked example checked; one bound was off. Done:
- costliest, a Decision keeping every member over 10 made the Proposal vanish: it now stays,
  drops nothing and shows the VIFs, with a test;
- gvif.md's power written backwards: now "4.4 raised to 1 / 4 is 1.45";
- condition indices against VIFs (a VIF of 35.7 beside no near-dependency): the entry now says
  index 30 is a much higher bar and what each table is for; the intercept counts toward "two or
  more", now said; "length 1" now "divided by the square root of its sum of squares"; the
  kilograms-and-pounds example made a near, not exact, copy;
- eta's estimate outside its 0-to-0 interval: the entry now says the interval is for the
  population's share and can run 0 to 0; "1 or nothing" when no spread within: eta would be 1,
  no interval, said in the entry and the note; the upper bound 0.37 now 0.38;
- cramers-v.md's worked example now spells out r~ = 1.99 and k~ = 2.96, which r is meant, and
  why some cells are exactly 0; "the claim shown greyed" now says where;
- the Proposal: VIFs to two decimals (13.23 against 13.22, so the tie stop goes), the tie rule
  in the entry, "drop price_usd, the highest VIF" no longer reads as repeated drops, the group
  of one's grammar, the boilerplate cut;
- overclaims: "the tests stay valid" now "one of the conditions", with a line that a Decision
  made by looking at the Target loses it; "a model can't tell" now "can hardly"; "doesn't make
  predictions worse" now conditional on new data overlapping alike; "usually take longer" now
  "tend to"; "a little larger" now "larger";
- smaller: Spearman's interval compared with Pearson's at first use, "with n in its divisor",
  pearson-r's "how many" now per measure, the grouping rule worded without a false asymmetry,
  flagged members left at 8 explained, "Lineage" glossed, "holds only one value", which part of
  the Split (the rows given; step 41 decides), an integer column now counts as a number (with a
  test), "Clean dataset opens" now `open_clean_dataset`.
Left: the same Proposal id carrying a different change after a Decision is by design (the id
names the group, so the Decision finds it again); dropping both of two exact copies is the rule
(the second's VIF is 35.7 once the first goes), shown in the VIF table; no `>>>` examples, as
no public name was added; eta-squared.md's garbled example sentence is ticket 11's file, noted
here for it.
