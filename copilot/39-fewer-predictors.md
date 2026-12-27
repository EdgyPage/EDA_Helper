# Copilot file 39: Fewer Predictors (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.** Explain only the pasted Report, in its words and numbers.

Objective: explain how few Predictors do about as well as an explore run's best model: its size groups, each model's smallest list, and the leaderboard's columns on size. Load this file in a new chat. To write the pin for a smaller list, load `20-the-guided-search.md`; for why a Predictor or a model was left out, `26-what-explore-left-out.md`.

## Terms

- **Artifact**: a file the run wrote, with an id such as `table:size-groups-late`; the Report cites it in brackets. The ids below leave off the Target's name.
- **Target**: a column explore explains. **Predictor**: a column offered to explain it.
- **Validation part**: the rows models are judged on.
- **Loss**: how far a model misses; lower is better.
- **Pin**: a choice fixed for one model in the Run file's `suite.pin`, so the search leaves it.
- **Size group**: the models that read 1-2, 3-4, 5-8, 9-16 or 17+ Predictors.

## The parts

- `table:size-groups`: the best model of each size group, against the best overall.
- `table:smallest-lists`: each model's smallest list.
- `table:leaderboard`: every ranked model, with its count of Predictors and its size group.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "fewer Predictors", "a simpler model", a size group | W1, R1 |
| P2 | "the smallest list" | R2 |
| P3 | the leaderboard's "size group" or "best model with fewer Predictors" column | R3 |

## Rules

- **R1** For fewer Predictors, quote each size group's best model, how many Predictors it reads, its loss minus the best model's and the interval. This interval is a loss, so above 0 is worse (a model's gain over the baseline, in file 26, is the other way round); one holding 0 means it wasn't shown worse. Quote the row's last cell, which says so in words.
- **R2** A model's smallest list is its shortest whose loss is within one standard error (how far a score tends to move by chance) of its best list's. The run never picks it: some do worse on new rows. To have it, copy into `suite.pin` (file 20) the last cell of the model's row in `table:smallest-lists`, under "to have the smallest list, in suite.pin". It is a pin, such as `"ols": {"predictors": "grid", "fills": "median"}`.
- **R3** On the leaderboard (`table:leaderboard`), "Predictors" counts those the row's model reads, and "size group" is the group that count falls in. "best model with fewer Predictors" names the best ranked model of any kind that reads fewer than this row's, with its score beside it. It can be another kind of model and score better or worse: compare the two scores. "none used fewer" means no ranked model did. The rows stay in order of score.
- **R4** Quote only the Report's numbers, each with its Artifact id; never compute one. Say which number asked for the text lacks. Ask for the Report's sentences and ids; never rows.

## Worked patterns

### W1: a smaller model

Report: "3-4 | ols (pruned) | 4 | 0.2 | −0.1 | 0.5 | not shown worse on these rows. [table:size-groups-cost]"

Reply: ols (pruned) reads 4 Predictors, and its loss is 0.2 above the best model's (interval −0.1 to 0.5), "not shown worse on these rows" (table:size-groups-cost). The Report picks nothing by size; that choice is yours.

## Steps

1. **Read.** Goal: the Report's text. Read what was pasted; if none, ask (R4). Done when you have it; go to 2.
2. **Find.** Goal: a pattern per part. Match each part to a Patterns row. Done when each has one; go to 3.
3. **Write.** Goal: the explanation. Write each part by its row. Done when each is answered; go to 4.
4. **Check.** Goal: an honest explanation. Check each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply.** Goal: the answer sent. Reply as Output says. Done when sent.

## Output

1. **Explanation**: two to six plain sentences, each number with its Artifact id; no block.
2. **Next**: for a pin, the key and value the Report gives, and file 20 to write it.

## Self-check

- **C1** Every number is in the pasted text, with its Artifact id.
- **C2** Nothing says that the run picked a smaller model or a smallest list.
