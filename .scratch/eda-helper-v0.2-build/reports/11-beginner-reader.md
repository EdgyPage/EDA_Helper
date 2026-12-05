# Beginner reader: 0.2 build ticket 11

Run 2026-12-05 by the `beginner-reader` agent (opus) over the ticket's uncommitted change
(`git diff ceae489 -- eda_helper`), scoped to what a user sees: the Run file check's new
sentences, refusals and warnings and `run_file.py`'s docstring; the Dashboard's new fields,
panels and page-only messages; the describe Workflow's titles, stubs, refusal and notebook; and
`docs/workflows.md`. Advisory; what was changed from it is in ticket 11's Comments.

## Stops

1. The describe notebook says `run.go()` runs its 7 steps "then writes the Report", but the
   describe Report refuses, and Step 3's rule for a refusal has no branch for one that names
   nothing to change. Stuck.
2. `suite.settings`' help and example (`{"gradient_boosting": {"iterations": 300}}`) name a
   setting no model reads; nowhere lists the settings there are. Stuck.
3. `suite.only`'s "best of each family of models in the latest finished run": "family" isn't
   in CONTEXT.md, and "best" names no score. Reread, then guessed.
4. The Data quality rules panel says rules are checked "before the Clean dataset is written",
   but only prepare's Report reads `quality_rules`; no step does. Stuck.
5. `columns.fills`: "How a model fills" in describe, which fits no model; "mode" of a number
   reads oddly. Reread.
6. `workflows.py`: "an earlier run of its Workflow", where the sentence and the Dashboard say
   only "an earlier run in this Study". Reread.
7. `run_file.py`: "is written with it": does an old file gain keys when saved? Reread.
8. A hypothesis's direction: "greater" than what, and for a category Predictor? A moment.
9. "Reruns explore from its models step": "models step" isn't a title in the step list. A moment.
10. "Its name in the Graph menu": the Dashboard shows no list of kinds. Reread.
11. The describe notebook's Steps 3 to 5 speak of the Run plan and a Predictor of itself;
    describe has neither, and "here, 0 steps" reads oddly. Reread.
12. Grouping column "makes one Segment", in describe, which has no Segments. A moment.
13. "periods and **describe**": why bold? A moment.
14. `confidence_outside`: "the levels the intervals here are made for": which intervals? A
    moment.

## Sentences that claim more than they show

- The describe Report's refusal: "Every step before it is done and kept, and a later version
  writes the Report from them", where each step finds nothing yet, and a later version's
  fingerprints run them again.
- The describe notebook's "then writes the Report" and "once every step is done".
- `AFTER_THE_REPORT["describe"]`: "a pair of columns the Report finds associated".
- `objective.confidence`'s help, "the level of every interval and test the run reports": every
  interval is still made at 0.95.
- `suite.settings`' help, and the present tense of the help of `only`, `leaderboard`, `fills`,
  `direction`, `quality_rules`, `graphs` and `compare_with`, none of which a step reads yet.
- The quality rules' "'refuse' stops the run, naming the rows": nothing reads a rule yet.

## The three costliest stops

1. Stop 1: the describe notebook promises a Report the run refuses.
2. Stop 4, with the present-tense help of keys nothing reads yet (confidence, settings, quality
   rules).
3. Stop 2: an example setting that doesn't exist, and no list of the real ones.
