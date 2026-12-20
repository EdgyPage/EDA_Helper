Beginner reader: ticket 10, every Topic in the Report's index (worktree v05-10, diff against c4b3c71)

What I read: the diff to eda_helper/ (report_topics.py, report_overview.py, report_publish.py, report_describe.py, report_experiment.py, report_explore.py, report_share.py, run.py) and the index rows of all eight small-walk Reports. I built those runs with `tools/byte_check.py`'s `walk()` into <scratchpad>\walk10. The walk keeps each run's report-* folder but not overview.html, so I rebuilt each row's status and reason from that Report's publication.json using `_index_rows`' logic. The rows appear in that file's `overview` record (`excluded` / `inapplicable` / `questions` / `elsewhere`). No public docstring, Workflow notebook, Statistics guide entry or Copilot file changed, so the only new text a user sees is the index rows.

What a user now sees: every Report lists all 29 Topics. Filled Topics per Report: describe 5, effects 5, experiment 6, explore 11, forecast 4, periods 5, each prepare run 4. Every other row is "Not filled — Another Workflow fills it: run X." (describe has one Inapplicable row and effects one).

## Stops

1. eda_helper/report_topics.py:220 `"Another Workflow fills it: run {' or '.join(workflows)}."` together with report_overview.py:312 status `"Not filled"` and report_topics.py:226 `"... to fill it."`
   - Expected: a plain word for "this Report has no page on it".
   - Confused by: CONTEXT.md:229 defines **Fill** as filling in missing values ("How a Predictor's missing values are given a value...", with "filled value" and "filled number Predictor"). In the explore Report, "Not filled" sits a few rows from "Feature engineering", where fills of missing values are the subject. I looked it up to be sure the row isn't about missing values.
   - Cost: a lookup, then a reread of every row. Stuck for a while.

2. Experiment Report index (rows from experiment/run-experiment-channel-and-priority-1/report-0tka6iwj/publication.json): "Effect estimation | Completed" is row 17, and "Experimental design" / "Design integrity" are rows 24 and 25.
   - Expected, as a Green Belt: check the design (randomisation, balance) before reading effects.
   - Confused by: the order now puts effects first, with 7 "Not filled" rows between them and the checks. I went back up the list to find whether the checks passed. The Fix-phase Comment confirms checks-first was dropped for `TOPICS`' one order.
   - Cost: a reread.

3. Overall noise, in every non-explore Report: 23–25 of 29 rows are "Not filled — Another Workflow fills it: run …".
   - Expected: the index to show me what this run found.
   - Confused by: the 4–6 linked Topics are scattered among the unfilled ones (experiment's filled rows are 17 and 24–28; periods' are 7 and 20–23). In Brief and Decide the reason is folded, so I saw a column of "Not filled" summaries and had to scan for links.
   - Cost: a reread of the whole list, in every Report.

4. eda_helper/report_describe.py:137 → describe Report row: `Data stability | Inapplicable | Describe compares Split parts for drift only over the whole population. Choose "whole_population" in analysis.describe to fill it.`
   - Expected: "Inapplicable" to mean the Topic can't apply.
   - Confused by: the same row then tells me how to make it apply. Status and reason contradict each other. I also had to work out why drift needs the whole population (a Training-only run has only one Split part to compare).
   - Cost: a reread.

5. Row text "run explore", "run prepare or explore or describe", "run explore or effects or forecast" (report_topics.py:220).
   - Expected: a command or a setting.
   - Confused by: "run explore" is neither code-formatted nor a call. I guessed it means `study.new_run("explore", ...)`. The triple "or … or" reads like a sentence fragment.
   - Cost: a moment.

