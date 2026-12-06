# The Model library's rows and its guide page

Type: task
Status: resolved
Blocked by: 12, 20, 23, G12

## What to build

- **The rows in `rules.json`** (D12 Q1, reading R2): each Model library row's name, title, what
  it's for (one line), Target types, tier, family (G12), its vetted settings with default and
  range (D11 Q8 and Comments), its stated cost (ticket 12), the reason it is out (out rows
  only) and its guide entry's anchor. `suite_models.MODELS` joins each row to its fit and
  predict functions.
- **The renames** (D12 Comments): the model rows `gamma` and `negative_binomial` become
  `gamma_regression` and `negative_binomial_regression`, so `suite.add` names one thing; their
  Proposals and the Run file's allowed names follow; the change goes in this ticket's Comments
  for `CHANGES.md`.
- **The guide page** (D12 Q4, D01 Q17): a generated "Model library" page at the top of the
  Statistics guide, built by `tools/build_guide.py` from `MODELS`: one table of every row
  (name, what it's for, Target types, tier, family, stated cost in big O, settings, link to its
  entry) and the out rows with their reasons. The sources test holds it to `MODELS`. It has no
  script.

## Files

- `eda_helper/rules.json` (its models section), `eda_helper/suite_models.py`
- `tools/build_guide.py`, `tests/repo/test_build_guide.py`
- `docs/guide/gamma-regression.md`, `docs/guide/negative-binomial-regression.md` (the row names
  they run as), `eda_helper/guide.html` (regenerated)
- `tests/toolbox/test_suite_models.py`

## Implements

D12 Q1, Q4 and Comments; D11 Q8 (the vetted settings, as data); D01 Q5, Q17; R2.

## Done when

- `MODELS` holds the same 25 models as before, renamed as above, each with its family; every
  explore Report on the example is unchanged but for the two names.
