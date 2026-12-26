# Copilot file 26: What explore left out (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.** Explain only the
pasted Report, in its words and numbers.

Objective: explain what an explore run's Report says it left out (a search that stopped, a
model with no rank, a Predictor the chosen model doesn't read), and how few Predictors do
about as well as its best model. Load this file in a new chat. To change the search, load
`20-the-guided-search.md`; for the rest of the Report, `05-reading-a-report.md`;
for rows of the run's log, `28-the-run-log.md`.

## Terms

- **Artifact**: a file the run wrote, with an id such as `table:size-groups-late`; the Report
  cites it in brackets. The ids below leave off the Target's name.
- **Target**: a column explore explains. **Predictor**: a column offered to explain it.
- **Validation part**: the rows models are judged on. **Confirmation part**: rows set aside,
  for a final check.
- **Baseline**: the model that reads no Predictor. **Plain fit**: a model fitted with the run's
  own settings, no search.
- **Loss**: how far a model misses; lower is better.
- **Guided search**: explore's tries of ways to prepare and fit each model. It works in
  **rounds**, which only take things out. `suite.rounds` in the Run file (`run.json`) sets how
  much: at `"one"`, the default, it checks each Target, then drops models. File 20 has all four
  values.
- **Target gate**: the check made on a Target before its search. It asks whether two simple
  models beat the baseline on Validation by more than they do on shuffled data.
- **Pin**: a choice fixed for one model in the Run file's `suite.pin`, so the search leaves it.
- **Predictor record**: the run's table of every Predictor offered for a Target, with what it
  found of each.
- **Chosen model**: the Target's best ranked model; the Predictor record says what it reads. A
  **near-copy** is a Predictor so closely linked to another that it repeats it.
- **Size group**: the models that read 1-2, 3-4, 5-8, 9-16 or 17+ Predictors.

## The parts

- `profile:target-gate`: the Target gate's scores and its p-value, which counts the real result
  with the shuffles: (shuffles that did as well + 1) / (all shuffles + 1).
- `profile:ruled-out`: "What explore left out", with each model against the baseline.
- `table:predictor-record`: every Predictor offered, a row each, with its class and why.
- `table:size-groups`: the best model of each size group, against the best overall.
- `table:smallest-lists`: each model's smallest list.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "the search stopped", "does nothing predict it" | W1, R1, R2 |
| P2 | "dropped", "a score but no rank" | R3 |
| P3 | "why was kNN refused" | R4 |
| P4 | noise, redundant, interaction-only, uncertain, "why isn't X in the model" | W2, R5, R6 |
| P5 | "fewer Predictors", "a simpler model", a size group | W3, R7 |
| P6 | "the smallest list" | R8 |
| P7 | the leaderboard's "size group" or "best model with fewer Predictors" column | R10 |

## Rules

- **R1** The Target gate stops a Target's search where neither simple model shows clear
  evidence and no plain fit is shown to beat the baseline. Quote the scores and p. Each plain
  fit is still made and scored, as is any model a pin names.
- **R2** A stop doesn't mean that nothing predicts the Target: the gate can miss a weak
  relation, or one only a pair of Predictors shows. To search anyway, set `suite.rounds` to
  `"off"`, which skips the check for every Target.
