Beginner reader's report on build ticket 07 (worktree `.claude/worktrees/rrb07`, `git diff d6094aa`).

What I read: the diff touches no public docstring. `report_describe.nothing_to_draw_note`, `report_shared_topics.Part` and the `_pair*` helpers are internal and not in the cheat sheet. It changes no guide, Copilot or notebook text, and it leaves prepare's Report text unchanged. So what a user sees is the describe Report. I ran describe on the example Study twice, from a cached copy of the prepared example in the scratchpad, with the worktree Toolbox and `site` / `order_date` / `compare_preparation`:
- Default level, 0.95: `<scratchpad>/rrb07/study/run-describe-first-look-1/overview.html` (pages in `report-1fq0m95j/`).
- Level 0.9: `<scratchpad>/rrb07/study/run-describe-at-ninety-1/overview.html`.

## Stops

1. **90% overview, `<Contents>` holds only "Topic index"** (logic: `eda_helper/report_describe.py:386` `if not math.isclose(links.level, STATED_LEVEL): return []`, and :128).
   - Expected: Principal findings, or a line saying there are none.
   - Confusion: at 0.9 the overview has no Principal findings section at all and no reason why. The eda section's Headline also vanishes, and the section falls back to the plain label "The strongest pairs of columns". Nothing tells me that my confidence setting turned the findings off, though the eda page still lists 30 pairs at 90%. The example Study's own tests run at 0.9.
   - Held: stuck.

2. **Overview, Principal finding 1: "Pearson r of order_date_days_since_first and billing_date_days_since_first: 0.99904 (95% interval 0.99902 to 0.99907)."** (what= at `report_describe.py:391`; chosen by `_leading_pairs`)
   - Expected: the run's most useful findings.
   - Confusion: all three findings are near-tautologies. One is two dates of the same order. The other two (distance/travel, distance/fuel) are the columns the Collinearity section on the same page lists as "Cluster 1" and "Cluster 2". I had to work out why the Proposal-like selection made these the run's headline facts: it ranks by size alone.
   - The table note says "a column prepare made by transforming another is left out, since it pairs as that column does" (`steps_describe.py:210`), yet `*_days_since_first`, made by prepare from a date, leads. I couldn't square the two.
   - Held: stuck.

3. **population_structure page, graph:row-groups caption: "No row was left out. A row missing any measure is in no group." with "n = 20,237"; provenance "drawn from 20,237 rows; none left out".** (`report_describe.py:507-510`, `charts_distributions.py:1525`)
   - Expected: one consistent count.
   - Confusion: every other page says 20,787 eligible Training rows. The two sentences side by side read as a contradiction: are 550 rows in no group, or none left out?
   - Held: reread, then stuck.

4. **Same caption, "Data packet: row-groups.svg · row-groups.csv · row-groups.csv".**
   - Confusion: there are two links with the same name. One is `packet/graph/row-groups.csv` and the other is `packet/table/row-groups.csv`, and I couldn't tell which was which without opening both.
   - Held: reread.

5. **eda page, Headline "…: 0.99904 (95% interval 0.99902 to 0.99907)" directly above the list line "Pearson r 0.999 (95% interval 0.999 to 0.9991)" and the graph table "0.999 0.999 0.9991".**
   - Confusion: these are the same number at different precisions on one page, and I checked whether they were different estimates. The overview mixes 5 digits (0.99904) and 4 digits (0.9913) across its three findings.
   - Held: reread.

6. **Overview: "Not checked: a Describe run doesn't open the rows set aside."** (`report_describe.py:403`)
   - Confusion: I wasn't sure what was not checked, or which rows "set aside" means. CONTEXT.md has no "set aside"; I inferred Validation and Confirmation from the Split entry. Counts as a lookup stop.
   - The whole-population form, "Describe read every row, the rows set aside among them, so none was left to check it on" (:401), reads as a contradiction: rows that were read but set aside.
   - Held: reread, plus a lookup.

7. **graph:strongest-pairs provenance: "drawn from 20,787 rows; 399 left out (missing from some pairs)" against caption "n = 20,787".**
   - Confusion: if 399 were left out, I expected 20,388. "How we know" explains that n is "the most rows behind a pair", but only after a second reading.
   - Held: reread.

8. **graph:strongest-pairs caption: "The strongest, the Pearson r of order_date_days_since_first and billing_date_days_since_first: 0.99904 (…)."** (`report_describe.py:422`)
   - Confusion: the apposition "The strongest, the …" doesn't parse as a sentence on first read.
   - Held: a moment.

9. **eda page, the Headline sits first in "The strongest pairs of columns", before the paragraph saying what was measured.**
   - Expected: CONTEXT.md says a Headline is "The sentence that opens a section … states what the section found".
   - Confusion: this is a measure name plus two column names and a number, not a sentence in plain words. I read it before knowing what "pairs" were ranked.
   - Held: a moment.

10. **graph:row-groups caption: "Each bar counts the rows at one level of group".**
    - Confusion: "group" isn't a column with levels. This is the level-count chart's wording reused for k-means groups.
    - Held: a moment.

11. **research_opportunities page, after the last JSON block: "These are questions to ask of new rows, not results, so this page has nothing to draw."** (`report_describe.py:192`)
    - Confusion: it reads as a stray apology at the page's end, below the JSON. The blocks' notes do carry results ("Pearson r 0.999 on its selected rows").
    - Held: a moment.

12. **eda page, "Preparation impact" (compare_preparation on) has no graph, while every other eda section now has one.**
    - Confusion: I looked for a Raw-against-Clean figure the section's name promised. The ticket says this is left undone.
    - Held: a moment.

## Sentences that claim more than their numbers show

- "No row was left out." (graph:row-groups caption, and "none left out" in its provenance). 550 eligible rows with a missing measure are in no group (20,237 of 20,787), so the sentence claims completeness the counts don't show.
- The overview's three Principal findings, each "… (95% interval …)", together with the overview line "Every interval here is a 95% interval". These pairs are the 3 strongest of 136 ranked, and their intervals aren't adjusted for that selection. At r ≈ 0.99 this changes nothing, but the wording carries no hint of it. This is a mild case.
- "Exploratory, found by measuring every pair: a lead to check, not a proven effect." (`report_describe.py:100`). "Effect" implies a direction of influence, which the companion warning then denies. This is a mild case.

## The three costliest stops

1. Stop 1: at any level other than 95% the overview silently loses its Principal findings, and the relationships section loses its Headline, with no "none" line or reason.
2. Stop 2: the Principal findings are near-tautological pairs. These are two dates of one order and columns the same page calls collinear clusters, and one of them is a prepare-made column that the table note says is left out.
3. Stops 3 and 4: the row-groups graph says "No row was left out" beside "A row missing any measure is in no group" on 20,237 of 20,787 rows, and it links two different files both named "row-groups.csv".
