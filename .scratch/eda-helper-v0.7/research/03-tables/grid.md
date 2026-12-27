# 03: beside the naive grid, by `grid_summary.py`

## Percent caught on fresh rows, of 100 for the true function

| Studies | n | Procedure | Grid | Difference | | Median difference | Better, worse by over 0.5 |
|---|---|---|---|---|---|---|---|
| **18 plans, 5,000 rows, 20%** | 180 | 98.4 (97.5 to 99.0) | 72.6 (23.5 to 98.1) | +25.79 (+0.47 to +75.39) | **exceeds** | +0.04 | 57, 14 |
| Everything planted | 452 | 96.5 (95.6 to 97.3) | 47.2 (-40.7 to 96.5) | +49.29 (+0.07 to +137.77) | **exceeds** | +0.01 | 130, 54 |
| line | 10 | 99.8 (99.7 to 99.9) | 99.8 (99.7 to 99.9) | +0.00 (+0.00 to +0.00) | **matches** | +0.00 | 0, 0 |
| curve | 60 | 99.5 (99.3 to 99.6) | 99.4 (99.1 to 99.6) | +0.08 (-0.10 to +0.31) | **matches** | -0.00 | 7, 3 |
| bend | 80 | 98.4 (97.9 to 98.8) | 98.7 (98.4 to 99.0) | -0.31 (-0.78 to +0.03) | not decided | +0.00 | 7, 11 |
| jump | 40 | 97.0 (93.3 to 98.9) | -18.8 (-237.9 to 95.8) | +115.74 (+1.74 to +335.75) | **exceeds** | +1.80 | 34, 1 |
| bend and jump | 10 | 98.8 (98.1 to 99.4) | 95.8 (94.4 to 96.9) | +3.05 (+1.86 to +4.53) | **exceeds** | +2.86 | 9, 0 |
| number | 90 | 99.3 (99.1 to 99.4) | 48.7 (-49.5 to 99.0) | +50.54 (+0.29 to +148.74) | **exceeds** | +0.00 | 27, 6 |
| yes/no | 90 | 97.6 (95.9 to 98.6) | 96.5 (94.4 to 98.0) | +1.03 (+0.11 to +2.44) | **exceeds** | +0.10 | 30, 8 |
| 1,200 rows, 20% | 108 | 93.5 (91.2 to 95.3) | -70.2 (-399.9 to 94.8) | +163.72 (-1.90 to +493.06) | not decided | +0.00 | 33, 24 |
| 5,000 rows, 5% | 72 | 95.0 (93.5 to 96.3) | 94.8 (93.6 to 95.8) | +0.21 (-0.61 to +0.90) | not decided | +0.02 | 23, 11 |
| 5,000 rows, 50% | 72 | 97.1 (93.7 to 99.5) | 97.9 (95.7 to 99.2) | -0.79 (-3.45 to +0.71) | not decided | +0.00 | 17, 4 |

## Rates beside the grid's

