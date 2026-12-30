# 34: Effects and experiments get Replay scripts

Type: task
Status: resolved
Blocked by: 25, 32, 44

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
- 2026-12-26. **The maintainer's answers, part 1.** The Status stays `open` for part 2.
  - **Confirmation compared other levels: a fault of 0.4 and 0.5's published numbers, now mended.** Each part picked its own reference level
    (the best, or the one with the most Units) and the level furthest from it, and the two numbers were then subtracted as if they were one. It hit category
    exposures only: a number moves between the earlier two values, a yes/no one from no to yes, and a dependence keeps its two groups.
    `node_effects` now publishes the two levels (`contrast_level`, `contrast_reference`), and `confirmation` compares those two, with Dunnett's two-sided interval
    against the second. Where the part has no Unit at one of them, there is no estimate, and its row says why.
  - How often, on 200 made pairs of parts a row (3,000 Units, then 1,000), at 0.5 and now:

    | Sites and their true differences | Better | Other two levels, 0.5 | Same two, sign turned, 0.5 | "Not consistent", 0.5 | "Not consistent", now |
    |---|---|---|---|---|---|
    | 2 sites, 0.3 sd apart | not given | 0.0% | 50.0% | 51.5% | 5.0% |
    | 2 sites, 0.3 sd apart | lower | 0.0% | 0.0% | 11.5% | 6.5% |
    | 3 sites, no effect | not given | 71.0% | 13.0% | 7.0% | 3.5% |
    | 3 sites, no effect | lower | 63.5% | 17.0% | 2.0% | 5.5% |
    | 3 sites, one clear best, two tied | not given | 51.5% | 18.5% | 46.0% | 3.5% |
    | 3 sites, one clear best, two tied | lower | 49.5% | 0.0% | 3.5% | 3.5% |
    | 3 sites, evenly spread | not given | 48.0% | 23.5% | 66.0% | 3.0% |
    | 3 sites, evenly spread | lower | 0.0% | 0.0% | 5.5% | 4.0% |
    | 5 sites, 0.1 sd steps | not given | 77.0% | 6.0% | 47.5% | 1.0% |
    | 5 sites, 0.1 sd steps | lower | 37.5% | 0.0% | 1.0% | 2.0% |
    | 12 sites, 0.05 sd steps | not given | 97.0% | 1.5% | 46.0% | 1.5% |
    | 12 sites, 0.05 sd steps | lower | 95.5% | 0.0% | 2.5% | 0.5% |

    "sd" is the spread of the Target at one site. Nothing truly changed between the parts, so about 5% should read "not consistent". No re-check compares other levels now. In the tests' own Study with no
    direction given, 2 of its 5 re-checks of `site` compared east with south where north with south was published, and one of the two verdicts changes. In the
    Study with planted shifts and a direction, none of 5 did.
  - Each sentence changed for a reader:

    | Where | Before | After |
    |---|---|---|
    | Report and `confirmation`'s table, a category | "over the same step of site as before" | "comparing the same two levels of site as before" |
    | The same, its claim | "site south, the best site" or "the site with the most rows" | "site south, the site the earlier estimate compared with" |
    | The same, a level missing | an estimate of two other levels | "The earlier estimate compared site north with site south, and no Unit here that the model can use has site south, so the two can't be compared again." |
    | Report, how effects are estimated | nothing on a category's clustering | "They take every Unit as independent and aren't clustered, so where Units share a row they can be too narrow." |
    | Log, a category with no direction | "each of its levels is compared with the best one (MCB)" | "the Run file doesn't say which way is better, so each level is compared with the one with the most Units, site south, and none is called best. The estimate is of site north, the level furthest from it." |
    | Log, a category with a direction | the same | "the Run file says lower is better, so each level is compared with the best one here, site east. Every other level is shown to be worse than east." or "north isn't shown to be worse than east, since the interval of the difference holds 0." |
    | Log, why it isn't clustered | nothing | "The comparison (Dunnett's method) takes every Unit as independent, so its standard errors are classical and not clustered." With shared values: "this comparison can't allow for that, so its interval can be too narrow." |
    | Log, a column held for precision | "Holding it fixed takes out change in the Target that isn't the exposure's." | "It isn't needed to remove bias if the graph is right. It is held since it can make the interval narrower." |
    | Log, an estimate with a smaller set too | nothing | "Its interval is 0.09837 wide. With nothing held fixed, it is 0.1368 wide." (both were measured) |
    | Log, an adjustment set | "the graph leaves no route open" | "If the graph is right, no route [...] is open once these columns are held fixed. Something that moves both and isn't in the graph could still make them look related." |
    | Log, Confirmation | the verdict alone | `change_from_earlier`, `change_low`, `change_high`, and "It is called consistent since the interval of its change from the earlier estimate holds 0. A wide interval holds 0 easily, so that doesn't show that the two are the same." |
    | Dictionary, `graph_read` | "What it draws holds for every estimate under it." | "The graph is assumed, not shown: each estimate under it is the exposure's effect only if the graph is right." |
    | Dictionary, `effect_estimated` | "An exposure's effect was estimated" | the same, and "It is the effect only if the graph is right." |
    | Log, the randomization checks | "should give", "should leave its groups alike" | "But for chance, random assignment gives", "leaves its groups alike on it, but for chance" |
    | Log and README, an experiment's levels | "compared with the best", "to find the best level" | the best one is named with the others not shown to be worse, in the reason and in `tied_for_best` |
    | Dictionary, `link_used`, `warning_given`, `dataset_left_out` | Predictors, a Target's models | what each means for explore and for effects; a warning on "its data or its models" |
    | Report, How this run decided | estimates looked alike | a "details" cell: "site north rather than site south, at the Node orders, for every Unit, under causal-graph-1" |

  - **`copilot/28` against its base, line by line.** Its base was at 9,000 as a Windows editor saves it, so any addition splits it. Every rule and case that the first pass shortened is back in its base wording:

    | Shortened in the first pass | What it lost | Verdict |
    |---|---|---|
    | The Objective | "The rows are in `run-log.csv`"; "a Report's own words" | base wording back |
    | Workflow | the seven kinds, by name | back |
    | The columns: `target` and the rest | "empty where it doesn't apply" | back |
    | R2 | "If there is one"; the row it speaks of | back |
    | R4 | "of its own" | back |
    | R5, `model_refused` | "not the fit's", a fact | back |
    | R6, `prune:` | "a whole group", "and only" | back |
    | R10, prepare | "how many rows were left out" | back, in 29 |
    | R10, effects and experiment | what each log now holds, a new fact | in 29, with a rule for each action |
    | R11, R12, W2, W4, Output, C3 | words only, or "because", a reason | back |
    | Target | base said "a column explore explains", untrue of two Workflows | kept as "a column the run explains" |

    R10's cases moved whole to the new `copilot/29-what-a-log-holds.md`, which is loaded with 28. It teaches effects' and experiment's rows with ten patterns and six worked rows. 28 has room for the edit
    that 25 has waiting on its branch: it changes R1, R2, R4, R11 and `replaces`, which stay in 28, and one line of R10, which is in 29 as R1. 00 sends the log to both, and 24's R26 and R17 say so.
    Tasks: T2901 to T2906 and the routes T0041 and T0042, half of each dev and half held out. 28's tasks now load 29 too.
  - **Growth of the log.** effects: twice the Nodes gives twice the rows of adjustment sets and estimates (20 to 40 to 80 for 4, 8 and 16 Nodes with 3 Segments); their characters grow 2.3 to 2.5 times (21,211 to 49,120 to 124,970), since each row names the columns
    held fixed. Twice the Segments gives 20 to 32 to 56 rows and 21,211 to 34,402 to 60,711 characters (3, 6 and 12 Segments). Writing them took 2.21 times as long for twice the Nodes and 1.49 for twice the Segments
    (`test_effects_run_log.py`, marked `scaling`, run alone). The dependences tried and the pairs a graph is checked on grow with the square of the Nodes, one row for each row of their published tables.
    experiment: 2, 4 and 6 Factors give 9, 18 and 31 rows and 3,926, 9,624 and 21,219 characters: a test for each Factor and each pair, a comparison for each Factor, as published.
  - Checks: `run_tests.py near` against the part's first commit. Its wording and list failures were this change's, are mended, and those files pass. Five timings failed with the machine shared with other
    builds, and all five pass run alone.
  - Done of the code left: `log_link` writes every `link_used` row, and `as_sentence` is in `wording.py`. Left: one `_HELD_BY` mapping in `run_log/actions.py`, which 25 edits.
  - Outside Files: `best_level.py`, `effects_models.py` and `wording.py` (the fault), `report_decided.py`, the Copilot files, their tasks and tests, `docs/copilot-eval.md`, `CONTEXT.md`,
    `docs/guide/total-effect-model.md` with `guide.html` built again.
  - **Found beside this, not changed:**
    - A category's change from the earlier estimate reads each standard error off an interval made for several comparisons as if it were made for one. The table above shows how far off that leaves the verdict now.
    - A category's comparison isn't clustered where its Units share values. The Report and the log now say so; a clustered comparison would change numbers.
    - Each Segment's estimate of a category names its own two levels, so two Segments' figures can be of different pairs. A graph's second estimate can be too, and its sentence says so.
  - **For part 2:** `levels_compared` in `effect_estimated` gives a script the two levels, and on Confirmation the reference to hold.

