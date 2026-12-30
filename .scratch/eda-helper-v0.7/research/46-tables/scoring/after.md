## Codex's loop with its break places moved, less as written

- all: +0.4 (-0.1 to +1.0) on 585
- 5,000 rows: +0.7 (-0.0 to +1.7) on 300
- 1,200 rows: +0.1 (-0.3 to +0.6) on 285
- plans that bend in one column: +0.1 (-0.9 to +0.9) on 48

## The grid's part

- grid, free all -0.1 (-4.5 to +3.6) | without parity of two numbers +3.9 (+0.9 to +8.0)
- grid, audited all +2.0 (-2.7 to +8.7) | without parity of two numbers +5.8 (+1.1 to +12.3)
- grid, same rules all -0.1 (-5.2 to +6.6) | without parity of two numbers +4.0 (-0.6 to +10.1)
- grid, heavier charge all +0.5 (-4.9 to +7.1) | without parity of two numbers +4.6 (-0.0 to +10.5)

## Failures by kind of Target and rows

| Rows | Target | Fair tables | Failures | right at first, failed later | picked and pruned | proposed, not picked | never proposed | kept, drawn roughly | Median caught |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5,000 | a number | 75 | 16 | 2 | 1 |  | 7 | 6 | 95.6 |
| 5,000 | a yes in 50% | 75 | 27 | 4 | 3 |  | 11 | 9 | 92.1 |
| 5,000 | a yes in 10% | 75 | 31 | 4 | 3 | 4 | 14 | 6 | 92.2 |
| 5,000 | a yes in 2% | 73 | 51 | 3 | 3 | 12 | 23 | 10 | 77.2 |
| 1,200 | a number | 75 | 46 | 2 | 8 | 3 | 16 | 17 | 82.4 |
| 1,200 | a yes in 50% | 75 | 55 | 3 | 9 | 6 | 20 | 17 | 76.6 |
| 1,200 | a yes in 10% | 73 | 51 | 4 | 5 | 8 | 27 | 7 | 82.1 |
| 1,200 | a yes in 2% | 55 | 42 | 2 |  |  | 40 |  | 60.5 |

## The meter that fails from Validation on

- 9 of 24 served the average, 10 a model that reads the meter, 5 one that doesn't
- those three caught [-0.2, 29.2, 94.0]
- the one model's percent caught fell by over 30 points from Training to Validation in 18 of 24 here, and in 10 of 561 elsewhere (this uses the truth, so a Report can't)

## A second ratio

- served models with ratios of two or more pairs: 1 of 42

## Our numbers, exactly

| The number moved | Less as it is | Tables whose answer changed | The largest change | Without parity of two numbers |
| --- | --- | --- | --- | --- |
| as it is | +0.0000 (+0.0000 to +0.0000) | 0 |  | +0.00 |
| places tried (24), lower | +0.3012 (-0.1406 to +1.0921) | 3 | +21.6 product, 3 deep | +0.32 |
| places tried (24), higher | +1.7565 (-0.1929 to +5.3032) | 5 | +96.0 parity, two numbers | +0.24 |
| Units in a stretch (30, or 2% of rows), lower | +0.2975 (-0.1253 to +1.0814) | 4 | +21.6 product, 3 deep | +0.31 |
| Units in a stretch (30, or 2% of rows), higher | +0.3447 (+0.0002 to +1.1014) | 4 | +21.6 product, 3 deep | +0.36 |
| Units in a part (60, or 5 a constant), lower | +0.0000 (+0.0000 to +0.0000) | 0 |  | +0.00 |
| Units in a part (60, or 5 a constant), higher | +0.7722 (-2.1866 to +4.5422) | 2 | +96.0 parity, two numbers | -0.79 |
| the trigger (20%), lower | +0.0000 (+0.0000 to +0.0000) | 0 |  | +0.00 |
| the trigger (20%), higher | +1.5242 (+0.0000 to +4.9668) | 1 | +96.0 parity, two numbers | +0.00 |
| charge a constant (2), lower | +0.1027 (-0.8422 to +1.4648) | 10 | +32.5 missing, two meanings | +0.11 |
| charge a constant (2), higher | -2.2937 (-6.1785 to +0.4041) | 9 | -83.0 parity, two flags | -2.41 |
| columns tried for a split (6), lower | +0.0000 (+0.0000 to +0.0000) | 0 |  | +0.00 |
| columns tried for a split (6), higher | +0.0000 (+0.0000 to +0.0000) | 0 |  | +0.00 |
| powers in the ladder (7), lower | -0.3905 (-1.2536 to +0.0018) | 4 | -24.6 rate, 3 deep | -0.41 |
| powers in the ladder (7), higher | -0.0269 (-0.0909 to +0.0010) | 4 | -1.7 several at once, 4 | -0.03 |
| yeses for a ratio or a split (40, 20 a part), lower | -0.0072 (-0.0233 to +0.0000) | 1 | -0.5 missing, two meanings | -0.01 |
| yeses for a ratio or a split (40, 20 a part), higher | -1.7136 (-5.2238 to +0.0000) | 2 | -83.0 parity, two flags | -1.80 |
