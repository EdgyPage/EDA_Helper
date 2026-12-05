# Round 5: the Copilot files, graphical models, outliers and drift, understanding a model, conformal intervals, decisions from costs, the paired comparison

Questions for tickets 43, 21, 31, 32, 33, 34 and 45. Each has a recommendation. Answer "all else
as you said" to take every recommendation you don't name.

"Don't refuse ever" (the user, round 4) holds throughout. A screen warns and never refuses. A
run stops only on what can't run at all: an unknown name, or a value of the wrong type. Every
other problem below is a warning plus a sentence in the Report.

## 43 - The Copilot files for 0.2

Facts: `copilot/` holds 8 files, and 00's index says "Copilot files for EDA Helper 0.1.0" and
"one of the eight files". Every file but 00 sits at 8,500 to 8,850 characters of the 9,000 limit
(`tests/repo/test_copilot_files.py:36`); 00 is at 6,538. Ticket 62 already adds the full
scorecard to 05, which is at 8,809. 00 routes by index ids P1 to P7 and rules R1 to R9 (plus A
rules). `tools/copilot_tasks/` holds 59 tasks, one TOML file per Copilot file.

❓ **Q1 - Which file teaches what:**
- (a) squeeze 0.2 into the existing files;
- (b) add new files, each under 9,000 characters.

➡️ (b). Four new files, and short pointers in the old ones:

| New file | Teaches |
|---|---|
| `08-choosing-models.md` | `suite.only` (names or `"best"`), `suite.settings` and their warnings, `suite.search` and `suite.pin` (0.3), `columns.fills`, reading the Model library page |
| `09-graphs-and-notes.md` | the `graphs` section, the Graph menu's kinds, `notes.md` and `report.html#notes` |
| `10-a-run-s-models-afterwards.md` | `run.model(...)`, `predict(path)`, `card`, the prediction table's columns, reading a Model card |
| `11-describe-and-comparing-runs.md` | the `describe` Workflow's Run file and Report, "Questions worth asking", `compare_with` |

The Run summary goes in 05, the take-away packet in 01, and 00's Terms gain the new words. Each
old file is trimmed to make room for its one-line pointer.

❓ **Q2 - Index and rule ids:**

➡️ 00 is rewritten for 0.2.0: "the twelve files"; new index lines P8 to P11, one per new file;
new rules continuing from R10:
- **R10:** choosing or narrowing models, or a model's settings: 08. Writing any other Run file
  section: 02.
- **R11:** asking for a graph, or writing a note: 09. Explaining a graph already in the Report:
  05.
- **R12:** using a model after the run, or a prediction file: 10.
- **R13:** a run with no Target, or comparing two runs: 11.

Ids already given never change meaning.

❓ **Q3 - The evaluation's new tasks:**

➡️ 6 tasks per new file (24 in all, 83 in total), each file's TOML written before the file is
tuned:
- 3 `held_out` and 3 `dev`;
- kinds: `run_file_edit` for 08, 09 and 11; `notebook_code` for 10; one `report_explanation` each
  for 05's Run summary and 10's Model card;
- 3 new `routing` tasks in 00's set, one for each of R10 to R13 but R12, whose routing is
  already plain.

The export's rule holds unchanged: arm C's held-out pass rate must not fall.

❓ **Q4 - "Don't refuse ever" and file 07:**

➡️ 07 keeps its name and job, "Fixing a refusal", and gains a short "A warning in the run's
output" step. A warning needs no fix; the person reads it, and where it names a setting, may
change it. Refusals left in 0.2 are only unknown names and wrong types, so 07's examples are cut
to those plus the data refusals that stay. Its tasks are rewritten to match.

## 21 - Probabilistic graphical models (0.3)

Facts: `graph_data.py` already reads one cross-product table per part and tests partial
correlations on normal scores, binned for adjustment. Its threshold is 0.02, or twice the noise
floor where that is higher (`graph_data.py:71`), and it gives no p-values at size. PC-stable
uses it, tiered by the Nodes' time order, on Training, re-measured on Validation.
`effects_models` already fits each Node's effect by streamed OLS or Logit, inside "if the drawn
graph is right". The 29 leakage audit already refuses a child of the Target in the drawn graph.

❓ **Q5 - The Markov blanket: where, how compared, how flagged:**

