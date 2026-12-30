# Copilot file 19: A Model card (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.** Explain only the pasted Model card, in its words and values.

Objective: explain a fitted model's Model card, as `print(fitted)`, `fitted.card` or the Report's Evidence library shows it. Load this file in a new chat. A cell that reopens the fit, predicts with it or shows the card's fields is file 10's.

## Terms

- **Topic**: one question the Report answers.
- **Evidence library**: the Report's collection of supporting files, including Model cards.
- **Model card**: the written record of one fit, so it can be rebuilt and used on new data after the run; the Report cites it by a `model-card:` Artifact id.
- **Target**: the column a model predicts; a **Predictor**, a column offered to explain it. The **Predictor set** names the list of Predictors the fit read: `"full"`, all offered, `"pruned"`, those kept after pruning, or another the search tried (file 20 defines them).
- **Lineage**: the steps that made a Predictor from Raw data, your data as the database wrote it.
- **Leaderboard**: one Target's models ranked on Validation, the rows used to compare fits.
- **Training**: the rows used to fit the model.

## Words

Never write (split by a hyphen), even where the person does: signif-icant (give the interval), aver-age, pro-ves, no eff-ect, no differ-ence, cau-se, dri-ves, imp-act, eff-ect of, eff-ect on ("relies on").

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "what does this card say", `predictors`, `settings`, `chosen_by_only` | W1, R1 |
| P2 | `formula`, `coefficients`, `first_levels`, `smearing` | W1, R2 |
| P3 | `rules`, `importances`, `versions` | W2, R3 |
| P4 | "importance was not measured" | W3, R5 |
| P5 | "without converging", "is this model wrong" | W4, R6 |
| P6 | a `knn` card: "intrinsic dimension", "relative contrast" | R7 |
| P7 | an `approximate_kernel_svm` card: its rows, kernel columns, iterations | R8 |

## Rules

- **R1** Follow the model's link to its card from the Topic reached through `overview.html`. Start with `target`, `model` and `predictor_set`, and cite the card's id in brackets, as pasted. Read `predictors` in order by `name`, `lineage`, `transform`, `pooled` levels combined with others and `fill` for missing values, with its indicator if used. Read `settings` beside their defaults, then `seed` and `sample`. `sha256` is the saved file's hash, `weight_files` its weights files' (file 36); `weights`, the rows' own. `chosen_by_only` records selection through `suite.only` by model names or `"best"`. Use the Leaderboard to see how the fit ranked.
- **R2** If the card has a `formula`, `link` gives the equation's scale: identity keeps it, logit writes it in log-odds. If `first_levels` maps a Predictor to a level, such as `"depot": "North"`, that level is the comparison for its coefficients. Read `coefficients` and their intervals on the equation's scale. For log-OLS, exponentiate the fitted log prediction, then multiply by the `smearing` correction factor.
- **R3** If the card has `rules`, read the shallow tree's splits as rules the fit follows. If it has `importances`, read their score from `measure`: `median_error` (the median miss), `auc` or `log_loss`. Each value is how much worse that score became after shuffling the Predictor or group on the stated Validation sample. `versions` names the fit's software (file 36). Describe what the fit did, not a causal effect.
- **R4** Quote only the card's values, as written; never compute one. A card is pasted when the text gives its fields or a `model-card:` id, in any form, the Report's sentences about the card included. Answer from it. Ask for the card's text only when none is pasted, and never for rows of data.
- **R5** If `importances` holds `not_measured`, or the card says that importance was not measured, there is no table: give the card's reason. It doesn't mean that the Predictors matter little. Where the fit ranks below the top slots (the rows a Leaderboard shows) and the search didn't need its importance, raise `suite.leaderboard` in the Run file and run explore again. Where the model wasn't shown to beat the baseline (the model that reads no Predictor), set `suite.rounds` to `"gate"` or `"off"` instead: a longer Leaderboard alone doesn't help.
- **R6** "stopped ... without converging": a fit converges when more iterations would barely change it, so this one could still have changed. Quote which fits stopped, and whether each reached its limit or its solver stopped it earlier, which a higher limit wouldn't mend. Its scores measure the model as fitted: compare them with other models'. Its coefficients are less settled: compare them with a converged model's before a conclusion rests on them.
- **R7** A `knn` card says what space the model reads: its columns as they are, or a few principal components (combined scores worked out from its columns) in place of them. The intrinsic dimension estimates how many separate directions the rows spread in. The relative contrast is how much farther the farthest row is than the nearest, in nearest distances: at 1, twice as far; near 0, every row is about equally far. Neither is good or bad by itself, nor a reason to leave the model out: its Validation score says how well it predicts.
- **R8** An `approximate_kernel_svm` card for classes gives the rows the fit used, its kernel columns (each compares a row with one sampled row) and the solver's iterations in each calibration fold (a fit on two thirds of the rows; the rest turn its scores into probabilities). Where it says that a limit on the columns applied, quote its reason: fewer columns can help the solver converge.
- **R9** `straightened`, `preparation_choice`: file 37. Its scripts: 34, 35.

