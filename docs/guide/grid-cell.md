# Grid cell, the 50 km square each row's place falls in

Level: Green Belt
Kind: Method
Runs as: `locations.grid_cells`
Source checked: yes

## What it is

The grid cell cuts the Earth into cells about 50 km on each side and gives each row the name
of the cell its place falls in, such as `114:250` for London: its band of latitude, counted
north from the equator (south is below 0), then its slice of longitude, counted east from the
date line. The name is a category, not a number: two
cells next to each other are no more alike, to a model, than two far apart. It answers: do
rows in one area differ from rows in another, whatever the reason?

## When the Toolbox runs or proposes it

When the run pairs a location's latitude and longitude in the Run file's
`columns.locations`, and both are offered as Predictors, explore checks how many cells the
location's Training rows fall in. Where they fall in two or more, it proposes the grid cell
as a Predictor, with a table of each cell's Training rows. It adds the column once a
Decision accepts the Proposal.

## What it assumes, and how the Toolbox checks

That a row's area, at about 50 km, matters more than its exact place. Cells are cut in bands
of latitude 50 km tall from the equator. Each band is cut into slices 50 km wide along its edge
nearest the equator; since lines of longitude draw together toward the poles, each cell is a
little narrower along its edge farther from the equator. A row's
cell depends on its own place alone, so making it reads no other row and no Target.

## Its effect size, and how to read it

A model reads the cell as any other category: each cell's coefficient, or its share of the
importance, says how far that area's rows sit from the rest, such as "rows in cell 114:250
wait 0.6 days longer than the baseline cell".

## What it can't tell you

Why an area differs: a cell stands in for everything about the place, such as its roads, its
customers and its distance to a warehouse. It also can't tell a model about a cell Training
never saw. And where Validation's rows sit at the places Training's rows sit, a model scores
well on Validation without having learned anything about new places: give the Split the
column method with the grid cell column, so each cell sits in one part. Rows either side of a
cell's edge are still close together, so where places farther than 50 km apart are alike, the score
can stay too good.

## Going further

A grid of squares is a simple way to hold out places. Hexagons, as the hexbin draws,
have neighbours all the same distance away, and clusters of places follow where the rows are
thickest; the Toolbox finds clusters only when the Run file's `location_clusters` setting
names a location.

## Sources

- Roberts, D. R. and others (2017), "Cross-validation strategies for data with temporal, spatial,
  hierarchical, or phylogenetic structure", Ecography 40(8), 913-929, doi:10.1111/ecog.02881.
  Freely readable at
  www.biometrie.uni-freiburg.de/mitarbeiter/dormann/roberts-et-al-2017-ecography.pdf. Holding out
  whole blocks of space so a score speaks for new places, that a random split's error is too low
  there, and that a block should be at least as wide as the distance over which places are alike.
