## Beginner reader — ticket 61

### Stops

- `eda_helper/intervals.py:11–13` — “Permutation importance uses fewer and an interaction may need more.” **A reread.** I expected to learn how many draws each uses. I found the importance count in the change notes.
- `eda_helper/intervals.py:507–508` — “Otherwise, draw `resamples` whole-Unit resamples, by default `resamples_of(level)`.” **A reread.** I expected a Unit to be a row. I looked up `CONTEXT.md:317–319` to learn that one customer or shipment can have several rows that travel together.
- `eda_helper/understanding.py:51` — “Each score drop and interval, the Validation sample and the draws per interval.” **A moment.** I wondered whether “draws” meant shuffles. The `resamples` field and the Model card cleared that up.
- `eda_helper/report_explore_cards.py:397–400` — “A blank interval means the score change was unavailable in at least one resample. AUC needs both a yes and a no.” **A reread.** I could see both outcomes in my Validation data. I had to work out that a single resample might contain only yeses or only noes.
- `CHANGES.md:14–17` — “Each permutation importance interval now uses 500 Unit resamples at every confidence level.” **Stuck.** The `resamples_of` docstring says even 25,000 draws give only 12 or 13 at each end at 99.9% confidence. I couldn’t tell how much to trust the ends of a 99.9% interval from 500 draws, especially when one end is near zero.

### Claims beyond the numbers

None in the changed Report sentences. No Statistics guide entry changed.

### Three costliest stops

1. How much to trust the interval ends at high confidence.
2. Why AUC can lack an interval when Validation has both outcomes.
3. What travels together in a whole-Unit resample.
