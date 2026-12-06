# Model cards

Type: task
Status: resolved
Blocked by: 35

## What to build

D20 Q19, D01 Q23 and D11 Q11: a Model card per fitted model, an Artifact
`model-card:<target>-<model>-<predictors>` in two forms: a Report section in plain words, and a
JSON copy in the Data packet holding no data rows.

- **Every card**: the Predictors in order, each linked to its Lineage, with every transform's λ,
  every pooled level and every fill and indicator (ticket 35); every setting with its default
  beside it (D11 Q11); the seed and sample (and the quantile sample if ticket 23 took it); "chosen
  by `suite.only`" in a narrowed run.
- **Closed-form models** (OLS, Logit, Poisson, quantile regression, Gamma and negative binomial
  regression, log-OLS): the formula written out ("delivery_days = 2.31 + 0.42 × distance_km +
  ..."), the link function, and every coefficient with its interval at the run's level, so it can
  be rebuilt by hand.
- **The shallow tree**: its rules.
- **Every other model**: settings, seed, sample, library versions, and permutation importances
  on a stated Validation sample of 20,000 rows.

## Files

- `eda_helper/model_cards.py`, `eda_helper/suite_models.py` (the tree's rules, the coefficients'
  intervals, permutation importance), `eda_helper/steps_explore.py`,
  `eda_helper/report_explore.py`
- `docs/guide/permutation-importance.md` (new)
- `tests/toolbox/test_model_cards.py` (new), `test_suite_models.py`, `test_steps_explore.py`,
  `test_report_explore.py`

## Implements

D20 Q19; D01 Q23; D11 Q11 (every setting on the card); D28 Q15 (the fill on the card).

## Done when

- A closed-form card's formula, applied by hand to a test row, gives the model's prediction; the
  tree's rules give its predictions.
- The JSON copy holds no data row (a test reads it for every Training value).
- Scaling: permutation importance doubling the Predictors at most 2.5 times as long, its memory
  flat as Predictors double.
- The card's section and the guide entry: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: `tests/toolbox/test_model_cards.py` (new) pins `model_cards.model_card_of(fit, rows, *, chosen_by_only=False) -> ArtifactData` (id `model-card:<target>-<row>-<set>`, data the card's JSON: its keys are in the file's docstring), the closed-form formula worked by hand, the tree's rules, no Training value in the JSON, settings with defaults, fills, pooled levels, and the guide entry; `test_suite_models.py` pins `suite_models.IMPORTANCE_ROWS` (20,000) and `permutation_importances_of(fit, rows)` (`.table` predictor/importance, `.sample` from Validation), with its time and flat-memory tests as the Predictors double; `test_steps_explore.py` pins a card per scored model in the models step's result, its packet JSON, the transform's λ and Lineage, and `chosen_by_only` in a narrowed run; `test_report_explore.py` pins a new part `("cards", "Model cards")` right after `models`, each card linking its JSON and its Predictors' Lineage, the formula, the rules, "X (default Y)" settings, the importances and "chosen by suite.only".
- Implement phase: `model_cards.model_card_of` builds each card (a "test result" Artifact; `CLOSED_FORM_LINKS` names the closed-form rows, quantile_p90 among them; the baseline and the multinomial and ordered Logits take the "other model" branch, the baseline's importance table empty); `suite_models` gains `tree_rules_of`, `IMPORTANCE_ROWS` and `permutation_importances_of` (one shuffle per Predictor by the rows' seed; loss the mean absolute miss for a number Target, the log loss otherwise, weighted as the scores are); explore's profile gains `transform_changes` (each transform's kept change, read with `steps_prepare._kept_change`, imported private: making it public is a two-line refactor for steps_prepare's owner) and the models step makes a card per fit, each Predictor's Lineage the reasons of the Clean dataset's and the step's entries; the Report's `cards` part links each card's JSON and each Predictor's Lineage (a fill's indicator, which has no Lineage of its own, shown as code); new guide entry `permutation-importance` (Black Belt). Cards cost about 12 s of the models step's 121 s in the steps tests' run.
- Review fixes: `card_id_of(target, model="")` builds the id with `artifacts.artifact_id_of` and, without a model, gives the prefix the Report's `cards` part reads (its hand-built f-string gone); `CARD_PREFIX`'s stale comment fixed; `CLOSED_FORM_LINKS` and `FORMULA_LEFT` made one table, `CLOSED_FORMS`, of `ClosedForm(link, left)` records; log-OLS's factor read with the new `suite_models.log_ols_smearing_of`; `_split_conditions_of` gives the conditions one split adds and `_rule_of` writes its left one with `_condition_text`, so one function sends levels left and one writes a condition (`_narrowed` tightens a rule's conditions); the new `_log_losses_of` is the one log loss, which `_loss_of` and the class measures share; names `written`/`found`/`shown`/`held`/`said`/`fitted_on` now say what they hold (`right_side`, `formula`, `term_text`, `levels_open`, `notes_text`, `rows_text`, `parts`); `_card_formula_html` builds its table with `pd.DataFrame(...).rename`; `_transform_changes_of` uses an early `continue`.
- Rows for the one-function table: a Model card's id, `model_cards.card_id_of`; a Model card, `model_cards.model_card_of`; the shallow tree's rules, `suite_models.tree_rules_of`; permutation importance, `suite_models.permutation_importances_of`; a row's log loss, `suite_models._log_losses_of` (private); log-OLS's smearing factor, `suite_models.log_ols_smearing_of`.
- Declined (standards 4): the flat-memory test as the Predictors double exists, `test_suite_models.py::test_permutation_importance_holds_memory_flat_as_the_predictors_double` (with its time twin, `scaling` marks).
- Declined (`_kept_change`): making it public, or moving it, edits `steps_prepare.py`, outside Files; left for the maintainer (a two-line rename of the function and its one caller there).
- Declined (`_sample_of`): a wording function taking population, size, method and seed means changing `wording.sample_size_text`'s signature and its seven callers outside Files; the card's `Sample(rows=np.arange(0), ...)` stays, its docstring saying why.
- Declined (the tree's message chain): `tree_rules_of` reads `fit.estimator.tree.tree_` inside `suite_models`, the module that makes the estimator, as its tree table already does; only the smearing reach left `suite_models`, and it is now behind `log_ols_smearing_of`.
- Declined (own module for tree rules and importances): a new Toolbox file needs a row in `tools/toolbox_registry.py`, outside Files; worth a refactor of `suite_models.py` after this build.
- Declined (the coefficients' JSON shape in `_formula_json`): it is the one place the card's JSON writes it (each value through `json_number_of`), which the Report reads back; the Report's copy is gone.
- Declined (precise types for the card's JSON): an Artifact's `data` is `dict[str, object]` across the Toolbox; a TypedDict is a record shape the one-way test refuses, and a record per card would change the Artifact contract.
- Declined (spec, links): a fill's indicator column has no Lineage entry of its own, so it shows as code; every other Predictor links with `report.predictor_link`, the one link to its Lineage the Report gives. The beginner reader, the `Status:` line and the scaling run are later phases' steps.
- Outside Files, not ours: ruff's E501 on four lines of `eda_helper/dashboard.py` fails `tests/repo/test_standard.py` at the base commit (ticket 37's merge), untouched here.
- **Beginner reader:** [report](../reports/38-beginner-reader.md) (its worktree's absolute path written relative to the repo, the scratchpad's as `<scratchpad>`). Fixed: a card that took every Training row says "every complete Training row, n = …", a sampled one "a stated sample of the complete Training rows, …" (1); the guide entry says importance is for a model whose card writes out no formula, naming robust regression, elastic net and the ordered and multinomial Logits among them (2, the why left for the user); a closed-form card names each category's first level, the one the constant holds (new JSON key `first_levels`), and its coefficients table writes terms as the formula does, with the new `model_cards.term_text_of` (4, 12); the importance paragraph names the card's loss and its units, its table's column says "rise in its …", and a value slightly below 0 is explained (5); a card is named by its model's title, with (full)/(pruned) explained once (6); a transform links its guide entry, "made by the Box–Cox transform with λ 0" (7); the smearing factor links its entry (8); the baseline's card says what it predicts, that it is fitted in every run, and links its entry, and versions read "Fitted with: …" (10); a tree rule reads "Where items > 1.5 and items ≤ 2.5, it predicts 168.6", lower bounds first (11); docstrings at 13, 14 and 15 and guide wording at 16 and 17. For the user: stop 2's why, 3 (`guide.html` is regenerated by tickets 49, 26, 33 and 47 only), 9 (`run_file.SETTINGS` wording), the baseline's value in its JSON (10), 18, 19 (`CONTEXT.md`), and the five claims.
- **Maintainer:** committed with the suite's one failure, ticket 37's long lines in `dashboard.py`, which ticket 40 rewraps; the end-to-end runs are checked by the stage's `--full` run on dev after the merge.
