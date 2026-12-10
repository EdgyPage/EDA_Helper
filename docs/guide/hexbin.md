# The hexbin of two measures

Level: Green Belt
Kind: Method
Runs as: `charts_distributions.hexbin_chart`, `charts_place.hexbin_chart`
Source checked: yes

## What it is

A scatter plot for many rows. With hundreds of thousands of rows, a scatter plot's dots pile on
top of each other, and its crowded middle looks no darker than a thin edge. A hexbin covers the
plot with small hexagons, counts the rows that fall in each, and shades each hexagon by its
count, darker for more: a histogram of two measures at once. Over the hexagons the Toolbox draws
about 2,000 of the rows as dots, drawn at random, so single rows can still be seen and hovered
over.

## When the Toolbox runs or proposes it

The Toolbox's hexbin, `charts_distributions.hexbin_chart`, draws one measure against another.
Explore's Report draws a hexbin of place for each location a Target's Predictors pair:
latitude up the side, longitude across the bottom, each hexagon shaded by its rows and, for
a Target with a mean, by that mean. That one draws no dots, and leaves out any hexagon of
fewer than 10 rows, so no one row's place is shown.

## What it assumes, and how the Toolbox checks

- **Every row with both values.** Each row holding both measures is counted, a slice of rows at
  a time; a row lacking either is left out, and the caption says how many there were.
- **Shades in steps on a log scale, the Toolbox's choice.** There are at most seven shades.
  Where the fullest hexagon holds many rows, each shade starts at a count a fixed multiple of
  the one before's: with 4,000 rows in the fullest, the shades start at 1, 4, 11, 35, 115, 375
  and 1,224 rows. So a few full hexagons don't wash out the rest. Read the key beside the plot,
  which gives each shade's counts, not the darkness alone.
- **The dots are a sample.** The words above the plot say how many rows are drawn of how many,
  such as "Dots: 2,000 of 1,000,899 rows, drawn at random". The sample is seeded, so a run
  draws the same dots again.

## Its effect size, and how to read it

None: it shows where the rows lie. Read where the darkest hexagons sit, and which way the shading
runs. "Order value against distance: the darkest hexagons, 1,224 to 4,000 rows each, lie from 2
to 6 km and from $40 to $70; few rows lie beyond 20 km at any value." How strongly the two
measures move together, with its interval, is among explore's association measures.

## What it can't tell you

Why the two measures move together: it shows association, never what makes one change the
other. Nor where in a hexagon its rows lie. And read no pattern from the dots alone: they are
about 2,000 rows drawn at random, so a clump of a few dots may be chance, while the hexagons
count every row.

## Sources

- Matplotlib's documentation of `matplotlib.pyplot.hexbin`,
  matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.hexbin.html. A plot of points binned in
  hexagons, each hexagon's colour set by how many points fall in it, and its option to colour on
  a log scale of the counts.
- Matplotlib's gallery, "Hexagonal binned plot",
  matplotlib.org/stable/gallery/statistics/hexbin_demo.html. The hexbin as a histogram of two
  measures whose bins are hexagons, shown with a linear and a log colour scale.
