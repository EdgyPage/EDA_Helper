# Columns read from linked datasets

Level: Green Belt
Kind: Method
Runs as: `links.matches_of`, `links.summaries_of`, `links.evidence_of`
Source checked: yes

## What it is

A way to use a Predictor that sits in another dataset than the Target, such as the oven
temperature of each order's last bake. For each of the Target's rows, the Toolbox finds the other
dataset's rows with the same key, keeps those known before the row's cutoff, and reads the last
one. A row known exactly at the cutoff isn't read. It answers: what was already known elsewhere
about this row before its outcome?

## When the Toolbox runs or proposes it

explore runs it when no one Clean dataset holds a Target and every Predictor offered for it. It
needs no Decision. When one dataset holds them all, explore links nothing. effects reads
its Nodes' datasets by the same rules (see the entry on total-effect models). The key is
the Unit key unless the Run file's `links` names other columns. The cutoff is the outcome time,
or an earlier time that `links` names. The new column's name says where it came from:
`bakes_oven_temp_last_by_order_id` is `oven_temp` from the bakes, the last value known, linked by
`order_id`. To predict new rows with a model that reads such a column, give the new data a column
of that name, holding the last value known before each row's cutoff.

Where some Training rows have several rows of the other dataset to read, explore also summarizes
those rows. Each kind of summary is a Predictor list of its own, which adds it to `full`, the list
of every Predictor, with the last values. A list can add several columns: where the other dataset
has the number columns `oven_temp` and `trays`, `mean` adds the mean of each.

- `mean`, `lowest` and `highest`: of each number column, over the values that are present;
- `count`: how many rows there are, 0 where there are none;
- `time_since_last`: how long before the cutoff the last row was known, in hours, or in whole
  days where a time has only a date. A dataset has no `time_since_last` where nothing says when
  its rows were known: it has no date column, or the Target's dataset has no outcome time.

The search tries each list, and a Family takes one where it is shown better than `full` on the
Validation rows. Where the two can't be compared, such as when no fit on `full` could be scored,
the Family takes the list with the smallest loss, and the run warns you (see "The guided search").
The summaries read the same rows as the last value: one dated the cutoff's own day, where either
has no hour, is read too, and the run warns you (see below).

A Unit with no row to read has a `count` of 0, and its other summaries are missing. In place of a
missing one, in new data too, the models read the Training median, with a column that marks those
rows. The interaction
screen and the rote features don't read the summaries, and neither do the one-Predictor tests and
the Predictor screens. The summaries' columns are named the same way:
`bakes_oven_temp_mean_by_order_id`, `bakes_count_by_order_id`, and
`bakes_hours_since_last_by_order_id` or, in whole days, `bakes_days_since_last_by_order_id`. To
predict new rows with a model that reads one, give the new data that column too.

## What it assumes, and how the Toolbox checks

- **The cutoff isn't later than the outcome.** Where the Run file names no outcome time, explore
  reads the date that prepare split the data on, and the Report asks you to check it.
  With neither, it refuses a dataset that has times: name the outcome's time column or, if the
  dataset's values never change, set `fixed` to true for it in `links`.
- **The key names the same thing in both datasets.** No check settles this. The Toolbox shows how
  many rows match. It also shows how often a match was known in time, beside the mean of the
  same share over 19 shuffles of the keys. It marks keys that do no better than shuffled ones, keys that look written
  two ways and keys that look used again for something else. Where it marks a link, check the
  key before you use the link's columns.
- **The time column says when the values became known.** Unless the Run file's `links` names it as
  `known_at`, explore reads the dataset's end time where a Causal graph names one, else the date
  that prepare split it on, else its first date column. Where another of its dates is later on
  some rows, the Run plan and the Report warn you and count those rows: name the right column.
- **A row dated the outcome's own day was known before it.** Where a row and the cutoff share a day and
  one of them has only a date, with no hour, their order isn't known. The Toolbox takes your dataset as
  meant, reads the row, and warns you once for each dataset, with how many Training rows read such a row.
  If the row was in fact written after the outcome, the scores can look better than they would on new
  rows. To be surer, name a `known_at` column that holds times of day, and, where the outcome has only a
  date, an outcome time column that does. A row dated a later day than the outcome is never read.
- **A dataset with no times never changes.** The run goes on without such a dataset's columns, and
  warns you, until the Run file's `links` sets `fixed` to true for it.
- **No linked column gives the Target away.** Where explore fits models, the Run plan's leakage
  checks measure these columns as the run reads them, on at most 100,000 of the Target's rows. The
  plan says which checks ran for each Target. A run that stops before any model measures none of
  them. A column with no warning isn't shown to be safe, so check yourself that nothing recorded
  after the outcome is in them.
- **The Target's own columns were known before the outcome.** No link checks this. The Run plan lists
  each one as not known, unless you name it in the Run file's `columns.known_times` or its own dates
  are later than the outcome's. Name the date it was known, and the plan compares that date with the
  outcome's (see the leakage audit entry).

## Its effect size, and how to read it

It gives counts, not an effect size. Suppose the Report says that, of 900 orders, 7 had no key,
11 had no match and 13 had a match only after the cutoff. Then 869 orders have an oven
temperature, and the other 31 keep their place with it missing. Suppose too that the orders read
6 distinct rows of the sites. Then the data holds 6 separate values of each site column, not 900,
so an interval on such a column may be too narrow and its p-value too small.

## What it can't tell you

Whether the key is right: two datasets both numbered from 1 match in full by chance. Nor whether a
column's earlier values matter in a way that no summary holds, such as their order or a steady
rise. A model can read one kind of summary, not two together. Where no Family takes a list, that
doesn't show that the list is useless, only that the data didn't show that it helps.

## Sources

- pandas documentation, merge_asof, pandas.pydata.org/docs/reference/api/pandas.merge_asof.html, for the last-known match: its "backward" search selects the last row whose key is less than or equal to the left row's, and `allow_exact_matches=False` keeps only strictly earlier rows.