- 2026-12-26, maintainer. The [byte check](../../byte-check/aa62b4c0-92226417.md) of part 1 finds 46 of 3,445 files different: the logs, their
  dictionary, README and page, words, and two empty columns for the levels compared. The example's exposures are numbers, so no
  estimate or re-check moved. What is left of a category exposure is in 0.7's notes.

- 2026-12-26, maintainer. **Part 2, the scripts, is the build now under way, and the last.** It doesn't wait for 27, which only finishes how explore's
  Report names its scripts. The table "What a script can cover from the log" above is the plan.
  - **One script a Target** for effects, and one for experiment, each two files (D30) in `packet/replay`, built from a recipe that is made from the
    log alone, as 25's are. Read `replay_recipe.py`, `replay_script.py` and 25's Comments first, and use their steps for the data: Raw data,
    Cleaning scripts, prepared columns, linked datasets by the one rule, and the fall back to the Clean dataset.
  - What is new goes in modules of its own (`replay_effects.py`, `replay_experiment.py` or the like), with the Toolbox's fitting code copied by the
    builder and held to the original by a test. 26 is at work in `predict_*.py`: leave those alone, and add to `replay_*.py` without moving.
  - Every "Yes" row of the table is made again and compared. The "Made again, not checked" row is printed beside the published
    figure where the packet holds one. Log what the MCB levels, the spread's interval and the binning lack if that is a few parameters;
    otherwise the script names them as not covered, as it does the "No" rows.
  - Where a script says what is held fixed and why, it says it as the log does: a plain list, "if the graph is right".
  - A category's re-check compares the two published levels, as part 1 mended it.
  - Tests: every number covered matches on the small example, on part 1's Studies and on 20 made Studies for each Workflow that vary what
    25's do (odd names and levels, missing values, few Units, links by two keys, same-day rows, yes/no and number Targets, blocks
    and centre points for experiment). Put a kept set of them in the nightly, under 10 minutes. An estimate added later with no part of the
    script fails a test.
  - A script that can't be made costs its own Target its script and never stops the Report: the Report says why.
  - The log's page and each Target's section name its script, with how to run it, and never say that it matched.
  - Finish with the Status `resolved`.
