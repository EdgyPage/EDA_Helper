"""Features from a text column: its terms, each term's rows by level, and TF-IDF
(term frequency-inverse document frequency) components, read from a sample of its rows."""

# The rows of a text column read, at most.
SAMPLE_ROWS = 200_000
# The terms kept, by default, and the range an analyst may set.
TERMS = 50
TERMS_RANGE = (10, 200)
# A term is kept only where it appears in at least this many rows and Units.
TERM_FLOOR_ROWS = 50
TERM_FLOOR_UNITS = 20
# A term is shown only where at least this many rows and Units hold it, so no one is named.
PRIVACY_ROWS = 20
PRIVACY_UNITS = 5
# The terms shown for each level of a category.
TERMS_PER_LEVEL = 15
# The TF-IDF components a model reads.
TFIDF_COMPONENTS = 20
