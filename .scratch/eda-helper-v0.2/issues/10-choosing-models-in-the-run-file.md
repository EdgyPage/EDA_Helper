# Choosing models in the Run file

Type: grilling
Status: resolved
Release: 0.2
Blocked by: -

## Question

How does a Run file choose from the Model library? Settle `suite.only`'s shape beside `suite.add` and the proposed and named tiers; what `"best"` means (per Target and per view, from which earlier run, and what happens when that run's Targets or Predictors differ); which checkpoints a change to the choice re-runs; the narrowed Report's opening sentence; and Leads' refusal wording.

## Answer

Resolved 2026-12-05 by grilling: the user took every recommendation ("all else as you said").

- **`suite.only` (Q12):** a list of model names, or `"best"`.
- **"Best":** the top 3 per Target by Validation score, from the latest finished run of the
  same Objective. If that run's Targets or Predictors differ, the run refuses and names the
  differences.
- **Reruns:** changing the choice reruns from the models step on.
- **The Report** opens with "This run fit 3 of 25 models: ...". Leads are still found, worded
  "among the 3 models fit".

## Comments

2026-12-05, from round 9's Q8 answer (user): the leaderboard rule of [A guided
search](25-a-guided-search.md) applies wherever a run chooses a model, not only in the guided
search, so no family of models disappears behind one winner:
- **Where it applies:** explore's chosen models per Target in 0.2, and `suite.only: "best"`.
- **The Report** shows the top 10 leaderboard (`suite.leaderboard`, 5 to 50), each family's best,
  candidates tied with the winner, and the lone-winner sentence.
- **Confirmation** scores the winner, the best of each other family in the top 10, and the plain
  fit.
- **`suite.only: "best"`** re-runs the best of each family in the top 10, not only the single
  winner; this widens the answer above ("the top 3 per Target").
