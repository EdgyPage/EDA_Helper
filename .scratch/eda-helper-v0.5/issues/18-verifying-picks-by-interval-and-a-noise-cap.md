# 18: Verifying S3 and S5, picks by interval and a cap set by noise

Type: research
Status: resolved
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

Research: no Toolbox file changes. Scripts on `research/18-picks-by-interval`, with
14's harness; findings in `.scratch/eda-helper-v0.5/research/18-picks-by-interval.md`
and this ticket's Answer come to dev.

## Done when

D23's criteria for S3 and S5 are met or missed. Each verified one writes its task ticket, a
result change (D07).

## Answer

S3 is verified for the stages' picks only, as ticket 60, and rejected for each model's
settings. S5 is rejected. [The findings](../research/18-picks-by-interval.md) were measured on
`research/18-picks-by-interval`, with 14's harness and `research/18/`'s scripts. They cover
800 samples: the halving's plan on (a) to (d), (e)'s two grids, and the predictors stage on
every scenario, at 2,000, 5,000 and 20,000 rows and 20 seeds, plus three times the budget at
2,000 rows. The trials are in the harness's record under ticket "18". Every rule was tuned on
seeds 0-9 and judged on seeds 10-19, against D23's "within one Confirmation SE of the
reference's pick in at least 95%".

- **S3 at the predictors stage: passes.** The rule keeps every Predictor unless another
  list's paired Validation interval is wholly better. It holds in 0.987 (0.968 to 0.995) of
  314 decisions. The pick's population loss is the same in truth: -0.002 SE (-0.027 to
  0.019). Two seeds now agree on the list 0.26 more often (0.19 to 0.26). Ticket 60 holds
  it. It is a result change, and it changes D26's "the best by Validation is kept", so the
  user decides first. Only the predictors stage was measured.
- **S3 at each model's settings: misses.** The best variant, the one-SE rule, holds in 0.949
  (0.928 to 0.964), and no variant passes on the tuning seeds (0.911). Its picks are truly
  worse by 0.059 SE (0.024 to 0.095), though steadier (+0.21). The smallest Validation loss
  stays.
- **The smallest Predictor list within one SE of the best (the coordinator's added
  measurement): misses as a pick.** It holds in 0.949 (0.919 to 0.968) and is truly worse by
  0.082 SE. For OLS it holds 1.00. For gradient boosting it holds 0.898 and is truly worse
  by 0.20 SE. So report it beside each model's best, in D26's buckets. Don't pick it. Ticket
  27 measures the lists themselves.
- **S3 across models** (as the leaderboard would pick) passes: 0.991 (0.967 to 0.998). The
  search doesn't make that pick, so there is no ticket.
- **S3's fits:** none. It re-reads scores the search has, so its fits equal today's.
- **S5: misses.**
  - The best of N candidates flatters itself by about 0.4 Validation SE, not √(2 ln N)
    (2.0 at N = 8). The candidates share Validation rows, so their errors move together.
  - The noise cap is exp(δ² / 2 SE²). At δ = 5% of the loss it is 1 at 2,000 rows, 2 at
    5,000 and 34 to 46 at 20,000. Caps of 1 to 3 hold in only 0.63 to 0.83.
  - A cap of 4 a model needs δ of 10%, 6% and 3% of the loss at the three row counts. It
    holds on the default plan (0.994, saving 47% of the halving's fits) but fails at three
    times the budget (tuning 0.867), which needs 24. A cap follows the order of the draws,
    not the noise.

Ticket 27: S3's rule is the runner-up check's paired interval, the same test as 27's model
round and ticket 30's step 5, so one test serves all three. The rounds remove, and S3 only
picks among what remains.

## Comments
