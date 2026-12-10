# Nearest site, each row's closest named place and its distance

Level: Black Belt
Kind: Method
Runs as: `locations.nearest_sites`
Source checked: no

## What it is

With a list of named sites, such as warehouses, stores or plants, the nearest site gives
each row the site closest to it and its haversine distance in kilometres. With a radius, it
also counts how many sites lie within that distance of the row. It answers: which site is
this row closest to, how far is it, and how many sites are near it? Those become Predictors
a model can use, such as "distance to the nearest warehouse" or "stores within 10 km".

## When the Toolbox runs or proposes it

When the Study's top folder holds a `sites.csv` file, with a `name`, a `lat` and a `lon`
column for each site, and the run names a location, explore adds each row's nearest site
and its distance. With a radius named in the Run file, it adds the count of sites within
it. It runs only where both a location and a sites file are given.

## What it assumes, and how the Toolbox checks

That each site's latitude and longitude are right, in degrees: the Toolbox refuses a sites
file whose `lat` isn't a number from -90 to 90 or whose `lon` isn't one from -180 to 180,
and says which site to fix. It assumes the list holds every site that matters: a site left
out of the file leaves the rows near it measured to a farther one. Distances are haversine
distances, so they share its assumptions.

## Its effect size, and how to read it

The distance is in kilometres and the count in sites: "the median store is 8.2 km from its
nearest warehouse; 30% of stores have 3 or more warehouses within 25 km". The Report bins the
Target by distance, so a pattern reads as "mean orders a week are 410 within 2 km of a
warehouse and 260 beyond 40 km".

## What it can't tell you

Why rows near a site differ: being near a warehouse may go with being in a city, with its
own reasons for higher sales. A pattern against distance is an association: it doesn't say
what moving a row closer would change. Nor does it say which site serves a row in fact,
which may not be the nearest.

## Going further

Checking every row against every site takes n × m distances for n rows and m sites. The
Toolbox puts the sites in a ball tree, which nests them in balls on the sphere, so each row's
search skips every ball too far to hold a nearer site: about n log m steps in place of
n × m. The answer is usually the same as checking every site: where two sites are equally
near, it may name the other.

## Sources

- Omohundro, S. M. (1989), "Five Balltree Construction Algorithms", International Computer
  Science Institute technical report TR-89-063: the ball tree and its search.
- scikit-learn's user guide, Nearest Neighbors, section 1.6.4, "Ball Tree": the ball tree the
  Toolbox uses, with the haversine metric for places given in radians.
