# The Run file's 0.4 keys

Type: task
Status: open
Blocked by: 02, G3, G4, G5, G6

## What to build

Every 0.4 key's shape, validation and default, in one ticket (R6), in both places that
check a Run file: `run_file.py` and the Dashboard's validator.

- **Two Workflows**, `experiment` and `forecast`: the Run file's allowed values, their
  `Workflow` entries in `workflows.py` with stub steps, notebook stubs, the Run plan's lists,
  and every text that counts the Workflows.
- **Per Target:** `target` may be `{"start", "end"}` (with an optional `censor_date`) or
  `{"duration", "event"}`, read by its shape (G3); optional `better` ("higher" or "lower"),
  `smallest_difference` and `spread_by` (G4), each added the way older Run files get new keys.
  Every reader of `target` (validation, the Dashboard's Target field, the Run plan, explore's
  type check) takes the new shape here; explore's Target-kind dispatch is stubbed for 21.
- **`experiment` and `forecast` sections** (G5), each allowed only in its Workflow's runs,
  with the names, defaults and refusals drafted here for the user to check once.
- **`columns.locations`** (D41 Q23) and the latitude and longitude types (the Types form's
  proposing is 09's).
- **`suite.add`'s `capability:<column>:<LSL>:<USL>[:<target>]`** (D35 Q1): either limit may be
  empty, the target optional; the parser and its Dashboard twin.
- **Text and location settings:** `terms` (10 to 200), pairs and TF-IDF when named, a radius,
  clusters when named, the levels to keep for the best-level comparison (D48).
- **Explore's Report sections** for 0.4 stubbed in its assembly, so later tickets fill their
  own section modules and none edits the assembly.
- Warnings, not refusals, for everything "don't refuse ever" covers; refusals only for an
  unknown name, a wrong type or a shape that can't be read.

## Files

- eda_helper/run_file.py
- eda_helper/rules.json
- eda_helper/dashboard.py and the generated eda_helper/dashboard.html
- eda_helper/workflows.py
- eda_helper/notebooks.py
- eda_helper/run_plan.py
- eda_helper/study.py
- explore's shared module and Report assembly (from 01)
- docs/workflows.md (generated), docs/main-readme.md
- tests for each

## Implements

D35 Q1; D36 Q6; D37 Q8; D38 Q13; D39 Q17; D41 Q23; D48; G3 to G6.

## Done when

- A Run file of every 0.4 shape validates the same in Python and in the Dashboard.
- A Run file written before 0.4 still reads, with the new keys' defaults.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


- 2026-12-09, maintainer: runs beside 0.3's 38 (the user: 38 edits neither `run_plan.py` nor
  `rules.json`). Also take 38's note: explore's Run plan step reads `suite.search` and
  `suite.budget` in `workflows.py`, so 36's Search plan shows in a real run; update
  `test_each_new_key_restarts_at_the_first_step_that_needs_it` to match, since editing the
  budget then reopens the Run plan.
