# 18: Verifying S3 and S5, picks by interval and a cap set by noise

Type: research
Status: open
Blocked by: 14

## The question

Today each search stage keeps the option with the smaller Validation loss "even when the
intervals overlap" (`run_search`), and the halving plans candidates up to its budget. Does
picking by the paired interval and the one-standard-error rule (S3), and capping the
candidates where the best of N tied ones would beat the truth by about √(2 ln N) standard
errors (S5), pick as well with fewer fits and more stable choices ([the report](../research/model-cost-and-search-stopping.md), §4, §5)?

- Both re-read scores the search already makes: no new fits for S3.
- On scenario (e)'s clear winner and its close tie above all, and every other scenario: each
  rule's pick against the reference search on Confirmation, its fits, and how often the pick
  is the same across seeds, against today's rule.
- S5's cap at each row count, and the smallest improvement worth reporting it needs.

## Files

Research: no Toolbox file changes. Scripts on `research/18-interval-and-noise-cap`, from
14's branch; findings in `.scratch/eda-helper-v0.5/research/18-interval-and-noise-cap.md`
and this ticket's Answer come to dev.

## Done when

D23's criteria for S3 and S5 are met or missed. Each verified one writes its task ticket, a
result change (D07).

## Comments
