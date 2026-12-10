Beginner reader report: build ticket 16, describe's capability, Paretos and top terms (worktree b416, diff against 6f2c51f)

**How I read it.** I read the diff to `eda_helper/steps_describe.py`, `eda_helper/report_describe.py`, `eda_helper/workflows.py` and `docs/workflows.md`, and the guide entries `docs/guide/process-capability.md` and `docs/guide/top-terms.md`. The ticket notes that the Example has no free-text column and its Run file states no `capability:` name. So I could not see the new parts in the Example's describe Report. Instead I wrote a describe Report in the scratchpad from the tests' own Study and Run file (`write_text_and_measure` and `notes_run_file`, with `capability:fill_time:7:13`, grouping `site` and `shift`). The guide page was built fresh from `docs/guide/`. I edited nothing in the repo. The Report and its plain-text dump are:
- <scratchpad>/b416/report.html
- <scratchpad>/b416/report.txt

## Stops

1. **An empty top-terms table with nothing said about it. Stuck.**
   - Where: `report_describe._top_terms_html` and `steps_describe._top_terms_artifacts`. In the Report, "The top terms of notes by shift." is followed by its full caption, then only the header row `group | term | log_odds | lower | upper | confirmation_log_odds`, and no rows.
   - Expected: a sentence such as "no word passed the privacy floor or had an interval above 0 for any level of shift". Every other empty part of describe gets one ("There is no weekly chart: ...").
   - Confusion: I couldn't tell whether this was a failure, the privacy floor, or no difference between shifts. The caption above it still says "the words of notes that set each level of shift apart", which reads as though some were found.

2. **Capability and top terms are hidden under headings that don't name them. A reread, and I went hunting.**
   - Where: the contents list reads "Groups of rows alike … Each measure week by week". Neither "Capability" nor "Top terms" appears in it.
   - In the module docstring, top terms sit under "**Groups of rows alike**". The Report's top-terms section also has a column `group` that means a level of a Grouping column. That is a third meaning of "group", beside k-means groups of rows alike and Grouping columns.
   - Expected: top terms under their own heading, or under the free-text column.
   - Confusion: I first read the `group` column as the k-means group numbers 1–5 printed just above it.

3. **The capability wording is printed twice. A reread.**
   - Where: `_capability_html`, which puts `table.caption` in a `<p>` above the graph, then `_table_html(table)` repeats the same caption below it.
   - The caption is a paragraph of about 130 words, starting "The capability of fill_time against its spec limits, on the Training rows with a value and a date in order_date. 0.2% (90.0% interval 0.1% to 0.3%) … Z.bench 2.808 … 1.33 is a benchmark many customers ask for; …". It appears in full above the graph and again above the table.
   - Confusion: I reread both to see what differed. Nothing does.

4. **The step titles don't say where capability and top terms come from. A reread.**
   - Where: `docs/workflows.md` lines 261 and 263, and the `Step` titles in `eda_helper/workflows.py`:
     - "Find groups of rows alike, each described by how it differs from the rest" now also reads `objective.confidence` and makes top terms.
     - "Chart each column week by week (control charts), when the data has a date" now reads `suite.add` and makes capability even with no date.
   - Expected: either title to mention top terms or capability.
   - Confusion: from the step list I couldn't tell which step a capability refusal comes from, or why the row-groups step needs a confidence level.

5. **"(R11)" in a public docstring. A moment, and I looked it up.**
   - Where: `steps_describe.row_groups`, "Then, for each free-text column and each Grouping column, find the top terms of each level (R11)."
   - The only other R11 in `eda_helper/` is the matrix block det(R11) in `collinearity.py`, which makes it worse. It looks like a planning-record reference, which the ticket's Done-when forbids ("nothing that ships names a planning record").

6. **"checked once" next to "none is tested". A reread.**
   - Where: the top-terms intro in `_top_terms_html`, "found on the Training rows and checked once on the Confirmation rows. Each describes the rows; none is tested."
   - Confusion: a Green Belt reads "checked on Confirmation" plus an interval as a test. I stopped to work out what "tested" excludes here (presumably a p-value or hypothesis).

7. **A raw column name inside a sentence. A moment.**
   - Where: the top-terms caption, "… checked once on the Confirmation rows (confirmation_log_odds)."
   - Confusion: it's a column name sitting in prose. The table column `log_odds` is also what the guide calls a "log-odds ratio".

8. **Three spellings of an interval's ends. A moment.**
   - The capability table uses `low`/`high`, the top-terms table `lower`/`upper`, and the Pareto table `share low`/`share high`.

9. **Two links that look identical. A moment.**
   - Where: the capability graph's packet line, "Data packet: capability-fill_time.svg · capability-fill_time.csv · capability-fill_time.csv". The weekly charts show the same pattern.
   - They point to `packet/graph/...csv` and `packet/table/...csv`, but the link text doesn't show the folder. I thought a file had been listed twice.

10. **Odd precision and rounding. A moment.**
    - "1,667 (90.0% interval 819.4 to 2,792) parts per million": a fraction of a ppm.
    - "0.2%" in the text, while the table holds `share outside spec (%) | observed | 0.1667`. I had to check that 0.1667 already is a percent.

11. **No guide link and no lead sentence for the Pareto. A moment.**
    - Where: `_paretos_html`. Each Pareto follows the levels table, but nothing before it says why, and no guide entry is linked: `docs/guide` has no pareto entry, unlike capability and top terms.
    - The caption names "each share's 90.0% Wilson interval … taking the rows as independent". "Wilson" is past Green Belt, and there's no link to explain it.

12. **Pp ≈ 1.0 against "1.33 is a benchmark …". A moment.**
    - "Pp 1.009 (90.0% interval 0.9897 to 1.027) … 1.33 is a benchmark many customers ask for; read each index with its interval against it."
    - I expected a word on where the interval sits against 1.33. I understand it's left unsaid on purpose; I paused to make sure I hadn't missed a verdict.

13. **The capability refusal. A moment.**
    - Where: `_capability_artifacts`, "… asks for the capability of {column}, which isn't a measure of the Clean dataset {folder}. Name a number column, …"
    - "measure" is the glossary's word and "number column" is the fix's word. I checked that they mean the same thing (the `MEASURE_TYPES` filter).

## Sentences that claim more than their numbers show

- `capability.py` wording, now shown in describe: "the process shifted during these weeks, so these indices describe the past mix, not a stable process." An I-MR flag is a signal worth a look. The control-chart caption itself says "a subgroup worth a look, not a verdict", but this sentence states the shift as fact.
- `docs/guide/process-capability.md` line 66: "the section warns that the process shifted during these weeks". Same point.
- `docs/guide/top-terms.md` lines 46–47: "On Confirmation its log-odds ratio is 2.0, which repeats the Training finding." The Confirmation value has no interval, so "repeats" is asserted from one number.
- `docs/guide/top-terms.md` lines 58–59: "A Confirmation ratio near 0, or with the opposite sign, means the Training finding didn't repeat; read that term as chance." That is certainty without a size: "near 0" is undefined and there is no interval.
- The top-terms caption, "The words of notes that set each level of shift apart", is printed above an empty table: it claims words were found where none were.

## The three costliest stops

1. The empty top-terms table with no sentence saying why (stop 1).
2. Capability and top terms buried under "Each measure week by week" and "Groups of rows alike", with a `group` column that reads as the k-means groups (stop 2).
3. The capability caption printed in full twice around its graph and table (stop 3).
