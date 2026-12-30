# Cost

| Rows |  | Search, sharing with those above it | Tables | Fits | Passes | Boostings | CPU seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1200 | planted | readable | 276 | 137.4 | 52.2 | 0.0 | 1.8 |
| 1200 | planted | black | 276 | 6.7 | 1.8 | 5.2 | 0.4 |
| 1200 | planted | both | 276 | 0.0 | 0.0 | 1.5 | 0.1 |
| 1200 | planted | both, more | 276 | 1.1 | 1.6 | 0.0 | 0.0 |
| 1200 | planted | row | 276 | 185.2 | 42.7 | 0.0 | 1.2 |
| 1200 | planted | 04 | 276 | 174.1 | 37.6 | 0.0 | 0.4 |
| 1200 | planted | codex | 276 | 7.6 | 0.0 | 0.0 | 0.1 |
| 1200 | nothing | readable | 300 | 29.4 | 13.9 | 0.0 | 0.7 |
| 1200 | nothing | black | 300 | 1.4 | 0.8 | 3.3 | 0.2 |
| 1200 | nothing | both | 300 | 0.0 | 0.0 | 0.2 | 0.0 |
| 1200 | nothing | both, more | 300 | 0.0 | 0.0 | 0.0 | 0.0 |
| 1200 | nothing | row | 300 | 76.7 | 13.0 | 0.0 | 0.6 |
| 1200 | nothing | 04 | 300 | 73.6 | 11.9 | 0.0 | 0.1 |
| 1200 | nothing | codex | 300 | 1.4 | 0.0 | 0.0 | 0.0 |
| 5000 | planted | readable | 276 | 452.2 | 137.1 | 0.0 | 8.6 |
| 5000 | planted | black | 276 | 15.4 | 3.3 | 7.8 | 1.2 |
| 5000 | planted | both | 276 | 0.0 | 0.0 | 2.5 | 0.2 |
| 5000 | planted | both, more | 276 | 7.8 | 5.3 | 0.0 | 0.1 |
| 5000 | planted | row | 276 | 397.2 | 98.6 | 0.0 | 3.8 |
| 5000 | planted | 04 | 276 | 345.1 | 80.4 | 0.0 | 1.5 |
| 5000 | planted | codex | 276 | 13.4 | 0.0 | 0.0 | 0.4 |
| 5000 | planted | grid | 46 | 90,662,602.9 | 0.0 | 0.0 | 83.0 |
| 5000 | nothing | readable | 300 | 40.9 | 17.8 | 0.0 | 3.2 |
| 5000 | nothing | black | 300 | 2.8 | 1.1 | 4.1 | 0.5 |
| 5000 | nothing | both | 300 | 0.0 | 0.0 | 0.3 | 0.0 |
| 5000 | nothing | both, more | 300 | 0.0 | 0.0 | 0.0 | 0.0 |
| 5000 | nothing | row | 300 | 84.4 | 15.7 | 0.0 | 1.5 |
| 5000 | nothing | 04 | 300 | 81.5 | 14.6 | 0.0 | 0.5 |
| 5000 | nothing | codex | 300 | 1.7 | 0.0 | 0.0 | 0.1 |

| Rows | Search, run by itself (planted) | Tables | Fits | Passes | Boostings | CPU seconds |
| --- | --- | --- | --- | --- | --- | --- |
| 1200 | readable | 92 | 127.9 | 50.9 | 0.0 | 1.8 |
| 5000 | readable | 92 | 430.0 | 126.8 | 0.0 | 8.5 |
| 1200 | black | 92 | 11.4 | 2.8 | 5.1 | 1.6 |
| 5000 | black | 92 | 22.8 | 4.9 | 7.7 | 6.4 |
| 1200 | both | 92 | 85.1 | 36.7 | 3.4 | 1.8 |
| 5000 | both | 92 | 287.5 | 89.2 | 5.4 | 7.8 |

## Growing below a split that didn't pay

|  | Search | Tables | Splits grown | Kept | Kept, though alone they lost | Fits under splits taken away | Fits past the first split | Kept, by depth |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| planted | readable | 552 | 603 | 426 | 17 | 12% | 12% | 1: 287 of 337, 2: 132 of 204, 3: 6 of 49, 4: 1 of 11, 5: 0 of 2 |
| planted | black | 552 | 179 | 83 | 4 | 15% | 11% | 1: 50 of 108, 2: 32 of 66, 3: 0 of 4, 4: 1 of 1 |
| nothing | readable | 600 | 76 | 2 | 0 | 13% | 2% | 1: 1 of 62, 2: 1 of 11, 3: 0 of 3 |
| nothing | black | 600 | 4 | 0 | 0 | 1% | 0% | 1: 0 of 4 |


The same rows asked twice, by any of the searches: 261 of 2,116 branches in 552 planted tables, past the first, that all share.

## Growth: each search by itself on the same four tables a step

| Axis | Step | readable: fits and passes, boostings, CPU seconds, branches | black-box: fits and passes, boostings, CPU seconds, branches | all three: fits and passes, boostings, CPU seconds, branches | three in a row: fits and passes, boostings, CPU seconds, branches |
| --- | --- | --- | --- | --- | --- |
| rows | 1,250 rows | 361.5, 0.0, 2.3, 6.5 | 21.2, 9.2, 1.8, 2.0 | 419.8, 15.2, 3.1, 7.5 | 293.0, 0.0, 1.7, 1.0 |
| rows | 2,500 rows | 374.0, 0.0, 3.4, 4.0 | 16.2, 5.0, 2.4, 1.0 | 380.5, 9.0, 4.0, 4.0 | 389.0, 0.0, 2.9, 1.0 |
| rows | 5,000 rows | 352.8, 0.0, 6.0, 5.0 | 32.8, 9.2, 4.6, 2.0 | 389.0, 13.8, 7.6, 6.0 | 345.8, 0.0, 5.0, 1.0 |
| rows | 10,000 rows | 542.5, 0.0, 11.8, 4.0 | 47.2, 11.8, 9.0, 2.5 | 621.0, 15.0, 14.5, 4.5 | 527.0, 0.0, 9.8, 1.0 |
| columns | 7 number columns, 2,500 rows | 374.0, 0.0, 3.3, 4.0 | 16.2, 5.0, 2.4, 1.0 | 380.5, 9.0, 4.0, 4.0 | 389.0, 0.0, 2.8, 1.0 |
| columns | 13 number columns, 2,500 rows | 461.0, 0.0, 9.1, 4.5 | 43.5, 9.2, 7.3, 2.0 | 544.2, 13.5, 10.6, 5.0 | 404.0, 0.0, 7.5, 1.0 |
| columns | 25 number columns, 2,500 rows | 500.5, 0.0, 27.4, 4.0 | 42.8, 7.2, 22.3, 1.5 | 530.8, 10.2, 29.9, 4.0 | 431.0, 0.0, 21.2, 1.0 |
