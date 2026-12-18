Beginner reader's report: ticket 05, "The overview in three views" (worktree rrb05, diff against bada024)

**What I read.** The diff touches one Toolbox file, `eda_helper/report_overview.py`, plus tests. It adds no public function, cheat-sheet line or `>>>` example. It does add three public module constants (`HOW_SURE_HEADINGS`, `DECIDE_FIRST_KIND`, `PACKET_LINE`), new overview HTML, and a new module docstring.

I did not run a full Workflow, because the change only touches the overview. Instead I rendered the overview from the ticket's own test fixture: the four `VIEWED_FINDINGS` plus `LONG_OPENING`, through `render_overview`. I read it in Brief, Decide and Evidence. The rendered page is `<scratchpad>/overview05.html` and the script is `<scratchpad>/view05.py`. Both are scratch files and nothing in the repo changed. I also read `report_claims.py` and `CONTEXT.md` where a word stopped me.

## Stops

**1. `eda_helper/report_overview.py:106`: `def _how_sure_of(finding: Finding | WrittenFinding) -> str:`**
- I had just read a function with the same name at line 82: `def _how_sure_of(record: Mapping[str, object]) -> HowSure:`. Two definitions of one name in one module.
- The second one replaces the first. `finding_of` (line 79, `"how_sure": _how_sure_of(fields["how_sure"])`) now gets `""` instead of a `HowSure`.
- I reproduced it: `finding_of(json round-trip of a Finding)` raises `ValueError: A claim needs its pointer as a Pointer and how sure it is as held, did_not_hold or measured, with what the rows set aside gave, or not_checked(reason).`
- `report_share._export` (`report_share.py:243`) calls `finding_of` on every saved finding. So sharing a copy of any Report that holds a `Finding` now stops with a refusal that blames the Workflow's claim, not the Toolbox.
- This is a bug the tests in this diff don't reach. It is the rename in the review-fix phase: `_group_of` became `_how_sure_of`.
- **Stuck.**

**2. Decide's line, from `report_overview.py:129-131`**
- The code is `'<div class="finding-line" data-show="decide"><b>Estimate</b> ' ... ' · <b>Where to look</b> {pointer}'`.
- Rendered in Decide, one finding reads:
  - heading: "Held up on the rows set aside for checking."
  - sentence: "The weekly order rate: 42.5 orders (95% interval 40.5 to 44.5). Held up on the rows set aside for checking: 41.5 orders (95% interval 39.5 to 43.5). See the section "Weekly rates"."
  - line: "Estimate 42.5 orders (95% interval 40.5 to 44.5) · Where to look See the section "Weekly rates"."
- The verdict appears twice, and the number and pointer each appear twice.
- I expected the line to add something, such as the checking-rows number the verdict rests on. I reread to find what was new, and nothing was.
- "Where to look See the section…" also reads as a label run straight into an instruction.
- **Reread.**

**3. Which number is "Estimate"? (same line, under the "Did not hold up" heading)**
- The line reads "Estimate 3.5% (95% interval 2.5% to 4.5%)". The sentence above it says the rows set aside gave 6.5% (5.5% to 7.5%).
- I couldn't tell whether "Estimate" means the number to act on or the one that failed. The line shows the first number, which did not hold, and leaves out the checking number.
- **Reread.**

**4. `HOW_SURE_HEADINGS["measured"]` (line 58): "Measured on the rows set aside for checking, with no test of whether it held."**
- In the fixture, "measured" gives 12.5% (10.5–14.5) vs 11.5% (9.5–13.5), and "held" gives 42.5 (40.5–44.5) vs 41.5 (39.5–43.5). Both pairs overlap the same way.
- I couldn't work out what makes one "held up" and the other only "measured".
- `CONTEXT.md` has no entry for held up, did not hold, measured or how sure. Neither does the Statistics guide. Only `docs/adr/0003-report-views.md` names them, and it does not ship.
- **Stuck.** Counted as a `CONTEXT.md` stop.

**5. Decide's list starts at "4." (lines 188-192)**
- `data-first="decide"` moves the "did not hold" part first, but its `<ol start="4">` keeps its number. Decide reads 4, 1, 2, 3.
- I thought a finding was missing.
- **A moment.**

**6. Order change in Brief and Evidence (lines 248-251, `sorted(shared.items(), key=lambda item: _how_sure_rank(item[1][0]))`)**
- The test docstring says Brief keeps "the run's order". In fact every view now sorts by how sure.
- In an explore run, the Confirmation finding (`measured`, `report_explore_confirmation.py:77`) would now come ahead of the declared primary-hypothesis finding (`not_checked`, `report_explore_grid.py:520`).
- I had to read code to see why the order changed.
- **A reread.**

