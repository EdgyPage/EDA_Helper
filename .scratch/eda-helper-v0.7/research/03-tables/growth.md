# 03: how the cost grows, by `growth.py`

`cpu` is seconds of the process's own time, `search` and `test` the values worked through.

| Along | Planted | Method | What | At each size | Times, each doubling | Power (lowest to highest Study) |
|---|---|---|---|---|---|---|
| breaks | any | procedure | cpu | 0.12, 0.389, 0.581, 0.915, 5.59 | by 0, 1, 2, 3, 8 breaks | |
| breaks | any | procedure | search | 0, 1.35e+07, 4.23e+07, 1.02e+08, 7.4e+08 | by 0, 1, 2, 3, 8 breaks | |
| breaks | any | procedure | test | 1.02e+09, 2.33e+09, 2.58e+09, 3.01e+09, 3.88e+09 | by 0, 1, 2, 3, 8 breaks | |
| breaks | any | procedure | fits | 6, 123, 267, 490, 1.44e+03 | by 0, 1, 2, 3, 8 breaks | |
| breaks | any | grid | cpu | 17.1, 14.7, 21, 29.4, 95.3 | by 0, 1, 2, 3, 8 breaks | |
| breaks | any | grid | search | 1.32e+09, 1.15e+09, 1.69e+09, 3.07e+09, 1.09e+10 | by 0, 1, 2, 3, 8 breaks | |
| breaks | any | grid | test | 2.8e+09, 2.68e+09, 2.51e+09, 2.5e+09, 2.68e+09 | by 0, 1, 2, 3, 8 breaks | |
| breaks | any | grid | fits | 9.85e+05, 7.53e+05, 1.06e+06, 1.66e+06, 4.04e+06 | by 0, 1, 2, 3, 8 breaks | |
| predictors | nothing | procedure | cpu | 0.0247, 0.0482, 0.0964, 0.233 | 1.9, 2.0, 2.4 | 1.08 (1.00 to 1.21) |
| predictors | nothing | procedure | search | 0, 0, 0, 0 | 0.0, 0.0, 0.0 | 0.00 (0.00 to 0.00) |
| predictors | nothing | procedure | test | 2.42e+08, 5.48e+08, 1.16e+09, 2.38e+09 | 2.3, 2.1, 2.1 | 1.10 (1.05 to 1.16) |
| predictors | nothing | procedure | fits | 6, 11, 21, 41 | 1.8, 1.9, 2.0 | 0.93 (0.93 to 0.93) |
| predictors | nothing | grid | cpu | 2.33, 4.86, 12.1, 39.7 | 2.1, 2.5, 3.3 | 1.36 (1.32 to 1.46) |
| predictors | nothing | grid | search | 1.4e+08, 3.75e+08, 1.12e+09, 3.72e+09 | 2.7, 3.0, 3.3 | 1.58 (1.55 to 1.66) |
| predictors | nothing | grid | test | 6.42e+08, 2.84e+09, 1.18e+10, 4.82e+10 | 4.4, 4.1, 4.1 | 2.08 (2.01 to 2.18) |
| predictors | nothing | grid | fits | 4.46e+05, 9.82e+05, 2.01e+06, 4.05e+06 | 2.2, 2.0, 2.0 | 1.06 (0.99 to 1.16) |
| predictors | one bend | procedure | cpu | 0.151, 0.211, 0.349, 0.602 | 1.4, 1.7, 1.7 | 0.66 (0.59 to 0.81) |
| predictors | one bend | procedure | search | 3.14e+06, 4.32e+06, 7.15e+06, 1.22e+07 | 1.4, 1.7, 1.7 | 0.66 (0.61 to 0.77) |
| predictors | one bend | procedure | test | 5.74e+08, 1.19e+09, 2.71e+09, 5.46e+09 | 2.1, 2.3, 2.0 | 1.09 (0.99 to 1.20) |
| predictors | one bend | procedure | fits | 114, 124, 156, 200 | 1.1, 1.3, 1.3 | 0.27 (0.22 to 0.40) |
| predictors | one bend | grid | cpu | 4.23, 7.2, 16.6, 45.4 | 1.7, 2.3, 2.7 | 1.16 (1.07 to 1.26) |
| predictors | one bend | grid | search | 2.43e+08, 5.14e+08, 1.34e+09, 4.1e+09 | 2.1, 2.6, 3.1 | 1.37 (1.30 to 1.45) |
| predictors | one bend | grid | test | 6.27e+08, 2.77e+09, 1.17e+10, 4.78e+10 | 4.4, 4.2, 4.1 | 2.09 (1.97 to 2.17) |
| predictors | one bend | grid | fits | 7.24e+05, 1.24e+06, 2.27e+06, 4.31e+06 | 1.7, 1.8, 1.9 | 0.87 (0.77 to 1.03) |
| rows | nothing | procedure | cpu | 0.0286, 0.0677, 0.118, 0.247 | 2.4, 1.8, 2.1 | 1.03 (0.87 to 1.14) |
| rows | nothing | procedure | search | 0, 0, 0, 0 | 0.0, 0.0, 0.0 | -0.00 (-0.00 to -0.00) |
| rows | nothing | procedure | test | 2.42e+08, 5.37e+08, 9.34e+08, 2.06e+09 | 2.2, 1.7, 2.2 | 1.01 (0.96 to 1.06) |
| rows | nothing | procedure | fits | 6, 6, 6, 6 | 1.0, 1.0, 1.0 | 0.00 (0.00 to 0.00) |
| rows | nothing | grid | cpu | 2.99, 4.74, 8.95, 20.1 | 1.6, 1.9, 2.2 | 0.92 (0.88 to 0.95) |
| rows | nothing | grid | search | 1.4e+08, 2.97e+08, 5.53e+08, 1.06e+09 | 2.1, 1.9, 1.9 | 0.97 (0.89 to 1.08) |
| rows | nothing | grid | test | 6.42e+08, 1.6e+09, 2.61e+09, 5.77e+09 | 2.5, 1.6, 2.2 | 1.02 (0.95 to 1.12) |
| rows | nothing | grid | fits | 4.46e+05, 5.36e+05, 4.34e+05, 4.5e+05 | 1.2, 0.8, 1.0 | -0.03 (-0.17 to 0.11) |
| rows | one bend | procedure | cpu | 0.151, 0.223, 0.397, 0.982 | 1.5, 1.8, 2.5 | 0.89 (0.81 to 0.97) |
| rows | one bend | procedure | search | 3.14e+06, 6.4e+06, 1.35e+07, 3.18e+07 | 2.0, 2.1, 2.4 | 1.11 (1.04 to 1.18) |
| rows | one bend | procedure | test | 5.74e+08, 1.25e+09, 2.33e+09, 5.36e+09 | 2.2, 1.9, 2.3 | 1.05 (0.91 to 1.13) |
| rows | one bend | procedure | fits | 114, 117, 123, 145 | 1.0, 1.1, 1.2 | 0.11 (0.04 to 0.18) |
| rows | one bend | grid | cpu | 3.99, 6.36, 16.3, 39.3 | 1.6, 2.6, 2.4 | 1.14 (1.02 to 1.24) |
| rows | one bend | grid | search | 2.43e+08, 5.3e+08, 1.15e+09, 2.51e+09 | 2.2, 2.2, 2.2 | 1.13 (1.06 to 1.18) |
| rows | one bend | grid | test | 6.27e+08, 1.42e+09, 2.68e+09, 4.83e+09 | 2.3, 1.9, 1.8 | 0.98 (0.82 to 1.06) |
| rows | one bend | grid | fits | 7.24e+05, 7.79e+05, 7.53e+05, 8.63e+05 | 1.1, 1.0, 1.1 | 0.08 (-0.03 to 0.24) |
| rows | three bends | procedure | cpu | 0.329, 0.443, 1.09, 1.98 | 1.3, 2.5, 1.8 | 0.91 (0.85 to 0.96) |
| rows | three bends | procedure | search | 2.07e+07, 4.38e+07, 1.02e+08, 2.02e+08 | 2.1, 2.3, 2.0 | 1.11 (1.05 to 1.17) |
| rows | three bends | procedure | test | 7.89e+08, 1.36e+09, 3.01e+09, 5.84e+09 | 1.7, 2.2, 1.9 | 0.98 (0.93 to 1.03) |
| rows | three bends | procedure | fits | 401, 428, 490, 490 | 1.1, 1.1, 1.0 | 0.11 (0.07 to 0.15) |
| rows | three bends | grid | cpu | 8.42, 13.5, 38.5, 90.6 | 1.6, 2.8, 2.4 | 1.18 (1.13 to 1.22) |
| rows | three bends | grid | search | 6.72e+08, 1.41e+09, 3.07e+09, 8e+09 | 2.1, 2.2, 2.6 | 1.18 (1.10 to 1.23) |
| rows | three bends | grid | test | 8.57e+08, 1.21e+09, 2.5e+09, 5.69e+09 | 1.4, 2.1, 2.3 | 0.92 (0.83 to 1.05) |
| rows | three bends | grid | fits | 1.64e+06, 1.57e+06, 1.66e+06, 2.02e+06 | 1.0, 1.1, 1.2 | 0.10 (-0.02 to 0.17) |