- 2026-12-26. **Tests phase, part 2.** `test_replay_effects.py`, `test_replay_experiment.py`, `test_replay_small_example_estimates.py` and `test_replay_made_estimates.py` (new) test
  what a run leaves in `packet/replay`, run without the Toolbox and held to the run log and the packet's tables; `replayed_estimates.py` says what a script's result holds, and `made_estimates.py` makes the 40 Studies.
  - Shapes the tests set: scripts named `effects-<Target>` and `experiment`; each score's `measure` is the log's parameter; a run with no Raw data `sources` still gets a script, which starts from the Clean dataset;
    `write_replay_scripts` gives a Target whose rows lack a value no script, and names the value.
  - An estimate the log or a table gains fails until a list in `replayed_estimates.py` names it and a script makes it. The pairs a graph leaves unjoined and a spread's interval may be compared or named as not covered.
  - **Part 1's log is wrong for a Factor of three levels or more:** its interactions are fitted, but `design_fitted` leaves them out of `terms` and says in `terms_left_out` that the rows can't tell them apart. A test holds it.
  - **Not reachable, so not tested:** a block, which the Run file has no key for (the Studies assign batches together instead), and runs midway on every Factor at once, a response surface's.
    Such a design stops with "A p-value must be between 0 and 1, and no value isn't", which doesn't say why. The Studies have centre points on one Factor.
  - **Found beside this, not changed:** with a category exposure, a number Target and a yes/no one, `report_effects_read._tables_of` makes pandas give a FutureWarning on joining the Targets' tables. So the run of `deliveries` has a stub Report.
  - Outside Files: `tools/test_registry.py` leaves the made Studies' file to the nightly; `made_studies.py`'s `_prepare` is now `prepare_table`, which both sets of Studies call.
  - The four new test files need their time measured for CI's shards once they pass. All 40 Studies were run to their end here, with no script yet. A kept one took 6 to 27 seconds before its scripts.
