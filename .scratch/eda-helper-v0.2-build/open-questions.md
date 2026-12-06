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

## 30 suite.only and "best"

- The Run plan names the earlier run and its models only when handed the whole Run file; in a
  real run it doesn't, and the Report's opening names them instead (reading `suite.only` in step
  1 would rerun from step 1). Keep it so?
- `suite.add` and accepted model Proposals still add models beside a `suite.only` list, and the
  opening credits `suite.only` with them (reader stop 6). The baseline is always fit.
- The opening's count is over all Targets; each Lead's is per Target (stop 1).
- Reader stops 2 ("best" reading the run's own earlier pass), 4 (the Dashboard's "Fitting fewer
  makes a rerun quicker"), 7 (the Poisson warning's type words), 11 (a Lead's "every model" with
  1 or 2 models fit) and 15 (narrowing a run reopens Confirmation).
- "best" ranks on point estimates, not intervals.

## 34 describe Report

- Rank r, rho, V and eta together in one list of pairs (stop 1)?
- Which pairs become questions: today an interval that leaves out 0 on both Training and
  Confirmation; judge by effect size, or by holding on Confirmation, instead (stop 2)? The pair's
  number column is the question's Target.
- Cluster questions: a column's own log, the split flag, and overlapping columns as Predictors
  (stop 3); split columns read as data (stop 4); an eta below its own interval (stop 5).
- Questions pasted into an explore run on the same data become Primary, and the notebook says
  nothing (stop 9); the build added a warning that an explore run on the same Clean dataset
  isn't a fresh test. Row groups get no question.
- Guide entries worded for explore, such as segment clusters (stop 14).

## 36 Graph requests

- The links notice says "MiB", like the size warning; the spec says "5 MB". The budget is
  5 MiB. Keep "MiB"?
- With one part drawn, the Source line and caption say "none left out" (stop 1).
- The past-50 warning counts duplicates and says "by name" (stop 3).
- **Decided (the user, 2026-12-06):** a request that can't be drawn no longer refuses the whole
  Report: it is listed under "Not drawn, and why" and the rest stands, so fixing it rebuilds
  the Report with no step run. And `go()` checks every request against the data's columns and
  types before any step runs, naming each request ("graphs item 2: ..."). Done on dev.
- Copilot file 02 says to leave `graphs` as `[]`, and nothing explains how to write a Graph
  request (stop 10).
- Confirm: requests sample with a fixed seed (0); a request for a run table no step wrote is
  refused, listing the run's tables; duplicate warnings come from the Run file check.

## 32 Model settings

- **Decided (the user, 2026-12-06): left as it is.** In a real run the runner hands the Run plan
  step no `suite`, so its memory warnings may not show outside tests (reader claim 3, stop 4).
- The guide says "a value outside its range runs as written, with a warning", untrue of
  `l1_ratio` above 1 (that fit is left out with a failed-fit warning) and of `gamma` (claim 5).
- The forest's "16 bytes a leaf" and "would hold about N MB" are stated without a hedge, while
  measured memory is several times higher (claims 1, 2). Recalibrate `rules.json`'s memory
  coefficients against the measured peaks in the ticket (forest about 4x low, sampled design
  about 3x low, kNN high)?
- How `iterations` interacts with early stopping, "in step with their number" (stop 2);
  `l1_ratio` 2's "uses it as written" and "runs best in" (stop 3); each warning naming both
  directions (stop 9); why small coefficients matter (stop 12); `>>>` examples.
- Confirm: one Report line per changed setting, each model's † linking to its first line; a
  shared "Every sampled model" line; no warning for a proposed model's settings; `gamma` takes
  "scale" or a number; an `l1_ratio` outside the library's range drops that fit with a warning.

## 39 Analyst notes

- Two kinds of "notes" now: the Run file's `notes` fields and `notes.md`. Rename one (stop 1)?
- Should `go()` say when it writes `notes.md`, or when a heading names no section (stop 2)?
- The note slots may hide after a click in the contents rail, since `:target` moves off
  `#notes` (stop 6). Acceptable?
- A short explanation at the top of `notes.md` (stop 10)?
- Name `notes.md` in `__init__.py`, the Copilot files, docs and CHANGES.md (stop 13)? (Ticket 43
  writes Copilot file 09, graphs and notes.)
- Should `go()`'s docstring warn that the Report shows a note's claims unchecked?

## 35 Fills

- A category Predictor's fill gets no `_was_missing` indicator, since its "(missing)" level marks
  the same rows; the spec said "each beside a missing indicator", and CONTEXT.md says so too.
  Keep the build (and fix the glossary) or add the indicator?
