**Stops, most costly first**

1. `eda_helper/steps_prepare.py:557` — “The Split assigns only the rows after preparation to Training.” **Reread.** I expected to learn why I couldn’t compare Raw and Clean Training rows. At first I thought all rows left after preparation went into Training. I checked the definition of Split in `CONTEXT.md`.
2. `eda_helper/steps_prepare.py:596` — “Some Raw Training rows lack this column.” **Reread.** I couldn’t tell whether the column was absent from some source files or individual values were missing. I expected missing values to be counted.
3. `eda_helper/steps_prepare.py:580` — “Some Raw values of {partition} have no Split part.” **A moment.** I expected to hear which rows couldn’t be assigned. I had to connect the column values to the groups the rows belong to.

**Overclaims**

None in the comparison wording reviewed.
