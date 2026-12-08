# Beginner reader report for conformal intervals

I read the public docstrings and user-facing messages in `conformal.py` and both Statistics guide entries. Ticket 35 owns the Workflow and Report integration, so I reviewed the method text and the sentences it produces.

## Three costliest stops

1. **One interval for the Target.** I read this as one range shared by every row. The two quantile fits can be shared across models, and each row gets its own interval from those fits. Cost a reread. [Conformal prediction intervals](../../../docs/guide/conformal-prediction-intervals.md#when-the-toolbox-runs-or-proposes-it)
2. **Measured coverage without an uncertainty interval.** “Resamples whole Units” sent me to the glossary. An example such as keeping all rows for one shipment together would help. State that the fewer-than-ten rule applies when Units have repeated rows, and that a sparse or zero-spread Segment still shows its observed share. Without an uncertainty interval, the warning check cannot assess whether coverage fell short. Cost a glossary lookup and a reread. [Conformal prediction intervals](../../../docs/guide/conformal-prediction-intervals.md#what-it-assumes-and-how-the-toolbox-checks)
3. **An empty CQR interval.** The guide correctly says that crossed calibrated ends cover no outcome. A worked example would make the signed adjustment easier to read. Fitted ends of 20 and 22 with a cutoff of −2 produce a lower end of 22 and an upper end of 20, so the interval is empty. Cost a reread. [Conformal prediction intervals](../../../docs/guide/conformal-prediction-intervals.md#going-further)

## Wording that can overstate the evidence

- “That choice preserves the coverage of each eligible level’s interval” can read as a statement about achieved coverage. State the containment property directly. The chosen interval includes every outcome that any applicable interval includes. Define a level as a value such as a site, and say that pooled fallback uses all usable Validation rows. The pooled result supplies no separate coverage estimate for the fallback level. [Conformal prediction intervals](../../../docs/guide/conformal-prediction-intervals.md#going-further)
- “Against 90% promised” can sound like a guarantee for each row or Segment. The ticket calls for that wording. When the sentence appears in the Report, put the coverage target and its comparability assumption beside it. [Coverage sentence](../../../eda_helper/conformal.py)
- “Lists the possible classes” can imply that excluded classes are impossible. The guide later explains that a set can miss the actual class. Describing the opening in terms of classes whose estimated chance meets the cutoff would make that clear sooner. [Prediction sets](../../../docs/guide/prediction-sets.md#what-it-is)
