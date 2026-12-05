# Comparing runs

Type: task
Status: open
Blocked by: 11, 14, 24

## What to build

D44 Q18, the 0.2 part (the paired difference is 0.3's ticket 45):

- `compare_with: "<run name>"` (ticket 11's key) is refused unless the earlier run is a
  finished run of the same Workflow in this Study.
- The newer Report gains a "Compared with <run>" section showing what differs in the two Run
  files, section by section; each shared Target's model scores side by side, each with its own
  interval; the two Run summaries' times per step.
- Worded as description ("scored 0.81 here, 0.78 there"), never as one run beating the other.
- Read from the two runs' Data packets only, so it costs seconds.

## Files

- `eda_helper/comparing.py`, `eda_helper/report.py` (the section in the shell)
- `tests/toolbox/test_comparing.py` (new), `test_report.py`

## Implements

D44 Q18.

## Done when

- Two runs of the example, the second with a changed setting, give the section; a run naming an
  unfinished run, or another Workflow's, is refused with the reason.
- Each sentence describes each run ("scored 0.81 here, 0.78 there") and none ranks one run
  over the other; the Report passes `report_checks`.
- The section reads only Data packet files (a test with the Clean dataset removed).
- The section and refusal: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
