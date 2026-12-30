# The real tables

## anes96, 50 folds, 10 columns

| Model | Folds | Squared loss | Less the plain model's, percent of it | 95%, for folds that overlap | Better in, repeats | Columns read |
| --- | --- | --- | --- | --- | --- | --- |
| the new rule | 50 | 0.066376 | -4.6 | -13.0 to +3.8 | 10 of 10 | 4.5 |
| the new rule, no proof asked | 50 | 0.066376 | -4.6 | -13.0 to +3.8 | 10 of 10 | 4.5 |
| 41's search | 50 | 0.068505 | -1.5 | -9.6 to +6.6 | 7 of 10 | 5.1 |
| 41's search, a ridge at the end | 50 | 0.068375 | -1.7 | -9.7 to +6.3 | 7 of 10 | 5.2 |
| a ridge on every column, and more | 50 | 0.066971 | -3.7 | -9.9 to +2.5 | 9 of 10 | 10.0 |
| the new rule, always as short as pays | 50 | 0.066376 | -4.6 | -13.0 to +3.8 | 10 of 10 | 4.5 |
| 41's one model | 50 | 0.070496 | +1.4 | -6.1 to +8.8 | 3 of 10 |  |
| the new one model | 50 | 0.067284 | -3.3 | -12.3 to +5.8 | 8 of 10 |  |
| plain | 50 | 0.069557 | +0.0 | +0.0 to +0.0 | 0 of 10 |  |
| ridge | 50 | 0.069557 | +0.0 | +0.0 to +0.0 | 0 of 10 |  |
| Codex's loop | 50 | 0.065341 | -6.1 | -12.7 to +0.6 | 10 of 10 |  |
| today's Toolbox | 10 | 0.074037 | +7.3 | -21.4 to +35.9 | 0 of 2 | 10.9 |
| a boosting | 50 | 0.073106 | +5.1 | -2.3 to +12.5 | 0 of 10 |  |
| average | 50 | 0.24353 | +250.1 | +227.2 to +273.0 | 0 of 10 |  |
| plain, every row | 50 | 0.069332 | -0.3 | -3.0 to +2.4 | 8 of 10 |  |

What the new rule served: one 42, set 6, ridge 2

## diabetes, 30 folds, 10 columns

| Model | Folds | Squared loss | Less the plain model's, percent of it | 95%, for folds that overlap | Better in, repeats | Columns read |
| --- | --- | --- | --- | --- | --- | --- |
| the new rule | 30 | 3041.8 | -0.1 | -2.8 to +2.5 | 4 of 6 | 9.0 |
| the new rule, no proof asked | 30 | 3041.8 | -0.1 | -2.8 to +2.5 | 4 of 6 | 9.0 |
| 41's search | 30 | 3095.3 | +1.6 | -4.8 to +8.1 | 1 of 6 | 8.1 |
| 41's search, a ridge at the end | 30 | 3092.5 | +1.5 | -5.0 to +8.0 | 0 of 6 | 8.1 |
| a ridge on every column, and more | 30 | 3031.7 | -0.5 | -2.9 to +2.0 | 6 of 6 | 10.0 |
| the new rule, always as short as pays | 30 | 3047.2 | +0.0 | -2.5 to +2.6 | 3 of 6 | 8.1 |
| 41's one model | 30 | 3471.2 | +14.0 | -1.6 to +29.6 | 0 of 6 |  |
| the new one model | 30 | 3061.4 | +0.5 | -2.3 to +3.3 | 3 of 6 |  |
| plain | 30 | 3045.9 | +0.0 | +0.0 to +0.0 | 0 of 6 |  |
| ridge | 30 | 3040 | -0.2 | -1.1 to +0.7 | 4 of 6 |  |
| Codex's loop | 30 | 3045.3 | -0.0 | -0.1 to +0.1 | 5 of 6 |  |
| today's Toolbox | 10 | 3400.4 | +9.8 | -6.0 to +25.6 | 0 of 2 | 10.6 |
| a boosting | 30 | 3334.9 | +9.5 | -1.4 to +20.4 | 0 of 6 |  |
| average | 30 | 5949.6 | +95.3 | +71.4 to +119.3 | 0 of 6 |  |
| plain, every row | 30 | 3011.4 | -1.1 | -4.0 to +1.7 | 6 of 6 |  |

What the new rule served: one 19, slopes 8, ridge 3

## fair, 10 folds, 8 columns

