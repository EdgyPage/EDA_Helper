# Development, seeds that start with 51, diabetes and Wisconsin

Percent caught on made tables, squared loss on the public ones. Small runs, to drop what clearly loses. Folds of the public tables here are ours, but for the last table.

## Lines alone: why 03's rule fails, and what doesn't

Three plans with one driver (a line, a log, a bend read as a line), 6 tables a row. In brackets, columns read.

| Rows, Target, copies | A ridge on all | 03's proven lines | As many held-back lines as rows left out ask for |
| --- | --- | --- | --- |
| 1,200, a number, none | 76.8 (8) | 79.4 (1) | 79.6 (1) |
| the same, 3 copies at 0.95 | 72.9 (17) | 60.7 (1) | 79.1 (1) |
| the same, 3 copies at 0.99 | 73.3 (17) | 45.0 (1) | 78.7 (1) |
| the same, 10 copies at 0.8 | 65.4 (38) | 46.1 (1) | 79.4 (1) |
| 1,200, a yes in 10%, none | 75.9 (8) | 84.8 (1) | 84.8 (1) |
| the same, 1 copy at 0.95 | 75.4 (11) | 36.2 (1) | 84.8 (1) |
| the same, 10 copies at 0.8 | 56.9 (38) | 10.9 (0) | 84.9 (1) |

## Lines alone, on the public tables: how many columns can go

10 repeats of 5 folds. Loss less that of a ridge on every column, in percent of it.

| Way | Diabetes | Columns of 10 | Wisconsin | Columns of 30 |
| --- | --- | --- | --- | --- |
| 03's joint proof, held back | +6.1 (2 repeats) | 3.4 | +82.7 (2 repeats) | 12.0 |
| The first 4 asked for | +3.6 | 4 | +34.7 | 4 |
| The first 8 | -0.2 | 8 | +15.0 | 8 |
| The first 12 | | | +9.1 | 12 |
| The first 16 | | | +2.7 | 16 |
| The first 20 | | | +0.1 | 20 |
| As many as pay | +0.3 | 6.1 | +4.3 | 19.6 |
| All, unless the shorter is better by 0.5 standard errors | +0.4 | 6.6 | +4.2 | 21.9 |
| the same, by 1 | +0.2 | 7.7 | +0.3 | 25.2 |
| the same, by 2 | -0.1 | 9.2 | +0.0 | 29.9 |
| A lasso, its strength by folds | +0.0 (2 repeats) | 8.2 | +12.2 (2 repeats) | 13.0 |
| An elastic net, half and half | +0.1 (2 repeats) | 10.0 | +0.2 (2 repeats) | 24.6 |
| The rest of the columns as one block, held back by restricted likelihood | +0.4 (2 repeats) | 10.0 | +59.8 (2 repeats) | 30.0 |

A choice among four strengths of ridge gained nothing over a ridge of 1.

## The whole search

What each design served, with 41's rules at the end. 03 has 41's unheld plain reference. A yes in 2% wasn't run.

| Made tables | Tables | 03 (41's search) | As many as pay | All, unless the shorter is better by 1 | One column a group for splits | 03's proven columns first, then the same |
| --- | --- | --- | --- | --- | --- | --- |
| No copies, first set | 12 | 91.1 | 88.6 | 88.6 | 88.6 | |
| No copies, second set | 36 | 94.1 | | 92.8 | | |
| No copies, third set | 60 | 86.1 | | 85.9 | | 87.4 |
| 3 copies at 0.95 | 10 | 63.8 | 87.8 | 87.8 | 86.3 | |
| 3 copies at 0.95, another set | 16 | 66.3 | | 84.6 | | 85.7 |
| 1 copy at 0.8 | 16 | 81.4 | | 87.3 | | 88.6 |

- Without copies the new rule alone read 1 to 6 columns too many where a yes is in 10% at 1,200 rows, and lost up to 19 points in a table. The shortest within 0.5 or 1 standard error mended little (93.0).
  Keeping 03's proven columns unless another set beats them by 1 standard error mended it. By 0.5: 87.2 and 85.8, no different.
- Leaving near copies out of a split's lines didn't help. Dropped.
- A ridge on every column first, with the rest added: 4 tables, 84.2 against 95.5 for as many as pay.

**How sure the shorter model must be,** with 03's proven columns first, against every column (step 4):

| | Tables or folds | 41's search | Every column | 1 standard error | 1.5 | 2 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 copy at 0.8, caught | 14 | 81.7 | | 89.9 | 89.9 | 89.8 |
| 3 copies at 0.95, caught | 15 | 66.6 | | 86.3 | 86.3 | 85.9 |
| Diabetes, loss less the plain model's | 20 | +1.0% | -0.5% | -0.3% | -0.4% | -0.5% |
| Wisconsin | 20 | +359.5% | -0.0% | +3.7% | +0.5% | +0.5% |
| Wisconsin, columns read | 20 | | 30.0 | 24.4 | 29.4 | 29.4 |

1.5 was taken. The figures for the public tables are on Codex's folds. An earlier round had a fault for Units out of order (03's fewest rows for a stretch was read from the last row's Unit), which made tables and 41 never meet. It was mended before these.

**A ridge on 03's proven columns too?** 46's close columns, 1,200 rows, a number and a yes in 50% and 10%, 24 tables: 41's search 83.4; every column held by 1, 79.4; proven ones not held, 82.8. A weaker ridge as a second choice, 82.7; also in the splits, 82.9.
With 1 and 3 copies at 0.95, 17 tables: 63.4, 84.5, 84.5, 84.5 and 84.5. So proven columns aren't held back, and one strength is enough.

99 tables with nothing planted, 1,200 rows, for "all, unless", before 03's columns stood first. Found means a shape, ratio, split or slopes that vary.

| Proof asked of the model as a whole | Found | With a line counted |
| --- | --- | --- |
| none | 0% | 15% |
| better than the average on Validation | 0% | 5% |
| 1 standard error better on Training's left-out rows | 0% | 5% |
| both | 0% | 2% |
| 41's search, none | 1% | 9% |
