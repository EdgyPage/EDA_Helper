# The heatmap of two categories

Level: Green Belt
Kind: Method
Runs as: `charts_distributions.two_category_heatmap_chart`
Source checked: yes

## What it is

A table of counts drawn as a grid. One category's levels run down the side and the other's
across the top, and each cell holds the rows that have both its levels, written in the cell and
shown by its shade, darker for more. It is a cross-tabulation, the table a chi-square test reads,
drawn so the full and empty pairs can be seen at a glance. It answers "which pairs of levels
hold the rows?".

## When the Toolbox runs or proposes it

Only when you ask for it: a Graph request in the Run file's `graphs` list with `kind: heatmap`
and two category columns as its `y` and `x`. The run's Report draws it with the other graphs you asked for.

## What it assumes, and how the Toolbox checks

- **Every row with both values.** A row missing either category is left out, and the caption
  and Source line say how many.
- **At most 10 levels a side.** Each category shows its 10 levels with the most rows, and the
  rest counted together as "Other"; the caption says so where it happens, naming the
  category.
- **Shades in steps on a log scale, the Toolbox's choice.** There are at most seven shades,
  each starting at a count a fixed multiple of the one before's, as the hexbin's do, so a few
  full cells don't wash out the rest. A pair with no rows is grey. Read the count in each cell
  and the key beside the grid, not the darkness alone.

## Its effect size, and how to read it

None: it shows the counts. Read along a row to see how one level of the first category spreads
over the second, and look for empty or crowded pairs. "Of the 20,000 north-site orders, 14,200
came by web and 900 by phone; the harbour site took no phone orders at all." How strongly the
two categories go together, with its interval, is Cramér's V, among explore's association
measures.

## What it can't tell you

Why the rows fall where they do: it shows association, never what makes one category follow
the other. And a cell's count depends on how many rows each level has: a large count in a
large level may be a smaller share than a small count in a small one, so work out shares
within a row from the counts in the table under the graph before calling a pair common.

## Sources

- SciPy's documentation of `scipy.stats.contingency.crosstab`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.contingency.crosstab.html.
  A contingency table counts how often each combination of category levels occurs.
- Leland Wilkinson and Michael Friendly, "The History of the Cluster Heat Map", The American
  Statistician 63(2), 2009. A table of numbers shown as a grid of shaded cells.