- **R3** A model is dropped where its gain over the baseline isn't shown: the whole interval
  must be above 0. This interval is a gain, so above 0 is better (R7's is the other way round).
  It ran and keeps its score, with no rank. `suite.rounds` at `"gate"` or `"off"` drops no
  model this way.
- **R4** kNN (`knn`) has a check of its own: where its nearest rows predict Validation no
  better than on shuffled data, it has a score and no rank. To rank it, add `"knn": {}` to
  `suite.pin`, a pin that names no choice: kNN skips its search and takes its plain fit's
  choices. `suite.rounds` at `"off"` skips the check too.
- **R5** Give each Predictor's class as the Predictor record does, with its reason:
  - **noise**: no relation was found, which doesn't mean there is none;
  - **redundant**: related to the Target on its own, but a near-copy of a Predictor the chosen
    model reads, which the row names;
  - **interaction-only**: a relation was shown only together with the partner the row names;
  - **uncertain**: anything else, such as evidence that is missing.
- **R6** Asked if a Predictor matters, or can be dropped from the data, give its class and
  reason. Never turn a class into "it doesn't matter": the choice is the person's.
- **R7** For fewer Predictors, quote each size group's best model, how many Predictors it
  reads, its loss minus the best model's and the interval. This interval is a loss, so above 0
  is worse (R3's is the other way round); one holding 0 means it wasn't shown worse. Quote the
  row's last cell, which says so in words.
- **R8** A model's smallest list is its shortest whose loss is within one standard error (how
  far a score tends to move by chance) of its best list's. The run never picks it: some do
  worse on new rows. To have it, copy into `suite.pin` (file 20) the last cell of the model's
  row in `table:smallest-lists`, under "to have the smallest list, in suite.pin". It is a pin,
  such as `"ols": {"predictors": "grid", "fills": "median"}`.
- **R9** Quote only the Report's numbers, each with its Artifact id; never compute one. Say
  which number asked for the text lacks. Ask for the Report's sentences and ids; never rows.
- **R10** On the leaderboard (`table:leaderboard`), "Predictors" counts those the row's model
  reads, and "size group" is the group that count falls in. "best model with fewer Predictors"
  names the best ranked model of any kind that reads fewer than this row's, with its score
  beside it. It can be another kind of model and score better or worse: compare the two scores.
  "none used fewer" means no ranked model did. The rows stay in order of score.

## Worked patterns

### W1: a search that stopped

Report: "The search stopped for returned. The Brier score on Validation (lower is better) was
0.2104 for the baseline, 0.2111 for the linear fit and 0.2150 for the nearest-neighbour fit.
Of 99 shuffles, 41 did at least as well (p = 0.420). [profile:target-gate-returned]"

Reply: Two simple models showed no clear evidence of predicting returned: the baseline's Brier
score was 0.2104, the linear fit's 0.2111 and the nearest-neighbour fit's 0.2150, and 41 of 99
shuffles did at least as well (p = 0.420) (profile:target-gate-returned). A weak relation could
still be there. The plain fits are there to read. To search anyway, set `suite.rounds` to "off".

### W2: a Predictor left out

Report: "gross_kg | leaves it out | redundant | net_kg | the chosen list holds a near-copy of
it, net_kg: Pearson r = 0.991. [table:predictor-record-cost]"

Reply: gross_kg is redundant: the chosen model reads its near-copy, net_kg (Pearson r = 0.991)
(table:predictor-record-cost). It isn't that gross_kg has no link to cost.

### W3: a smaller model

Report: "3-4 | ols (pruned) | 4 | 0.2 | −0.1 | 0.5 | not shown worse on these rows.
[table:size-groups-cost]"

Reply: ols (pruned) reads 4 Predictors, and its loss is 0.2 above the best model's (interval
−0.1 to 0.5), "not shown worse on these rows" (table:size-groups-cost). The Report picks
nothing by size; that choice is yours.

## Steps

1. **Read.** Goal: the Report's text. Read what was pasted; if none, ask (R9). Done when you
   have it; go to 2.
2. **Find.** Goal: a pattern per part. Match each part to a Patterns row. Done when each has
   one; go to 3.
3. **Write.** Goal: the explanation. Write each part by its row. Done when each is answered; go
   to 4.
4. **Check.** Goal: an honest explanation. Check each Self-check line; fix any that fails. Done
   when all hold; go to 5.
5. **Reply.** Goal: the answer sent. Reply as Output says. Done when sent.

## Output

1. **Explanation**: two to six plain sentences, each number with its Artifact id; no block.
2. **Next**: for a change to the search, the key and value, and file 20 to write it.

## Self-check

- **C1** Every number is in the pasted text, with its Artifact id.
- **C2** No stop and no class is read as "there is no relation".
- **C3** Nothing says that the run picked a smaller model or a smallest list.
