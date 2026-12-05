# Beginner reader: ticket 59 (charts and models fixes)

Run on the newest Opus over ticket 59's uncommitted hunks. Advisory only. The reader also ran
prepare, explore and periods on the example Study in `<scratchpad>` to see the new text as a
user does. Paths below are relative to the repo; line numbers are the working tree's when it
read them. What was done about each stop is in the ticket's Comments.

What it saw in the runs:
- explore now stops after step 6 and lists 4 model Proposals (gamma, log_ols,
  robust_regression and a fourth). After `accept_all`, step 6 runs again ("all: done in
  15.7 s"), not "kept from its Checkpoint". Then Segments and the Confirmation part run.
- On the example, λ's interval is 0.09 to 0.11, so the new 0.9-to-1.1 reason never shows; it
  read that one from the code.
- The explore Report's built-in copy of the Statistics guide still had the old I-MR text, which
  the new periods captions contradict, until `guide.html` is rebuilt before the commit.

## Stops

1. **`eda_helper/workflows.py`, explore's step 6 title** (and `docs/workflows.md`): "and
   propose other models where a check finds a reason". Other than which models, which check?
   Suggest: "propose models beyond those always run (such as the Gamma model or log-OLS) where
   the model checks find a reason".
2. **`eda_helper/workflows.py`, module docstring**: "answered before Segments and the
   Confirmation part, which a later answer would open a second time": "which" could point to
   either. Suggest saying a model added after that would mean scoring the Confirmation part a
   second time.
3. **Run output after resuming at step 6**: step 6 runs again rather than "kept from its
   Checkpoint". It worked out that the accepted models changed its inputs. Suggest the stop
   message say what happens next.
4. **`eda_helper/suite_models.py`, `_skew_reason` (stuck)**: "so near 1 that the misses
   barely grow with {target}'s level and a log would change little". The sentence before says
   1 leaves the Target as it is and 0 is its log, so "a log would change little" reads as the
   opposite of that scale. And the branch ran before the "doesn't lie below 1" one, so 0.95 to
   1.05 or 1.02 to 1.08 would also get "the misses barely grow". Suggest testing below 1 first
   and rewording without "a log would change little".
5. **`skew_checks_of`'s docstring**: "The interval must also reach past `NEAR_ONE`": past
   which end? Suggest: an interval lying wholly within 0.9 to 1.1 proposes nothing.
6. **The `NEAR_ONE` comment**: "as at a million rows" doesn't fit the grammar; "curve" is
   unclear; no source given and none admitted.
7. **`docs/guide/gamma-regression.md`**: "a log would change little" as in stop 4; "almost
   any curve" of what; where 0.9 to 1.1 comes from.
8. **`docs/guide/log-ols.md`**: "and not within 0.9 to 1.1" reads as attached to "the misses
   grow"; wholly or partly within?
9. **`eda_helper/charts_findings.py`, the Segment gaps caption**: "a Segment of rows grouped
   as alike": alike in what? Step 7's title calls Segments groups the models predict worse.
   Suggest: "a Segment found by grouping rows with similar Predictor values, not by how the
   models miss them".
10. **`eda_helper/steps_periods.py`, the control chart caption**: "would be too narrow to
    read": narrow so that what happens? And it shows whenever a week holds more than one row,
    so 3 rows a week gets "many rows a week". Suggest naming the most rows a week and saying
    weeks would fall outside the limits.
11. **`docs/guide/i-mr-chart.md`**: "each week's mean ... when a week holds many rows" against
    "however many rows a week holds" further down.
12. **`docs/guide/i-mr-chart.md`**: "when week-to-week change is part of the process": and
    when it isn't?
13. **`docs/guide/xbar-r-chart.md` (stuck)**: "The suite picks it" if nothing draws it;
    "Neither" of four Workflows; "When drawn": when? And "What it can't tell you" calls many
    weeks outside the limits a finding, which this section gives as the reason not to draw it.
14. **`docs/guide/c-chart.md`**: "in place of an X-bar chart": no X-bar chart had been
    mentioned for this Predictor.

Not a reader stop: three edited guide lines were never rewrapped (`gamma-regression.md`,
`log-ols.md`, `i-mr-chart.md`).

## Sentences that claim more than their numbers show

1. `gamma-regression.md` and `log-ols.md`: "the misses grow with the Target's level" states as
   fact what the Proposal calls a sign (older text, in the edited sentences).
2. "a log would change little": no number shows how much.
3. The near-1 reason for an interval that includes 1 or lies above it (stop 4).
4. "narrow enough to leave out 1 for almost any curve": a sweeping "almost any".
5. `i-mr-chart.md` and the `steps_periods.py` comment: "most weeks fall beyond them" holds only
   where the weeks really differ.

## The three costliest stops

1. Stops 4 and 7, the near-1 reason.
2. Stop 13, the X-bar and R entry's "When the Toolbox runs" section.
3. Stops 5 and 8, whether "within 0.9 to 1.1" means wholly within.
