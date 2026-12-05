# Comparing runs

Type: grilling
Status: resolved
Release: 0.2
Blocked by: -

## Question

Should 0.2 compare two runs of one Study (before and after a change), now that round 3 makes it
cheap: each run keeps its units and seconds per step (07), a graph's id is stable across runs
(15), and model scores sit in Data packet tables? Settle what a comparison shows (scores side by
side with the change in each and its interval, the Run summary's times, which Predictors and
settings differ), whether it is a section of the newer run's Report or its own page, how a
person names the earlier run, and whether it is 0.2 or later.

## Answer

Resolved 2026-12-05 by grilling. Round 4 (`.scratch/eda-helper-v0.2/round-4.md`), 2026-12-05: the user took every recommendation ("all else as you said").

### Q18 - In 0.2 at all, and in what form

(a) now, (b) in 0.3.
- **In 0.2:** `compare_with: "<run name>"` in the newer run's Run file. It is refused unless the
  earlier run is a finished run of the same Workflow in this Study. The newer Report then gains
  a "Compared with <run>" section showing:
  - what differs in the two Run files, section by section;
  - each shared Target's model scores side by side, each with its own interval;
  - the two Run summaries' times per step.

  It is worded as description ("scored 0.81 here, 0.78 there"), never as one run beating the
  other, since the Validation rows may differ and both runs chose on them. It is read from the
  two runs' Data packets only, so it costs seconds.
- **In 0.3:** a paired difference with a Unit-resampled interval, only when both runs share the
  Clean dataset version and the Split, using each run's saved models (20) on the same Validation
  rows.