| Model | Folds | Squared loss | Less the plain model's, percent of it | 95%, for folds that overlap | Better in, repeats | Columns read |
| --- | --- | --- | --- | --- | --- | --- |
| the new rule | 10 | 0.17991 | -2.1 | -2.8 to -1.3 | 2 of 2 | 5.0 |
| the new rule, no proof asked | 10 | 0.17991 | -2.1 | -2.8 to -1.3 | 2 of 2 | 5.0 |
| 41's search | 10 | 0.18003 | -2.0 | -2.8 to -1.2 | 2 of 2 | 5.1 |
| 41's search, a ridge at the end | 10 | 0.18003 | -2.0 | -2.8 to -1.2 | 2 of 2 | 5.1 |
| a ridge on every column, and more | 10 | 0.18057 | -1.7 | -2.3 to -1.1 | 2 of 2 | 8.1 |
| the new rule, always as short as pays | 10 | 0.17991 | -2.1 | -2.8 to -1.3 | 2 of 2 | 5.0 |
| 41's one model | 10 | 0.18003 | -2.0 | -2.8 to -1.2 | 2 of 2 |  |
| the new one model | 10 | 0.17991 | -2.1 | -2.8 to -1.3 | 2 of 2 |  |
| plain | 10 | 0.18368 | +0.0 | +0.0 to +0.0 | 0 of 2 |  |
| ridge | 10 | 0.18368 | +0.0 | +0.0 to +0.0 | 0 of 2 |  |
| Codex's loop | 10 | 0.18053 | -1.7 | -2.4 to -1.1 | 2 of 2 |  |
| today's Toolbox | 5 | 0.1822 | -0.6 | -1.9 to +0.6 | 1 of 1 | 8.8 |
| a boosting | 10 | 0.18251 | -0.6 | -1.8 to +0.6 | 2 of 2 |  |
| average | 10 | 0.21854 | +19.0 | +15.8 to +22.2 | 0 of 2 |  |
| plain, every row | 10 | 0.18337 | -0.2 | -0.4 to +0.0 | 2 of 2 |  |

What the new rule served: one 10

## modechoice, 50 folds, 7 columns

| Model | Folds | Squared loss | Less the plain model's, percent of it | 95%, for folds that overlap | Better in, repeats | Columns read |
| --- | --- | --- | --- | --- | --- | --- |
| the new rule | 50 | 0.072182 | -45.4 | -59.3 to -31.5 | 10 of 10 | 5.1 |
| the new rule, no proof asked | 50 | 0.072182 | -45.4 | -59.3 to -31.5 | 10 of 10 | 5.1 |
| 41's search | 50 | 0.076933 | -41.8 | -56.3 to -27.4 | 10 of 10 | 5.6 |
| 41's search, a ridge at the end | 50 | 0.076933 | -41.8 | -56.3 to -27.4 | 10 of 10 | 5.6 |
| a ridge on every column, and more | 50 | 0.078412 | -40.7 | -51.5 to -29.9 | 10 of 10 | 7.1 |
| the new rule, always as short as pays | 50 | 0.072267 | -45.3 | -59.3 to -31.4 | 10 of 10 | 5.1 |
| 41's one model | 50 | 0.084589 | -36.0 | -48.2 to -23.9 | 10 of 10 |  |
| the new one model | 50 | 0.086609 | -34.5 | -44.5 to -24.5 | 10 of 10 |  |
| plain | 50 | 0.13221 | +0.0 | +0.0 to +0.0 | 0 of 10 |  |
| ridge | 50 | 0.13221 | +0.0 | +0.0 to +0.0 | 0 of 10 |  |
| Codex's loop | 50 | 0.095512 | -27.8 | -40.6 to -14.9 | 10 of 10 |  |
| today's Toolbox | 10 | 0.036015 | -72.7 | -82.9 to -62.4 | 2 of 2 | 7.3 |
| a boosting | 50 | 0.054176 | -59.0 | -66.7 to -51.3 | 10 of 10 |  |
| average | 50 | 0.1875 | +41.8 | +33.8 to +49.8 | 0 of 10 |  |
| plain, every row | 50 | 0.13035 | -1.4 | -3.8 to +1.0 | 9 of 10 |  |

What the new rule served: set 35, one 11, slopes 4

## randhie, 10 folds, 9 columns

| Model | Folds | Squared loss | Less the plain model's, percent of it | 95%, for folds that overlap | Better in, repeats | Columns read |
| --- | --- | --- | --- | --- | --- | --- |
| the new rule | 10 | 20.335 | +0.4 | -1.1 to +1.8 | 0 of 2 | 7.3 |
| the new rule, no proof asked | 10 | 20.335 | +0.4 | -1.1 to +1.8 | 0 of 2 | 7.3 |
| 41's search | 10 | 20.318 | +0.3 | -0.9 to +1.4 | 1 of 2 | 7.0 |
| 41's search, a ridge at the end | 10 | 20.318 | +0.3 | -0.9 to +1.4 | 1 of 2 | 7.0 |
| a ridge on every column, and more | 10 | 20.359 | +0.5 | -0.9 to +1.8 | 0 of 2 | 9.0 |
| the new rule, always as short as pays | 10 | 20.333 | +0.3 | -1.1 to +1.8 | 0 of 2 | 7.1 |
| 41's one model | 10 | 20.246 | -0.1 | -0.3 to +0.1 | 2 of 2 |  |
| the new one model | 10 | 20.247 | -0.1 | -0.3 to +0.1 | 2 of 2 |  |
| plain | 10 | 20.264 | +0.0 | +0.0 to +0.0 | 0 of 2 |  |
| ridge | 10 | 20.264 | -0.0 | -0.0 to +0.0 | 2 of 2 |  |
| Codex's loop | 10 | 20.259 | -0.0 | -0.3 to +0.2 | 2 of 2 |  |
| today's Toolbox | 5 | 22.714 | +12.1 | -1.0 to +25.2 | 0 of 1 | 1.4 |
| a boosting | 10 | 19.873 | -1.9 | -3.2 to -0.7 | 2 of 2 |  |
| average | 10 | 21.385 | +5.5 | +2.6 to +8.4 | 0 of 2 |  |
| plain, every row | 10 | 20.248 | -0.1 | -0.3 to +0.1 | 2 of 2 |  |

