# 73: The screens' lists in the Report, the Run plan and the Run file

Type: task
Status: open
Blocked by: 52

## What to build

[52](52-screens-as-predictors-stage-options.md) added four Predictor lists to the predictors
stage. Its Files left out where a user meets them. Its builder and
[its reader](../reports/52-beginner-reader.md) found these gaps:

1. **One fit under two names.** Lists are compared before the stand-in's choice on rote features is
   applied, so two options can be the same fit with `same_list_as` empty (52's byte check: `relief`
   and `stability` for both stand-ins). Compare the lists each stand-in would really fit, fit each
   once and give it every name. A **result change**
   ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)) only through the fits this saves.
2. **The Report's predictors table.** Its caption says what each name is and links each screen's
   guide entry. It shows how many Predictors each list holds, its other names, and what the
   options that aren't shown did: kept nothing, or held another option's list. It carries stability
   selection's notes (the sample read, the fits that hadn't settled).
3. **The best of several.** The reason for a choice says how many different lists were tried, and
   that the best of several looks better than it is on the rows that chose it, so Confirmation is
   the check. One sentence, once a table.
4. **The Run plan** counts the new options' stage fits and the screens' own work, in relative cost.
5. **The Run file.** `suite.pin.predictors` accepts a screen's name, with its check, its Dashboard
   entry and the Copilot file that lists the values. A pinned screen's list that is empty or can't
   be made is refused with the reason, as the other lists' are.
6. **The guide.** "Guided search" names every list and points to its entry. The three screen entries
   say which pruning they mean and its cutoff, and link it.

## Files

- `eda_helper/steps_explore_models.py`: the lists' comparison and the record behind the table. Not
  kNN's own comparison (30, 54).
- `eda_helper/report_explore_leaderboards.py`, `run_plan.py`, `rules.json`, `run_file.py` and the
  generated Dashboard, `docs/guide/guided-search.md` and the three screens' entries, the Copilot
  file on the guided search, and their tests.
- `CHANGES.md` (52's lines, softened as its reader asks) and this ticket.

## Done when

- No two rows of a stage's table for one stand-in are the same fit.
- The Run plan's fits match the stages' fits a small search makes.
- A pinned screen's list is fitted, and survives a stopped and resumed run.
- The byte check against this ticket's base lists every difference.
- The beginner reader has read the Report's table and the guide entry, and its report is linked.

## Comments

- 2026-12-23, maintainer. The new stage's fits share the search's budget, so a small budget tries
  fewer settings. That stands: the budget is the user's, and the Run plan now shows the cost.
