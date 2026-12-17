# Beginner reader, round 1: the first wording of items 1, 3, 4 and 5

Read the uncommitted diff before item 2, as a Green Belt analyst, against the code and the
tables beside each sentence. Advisory.

## Verdict

Sentences 1 and 3 read right on the example data; 2 reads right; 4 reads right on the
example, but its hard-coded "10" would disagree with a table of fewer sets.

## Stops, and what changed for each

1. Effects' Source line, "625 left out (missing late or a value its model needs)".
   - "its model" has no single referent: one model per exposure and graph. The line gives the
     model that used the most rows, which the reader never sees. Changed to "(by the model
     that used the most, missing late or another value it reads)".
   - "missing late" first reads as English. Kept: the Source line names columns bare
     everywhere ("missing delivery_days or site").
   - The line says "rows" where `n` counts Units. Not changed here; the effects run's
     `DrawnFor` sets the noun for every graph of the run.
2. The VIF sentence, 'Its flag reads "over 5" for a VIF worth a look, and "10 or more" for a
   serious one.'
   - Which of GVIF, GVIF^(1/(2 df)) and VIF the flag reads. Changed to 'The flag reads the
     VIF column: "over 5" is worth a look, and "10 or more" is serious.'
3. The centre-line note.
   - "each counting once whatever its rows" too compressed (the costliest stop). Changed to
     "each subgroup weighing the same however many rows it holds", and the mean over all rows
     says a subgroup of more rows weighs more there.
   - A trivial gap (0.1743 against 0.1744) would print the note. Kept: any gap the two
     numbers show as written is one a reader would ask about.
4. The missing-patterns caption.
   - "The 10 most common sets" over a table of 4. Changed to "The most common sets of columns
     missing together, at most 10".
   - "in the set of every column it misses" can read as several sets. Changed to "in the one
     set made of all the columns it misses".
   - "past the 10 listed" read as unclear. Changed to "in rarer sets, past the 10 listed".

No sentence claims a cause, a certainty or a size-free "significant".
