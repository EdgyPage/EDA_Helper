# Haversine distance, the distance between two places on the Earth

Level: Green Belt
Kind: Method
Runs as: `locations.haversine_km`
Source checked: yes

## What it is

The haversine distance is the distance in kilometres between two places, each given by its
latitude and longitude, measured along the Earth's surface: the great-circle distance, the
shortest path over a sphere. It answers: how far apart are these two places, as the crow
flies? London and Paris come out about 344 km apart. Each row's two places are measured in one
pass over the rows.

## When the Toolbox runs or proposes it

When a dataset has a latitude and a longitude column (the Types form proposes each by its
name and its values) and the Run file names them as a location, explore measures distances
with it: each row's distance to its nearest site, and whether Validation's rows sit within
1 km of a Training row. It runs only where a location is named.

## What it assumes, and how the Toolbox checks

That the Earth is a sphere of radius 6,371 km. It is slightly flattened, so a haversine
distance can be off by up to about 0.55%, and is mostly within 0.3%: at most about 1.9 km in
London to Paris. The Toolbox
doesn't correct for it, as a distance used as a Predictor or to find the nearest site
needs no more. It also assumes latitudes from -90 to 90 and longitudes from -180 to 180,
in degrees: the Types form counts any value past those limits as one that doesn't read.
A path across the date line is measured the short way.

## Its effect size, and how to read it

A distance is a measure in kilometres, read as one: "the store is 12.4 km from its nearest
warehouse". It is a distance over the surface, not along roads, so a trip by road is longer.

## What it can't tell you

How long a trip takes, or whether a road, a river or a border lies between two places: two
stores 5 km apart across a bay may be an hour apart by road. Where travel time matters, a
distance is only its rough stand-in.

## Going further

For two places at latitudes a1, a2 and longitudes b1, b2, in radians, the distance is
`2 × 6371 × arcsin(√h)` km, where
`h = sin²((a2 - a1) / 2) + cos(a1) cos(a2) sin²((b2 - b1) / 2)`.

The formula stays accurate for places very close together, where the simpler law of cosines can
lose digits to rounding. A grid of latitude and longitude isn't square on the ground: a degree of
longitude spans 111 km at the equator and 56 km at 60° north, so a distance taken from the
degrees themselves would be wrong away from the equator.

## Sources

- Veness, C., "Calculate distance and bearing between two Latitude/Longitude points",
  www.movable-type.co.uk/scripts/latlong.html. The formula, the Earth's mean radius of 6,371 km,
  the error of treating the Earth as a sphere, and that the formula holds for small distances.
- Wikipedia, "Haversine formula", en.wikipedia.org/wiki/Haversine_formula. The formula with the
  arcsine, and why the law of cosines is weaker for places close together.
