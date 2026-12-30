# Two public tables, on the folds and fitting rows of Codex's study 51

## diabetes, 10 repeats of 5 folds

| Model or set | Squared loss | Lowest to highest | R² or AUC | Readable search better in | Its loss less this one's, percent |
| --- | --- | --- | --- | --- | --- |
| plain, every row | 3011.9 | 2968.3 to 3042.1 | 0.492 | 0 of 10 | +3.2 |
| 04 alone | 3027.8 | 2933.9 to 3181.6 | 0.489 | 1 of 10 | +2.6 |
| ridge | 3030.4 | 2984.2 to 3102.9 | 0.489 | 0 of 10 | +2.6 |
| Codex's loop | 3036.5 | 2983.2 to 3119.3 | 0.488 | 1 of 10 | +2.4 |
| plain | 3037.2 | 2983.2 to 3120.9 | 0.488 | 1 of 10 | +2.3 |
| plain, same rows | 3037.2 | 2983.2 to 3120.9 | 0.488 | 1 of 10 | +2.3 |
| both | 3104.1 | 3001.2 to 3195.3 | 0.477 | 0 of 10 | +0.1 |
| readable, beside a ridge | 3107 | 2991.1 to 3201.5 | 0.476 | 4 of 10 | +0.0 |
| readable | 3108 | 3001.2 to 3201.5 | 0.476 | 0 of 10 | +0.0 |
| three in a row | 3108 | 3001.2 to 3201.5 | 0.476 | 0 of 10 | +0.0 |
| guided, Codex's 51 | 3108.8 | 2996.8 to 3354.8 | 0.476 | 4 of 10 | -0.0 |
| black-box | 3321.1 | 3111.5 to 3649.8 | 0.440 | 10 of 10 | -6.4 |
| one model | 3454.5 | 3198.2 to 3795.7 | 0.417 | 10 of 10 | -10.0 |
| average | 5962.1 | 5931.4 to 6015 | -0.005 | 10 of 10 | -47.9 |

What the readable search served: held 11, plain 20, readable: one 19

## wisconsin, 10 repeats of 5 folds

| Model or set | Squared loss | Lowest to highest | R² or AUC | Readable search better in | Its loss less this one's, percent |
| --- | --- | --- | --- | --- | --- |
| plain, every row | 0.019823 | 0.018105 to 0.021901 | 0.995 | 0 of 10 | +419.8 |
| ridge | 0.020827 | 0.018168 to 0.022506 | 0.994 | 0 of 10 | +394.8 |
| plain, same rows | 0.020827 | 0.018168 to 0.022506 | 0.994 | 0 of 10 | +394.8 |
| Codex's loop | 0.020833 | 0.018175 to 0.022523 | 0.994 | 0 of 10 | +394.6 |
| readable, beside a ridge | 0.021242 | 0.018168 to 0.02363 | 0.993 | 0 of 10 | +385.1 |
| guided, Codex's 51 | 0.022587 | 0.018711 to 0.025777 | 0.993 | 0 of 10 | +356.2 |
| black-box | 0.031115 | 0.027449 to 0.034777 | 0.988 | 0 of 10 | +231.2 |
| both | 0.039382 | 0.031162 to 0.045829 | 0.974 | 0 of 10 | +161.7 |
| plain | 0.056588 | 0.034681 to 0.13265 | 0.962 | 3 of 10 | +82.1 |
| 04 alone | 0.067958 | 0.044282 to 0.090331 | 0.956 | 3 of 10 | +51.6 |
| three in a row | 0.093799 | 0.045641 to 0.17204 | 0.919 | 0 of 10 | +9.9 |
| readable | 0.10305 | 0.045641 to 0.18679 | 0.901 | 0 of 10 | +0.0 |
| one model | 0.22342 | 0.16666 to 0.23412 | 0.552 | 10 of 10 | -53.9 |
| average | 0.23393 | 0.23378 to 0.23412 | 0.498 | 10 of 10 | -56.0 |

What the readable search served: plain 19, readable 4, held 12, readable: one 15