- 2026-12-27. **Implement phase, part 2.** The recipes come from `replay_estimates.py`, by the effects step's own rules for how a Node is read, and the steps are in `replay_effects.py` and
  `replay_experiment.py`. They call the Toolbox's own functions, which the functions file copies letter for letter (`unit_table_of`, `_node_effect_of`, `effects_of`), so effects' file is about 6,700 lines. Every script of the 40 made Studies matches, run outside pytest.
  - The log gains what a script reads: `column_read` and `constants_used` for each Target, `is_known_at_named`, `randomized_by`, and each spread's interval, which the script compares. `design_fitted` now names every term fitted.
  - `steps_effects.py` gives the script `events_of_columns` and `node_events_from`, split out of the functions that read the datasets. No number changes.
  - Named as not covered: the pairs a graph leaves unjoined, and a category's levels other than the two an estimate names. A run with no Raw data `sources` starts from the Clean dataset.
  - **Four tests fail on `deliveries`, and seeds 3 (a kept one), 8 and 13 of the made effects Studies: the tests contradict each other.** These runs publish estimates of "reached the end", which `table_problems` wants a script to make, and the
    small example's test takes its Targets from the log. The others take them from the Run file, so they call `effects-reached-the-end` one too many. The script is kept, since the numbers are published, and it matches. The mend is
    in `went_to_its_end` and `estimated_study`: Targets from the log's `effect_estimated` rows. `test_a_script_lists_...` then reads only the exposures estimated, and `test_a_script_that_can_t_be_made_...` expects that script too.
  - Of the tests phase's own files, only how `test_replay_experiment.py` reads a CSV file changed: the offline policy refuses `pd.read_csv` there.
  - Outside Files: `tools/toolbox_registry.py` (three new files; `replay_script` is now in L5, since it copies from steps), `steps_effects_run_log.py`, `steps_explore_run_log.py` and `run_log/actions.py` (the new rows),
    `report_effects_targets.py` and `report_decided.py` (each names the script), `CONTEXT.md`, `guide.html`, and `test_replay_functions.py` (effects' steps and experiment's are never in one script, so never in one file).
  - Left for the finish phase: the four new test files' times for CI's shards.
