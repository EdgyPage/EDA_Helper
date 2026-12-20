## Beginner reader: ticket 03, the whole Run summary and Progress lines (worktree v05-03, diff against a59ebe2)

**What I read.**
- The diff's user-facing text: the `checkpoints`/`run_summary`/`run` docstrings, the Report's Run summary section (`report_library._run_summary_html`), the `table:run-summary` caption, `comparing._step_times_html`, and CONTEXT.md's Progress line. None of the changed functions is exported from `eda_helper/__init__.py`, and no Statistics guide or Copilot text changed. `guide.html` changed only its source hash.
- I ran the small explore walk: `pytest tests/toolbox/test_steps_explore.py -k "printed_progress_lines or keeps_both_sittings"`, 2 passed, basetemp `<scratchpad>/br03b`.
- From its output I read `run-record.json` and `report-uiyoxzy6/library.html` in `.../popen-gw0/example-small0/study/run-explore-first-look-explore-1/`, and rebuilt the 128 printed lines with `run_summary.progress_line`.

Several of the last reader's stops are now fixed:
- The intro's counts agree: "146 lines in 4 sittings: 123 lines for the run as it is now and 23 earlier lines".
- Per-fit lines exist.
- The clock is explained.
- The Segments count is named.

### Stops

1. **Caption, `eda_helper/run_summary.py` `run_summary_artifact`:** "A line named \"<piece> · <what> <k>/<n>\" is inside its piece". Other places say `<Target>` instead (`inner_piece`, the module docstring, CONTEXT.md), and `progress_line` says "its step, its piece".
   - In the models step the piece is "all", but its inner lines read "order_value · ols (full) fit 2/20". So the first word is not the piece.
   - Forecast's lines start with a measure (`steps_forecast.py`: `inner_part(name, "forecast", k, len(measures))`).
   - Printed, "models · order_value · …" looks like the step's piece is order_value, but the Report's Piece column for that step says "all".
   - Held me: a reread, then a guess.

2. **Nested inner lines, caption "which its piece's line already counts", with the segments/confirmation rows:**
   - The order_value rows show "baseline (full) fit 1/20" … "elastic_net (pruned) fit 20/20", then "the models step's models fitted again 1/1" (4.8 s), then "Segments 1/1" (17.1 s), then the piece "order_value" (22.1 s).
   - The 20 fits sit inside the "fitted again" line, which sits inside the piece. Nothing a user sees says an inner line can hold other inner lines. Its Start (11:34:04) is earlier than the fits listed above it.
   - I added the Seconds column and got far more than "The steps took 1.6 minutes in all" (fits + fitted again + piece are counted three times).
   - Held me: stuck, until I checked the start times.

3. **Caption `n = 146` on the table opened by "Open the 123 lines of the Run summary":**
   - The intro now splits 146 into 123 + 23. But the caption attached to the 123-row table still says n = 146, and its first sentence is still "One line for each piece of each step, as it ran."
   - Held me: a reread.

4. **Volume, the 123-line toggle on a tiny example:**
   - Each refit in segments and confirmation prints and records all 20 fits again, about 60 lines per Target per step.
   - At the default suite (the ticket's "knn fit 9/14", "model x fit 2/60"), the table and the notebook output will run to hundreds of lines. Most read "(0 s)": 20 of the 26 lines I sampled.
   - It is hard to find the pieces' own lines among them.
   - Held me: a moment, but it costs every reading of the table.

5. **"fit" that isn't a fit:**
   - In segments_and_leads and confirmation, "quantile_median (full) fit 5/20" and "quantile_p90 … fit 6/20" take 0.0 s. `fitted_models_of`'s docstring says the quantile models are rebuilt from coefficients, not fitted.
   - The line says "fit". I suspected a failed fit.
   - Held me: a reread.

6. **Silent time inside the models step:**
   - Printed: `[05:33:20] models · order_value · elastic_net (pruned) fit 20/20` then `[05:33:30] models · late · baseline (full) fit 1/5`. That is 10 s with no line after "20/20" told me order_value was done.
   - The piece's 28.5 s is roughly twice the sum of its fit lines.
   - With the search off (the small walk), no "search" line appears anywhere, though the caption names "one stage of the search" as an example.
   - Held me: a moment.

7. **"the models step's models fitted again 1/1" (`steps_explore_models._rows_and_fits_again_of`):**
   - "models step's models" is a stumble.
   - "1/1" reads as a loop with one turn.
   - Printed under segments_and_leads, it comes after the 20 fit lines it contains, so it reads as a second refit.
   - Held me: a moment.

8. **Stated cost and Operations on an inner row:** the cells read "counted in its piece's stated cost" and "in its piece's line". These are two phrasings of one fact, side by side.
   - Held me: a moment.

9. **Earlier toggle, `report_library.py`:** "Open the 23 earlier lines, from sittings before the one that last ran its piece". This has plural lines but a singular "its piece".
   - Held me: a moment.

10. **Two names for one step:**
    - Printed lines use the code name (`segments_and_leads`, `models`).
    - The notebook's step header and the Report's Step column use the long title ("Find the Segments, groups of Units …").
    - Held me: a moment.

11. **CONTEXT.md Progress line:** the example "models · order_value · knn (full) fit 9/14 (41 s)" leaves out the bracketed time that every printed line starts with. The definition says "the time" first.
    - Held me: a moment.

12. **`comparing.py` `_step_times_html`:** "summed over its pieces, each from the latest sitting that ran it". The "it" could be the step or the piece.
    - Held me: a moment.

### Sentences that claim more than their numbers show

- "The steps took 1.6 minutes in all." (`run_summary._measured_sentence`)
  - "In all" excludes the earlier sittings, which the very next sentence adds ("Earlier sittings also spent 23 seconds, not in that total").
  - It also excludes time spent outside steps.
  - It does not equal the sum of the Seconds column the user opens just below (see stop 2).
- Caption: "such as one model's fit, one stage of the search or the Segments for one class, which its piece's line already counts". This says each inner line is counted once by its piece. Fit lines are also counted inside "models fitted again 1/1", and a search-stage line appeared nowhere in the example run.
- No statistical claim changed in this diff.

### The three most costly stops

1. **Stop 2:** nested inner lines aren't explained, so a user who sums the Seconds column counts the same time three times and can't reconcile it with "1.6 minutes in all".
2. **Stop 1:** the caption says the first word is "<piece>", the code says "<Target>", and forecast uses a measure. In the models step that word contradicts the Piece column ("all").
3. **Stop 4:** line volume. Every refit repeats all its fit lines, mostly "(0 s)", so the 123-row table and the notebook printout bury the pieces' own lines. This grows to hundreds at the default suite.
