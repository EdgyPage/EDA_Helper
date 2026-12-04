# Beginner reader: periods' Report (ticket 46)

The reader (`.claude/agents/beginner-reader.md`, Opus) read two rendered periods' Reports from
ticket 42's steps, each dumped to text: `planted` (two years of weekly staffing at two sites,
four planted Periods at north, south flat with a Lead) and `flat` (30 weeks at day grain, a
weekend difference, one unusual week). Line numbers point into those dumps (P and F), which
lived in `<scratchpad>` and are not kept. It edited nothing. Its report, lightly cleaned,
ordered by how long each item held it:

## Stuck

1. **Recurring Periods called tested when they weren't.** The Lineage of
   `recurring_period_staffing` says "the Periods found ... and kept by their test", while every
   claim about them says "not tested on a held-out year". Each still cites "Method: The
   held-out-year test of recurring Periods", and both were proposed and accepted. It couldn't
   tell whether a test ran. This claims more than the evidence shows.
2. **The Leads intro said no Lead, then a Lead appeared.** "...which a periods run never opens,
   so periods raises no Lead and explore does" was followed by south's Lead; only on a third
   read did the clause read as "with three or more years".
3. **The south Lead's numbers.** "90th-percentile error 8.45 here, against 6.37 overall" has no
   unit and no interval; it shows n = 882, but each site has 441 rows; "every model" and
   "quantile_median (full), one of the always-run models" are never explained; the Leads
   table's `gap_closed_by_columns` is -0.20, and a negative share made no sense.

## Reread

4. **The planted control chart.** 73 of its 105 weeks are flagged and no sentence says so; "a
   week beyond its limits is unusual" reads oddly then. Its n = 105 against the bands' 104
   weeks. The I-MR guide entry says the Toolbox "refuses a week of more than one value" and
   uses X-bar charts for larger weeks, but this I-MR chart plots week means of 42 rows.
5. **The test sentence.** "take 60% off one Period's cost, how far apart the weeks within
   Periods are": the definition after the comma took a reread each time; "did as well" means
   "did at least as well".
6. **The in-sample effects table.** Its caption's n = 26,208 is six times the data, summing the
   rows column. Its `interval_method` reads "block bootstrap of 52 weeks within each Period",
   but 52 is both Periods together.
7. **Day groups** carry p = 0.005 but no size in volume's units, and cite the held-out-year test
   for what is a split into earlier and later weeks.
8. **The Test ledger** says p-values are adjusted by Holm's "over this Objective's declared
   hypotheses", but no Objective appears in the Report; the Period tests' adjusted cells are
   empty.

## A moment

9. The Run plan's acceptance reads "because The groups below the floors are expected.."; it
   shows in `flat`, which has no Grouping column; "This run's Report will have 4 sections" is in
   the future tense after the run.
10. The timeline says "to the week of 2024-07-22" while the Proposal says "2024-07-28".
11. At day grain the text still says "each at least 3 weeks long" and "more than a week away";
    "each cell the median of a block of 2 days" is never explained.
12. South, one Period, lists each year's own Periods and "The years found different numbers of
    Periods", as if the count were the only reason none recurs.
13. Each claim is printed up to four times (Summary, search, Target section, Proposal); the
    south test twice in the Summary alone.

## Claiming more than the numbers show

- "kept by their test" for recurring Periods that weren't tested (item 1).
- "No column in this run accounts for it" beside the unusual week: nothing tested a column
  against it; the heading "Weeks the data can't explain" overclaims the same way.
- The day groups "held", with p = 0.005 and no size in business units.
- "every model misses by more", with no interval or unit beside 8.45 against 6.37.

## What ticket 46 did about it

The reader only advises; the user decides. In ticket 46's own file:

- Item 2: the Leads intro is now split, saying a periods run on three or more years raises no
  Lead.
- Item 4: each control chart now says how many of its weeks lie beyond the limits of its first
  panel, and, when more than one in four do, that the weeks differ by more than their own
  spread, as Periods would make them.

Everything else is written by ticket 42's steps, 29's tests, 36's Leads, 38's shell or 41's
guide entries, and is handed on in ticket 46's Comments.
