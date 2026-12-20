Beginner reader report, ticket 11, "How this run ran"

Scope: I read the diff against fb93904 in `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-11`. That covers `eda_helper/report_run.py` (new), the `TOPICS` entry, the seven `report_run.CONTRIBUTION` lines in `workflows.py` and the `CONTEXT.md` entry. I also read the published page `how_this_run_ran.html` from three small walks: describe, forecast and prepare. I made them by running each Workflow's `test_the_report_shows_how_this_run_ran` with `--basetemp` under `<scratchpad>/pt11`. No published page reached the estimate section's Run-plan branches, so I read that wording only in the code.

Something a test showed, not a reading finding: `test_the_report_shows_how_this_run_ran` fails with `KeyError: 'workflow'`. `tests/toolbox/test_report_run.py:80` reads `others = sorted(set(lines["workflow"]) - {workflow})`, but the walks' `packet/table/run-summary.csv` has no `workflow` column. Its columns are `step,title,piece,sitting,start,end,seconds,memory_peak_mib,rows,columns,big_o,operations,...`. The Done-when item "Every Workflow's small walk publishes the Topic" can't pass as written.

## Stops

1. `report_run.py:97-98` (page, "Each step's time" > How we know): "each piece as the latest sitting that ran it ran it."
   - I read "ran it ran it" as a typo, then reread it as "as [the latest sitting that ran it] ran it".
   - Cost: a reread.

2. `report_run.py:156-157` (describe and forecast pages): "The run ran in one sitting, a single call of run.go(), which took 28 seconds."
   - The section just above says "The time the runner spent between steps, and writing this Report, is not in it." So the call of run.go() took longer than 28 seconds; 28 seconds is only the sum of the steps.
   - I had to work out which of the two sentences was true.
   - Cost: a reread.

3. `report_run.py:159-163` (prepare page): "The run ran in 5 sittings, each a call of run.go() that carried on where the one before stopped. Earlier sittings also spent 8.1 seconds on pieces a later sitting ran again".
   - "Carried on where the one before stopped" made me expect each step to run once, as a resume.
   - The page shows sittings 3, 4 and 5 each running the same steps again (data_quality, transform_proposals and so on). Sitting 2's line is "0 seconds".
   - The page never says why a later sitting ran a piece again (a Decision changed). I worked it out only by opening run-summary.csv.
   - Cost: stuck.

4. `report_run.py:182-187` plus the forecast page, "Inside the long steps".
   - The finding says "Each Target a step ran for, and each part inside it". But every row listed is a part (`order_value · forecast 1/2`, `items · forecast 2/2`), and the step's piece is "all", not a Target.
   - How we know says "the kth of n parts of the step's work for that Target". So I read "order_value · forecast 1/2" as the first of two forecasts for order_value, then found no 2/2 for order_value. The k/n counts across measures, which only the Evidence library's description says: "(in forecast, that measure)".
   - "the parts' times don't add to the step's" is contradicted on this page: 4.5 + 16 = 20.5, the step's 20 seconds.
   - Cost: stuck.

5. Section label "Inside the long steps" (`report_run.py:171,188`).
   - I expected only steps above some length. Nothing says what "long" means, and the section lists every step's inner lines whatever their length.
   - Cost: a moment.

6. `report_run.py:198-201` (page): "...was 25 MiB, while Find clusters of columns ... ran (all)."
   - I didn't know what "(all)" was. It is the piece name, which this page explains only in the step-times How we know.
   - Cost: a moment.

7. `report_run.py:202-203`: "A column read from the Clean dataset's files is mapped from the disk, not copied into Python's memory, so it isn't counted."
   - The section is labelled "Peak memory". I couldn't tell whether 25 MiB is what the computer needed, which is the number I would compare with a 1 GB machine.
   - The prepare page shows the same sentence although prepare reads Raw data, not a Clean dataset.
   - Cost: a reread.

8. Graph source line on every page: "data: clean-orders-1; ... drawn by the run_record step".
   - The graph is drawn from the Run summary, not the Clean dataset. Also, "run_record" is not one of the steps in the table above it.
   - On prepare it reads "data: orders.zip".
   - Cost: a moment.

9. The step table versus its data table.
   - The table shows "0 seconds | 0.0%" for steps whose data shows 0.007 and 0.003. In the data table, "share" is a fraction (0.1762) where the table above shows a percent (17.6%), and one cell reads "below 0.001" among numbers.
   - "Run each Raw data source's Cleaning script | 0 seconds" read to me as "it didn't run".
   - Cost: a moment.

10. The banner at the top of the describe page: "Describe used the whole eligible population. Findings are exploratory. This whole population analysis includes held-out rows..."
    - I looked for which finding on a timing page it applies to. There isn't one.
    - Cost: a moment.

11. `report_run.py:218` (every walk I ran): "This Workflow makes no Run plan, so it states no time before it runs."
    - The section label "The estimate and the time taken" promised an estimate. I had to look up Run plan in CONTEXT.md (a stop) to learn which Workflows make one.
    - Cost: a moment.

12. `report_run.py:226`: "The Run plan stated no time, as it lacked rates for some counted steps."
    - Read in the code only. I don't know what "rates" or "counted steps" mean; nothing on the page defines them.
    - `report_run.py:230`, "The Run plan estimated about 25 minutes (15 to 40)." (format from `estimate_text`'s docstring): the page doesn't say what the range (15 to 40) is.
    - Cost: a reread.

13. `report_topics.py` question: "How long did each part of this run take, and what did it do?"
    - The page answers only the first half; "what it did" is only the step titles.
    - Cost: a moment.

14. The `CONTEXT.md` entry "How this run ran": it reads clearly. Its "the long steps' Targets" has the same open "long" as stop 5.
    - Cost: a moment.

## Sentences that claim more than their numbers show

- "The run ran in one sitting, a single call of run.go(), which took 28 seconds." This states the call's whole duration, but the figure leaves out time between steps and the Report's writing.
- "The most memory Python had allocated at once was 25 MiB". Labelled "Peak memory", it reads as the run's peak, but it leaves out the mapped Clean-dataset columns, so the computer's real peak can be higher.
- "each a call of run.go() that carried on where the one before stopped". On prepare, later sittings ran the earlier steps again rather than carrying on.
- "Its piece's time already counts its time, so the parts' times don't add to the step's." On the forecast page they do add (4.5 + 16 ≈ 20).

## Most costly three

1. Stop 4: "Inside the long steps". The finding names Targets but lists parts, and the k/n is counted across Targets while the text says per Target. The "don't add" claim is contradicted by the numbers shown.
2. Stop 3: prepare's 5 sittings. "Carried on where the one before stopped" against steps run again, with no reason given and a "0 seconds" sitting.
3. Stop 2 together with stop 7: what the headline numbers measure. "a single call of run.go(), which took 28 seconds" disagrees with the page's own leave-outs, and "Peak memory" leaves out mapped data.
