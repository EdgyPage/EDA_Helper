# Leads

Type: task
Status: open
Blocked by: 11, 28

## What to build

`eda_helper/leads.py`: when a Segment becomes a Lead for qualitative research. A Segment is a
Lead only when every model type shares its gap, no column predicts the residual there, the gap
persists into later data, and the data checks are clean; with under 3 years of history the
"persisted" check is marked "not testable with this much history" and the Lead shows as
partial. A partial Lead names the checks it failed. Its sentence is ticket 21's fixed Lead
wording, filled with the Segment and its 90th-percentile errors here and overall.

## Files

- `eda_helper/leads.py`
- `tests/toolbox/test_leads.py`

## Implements

v1-24 (a Lead only when every model shares the gap, no column predicts the residual, it
persists, and data checks are clean; "Lead for qualitative research, not a finding"); v1-25
Accept B (a partial Lead with its failed checks named), Q77 (the wording); v1-14 Q95 (under 3
years, "not testable with this much history", partial).

## Done when

- Tests hold, on synthetic data: a site hit by an unmeasured condition becomes a Lead; one where
  a column explains the gap doesn't; with two years the Lead is partial with the persistence
  check named; the sentence passes the banned-wording check.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The Lead's sentence is what a
  user sees: the beginner reader reads it.

## Comments

- **From build 21 (wording, `6eb6189`):** `partial_lead_sentence` takes keys from `LEAD_CHECKS_NOT_PASSED`; every Lead in two years of data is partial, with "persistence_not_testable".

- **From build 28 (Segments, `b70409c`):** every model's table over the same Segments gives "every model shares the gap"; persistence can call `segment_table_of` on later rows. Add the recurring-task row "Which Validation rows are large misses | `segments.large_misses_of` (28)" to `docs/agents/standards.md` (this ticket may edit that one row).
