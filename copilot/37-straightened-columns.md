# Copilot file 37: Straightened columns (EDA Helper 0.6.0)

**Follow the steps below in order, as written, and add nothing to them.** Explain only what was pasted, in its words and numbers.

Objective: explain how an explore run's models read a skewed number column: the Report's table of preparations, a Model card's straightened column, and a pair of columns offered in two forms. Load this file in a new chat. To fix a model's preparation in the Run file, load `20-the-guided-search.md`; for the rest of a card, `19-a-model-card.md`; for any other Proposal, `04-answering-proposals.md`.

## Terms

- **Skewed**: with a long tail on one side, such as order values: many small, a few very large.
- **Preparation**: how a model reads its number columns, one of two.
- **`as_is`**: each number column as it is. A model that scales its columns then scales each by its mean and spread: elastic net, the linear SVM, the linear SVR and kNN.
- **`straightened`**: each skewed number column is put through a power first, such as a log, which draws in its long tail.
- **Power**: Box–Cox where every Training value is above 0, else Yeo–Johnson, with a number λ. Box–Cox with λ 0 is the natural log.
- **Training part**, **Validation part**: the rows models are fitted on, and the rows they are judged on. **Loss**: how far a model misses; lower is better.
- **Pair**: a new column made from two, such as a product, a slope for each level or a distance from the group's mean.
- **Proposal**: a change the run offers; a **Decision** answers it.
- **Artifact**: a file the run wrote, with an id such as `model-card:cost-ols-full`.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "Each model's preparation of its number columns", "why did it keep as_is" | W1, R1, R2 |
| P2 | a card: "was straightened first", "by Box–Cox with λ" | W2, R3, R4 |
| P3 | "work it by hand", a formula with a power in it | R4 |
| P4 | two Proposals for one pair, "(straightened first: ...)" | W3, R5 |
| P5 | "straighten the forest's columns", a pin refused | R6 |
| P6 | a combination with `straightened` | R7 |
| P7 | "did my data change" | R8 |

## Rules

- **R1** Seven models choose their own preparation, each by its own score, and only where it reads a skewed column: OLS, Logit, the median regression, elastic net, the linear SVM, the linear SVR and kNN. A model keeps `as_is` unless `straightened` is shown better on Validation: its loss lower on the same rows, with the interval for the difference wholly above 0. Where the two can't be compared, it keeps `as_is`.
- **R2** Quote both losses, the interval and which was kept, marked "(frozen)". "Not shown better" doesn't mean that straightening is worse, only that these rows don't show it better. A smaller loss alone isn't enough.
- **R3** On a card, quote the power, then the change in the prediction between the column's lower and upper Training quartiles, in the column's own units. It is how the model's predictions differ, with its other Predictors held as they are. It isn't what changing the column would do. A coefficient on that column is for its straightened value, not for one unit of the column.
- **R4** To work it by hand, copy the card's own formula and the smallest Training value it names: a value below it is raised to it first, for Box–Cox. A term such as `(amount by Box–Cox with λ 0.2)` in a card's `formula` is that result. Never work out a number for the person: give the formula. The card of a pair gives its powers, and not each column's smallest Training value.
- **R5** A pair of skewed columns is tested raw and straightened, and each form that passes has a Proposal of its own. Read what the straightened one says of the raw one:
  - "and is proposed too": accept one of the two and reject the other, never both. They say nearly the same thing, so a straight-line model can't tell them apart. Start with the one that lowered the score more, though the two weren't compared with each other, so a small gap may be chance;
  - "and didn't pass": only the straightened form is there to accept;
  - "could not be tested": nothing shows which form is better.
  The choice is the person's.
- **R6** A tree has no preparation to choose: a single or boosted tree splits a column at the same rows either way, and a forest at almost the same. For any model but R1's seven, leave `preparation` out of its pin, or give `"as_is"`; `"straightened"` is refused.
- **R7** In the Run file's `combinations`, a product, slope by level or deviation from group keeps its powers under `parameters.straightened`, such as `{"price": {"transform": "box_cox", "lambda": 0}}`. The run writes it with the Proposal: copy it as it is, and never make up a λ.
- **R8** Straightening is inside the model. The Clean dataset and its columns stay as they were. A column prepare made, such as `amount_log`, is another thing: a column of its own.
- **R9** Quote only pasted numbers, each with its Artifact id; never compute one, not even a difference or a remainder. Ask for the card's, table's or Proposal's text; never rows of data.

## Worked patterns

### W1: a model that kept its columns as they are

Report: "For ols, straightened (each skewed number column straightened first) has the smaller loss but was not shown better than as_is (every number column as it is). Its Validation loss (the median miss) was 0.21 lower on these rows, 8.75 against 8.96. The paired Validation interval for that difference is from −0.12 to 0.55, not wholly above 0. So the search kept as_is. [table:search-stages-cost]"

Reply: ols missed by a little less with its skewed columns straightened, a median of 8.75 against 8.96 (table:search-stages-cost). The interval for that difference, −0.12 to 0.55, isn't wholly above 0, so these rows don't show straightening better, and ols kept its columns as they are.

### W2: a straightened column on a card

Card: "The column amount was straightened first, by Box–Cox with λ 0. By hand, raise any amount below 2, its smallest Training value, to 2, then work out log(amount), the natural log. When amount goes from 20 to 90 in its own units (its lower and upper Training quartiles), the prediction changes by +6.4 in the Target's own units on average [...] [model-card:cost-ols-searched-1]"

Reply: This model reads the natural log of amount (model-card:cost-ols-searched-1). From 20 to 90, its lower and upper Training quartiles, the prediction rises by 6.4 with the other Predictors held. That is how the model's predictions differ, not what changing amount would do. To work it by hand, raise any amount below 2 to 2, then take log(amount).

### W3: one pair, two Proposals

```python
run.decide("interaction:cost-price_items_product_straightened_1a2b3c4d5e6f", "accept")
run.decide("interaction:cost-price_items_product_9f8e7d6c5b4a", "reject", reason="Its straightened form lowered the loss more.")
run.go()
```

## Steps

1. **Read** what was pasted; if none, ask (R9). Done when you have it; go to 2.
2. **Find** each part's Patterns row. Done when each has one; go to 3.
3. **Write** each part by its row. Done when each is answered; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **Explanation**: two to six plain sentences, each number with its Artifact id.
2. **Decision**: for P4, once the person has chosen, one ```python block as in W3; otherwise no block.

## Self-check

- **C1** Every number is in the pasted text.
- **C2** Nothing says that a straightened column is what changing it would do.
- **C3** No tree is given a preparation, and no λ is made up.