- The guide page lists every row, and the sources test fails on a planted row missing from it.
- The guide page and the renamed names: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: `tests/toolbox/test_suite_models.py` "The Model library's rows" (the 25 names with `gamma_regression` and `negative_binomial_regression`, the old names refused, the checks' Proposals renamed, each row's `family`, `settings` as records of `name`/`default`/`low`/`high`, one-line `purpose`, `out_reason` only on out rows and in their refusal, the stated cost under the row's name, and `rules.RULES["models"]["rows"]` holding each row's data with `settings` as `{name: {"default", "range": [low, high]}}`) through `suite_models.MODELS`/`model_row`/`rows_for`/`model_checks_of`; `tests/repo/test_build_guide.py` "The Model library page" through `build_guide.guide_page(root, models=...)` (default `MODELS`), `MODEL_LIBRARY_ANCHOR` (section after About, before the entries), one `<tr data-model="<name>">` per row, `BUILT_BY` holding `eda_helper/suite_models.py` and `eda_helper/rules.json`, and the committed `guide.html` held to `MODELS` with a planted row found; the two existing page tests now pass `models=`. The stated-cost test passes already (a guard that the renamed rows' costs follow).
- Implement phase: `rules.json` gains a `models` section (`rows`, each with name, title, purpose, target_types, tier, family, settings as `{name: {"default", "range"}}`, out_reason on out rows, guide_entry); `suite_models.MODELS` is built from it, each row joined by name in `JOINS` to its fit, predict and `alternative` (left in Python, since the multinomial Logit's names `MOST_CLASSES`); new `ModelSetting`; `OUT_REASONS` gives way to `ModelRow.out_reason`; `TREE_DEPTH`, `ELASTIC_NET_L1_SHARE`, `ELASTIC_NET_ROWS`, `FOREST_*` and `KNN_*` now read their setting's default, so each number is written once (gradient boosting's and the linear SVM's settings are sklearn's defaults, still not passed explicitly). Renamed `gamma`/`negative_binomial` to `gamma_regression`/`negative_binomial_regression` in the rows, their checks and Proposals, `fit_gamma_regression`/`fit_negative_binomial_regression`, the Run file's allowed models and the stated costs' keys and `_fits` sizes. `build_guide.guide_page(root, models=None)` adds the "Model library" section (`MODEL_LIBRARY_ANCHOR = "model-library"`) after About: one `<tr data-model>` row each, then "Why the out rows are out"; its table is written in `build_guide.py`, not by `page.data_table`, which can't put a `data-model` attribute on a row (a row-attribute option there would let it). guide.html and dashboard.html regenerated.
- For `CHANGES.md`: the models `gamma` and `negative_binomial` are now `gamma_regression` and `negative_binomial_regression`, in `suite.add`, `suite.only`, `suite.settings` and their Proposals' ids (`model:<target>:gamma_regression`), so no model shares a distribution's name.
- The `models` section holds `"sentences": {}` beside `rows`, since every section of the rule data holds sentences (`test_rules.py`, `test_dashboard.py` read each).
- Outside Files: `tests/toolbox/test_suite_models_more.py` calls `fit_negative_binomial_regression` (renamed) and its expected row names and Proposal ids follow the rename, as do `tests/toolbox/test_steps_explore.py`'s and `tests/toolbox/test_report_explore.py`'s; `tests/toolbox/test_rules.py`'s `READERS` names `suite_models.py` for the new section; `tests/repo/test_readme.py`'s `MODELS_ACCEPTED` names `model:order_value:gamma_regression`; `tests/toolbox/test_dashboard.py`'s expected list of models names the renamed two; `eda_helper/dashboard.html` regenerated (it embeds `rules.json`); `tests/repo/test_build_guide.py`'s synthetic `FILES` in the export test lists `suite_models.py` and `rules.json`, now among the guide's sources.
- Left undone (outside Files): `docs/main-readme.md` still names `model:order_value:gamma` (steps 19 and 21) and `["gamma"]`; until it says `gamma_regression`, the slow README walk (`test_every_proposal_is_decided_the_models_the_readme_names_among_them`, `--full`) fails on the README's text.
- Review fixes: `model_row_html` writes its "none" defaults with an `if`, not `or`. The settings are now read once, at the seam, into `ModelSetting` records (`SETTINGS: dict[str, dict[str, ModelSetting]]`, built by `_settings_of`; `ModelSetting` moved up beside it), so `TREE_DEPTH`, `FOREST_*`, `KNN_*` and `ELASTIC_NET_*` are `.default`, typed `int | float`, and `_row_of` takes its settings from `SETTINGS`. `JOINS`' unnamed 3-tuples are now `MODEL_CODE: dict[str, ModelCode]`, a record of `fit`, `predict` and `alternative`. guide.html rebuilt.
- Declined (standards 1): the Model library's table is still written in `build_guide.py`. To fix it, `page.data_table` (in `eda_helper/page.py`, outside Files) needs a row-attribute option so it can write `<tr data-model>`; that is left for the maintainer.
- Declined (standards 3, the rest): `MODEL_DATA` and `_row_of`/`_settings_of` take `dict[str, object]`, as `costs.COSTS` and `rules.RULES` hint the rule data. A precise hint would be a TypedDict, which the type-hints standard's "plain types only" rules out. The typed values are made at the seam: `_row_of` builds `ModelRow` and `_settings_of` builds `ModelSetting`, and `test_rules.py` holds the JSON's shape.
- Answered (standards 4): the rename is this ticket's own decision ("What to build", the renames, D12 Comments). The note for `CHANGES.md` is above.
- Declined (smells): `ModelSetting` already is the record its `default`/`low`/`high` travel in. A row's facts live in the rule data, with fit, predict and `alternative` in `MODEL_CODE`: functions can't be data, and the alternatives name `MOST_CLASSES`. Its stated cost lives in `rules.json`'s costs section under its name, which is ticket 12's one source, read by `big_o_of`. That answers the spec's "stated cost" note too. `model_row_html` stays with `entry_html` in `build_guide.py`, which builds the guide page; `page.py` stays generic. `guide_page(root, models=None)` is the seam the tests phase's planted-row test needs. The function-level imports and the repeated `toolbox_page_module().escaped_text` follow the file's pattern (`entry_html`): they keep the export from importing the checkout's Toolbox when it imports this file.
- Spec (c): `docs/main-readme.md`'s `gamma` names (outside Files) are still left for the maintainer, as noted above. The beginner reader and the Definition-of-done runs are later steps, not this phase.
- Beginner reader: [reports/26-beginner-reader.md](../reports/26-beginner-reader.md) (its worktree path written as `<user folder>`). Fixed: About now names the Model library first, then the Ideas and Methods (stop 11); a row's name cell shows its title beside it, and the intro says so (stop 10); a row with no Target reads "no Target", explained in the intro (stop 6); a setting reads `name = default (low to high)` (stop 13); `ModelRow`'s docstring says "its entry … in the rule data's costs section" (stop 12). guide.html rebuilt. Left for the user, since each changes what a sentence claims or adds content: a key to the stated costs' sizes on the page (stop 1); "the least and most it may be set to" and `ModelSetting`'s "as the Run file's `suite.settings` names it", while nothing applies or range-checks a setting before ticket 32 (stop 2); a phrase for what each setting controls, and C in the linear SVM's entry (stop 3); cost sizes named like their settings (`boosting_depth`/`leaves`, `boosting_iterations`/`iterations`, the shallow tree's fixed 3) (stop 4); kernel_svm's "between classes" against its numeric Target types (stop 5); the families' one form and use (stop 7); the old names' refusals pointing to the new (stop 8); `docs/main-readme.md`'s `gamma` ids (stop 9); and the purposes "Strong", "which every model should beat", "a check on the others", and kernel_svm's out reason without a figure.

**Rows for the one-function table.**

| Task | Function (tickets) |
|---|---|
| A model's row of the Model library, from the shared rule data | `suite_models.MODELS` / `suite_models.model_row` (26) |
| A model's vetted settings, with default and range | `suite_models.SETTINGS` (`ModelSetting`) (26) |
| The Model library's table on the Statistics guide page | `build_guide.model_library_html` (26) |
- Maintainer: `docs/main-readme.md` names `model:order_value:gamma_regression` and `["gamma_regression"]` (steps 19, 21), so the slow README walk reads the renamed model. The CHANGES.md note waits for the 0.2 release check, which writes 0.2's change notes.
