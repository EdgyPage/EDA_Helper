## Beginner reader: ticket 03, the whole Run summary and Progress lines (worktree v05-03, diff against d4fedd7)

**What I read.** None of the changed functions (`inner_part`, `progress_line`, `latest_of` and the others) is exported from `eda_helper/__init__.py`, and no Statistics guide or Copilot text changed. So what a user actually sees is three things: the printed Progress lines, the Report's Run summary section, and the `table:run-summary` caption. I ran the small explore walk (`pytest tests/toolbox/test_steps_explore.py -k "printed_progress_lines or keeps_both_sittings or segments_and_confirmation_hold"`, 3 passed). Its output is in `<scratchpad>/bt03/popen-gw0/example-small0/study/run-explore-first-look-explore-1/`. There I read `run-record.json`, `packet/table/run-summary.csv` and `report-au3ivc6f/library.html`. I rebuilt the printed lines from the record with `run_summary.progress_line`.

### Stops

1. **Report intro, `eda_helper/report_library.py` (`_run_summary_html`):** "one line for each piece of each step, {line_count} in {sittings}". On the example it reads "34 lines in 4 sittings". Just below, the toggle says "Open the 33 lines of the Run summary", and the opened table's caption ends "n = 34".
   - Three different counts for one table. I went looking for the missing line. I only matched them up after I found the second toggle ("Open the 1 earlier line…"): 33 + 1 = 34.
   - "One line for each piece of each step" is also no longer true, because inner lines are not pieces.
   - Held me: a reread, close to stuck.

2. **Caption, `eda_helper/run_summary.py` (`run_summary_artifact`):** "A line named "<Target> · <what> <k>/<n>" is inside its piece: one part of its work, such as one model's fit or one stage of the search". The glossary's Progress line ("knn fit 9/14") and the `progress_line` and `inner_piece` docstrings give the same examples.
   - On the example run, no fit line and no search line appears anywhere. The only inner lines are "models fitted again 1/1", "segments k/n" and "segments again k/n".
   - The models step, the long one the ticket is about, writes no inner line at all: just "all" for sitting 3 and "all" for sitting 4. So for its whole run it prints only the old "done in" line.
   - I expected the lines the caption promised, and I couldn't tell whether something had failed. The ticket's Comments confirm that per-fit lines are left open, and that the small walk's search is "off".
   - Held me: stuck.

3. **Printed time against the Report's time, `run_summary.progress_line`:** "the time it ended, on this computer's clock". It printed `[03:36:52] segments_and_leads · order_value · models fitted again 1/1 (4.7 s)`. The Report's End (UTC) for the same line is `09:36:52Z`.
   - Matching the notebook's output against the Report, I saw a six-hour gap.
   - The square brackets don't say whether the time is a start or an end, or which clock it is on. The glossary only says "the time".
   - Held me: a reread.

4. **"segments 1/3", `steps_explore_segments.py` (`inner_parts(target, "segments", …)`):** in the output, "priority · segments 2/3", but "order_value · segments 1/1".
   - I read it as "the 2nd of 3 Segments found". From the stated cost (K = 3 for priority, K = 1 for order_value) it looks like a count of views or classes, not of Segments. Nothing a user sees says what is being counted.
   - The same goes for "segments again k/n" in `steps_explore_confirmation.py`.
   - Held me: a reread, then a guess.

5. **"models fitted again 1/1", `steps_explore_models.py` (`inner_part(profile["target"], "models fitted again", 1, 1)`):** it always reads 1/1. "1/1" looks like progress through a loop that has only one turn. It also doesn't say that these are the models step's fits, refitted for this step.
   - Held me: a moment.

6. **The same row says both "counted" and "not counted", in `_run_summary_cells`:** an inner row shows Stated cost "counted in its piece's stated cost" and Operations "not counted".
   - The caption says operations are "not counted where a size is not known". So at first I thought a size was missing here.
   - Held me: a reread.

7. **Row order in the opened table:** "order_value · models fitted again 1/1" and "order_value · segments 1/1" come before "order_value", the piece they sit inside. Lines are in the order they ended, so each piece's line comes after its parts.
   - I expected each piece's line to come first with its parts under it. At first I took the parts to be separate pieces.
   - Held me: a moment.

8. **Inner rows' memory peak and size:** for example, the confirmation "late" inner rows show memory 12 and Rows × columns 5,010 × 25, the same as the piece's.
   - The caption says the memory peak is "while the piece ran". The code gives "its piece's memory peak so far". The caption doesn't say that an inner row's memory and size are its piece's, not the part's.
   - Held me: a moment.

9. **Second toggle:** "Open the 1 earlier line of pieces a later sitting ran again, kept as they ran". The wording is awkward ("1 earlier line of pieces"), and I couldn't tell what "kept as they ran" adds.
   - Held me: a moment.

10. **Two names for one step in the notebook output, `run.py` (`_record_inner_line`, `step.function.__name__`):** the step header uses the title ("Step 8 of 9: Find the Segments…"). The Progress line under it uses the code name `segments_and_leads`. The Report uses only the title.
    - Held me: a moment.

11. **Forecast and Periods inner lines, from reading the code (not run):**
    - `steps_forecast.py` names lines "<measure> · forecast k/n", but the caption says "<Target>".
    - In `steps_periods.py`, k counts every search, including those skipped as too short (`continue` before `inner_part`). So the lines could read 1/3, then 3/3.
    - The search's `_SearchLines` stage numbers skip stages read back from Checkpoints, and halving is always n/n.
    - Each of these leaves a gap in a count a user reads as progress.
    - Held me: a moment each.

### Sentences that claim more than their numbers show

- "The steps took 1.8 minutes in all. Earlier sittings took 24 seconds more, on pieces a later sitting ran again." (`_measured_sentence`)
  - "In all" claims a total, and the next sentence adds time to it.
  - It also leaves out time spent outside the steps. The ticket's Comments say explore spends 1,479 s outside steps and that this summary "should make visible"; nothing shows it.
- "Earlier sittings took 24 seconds more": sittings 1–3 took much longer than 24 s. Only the qualifier ("on pieces a later sitting ran again") narrows it to time spent on pieces a later sitting ran again.
- Caption: "one part of its work, such as one model's fit or one stage of the search, which its piece's line already counts". It says these lines exist, and no such line was written on the example run (see stop 2).

No statistical claim changed in this diff.

### The three most costly stops

1. **Stop 2:** the caption, glossary and docstrings promise fit and search lines, but the models step writes none, so its long stretch is still silent.
2. **Stop 1:** three line counts that don't agree (34, 33 and n = 34), and an intro that still says "one line for each piece".
3. **Stop 3:** Progress lines in local time against a Report in UTC, with an unlabelled time in the brackets.