- 2026-12-27. **Fix phase, part 2.** The tests that contradicted each other are mended as the implement phase proposed: their Targets are the Run file's and any other the log holds an
  estimate of (`targets_estimated_in` in `replayed_estimates.py`, used by `went_to_its_end` and `estimated_study`), since a run publishes estimates of "reached the end" too. Each Target the Run file names is held to all it was.
  - `test_a_script_lists_what_is_held_fixed_...` reads, for "reached the end" alone, the exposures and graphs the log has an estimate for: a model with `staff`, which has a value only for Units that reached the end, gives none. `test_a_script_that_can_t_be_made_...` expects that Target's script too.
  - `steps_effects.py`'s two functions split out for the scripts are now `_events_of_columns` and `_node_events_from`: a public function in a steps file is a Workflow step.
- 2026-12-27. **Review fixes, part 2.** Every Standards finding is fixed but one, and so is the Spec's (c).
  - **A gap in the log never stops the Report.** Each value a script's recipe reads of a Clean dataset, a column, an estimate or a question is refused by name where the log lacks it, and `estimates_recipes_in` turns a refusal
    made while the recipe is put together into that script's reason too. The new tests found that a log with no `column_read` rows gave a script that read no columns; that is refused now.
  - The nodes, Units and estimates the effects steps hand on are records (`NodesRead`, `UnitTables`, `EstimatesMade`). An experiment's `fits` and `numbers` stay dicts, since they are keyed by Target and by name.
  - The families of an experiment's tests are adjusted by one function, `steps_experiment._adjusted_by_family`, for the run and the script. `replay_recipe` uses `replay_estimates._step`.
  - Declined, the parameters `effect_of`, `estimate_effects` and `estimate_with_columns` share: each is a value the script states by name in its step, for its reader and from its JSON recipe, and a record would hide them.
  - Answered, Spec (b)4: no blocks, and centre points on one Factor, for the reasons the tests phase gives above: the Run file has no key for a block, and such a design stops before it has an estimate.
  - Answered, Spec (d): the loosened test reads fewer rows for "reached the end" alone, since a model with no estimate has no step to say what it holds fixed.
  - The kept set takes about 3.5 minutes here, one Study after another (7 of effects, 16 to 21 seconds each; 8 of experiment, 9 to 10), and every script matches. Run outside pytest.
  - Left for the finish phase: the four new test files' times for CI's shards, the beginner reader on one script, and the Status.
