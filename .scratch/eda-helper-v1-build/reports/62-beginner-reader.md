# Ticket 62: beginner reader's report

Run over the user-facing parts of ticket 62 (the working tree against `cb8c7fa`), on Opus,
advisory only. How each stop was answered is in the ticket's Comments.

**eda_helper/report_explore.py**
- L906-911 (stuck, wrong): "...and log loss, all read from each row's predicted class" contradicts log-loss.md, which reads log loss from the chances themselves. Suggested: split, with log loss "read from the chances themselves".
- L906 (reread): "lead with the spread of each model's misses, its AUC and calibration": an AUC is not a spread of misses.
- L1262 (stuck): "Each chosen model's score there ... an exploratory claim" against three guide entries calling the Confirmation score "the fair one" (accuracy-and-balanced-accuracy.md, mae-and-rmse.md, skill-against-baseline.md). Suggested: fair, not inflated by the choosing, but exploratory.
- L367-370 (reread): "these are primary: 0 claims on a declared hypothesis. These are checked..." reads badly. Suggested: "Of its 14 claims, 0 are primary (...), 3 are checked on the Confirmation part (...) and 11 are exploratory."
- L917 (reread): after "R², the share ... explains:" R² seems to be what a few large misses pull. Make it two sentences.
- L993 (a moment): "linked here after the graph's own files": which files?

**eda_helper/report.py and CONTEXT.md**
- Badge (stuck): "Checked" reads as passed or verified at Green Belt level. Suggested: "Scored on Confirmation".
- report.py L691 (reread): an exploratory claim is "something to confirm on the Confirmation part", yet a claim measured there stays exploratory. Suggested: "something to confirm in a later run's Objective".
- "such as a model's score there" implies other kinds; only model scores get the badge.

**eda_helper/steps_explore.py**
- L1097 (reread): "row" for both a table row and a data row in the confusion caption (also confusion-matrix.md L11-14).
- L1100 (stuck): "A line chosen from what each kind of miss costs isn't drawn here; that choice comes later": "line" sounds like a chart line, "later" like a later step. Suggested: "The cutoff is 0.5; the Toolbox doesn't yet set it from what each kind of miss costs." Same in confusion-matrix.md L19.

**Statistics guide**
- accuracy-and-balanced-accuracy.md L15: "The two part where one class is rare": "part" is the Split's word.
- log-loss.md L12: "less the mean of those": say "minus". suite_models.py L1713 the same.
- r-squared.md L29: "..., the mean too" is unclear.
- error-distribution.md L36: "misses large values low": say "predicts the large values too low".

**Public docstrings**
- records.py L187: say what happens when both `primary` and `checked_on_confirmation` are set.
- intervals.py L352: "every Unit drawn once, which is the rows themselves": reword.
- No `>>>` examples, matching the modules' style.
- `suite_models.skill_against_baseline_of` was removed; CHANGES.md doesn't say so.

**copilot/05-reading-a-report.md**
- The trim removed the Objective's pointer to file 06 (now only in R9) and Raw data's gloss, leaving "Raw data" undefined under Terms. R3, R11 and P8 read clearly.

**docs/main-readme.md L687**: fine.

**Costliest stops**: log loss said to be read from the predicted class; "exploratory" against "the fair one"; "Checked" read as a pass, with "a line ... comes later".
