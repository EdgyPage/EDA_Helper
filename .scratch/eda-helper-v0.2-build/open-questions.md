# Open questions from the 0.2 build

Each is the user's to decide: what the Toolbox does or says for the person using it. The
builders and beginner readers raised them; anything the maintainer could settle is already
settled in its ticket's Comments. A reader's report is at `reports/<ticket>-beginner-reader.md`.

## 18 Run plan time estimate

- Show step titles in the estimate table instead of function names? Count the Run plan step
  itself as part of the work (today it can be half of it)?
- After one earlier run the range reads "(25 to 25)": say how many runs it read?
- Where the plan "can't estimate yet", show seconds anyway, and say what "yet" waits for?
- Confirm: a run counts as finished once its Run summary is written; "last 3" means the last 3 to
  start; a step with no earlier rate takes the median of the other steps' rates.

## 21 Data quality rules and duplicates

- Reader stops 1-4, 9-12, 19 and 21, and the guide's "every column matches" wording.
- Confirm: accepting `repeated_unit_key:<column>` keeps each Unit's first row and leaves out its
  later rows; rejecting keeps every row.

## 22 Take-away Dashboard

- Keep the plain Dashboard's instructions on the take-away page? What is its version box for?
- One name: "Take-away Dashboard" (CONTEXT.md) or "the run's own Dashboard" (the printouts)?
- Confirm: applying the same edit twice writes a Causal graph only once.

## 24 One-sided hypotheses

- Keep Fisher's exact test two-sided, with the warning?
- Flag an estimate that went the other way in the ranked line and the ledger (stops 3, 5)?
- The ledger's "Estimate (95% CI)" heading and "Every interval here is a 95% interval" beside
  one-sided bounds (stops 8, 9); "higher" for a percentile change (10); "late lower" for a yes/no
  Target (17).
- Keep `streamed_fits.one_sided_coefficient` with no caller until a Workflow tests a hypothesis
  on a coefficient?

## 25 Leakage audit

- Confirm: "child" means a direct child of the Target's Node, not every descendant; a
  multi-level category Target is not checked; an identifier predicts when the lower end of its
  Unit-resampled skill interval is above 0; the cut-offs are AUC 0.95 and R² 0.9.
- The Report has no link to the guide entry (reader stop 27).

## 26 Model library rows

- Should a refusal of the old names `gamma` and `negative_binomial` point to the new ones?
- Reader stops 1-8: a key to the stated costs' sizes; what each setting controls; cost sizes
  named as their settings are; `kernel_svm` says "between classes" but lists numeric Targets;
  each family's one form and use; the purposes "Strong" and "a check on the others".

## 27 Comparing runs

- explore's step titles say "predict worse than the rest" and "Score the best models": reword
  them? (The comparison test now leaves step titles out, so either works.)
- Refuse a bad `compare_with` when the Report is written (today) or when `go` starts?
- Reader items: a line saying every estimate matches; rounding noise such as 4.4e-16 shown as a
  score; whether the two runs read the same rows; how a long list setting's difference shows.

## 28 Missingness profile

- The claim card shows no p-value or verdict (reader stop 2); no line says when a Target has no
  Predictor missing on 1% of its rows or more (stop 15); the ledger method "missingness" shares
  its name with the Artifact id `test:missingness` (stop 8).
- Reader: six sentences claim more than their numbers show (`reports/28-beginner-reader.md`).

## 29 Two SVM rows

- `approximate_kernel_svm` at its defaults (50,000 rows, 300 components) states 480 MB for a
  number Target and 600 MB for yes/no: its kernel columns, liblinear's copy of them and the fit's
  working copies. Lower the defaults (such as 25,000 rows), given the 1 GB workspace?
- `linear_svr`'s dual solver takes about 2.2 to 2.7 times as long as its rows double (within the
  200,000-row sample, at most about a second). Switch to the primal solver, which scales with the
  rows but fits the squared loss (`squared_epsilon_insensitive`), or keep it? Its scaling test is
  a strict expected failure until then.
- Accept writing a setting whose range the data sets as `"range_from_data": "<words>"`?
- Reader stops 2-4, 10, 12-13: the settings' upper limits past the 1 GB budget; the cost
  column's undefined letters; the shared "read its coefficients" and "Run instead" wording.

## 33 Graph menu

- Reader stops 4 (a table request's y and x), 5 (the `table:model-scores` example), 6, 15, 16
  and 18, and the three claims the reader found stronger than their numbers
  (`reports/33-beginner-reader.md`).
- Confirm: the weekly line groups only by a column with at most 8 levels (the top 7 and
  "Other"); the Q-Q plot reads a 200,000-row sample.

## 48 Leaderboard

- "Within each other's intervals" and "can't rank them" (stop 3), and "may be tuned to these
  rows" (stop 10): the ticket's own wording, which the reader found to claim more than it shows.
- Full and pruned fits each take a slot, so the lone-winner sentence rarely shows (stop 2).
  Count them as one model?
- The baseline as a family, and the identical tables when every model is its own family
  (stop 6); each Confirmation name's role (stop 4); column headers, units and digits (stops 8, 9).
- The guide's effect size with no gap between winner and runner-up, what to do when
  Confirmation disagrees, "fair", and the by-chance claim (stops 13, 14).
- Define "family" and "chosen model" in `CONTEXT.md` (stops 4, 7)?
