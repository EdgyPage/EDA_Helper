# 01: The adversarial set, and what today's Toolbox makes of it

Type: research
Status: claimed
Blocked by: -

## Question

How often does explore find the shapes 0.7 is for, before anything is built?

[D03](../decisions.md#d03---what-counts-as-found-provisional) and [D23](../decisions.md#d23---pass-marks-for-the-adversarial-set). Extend 0.6's generator,
`tests/toolbox/shaped_studies.py`, and keep its columns of real shapes. Plant:

- one, two and three steps of transforms, each checked to be truly different from a shorter chain over the column's range;
- none, one, two and three breaks, bends and jumps, some past the 95th percentile, where rows are few;
- a queue, `r / (1 - r)`, and a load whose limit differs by site;
- one, two and three kinds of store, with different top Predictors, and a weekend that behaves differently;
- ratios with zeros, tiny and negative values below the line;
- nothing; ordinary lines; and lines with skewed or spreading errors, which must raise no alarm.

Number and yes/no Targets, with other Predictors present, and Studies with several rows a Unit. Signals of 5, 20 and 50%, at 1,200 and 5,000 rows.

## Done when

- The generator and its tests are in the repo, and wasn't changed after a result was seen.
- Today's Toolbox is scored on it: the curve (a correlation above 0.98 with the truth on fresh rows), the kind of shape, the
  breaks, the Segments and what is invented, with counts and intervals. What it has no way to say is marked so, not failed.
- The pass marks of D23 stand as written beforehand, and today's figures are beside them.

## Comments