6. Describe Report row: `Hypothesis tests | Not filled | Another Workflow fills it: run explore or experiment.` Likewise "Model selection: run explore or forecast."
   - Expected (from the ticket's own example, "run explore with a Target"): the setting that matters.
   - Confused by: explore fills Hypothesis tests only with `objective.hypotheses` declared, and Model selection only at `analysis.explore` "full". The row says neither, so following it can give a second Report where the row is still unfilled, now with a different reason.
   - Cost: a reread, plus a guess at whether my explore run would fill it.

7. Effects Report row: `What-if analysis | Inapplicable | No what-if scenarios were requested.` (report_effects.py:88, unchanged); report_explore.py:92 `"No weekly charts or capability measurements."`
   - Expected: other unfilled rows name a Run file key ("in analysis.describe", "in objective.hypotheses"), so I looked for one here, such as `effects.what_if`.
   - Confused by: neither row names a setting. The reasons are now inconsistent in kind. (The Comments flag explore's two rows; effects' what-if row is not flagged.)
   - Cost: a moment.

8. eda_helper/report_topics.py:236 `'This run\'s Reporting scope left it out: add "data_stability" to report.topics to publish it.'`
   - Expected: the Topic's name, as the row shows it.
   - Confused by: the row is headed "Data stability" (or "Patterns and relationships") but the reason gives the key ("eda"). "Patterns and relationships" → "eda" is not guessable. "Reporting scope" made me open CONTEXT.md:411.
   - Cost: a lookup.

9. eda_helper/report_topics.py:242 `"{what} The run's warnings say why."` (describe: "Describe did not compare Split parts for drift. The run's warnings say why.")
   - Expected: a pointer to where the warnings are.
   - Confused by: "the run's warnings" could be the overview's warning block or the Run summary.
   - Cost: a moment.

10. eda_helper/report_overview.py:283 `"Excluded from this shared copy"` / `"The Report it was shared from holds it."`
    - Confused by: I paused on "it" (the Topic, or its page?).
    - Cost: a moment.

11. docs/main-readme.md:724–726 (unchanged): "If a Topic has no link, read its status. Missing evidence leaves its question open."
    - Confused by: with this ticket most unlinked rows are not missing evidence. They belong to another Workflow, so the README's reading of an unlinked row now misleads.
    - Cost: a reread. Possible drift item.

## Sentences that claim more than they show

- report_topics.py:220 → every Report: "Another Workflow fills it: run effects." (e.g. "Proposed causal graph" in the experiment Report) and "run explore or experiment." These are stated as certain. Whether that Workflow fills the Topic depends on its settings (a declared hypothesis, `analysis.explore` "full", what-if scenarios) and on the data.
- report_experiment.py:92 → "The design has only one Factor. Name a second Factor in experiment.factors to fill it." This presents a design property as a Report setting. Adding a Factor to the Run file after the experiment ran does not make it a randomised second factor, so interactions estimated that way would not be valid.
- report_explore.py:86 → "EDA only uses Training rows and stops before fitting models. Choose "full" in analysis.explore to fill it." This says "full" fills all seven listed Topics (Data stability, Feature engineering, Model selection, Model evaluation, Model checks, Segments where models miss, Confirmation). Some of those still depend on the data, for example Model checks.
- report_describe.py:137 / report_topics.py:226 → "Choose "whole_population" in analysis.describe to fill it." This is also certain, though the same module's other branch ("Describe did not compare Split parts for drift. The run's warnings say why.") shows whole_population can still leave it unfilled.
- report_topics.py:242 → "The run's warnings say why." This asserts a warning exists. I could not confirm that every unmade path writes one.

## The three costliest stops

1. "Not filled" / "fills it" / "to fill it" (report_topics.py:220, 226; report_overview.py:312). They collide with the glossary's **Fill** (missing-value filling, CONTEXT.md:229) and appear on 20+ rows of every Report.
2. The experiment index now lists Effect estimation (row 17) before Experimental design and Design integrity (rows 24–25), so effects are read before the checks that qualify them. This is the user's call, flagged in the ticket's Fix-phase Comment.
3. Only 4–11 of 29 rows link a page in any Report (24 unfilled in experiment), and in Brief and Decide those rows fold to a bare "Not filled". The run's own Topics get lost, and the "what would fill it" often leaves out the deciding setting (stops 4 and 6).
