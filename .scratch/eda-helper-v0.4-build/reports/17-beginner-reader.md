Beginner reader report for build ticket 17 (the best level across explore's Segments). Worktree: the ticket's worktree, diff against bffb8b9.

What I read: the changed docstrings and comments in eda_helper/segments_best_level.py and eda_helper/segments.py, the Statistics guide entry docs/guide/comparison-with-the-best.md, and the CONTEXT.md entries for Segment, Grouping column and Best level. The diff changes no guide text, no Copilot text and no notebook. No explore step calls `segments_best_level.columns_of` yet. `report_explore_segments.py` calls `reading_lines_of`, but the table never gets this reading's columns, so a Workflow Report on the example data shows none of these lines. To see the Report sentences, I printed them with the test file's own helpers (`_planted_sites`, `_read`) plus two small synthetic cases. I wrote no files. The quoted lines below are what printed.

## Stops

1. **segments_best_level.py:156 output: "site = north ran 10.0 below the best Segment's (−10.3 to −9.7)."** (better="higher")
   - Expected: the number and its interval on the same scale, as in "3.3 (3.1 to 3.6)".
   - Confusion: the line gives the size as a positive number ("10.0 below"), but the interval keeps the sign (negative). The point estimate sits outside its own interval. I checked twice, and then the `abs(difference)` in `_difference_line`, before I saw it was only a sign mismatch.
   - Held: stuck.

2. **segments_best_level.py:156 output: "line = B ran 4 above the best Segment's (3 to 4)."**
   - Expected: the estimate to sit inside its interval, away from the ends.
   - Confusion: rounding to "the first significant figure of the interval's width" (docstring line 149) gives 0 decimals once the width is 1 or more. The estimate then shows at the interval's upper edge. The docstring says "as precise as the interval allows", but here the interval looks like it is cutting the estimate off.
   - Held: a reread.

3. **segments_best_level.py:121/156: "... above the best Segment's (3.1 to 3.6)."**
   - Expected: a noun after "the best Segment's" (mean? late rate?), and units, as in the guide's example at comparison-with-the-best.md:56: "ran 3.3 points later than orders from site D, the best site (1.5 to 5.1)".
   - Confusion: the possessive has no noun after it. The line also never says whether "above" is the worse side. With better="lower", "above" means worse, and I had to work that out myself.
   - Held: a reread.

4. **segments_best_level.py:116 output: "By site, site = north ran best."**
   - Expected: either "By site, north ran best" or "site = north ran best".
   - Confusion: the Segment name repeats the column, so the sentence names the column twice. I reread it to check that "site = north" wasn't a condition being applied.
   - Held: a moment.

5. **The four readings never reach the Report.**
   - The ticket says "with spread and the four readings". The guide (lines 70-75) lists Benchmark, Erratic best, Steady but off target and Improvement candidate.
   - Expected: each Segment's reading in the Report's lines.
   - Confusion: `report_lines_of` writes no reading, no spread and no adjusted spread. The readings are only in the `best_level_reading` column. I searched the lines for "Benchmark" and wondered whether I had missed a section.
   - Held: stuck. I settled it only by reading the code.

6. **segments_best_level.py:136-138: "... is compared with site = north, the one with the most rows, and none is called best."**
   - Expected: north really has the most rows.
   - Confusion: in the planted data all three sites have 400 rows, and in my shift case all three have 30. "the one with the most rows" is a tie broken by order, but the sentence reads as a fact about north.
   - Held: a moment.

7. **segments_best_level.py:20-22 and 55: `difference_from_best`, `tied_for_best`.**
   - Confusion: with better=None, the table I printed has `difference_from_best` filled and `tied_for_best` = False for every Segment, including the reference ("site = north ... False ... 0.0 (0.0 to 0.0)"). A Segment compared with itself shows as "not tied for best". Read with no `better`, the column names claim a best that the Report sentence says doesn't exist.
   - Held: a reread.

8. **segments_best_level.py:46/52: `level: float` ... "at the confidence `level`"**
   - Confusion: the docstring talks about "levels" of a category throughout (`best_level_column`, `best_level.LEVELS_SHOWN`), so a bare `level` argument read as a category level at first. `best_level.comparison_with_best` adds "(such as 0.95, not a level of `levels`)", but this docstring doesn't.
   - Held: a moment.

9. **segments_best_level.py:51: "The Segments of one Grouping column (naive, by that column alone)"**
   - Confusion: I didn't know "naive" as a Toolbox word. I looked it up in CONTEXT.md:120 ("each of whose values makes one naive Segment") and counted that as a stop. The parenthesis explains it well enough after a reread.
   - Held: a moment.

10. **segments_best_level.py:59: "`adjusted_spread`, that of what the model leaves (`actual - predicted`)"**
    - Confusion: which model? The ticket and guide (line 66) say "the Target's explanatory model"; the docstring says only "the model". Also, `best_level.comparison_with_best` says `adjusted` keeps "each level's own effect left in". If the model uses the Grouping column, `actual - predicted` takes that effect out. I couldn't tell whether that matters for a spread. (I think it doesn't, since a shift doesn't change a standard deviation, but it held me.)
    - Held: a reread.

11. **segments_best_level.py:61-62: "one folded into "Other" past `best_level.LEVELS_SHOWN`) gets NA"**
    - Expected: the Report to say which Segments were left out, as the guide says for levels (line 43: "with a warning that names each level gathered").
    - Confusion: `columns_of` drops `comparison.warnings`, and the warnings would name integer codes anyway. A Grouping column with more than 8 Segments loses some of them from the reading with no word in the Report.
    - Held: a reread.

12. **segments_best_level.py:128-129: "isn't the most consistent, line = B: the difference is worth investigating."**
    - Confusion: "the difference" could mean the difference in result (the "ran 4 above" just before it) or the mismatch between best and most consistent. The guide (line 19) says "points to the pair as worth investigating", which is clearer.
    - Held: a moment.

13. **segments.py:80-86: `READINGS` and `TABLE_READINGS`, "Those of `READINGS` whose columns `segment_table_of` adds"**
    - Confusion: I read it as "the readings minus the best level", then had to work out why the order isn't simply TABLE_READINGS plus one.
    - Held: a moment. This isn't user-facing.

## Sentences that claim more than their numbers show

- "By shift, shift = swing ran best, and shift = day and shift = night ran no differently from it." (segments_best_level.py:116-118; three Segments, all tied)
  - All three are tied for best, so the data can't pick a best. The sentence still crowns swing.
  - "ran no differently from it" reads as shown equal. The guide (comparison-with-the-best.md:87-88) says the opposite: "not shown to be as good as the best, only not shown to be worse".
  - The same wording is in the docstring at line 95: "A Segment tied for best is said to run no differently from it."
- "... is compared with site = north, the one with the most rows ..." (line 137): this states a size ranking that isn't there when row counts are equal.
- "line = B ran 4 above the best Segment's (3 to 4)." The rounding makes the estimate look as large as the interval's upper end allows.
- No causal clause or bare "significant" appears in the new lines. I found no "because" or "drives".

## The three costliest stops

1. Stop 5: the four readings and spread computed but never written to the Report. I was stuck until I read the code.
2. Stop 1: the positive magnitude printed beside a negative interval when better="higher". I was stuck.
3. The tied-for-best wording (the first item in the section above): "X ran best, and Y and Z ran no differently from it" names a best the data can't pick out and claims an equality the guide says isn't shown. I reread it against the guide entry.

Relevant files:
- eda_helper/segments_best_level.py
- eda_helper/segments.py
- docs/guide/comparison-with-the-best.md
- eda_helper/report_explore_segments.py