| Rate | Studies | Procedure | Grid | Difference, points | |
|---|---|---|---|---|---|
| Right curve, whole | 18 plans | 171/180, 95% (91 to 97) | 157/180, 87% (82 to 91) | +7.8 (+2.8 to +12.8) | **exceeds** |
| Right curve, own column | 18 plans | 173/180, 96% (92 to 98) | 170/180, 94% (90 to 97) | +1.7 (-1.7 to +5.0) | not decided |
| Right number of breaks | 18 plans | 160/180, 89% (83 to 93) | 161/180, 89% (84 to 93) | -0.6 (-5.0 to +3.9) | not decided |
| Placed within 8 | 18 plans | 157/180, 87% (82 to 91) | 155/180, 86% (80 to 90) | +1.1 (-3.3 to +5.6) | not decided |
| Right kind | 18 plans | 161/180, 89% (84 to 93) | 147/180, 82% (75 to 87) | +7.8 (+2.8 to +13.3) | **exceeds** |
| Takeoff within 10 | 18 plans | 98/108, 91% (84 to 95) | 98/108, 91% (84 to 95) | +0.0 (-4.6 to +4.6) | not decided |
| Every takeoff, no more | 18 plans | 83/108, 77% (68 to 84) | 80/108, 74% (65 to 81) | +2.8 (-2.8 to +8.3) | not decided |
| None where none | 18 plans | 72/72, 100% (95 to 100) | 72/72, 100% (95 to 100) | +0.0 (+0.0 to +0.0) | **matches** |
| Right curve, whole | everything planted | 375/452, 83% (79 to 86) | 351/452, 78% (74 to 81) | +5.3 (+2.0 to +8.6) | **exceeds** |
| Right curve, own column | everything planted | 393/452, 87% (84 to 90) | 392/452, 87% (83 to 90) | +0.2 (-2.4 to +2.9) | not decided |
| Right number of breaks | everything planted | 372/452, 82% (79 to 86) | 357/452, 79% (75 to 82) | +3.3 (+0.2 to +6.4) | **exceeds** |
| Placed within 8 | everything planted | 359/452, 79% (75 to 83) | 340/452, 75% (71 to 79) | +4.2 (+1.3 to +7.3) | **exceeds** |
| Right kind | everything planted | 377/452, 83% (80 to 87) | 335/452, 74% (70 to 78) | +9.3 (+6.0 to +12.6) | **exceeds** |
| Takeoff within 10 | everything planted | 220/272, 81% (76 to 85) | 221/272, 81% (76 to 85) | -0.4 (-3.7 to +3.3) | not decided |
| Every takeoff, no more | everything planted | 178/272, 65% (60 to 71) | 181/272, 67% (61 to 72) | -1.1 (-4.8 to +2.6) | not decided |
| None where none | everything planted | 180/180, 100% (98 to 100) | 179/180, 99% (97 to 100) | +0.6 (+0.0 to +1.7) | **matches** |

## Something found where nothing is planted

| Target | Procedure | Grid, with the same gate | Grid, by the criterion alone |
|---|---|---|---|
| number | 0/20, 0% (0 to 16) | 0/20, 0% (0 to 16) | 2/20, 10% (3 to 30) |
| yes/no | 0/20, 0% (0 to 16) | 0/20, 0% (0 to 16) | 1/20, 5% (1 to 24) |
| both | 0/40, 0% (0 to 9) | 0/40, 0% (0 to 9) | 3/40, 8% (3 to 20) |

## Search, a table of Predictors

| Studies | Seconds, procedure | Seconds, grid | Times less | Fits and passes, procedure | Fits, grid | Passes, grid |
|---|---|---|---|---|---|---|
| nothing planted | 0.12 | 11.0 | 91 | 9 | 678,041 | 2,989 |
| **18 plans, 5,000 rows, 20%** | 0.65 | 22.7 | 35 | 275 | 1,310,414 | 5,146 |
| Everything planted | 0.60 | 22.2 | 37 | 245 | 1,307,873 | 5,116 |
| line | 0.17 | 19.1 | 109 | 28 | 1,264,371 | 4,903 |
| curve | 0.53 | 22.9 | 44 | 147 | 1,352,463 | 5,309 |
| bend | 0.71 | 24.4 | 34 | 311 | 1,388,481 | 5,408 |
| jump | 0.66 | 19.3 | 29 | 333 | 1,134,373 | 4,551 |
| bend and jump | 0.69 | 23.9 | 35 | 364 | 1,492,400 | 5,638 |
| number | 0.50 | 16.0 | 32 | 189 | 921,433 | 3,619 |
| yes/no | 0.80 | 29.5 | 37 | 360 | 1,699,394 | 6,674 |
| 1,200 rows, 20% | 0.16 | 5.1 | 32 | 187 | 1,158,520 | 4,608 |
| 5,000 rows, 5% | 0.80 | 29.7 | 37 | 211 | 1,163,974 | 4,619 |
| 5,000 rows, 50% | 1.04 | 39.2 | 38 | 339 | 1,625,883 | 6,163 |
