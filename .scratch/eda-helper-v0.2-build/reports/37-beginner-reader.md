# Beginner reader: ticket 37, the Model library panel

Read on the newest Opus (`.claude/agents/beginner-reader.md`) before the commit. Saved as the
reader wrote it, except that the worktree's absolute path is written relative to the repo.

Beginner reader, ticket 37 (the Model library panel). Worktree: .claude/worktrees/b37. I read `git diff ccf43b2`, which changes eda_helper/dashboard.py, dashboard.html, test_dashboard.py and the ticket. No Report, Statistics guide entry or Copilot file changes, so I read the panel's own words. Those are the module docstring, the suite fields, LIBRARY_SENTENCES and LIBRARY_SCRIPT's sentences, plus the rule data they show (model rows, settings' `shown`/`trades`, ranges set by the data, `instead`, TYPE_WORDS, MEMORY_WARNINGS), dumped from `model_library_data()`. I read the code; I did not run the page in a browser. Line numbers below are eda_helper/dashboard.py in the worktree unless I say otherwise.

STOPS (in reading order)

1. L24-30 (module docstring): "In a run's take-away Dashboard it shows each model's work and memory at the run's sizes, worked out again as settings change by the rule of `costs.py`, ported."
   I expected to learn where the costs come from. "ported" is a word for developers, and I didn't know "take-away Dashboard" was different from the Dashboard I'm already in. I looked it up in CONTEXT.md, which counts as a stop. A moment.

2. L287-289, the third choice: "The best of each family from the latest run: the best model of each family in the latest finished run of this Workflow, with the baseline".
   CONTEXT.md defines Family ("linear models, forests or boosted trees"), but no row in the panel shows its family. So I can't tell which models this choice would fit. I looked it up (a stop), then reread the rows looking for a family. Stuck.

3. L3149 together with tickedIn (L~2935): under "best", every always-run row shows ticked, and every box is greyed out.
   I expected the ticks to show what "best" fits. Instead OLS, Logit, the multinomial and ordered Logit and the rest all look ticked, though "best" fits only one per family. Nothing on the page says why the boxes are greyed out. Stuck: I can't trust the ticks under this choice.

4. L284-285, the "null" choice: "The defaults: the models the run always fits, each proposed model its Decision accepts, and any you tick (written in suite.add)".
   I read it as: proposed models are left out until a Decision accepts them. The rows agree, since proposed models show unticked. But the memory warnings (memoryWarnings → modelsFittedBy, L~2870) count every proposed model under this choice. So does the share-of-work total (costText, L3010-3019). I can get a warning like "The size-capped random forest would hold about … MB" for a model I never ticked, and every share I see is shrunk by models I didn't pick. Stuck.

5. L3019: "about {share}% of the work of the models fitted for {target}".
   I expected the rows' shares to add up to 100%. For an unticked row, the total adds that row's own cost on top of the fitted models, so the shares don't add up. I had to read the code to find what the total is. A reread.

6. L3158, each row's help: "{purpose} Its tier: proposed. In the Run file: …".
   I can see four tier words ("always run", "proposed", "run when named", "out"), but nothing explains them. "run when named" isn't even among the panel's TIERS. A moment.

7. L105, proposed_ticked: "{title} is a proposed model: ticked, the run fits it without waiting for its check to propose it."
   "its check" made me ask: which check? I worked out that it means the step whose Proposal would offer the model. This line sits in a warnings list, but I couldn't tell if it warns of anything bad. A reread.

8. L102, fits_no_target: "{title} reads none of this run's Targets, so the run will skip it, …"
   Here "reads" means "can fit". Elsewhere a row says "Fits"/"Doesn't fit". Two verbs for one idea. A moment.

9. L2989, the row text: "Doesn't fit {target}: {target} is a whole number."
   With TYPE_WORDS, an integer Target comes out as "orders is a whole number" under OLS. So I wondered why OLS can't fit whole numbers. Only Poisson's purpose ("A count Target") told me that integer means a count. The ticket asked for "Target is a count". A reread.

10. L291, Model settings help: "The most Training rows of the seeded sample every sampled model fits on."
    The sample_rows box then says "Left empty, it is 200,000 rows in the stated sample". Is "seeded sample" the same as "stated sample"? And which models are "sampled"? Neither the panel nor the rows say. I looked in CONTEXT.md and found nothing. Stuck.

11. L1470 (ported from run_file.py): "\"sample_rows\", written beside them, sets the most Training rows of the seeded sample every model fitted on one reads."
    "every model fitted on one reads" is hard to parse. It seems to mean "that every model fitted on a sample reads". I read it three times. Stuck.

12. L3204, settings box help: "It runs best from ${setting.range}: …".
    For approximate_kernel_svm.gamma the range is set by the data, so the line reads "It runs best from set from the data: about 1 over the number of design columns, since each is scaled: a larger gamma makes …". The grammar breaks, it has two colons, and "design columns" is new to me. A reread. The same box also shows "Left empty, it is gamma \"scale\"", and I don't know what "scale" means.

13. L1536 with L3150-3151: "suite.settings.knn: \"knn\" runs only where suite.add or suite.only names it, so its settings change nothing; name it there to fit it, or take its settings out."
    In the panel I tick models; I don't "name" them in suite.add. To "take its settings out", the knn row's Settings button is hidden while the row is unticked. The "Take it out" list (unshownSettings) skips valid settings of a real model. So the only way out is to tick, clear the boxes, then untick. Stuck.

14. L2897-2898, the memory warning: "… lower suite.settings.approximate_kernel_svm.components or suite.settings.approximate_kernel_svm.rows in the Run file to lower it."
    In the panel these are boxes labelled just "components" and "rows" behind a row's Settings button. I had to map the dotted path onto the panel myself. "lower … to lower it" repeats itself. A reread.

15. L107, listed_twice, against the check's only_and_add (rules.json:421).
    For the same model I get two warnings with different advice. The check says "name it in one of them". The panel says it "writes it once, in suite.only, at your next tick or switch". Which do I follow? A reread.

16. L3213-3215, Not offered: "Run instead: … the approximate kernel SVM, which runs when the Run file's suite names it: \"add\": [\"approximate_kernel_svm\"]."
    This panel exists so I can tick that model, but the sentence tells me to type JSON. "Uncapped random forest" says the same ("by its name in the Run file's suite"). A moment.

17. L278-280, "Tests and charts to add": "By name, one per line. …"
    Which names? The panel gives no list, and I don't know where the names are listed. A moment.

18. L400, the suite panel intro: "The methods the run uses beyond its defaults."
    Under "Only the ticked models" the panel takes models away from the defaults, so "beyond its defaults" no longer fits. A moment.

19. L3099-3100, sizesNote: "Each model's work and memory at this run's sizes show in the run's own Dashboard, which the run writes into its folder."
    In the Toolbox's own Dashboard no run exists yet, so "this run's sizes" stopped me. A moment.

SENTENCES THAT CLAIM MORE THAN THEIR NUMBERS SHOW

- L1558-1559 (and run_file.py's twin): "… is outside 50,000 to 500,000, the range it runs best in: …". The range is a vetted default, but this states it is optimal, with no evidence shown.
- L3204: "It runs best from {range}: …". Same claim, made in every settings box.
- L2897: "{title} would hold about 687 MB at this run's sizes". This is a rough big-O count of operations and bytes (CONTEXT.md: "a rough count … not an exact one"), but "would hold" reads like a measurement. The "about" helps only a little.
- L3019: "about {share}% of the work of the models fitted for {target}". This comes from the stated cost formula, and its total counts models that may not run (stop 4). It reads as a firm share.

THE THREE COSTLIEST STOPS

1. Stop 4: under "The defaults", unticked proposed models still drive the memory warnings and the share-of-work total. The panel shows them unticked but warns about them, and the shares are wrong for what I picked.
2. Stops 2-3: the "best" choice. Families aren't shown, and the rows show every always-run model ticked and greyed out. I can't tell what will be fitted.
3. Stops 10-11: "seeded sample", "stated sample", "sampled model" and "every model fitted on one reads". I'm never told which models sample_rows affects, and the problem sentence won't parse.

Also noticed (not reading stops): CHANGES.md has no note for this change a user can see. The ticket already lists run_file.warnings_in_run_file's docstring (it still says the Dashboard lacks the settings' warnings) and run.py's `_take_away_inputs_of` (it must add `model_library`) as left undone.
