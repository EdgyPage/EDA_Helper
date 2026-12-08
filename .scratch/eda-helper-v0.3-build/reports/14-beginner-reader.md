I read the three guide entries, the public method docstrings and messages, and the synthetic examples. Tickets 22 and 32 own the Workflow wiring. I could assess the examples and method output. The notebook, Report, and Graph menu remain to be read once wired.

### Reading stops

- `learning-curves.md:30–33` — **Stuck.** “Resamples whole Validation Units” sent me to `CONTEXT.md:251`. A concrete example would explain why both fits are scored on the same resampled orders, and why comparing the two plotted intervals answers a different question.
- `learning-curves.md:21` and `understanding.py:427` — **Reread.** “As available” and “At least two measured Training sizes” left me wondering why a 13,000-row dataset showed only 12,500. Say that the curve tries preset sizes, subject to model limits. The fit-failure and cap warnings already name the affected size and give a reason.
- `learning-curves.md:37–38,48` — **Reread.** “A rising score” sounds like improvement after listing three measures. Lower median miss and log loss are better, while higher AUC is better.
- `learning-curves.md:11–12` — **Reread.** “Data preparation from the original Training part” left me checking whether each smaller fit recalculates fills. Say that every size reuses the fill values and pooled categories chosen from the full Training part.
- `understanding.py:286–287` — **Moment.** “Doesn't fit this model curve” leaves two possible fixes. Say whether the Predictor is nonnumeric or absent from the fitted model.

### Claims that read too broadly

- `understanding.py:431` — “No measurable gain from more rows.” Name the last two measured sizes and the Validation measure. An interval that includes zero can also include improvements worth acting on.
- `permutation-importance.md:42–43` — “The model can use one Predictor when the other is shuffled.” The group result shows that shuffling them together hurt more. Substitution is one possible explanation.

The delivery example kept model behavior distinct from real-world cause.

**Top three stops** were the paired Validation interval, the missing Training size, and the direction of score improvement.
