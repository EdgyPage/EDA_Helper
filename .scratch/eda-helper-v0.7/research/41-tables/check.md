# The second calculation, by `check.py`

```
codex    both less black-box                n   84   +17.57 (+14.56 to +20.57)
codex    readable less 04                       n   84    +3.93 (+2.16 to +5.70)
codex    readable less black-box                n   84   +17.57 (+14.56 to +20.57)
codex    readable less both                     n   84    +0.00 (+0.00 to +0.00)
codex    readable less codex                    n   84    +3.01 (+2.24 to +3.79)
codex    readable less one                      n   84   +24.39 (+20.84 to +27.94)
codex    readable less plain                    n   84   +37.23 (+33.70 to +40.76)
codex    readable less row                      n   84    +1.40 (+0.54 to +2.26)
planted  both less black-box                n  552   +33.42 (+29.87 to +36.97)
planted  readable less 04                       n  552    +3.89 (+2.21 to +5.57)
planted  readable less black-box                n  552   +33.38 (+29.83 to +36.93)
planted  readable less both                     n  552    -0.04 (-0.10 to +0.02)
planted  readable less codex                    n  552   +14.31 (+12.10 to +16.52)
planted  readable less grid, audited            n   46   +13.02 (+8.60 to +17.45)
planted  readable less grid, free               n   46    +6.78 (+3.70 to +9.86)
planted  readable less grid, heavier charge     n   46    +2.41 (-0.07 to +4.90)
planted  readable less grid, same rules         n   46    +3.48 (+0.86 to +6.10)
planted  readable less one                      n  552   +22.08 (+19.81 to +24.35)
planted  readable less plain                    n  552   +44.81 (+41.85 to +47.77)
planted  readable less row                      n  552    +2.04 (+1.29 to +2.78)
repeats  both less black-box                n   72   +21.27 (+17.01 to +25.53)
repeats  readable less 04                       n   72    +3.69 (+0.68 to +6.70)
repeats  readable less black-box                n   72   +21.27 (+17.01 to +25.53)
repeats  readable less both                     n   72    +0.00 (+0.00 to +0.00)
repeats  readable less codex                    n   72   +10.03 (+6.39 to +13.68)
repeats  readable less one                      n   72   +15.36 (+9.46 to +21.27)
repeats  readable less plain                    n   72   +43.50 (+36.04 to +50.97)
repeats  readable less row                      n   72    +1.57 (+0.01 to +3.12)
nothing: found in 8/600, 1.33% (0.58 to 2.61)
nothing units: found in 3/120, 2.50% (0.52 to 7.13)
```

## Columns moved about, 16 tables, three orders each

Percent caught in each order.

- a_product=boolean=0; ours: 95.2 / 95.2 / 95.2; boosting: 52.6 / 52.6 / 52.6; codex: 69.0 / 65.6 / 65.6; largest move of a forecast of ours; 0
- a_product=boolean=1; ours: 95.7 / 95.7 / 95.7; boosting: 30.5 / 30.5 / 30.5; codex: 83.1 / 57.9 / 57.9; largest move of a forecast of ours; 0
- a_product=numeric=0; ours: 95.9 / 95.9 / 95.9; boosting: 59.8 / 59.8 / 59.8; codex: 90.6 / 90.6 / 90.6; largest move of a forecast of ours; 6.6e-14
- a_product=numeric=1; ours: 96.4 / 96.4 / 96.4; boosting: 65.5 / 65.5 / 65.5; codex: 90.1 / 90.1 / 90.1; largest move of a forecast of ours; 1.2e-14
- a_ratio_in_one_kind=boolean=0; ours: 99.7 / 99.7 / 99.7; boosting: 72.3 / 72.3 / 72.3; codex: 92.4 / 84.2 / 86.7; largest move of a forecast of ours; 0
- a_ratio_in_one_kind=boolean=1; ours: 96.8 / 96.8 / 96.8; boosting: 72.5 / 72.5 / 72.5; codex: 91.0 / 82.2 / 82.2; largest move of a forecast of ours; 1.1e-15
- a_ratio_in_one_kind=numeric=0; ours: 99.5 / 99.5 / 99.5; boosting: 79.2 / 79.2 / 79.2; codex: 94.1 / 80.9 / 80.9; largest move of a forecast of ours; 1.5e-14
- a_ratio_in_one_kind=numeric=1; ours: 99.4 / 99.4 / 99.4; boosting: 77.4 / 77.4 / 77.4; codex: 93.7 / 84.5 / 84.5; largest move of a forecast of ours; 0
- ratio_with_a_bend=boolean=0; ours: 97.9 / 97.9 / 97.9; boosting: 67.7 / 67.7 / 67.7; codex: 91.5 / 91.5 / 52.7; largest move of a forecast of ours; 0
- ratio_with_a_bend=boolean=1; ours: 98.1 / 98.1 / 98.1; boosting: 76.4 / 76.4 / 76.4; codex: 86.2 / 86.2 / 59.2; largest move of a forecast of ours; 3.3e-16
- ratio_with_a_bend=numeric=0; ours: 99.4 / 99.4 / 99.4; boosting: 88.0 / 88.0 / 88.0; codex: 98.8 / 98.8 / 98.8; largest move of a forecast of ours; 0
- ratio_with_a_bend=numeric=1; ours: 99.7 / 99.7 / 99.7; boosting: 90.7 / 90.7 / 90.7; codex: 91.3 / 86.2 / 91.3; largest move of a forecast of ours; 0
- two_kinds_of_store=boolean=0; ours: 99.0 / 99.0 / 99.0; boosting: 79.1 / 79.1 / 79.1; codex: 93.2 / 93.2 / 93.2; largest move of a forecast of ours; 2.9e-15
- two_kinds_of_store=boolean=1; ours: 98.5 / 98.5 / 98.5; boosting: 81.3 / 81.3 / 81.3; codex: 94.6 / 94.6 / 94.6; largest move of a forecast of ours; 0
- two_kinds_of_store=numeric=0; ours: 99.3 / 99.3 / 99.3; boosting: 86.2 / 86.2 / 86.2; codex: 95.9 / 95.9 / 95.9; largest move of a forecast of ours; 7.4e-15
- two_kinds_of_store=numeric=1; ours: 99.5 / 99.5 / 99.5; boosting: 88.5 / 88.5 / 88.5; codex: 97.5 / 97.5 / 97.5; largest move of a forecast of ours; 1.2e-14
- ours: mean [98.13 98.13 98.13], the largest gap between orders 0.00, tables that move over 0.5: 0 of 16
- boosting: mean [72.99 72.99 72.99], the largest gap between orders 0.00, tables that move over 0.5: 0 of 16
- codex: mean [90.8  86.24 82.6 ], the largest gap between orders 38.88, tables that move over 0.5: 9 of 16
