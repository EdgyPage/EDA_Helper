# Finding where the large misses gather: the tree on the errors, and the scan

Level: Beyond
Kind: Method
Runs as: `segments.large_misses_of`, `segments.tree_segments_of`, `segments.scan_segments_of`
Source checked: yes

## What it is

Two searches for the Segments where a model misses most, which no one named beforehand. Both
look at the Validation part's large misses: the rows a model misses by more than the
90th-percentile miss over every Validation row, about 1 row in 10.

- **The tree on the errors** grows a small decision tree, at most 3 levels deep, that tries to
  tell large misses from the rest using the Predictors and Grouping columns. Each of its leaves
  is a Segment with a rule anyone can read, such as "site in {harbour} and staff > 7.5".
- **The scan** looks at every value of every column, such as "site = harbour", and every pair
  of values from two columns, such as "weekday = Fri and 9 ≤ staff ≤ 11", and keeps the 10
  whose share of large misses lies furthest above the overall share, weighing a large group
  above a tiny one.

The two are kept side by side because each sees what the other can't: a tree splits the rows
once and reports at most one of several overlapping groups, while the scan finds overlapping
ones but only one or two columns deep.

## When the Toolbox runs or proposes it

Explore keeps an interaction fit when it beats its plain fit on Validation.
On each Validation Leaderboard, the tree and scan use the misses of the highest
ranked of those kept fits. If none appears, they use the Leaderboard winner.
The model used to find Segments can rank below fifth. Only the top five get
Segment tables, or all ranked models if there are fewer. Each class has its own ranking.

Each saved Period column supplies one Segment per level. The searches run when the run
has a Predictor or Grouping column beyond those saved Period columns. If the scan and
the naive method both find "site = harbour", the Report shows it once.

## What it assumes, and how the Toolbox checks

That a Segment worth reporting holds enough rows and Units to judge. The scan keeps a group only
with at least 100 Validation rows from at least 5 Units; the tree's leaves hold at least 100
rows and at least 1 in 100 of the rows, and a leaf with fewer than 5 Units is shown but not
ranked.

A number column is cut, for the scan, into 5 bins of about equal rows, so "9 ≤ staff ≤ 11", the
top bin, holds about one fifth of the rows (many tied values can make a bin larger). A missing
value is a value of its own ("staff = missing"); in the tree, missing numbers go to whichever
side the tree sends them, and the rule says so ("(staff ≤ 8.5 or missing)"). A pair is kept
only when its share of large misses is above each of its two values' own, so a pair isn't
reported for what one of its values already shows.

## Its effect size, and how to read it

Each found Segment is read like any other, by its gap: "site in {harbour} and staff > 7.5: 38%
of its 410 Validation rows are large misses against 10% overall; its 90th-percentile error is
44 minutes against 14 overall (95% interval 38 to 51, resampling whole Units, from 30 Units)."
The scan's score, the square root of the rows times how far the share lies above the overall
share, only orders the scan's groups; the Report doesn't show it as a finding.

## What it can't tell you

Whether the Segment would still look this bad on new data. The search and the scoring both use
the Validation part, so a found Segment tends to look worse than it is, and the worst-looking
one most of all (the winner's curse). Benjamini-Hochberg counts the ranked Segments and every
other group the scan scored, but not the groups the tree looked at and didn't keep, so a found
Segment's p-value can be smaller than a fresh one would be; its row in the Report says so. Its gap scored on the
Confirmation part, which no search saw, is the fair one. Nor can the search tell you why the
model misses there: that is for the Leads step and for people who know the work.

## Going further

The tree is scikit-learn's regression tree, grown on 0 for a row that isn't a large miss and 1
for one that is, so each leaf's value is its share of large misses. A category column is put in
order of each value's share of large misses before the tree sees it; for a 0-or-1 target, a
split on that order finds the best way to divide the values into two groups, without trying
every grouping (Bacallado and Taylor's notes; Therneau and Atkinson). A tree favours columns
with many possible split points; the scan, which treats every column alike, is the check on it.

The scan's score is the square root of the rows times the share's distance above the overall
share, as subgroup discovery's searches score a group (Atzmueller 2015), so a group twice as
far above the overall share needs a quarter of the rows to score the same. Pairs are scanned
every way, so with 20 columns there are 20 single columns and 190 pairs, each one pass over the
rows; only the pairs of values that occur are counted, so two columns of many values stay within
memory.

## Sources

- Wikipedia, "Decision tree learning", en.wikipedia.org/wiki/Decision_tree_learning: how a
  regression tree splits the rows and why its leaves read as rules.
- scikit-learn's user guide, "Decision Trees", scikit-learn.org/stable/modules/tree.html: the
  tree the Toolbox grows, its depth and leaf-size limits, and its handling of missing values,
  each split trying them on either side.
- Bacallado, S. and Taylor, J., Stanford STATS 202 notes, "Some details",
  web.stanford.edu/class/stats202/notes/Tree/Some-details.html: ordering a category's values by
  the mean of the outcome, then splitting it as a number, finds the best split.
- Therneau, T. and Atkinson, E., "An Introduction to Recursive Partitioning Using the RPART
  Routines", section 6.2, cran.r-project.org/web/packages/rpart/vignettes/longintro.pdf: the same
  shortcut holds for two classes and for a number outcome.
- Chung, Y., Kraska, T., Polyzotis, N., Tae, K. H., and Whang, S. E. (2019). Automated data
  slicing for model validation: a big data - AI integration approach. Freely readable at
  arxiv.org/abs/1807.06068. Searching for the groups where a model does worst, by a decision
  tree, which finds groups that don't overlap, and by a lattice search, which finds overlapping
  ones.
- Nushi, B., Kamar, E., and Horvitz, E. (2018). Towards accountable AI: hybrid human-machine
  analyses for characterizing system failure. Freely readable at arxiv.org/abs/1809.07424.
  Decision trees on a system's failures, chosen because their branches read as rules.
- Atzmueller, M. (2015). Subgroup discovery: advanced review. WIREs Data Mining and Knowledge
  Discovery. The author's free copy at
  www.kde.cs.uni-kassel.de/atzmueller/paper/atzmueller-subgroup-discovery-advanced-review-wires-2015.pdf,
  section "Quality functions": a group scored as its rows to a power times its share less the
  overall share, the power one half giving the square root of the rows.
- Wikipedia, "Regression toward the mean", en.wikipedia.org/wiki/Regression_toward_the_mean:
  why the worst-looking of many groups tends to look less bad the next time.
