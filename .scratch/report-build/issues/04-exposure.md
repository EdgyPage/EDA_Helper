# Identify possible exposure across a Study

Type: task
Status: resolved
Blocked by: -

## What to build

[Map and shared checks](../map.md#notes) · [Report decisions](../../../docs/adr/0002-report-topics.md) · Q13, 16, 66–68

Define a Study-local record of held-out findings made available by a generated Report. Resolve overlap using existing dataset identity, row identities where available, Split, Target and Lineage. Retain evidence of past exposure across replacement. Record availability without monitoring readers.

## Files

- `eda_helper/report_exposure.py` (new)
- `tests/toolbox/test_report_exposure.py` (new)

## Done when

Test same version, changed versions with partial overlap, related and unrelated Targets, ambiguous Lineage, missing history and independent Studies. Distinguish possible exposure, known disjoint observations and unknown history. Never infer who read a page.

## Comments

- Tests in `tests/toolbox/test_report_exposure.py` exercise `record_exposure(run_folder, scopes)` and `prior_exposure(study_folder, scope)` with synthetic `ExposureScope` inputs for eligible held-out rows. Empty scopes mean Training only. Collection failed because the new module is absent.
- Implementation registered `report_exposure` in `tools/toolbox_registry.py` at the Study layer. Each publication keeps packed Split positions and hashed row identities beside the run. Cross-version checks search earlier hashes in batches of 65,536 against sorted current hashes. All eight focused tests and Ruff passed. Publisher integration remains with 15. Its imports must avoid a cycle with `run.runs_of` and `run.REPORT_FILE`.
- Spec review fixes. Ticket 15 must pass `replacing=True` when a Report already existed before publication. The first replacement reserves a missing record for an unrecorded Report. Publication markers preserve gaps even when the last metadata file disappears. Known row identities survive partial coverage on either side. A match warns of possible exposure and an incomplete comparison without a match stays unknown.
- Standards review fixes. Identity conversion and search now take an injectable working byte budget (8 MiB by default), with parity checks at 1, 192 and 4096 bytes. One sorted hash vector and packed positions per current scope remain proportional to rows. Test functions and helpers have annotations, collection checks are explicit and both sides use the same evidence paths. Named the held-out mask and publication reader for their contents.
- Ran `.venv/Scripts/python -m pytest tests/toolbox/test_report_exposure.py --full -n 0 -rP`. All 19 passed. Half the rows held out, unique string keys, data prepared outside timing. One disjoint cross-version search grew 1.87x from 250k to 500k rows (125k to 250k keys searched). Separate Python allocation peaks using scaling's peak helper on that lookup were 4.82 and 6.03 MiB. At 250k rows, recording 3 to 6 scopes grew 1.85x and searching 3 to 6 disjoint publications grew 1.27x. Both passed the 1.5x peak bound from 4 to 8. These timings cover only those sizes. Each extra scope adds a hash and sort pass and each related prior publication adds one search through its held-out hashes.

## Answer

Each publication keeps a Study-local record of the held-out findings the Report made
available. Later runs use Split positions, row identities, Target and Lineage to distinguish
possible exposure from known disjoint rows and unknown history. Replacement preserves
prior evidence. The record makes no claim about readership.

Ticket 15 must pass `replacing=True` if a Report existed before publication and avoid a
circular import because `report_exposure` imports `runs_of` and `REPORT_FILE` from `run`.

All 19 focused tests passed, including three scaling checks. Near passed 4,402 tests and
standard passed on the final code. Both review findings and fixes are recorded above.