- The Lineage sentence's row count covers all three parts, not only Training. Keep it? Should
  a Lineage entry say a category's missing level is the default?
- Should `run.decide` refuse a bad fill value at `decide`, not at the next `go`?
- Should a fill named for a column also cover that column's log transform?
- Should the guide say how to read a filled Predictor's coefficient?
- The beginner reader flags overclaims in the guide entry ("the scores stay honest", "lets the
  model learn that the filled rows differ", "a gap shows in the indicator's own coefficient")
  and that the Proposal doesn't cite the Missingness finding.
- The leaderboard sentence keeps "n = ... Validation rows" without the filled count, which the
  Data packet caption and scores table give. Enough?
- Effects doesn't yet state its dropped count (effects' files weren't 35's).

## 37 The Model library panel

- Choices the build made: the Model library field edits `suite.only`, the model names in
  `suite.add` and each model's settings; `add` became "Tests and charts to add"; `settings`
  became the sample_rows box plus a "Take it out" list; the JSON box is gone. Switching to
  "Only the ticked models" starts from the models fitted now; "best" remembers the ticks.
- Under "best", every always-run row shows ticked and greyed out with no word on why (stop 3).
- Under "The defaults", unticked proposed models still drive the memory warnings and the
  share-of-work total (stop 4), so the shares don't add up to 100% (stop 5).
- The knn "name it in suite.add or take its settings out" sentence doesn't fit the panel: the
  only way out is tick, clear, untick (stop 13).
- "Tests and charts to add" lists no valid names (stop 17).
- Claims that say more than their numbers: "It runs best from {range}" (a vetted default, not
  an optimum), "would hold about N MB" (a rough count), "about {share}% of the work".
- Maintainer follow-up, not a decision: the settings sentences are written twice (run_file.py
  and the page script) and belong in rules.json.

## 43 Copilot files 09 and 11

- Should file 11 explain why overlapping columns become a suggested Target with the columns it
  overlaps as its Predictors? The describe Report gives no reason either.
- Should file 11's R8 say why the run uses a later Clean dataset, and what to write when the
  person names none?
- Should file 09 give rules for the unknown_kind, table_misfit, group_not_category and
  too_few_values refusals, and say where to find a Data packet table's id?
- The proxy round (each file's tasks with and without it) is run by the maintainer; its scores
  go in ticket 43's Comments.
- Proxy round: file 09 scores 6 of 6 with the file and 3 of 6 without; file 11 scores 6 of 6
  either way, so its tasks need a harder one before its score means anything (maintainer's).

## 38 Model cards

- Why robust regression, elastic net and the ordered and multinomial Logits get importances in
  place of a formula: the guide names them but gives no reason (stop 2).
- The settings line's wording, such as "50,000 rows (default 50,000)" (stop 9).
- Should the baseline's predicted value go in its card's JSON (stop 10)?
- The permutation importance entry says "Source checked: no" (stop 18).
- CONTEXT.md's Model card entry says a model "can be rebuilt and used on new data", more than a
  card gives (stop 19); and "so it can be checked and rebuilt" on baseline and importance-only
  cards claims more than they hold.
- Maintainer follow-ups, not decisions: make `steps_prepare._kept_change` public (after 42,
  which owns steps_explore.py); `wording.sample_size_text`'s signature, so a card needs no empty
  Sample; tree rules and permutation importance may move out of suite_models.py.

## 40 Asking for a graph on screen

- The `no_kind_fits` wording ("this request") and the kinds' purposes in rules.json (1, 10);
  the Effects dot plot's purpose reads causally.
- The first column and the first fitting kind are picked by default (9). Keep?
- The id's shape (11); why only two kinds draw from run tables (12).
- The panel's warnings stay until the next Add or Remove (16). Keep?

## 41 Copilot file 08

- Say whether naming a proposed model in suite.add or suite.only fits it without a Decision
  (it does) (stop 2)?
- R9 says each filled Predictor gets an indicator, but a "missing_level" fill gets none (the
  same question as 35's); why write "missing_level" when an unfilled category keeps missing as
  a level anyway (stop 12)?
- Patterns rows for R10's fill refusal and "has no value on any Training row" (stop 13)?
- Which models sample_rows samples; each model's purpose and family; a shape for objective
  edits; what a columns.fills change reruns (stops 5, 9, 16, 17)? Say "best" can be a tie?
  The file has about 200 characters of room under 9,000, so each needs a trim elsewhere.
- Ticket 45 adds file 08 to file 00's Index and R1.
