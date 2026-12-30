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
