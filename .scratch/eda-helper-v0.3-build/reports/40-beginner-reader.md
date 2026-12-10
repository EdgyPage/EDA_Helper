Beginner reader on ticket 40 (model cards), worktree <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b340, diff against 5ac89e7.

What a user sees changed in four places: the new decision sentence on a Model card in the Report (eda_helper/report_explore_cards.py), the line `run.model` prints when it fits a model again (eda_helper/predictions.py), the card's caption (eda_helper/model_cards.py), and the refusals in `design_of` and `refit_of`, which `run.model` can now reach. No public docstring, Workflow notebook or Statistics guide entry changed. I did not run a Workflow. I read the Report wording from the code and from the new test in tests/toolbox/test_report_explore.py, so I have not seen the sentence on a rendered page.

## Stops

1. eda_helper/report_explore_cards.py:119-121: "Your stated costs decide each row by a threshold of {t} on this model's chance of a yes: a chance at or above it is decided a yes."
   - Expected: some sign of why only one card per Target shows this. The ticket's Comment says it goes "on the cost decision's chosen model only", but the sentence doesn't say this is the model the cost decision chose.
   - Confused: reading the late cards, one has a threshold and the others don't. I couldn't tell whether the others have no cost rule or just weren't chosen.
   - Cost: a reread, then stuck until I read the ticket Comment.

2. Same sentence, against docs/guide/threshold-from-costs.md ("The Toolbox gives an interval for the threshold by choosing it again in each resample").
   - Expected: the threshold with its interval and the word Validation, as the guide gives it. The card's JSON holds `threshold_low`, `threshold_high` and `warning` (model_cards.py, `decisions_of`).
   - Confused: the Report prints a single number with no interval and no warning. I had to work out whether the interval was dropped on purpose.
   - Cost: a reread.

3. report_explore_cards.py:117-118: "...but none could be chosen here; the decision from your costs says why."
   - Expected: a link, or the reason itself. The guide's reason is a failed or missing calibration check.
   - Confused: "the decision from your costs" names no section and no link. Other card parts link the guide (for example `baseline-model` at line 86); this sentence links neither `threshold-from-costs` nor `cost-weighted-rule`.
   - Cost: stuck, until I found the guide entry by its file name.

4. report_explore_cards.py:114-115: "Your stated costs decide each row as the class of least expected cost under this model's chances."
   - Expected: the guide's name for this rule, "the cost-weighted rule" (docs/guide/cost-weighted-rule.md), or a link to it.
   - Confused: whether "least expected cost" is the same thing as the guide's "lowest sum".
   - Cost: a moment.

5. report_explore_cards.py:120: "this model's chance of a yes".
   - Expected: the class to be named. For `late` it is "yes", but for a two-class Target with other labels, "a yes" doesn't say which class.
   - Cost: a moment.

6. eda_helper/predictions.py:344: "Fitted it again for {target} from its Model card and the run's Clean dataset."
   - Expected: this to match `run.model`'s docstring, eda_helper/run.py:358-359: "it fits the model again from the run's settings, Clean dataset and seed". The docstring was not updated.
   - Confused: the printout prints the same text on the other branch too (a Bayesian network, or a card with no `design`), and that branch refits from the models step's record, not the card. So for those cases the printout is untrue.
   - Cost: a reread.

7. run.py:351-355 versus "never searching again" (predictions.py:334-337, model_cards.py `refit_of`).
   - Expected: the docstring to say how to load a searched candidate such as "ols (searched 1)". It lists only "full" and "pruned" for `predictors`.
   - Confused: whether a searched winner can be opened with `run.model` at all, and under which `predictors` name.
   - Cost: stuck.

8. model_cards.py, `_design_rows_of`: "The Clean dataset holds no column {x!r}, which the model reads. Open the Clean dataset the Model card names, with its Derived sets' columns."
   - Confused: through `run.model`, I don't open the Clean dataset; it opens the one the card names (`card["dataset"]`). The advice gives me nothing I can do. "Derived sets' columns" also stopped me.
   - Cost: stuck.

9. model_cards.py, `design_of`: "The search's interactions could not be rebuilt."
   - Expected: which interaction and why, as the named-interactions refusal does (it joins the warnings).
   - Confused: there is no reason and no next step.
   - Cost: a moment.

10. model_cards.py, the card caption: "...its features and choices, and its permutation importances."
    - Confused: "choices" of what? It means the search stage choices, but a reader of the Report caption can't know that.
    - Cost: a moment.

11. CONTEXT.md:397-399 (the Model card entry: "so the model can be rebuilt and used on new data").
    - Confused: the caption and module docstring now say "fitted again" instead of "rebuilt". It was a counted stop because I opened the glossary to check whether "rebuilt" and "fitted again" mean different things.
    - Cost: a moment.

12. model_cards.py module docstring: "each interaction (`interactions`) and rote feature (`features`) the model reads with its values fitted on Training... and the design every model of its Target was fitted on (`design`)".
    - Confused: "rote feature" and "design" are undefined; the glossary has no "rote feature". This file isn't a public name, so it's maintainer-facing, but a reader opening the JSON card meets the `design` key with no explanation.
    - Cost: a reread.

13. report_explore_cards.py:63-65, the `_card_html` docstring.
    - It still lists the card's parts without the new decision sentence. Maintainer-facing.
    - Cost: a moment.

## Sentences that claim more than their numbers show

- report_explore_cards.py:119-121: "Your stated costs decide each row by a threshold of {t} on this model's chance of a yes". It states a single cut-off as settled. The threshold was chosen on Validation and has a resampled interval (threshold_low/high on the card), but the sentence gives no interval, doesn't say it was chosen on Validation, and leaves out the warning field.
- report_explore_cards.py:114-115: "Your stated costs decide each row as the class of least expected cost under this model's chances." Its guide entry relies on the chances being calibrated, and the sentence doesn't say whether this model passed that check.
- predictions.py:344: "Fitted it again ... from its Model card and the run's Clean dataset." This is untrue on the Bayesian-network and old-card path, which reads the models step's record instead.

## Three costliest stops

1. Stop 1 (with 3): the decision sentence appears on one card with no sign that the cost decision chose that model, and the "none could be chosen" version points to "the decision from your costs" with no link.
2. Stop 8: the missing-column refusal tells a `run.model` user to open a Clean dataset they never open themselves.
3. Stop 7 (with 6): `run.model`'s docstring wasn't updated. It still says the refit uses "settings, Clean dataset and seed", doesn't mention the card or "never searching", and gives no `predictors` name for a searched candidate.