What the new rule served: one 5, set 3, slopes 2

## star98, 50 folds, 20 columns

| Model | Folds | Squared loss | Less the plain model's, percent of it | 95%, for folds that overlap | Better in, repeats | Columns read |
| --- | --- | --- | --- | --- | --- | --- |
| the new rule | 50 | 0.0077492 | -9.6 | -24.8 to +5.7 | 10 of 10 | 12.0 |
| the new rule, no proof asked | 50 | 0.0077492 | -9.6 | -24.8 to +5.7 | 10 of 10 | 12.0 |
| 41's search | 50 | 0.0082734 | -3.4 | -21.1 to +14.2 | 8 of 10 | 6.8 |
| 41's search, a ridge at the end | 50 | 0.0081488 | -4.9 | -22.9 to +13.1 | 8 of 10 | 7.4 |
| a ridge on every column, and more | 50 | 0.0075999 | -11.3 | -25.8 to +3.2 | 10 of 10 | 20.0 |
| the new rule, always as short as pays | 50 | 0.0077126 | -10.0 | -25.7 to +5.8 | 10 of 10 | 9.5 |
| 41's one model | 50 | 0.0084546 | -1.3 | -22.8 to +20.2 | 6 of 10 |  |
| the new one model | 50 | 0.0077897 | -9.1 | -24.7 to +6.5 | 10 of 10 |  |
| plain | 50 | 0.0085683 | +0.0 | +0.0 to +0.0 | 0 of 10 |  |
| ridge | 50 | 0.0076836 | -10.3 | -24.8 to +4.1 | 10 of 10 |  |
| Codex's loop | 50 | 0.0078884 | -7.9 | -20.8 to +4.9 | 10 of 10 |  |
| today's Toolbox | 10 | 0.0090186 | -1.3 | -19.0 to +16.3 | 1 of 2 | 20.0 |
| a boosting | 50 | 0.0090662 | +5.8 | -18.3 to +29.9 | 2 of 10 |  |
| average | 50 | 0.034177 | +298.9 | +217.5 to +380.2 | 0 of 10 |  |
| plain, every row | 50 | 0.0082627 | -3.6 | -11.3 to +4.2 | 10 of 10 |  |

What the new rule served: one 44, ridge 6

## wisconsin, 30 folds, 30 columns

| Model | Folds | Squared loss | Less the plain model's, percent of it | 95%, for folds that overlap | Better in, repeats | Columns read |
| --- | --- | --- | --- | --- | --- | --- |
| the new rule | 30 | 0.020961 | +0.7 | -2.2 to +3.6 | 1 of 6 | 29.0 |
| the new rule, no proof asked | 30 | 0.020961 | +0.7 | -2.2 to +3.6 | 1 of 6 | 29.0 |
| 41's search | 30 | 0.12378 | +494.5 | +27.1 to +961.9 | 0 of 6 | 14.5 |
| 41's search, a ridge at the end | 30 | 0.020819 | +0.0 | +0.0 to +0.0 | 0 of 6 | 30.0 |
| a ridge on every column, and more | 30 | 0.020819 | -0.0 | -0.3 to +0.3 | 3 of 6 | 30.0 |
| the new rule, always as short as pays | 30 | 0.021688 | +4.2 | -9.0 to +17.4 | 1 of 6 | 23.8 |
| 41's one model | 30 | 0.2191 | +952.4 | +699.0 to +1205.7 | 0 of 6 |  |
| the new one model | 30 | 0.020968 | +0.7 | -2.2 to +3.6 | 1 of 6 |  |
| plain | 30 | 0.020819 | +0.0 | +0.0 to +0.0 | 0 of 6 |  |
| ridge | 30 | 0.020819 | +0.0 | +0.0 to +0.0 | 0 of 6 |  |
| Codex's loop | 30 | 0.020827 | +0.0 | -0.3 to +0.3 | 2 of 6 |  |
| today's Toolbox | 10 | 0.032978 | +57.7 | -22.6 to +138.0 | 0 of 2 | 30.0 |
| a boosting | 30 | 0.030658 | +47.3 | -3.5 to +98.1 | 0 of 6 |  |
| average | 30 | 0.23388 | +1023.4 | +975.6 to +1071.1 | 0 of 6 |  |
| plain, every row | 30 | 0.020049 | -3.7 | -21.1 to +13.7 | 5 of 6 |  |

What the new rule served: one 22, ridge 8
