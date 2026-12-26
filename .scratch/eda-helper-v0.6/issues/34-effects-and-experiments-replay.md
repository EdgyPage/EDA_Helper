# 34: Effects and experiments get Replay scripts

Type: task
Status: open
Blocked by: 27, 32, 44

## What to build

Added 2026-12-24 by [D23](../decisions.md#d23---the-topics-left-open-join-06).

Explore's models can be made again without the Toolbox. The numbers of effects and experiment can't.

- One self-contained script a Target, on 24's parts: from the Raw data it cleans, builds the Unit table or the
  experiment's rows, fits each published estimate, and gives its interval beside the published one. 28's tests of whether
  an effect depends on another Node are among them.
- What the graph says to hold is written in the script as a plain list with its reason. The script doesn't choose it.
- Each Target gets a recipe, and the builder makes its script ([D26](../decisions.md#d26---a-script-is-built-from-a-recipe-and-checked-here)). D19, D21 and
  D22 hold: it reports and never refuses, and starts from the Clean dataset where the Raw data is lost.
- Say first, in this ticket, which published numbers it covers and which it can't, and name those in the script.

## Files

24's modules and functions, `steps_effects.py`, `steps_experiment.py`, `report_effects.py`, `report_experiment.py`,
tests, a guide entry, `CHANGES.md`.

## Done when

- Tests run each script without `eda_helper`, on the example Study and a planted experiment: every number covered
  matches.
- An estimate added later with no part of the script fails a test.
- The same on synthetic Studies that vary what 25's do. The beginner reader has read one script.

## Comments

- 2026-12-25, maintainer. A script is two files, a short one to read and its functions beside it:
  [D30](../decisions.md#d30---a-replay-script-is-two-files).
- 2026-12-26, from 44, by the maintainer's answer. **The run log waits for this ticket's choices.** Today the logs of effects and experiment hold
  Proposals, answers, changed columns, Cleaning scripts and the opening of Confirmation, and not the choices
  inside their steps, such as an effect's adjustment set or how each Factor's effects were fitted.
  Record each with `run_log.record_action(result.log_rows, "<action>", ...)` in the step that makes it, with a new action in
  `run_log/actions.py` where none fits. A script's recipe is then made from those rows. Take what is logged out of `_NOT_LOGGED`
  there, which the packet's README prints, and out of **Run log** in `CONTEXT.md` and "A log of decisions" in `CHANGES.md`.

- 2026-12-26, maintainer. **Built in two parts, each through every phase.**
  - **Part 1, the log, is the build now under way.** It needs nothing of 25's last part, 26 or 27, which are being built beside it.
    - Every choice inside effects' and experiment's steps gets a row, by the entry above from 44: for effects, the graph read, the Nodes
      used and left out, each link and same-day warning, each Node's adjustment set with the reason for each column, the model
      and its standard errors, the contrast compared, 28's and 29's tests, the graph search's Proposal, Confirmation's re-check and
      every "no estimate" with its reason; for experiment, the design read, each Factor's model, the terms kept, the randomization
      checks and what was refused.
    - A row holds what a script needs to do the same again. `by` is the person where the Run file or their answer settled it, as the
      docstring of `run_log/actions.py` says.
    - 45's page, the packet's `README.md`, the glossary and `copilot/28` say what those logs now hold. You may edit `copilot/28`;
      teaching is never cut to fit its 9,000 characters.
    - **Then say in the Comments, as a table, which published numbers of effects and experiment a script can cover from the log,** which
      it can't and why. That table is part 2's plan.
    - No number, Report sentence or Artifact of either Workflow changes but for the page of the log.
  - **Part 1 finishes with the Status still `open`.** Part 2, the scripts, waits for 27.
- Keep out of `replay_recipe.py`, `replay_script.py` and `replay_functions.py`, and make edits to `run_log/actions.py` additions only: 25 and 26 are at work
  there.
- 2026-12-26. **Tests phase, part 1.** `test_effects_run_log.py` and `test_experiment_run_log.py` (new) test the seam `packet/run-log.csv` and
  `StepResult.log_rows`, held to the tables the same steps publish; each docstring names the actions and parameters it sets. `test_run_log.py` (the
  README's words) and `test_copilot_run_log_file.py` (`copilot/28`, `CONTEXT.md`, `CHANGES.md`) no longer count effects and experiment among those that don't log their steps.
  - For the builder: `log._choice_of` can't tell one exposure's rows under two graphs apart, so a changed row would replace the wrong one; a test holds it.
  - The ticket's list doesn't name the Bayesian network, the what-ifs or the Markov blankets. No test asks for their rows, only that the README names the network.
  - Both new files need their time measured for CI's shards once they pass.
- 2026-12-26. **Implement phase, part 1.** effects' rows are written by `steps_effects_run_log.py` (new, as explore's are) and experiment's by
  `steps_experiment.py`; both use `log_clean_datasets`, taken out of `log_datasets`. Each action and parameter is in `run_log/actions.py`. Choices the ticket left open:
  - `effect_estimated` and `dependence_tested` hold every number their tables publish (the second, minimal estimate, the ratios, the p-values and the sensitivity), so a script can be checked on each.
  - `graph_read`, `units_built` and `design_read` are the person's: the Run file and the drawn graph settle them. An adjustment set is the Toolbox's, which reads it from the graph.
  - A warning about the Units is logged once for each Target, since the action needs one and every Target reads the same Units.
  - The Bayesian network, its what-ifs and the Markov blankets get no row, and the README says so.
  - Outside Files: `tools/toolbox_registry.py` (the new file's row and layer), `run_log/log.py` (`_WHICH_CHOICE` names the graph, Node, Segment, modifier, Factor and term, or a changed row would replace another's),
    `steps_explore_run_log.py` (`log_clean_datasets`), `CONTEXT.md` and `copilot/28`, as the entries above ask.
  - `tests/file_seconds.json`, outside Files too: the two new test files' times for CI's shards.
  - `copilot/28` was already 4 characters over 9,000 as a Windows editor saves it, and the new lines added about 400. Its wording is tighter, with every rule, term and example kept. It is at exactly 9,000 now, so the next addition splits it.
- **What a script can cover from the log, part 2's plan.** "Yes" means the log holds the choices and the published value to check against.

  | Published | From the log | Why |
  |---|---|---|
  | effects: each estimate with its interval, every Unit and each Segment, OLS and Logit | Yes | `units_built`, `graph_read`, `link_used` and `effect_estimated` |
  | effects: its minimal-set estimate, ratio of shares, p-values, E-value or robustness value | Yes | in the same row; an adjusted p-value is worked out over the Target's rows |
  | effects: a category exposure's estimate (MCB) | Yes, for the two levels in `contrast_text` | the other levels are only in the Report's sentences, so they have no value to check against |
  | effects: whether an effect depends on another column | Yes | `dependence_tested`; `detectable` too |
  | effects: Confirmation's estimates and dependences | Yes | the same rows, with `parts`; the change from the earlier estimate is worked out from the two rows, and only its verdict is logged |
  | effects: the second estimate of a graph's question | Yes | `graph_question_asked` |
  | effects: the pairs a graph leaves unjoined | Partly | the strength, interval and threshold are logged; the binning and the noise floor aren't |
  | effects: the graph search's links | No | the search's own steps would have to be copied, and a time limit can stop it; only the links found are logged |
  | effects: the Bayesian network, what-ifs and Markov blankets | No | no row |
  | experiment: each effect with its interval, OLS or Logit, clustered or not | Yes | `design_read` and `design_fitted` |
  | experiment: each term's p-values, Lenth's PSE and margin | Yes | `term_tested` and `design_fitted` |
  | experiment: the ANOVA table's sums of squares and F | Made again, not checked | only the p-value is logged |
  | experiment: the sample ratio and the balance | Yes | `randomization_checked` |
  | experiment: each level against the best, with its spreads | Yes, but the spread's interval | `levels_compared` holds no interval of the spread |
  | any run whose `dataset_used` has empty `sources` | From the Clean dataset | D22: prepare saved too little to start from the Raw data |
- 2026-12-26. **Review fixes, part 1.**
  - Fixed: a pair of Nodes the data can't test has its own row with why (`graph_not_checked`); `levels_compared` holds the comparison's warnings and the
    levels read together as Other; `_how_fitted` is `_fit_parameters_of`; experiment's reason for its model comes from effects' `WHY_MODEL`. Each new row or parameter has a test.
  - "What was refused" for experiment is the terms the design can't tell apart (`terms_left_out`). A step that calls `refuse()` stops with no result, so it has no
    rows to log: the run prints the refusal.
  - Declined: one `_HELD_BY` mapping in `run_log/actions.py`. The branches for explore and prepare would change too, and edits there are additions only while 25 and 26 are at work.
  - Left for the maintainer, since each edits a file outside Files that this ticket works without: one function for a `link_used` row
    (`_log_links` in `steps_explore_run_log.py` and `log_links` in `steps_effects_run_log.py`), and `as_sentence` moved from `steps_explore_run_log_search.py` to `wording.py`.
- 2026-12-26. **Wording phase, part 1.** The beginner reader's report is
  [reports/34-beginner-reader.md](../reports/34-beginner-reader.md), verbatim but for its absolute path, written as `<user folder>`.
  - Fixed in the dictionary: stops 2, 3, 5 to 7, 9 to 12 and 17, and what `better` and `contrast_text` mean for a category (part of 1), what an empty
    `minimal_held_fixed` says (part of 8). Fixed elsewhere: 19 (`design_read`'s reason for one Factor), 20 (the README), and 15, 16, 14's Target and
    the two actions of 13 that answer its two questions (`graph_checked`, `levels_compared`) in `copilot/28`, whose other lines are tighter to make room.
  - Left, `copilot/28`: patterns and worked rows for effects and experiment (14), and the other actions of 13. They need a second file, with its routing and tasks.
  - Left, the page (4): `report_decided.py` shows no parameters, so estimate rows look alike there.
  - Left, explore's own entries (18): `link_used` and `warning_given` say Predictors and models, and edits there are additions only for now.
  - Left for the user, since each changes what a sentence claims: the MCB reason's "the best one" where no direction is given (1), why a category's
    estimate isn't clustered (5), "not needed, but makes the interval narrower" (8), and the report's list of sentences that claim too much.
- 2026-12-26. **Finish phase, part 1.** The suite passed and every review finding is answered above. The Status stays `open`, as the maintainer's entry on
  the two parts says: part 2, the scripts, waits for 27.
