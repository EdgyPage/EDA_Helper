Beginner read of ticket 41: the user-visible text is `copilot/08-choosing-models.md`, which is new. I did not read `tools/copilot_tasks/08-choosing-models.toml` as user text, because it is dev-only. The ticket changes no docstring, printout, refusal, Report sentence or guide entry. I checked the file's model names, tiers, settings, defaults and ranges against `rules.json` and `suite_models.MODELS`, and its warning and refusal wording against `run_file.py`, `run_plan.py` and `missing_data.py`. They all match. The stops below are about meaning, not wrong strings.

Path: copilot/08-choosing-models.md

## Stops

1. **L17:** "**always run**: for each Target its type allows."
   - I expected a full clause. I had to work out that "its" means the model, so it reads "runs for every Target whose type the model takes".
   - Held me: a reread.

2. **L18–19:** "**proposed**: once a **Decision** (the person's answer) accepts the **Proposal** ... that offers it."
   - Later, R2 and R3 let me name a proposed model such as `random_forest` in `suite.add` or in a `suite.only` list. The file never says whether that fits it without any Decision.
   - The code does fit it: `steps_explore` writes "Named in the Run file's suite.add, so it is fitted already and isn't proposed".
   - Held me: stuck until I read the code.

3. **L21:** "**Leaderboard**: every model explore compared for a Target, best first."
   - Best by what? I looked it up in CONTEXT.md, which says "best first on the Validation part". That counts as a stop.
   - Held me: a moment.

4. **L30:** "`name = default (least to most)`"
   - "least to most" read like a sort order. L41–42 ("range ... `iterations = 100 (20 to 1,000)`") cleared it up.
   - Held me: a moment.

5. **L37–39:** `naive_bayes`, `lda`, `qda`, `knn`, `linear_svm`, `approximate_kernel_svm`
   - The title says "Choosing models", so I expected some help choosing. The file teaches only the syntax. Nothing says what these models are for, or that the Model library page's "what it is for" column answers that.
   - L16 ("A model's family is its kind") also doesn't say which family each model is in, yet "best of each family" (R6) depends on it.
   - Held me: a reread.

6. **L41:** "In brackets, a model's settings; others have none."
   - The settings are shown in parentheses, which I would not call brackets.
   - Held me: a moment.

7. **L46:** the table heading "Copy", with cells like "W1, R1, R2".
   - It means "follow these", not "copy these".
   - Held me: a moment.

8. **L54–55 (P7, P8):** `suite.only leaves "<model>" out of this run` and `"<model>" runs only where suite.add or suite.only names it`
   - Neither Pattern row says these warnings come from `suite.settings`, a setting given to a model the run won't fit. I only worked that out from R11's "keep its settings / take its settings out".
   - The real message starts `suite.settings.<model>: ...`. Quoting that prefix would make it clear.
   - Held me: a reread.

9. **L73–75 (R4):** "...and beside them `sample_rows`, the most Training rows a sampled model reads (200,000)."
   - "beside them" means at the same level as the model names, not inside one. The example `{"random_forest": {"trees": 300}}` doesn't show it.
   - "a sampled model": which models are sampled? Not said.
   - C2 at L174 ("Each setting is one the page lists for its model") would wrongly flag a valid `sample_rows`, since the page lists it under no model.
   - Held me: a reread.

10. **L77–79 (R6):** "For each Target, it fits the baseline and the best of each family in the top `suite.leaderboard` slots."
    - I read `suite.leaderboard` as the value in the Run file I'm editing. W2 (L136) encourages that reading: it sets `"only": "best"` and `"leaderboard": 15` together, for "list 15 models".
    - The code (`run_plan.best_of_latest_run`, "as that run set them") and the ticket ("the earlier run's top 10") both use the earlier run's own leaderboard size. The text doesn't say so, and I couldn't settle it from the file.
    - Held me: stuck.

11. **L80–81 (R7):** "10 by default, 5 to 50 read well."
    - Does a value outside 5–50 warn or refuse? It warns, under P9's wording (`leaderboard_outside`), but R7 never connects to P9 or R13.
    - Held me: a moment.

12. **L87–89 (R9):** two problems in this rule.
    - It says "the model gets a missing indicator beside each filled Predictor". `missing_data.Fill` gives no indicator for a `"missing_level"` fill, so "each" overstates it.
    - It says "Unfilled, a category keeps missing as a level". Then what does writing `"missing_level"` change? W3 (L142–143, L148) writes it for `site` to "keep a missing site as its own level", which is what happens with no fill at all. I couldn't work out why anyone would write it.
    - "rows missing a number are left out": left out of what? Each model's Training rows? Not said.
    - Held me: stuck.

13. **L90–91 (R10):** "For a refusal starting "The Run file fills": ..."
    - No Patterns row points to it. P6 matches the person's words, not the refusal, and Step 2 says "Find each part's Patterns row". So a pasted refusal finds no row.
    - The third fill refusal, "has no value on any Training row", isn't covered.
    - Held me: a reread.

14. **L97 (R12):** "as R11, but name it by R3."
    - I had to jump back to R11 and then R3. Read literally, R11 says "add it to the `suite.only` list", which is wrong when `suite.only` is null, so "by R3" has to override half of it.
    - Held me: a reread.

15. **L98–100 (R13):** "write a value from least to most: the most for "as high as it goes"..."
    - "a value from least to most" reads like writing a span. It means a value inside the range.
    - Held me: a reread.

16. **L102–103 (R15):** "...or offer fewer Predictors."
    - P11's Section column says `suite` only. Fewer Predictors is an `objective` edit, and this file gives no shape for one.
    - R16 (L104–106) and P12 also send me to `objective.targets` without showing its shape.
    - Held me: a moment.

17. **L114–115 (A3):** reruns from the models step are listed for `only`, `settings` and `leaderboard`.
    - What does a change to `columns.fills` rerun? It isn't said, yet the file teaches fills.
    - Held me: a moment.

18. **Routing (outside the diff, but this is how a user reaches the file).** `copilot/00-start-here.md` L9 still says "one of the eight files", and its Index (L38–46) has no row for 08.
    - Its R1 (L51), "A refusal ... 07, whatever it names", sends the `"best"` refusal (P12) and the fill refusal (R10) to 07, not 08.
    - A user following 00 today never loads 08. Ticket 45 owns 00, so I'm noting this for it.
    - Held me: a reread.

## Sentences that claim more than their numbers show

No Report or Statistics guide sentence changed. In the Copilot file, two borderline ones:
- **L132:** "refit the winners of my last explore run" and **L51:** "the best of each family". Both present "best" as settled. The leaderboard ranks on one Validation score with intervals and marks ties with the winner (CONTEXT.md, Leaderboard). Nothing here hints that "best" may be a tie.
- **L80–81:** "5 to 50 read well" is a judgement stated as fact. The Toolbox's own warning gives the reason: fewer rows can hide a family behind the winner, and more make a long table.

## The three costliest stops

1. **R6 / W2 (L77–79, L136):** whose `suite.leaderboard` decides "best"'s top slots. As written it reads as this Run file's value. The code and the ticket use the earlier run's.
2. **R9 / W3 (L87–89, L142–148):** `"missing_level"` seems to change nothing for an unfilled category. "each filled Predictor" gets an indicator, but a category fill doesn't.
3. **Tier "proposed" vs R2/R3 (L18–19, L66–69):** whether naming a proposed model in `suite.add` or `suite.only` fits it without its Proposal's Decision. Only the code answers that.
