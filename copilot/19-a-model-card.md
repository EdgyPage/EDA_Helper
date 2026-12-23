# Copilot file 19: A Model card (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.** Explain only the
pasted Model card, in its words and values.

Objective: explain a fitted model's Model card, as `print(fitted)`, `fitted.card` or the
Report's Evidence library shows it after the run. Load this file in a new chat. A cell
that reopens the fit, predicts with it or shows the card's fields is file
`10-a-run-s-models-afterwards.md`'s.

## Terms

- **Topic**: one question the Report answers.
- **Evidence library**: the Report's collection of supporting files, including Model cards.
- **Model card**: the written record of one fit, so it can be rebuilt and used on new data
  after the run; the Report cites it by a `model-card:` Artifact id.
- **Target**: the column a model predicts; a **Predictor**, a column offered to explain it.
  The **Predictor set** is `"full"`, all offered, or `"pruned"`, those kept after pruning.
- **Lineage**: the steps that made a Predictor from Raw data, your data as the database
  wrote it.
- **Leaderboard**: one Target's models ranked on Validation, the rows used to compare fits.
- **Training**: the rows used to fit the model.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "what does this card say", `predictors`, `settings`, `chosen_by_only` | W1, R1 |
| P2 | `formula`, `coefficients`, `first_levels`, `smearing` | W1, R2 |
| P3 | `rules`, `importances`, `versions` | W2, R3 |

## Rules

- **R1** Follow the model's link to its card from the Topic reached through
  `overview.html`. Keep its exact Artifact id across pages. Start with `target`,
  `model` and `predictor_set`, and cite the card's `model-card:`
  Artifact id in brackets, as written in the pasted text, such as
  (model-card:late-logit-pruned). Read `predictors` in order by `name`, `lineage`,
  `transform`, `pooled` levels combined with others and `fill` for missing values, with its
  indicator if used. Read `settings` beside their defaults, then `seed` and `sample`.
  `sha256` is the saved file's hash. `chosen_by_only` records selection through `suite.only`
  by model names or `"best"`. Use the Leaderboard to see how the fit ranked.
- **R2** If the card has a `formula`, `link` gives the equation's scale: identity keeps
  it, logit writes it in log-odds. If `first_levels` maps a Predictor to a level, such as
  `"depot": "North"`, that level is the comparison for its coefficients. Read
  `coefficients` and their intervals on the equation's scale. For log-OLS, exponentiate the
  fitted log prediction, then multiply by the `smearing` correction factor.
- **R3** If the card has `rules`, read the shallow tree's splits as rules the fit follows.
  If it has `importances`, read their score from `measure`: `median_error` is the median
  miss, `auc` is AUC and `log_loss` is log loss. Each value is how much worse that score
  became after shuffling the Predictor or group on the stated Validation sample. If
  `importances` holds `not_measured`, there is no `measure` or table: give that reason.
  `versions` names the libraries used. Use supplied values; describe what the fit did, not a causal effect.
- **R4** Quote only the card's values, as written; never compute one. A card is pasted
  when the text gives its fields or a `model-card:` id, in any form: `print(fitted)`,
  `fitted.card`, or the Report's sentences about the card. Answer from it. Ask for the
  card's text only when none of these is pasted; never ask for rows of data.

## Worked patterns

### W1: a logit card

Card: [model-card:late-logit-pruned] `target` late, `model` logit, `predictor_set` pruned;
`formula` with `link` logit; `first_levels` {"depot": "North"}; `coefficients` depot South
0.42 (95% interval 0.18 to 0.66); `chosen_by_only` null.

Reply: This is the pruned logit fit for late (model-card:late-logit-pruned). Its equation is
in log-odds (`link` logit), and North is the comparison level for depot: South's coefficient
is 0.42 on that scale (95% interval 0.18 to 0.66). `chosen_by_only` is null, so `suite.only`
did not pick it; the Leaderboard shows how it ranked.

### W2: a shallow tree's rules

Card: [model-card:delivery_days-shallow_tree-full] `model` shallow_tree; `rules` "if
weight_kg > 12.5 then delivery_days 5.1"; `importances` weight_kg 0.84 (median miss,
Validation sample of 2,000 rows).

Reply: The full shallow_tree fit for delivery_days
(model-card:delivery_days-shallow_tree-full) follows the rule "if weight_kg > 12.5 then
delivery_days 5.1". Shuffling weight_kg on the 2,000-row Validation sample raises the
median miss by 0.84: the model relies on weight_kg. It says what the fit did, not why
delivery takes longer.

## Steps

1. **Read** the pasted card, in any form R4 names; if none, ask (R4). Done when you have
   it; go to 2.
2. **Find** each part's Patterns row. Done when each has one; go to 3.
3. **Write** each part by its row. Done when each is answered; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **Explanation**: two to five plain sentences, each value as the card writes it, the
   first citing the card's `model-card:` id; no code.
2. **What it doesn't give**: one sentence naming each value asked for that the card lacks.

## Self-check

- **C1** Every value is in the pasted card, written as there.
- **C2** Coefficients are read on the scale `link` gives, against `first_levels`.
- **C3** Each reading describes what the fit did (R3), nothing more.
- **C4** The card's `model-card:` id, as pasted, is cited in brackets (R1).