- 2026-12-27. **Wording phase, part 2.** The beginner reader's report on the scripts is the second half of
  [reports/34-beginner-reader.md](../reports/34-beginner-reader.md), after part 1's, verbatim but for its absolute path, written as `<user folder>`.
  - Fixed in the scripts' text: stops 1 to 3 (which levels a Factor's effect is read at, the level compared with, the units of a yes/no Target), 6 to 13, 16 and 18, and "Check that" is "Check whether".
    Fixed elsewhere: 14 (`run_log/actions.py`), 17 (the Report's paragraph on one script), 19 (the guide entry, and `guide.html` again) and 20 (`CONTEXT.md`).
  - Stop 4, in part: the step says what a test's `held_fixed` is and that the run log gives no reason for each. Stop 15: the step says what a p-value of 0 is, since the table shows the number itself.
  - `read_columns` and `read_linked_rows` say "this script needs" in a model's script too.
  - Left for the user, since each changes what a sentence claims: "with the reason for each column" (4), "from the Raw data" where the script can't start there (5), "The Factors were assigned at random",
    "every published estimate", and the Report's "Since channel was assigned at random" where the group sizes look wrong.
- 2026-12-27. **Finish phase, part 2.** The suite passed, and every review finding is answered above. The Status is `resolved`.
  - Outside Files: `tests/file_seconds.json`, the times of three of the four new test files for CI's shards.
  - **Left undone, for the maintainer: the nightly needs a ninth shard.** `test_replay_made_estimates.py` took 232 seconds here, under its 10 minutes. With that time recorded, the plan for 8 shards puts two
    Workflows' full walks on one, and `test_the_nightly_puts_each_full_walk_s_group_on_a_shard_of_its_own` fails. At 9 the plan keeps them apart. `.github/workflows/nightly.yml` is outside Files, so
    its count is unchanged and the time isn't recorded: the plan takes the file as 29 seconds until then. Raise the count (the matrix, `--shard I/9` and the comment) and record the time together.
- 2026-12-27. **The maintainer's answers, part 2.** The Status stays `resolved`.
  - **Centre points: refused before any fit, not fitted.** The cause: a run midway on every Factor puts each Factor's middle level in one combination alone, so "temperature is at its middle" and
    "pressure is at its middle" are the same column. The model takes each middle level as a level of its own, so it can't settle either one. statsmodels then gives the Factors' tests no p-value (their rank is 0), and the
    adjustment stopped on it. A yes/no Target stopped on a singular matrix. A central composite design has the same fault, and with a number Target some went on and published effects its rows can't settle.
    - An experiment has no Run plan, so its first step (`experiment_design`) refuses: it names the dataset, how many runs, the settings, why, and to leave those runs out with a Cleaning script. A central composite design,
      or another whose Factors' levels can't be told apart, is refused there too, in other words. A term with no p-value for any other reason is named after the fit.
    - Fitting them would take more than a small change: a design that holds two levels and a centre; a curvature term in the model, the effects, the tests, the ANOVA, the log and the script; a test of it that is no Factor's own
      (each term of one name is claimed as a Factor today); the centre left out of the group sizes, the levels compared and the main effects graph; a sentence in the Report and a guide entry. About 20 places in 6 files.
      The way to do it is the usual one: Factors coded -1, 0 and 1, one 0/1 column for the centre whose coefficient is the check for a curve, and the centre's repeats in the pure error.
  - **For 0.7:** the Run file has no key for a block, though `designs.design_of` fits one. Centre points, as above. A design with several levels and combinations not run: a yes/no Target stops on "Singular matrix", and a number
    Target's effect that needs a missing combination is still given, with only the warning that the cell is empty.
  - **Each sentence changed for a reader:**

    | Where | Before | After |
    |---|---|---|
    | Run stopped, centre points | "A p-value must be between 0 and 1, and no value isn't" | "clean-runs-1 has 10 runs with every Factor at a third level at once (temperature 165.0, pressure 3.0), as centre points are. This version of EDA Helper can't fit them: no run has one Factor alone at that level, so the rows can't say which Factor made a difference there. To go on, leave those runs out with a Cleaning script, run prepare again, [...]" |
    | Report, an effect where the group sizes warn | "Since channel was assigned at random, moving channel from phone to store, with priority at Low, changed order_value by 31.29" | "The groups' sizes don't look like the planned assignment, so this may not be channel's doing: from channel phone to store, with priority at Low, order_value differs by 31.29" |
    | Report, a best level where they warn | "Since channel was assigned at random, store is the best level" | "The groups' sizes don't look like the planned assignment, so this may not be channel's doing: store is the best level" |
    | Script, the design | "The Factors were assigned at random, so every row is read" | "The Run file says that the Factors were assigned at random, so every row is read" |
    | Script, the group sizes, where they warn | nothing | "In the run, the groups' sizes didn't look like the planned assignment. So a difference between the groups below may not be a Factor's doing." |
    | Script and log, clustering | "What was assigned at random is `randomized_by`"; "batch was assigned at random, not each row" | "The Run file says that `randomized_by` is what was assigned at random"; "The Run file says that batch was assigned at random, not each row" |
    | Script, a dependence test | "`held_fixed` is what the graph says to hold fixed for this test: most often what an estimate of `exposure` holds, and `modifier` too. The run log gives no reason for each." | "This test's estimate holds grade and moisture fixed. That list is its own, from the graph, and can differ from what the exposure's other estimates hold. [...] The run log gives no reason for each column in `held_fixed`." |
    | Guide, README, `CHANGES.md` | "with the reason for each column" | the reason for each exposure's columns; for a dependence test, its own columns, with no reasons (guide and README) |
    | Report, script, README | "from the Raw data" | "It starts from the Raw data, and cleans it again." or "It starts from the Clean dataset clean-orders-1, since the run doesn't say which Raw data rows it came from. So it doesn't check how prepare cleaned the data." With both kinds, it names those it doesn't clean. |
    | Script's opening | "Make each estimate of an effect on weight again"; "Make each number an experiment published again" | "[...] listed below again", then "It makes these again:" and "It doesn't make these again:", read from the run's own rows |
    | README | "makes each published estimate again" | "makes each estimate listed below again", with both lists |
    | Report, How this run decided | "A Replay script makes the published estimates again" | "A Replay script makes estimates again [...]. It opens by listing which it makes again, and what it doesn't." |
    | `CHANGES.md` | "makes every published estimate again" | "makes each estimate it lists where it opens again" |

  - **Fixed beside them:** `_tables_of` leaves a table's empty columns out before joining, so pandas gives no FutureWarning. `steps_experiment.py` counts columns by `clean_dataset.data_columns_of`, copied from dev, in its four places, so the
    Run summary's count for an experiment drops by the Split's columns (in `CHANGES.md`). The nightly has 9 shards, and `test_replay_made_estimates.py`'s 232 seconds are recorded.
  - **Growth.** Measured in process, so with no start-up, on a made Study with two graphs, each time the least of 4 or 5 runs, with the machine shared:

    | Doubled | Log rows | Script's characters | Writing the scripts | The script's own run |
    |---|---|---|---|---|
    | Exposures, 2 to 4 to 8 to 16 (1,500 Units) | 82, 138, 298, 794 | 1.5, 1.7, 1.8 times | 1.4, 1.5, 1.7 times | 1.5, 1.6, 2.0 times |
    | Units, 8,000 to 16,000 to 32,000 | 82, 82, 87 | 1.0, 1.1 times | 1.0, 0.9 times | 1.5, 2.1 times |
    | An experiment's rows, 10,000 to 20,000 to 40,000 | 16 each | the same | the same | about the same, then 1.5 times |

    So writing depends on the exposures and not on the Units. A script's run is linear in both at worst, within the range measured. The dependence tests grow faster than the exposures, as their published table does.
  - **For ticket 30, what the Copilot files should say.** `copilot/12`, R17: a sentence on a Factor opens "Since <factor> was assigned at random" only where the group sizes fit the plan. Where they don't, it opens "The groups' sizes don't look like
    the planned assignment, so this may not be <factor>'s doing", and says "differs by", never "changed". R17 now says the opposite ("even one a check holds back"). Its refusals (R12 to R14) should gain
    "every Factor at a third level at once" and "can't tell ... apart": leave those runs out with a Cleaning script, prepare again, and name the new Clean dataset. On Replay scripts: a script lists what it makes again and what it doesn't, and may start from
    the Clean dataset, so never say that one checks the cleaning unless it says it starts from the Raw data.
  - **For 35's part 2, what its scripts can reuse:**

    | Function | What for |
    |---|---|
    | `replay_estimates.Estimates`, `DatasetNeeded`, `estimates_in` | what a script is made from. Add a branch for each Workflow in `estimates_in`, and its name to `WORKFLOWS_ESTIMATING` |
    | `replay_estimates._required_of`, `_rows_of`, `_first_row`, `_published`, `_step`, `_only_given`, `_with_list` | reading the log, where a value it lacks costs that script alone, and writing steps |
    | `replay_estimates._columns_in`, `_datasets_used_in`, `_versions_in` | the columns, datasets and versions, as they are |
    | `replay_recipe.estimates_recipes_in`, `_estimates_recipe_of`, `_where_it_starts` | the steps that read and clean, from the Raw data or the Clean dataset, and the sentence that says which |
    | `replay_recipe._what_each_makes`, `script_text_of`, `scripts_text_of`, `write_replay_scripts` | the README, the Report's sentences and the files. Add an entry to `_WHAT_EACH_MAKES` |
    | `replay_script.STEPS`, `_Step`, `listed` | each step's words, and the lists of what is made again and what isn't |
    | `replay_experiment.numbers_by_part`, `EVERY_ROW` | the numbers of a Workflow that reads every row |
    | `steps_explore_run_log.log_columns_read`, `log_versions` | the rows a script can't do without |
    | tests: all of `replayed_estimates.py`; `made_estimates.py` as the pattern for made Studies | every number compared, the shape of the two files, a number added with no part of a script |

    What they have to add: a `column_read` row for each column with `sources`, `read_as`, `type`, `changes` and `is_in_dataset`, and `constants_used`, since forecast, periods and describe log neither (`steps_describe_run_log` has a function also named `log_columns_read`, which writes another row);
    a step module for each Workflow that calls the Toolbox's own functions, listed in `replay_script._STEP_MODULES`; what each script makes again and leaves out (`covered`, `not_covered`), from its own rows; the lists of numbers in `replayed_estimates.COMPARED`; a forecast on from newer data,
    which nothing here does; and the seeds, resamples and block lengths as numbers where the log gives them in words (`interval_method`).
  - Outside Files: `designs.py`, `wording.py`, `clean_dataset.py`, `report_effects_read.py`, `docs/guide/factorial-designs.md`, `guide.html`, `dashboard.html`, `CONTEXT.md`, `nightly.yml` and `tests/file_seconds.json`, for the answers above.
    `test_report_experiment.py`: three expectations on the run whose group sizes warn, which held the clause it no longer opens with.
  - Checks: `run_tests.py near` against part 2's first commit passes, and so do the four Replay test files with `--full`, 104 tests, the made Studies among them.

### Rows for the one-function table

| Task | The one function |
|---|---|
| The name of the Replay script of effects' estimates on a Target | `replay_estimates.script_name_of` (0.6's 34) |
| The Report's sentence on one script of a run's estimates | `replay_recipe.script_text_of` (0.6's 34) |
| The Report's paragraphs on every script of a run's estimates | `replay_recipe.scripts_text_of` (0.6's 34) |
| A dataset's events from its columns, with when each row was known | `steps_effects._events_of_columns` (0.6's 34) |
| A Node's events from their table | `steps_effects._node_events_from` (0.6's 34) |
| An experiment's p-values adjusted by family, declared or not | `steps_experiment._adjusted_by_family` (0.6's 34) |
| A list of items ending in a full stop, for a script or a README | `replay_script.listed` (0.6's 34) |
| Where a script starts, the Raw data or the Clean dataset, in words | `replay_recipe._where_it_starts` (0.6's 34) |
| Whether an experiment's runs tell its Factors apart | `designs.tells_factors_apart` (0.6's 34) |

- 2026-12-27, maintainer. The [byte check](../../byte-check/0ff01697-017227e4.md) of part 2 finds 286 of 3,463 files different: the new scripts,
  explore's Replay README and functions, the logs and their pages, a count of columns, and words. No estimate, test or table of
  either Workflow moved. Centre points, axial settings and blocks are in 0.7's notes. **The ticket is done.**
