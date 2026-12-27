# The hexbin of place

Level: Green Belt
Kind: Method
Runs as: `charts_place.hexbin_chart`
Source checked: yes

## What it is

A picture of where the rows are: the place each row names, by its latitude and longitude, is
gathered into small hexagons, and each hexagon is shaded by how many rows fall in it or, for a
Target with a mean, by that mean. It answers: where do the rows lie, and where is the Target
high or low?

## When the Toolbox runs or proposes it

explore draws one for each location a Target's Predictors pair, in its Report's part on place:
latitude up the side, longitude across the bottom.

## What it assumes, and how the Toolbox checks

- **No row's place is shown.** A hexagon of fewer than 10 rows isn't drawn, so no one row's
  place can be read off the graph; the Source line counts the rows left out. With no hexagon
  of 10 rows, the graph is blank.
- **One scale both ways.** Longitude is scaled by the cosine of the mean latitude, so a distance
  across looks as long as the same distance up. That is exact at the mean latitude and drifts away
  from it, so shapes stretch where the places span many degrees north to south. Once scaled it is
  no longer in degrees, so the scale across carries no numbers.
- **No map.** Nothing is drawn under the hexagons: no coastline, road or border. Read the
  places from the data table, not from a map.
- **Shades in steps.** By rows, the shades start at counts evenly spaced on a log scale, so a
  few full hexagons don't wash out the rest; by the Target's mean, evenly spaced from its
  lowest mean to its highest. Read the key, not the darkness alone.

## Its effect size, and how to read it

None: it shows where the rows lie and where the Target's mean is high or low. "Most rows lie in
two clusters; mean delivery days are darkest in the hexagons to the north-east."

## What it can't tell you

Why a place differs: a place goes with many things, such as being in a city, so a pattern by
place is an association only. Nor where in a hexagon its rows lie, or anything about
the places with fewer than 10 rows.

## Sources

- Lewin-Koh, N., "Hexagon Binning: an Overview", the R package hexbin's guide,
  cran.r-project.org/web/packages/hexbin/vignettes/hexagon_binning.pdf: points gathered in a grid
  of hexagons, each shaded by its count, and why hexagons rather than squares.
- Matplotlib's documentation of `matplotlib.pyplot.hexbin`,
  matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.hexbin.html: shading by the mean of a
  third measure, a log scale of the counts, and leaving out hexagons under a least count.
- Wikipedia, "Equirectangular projection", en.wikipedia.org/wiki/Equirectangular_projection:
  longitude times the cosine of one latitude, which makes the two scales equal at that latitude.
