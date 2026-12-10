Beginner-reader report: ticket 39, "The search's path" (worktree b339, diff against ae155dd)

What I read: the changed docstrings in `eda_helper/report_explore.py`, `report_explore_models.py`, `steps_explore.py` and `steps_explore_models.py`. I also read the section as it renders: I ran `test_the_search_s_path_shows_each_stage_the_rungs_the_graph_and_the_count` with `--basetemp` set to the scratchpad and pulled the text out of its report.html. That rendering uses the planted path, so its titles and captions are the test's ("The halving's rounds. Candidates in each round."). The sentences written by `_search_path_html`, `_stage_as_shown`, the chart and the past-budget warning are the real ones. I also read the guide entries `docs/guide/guided-search.md`, `successive-halving.md` and `search-budget.md` (its opening lines only). I opened CONTEXT.md for Stand-in model, Stage, Budget, Checkpoint, Rote feature and Rung. I did not run the slow walk at "default". I edited no files.

## Stops

1. `report_explore_models.py`, intro sentence: "scoring each on the Validation part (smaller is better)" and the table column "Validation score".
   - I expected a score to be better when higher. Here a smaller one is better, and the guide calls the same number a "Validation loss". The section never names the measure (MAE? RMSE? log loss?), and `search_path_chart` is called without `score_units`, so the graph's y-axis has no units either.
   - Cost: a reread, then stuck on what the numbers measure.

2. Same intro: "refitted the better share on more Training rows in each round."
   - "The better share" is vague. Only the halving guide entry says it is one third, rounded up. The name "halving" made me expect one half. I had to check the rungs table (6 entered, 2 went on) against the guide to work it out.
   - Cost: stuck until I read the guide.

3. Rungs table, raw column names `model | rung | entered | went_on`, under the title "The halving's rounds".
   - The prose and the caption say "round", but the column says "rung". "Rung" is not in CONTEXT.md, and that lookup counts as a stop. `went_on` is shown as a code name, not a heading. The stage tables were renamed for display ("stand-in model", "interval low"), so the rungs table stands out. The Report also doesn't say how many Training rows each round gets (25,000 / 75,000 / 200,000 are only in the guide).
   - Cost: a reread and a lookup.

4. Stage tables: options "0 | 10 | 25" in the interactions stage and "full | pruned" in the predictors stage.
   - Nothing says what 0, 10 or 25 count (interactions offered?) or what "pruned" removed. Stage names like "rote features" come from code names with the underscores swapped for spaces, and the guide says "Predictors made by standard transformations" instead. I had to look up "Rote feature" in CONTEXT.md.
   - Cost: stuck on the numbers; a lookup for "rote".

5. Stage table rows marked "(frozen)" where the intervals overlap. In the rendering, ols "on (frozen)" scores 9 [8, 10] and "off" scores 10 [9, 11].
   - With Green Belt training, I read the frozen mark as "this option was shown to be better". Only guided-search.md says "The smaller estimate wins the stage even when the intervals overlap", and the Report doesn't say it. (The planted fixture also freezes ols "10" while "25" scores lower, 8 against 9, which contradicts "froze each stand-in's best option". That is only test data, but anyone reading a test Report would stop on it.)
   - Cost: a reread, then the guide.

6. Stage tables: each of the three is captioned `table:search-stages-order_value` and links the same `search-stages-order_value.csv`.
   - I expected one Artifact per table. Three tables with one id made me wonder whether the same table had been shown three times.
   - Cost: a moment.

7. Graph x-axis "Fits spent" running to 21, against the sentence "the best of 15 candidates".
   - I couldn't make 21 and 15 agree until I read `_score_on_validation`'s docstring. "Fits spent" includes the stage fits, and also cached losses that were read back without being fitted again ("counting each as a fit spent, as the halving charges it"). So the word "fits" names some things that were never fitted. Nothing in the Report says this.
   - Cost: stuck until I read the code.

8. Graph caption: "The figure's n counts recorded checkpoints."
   - "Checkpoint" is a glossary word: the search's saved fits after an interruption. Here it means the points on the curve where the best score improved, plus the last fit. That collision made me stop to look it up (a lookup stop). The caption comes from 06's chart and is shown here for the first time.
   - Cost: a reread and a lookup.

9. No Statistics guide link in the section.
   - The model parts beside it cite their entries (`_guide_links(("leaderboard",)...)`, learning-curves, partial-dependence). This part cites neither "Guided search" nor "Successive halving", and those entries hold the answers to stops 1, 2, 5 and 7. The only guide pointer is inside the past-budget warning, which names "The search budget".
   - Cost: a moment to notice, and it made every other stop worse.

10. Profile Artifact `profile:search-<target>`: `kind="test result"`, caption "How many candidates the halving tried".
    - It isn't a test result. If it shows in the Data packet's index, I would look there for a p-value.
    - Cost: a moment (packet only).

11. `report_explore.py`, the `LATER_PARTS` comment: "the search's path after the model cards, where the search ran; and those it gains in 0.4, ..."
    - This is a maintainer comment and not shown to users, but I had to reread it to split its two lists.
    - Cost: a reread.

## Sentences that claim more than their numbers show

- `WINNERS_CURSE`: "the Confirmation part's score, checked once, is the fair one."
  - "Fair" is stated as a certainty.
  - "Checked once" can be untrue: the test fixture `example_searched` suppresses "The Confirmation part has now been opened" on a rerun.
  - The count names only the halving's candidates, not the stage options that were also chosen on Validation, so it understates how many choices were made.
- The intro: "froze each stand-in's best option before the next stage."
  - "Best" here is the point estimate only, with overlapping intervals (see stop 5).
  - "Successive halving then tried settings for each model on a small Training sample, and refitted the better share" carries the same problem: "better" by point estimate.
- Graph: "Best Validation score so far by fits spent", and its caption "the best Validation score the search found after that many completed fits."
  - The curve takes a running minimum across stand-in stage losses and halving losses.
  - Those losses come from different models, different Training sizes and different Validation rows (a 50,000-row sample in the first two rounds, all rows in the last).
  - successive-halving.md itself says "Compare scores within a round, where candidates used the same rows." A falling line reads as steady progress that the rows don't support.
  - "Completed fits" also counts cached reads (stop 7).
- Stage caption: "the option each chose is marked (frozen) and kept for the stages after it". This is accurate, but with no sentence on overlapping intervals the mark reads as a significant win.

## The three costliest stops

1. Stop 7: "Fits spent" (21) against "15 candidates". I could only settle it in the code, and the axis counts cached reads as fits.
2. Stop 1: "Validation score (smaller is better)", with no measure and no units anywhere in the section.
3. Stop 2 with stop 3: "the better share" and the `rung`/`went_on` columns. The one-third rule, the round sizes and the word "rung" are only in the guide or nowhere, and stop 9 (no guide link) leaves no way to find them from the Report.

Files: `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b339/eda_helper/report_explore_models.py` (the `WINNERS_CURSE`, `_search_path_html`, `_stage_as_shown` and `_search_path_figure` text), `.../eda_helper/steps_explore_models.py` (the `_search_*_table` captions, the profile's kind, the `_score_on_validation` docstring), `.../eda_helper/charts_models.py` (the `search_path_chart` caption, from 06), `.../docs/guide/guided-search.md`, `.../docs/guide/successive-halving.md`. The rendered test Report is at `<scratchpad>/b339/popen-gw0/test_the_search_s_path_shows_e0/report.html`.
