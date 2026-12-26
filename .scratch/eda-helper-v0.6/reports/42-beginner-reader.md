BEGINNER READER REPORT, ticket 42 (preparation stage, pairs in two forms)

**How I read it.** I read the diff's user-facing text. I also ran the explore models step on four of the tests' synthetic Studies (a curve, a line, yes/no, a product of two skewed columns) and read the Report text and Model cards. This was not a full Workflow notebook. I did not read the whole cheat sheet or every docstring, only what the ticket changes. I edited nothing in the worktree; the run wrote only to a temp folder.

All paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-42/`.

## Stops

**1. "The prediction changes by 0.4319", with no unit. Stuck.**
- Where: `eda_helper/report_explore_cards.py:240`. On the Logit card: "when it goes from 8.694 to 40.64 in its own units ..., the prediction changes by 0.4319 on average".
- Expected: "the chance of a yes rises by 0.43 (43 points)". The formula just below is in log-odds with a coefficient of 3.58, so I couldn't tell if 0.4319 was log-odds, a chance or a percent.
- The linear SVM and yes/no kNN use the same sentence. For a number Target, "in the Target's own units" would do.

**2. "Standard" and "normalized". Stuck, then a glossary lookup.**
- Where: `eda_helper/report_explore_leaderboards.py:264` (caption), `eda_helper/search.py:93`, `CONTEXT.md:704`.
- Expected: "standard" = standardized (z-scores), and "normalized" = rescaled to 0-1 or made normal.
- What confused me: here "standard" means "as it is, scaled in a model that scales", and "normalized" means a power on skewed columns only. The guide calls standard "as it is" (`docs/guide/guided-search.md:164`), and the Report adds "scaled in a model that scales" without saying which models do. The Box-Cox entry says the transform "isn't proposed to make the column 'normal'", which clashes with the option's name. `CONTEXT.md` even lists "normalization" as a word to avoid.

**3. The formula "rebuilds each prediction by hand", but I couldn't do it. Stuck.**
- Where: the card's formula, term made at `eda_helper/model_cards.py:514`: "value = -12.7 + 4.35 × (amount by Box–Cox with λ -0.01725) + 0.03518 × pressure".
- Expected: arithmetic I can type. The card doesn't give (value^λ - 1) / λ. It is only under "Going further" in the Box-Cox guide entry.
- The card also doesn't say how a value below the smallest Training value is read (stop 4), so such a row can't be rebuilt from the page.
- λ -0.01725 is nearly a log, and nothing says so.

**4. A later value below the Training minimum. Reread, then I checked the code. The guide is wrong here.**
- Where: `docs/guide/box-cox.md`, new paragraph: "A later value at or below zero is read as the smallest Training value above zero."
- What confused me: every Training value is already above zero there, so "above zero" made me look for a second case.
- The code (`eda_helper/suite_transforms.py:196`) raises any value below the smallest Training value, positive ones too. With a smallest value of 1, 0.5 came out the same as 1.

**5. "The model's other Predictors held as they are." Reread.**
- Where: `eda_helper/report_explore_cards.py`, same sentence as stop 1.
- What confused me: if the model also reads an interaction made from `amount`, is that held still while `amount` moves? From the code (`_straightened_json`) it is, so the number leaves out part of what `amount` does. The card doesn't say so.

**6. Pinning a preparation switches off the model's whole search. Reread.**
- Where: `CHANGES.md:74-75`: "Fix the choice with `preparation` in `suite.pin`". Also `copilot/20-the-guided-search.md:44` (R9): "If asked for it, pin it for those models".
- Expected: only this choice is fixed. A pinned model in fact skips the search and takes the plain fit's choice for everything else. That is in R2 and the `suite.pin` docstring, not where I'm told to pin.

**7. The guide still says only the Predictor list needs an interval. Reread, a contradiction.**
- Where: `docs/guide/guided-search.md:99`: "In every stage but the Predictor list's, the smaller estimate wins even when the intervals overlap."
- Lines 162-173 now give preparation the interval rule too. Line 92 has the same problem: "The Predictor list is the exception", though each model now also chooses its own preparation.

**8. The run log's explanation of `straightened`. Reread three times.**
- Where: `eda_helper/run_log/actions.py:232-234`: "centers with no value are learned on Training rows, straightened names each number column read through a power first, such as a log, and one with no value is learned there too, and for joined categories ..."
- What confused me: I first read "straightened names" as a noun. "One with no value" (a column? a power?) and "there" have no clear referent. It needs separate sentences and code marks round the setting names.

**9. "Straightened" itself. Reread.**
- Where: first met at `CHANGES.md:69`: "Models can straighten a skewed column first."
- Expected: a line gets straightened, not a column. No text says in plain words that the long tail is drawn in. The Replay script's comment does ("which draws in its long tail"), and that phrase made it click.

**10. The Proposal for a straightened pair. Reread.**
- Where: `eda_helper/interactions.py:1159`: "used centered product with load, staff (load and staff straightened first, by a power such as a log) and lowered mean absolute miss by 2.621".
- What I couldn't work out: which power I'm accepting (λ is not in the sentence), or whether this beat the raw product. Both forms can be offered, and nothing says whether to accept one or both.
- The names differ only by a word and a code: `load_staff_product_1dd75d4f0897` and `load_staff_product_straightened_d58bbd804f73`. The winning card held both.

**11. The rule is said twice. Reread.**
- Where: `eda_helper/search.py:93`, printed after each reason in the Report and on each card. It is one long sentence with two brackets, and it repeats definitions given in the caption and in the reason just before it.

**12. "Then each model that it can change chooses its own preparation". Reread.**
- Where: `docs/guide/guided-search.md:162`. "It" comes before the thing it stands for. The caption's "Only a model it can change, and that reads a skewed column, compares them" has the same problem.

**13. The refusal for a model that can't take it. A moment.**
- Text: `suite.pin.random_forest.preparation: choose one of "standard". Found "normalized".`
- "One of" a single choice. It doesn't say that a forest has no such choice, or which seven models do.

**14. Copilot R9 points at R6. A moment.**
- Where: `copilot/20-the-guided-search.md:44`: "the search gives it only where R6's interval shows it better."
- R6 also says that if two can't be compared, the smaller loss wins. For preparation, `standard` stays. A reader following R6 would explain that case wrongly.

**15. Copilot `"gate"`. A moment.**
- Where: `copilot/20-the-guided-search.md:38`: "the Target gate alone, which only warns". The worked pattern in the same file still has the person say "the search stopped for returned; search it anyway."

## Sentences that claim more than their numbers show

- `docs/guide/guided-search.md:171-172`: "On our made-up data, taking the smaller loss without an interval made ordinary straight-line Targets worse". No size. The ticket has one: about 0.16 to 0.17% worse, with an interval that nearly reaches 0.
- `docs/guide/guided-search.md:171`: "A tree has no such stage, since it splits a column at the same rows either way." Too certain. The ticket measured small changes in a random forest's predictions (0.01 to 0.08 of their spread). The Report caption repeats it: "a tree splits a column at the same rows either way."
- `CHANGES.md:70`: "A straight line fits such a column badly." Not always. In my "line" run the column was skewed and `standard` won easily (loss 0.6474 against 1.145). "Can fit" would be true.
- The Model card: "the prediction changes by 6.378 on average". This is an effect with no interval. It says "prediction", so it isn't causal, but nothing warns that it is not what would happen if you changed `amount`.

## What read well

- The reason sentences give both losses, the difference and its interval: "1.701 lower on these rows, 0.6579 against 2.359 ... from 1.511 to 1.81, wholly above 0. So the search took it."
- The "kept standard" sentence gives both losses too.
- Giving the effect between the quartiles, in the column's own units, was the most useful line on the card once I knew the unit.

## The three costliest stops

1. **Stop 1:** the card's effect has no unit for a yes/no Target. I would have quoted it wrongly.
2. **Stop 2:** "standard" and "normalized" mean something else to anyone who has met z-scores or min-max scaling.
3. **Stop 3:** the formula says it can be worked by hand, but the card doesn't say how to apply λ.