➡️ IAMB runs on the existing `partial_correlation` and threshold, over the cross-product table,
on Training, and each member is measured again on Validation.
- **explore:** per Target, a table of the Target's blanket found from the data, with each
  member's strength and interval.
- **effects:** the same table beside the drawn graph's blanket (parents, children and the
  children's other parents), with three lists: in both, only in the graph, only in the data.
  Worded "the data and the drawn graph agree on 5 of 7; the data finds a link the graph lacks
  between X and the Target (0.06, 0.05 to 0.07)".
- **A found child of the Target:** gets a leakage warning and a Proposal to leave it out (the
  drawn child is already refused, by 29).
- **Selection:** the blanket becomes a Predictor list beside "full" and "pruned" in 23's search.

❓ **Q6 - The Bayesian network's Model library row:**

➡️
- **Target types:** all five. It runs when named, and in effects once a graph exists.
- **Its fit:** each Node's columns are fitted on the columns of its parent Nodes with what the
  Toolbox already has: OLS for a number, Logit for yes/no, Poisson for a count, and the
  multinomial or ordered Logit on the 200,000-row sample.
- **Prediction:** the Target is predicted by its own regression on its parents. Inference from
  children needs sampling or a junction tree, and is out for 0.3.
- **Cost:** the sum of its Nodes' stated costs.
- **Model card:** each Node's formula, so it can be rebuilt.
- **Guide entry:** "Bayesian network on the drawn graph".

❓ **Q7 - "What if" questions:**

➡️ One kind only: "if Node X were set to x for every Unit, the Target's mean (or rate) would be
y", worded inside "If the drawn graph is right". It is answered by passing a 10,000-Unit
sample down the graph, Node by Node, each Unit drawing from its fitted regression, with a
Unit-resampled interval.
- A value of x outside the range Training saw gets a warning, and the answer is greyed.
- It is asked in the Run file as `effects.what_if: [{"node": "staffing", "value": 12}]`.
- Questions about a single Unit ("what would this order have done") are out.

❓ **Q8 - The Gaussian graphical model, and the out rows:**

➡️
- **Columns:** explore's number columns (and describe's), on normal scores so skew doesn't
  matter.
- **The fit:** scikit-learn's `GraphicalLassoCV` on a 200,000-row Training sample, with the
  penalty chosen by its 5-fold cross-validation grouped by Unit.
- **The drawing:** the Causal graph's layout code, undirected edges only, each edge's width
  showing its partial correlation, edges under the 0.02 threshold hidden.
- **What an edge may claim:** "related once every other number column is adjusted for", never
  a direction or a cause.
- **The out rows** (energy-based models, HMMs, general Markov random fields): naming one in
  `suite.only` warns with its reason and is skipped, since the run can go on without it. The
  Report lists what was skipped, and the guide's Model library page shows the reasons.

## 31 - Outliers and drift (0.3)

Facts: the periods Workflow already measures how weeks' distributions differ
(`period_search.distances_of`), which is drift over time. Leads already compare a Segment's
missing and repeated rows with the rest (`leads.py:316`). The Split is never plain random, so
the parts can differ on purpose (time blocks). Opening the Confirmation part is counted, with a
warning past one (`run.py`).

❓ **Q9 - Finding unusual rows:**
- (a) isolation forest;
- (b) Mahalanobis distance on a robust covariance (MinCovDet);
- (c) both.

➡️ (a) by default, (b) when named. scikit-learn's `IsolationForest` takes every Predictor
(categories as codes) and fits 100 trees of 256 rows each in seconds. It scores every
Training row in chunks, O(n × 100 × log 256). The 1% of rows with the highest scores are marked
unusual. MinCovDet reads only number columns, is fitted on a 200,000-row sample, and costs
O(m·p²) per step.

❓ **Q10 - What is done with them:**

➡️ Three things, never deleting them:
- **Shown:** the unusual rows described by how they differ from the rest, as describe's groups
  are ("price above 9,000 in 71% of them, against 2% elsewhere"). Their row numbers go in a
  Data packet table.
- **A Segment:** "unusual rows" joins explore's Segments, so the Report says whether the models
  miss them more.
- **Row selection:** fitting without them is offered as a variant in 23's search only when
  named, and the Model card and Report say so.

❓ **Q11 - Drift: which measure, and over what:**

➡️
- **Measure:** one measure for every column, the population stability index (PSI). Number
  columns use Training's deciles as bins; categories use their levels. Its usual reading:
  under 0.1 stable, 0.1 to 0.25 moderate, over 0.25 large.
