# 31: The Search plan reads its budget as the search does

Type: task
Status: open
Blocked by: 15, 17

## What to build

Added 2026-12-24 by [D23](../decisions.md#d23---the-topics-left-open-join-06).

Today the search reads 20 minutes as 60 fits on every computer. After a first finished run, the Search plan instead
turns the minutes into work at the Study's measured speed, so it can promise more candidates or fewer than the search
tries.

- The plan counts fits as the search does, always. The search doesn't change: the same rows and settings go on trying
  the same candidates on any computer, which a Replay script relies on.
- The measured speed is still used, for one thing: how long those fits should take here, beside the minutes asked
  for. Where the two are far apart, the plan says so and names the setting to change.
- No limit on run time is added. The budget stays a plan.

## Files

`run_plan.py`, `search.py`, `costs.py`, `halving.py` where the plan reads them, their tests,
`docs/guide/search-budget.md`, `CHANGES.md`.

## Done when

- Tests: with and without an earlier run in the Study, the plan's candidates and fits equal what the search then does.
- The byte check shows no changed model, pick or score. The beginner reader has read the change.

## Comments

- 2026-12-25, maintainer. 19 is being built beside this one and adds one line to `run_plan.py` that counts its
  fits. Leave that part of the plan alone.
