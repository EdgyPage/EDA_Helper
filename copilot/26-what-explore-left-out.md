# Copilot file 26: What explore left out (EDA Helper 0.6.0)

**Follow the steps below in order, as written, and add nothing to them.** Explain only the pasted Report, in its words and numbers.

Objective: explain what an explore run's Report says it left out (a model with no rank, a Predictor the chosen model doesn't read) and what it warns of its evidence and its chosen model. Load this file in a new chat. For how few Predictors do about as well as the best model, load `39-fewer-predictors.md`. To change the search, load `20-the-guided-search.md`; for the rest of the Report, `05-reading-a-report.md`; for rows of the run's log, `28-the-run-log.md`.

## Terms

- **Artifact**: a file the run wrote, with an id such as `table:predictor-record-late`; the Report cites it in brackets. The ids below leave off the Target's name.
- **Target**: a column explore explains. **Predictor**: a column offered to explain it.
- **Validation part**: the rows models are judged on. **Confirmation part**: rows set aside, for a final check.
- **Baseline**: the model that reads no Predictor. **Plain fit**: a model fitted with the run's own settings, no search.
- **Loss**: how far a model misses; lower is better.
- **Guided search**: explore's tries of ways to prepare and fit each model. It works in **rounds**, which only take things out. `suite.rounds` in the Run file (`run.json`) sets how much: at `"one"`, the default, it drops each model not shown to beat the baseline. File 20 has all four values.
- **Target gate**: the check made on a Target before its search. It asks whether two simple models beat the baseline on Validation by more than they do on shuffled data. Where they don't, the Report warns, and the search runs anyway.
- **Pin**: a choice fixed for one model in the Run file's `suite.pin`, so the search leaves it.
- **Predictor record**: the run's table of every Predictor offered for a Target, with what it found of each.
- **Chosen model**: the Target's best ranked model; the Predictor record says what it reads. A **near-copy** is a Predictor so closely linked to another that it repeats it.

## The parts

- `profile:target-gate`: the Target gate's scores and its p-value, which counts the real result with the shuffles: (shuffles that did as well + 1) / (all shuffles + 1).
- `profile:ruled-out`: "What explore left out", with each model against the baseline.
- `table:predictor-record`: every Predictor offered, a row each, with its class and why.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "the evidence was weak", "does nothing predict it" | W1, R1, R2 |
| P2 | "dropped", "a score but no rank" | R3 |
| P3 | "why was kNN refused" | R4 |
| P4 | noise, redundant, interaction-only, uncertain, "why isn't X in the model" | W2, R5, R6 |
| P5 | "don't read its chances as probabilities" | R7 |

## Rules

- **R1** The Target gate warns of weak evidence where neither simple model shows clear evidence of predicting the Target. It stops nothing: the search ran, and its models are ranked by R3. Quote the scores and p. Read any model the search found with more care, and check its score on the Confirmation part.
- **R2** Weak evidence doesn't mean that nothing predicts the Target: the gate can miss a weak relation, or one only a pair of Predictors shows. It can also be right. Setting `suite.rounds` to `"off"` skips the check for every Target, and mends nothing.
- **R3** A model is dropped where its gain over the baseline isn't shown: the whole interval must be above 0. The gain is in the mean absolute miss for a number Target, AUC for a yes/no Target and log loss for several classes; the leaderboard can rank by another measure. This interval is a gain, so above 0 is better (a size group's, in file 39, is the other way round). For a yes/no Target its level is higher than the run's, since it allows for every fit compared. For several classes, a kept model's other fits can each be left without a rank for the same reason. It ran and keeps its score, with no rank. `suite.rounds` at `"gate"` or `"off"` drops no model this way.
- **R4** kNN (`knn`) has a check of its own: where its nearest rows predict Validation no better than on shuffled data, it is left out of the scores, the ranking and the saved models, though the fit was made. A score in the Report's reason is the check's own. To rank it, add `"knn": {}` to `suite.pin`, a pin that names no choice: kNN skips its search and takes its plain fit's choices. `suite.rounds` at `"off"` skips the check too.
- **R5** Give each Predictor's class as the Predictor record does, with its reason:
  - **noise**: no relation was found, which doesn't mean there is none;
  - **redundant**: related to the Target on its own, but a near-copy of a Predictor the chosen model reads, which the row names;
  - **interaction-only**: a relation was shown only together with the partner the row names;
  - **uncertain**: anything else, such as evidence that is missing.
- **R6** Asked if a Predictor matters, or can be dropped from the data, give its class and reason. Never turn a class into "it doesn't matter": the choice is the person's.
- **R7** For a yes/no Target, the Report can warn that the chosen model's chances scored no better on Validation than the Target's own shares, which the baseline gives every row. Use that model to put rows in order, as the warning says, and don't read its chances as how often such rows come out that way. Quote both log losses; lower is better.
- **R8** Quote only the Report's numbers, each with its Artifact id; never compute one, not even a difference or a remainder. Say which number asked for the text lacks. Ask for the Report's sentences and ids; never rows.

## Worked patterns

### W1: weak evidence

Report: "The evidence that anything predicts returned was weak, and the search ran anyway. The Brier score on Validation (lower is better) was 0.2104 for the baseline, 0.2111 for the linear fit and 0.2150 for the nearest-neighbour fit. Of 99 shuffles, 41 did at least as well (p = 0.420). [profile:target-gate-returned]"

Reply: Two simple models showed no clear evidence of predicting returned: the baseline's Brier score was 0.2104, the linear fit's 0.2111 and the nearest-neighbour fit's 0.2150, and 41 of 99 shuffles did at least as well (p = 0.420) (profile:target-gate-returned). A weak relation could still be there, or nothing here predicts returned. The search ran all the same: read what it found with care, and check its score on the Confirmation part.

### W2: a Predictor left out

Report: "gross_kg | leaves it out | redundant | net_kg | the chosen list holds a near-copy of it, net_kg: Pearson r = 0.991. [table:predictor-record-cost]"

Reply: gross_kg is redundant: the chosen model reads its near-copy, net_kg (Pearson r = 0.991) (table:predictor-record-cost). It isn't that gross_kg has no link to cost.

## Steps

1. **Read.** Goal: the Report's text. Read what was pasted; if none, ask (R8). Done when you have it; go to 2.
2. **Find.** Goal: a pattern per part. Match each part to a Patterns row. Done when each has one; go to 3.
3. **Write.** Goal: the explanation. Write each part by its row. Done when each is answered; go to 4.
4. **Check.** Goal: an honest explanation. Check each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply.** Goal: the answer sent. Reply as Output says. Done when sent.

## Output

1. **Explanation**: two to six plain sentences, each number with its Artifact id; no block.
2. **Next**: for a change to the search, the key and value, and file 20 to write it.

## Self-check

- **C1** Every number is in the pasted text, with its Artifact id.
- **C2** Neither weak evidence nor a class is read as "there is no relation".
