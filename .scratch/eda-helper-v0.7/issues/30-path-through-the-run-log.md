# 30 · Trace a model set from one Run log

Type: task
Status: open
Blocked by: 05

Design decisions · [D36](../decisions.md#d36---q1), [D37](../decisions.md#d37---q2), [D38](../decisions.md#d38---q3)

## What to build

**In the one search:** the record of every branch: what was offered, on what evidence, what was fitted, what was taken, and what pruning took away.

43 draws the whole search from this record, so it must hold every branch, move and reason that page shows.

Record each offer, refusal, skipped family, sample, cache hit, attempt, comparison and decision with the keys from 05. Retain parent branch, depth, round, membership, data dependencies, full-precision scores, direction, units, gain, tolerance and reason. Write one frozen set record from those actions. The register, Report, prediction recipe and Replay all use those keys. Project only the material needed to serve new rows. Preserve previous packets. A newly requested evaluation gets a separate record.

## Scope

Extend Run log actions, Explore writers and existing packet readers. Keep one history. Track the storage and time added per fit.

## Done when

Resume at a branch and obtain the same sequence. Reorder predictors and preserve eligibility and documented ties. Locate a skipped sibling, an unsupported branch, a cache hit and a losing fit with lower Training loss. Two sets may share a fit. An old packet opens with explicit unavailable evidence. Changing presentation leaves predictions identical.

## Comments

- 2026-12-30, from 39: Codex's logging patch, held on `research/v07-explore-log` (8 files, +177 lines), still applies cleanly to 0.6's finished code. It logs the best fit of each model in each cycle on Training and Validation (`search_progress`). Read it for that,
  and write it again on 40's one place where a fit begins, with a row for every fit and branch. Its rows for the leader alone wouldn't draw 43's page.
- 2026-12-30, from [05's reader](../reports/05-beginner-reader.md), for this ticket: a fit replaced after a Decision has the same full name as the one before, and nothing says which stands. The register should. And dozens of rows read "to check a feature": the full name should say which feature.
- 2026-12-30, maintainer, before the tests phase, **what is ready.** `moves.Record` holds each offer, fit, read and choice of a branch with its reason, `model_tried` has a row for each fit by number (05), and `run_log.register` makes the register from the log.
  - So this ticket writes the record's offers and choices to the log as rows of their own, with the branch's ID, its parent (none for the first), depth and round, and what was refused before a fit, with why. A log that grew by a row for each option of each stage stays small: say by how much.
  - 42's branch says which columns it may read: the branch's first row holds that, and the graph's version.
  - Today there is one branch a Target and no split. The rows must hold a tree of them, and a split pruned later, without a new kind of row: test that on a made record.
  - 43 draws its page from these rows alone. Read its "What to build" first, and check that each thing it draws has a row.
