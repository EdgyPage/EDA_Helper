# Notes handed to 0.7

What 0.6 found and left for the next version. Nothing here is decided or built. Add to it as 0.6 closes.

## The transform funnel

The user, 2026-12-25: "I think tightening up our transform funnel may be better served by another version". Today a skewed
column's transform is prepare's Proposal alone, chosen without the Target, and no stage of the search tries one. 0.6's
[42](../eda-helper-v0.6/issues/42-models-pick-their-scaling.md) adds scaling and normalizing for the models that need it, and
stops there. For 0.7, one funnel from a raw column to the forms worth trying, each judged on Validation:

- **Logs.** Checked 2026-12-25 on `dev` at `c4cbeaf`, on six made shapes at 500, 5,000 and 50,000 rows:
  - A power that is a log in all but name does become the log. Where no standard power lies inside the interval, the nearest
    is proposed, so powers of about -0.5 to 0.25 give the log.
  - That can go too far: at a best power of 0.22, the log turned a skew of 2.6 into -1.3, which is itself past the limit of
    1 that calls for a transform, and it was still proposed. The power 0.22 itself, or a square root, may serve better.
  - A column with one zero or negative value never gets a log. It gets Yeo-Johnson at its exact power (-0.14 on counts with
    zeros), and never `log(1 + x)`, on purpose, since the added 1 depends on the column's units. A small number on the
    column's own scale in the zero's place (0.6's D28) would allow a real log.
- **Ratios:** the forms that [43](../eda-helper-v0.6/issues/43-the-search-on-data-shaped-like-real-data.md) measures and 0.6
  doesn't build.
- **Order:** a transform before a product or a ratio is another feature than one after it. Nothing compares the two.

## Left out of 0.6 on purpose

- A time-to-event Target in effects, by a Cox model with the drawn graph's adjustment set.
- Making an experiment's design, where today the Toolbox reads one the person made.
- Reading events as rows, or in sequence, in place of one row a Unit.
