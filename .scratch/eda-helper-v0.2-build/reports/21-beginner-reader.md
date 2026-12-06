Beginner-reader report: ticket 21 (data quality rules and duplicates)

What I read: the diff `git diff 933c21b` in the b21 worktree, which covers the docstrings in `eda_helper/data_quality.py`, `eda_helper/steps_prepare.py` and `eda_helper/report_prepare.py`, the new guide entry `docs/guide/data-quality-rules.md`, and `docs/workflows.md`. I also called every refusal of `read_rule` and `rule_failures` directly. Then I ran prepare on the example data with the test's planted data: one exact copy of the first order, and one new order with `travel_minutes = -3`. The rules were `travel_minutes > 0` (leave_out) and `0 <= items <= 1000` (refuse). I read each `go()` printout, the Workflow notebook and the Report. The run, its Study and the script that drove it are in `<scratchpad>/b21`. The Report is at `<scratchpad>/b21/out/study/run-prepare-planted-1/report.html`.

Side note, not a reading stop: on a Windows console, `go()` crashed at step 6 with `UnicodeEncodeError` on the λ character until I set `PYTHONIOENCODING=utf-8`. This is older than this ticket, and the work computer is Linux.

## Stops

1. **Report, histogram captions after step 5.** The text is "Rows by travel_minutes … drawn from 50,183 rows; 2 left out (missing travel_minutes)". Two lines above, the same card says "none is missing, and all 50,185 read as its type". Every number and date histogram adds the 2 rows the data quality step removed to its missing count: items "217 left out (missing items)" while its card says 215 NULL; order_value 143 against 141; distance_km 973 against 971; and the same for order_date, billing_date and fuel_cost. I expected the caption to say the data quality step left 2 out. Instead the Report gives two different missing counts for one column. **Stuck**: nothing on the page settles which count is right.

2. **`eda_helper/steps_prepare.py:573`**, the repeated-key warning: "{column} was accepted as the Unit key, which names one row per Unit, yet the key repeats…". `CONTEXT.md:213` says "A Unit may hold many rows". The Unit key entry (216–217) and the `unit_key:order_id` Proposal only say it "names the same Unit … in every dataset that tracks it". The Split's own text ("0 whose Unit sits in another part") also expects many rows per Unit. Nothing told me that accepting `unit_key:` in bulk at step 4 also means "one row per Unit" at step 5. **Stuck**, after a glossary lookup: I can't tell whether accepting the key was wrong, or whether rejecting the repeat Proposal is the normal answer for order-line data.

3. **`docs/guide/data-quality-rules.md:24`**: "`"refuse"` stops the run, naming the rule and its failing rows, so you can correct them with a Cleaning script". The refusal at `steps_prepare.py:487` gives only a count ("it fails on 3 rows"). I expected row numbers or key values to look up. I'd be **stuck** finding which rows to fix in a Cleaning script.

4. **`data_quality.py:32`** (GRAMMAR): "A column is written as the data names it, in letters, digits and _". `"end-date > 0"` is refused with `"-date" is none of …`. A column named `end date` or `end-date` can't be written in a rule at all, and no message says what to do instead (rename it in a Cleaning script?). **Stuck** for any such column.

5. **The `or` refusal.** For `end_date >= start_date or x > 1` the reason is: `"end_date >= start_date or x > 1" isn't a column or a number on each side of an operator`. The guide (line 30) promised that "a word such as `or` is refused". The message never names `or`, and its first half does have a column on each side. **Reread**: I worked out that `or` was read as a column name.

6. **`data_quality.py:155`**: `"*" is none of a column, a number, an operator and and.` The "and and" reads as a typo, and "none of … and …" is odd English. **Reread.**

7. **`data_quality.py:98`**: `and stands between two comparisons, and nothing else`. The bare, unquoted `and` at the start of the sentence, and the meaning of "and nothing else", made me **reread**.

8. **`data_quality.py:213`**: `"d >= a"`, where `a` is a number column, is refused as "compares the date column d with a number". I compared it with a column, not a number. **A moment.**

9. **Notebook Step 1, "Write the Run file".** It lists `inputs.raw_data_sources`, `split.date_column` and `cleaning_scripts`. The step list above it now shows "Step 5 of 8: Check each data quality rule", but nothing in the notebook says where a rule is written or that `quality_rules` exists. I found it only in `run_file.py:78`. **Reread** and a lookup. Related: `copilot/02-writing-a-run-file.md:76` (R14) still says "Leave `quality_rules` … `[]`", and `docs/main-readme.md:19, 286–400` still says "Step N of 7" with transforms at step 5. Both are already noted in the ticket.

10. **`go()` printout at step 5**: "Read every column as its decided type, into typed-columns-orders-…-kept-bb8d18a37af5 in the Study". Later runs print "Every column was read as its decided type before, into …-kept-…; reused it." (`run.py:781/785`). This step removes rows, it doesn't read types. The printout also never mentions that `travel_minutes > 0` failed on 1 row and that the row was left out. I wondered whether my rule ran at all. **Reread**; I found out only in the Report.

