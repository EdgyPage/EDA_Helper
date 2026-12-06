# Beginner reader: ticket 35, fills for missing values

Saved verbatim, except that local paths are written as `<scratchpad>` and repo-relative paths.
Line numbers are the uncommitted tree's.

Beginner-reader report: build ticket 35 (fills for missing values), worktree b35, diff against ccf43b2

What I read: the changed docstrings in missing_data.py, suite_models.py and steps_explore.py, the refusal messages, the new guide entry docs/guide/filling-missing-values.md, and a Report built from the example data with fills. To get that Report I ran the `with_fills` test with basetemp set to the scratchpad. Its text is in <scratchpad>/b35run/popen-gw0/example0/study/run-explore-first-look-explore-1/with-fills.html. I edited no repo file.

One caveat about that Report. Only the models step was rerun with the planted missing values. So the "Missingness and the Target" findings still give the example's original counts ("781 miss distance_km"), while the fills table says 6,641 rows. That clash comes from the test fixture, not from this ticket. A real run would agree with itself.

All paths below are relative to the worktree's top.

## Stops

1. **Report, Proposal fill:late (missing_data.py:323, the evidence text):** "Reading only complete rows would leave out 3,338 rows of late's 20,024 Training rows (16.67%), more than 10%."
   - Expected the Training part's size. The rows-dropped table in the same Report says "models of late, training part 28,915 16,686 12,229", and the guide (line 29) says "more than 10% of the Training part".
   - Only after reading `fill_training_rows_of` in the code did I see what 20,024 is: Training rows that hold the Target and the Unit key and aren't marked in split_left_out (20,024 − 3,338 = 16,686).
   - Neither the Proposal nor the guide says that the 10% is measured against this smaller count.
   - Held me: stuck.

2. **Report, the fills table and Lineage:** "distance_km median 15.3 distance_km_was_missing 6,641" and "filled with the Training median 15.3 where missing (6,641 rows)". Also suite_models.py:462 (`fill_rows` counts rows with `part >= 0`) and steps_explore.py:1405 ("the rows the models read holding it").
   - 6,641 doesn't match the scores' "n = 10,989 rows (1,873 with a filled value)", and it doesn't match any one part.
   - It turns out to count Training, Validation and Confirmation together. Neither the Lineage sentence nor the table caption names the parts, and "the models read" sounds like Training and Validation only.
   - Held me: stuck.

3. **Guide line 31:** "A fill is used only once a Decision accepts the Proposal, or the Run file names it."
   - Two sentences earlier (line 24) it says: "By default, every category Predictor's missing values are read as their own level". The Report then shows fills tables for priority and late, holding only channel's "(missing)" level, which nobody accepted or named.
   - Expected one rule. I read two that contradict each other.
   - Held me: a reread.

4. **Report, Lineage section, three entries:** "making channel : For the models only, filled with its own level, "(missing)", where missing (326 rows)", then the same with 276 rows, then 343 rows.
   - They have the same lead text and differ only by the Evidence id (model-fills-order_value / -late / -priority). I had to work out that this is one entry per Target.
   - Nothing says the fill came from the default rather than from a Decision or the Run file.
   - Held me: a reread.

5. **Report, the order_value elastic net Proposal:** "The full list holds 21 Predictor terms ... at least 20."
   - I couldn't see why the list grew until I found channel=(missing) and distance_km_was_missing among the coefficients. The test comment confirms that channel's default missing level is what pushes order_value over 20, so this Proposal now appears without the user choosing anything.
   - Neither the Proposal nor the guide says that fills add terms, which can trip the model checks.
   - Held me: a reread. It was a "why was this Proposal made" stop.

6. **Proposal fill:late, and the guide's "When the Toolbox runs or proposes it" section:** why the median? Neither the Proposal nor the guide says why the median rather than the mean or the mode (for example, that a skewed column's median isn't pulled by its tail).
   - Held me: a moment.

7. **Report, under Proposal fill:late:** "(change: fills = {"distance_km_log": "median", "items": "median"})", followed by "The answer can also be "reject", or the value to use instead."
   - To use the mean instead, what value do I pass? `{"distance_km_log": "mean"}`, or `{"fills": {...}}`? The `run.decide` docstring (run.py:250) gives only "date" and an ordinal list as examples. The code at steps_explore.py:1380-1388 accepts both forms.
   - A bad value isn't refused when I call `decide`. It is refused at the next `go`, as "The Decision on fill:late fills ...".
   - Held me: a reread.

8. **Report, late's models:** I had written `columns.fills = {"distance_km": "median"}`, yet late still proposes a fill for distance_km_log.
   - late reads the log transform as a separate column, and the Report never links the two. I expected the fill I named to cover the column it was derived from.
   - Held me: a moment.

