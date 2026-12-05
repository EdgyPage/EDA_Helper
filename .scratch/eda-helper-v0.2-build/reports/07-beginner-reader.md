# Beginner reader: build ticket 07

Run on the uncommitted change against `8c3b198`, on the newest Opus, over the numbers a person
reads that now go through `text.number_text`: a Proposal's percents (`column_types.py`), the
graphs' axis labels, level shares, Q-Q correlation and percent, the association heatmap's
values and key (`charts_distributions.py`), and the Report's size warning (`report.py`). It was
given the before and after forms and read `number_text` and its callers. It ran no Workflow.
Its report, then what changed in answer.

## Stops

1. **Axis labels, `y_axis` and `x_axis`.** **Stuck: a regression.** With `_tick_text` gone, a
   fine step at a large value is rounded away: ticks 1000.5, 1001, 1001.5, 1002 read "1,000,
   1,001, 1,002, 1,002", two grid lines with one label and each label off by half a step; a
   step of 0.25 near 100 reads "100, 100.2, 100.5, 100.8, 101", spacing that looks uneven. A
   Green Belt reading a histogram of a tight-tolerance measure would misread the scale.
2. **Q-Q correlation and heatmap values near 1.** **A reread:** 0.99996 prints "1", under "1
   for a straight line", which reads as an exact fit; −0.996 prints "−1". The old "1.0000" and
   "−1.00" at least looked rounded.
3. **A p-value at the threshold.** **A reread:** 0.049996 prints "0.05".
4. **Scientific notation with a true minus.** **A moment:** 1.2e-05 prints "1.2e−05", and a
   number with U+2212 won't paste into a spreadsheet as a number.
5. **Rounding up to 1,000.** **A moment:** 999.95 prints "1000", with no comma, beside "1,000".
6. **Mixed decimals on one axis ("0.5, 1, 1.5") and "+0.4" beside "−0.42".** **A moment
   each:** not misleading, but Minitab and Excel keep one count of decimals. "99%" for 99.04%
   is honest, as `_percent` rounds down.
7. **`report.py` `_p_text`'s docstring**, "as the ledger writes it, exactly". **Untrue:** it is
   four significant figures.
8. **The brief's "1,234.5 becomes 1,235".** It prints "1,234": Python's format rounds half to
   even, which `number_text`'s docstring doesn't say, nor its e-notation for small values.

## What changed in answer

- **1, fixed.** The labels' step is now never finer than `number_text` writes the largest of
  them (`_label_step`, used by `nice_range` and the axes' `_ticks_of`): past 1,000 the step is
  at least 1, below it at least the fourth significant figure, and a 2.5 step at that finest
  place becomes 5. The 1000.1 to 1002 histogram now labels whole numbers, each once; tests
  hold that every label says its own number exactly. One case is left: a range narrower than
  the finest step (1000.1 to 1000.6) has no label inside it and its axis goes unlabelled,
  where `number_text` would write every label there "1,000".
- **7, fixed:** "to four significant figures as number_text writes any number".
- **2, 3, 4, 5, 8, left for the user:** each is `number_text`'s own rule (`text.py`, not this
  ticket's file), and 2 and 3 were as close before ("1.00", and the old ledger wrote p to the
  same four figures). Recorded in the ticket for whoever next owns `text.py`.
- **6, answered:** the one format the table asks for; the cost is a moment's scan.
