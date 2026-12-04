# Beginner reader: ticket 31, the Run plan

2026-12-03, `.claude/agents/beginner-reader.md` on Opus, reading `eda_helper/run_plan.py` as
first written (uncommitted): the module and public docstrings, every evidence, Refuse and Warn
sentence, `MAKES`, both tables, and the planted cases of `tests/toolbox/test_run_plan.py` plus
a few combinations run in a scratch Study. It advises only; what changed is in the ticket's
Comments. (The agent can't write files; this is its report as it returned it, shortened.)

## Stops, most costly first

1. **Stuck.** The evidence said "This run will make 12 sections … table:run-plan lists each
   one" over a table of 9 rows: sections whose column a dataset lacked were dropped from the
   table but counted from the Run file.
2. **Stuck.** Empty counts meant three things (no data yet, no Unit key, a date Period column
   whose Periods the run finds), and no caption said which; the counts also showed as floats
   ("3.0", NaN).
3. **Stuck.** A crossed section where no group meets the floors ("revenue by staff and
   period": 16 groups, 0 meeting, `model_fits` 0) got no warning, and nothing said what
   `model_fits` 0 means.
4. **Reread.** `test_grid_cells` and `model_fits`: defined only in the module docstring; a
   periods plan's caption still spoke of "the overall model".
5. **Reread.** Why 5 Units, and that one Unit can sit in several groups (the groups' Units add
   up to more than the dataset's).
6. **Reread.** "the only header it has" (module docstring): the header of what?
7. **Reread.** The shape-only table listed "revenue by revenue", a section its own check
   refuses.
8. **Reread.** What a "change" Decision on a whole plan is, and what rejecting it does.
9. **A moment.** "Every check passed." right after "the checks that need the data … run once
   the Run file names a Clean dataset".
10. **A moment.** "tagged category" against "a integer column" against "number column"; "site
    has 1 group … so each uses the overall model".
11. **A moment.** The example reason, about small sites, shown under a number-column warning.
12. **A moment.** "(v1-31)" and "the suite" in the module docstring.
13. **A moment.** "Other" here against prepare's "other"; what accepting `top_levels:` changes.
14. **A moment.** "a different value on nearly every row": the 95% cut-off unstated.
15. **A moment.** "revenue by site and period" read as two separate groupings.
16. **A moment.** periods' "Periods found along this column" for a Period set's column.
17. **A moment.** A number column's groups print as "8.0", "1.0", unsorted.
18. **A moment.** "what each Node's effect must be adjusted for": worked out as the controls.

Clear on first read: the Target, Lineage, missing-column and Unit key refusals; the
number-column warning; the `accept_all` refusal; the ledger note; the prepare refusal; explore's
Target section.

## Sentences that claim more than their numbers show

- "so each group would hold a row or two" for a prepare-typed identifier: false for one that
  names Units (100 groups of about 20 rows).
- "more than 50, so many of its groups will be small": 50 of the 51 planted stores met the
  floors.
- "comparisons between groups rest on few rows": 2% of a million rows is 20,000.
- "Every check passed." before any data.
- effects' "each Node's effect on the Target" with no "if the drawn graph is right".
- "the Segments the models predict worse", with no size (minor).