- **Between parts:** Training against Validation, and Training against Confirmation, using
  Predictors only.
- **Between years:** each year against the first, when there is a date.
- **Shifts inside a year:** the Report points to a periods run, which finds when the shift
  happened. No new over-time method.
- **Cost:** one pass per column.

❓ **Q12 - Adversarial validation, and whether it opens the Confirmation part:**

➡️ Gradient boosting, on 200,000 sampled rows, is asked to tell Training rows from Validation
rows, and Training rows from Confirmation rows. It reads Predictors only, never the Target.
- **The result:** an AUC near 0.5 means the parts look alike. Over 0.7, the Report names the 5
  Predictors that tell them apart most (by permutation importance).
- **Not an opening:** no Target or score is read, so it isn't counted as an opening of the
  Confirmation part. The Run summary records that it read the Confirmation part's Predictors.

## 32 - Understanding a model (0.3)

Facts: round 3 put permutation importance on a 20,000-row Validation sample on every Model card
without a closed form (20). The Graph menu (13) has no model-curve kind yet. The sample cap is
200,000 Training rows.

❓ **Q13 - Permutation importance:**

➡️ Computed for every fitted model, the closed-form ones too, on a 20,000-row Validation sample
with 5 repeats.
- **What is permuted:** each Predictor as a whole column (all of a category's terms together),
  never one term.
- **What is measured:** the drop in the model's main score, with a Unit-resampled interval.
- **Collinear Predictors:** a cluster of them (from `collinearity`) is also permuted together.
  The Report says "together they matter; alone each looks small" where that happens.
- **Cost:** Predictors × 5 × one prediction of 20,000 rows, per model.
- **Wording:** "the model leans on X", never "X drives the Target".

❓ **Q14 - Partial dependence and ICE:**

➡️ A new Graph menu kind, "model curve" (model × Predictor). Each curve shows:
- the model's average prediction over 20 points, from the Predictor's 5th to 95th percentile,
  on a 2,000-row sample;
- 50 ICE lines, faint, behind it.

It is drawn by default for each Target's best model and its top 5 Predictors by importance, and
any other is drawn by a Graph request. Its caption says it shows the model, not the world, and
that Predictors which move together make the curve less trustworthy.

❓ **Q15 - Learning curves:**

➡️ Gradient boosting and the explanatory model are refitted at 12,500, 25,000, 50,000, 100,000
and 200,000 Training rows (the cap), each scored on Validation with its interval. That's 5 more
fits each, shown in the Run plan's estimate. The Report reads the last step:
- "doubling from 100,000 to 200,000 rows improved the median miss by 0.3 days (0.1 to 0.5):
  more data may still help";
- or, when the interval crosses zero, "no measurable gain from more rows".

Other models get a curve only when named.

## 33 - Conformal prediction intervals (0.3)

Facts: models are fitted on Training only; Validation chooses them, and Confirmation is opened
once to confirm (v1). Round 3's prediction table has `interval_low`/`interval_high` "where the
model gives one", and an `uncertain_because` column (20). Grouping columns name Segments.

❓ **Q16 - Which rows calibrate the intervals:**
- (a) the Validation part's errors;
- (b) a slice carved from Training;
- (c) cross-conformal refits.

➡️ (a). The model never trained on Validation, and with 200,000 rows, choosing among 20 models on
them barely moves a quantile. The Confirmation coverage check (Q18) is the honest test. (b)
costs Training rows, and (c) costs 5 to 10 refits per model.

❓ **Q17 - Number Targets, classes, Segments and the level:**

➡️
- **Number Target:** the interval is the prediction ± the 90% quantile of Validation's absolute
  errors. For a skewed Target, it uses Validation errors from the two quantile regressions
  (CQR), so the interval can be lopsided.
- **Class Target:** a prediction set holds every class whose chance is at least the threshold
  found on Validation for 90% coverage.
- **Segments (Mondrian):** one quantile per level of each Grouping column with at least 500
  Validation rows; smaller levels use the pooled quantile and say so.
- **The level:** 90% by default, set as `suite.coverage: 0.8` to `0.99`. A value outside that
  warns.

❓ **Q18 - Where they show, and the coverage check:**

➡️ Conformal intervals become the prediction table's one interval for every model. They are
prediction intervals, not a coefficient's confidence interval, and the column headers say so.
- **Classes:** they get a `prediction_set` column.
- **New rows in an unseen level:** they get the pooled interval, and `uncertain_because` says so.
- **The coverage check:** on the Confirmation part (the same single opening as the scores), the
  Report states the coverage achieved per Segment: "covered 88.7% (88.3 to 89.1) against 90%
  promised". Any Segment under the promise by more than its interval allows gets a warning;
  with a time-blocked Split, the warning says the data may have drifted (31).

## 34 - Decisions from costs (0.3)

Facts: ticket 62 (v1 build) scores a Target of classes with a confusion matrix at the most
likely class (a chance of 0.5 or more for yes/no), and leaves thresholds to this ticket. Models
giving chances already have a calibration curve with 10 bins (`suite_models.py:138`).

❓ **Q19 - How costs are written:**

➡️ `objective.costs`, per Target, as a full matrix in business units, actual class by decided
class, with correct decisions 0 by default and a gain written as negative:
`{"late": {"yes": {"no": 400}, "no": {"yes": 50}}, "units": "$"}`.
- A cost per row, read from a column (such as each order's value), is allowed only when named:
  `"cost_column": "order_value"`.
- A missing cell is 0 and gets a warning. A wrong type stops the run.

❓ **Q20 - Choosing the yes/no threshold, and its uncertainty:**

➡️ The threshold that minimizes the expected cost per row on Validation, searched over the
Validation chances' 1st to 99th percentiles. The uncertainty is shown two ways:
- **the threshold's interval:** the minimizing threshold in each of 2,000 Unit resamples;
- **the cost at the threshold:** with its interval.

It is checked once on the Confirmation part, beside the cost at the most likely class (62's
confusion matrix is redrawn at the chosen threshold). It runs only for models whose
calibration passes; a poorly calibrated model gets a warning, and its threshold is shown greyed.

❓ **Q21 - A Target of several classes:**

➡️ No threshold search. Each row is decided by the class with the least expected cost, given the
model's calibrated chances (the cost-weighted rule). The Report shows the cost per row against
62's most-likely class, each with its interval, and the confusion matrix at that rule. Ordered
Targets use the same rule.

❓ **Q22 - The Report's statement and the curve:**

➡️ A fixed graph, the cost curve: expected cost per row against the threshold, with the chosen
threshold and 0.5 marked, and the interval as a band. Its sentence: "At a threshold of 0.23,
chosen on Validation from your costs, the expected cost is $41 per order (36 to 47), against $58
when deciding by the most likely class; checked on Confirmation: $43 (38 to 49)." It is
exploratory, marked "Checked on Confirmation" as 62 labels scores. The threshold also goes on
the Model card, and the prediction table gains a `decision` column.

## 45 - Comparing runs: the paired difference (0.3)

Facts: 44's 0.2 section compares the two Data packets' scores side by side, each with its own
interval. Each run saves its models with hashes, refitted exactly when a pickle won't load
(20). Clean datasets are versioned and never changed. `intervals.unit_resampled_intervals_of`
already scores several statistics on the same resamples.

❓ **Q23 - What is compared, and how:**

➡️ It runs only when both runs read the same Clean dataset version and the same Split (the same
part per row). Compared are each Target's best model in each run, plus every model present in
both runs under the same name and Predictor list.
- Both runs' saved models predict the same Validation rows.
- Each error measure's difference (newer less earlier) is measured on the same 2,000 Unit
  resamples, so the interval is paired.
- It is computed inside the Toolbox from the Clean dataset's columns, not through the public
  `predict`, which reads Raw data.
- The Confirmation part is never used, so choosing a run on it can't happen.

❓ **Q24 - The wording, and when the runs don't share the data or the Split:**

➡️ "On these 200,000 Validation rows, the newer run's gradient boosting misses by 0.4 days less
at the median (0.2 to 0.6). Both runs chose their models on these rows, so each run's own score
may be slightly flattering; the difference is a description of these rows."

When the data or the Split differ, nothing is refused. The section shows 44's side-by-side and
one sentence on why no paired difference is possible ("the runs read clean-orders-3 and
clean-orders-4").

## Graduating from the fog

- **A claim's test and p-value:** Q13 and Q20 add more measures with intervals to claims, so
  recording each claim's test and p-value can be ticketed beside them.
