# Notebooks and the Dashboard for experiment and forecast

Type: task
Status: resolved
Blocked by: 03, 23, 27

## What to build

The two new Workflows' notebook text and their Dashboard sections, as the other
Workflows have them, and the Study's starter text that counts the Workflows.

## Files

- eda_helper/notebooks.py
- eda_helper/dashboard.py and the generated eda_helper/dashboard.html
- eda_helper/study.py
- tests for each

## Implements

D37 Q8; D38 Q13.

## Done when

- Each new Workflow's notebook runs top to bottom on the Example Study.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: `tests/toolbox/test_workflow_notebooks.py` (through `notebooks.notebook_text` and the written notebook: experiment's Run file step names `objective.hypotheses` with each `run_file.HYPOTHESIS_KEYS` key, its words define **Factor** ("at random") and its `experiment.factors` line says Factor; forecast's names `forecast.group` as an optional Grouping column, `forecasting.TOP_LEVELS` levels and "Other", `null` for none; and, with `--full` on the `walked` Example Study's Clean dataset, the experiment (Factor `site`, Target `order_value`, one hypothesis) and forecast (`order_date`, `order_value` summed, by `site`) notebooks run top to bottom to their Reports, every key written named by the notebook's step; both walks already finish, failing only on the step's missing keys), `tests/toolbox/test_dashboard.py` (the embedded `panels`: the experiment panel's intro, `factors` and `three_way` help say Factor(s) and "at random"; the forecast `group` help says Grouping column, `TOP_LEVELS` and "Other"; each new Workflow shows objective, inputs, its section, compare_with, decisions, already true) and `tests/toolbox/test_study.py` (`Study.new_run`'s docstring counts `workflows.WORKFLOWS` in words, names each, and its experiment line says Factor).
- Implement phase: `notebooks.py` adds **Factor** to the words ("set at random", worded without causal words, which the notebook text bans outside effects), an experiment `objective.hypotheses` line (at least one, every hypothesis key, the three directions) and a forecast `forecast.group` line (top `forecasting.TOP_LEVELS` levels, the rest as "Other", `null` for none); `dashboard.py` says Factor(s)/"at random" in the experiment panel and Grouping column/`TOP_LEVELS`/"Other" in the forecast `group` help, `dashboard.html` regenerated; `Study.new_run`'s experiment line defines Factor. Both import `TOP_LEVELS` from `forecasting` (a lower layer) so the number cannot drift.
- Review fixes: no finding held a fix. Declined, Standards' minor smells: the Factor definition (notebook words, Dashboard field help and panel intro, `Study.new_run`) and the Grouping column sentence (Dashboard help, notebook Run file line) are each worded for their own place, and the tests pin each copy, so a shared constant would only add a seam. The dense Factor wording and the long `objective.hypotheses` line are left to the beginner reader, and the long line matches its neighbours. Spec's open items: the three directions match `run_file`'s ("two-sided", "greater", "less"). The beginner-reader report, the `--full` notebook walks and `Status` belong to the finish phase.
- Wording: the [beginner reader's report](../reports/28-beginner-reader.md) (saved verbatim but for its absolute paths, written as `<user folder>`). Fixed: the Factor definition's example (each picker, not each shift) and its claim ("are expected to differ only by chance"); the experiment examples' Factors (`pick_list`, `cart_type`, and a three-way `[["pick_list", "cart_type", "route"]]` in the Dashboard), not blocking columns; the `objective.hypotheses` line says a hypothesis names one Factor, or two or three for their interaction, as its `predictors`, that without one the run stops before it reads any effects, and its example is `"two-sided"`; the `forecast.group` line and Dashboard help say a forecast of each value, and past `TOP_LEVELS + 1` values the `TOP_LEVELS` with the most rows and "Other" named with its count. Left for the user: the experiment never reads `direction` (stop 1, and the Dashboard's Direction help says one-sided tests one way); the Grouping column definition and forecast step 2's title against `forecast.group`'s top levels (stop 5); `workflows.py`'s lower-case "factor" (stop 6, outside Files).
