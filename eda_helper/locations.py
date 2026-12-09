"""Locations: rows placed by latitude and longitude, gathered into hexagons, grid cells and
clusters, and the distance between places."""

# A hexagon is drawn only with at least this many rows.
HEXAGON_FLOOR_ROWS = 10
# The side of a grid cell, in kilometres.
GRID_CELL_KM = 50
# The most clusters of places looked for.
MOST_CLUSTERS = 20
# Two places this close, in kilometres, are checked as the same place.
NEAR_KM = 1
