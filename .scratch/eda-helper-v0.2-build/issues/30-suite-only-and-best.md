# Choosing models: `suite.only` and "best"

Type: task
Status: resolved
Blocked by: 18, 48, G4

## What to build

D10, with D01 Q5 and Q6 as D10 changed them, and round 9's Q8 rule (D10's Comments):

- **`suite.only` as a list** (ticket 11's key): the run fits only the named models, every other
  default skipped; a model that fits no Target is skipped, saying why (reading R5).
- **`suite.only: "best"`:** from the earlier run G4 names, the best of each family in that
  run's top `suite.leaderboard` per Target (D10's Comments, widening D10's "top 3"); refused when
  that run's Targets or Predictors differ, naming the differences. The Run plan says which run
  and which models.
- **Reruns:** a change to the choice reruns from the models step on (ticket 11 made the models
  step's fingerprint read it).
- **The Report** opens with "This run fit 3 of 25 models: ...", and every comparison names only
  the models fitted; the leaderboard (ticket 48) ranks only them.
- **Leads** are still found, worded "among the 3 models fit" (reading R6).

## Files

- `eda_helper/steps_explore.py`, `eda_helper/run_plan.py` (the earlier run's lookup and its
  refusal), `eda_helper/report_explore.py`, `eda_helper/leads.py`
- `tests/toolbox/test_steps_explore.py`, `test_run_plan.py`, `test_report_explore.py`,
  `test_leads.py`

## Implements

D10 and its Comments (round 9's Q8); D01 Q5, Q6 as D10 settles them.

## Done when

- A narrowed run fits exactly its list; a "best" run fits each family's best from the earlier
  run's top 10; a "best" run against an earlier run with other Targets is refused, naming them.
- Changing `suite.only` reruns from the models step only (a test reads which steps ran).
- The opening sentence, the Lead wording, the warning and the refusal: the beginner reader
  reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: `test_leads.py::test_a_narrowed_run_s_lead_is_still_found_and_worded_among_the_models_fit` (seam: `leads.lead_sentence_of(..., models_fit=3)`); `test_run_plan.py`'s "best" block (`plant_earlier_explore_run`, six tests through `run_plan.run_plan_result`: names the latest finished explore run and each family's best in its top `suite.leaderboard`, refuses other Targets or Predictors naming them, either raising or on the Proposal's `refuse`); `test_steps_explore.py`'s suite.only block (through `steps_explore.models` on the example run: a list fits exactly its names, `poisson` skipped with a warning table row, "best" fits the example run's own family bests, other Targets refused naming `priority` and the run's folder; and a `go` after changing `suite.only` reruns from step 6, which already passes from ticket 11); `test_report_explore.py`'s narrowed fixture (the example rerun narrowed: "This run fit k of N models: ..." in the Summary, no unfitted `<model> (full|pruned)` anywhere, Leads worded "among the N models fit").
- Implement phase: `run_plan.best_of_latest_run` (record `BestOfEarlierRun`) finds the latest finished explore run (Run summary in its packet, latest first piece start), refuses where there is none, where its Targets or Predictors differ (each difference named, with its folder), or where a Target has no leaderboard; it reads each leaderboard CSV with stdlib `csv`, and takes each family's first row within that run's own `suite.leaderboard` slots, the baseline aside. The plan adds one evidence sentence naming the run and models, but only when handed the whole Run file: the runner gives step 1 only the sections it reads, and reading `suite.only` there would rerun from step 1, against the rerun rule, so in a real run the Report's opening names the earlier run instead. `steps_explore.models` resolves the choice once (`_chosen_models_of`): a list gives each Target the names that read its type, plus any that read no Target of the run (fitted_models_of then warns "reads only Targets typed as integer"); the choice and `best_from` go in `profile:models` so steps 7 and 8 refit alike. Choices left open: `suite.add` and accepted model Proposals still add beside the list; the baseline is always fitted; "N" in "fit k of N models" counts the non-out models (baseline aside) the run's Target types take; the Lead count is per Target, models fitted less the baseline, worded as `"{segment}, among the 3 models fit"` through the Lead sentence's segment slot since `wording.py` is outside Files. `report_explore` imports `BASELINE_ROW` and `MODELS_PROFILE` from `steps_explore` rather than its own copy/literals.
- Review fixes: done: the plain-expression loop in `_chosen_models_of`; `BASELINE_ROW` defined once, in `run_plan` (steps_explore and the Report import it); `_family_bests_in` reads the leaderboard's own `checked_on_confirmation` marks instead of re-ranking families by slot (no second rule for "the best of each family in the top slots"); `steps_explore.models_offered_for` gives the Report the models offered, so `report_explore` no longer reaches into `MODELS`/`OUT`; `_models_fit_html`'s names (`fitted_rows`, `offered`, `fitted`, `how_chosen`, `named`) and its opening split into three sentences ("This run fit 3 of 25 models: X. The Toolbox has 25 models for its Targets' types, and the Run file's suite.only named these. Every model is measured against the baseline, which every run fits.").
- Rows for the one-function table: "The latest finished run of a Workflow" -> `run_plan._latest_finished_run`; "The best of each family from the latest finished explore run, by Target" -> `run_plan.best_of_latest_run`; "The models a Run file's suite.only chooses, by Target" -> `steps_explore._chosen_models_of`; "The models the Toolbox offers for a set of Target types" -> `run_plan.models_offered_for`.
- Declined (outside Files): `_latest_finished_run` repeats `run_summary.earlier_rates`' finished-run read; the one fix is a shared `finished_runs_of` in `run_summary.py`, outside Files, left for the maintainer. `BASELINE_ROW`'s right home is `suite_models.py`, whose own literal "baseline" (three sites) stays; outside Files. `FITTED_MODEL_NAME` parses `suite_models.model_name_of`'s name back; its inverse belongs beside it in `suite_models.py`, outside Files. "among the 3 models fit" built in `leads.lead_sentence_of` rather than `wording.py` (outside Files), and "among the 1 model fit" reads awkwardly: both for the maintainer to move into `wording`.
- Declined: renaming `models_fit` to `models_fit_count` (the tests phase's seam is `lead_sentence_of(..., models_fit=3)`); a record for `models_fit` or `only`/`best_from` (one int, and one pair resolved once in `models` and carried in `profile:models`, not worth a type); "best" as its own type (the Run file's value is a string, read in one place each); a scaling test for `_family_bests_in` (its loop is over a leaderboard's lines, at most the library's models times two lists, not over rows); `.get("suite", {})` in `run_plan_result` (the runner hands step 1 only the sections it reads, so `suite` is absent there by design).
- For the user (spec review): the Run plan names the earlier run and its models only when handed the whole Run file; in a real run it is silent and the Report's opening names the run instead, because reading `suite.only` in step 1 would rerun from step 1. Also theirs to decide: `suite.add` and accepted model Proposals still add beside a `suite.only` list; the baseline is always fitted. The opening's k counts models fitted over all Targets while each Lead's count is per Target. The beginner reader has not yet run on the opening, the Lead wording, the warning and the refusal (the Definition of done's step, not this phase).
- Wording phase: **Beginner reader** (opus): [30-beginner-reader.md](../reports/30-beginner-reader.md) (saved verbatim but for its absolute paths, written `<scratchpad>` and "the b30 worktree"). Fixed: the opening's second sentence now says what N counts ("The 19 are every model the Toolbox has for its Targets' types, counted over all its Targets", stops 1 and 5), the empty case reads "none, only the baseline" (12), "best" names the top `suite.leaderboard` slots and glosses family (9); the refusal says "than this Run file names", not "than this one" (2); the model-checks lead-in and the models-profile caption say "beyond those a default run fits", not "always run" (8), and the caption is rewrapped so "fit again" attaches to the whole profile, with "empty" for null (13); docstrings: the models step's "naive" is "full" (14), the module doc's "a list fits only" is "keeps only" (4), `run_plan`'s doc says the plan names the run and models only when handed the whole Run file (3), and "latest" is "began last, by the start of its first step, not the one that finished last" (10). Left for the user: stops 1 (one count of models fit), 2 ("best" reading the run's own earlier pass), 4 (the Dashboard's "Fitting fewer makes a rerun quicker"), 6 (suite.only credited with models suite.add or a Proposal added), 7 (the Poisson warning's type words, in `suite_models.py`), 11 (the Lead's "every model" with 1 or 2 models fit), 15 (narrowing reopens Confirmation), and the "best" rank resting on point estimates.
- Fix: `models_offered_for` moved from `steps_explore` to `run_plan` (beside `BASELINE_ROW`, which it reads), since every public function of a steps file is a Workflow step (`test_workflows`); `report_explore` imports it and `BASELINE_ROW` from `run_plan`, and `steps_explore` drops its unused `OUT` import.
