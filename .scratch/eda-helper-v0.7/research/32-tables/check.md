# A second calculation from the raw results

By `check.py`, with none of the code of `summary.py`. The end is written set/held back, in standard errors.

```
caught 81.48

all
  rule less ('strict', '1') +3.11 (+2.37 to +3.92), n 1000, median +0.00, better 154, worse 53
  rule less ('all', '1') +1.21 (+0.78 to +1.68), n 1000, median +0.00, better 159, worse 25
  rule less ('together 2', '1') +0.10 (-0.22 to +0.42), n 1000, median +0.00, better 59, worse 37
  rule less ('any', '0') +1.30 (+0.21 to +2.75), n 1000, median +0.00, better 126, worse 67
  rule less ('any', '0/1') +0.25 (-0.40 to +1.04), n 1000, median +0.00, better 52, worse 55
  rule less ('any', '0.5/1') -0.19 (-0.51 to +0.09), n 1000, median +0.00, better 20, worse 26
  rule less ('any', '1.645') +1.03 (+0.52 to +1.54), n 1000, median +0.00, better 70, worse 24

without a yes in 2%
  rule less ('strict', '1') +2.89 (+2.12 to +3.70), n 750, median +0.00, better 120, worse 41
  rule less ('all', '1') +0.90 (+0.48 to +1.36), n 750, median +0.00, better 128, worse 21
  rule less ('together 2', '1') -0.03 (-0.33 to +0.29), n 750, median +0.00, better 46, worse 30
  rule less ('any', '0') -0.41 (-0.84 to -0.00), n 750, median +0.00, better 83, worse 59
  rule less ('any', '0/1') -0.71 (-1.12 to -0.34), n 750, median +0.00, better 26, worse 48
  rule less ('any', '0.5/1') -0.45 (-0.80 to -0.13), n 750, median +0.00, better 10, worse 23
  rule less ('any', '1.645') +1.16 (+0.75 to +1.59), n 750, median +0.00, better 57, worse 12

the same, 1200
  rule less ('strict', '1') +5.28 (+3.94 to +6.69), n 375, median +0.00, better 83, worse 15
  rule less ('all', '1') +0.69 (+0.01 to +1.39), n 375, median +0.00, better 61, worse 15
  rule less ('together 2', '1') -0.46 (-0.94 to -0.03), n 375, median +0.00, better 20, worse 19
  rule less ('any', '0') -0.81 (-1.68 to -0.08), n 375, median +0.00, better 53, worse 36
  rule less ('any', '0/1') -1.29 (-2.11 to -0.58), n 375, median +0.00, better 20, worse 34
  rule less ('any', '0.5/1') -0.78 (-1.51 to -0.17), n 375, median +0.00, better 9, worse 14
  rule less ('any', '1.645') +1.73 (+0.98 to +2.53), n 375, median +0.00, better 30, worse 7

the same, 5000
  rule less ('strict', '1') +0.49 (-0.02 to +1.06), n 375, median +0.00, better 37, worse 26
  rule less ('all', '1') +1.10 (+0.62 to +1.69), n 375, median +0.00, better 67, worse 6
  rule less ('together 2', '1') +0.40 (+0.06 to +0.86), n 375, median +0.00, better 26, worse 11
  rule less ('any', '0') -0.01 (-0.18 to +0.15), n 375, median +0.00, better 30, worse 23
  rule less ('any', '0/1') -0.12 (-0.26 to +0.01), n 375, median +0.00, better 6, worse 14
  rule less ('any', '0.5/1') -0.11 (-0.21 to -0.03), n 375, median +0.00, better 1, worse 9
  rule less ('any', '1.645') +0.59 (+0.30 to +0.94), n 375, median +0.00, better 27, worse 5

               found     n  taken  routed  held
rule   end                                    
any    0        150  2000     44      12   167
       0.5/1     26  2000     44       9    11
       0/1       47  2000     44      13    35
       1         25  2000     44       5    13
       1.645      9  2000     44       1     0
strict 0        134  2000      3       1   167
       0.5/1     11  2000      3       1    11
       0/1       29  2000      3       1    36
       1         14  2000      3       1    13
       1.645      1  2000      3       0     0

set served where one model is right, 12 plans
 end
0        6/480
0.5/1    4/480
0/1      7/480
1        4/480
1.645    3/480
Name: served, dtype: object

24 Studies picked at random, run again by an earlier call of the same script: identical in every value, 24 of 24
```
