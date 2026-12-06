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
