## Beginner reader — ticket 35

I read the public help, the explore notebook, the shared warning, the guide and the change notes. I rendered the changed Model cards in memory on samples of the example orders. I did not run a full Workflow.

### Stops

- `eda_helper/report_explore_cards.py:119–120, 133` and `docs/guide/approximate-kernel-svm.md:30–31` — “The fit used 360 kernel columns.” “Fitted on every complete Training row, n = 1,200” **Stuck.** The guide’s example gives 200 columns for 1,200 rows. I requested 450. Random oversampling brought 1,080 no and 120 yes rows to 2,160 fitting rows. That explains 360, but I couldn’t recover that count from the card.
- `eda_helper/report_explore_cards.py:134` — “The solver took 1,000, 1,000 and 1,000 iterations in the three calibration folds, in order.” **A reread.** On 75 rows I wondered whether all three fits settled. I needed the separate warning to learn that the solver had trouble. The reason for using only 75 columns was clear.
- `eda_helper/rules.json:758` — “For a Target of classes, the fit may use fewer kernel columns.” **A moment.** I wondered where to check how many it used. The change notes pointed me to the Model card.
- `CHANGES.md:11–12` — “With fewer than about 6,000 Training rows, picks and scores can differ from 0.4’s.” **A reread.** I expected the change to depend on my whole Training set. The guide helped me see that my `rows` setting can give the model a smaller sample.

### Claims beyond the numbers

`docs/guide/approximate-kernel-svm.md:67–68` — “A score above the linear SVM’s or the linear SVR’s says the bends help.” This existing sentence treats any difference as convincing. I’d also read a larger prediction error as worse. I found no such claim in the new Report or guide sentences.

### Three costliest stops

1. Reconciling 360 columns with 1,200 reported rows after oversampling.
2. Knowing whether three counts of 1,000 mean the fits settled.
3. Working out which row count matters when comparing versions.