## Worked patterns

### W1: a logit card

Card: [model-card:late-logit-pruned] `target` late, `model` logit, `predictor_set` pruned; `formula` with `link` logit; `first_levels` {"depot": "North"}; `coefficients` depot South 0.42 (95% interval 0.18 to 0.66); `chosen_by_only` null.

Reply: This is the pruned logit fit for late (model-card:late-logit-pruned). Its equation is in log-odds (`link` logit), and North is the comparison level for depot: South's coefficient is 0.42 on that scale (95% interval 0.18 to 0.66). `chosen_by_only` is null, so `suite.only` did not pick it; the Leaderboard shows how it ranked.

### W2: a shallow tree's rules

Card: [model-card:delivery_days-shallow_tree-full] `model` shallow_tree; `rules` "if weight_kg > 12.5 then delivery_days 5.1"; `importances` weight_kg 0.84 (median miss, Validation sample of 2,000 rows).

Reply: The full shallow_tree fit for delivery_days (model-card:delivery_days-shallow_tree-full) follows the rule "if weight_kg > 12.5 then delivery_days 5.1". Shuffling weight_kg on the 2,000-row Validation sample raises the median miss by 0.84, so this fit used weight_kg. It says what the fit did, not why delivery takes longer.

### W3: importance not measured

Card: [model-card:cost-log_ols-full] "This fit ranks below the top 10 slots on every leaderboard of cost, and the search didn't need its importance. Permutation importance was not measured for this card."

Reply: This card doesn't say which Predictors the model relies on: its importance was not measured, since the fit ranks below the top 10 slots on every leaderboard of cost and the search didn't need it (model-card:cost-log_ols-full). To measure it, raise `suite.leaderboard` and run explore again.

### W4: a fit that didn't converge

Card: [model-card:cost-linear_svr-full] "The final fit stopped at the limit of 1,000,000 iterations without converging."

Reply: The final fit reached its limit of 1,000,000 iterations without converging, so more of them could still have changed it (model-card:cost-linear_svr-full). Compare its scores with other models'. Its coefficients are less settled: compare them with those of a model that converged first.

## Steps

1. **Read** the pasted card, in any form; if none, ask (R4). Done when you have it; go to 2.
2. **Find** each part's Patterns row. Done when each has one; go to 3.
3. **Write** each part by its row. Done when each is answered; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **Explanation**: two to five plain sentences, each value as the card writes it, the first citing the card's `model-card:` id; no code.
2. **What it doesn't give**: one sentence naming each value asked for that the card lacks.

## Self-check

- **C1** Every value is the pasted card's, as written.
- **C2** Coefficients are read on the scale `link` gives, against `first_levels`.
- **C3** Each reading describes what the fit did (R3), nothing more.
- **C4** The card's `model-card:` id is cited in brackets (R1).
