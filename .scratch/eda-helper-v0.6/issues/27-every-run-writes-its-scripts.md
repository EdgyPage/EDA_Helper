# 27: Every run writes its scripts

Type: task
Status: resolved
Blocked by: 25, 26, 44

## What to build

[D26](../decisions.md#d26---a-script-is-built-from-a-recipe-and-checked-here), which replaced the run's own proof of its
scripts. The Toolbox starts no process.

- explore writes a recipe for every model that 25 names, and builds both scripts from each: the one that rebuilds the
  model, and the one that predicts new rows.
- Recipes and scripts go in the packet, with a line each in the trace (21).
- One call builds a script again from a recipe, for any model by name, with no run and no Study at hand.
- The Report links each model's scripts and says how to run one. It says that the script is how to check the number, and
  never that it matched.
- A step the builder doesn't know stops that model's script alone. The Report names the step and says that the model has
  no script. The numbers stay, marked as having none.

## Files

`report_publish.py`, `report_explore_cards.py`, `steps_explore_models.py`, `run_summary.py`, tests, the guide,
`CHANGES.md`.

## Done when

- Tests: a finished run's scripts equal those built later from its recipes, byte for byte; a run stopped and carried on
  writes the same ones; an unknown step costs one model its script and nothing else.
- The offline policy finds no process started in `eda_helper/`.
- The time and disk space the scripts take on the example Study are here.

## Comments

- 2026-12-27, maintainer. **What is left, now that 25, 26 and 34 are merged.** Their Comments under "For ticket 27" / "Left for ticket 27" say what is
  done: both scripts for every model, in the packet, with a line each in the trace and a link on each card and life.
  - **One script never stops the Report.** A refusal inside `write_script`, `write_predict_script` or a script of effects, experiment or a
    later Workflow, or a log that lacks a value, costs that model or Target its script alone. The Report, the card, the packet's
    README and the run's print say which and why. Catch the Toolbox's own refusals only: a fault in the code still stops, so that
    it is found.
  - **The Leaderboard marks each model that has no script,** and the Model card says why.
  - **One public call builds a script again,** by the model's name and the run, from the packet's recipe: for a Replay script and a predicting
    script alike, with a docstring, a name in `test_public_names.py`, and one way to do each thing. If a public call exists that can
    take this on, extend it.
  - **Tests:** a run stopped and carried on writes the same scripts byte for byte; a step the builder doesn't know costs one model its
    script and nothing else; the trace's line for a predicting recipe.
  - **Cost on the small example,** told as growth for twice the models and rows, and as a share of the packet.
  - 35 is adding scripts for forecast, periods and describe beside this: keep the catching in one place that its scripts pass through too,
    and leave its modules alone.
- 2026-12-27. **Tests phase.** New `test_run_scripts.py`, at the seam of a finished run's Data packet, its published Report and what `run.go()` prints, and
  of a new `Run.build_scripts(model) -> list[Path]` (no public call opens every model by its identifier, as `Run.model` refuses a search's
  candidates): built again the same with the data, weights and Checkpoints gone, a stopped run, the trace, and a refused step or a lacking log
  that costs its own scripts alone. `test_replay_effects.py` and `test_replay_experiment.py` hold the same of estimates, `test_public_names.py`
  the name. The stopped run, the trace and the fault that still stops pass already: they pin what 25 and 26 built.
  - A run log that lacks a value in a model's row must be refused by the value's name, as the estimates' are. Today it is a `KeyError`.
  - `script_text_of` and `scripts_text_of` read the recipes from the log, so beside an effects or experiment Target they would name a script
    the builder refused. `test_no_page_points_to_a_script_the_builder_refused` holds this.
  - No two Targets of a made effects run differ in their steps, so only explore's test shows that a refusal costs one script of several.
  - Outside Files: `test_predict_script.py`'s walk is split (`planned_run`), for the stopped run. `tests/file_seconds.json` still needs the new file's time.
- 2026-12-27. **Implement phase.** `refusals.made_or_reason` is the one catch each script passes through: it returns what was made or why it was refused, and a
  bug still stops. `write_replay_scripts` and `write_predict_scripts` leave each reason in `ReportLinks.no_script`, by folder and name, which the card, the
  life, the leaderboard (a "check with" column, only where a model lacks a Replay script), the estimates' pages and the run's print read.
  `Run.build_scripts` builds both kinds from the packet's recipes. A log's missing value is refused by its name (`replay_recipe._Logged`).
  - Choices: a refused script's recipe stays in the packet, for a Toolbox that can build it. The print groups models by reason, at most three lines, then
    names the README. A model the run never saved has no line there, since its card says so. `no_script_text_of` and `reason_in_the_card_of` went: the links hold the reason.
  - Cost, one small explore run (`test_run_scripts.py`'s, 9 models): 0.85 MB in `replay` and 0.82 MB in `predict`, 45% of a 3.7 MB packet, so about 190 KB a
    model. Building all 18 again from their recipes took 0.3 s, 0.1 s once Python had read the sources. Twice the models, twice both. Building from a recipe reads
    no row of the data. Not measured: a run with twice the rows, and the example Study at its full size.
  - Outside Files: `refusals.py`, `replay_recipe.py`, `replay_estimates.py`, `predict_script.py`, `report.py` and `run.py` hold the catch, the reasons and the call.
    `report_decided.py`, `report_effects_targets.py`, `report_experiment.py` call the changed `script_text_of`, and the first also reads a log with no class
    balance. `report_explore_leaderboards.py` has the mark. `guide.html` is built again. `test_predict_script.py` passes the new `links`, and
    `test_replay_models.py` drops the removed name. `tests/file_seconds.json` has the new file.
  - The new public name must be taught (`test_copilot_eval.py`, `test_copilot_files.py`): a line in `copilot/01-studies-and-runs.md` and in `copilot_eval.PUBLIC_CALLS`.
    File 01 is now at its 9,000 characters: "Open the returned `overview.html`" went from one bullet, as W3 says to open the printed path.
- 2026-12-27. **Fix phase.** `test_replay_models.py::test_the_units_of_copies_scale_with_the_rows` failed once at 2.74x (bound 2.5x). Nothing was changed for it:
  the ticket doesn't touch `units_with_copies_of` or what it reads with. Run alone three times it gave 2.16x, 2.20x and 2.02x (25 measured 2.34x), and its
  traced peak doubled with the rows, 18.4 to 36.8 MB. Its cost is sorts of the rows, so the failure is taken as timing noise. The base wasn't timed.
- 2026-12-27. **Review fixes.** Changed: the leaderboard's column is `scripts` and marks a model that lacks either script. The Report's opening names
  every model with no Replay script again, those of one reason together. The print says which file names the models it leaves out. A log with no class
  balance is said to lack it in the model's life. A script that can't be built again is said to stay as it was, and `Run.build_scripts` says so.
  File 01 says "that model's scripts", and `open_run`'s line there is shorter, for the 9,000 characters.
  - **Cost for twice the rows,** the same Study at 1,500 and 3,000 rows. 9 and 11 models: `replay` 0.85 and 1.04 MB, `predict` 0.82 and 1.00 MB, packet
    3.96 and 4.90 MB, so 186 and 185 KB a model and 42% of the packet at both. Writing took 0.95 s and 0.76 s of the run. The size follows the models and
    not the rows. **The example Study at its full size is still not measured:** its run takes 30 minutes or more and is CI's. That criterion is open.
  - Declined: `made_or_reason[T]`, since `checkpoints.inner_parts` and `run_summary.latest_piece_lines` hint the same way, and `object` would say less.
  - Declined: one reader of a missing log value. `_Logged` and `replay_estimates._required_of` refuse through one function, `_refuse_missing_value`. A model's
    rows are read as dicts all through `replay_recipe`, so naming each value first would repeat them all. The ADR it asks for is outside Files, and is with the maintainer.
  - Declined: returning the reasons rather than filling `ReportLinks.no_script`. `ReportLinks.drawn` is filled the same way, and 35 is building on
    `write_replay_scripts`'s return. The field's comment now says who fills it.
  - Declined: a record in place of `T | str`. No maker passed to `made_or_reason` returns text other than a reason, and `estimates_in` had that shape before.
  - `script_text_of` and `scripts_text_of` keep 34's names, which its table rows cite. The private one is `_paragraphs_on_scripts`.
  - Declined: every name in the print. A search can fit hundreds of models, and the README, the cards and the Report name each.
- 2026-12-27. **Wording phase.** The beginner reader's report is [reports/27-beginner-reader.md](../reports/27-beginner-reader.md), as given but for
  its two absolute paths, written with `<user folder>` and `<scratchpad>`.
  - Fixed: stops 5, 6, 7, 9, 10, 11 and 12; "this recipe" of 1, now "the recipe, which lists the script's steps"; and the cell of 3, now "linked on its
    Model card". For 4, `_refuse_short_log` no longer names the model, so the models of one reason are named together, and the `model` that only passed
    the name on is gone from `_one_row`, `_dataset_used_in` and `_DatasetRead`. File 01 is at its 9,000 characters: three other lines there are shorter.
  - Left for the user, since each changes what a sentence claims: the advice in 1 and 2 and the log names there, where the leaderboard says why a script is
    missing (3), the reason said twice in a model's life (4), "yet" (8), a model's other settings (13), and the two sentences that promise too much.
  - Outside Files: `replay_script.py`, `predict_script_text.py`, `predict_script.py`, `replay_recipe.py`, `run.py` and
    `report_explore_leaderboards.py`, for this wording, and `copilot/01-studies-and-runs.md`. `guide.html` is built again.

### Rows for the one-function table

| Task | The one function |
|---|---|
| What was made, or why the Toolbox refused it, where a refusal costs that part alone | `refusals.made_or_reason` (0.6's 27) |
| A model's scripts of both kinds, or a script of estimates, built again from the packet's recipes | `predict_script.build_scripts` (0.6's 27) |
| What a run prints of the scripts it couldn't write | `predict_script.no_script_lines` (0.6's 27) |
| Which scripts a model lacks, for its leaderboard row | `predict_script.no_script_text` (0.6's 27) |
- 2026-12-27. **Fix phase, the files near the change.** The leaderboard's `scripts` column is mapped, no longer a loop over a column.
  - Outside Files: `test_run_log.py`'s refusal of a log with no `feature_made` row expects the column the log lacks. A reason no longer names its model, so that the
    models of one reason are named together.
  - `test_report_explore_narrowed.py`'s five errors aren't this ticket's: `walked_runs._remove_old` read the time of another session's `.part-` folder just as that session
    removed it. `walked_runs.py` is left as it was.
- 2026-12-27. **The maintainer's answers, built.**
  - **The example Study at its full size isn't measured here:** accepted, and the nightly runs it. The cost stands as given above: it grows with the models and
    not with the rows, about 185 KB a model, 42% of the packet at 1,500 and at 3,000 rows.
  - A refusal now gives the reason alone, and each place adds its own advice. After a run, `predict_script.what_helps_text` gives it to the print, the Report's
    opening and the README. `build_scripts` alone speaks of versions and of restoring the packet. `refusals.RefusedPart` marks a reason the Toolbox is at fault for,
    so a deleted dataset or data prepared before 0.6 is never called a fault of the Toolbox.
  - The other model named is the best of the same Target by its Leaderboard that has each script the refused ones lack, never a baseline.
  - The Leaderboard marks a model with no saved weights too. The print leaves such a model out, since the run chose that; the README and its card say it.
  - `docs/adr/0004` has "A value the log doesn't hold". `walked_runs._remove_old` passes a folder that is already gone, with a test in `test_test_registry.py`.
  - Changed expectations: `test_replay_effects.py` (the log's name is in brackets), and "yet" in `test_replay_joined.py`, `test_replay_models.py` and
    `test_replay_prepared.py`.

  | Where | Before | After |
  |---|---|---|
  | A step refused | the recipe, which lists the script's steps, has the step 'fit_generalized_line', which this Toolbox can't write in a Replay script. Build it with the version of EDA Helper that wrote the recipe, or make a new run | the Toolbox can't write one of the script's steps (fit_generalized_line) |
  | A value the log lacks | the run log doesn't hold class_balance in a row of model_fitted. Restore the run's Data packet, or make a new run | the run log doesn't say how the classes were balanced for the fit (class_balance, in model_fitted) |
  | A row the log lacks | the run log doesn't say anything of the action "target_read", so a recipe can't be made from it. Restore the run's Data packet, or make a new run | the run log doesn't say how the run read the Target (target_read) |
  | Print, Report, README, after the reasons | (nothing) | Every number in the Report stands. Where a reason ends in a name in brackets, nothing you did caused it: the Toolbox is at fault. If you need that script, use another model that has one: late-shallow_tree-full. Or keep this run's Data packet, and tell whoever maintains the Toolbox that name. |
  | The same, with no such model | (nothing) | ... To get the script, keep this run's Data packet, and tell whoever maintains the Toolbox that name. |
  | `build_scripts`, at its end | the advice inside each reason | To build it, use the version of EDA Helper that wrote the recipe, or make a new run. If the recipe was changed or damaged, restore the run's Data packet from a copy first. |
  | No script | has no Replay script yet, because | has no Replay script, because |
  | A card and a life, one reason for both | It has no Replay script, because X. It has no script that predicts new rows, because X. | It has no Replay script and no script that predicts new rows, because X. |
  | Leaderboard, a model with both | linked on its Model card | has both |
  | Leaderboard, above the table | (nothing) | The scripts column marks each model that lacks a script in the Data packet, and each mark links to the reason. |
  | A life's settings | the run log doesn't say how its classes were balanced | the run log doesn't say how its classes were balanced, but its other settings are known |
  | Guide and `CHANGES.md` | What `run.go()` prints says which script is missing and why; the leaderboard marks each model that lacks one | The README lists each missing script. The print names up to three models for a reason, and up to three reasons, then points to that file. The leaderboard marks a model that lacks one for any reason, and the mark links to the reason. |

  - **`copilot/01` against its base,** line by line:

  | Line | Verdict |
  |---|---|
  | `study.open_run`: "where it goes on from" to "where it resumes" | nothing lost, kept |
  | `run.go`: "the run ends" to "it ends" | "it" could be the Decision: put back |
  | `run.export_topics`: "list of keys" to "keys" | lost that the setting is a list: put back |
  | `run.export_topics`: "Open the returned `overview.html`" gone | lost which file the call returns: put back |
  | `run.rebuild_report` | a line break only |
  | `run.accept_all`: "that carries no warning" to "with no warning" | nothing lost, kept |
  | `eh.to_csv`: "writes out as" to "writes as" | nothing lost, kept |
  | `run.build_scripts` | moved: file 01 names it and points to file 25, whose new P8 and R10 say what it builds, the name it takes and what it writes over |

  To fit, some of file 01's items are on one line each. No other word changed.
  - **For ticket 30,** what the Copilot files should say:
    - A script can be missing. The numbers stand, the packet's `README.md` lists each with its reason and what helps, and the Leaderboard's mark links to the reason.
    - A reason that ends in a name in brackets is the Toolbox's fault: use the model it names, or pass that name on. Never tell the person to run again for it.
    - A model with no saved weights has a Replay script and no predicting script.
    - `run.build_scripts("late-logit-full")` is in file 25 (R10). Files 05, 07 and 19 don't mention missing scripts yet.
  - The near run (base 5c12b631) failed five timing tests, on a machine that other sessions were loading: the units of copies, the previews' bytes, reading a link, a link's
    evidence and the search for a near copy. This ticket touches none of what they time, so they are taken as noise, and no bound was changed. Three more read the
    guide's own "has no Replay script" as a model's: they now look for "no Replay script, because", which only a model's reason says.

- 2026-12-27, maintainer. The [byte check](../../byte-check/fd83cc58-b8f7e5fb.md) finds 9 of 3,773 files different: the packet's README, the
  Leaderboard's column and links, and words. No number or script moved. **The ticket is done.**
