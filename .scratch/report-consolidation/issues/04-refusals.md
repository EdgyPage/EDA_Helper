# Refusals where a person can act

Type: task
Status: open
Blocked by: 03

## What to build

`standards.md:333`: `refuse` for anything a person can fix, `ValueError` only for bugs. The Report
modules raise about 56 `ValueError`s against 10 refusals, several telling the person what to do:
`report_publish.py:~389` ("Missing evidence for Topic … call run.go() again"), `:~517` ("Analyst
notes changed during publication. Call run.go() again."), `:60` ("Keep your Analyst notes…"),
and 11 in `report_share.py` on `export_topics`, which a person calls.

Sort each: a person-fixable one uses `refusals.refuse` with its sentence in `rules.json`, worded
as the other refusals are; an invariant (`report_evidence._check_path`, the duplicate-key checks
in `report_build` and `report_topics`) stays `ValueError`. Check that `run.py:1257`'s `except
ValueError` neither swallows nor rewords a refusal.

## Files

- `eda_helper/report_publish.py`, `report_share.py`, `report_exposure.py`, `report_history.py`,
  `report_pages.py`, `report_library.py`, `rules.json`, `run.py`
- their tests

## Done when

- Every raise in the Report modules is one or the other, and a test holds each refusal's wording
  comes from `rules.json`.
- The beginner reader has read the changed refusals; report linked here.

## Answer

## Comments