**7. `HOW_SURE_HEADINGS["not checked"]`: "Not checked on the rows set aside for checking."**
- "Checked … for checking" made me reread.
- In the fixture, the sentence under this heading says it again: "Not checked: a Describe run doesn't open the rows set aside."
- **A moment.**

**8. A link that lands somewhere other than its words say**
- The text 'See the "priority" row of packet/test/grid.json, in the Data packet.' is a link to `eda.html#gap`.
- I expected it to open grid.json. Pointer words name one place; the href goes to the evidence. This may be only the fixture.
- **A moment.**

**9. `PACKET_LINE` (lines 66-67): "The Data packet holds every table in this Report, each as a file: it is the folder named packet, beside the Topic pages."**
- I looked for it at the top. It sits under the "Topic index" heading, after the findings.
- "Beside the Topic pages" made me ask where those are. They are beside `overview.html`, the file I had open.
- It names the folder but is not a link.
- **A moment.**

**10. The "About this run" fold (lines 280-281)**
- In Brief and Decide, the summary "About this run" folds the whole opening. In real runs the opening holds:
  - "Findings are exploratory." (`report_describe.py:113-114`)
  - "This whole population analysis includes held-out rows. Use fresh data to check questions it suggested."
  - the Objective
  - "Every interval here is a 95% interval…"
  - the open-Proposals and reopened notices (`report.topic_notices`, documented as "warnings that must survive any Topic selection")
- The summary label doesn't say warnings are inside. I went back to check whether the Brief findings were exploratory.
- **A reread.**

**11. Module docstring, lines 1-5: "read in the three Report views (D40): Brief states each Principal finding with where its detail is (D37)…"**
- D40 and D37 are decision-log codes. A user's copy has no decision log to look them up in.
- "Evidence shows all of it, the run's opening too, which Brief and Decide fold" took a second pass.
- **A moment.**

**12. `_grouped_html` docstring (lines 177-180): "`claims` each its kind of how sure and its item as `_finding_html` writes it"**
- I had to reread it to parse it into (kind, item) pairs. It is a private function.
- **A moment.**

**13. What Decide sorts in real runs**
- Every Workflow's findings today are "not checked" (`report_describe.py:395`, `report_effects.py:271`, `report_experiment.py:490`, `report_forecast.py:102`, `report_explore_segments.py:288`, `report_explore_grid.py:520`), or "measured" (Confirmation, `report_effects.py:284`). No Workflow makes "held" or "did not hold".
- So in a Describe run, Decide is one heading, "Not checked…", over every finding. I wondered what Decide's grouping is for in practice.
- **A moment.**

## Sentences that claim more than their numbers show

- **Decide line under "Did not hold up on the rows set aside for checking.":** "Estimate 3.5% (95% interval 2.5% to 4.5%)". It presents the number that did not hold as the finding's estimate. The 6.5% the rows set aside gave is not on the line.
- **`HOW_SURE_HEADINGS["held"]`: "Held up on the rows set aside for checking."** It states a certainty with no rule and no size of agreement in sight, for 42.5 vs 41.5. No `CONTEXT.md` or guide entry says what "held up" requires.
- **Brief and Decide with the opening folded.** The Principal findings stand without "Findings are exploratory." or "This whole population analysis includes held-out rows…" in sight. The same claims read surer in Brief and Decide than in Evidence.
- **`PACKET_LINE`: "The Data packet holds every table in this Report, each as a file".** This is a blanket certainty. I couldn't check it from the overview. For example, nothing showed me whether the table "Late orders by site" is a file in `packet/`.

## The three costliest stops

1. **Stop 1**, the duplicate `_how_sure_of` at `report_overview.py:82` and `:106`. Sharing a Report that holds a `Finding` now refuses with a message blaming the claim (reproduced).
2. **Stops 2 and 3**, Decide's "Estimate · Where to look" line. It repeats the sentence above it and names as "Estimate" the number that did not hold, without the checking-rows number.
3. **Stop 4**: the difference between "held up", "measured" and "did not hold up" is never defined. It is not in `CONTEXT.md` or the Statistics guide, yet Decide's headings are built on it.

A close fourth is stop 10: the "About this run" fold hides the "Findings are exploratory" and held-out-rows warnings in Brief and Decide.