9. **missing_data.py:232, the refusal:** "...and {name} is a category, which has no mean, median or mode a model can read."
   - A category does have a mode, its most common level, and Green Belt teaching says so. I reread it to see whether "a model can read" saves the sentence. It half does.
   - The same message also quotes the column once and then leaves it unquoted ('channel' ... channel).
   - Held me: a reread.

10. **missing_data.py:226, the `fitted_fill` docstring:** "Refused where the fill doesn't suit the column: a number's mean, median or mode for a category, its own level for a number". "Its own level for a number" means the missing_level fill named on a number column. The cheat-sheet line "The fill `how` of `series`" is hard to parse cold.
    - Held me: a reread.

11. **suite_models.py:416:** "Each fill is worked out on the Training rows holding the Target (and the Unit, where it is unmarked)". "The Unit, where it is unmarked" packs two conditions into one phrase: the row holds the Unit key, and the row isn't marked in the left-out column.
    - Held me: a reread.

12. **missing_data.py:292:** "(the Training rows a model would read but for it)". Also steps_explore.py:1355, the costs caption: "Each number Predictor's Training rows a model would read but for its missing value". The "but for it" construction needs a second pass both times.
    - Held me: a reread.

13. **missing_data.py:325, the Proposal text:** "Most first, each Predictor is missing on: distance_km_log on 3,273 rows and items on 83 rows."
    - "missing on: ... on" doubles the word. Also 3,273 + 83 = 3,356, not 3,338, because some rows miss both. That's right, but it isn't said.
    - Held me: a moment.

14. **suite_models.py:762-765, as shown in the Report:** "The models read only rows with order_value, the Unit key and every Predictor of every list present or filled".
    - Grammatically "present or filled" covers the Target and the Unit key too, and neither can be filled.
    - Held me: a moment.

15. **Guide lines 54-55:** "n = 196,400 rows (8,210 with a filled value)", 8,210 of those rows having a value a fill gave, which is never counted as measured.
    - I had to check whether 8,210 is inside 196,400 or added to it. It is inside.
    - The n does include the filled rows, so what "never counted as measured" means in practice is unclear. Is a "(missing)" level row a "filled value"? The ModelRows docstring says yes; the guide never says so.
    - Held me: a reread.

16. **Report, models part:** the fills section has no guide link. `_fills_html` links the entry only when guide.html holds it, and it doesn't yet (grep finds 0 matches). For step 4 of my reading I had to find docs/guide/filling-missing-values.md by name.
    - Held me: a moment.

17. **Guide line 6:** "Source checked: no". On a new entry I paused to wonder whether its claims are unverified. docs/guide/_template.md explains the field, but a reader of the guide doesn't see the template.
    - Held me: a moment.

18. **Guide lines 63-64:** "the median makes the filled Predictor's spread look narrower than it is, so read its coefficient with that in mind."
    - With what in mind? Which way is the coefficient off, and what should I do about it? A mean or mode fill narrows the spread too, so why name only the median?
    - Held me: stuck. The advice can't be acted on.

19. **Guide line 14:** "read like any other level". A rare "(missing)" level is pooled into "Other" like any level, and a category that Training never misses keeps its missing rows, which still drop. The ticket's own Comments state both; the guide states neither. CONTEXT.md:183 still says "Beside each filled Predictor the model gets a missing indicator", but a category gets none.
    - Held me: a moment. One stop: I read CONTEXT.md here.

Also: none of the new public functions has a `>>>` example. None of their neighbours in these modules has one either, so this is not a new gap.

## Sentences that claim more than their numbers show

- docs/guide/filling-missing-values.md:39: "so a Validation or Confirmation value never moves it, and the scores stay honest." "Honest" is a certainty. Fitting on Training rules out one kind of leakage only; the fill can still shift the scores.
- docs/guide/filling-missing-values.md:17: "The indicator lets the model learn that the filled rows differ". This says the filled rows differ, and the model learns it, before any number shows it. In the example Report the distance_km_was_missing coefficients have p from 0.50 to 0.99.
- docs/guide/filling-missing-values.md:43-44: "so a gap between them shows in the indicator's own coefficient rather than being hidden in the Predictor's". "Shows" is stated as certain. Tree models have no coefficient, and with a median fill the indicator's coefficient is the gap against rows at the median, not against the measured rows as a whole.
- Report, Proposal fill:late: "keeps those rows for the models alone". The row count is right, but the Proposal says nothing about the cost of keeping them. The same Report has a Missingness finding for late on distance_km_log (2.649 points, interval −0.54 to 5.275), and the Proposal neither cites it nor mentions that the rows missing the Predictor may differ.

## The three costliest stops

1. Stop 1: the 10% threshold and "late's 20,024 Training rows", against "28,915" in the training part and "the Training part" in the guide.
2. Stop 2: the Lineage and fills table's "(6,641 rows)" covers all three parts, Confirmation included, and doesn't match the scores' "(1,873 with a filled value)".
3. Stop 18: "read its coefficient with that in mind", advice with no direction and no action.