11. **`go()` printout**: "- duplicate_rows, on : proposes {"leave_out_rows": 1}" (`run.py:594`, which gets no columns). The empty "on :" looks like a missing column name. **A moment.**

12. **"Left out" means three things.** In "Rows dropped" (`report_prepare.py:731` and `:734`), "left out" means a row is gone from the Clean dataset, and in the next row of the table "the rows the Split leaves out of fitting and scoring keep their part". The histogram captions add a third meaning (stop 1). **Reread** to work out which "left out" removes a row.

13. **Report, Data quality paragraph**: "1 duplicate row found, each repeating an earlier row in every column; no Unit key repeats, a duplicate row not counted." I had to **reread** to see what the trailing "a duplicate row not counted" belongs to. The same phrasing is at guide line 36: "the rows that repeat it, duplicate rows not counted, are a Proposal".

14. **Evidence preview caption** for `profile:data-quality` (`steps_prepare.py:528`): "…and the typed columns the later steps read". The packet's `data-quality.json` holds `"typed_columns": "typed-columns-orders-5a6ec3ecdfb5-kept-bb8d18a37af5"`. "Typed columns" isn't in `CONTEXT.md`. I guessed it is an internal cache name. **A moment**, plus a lookup.

15. **`data_quality.py:8–9`** (module docstring): "a missing value is the missingness profile's to count". "Missingness profile" appears nowhere else. The Report and guide say "the column's card". **A moment.**

16. **`steps_prepare.py:281`** (`data_quality` docstring): "propose … removing the exact duplicate rows, and the rows that repeat a Unit key, which warns". It's unclear what "which" refers to: both Proposals, or only the second. **Reread.**

17. **Guide line 43**: "a rule naming a column the data lacks, or one that holds neither numbers nor dates, stops the run, naming both". "Both" of what: the rule and the column? **A moment.**

18. **Guide line 54**: 'its "What it read" section counts the rows left out'. The Report's heading is "What the run read, dropped and decided", and its table is "Rows dropped". **A moment** to match them.

19. **Guide line 7**: "Source checked: no". Only one other entry says no, and nothing says what "no" means for me. **A moment.**

20. **Report Methods section.** It lists 10 entries (Freedman–Diaconis and others) but not data-quality-rules, and the Data quality section links no guide entry. I found `docs/guide/data-quality-rules.md` by browsing the folder. **A moment.** This is known and deferred to ticket 47.

21. **Column cards say "n = 50,185"** while the Summary says the Clean dataset holds 50,183 rows. I had to work out that the cards describe the rows before step 5. **A moment.**

## Sentences that claim more than their numbers show

- Report histogram captions: "drawn from 50,183 rows; 2 left out (missing travel_minutes)". The same false cause ("missing X") appears on order_date, billing_date, items, distance_km, fuel_cost and order_value. The rows were removed by the data quality step, not because they were missing.
- `steps_prepare.py:573` (warning shown in the Report and printout): "{column} was accepted as the Unit key, which names one row per Unit". Accepting a Unit key never said that, and the glossary says the opposite.
- `docs/guide/data-quality-rules.md:24`: "`"refuse"` stops the run, naming the rule and its failing rows". It names a count, not the rows.
- `docs/guide/data-quality-rules.md:45–47`: "Two rows are duplicates only when every column matches … rows that differ in any column, even by a space in a text value, are not". Rows are compared after type reading, so two raw values that both fail to read as the column's type (for example "12..5" and "~18" in distance_km) both become missing and match. "Every column, as each was read as its type" would be accurate.
- `docs/guide/data-quality-rules.md:30–31`: "a word such as `or` is refused, naming the rule and what a rule may hold". It is refused, but the reason given is wrong (stop 5).
- `docs/guide/data-quality-rules.md` Sources: "pandas.DataFrame.duplicated … which the Toolbox reads one column at a time". This suggests the Toolbox calls `DataFrame.duplicated`. It actually folds `factorize` codes, then calls `Series.duplicated`.

I found no "significant" without a size and no causal claim. The section's "What it can't tell you" is properly modest.

## The three costliest stops

1. **Stop 1**: the histogram captions blame "missing" for rows the data quality step removed, so the Report disagrees with itself on each column's missing count.
2. **Stop 2**: the repeated-key warning says a Unit key "names one row per Unit", against `CONTEXT.md:213` ("A Unit may hold many rows") and the step 4 Proposal I accepted in bulk.
3. **Stop 3**: a "refuse" rule gives only a count, while the guide promises the failing rows and tells me to fix them in a Cleaning script. Stop 4 is close behind: a column named with a space or hyphen can't be written in a rule, with no way out.
