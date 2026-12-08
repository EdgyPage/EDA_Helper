## Beginner-reader report

I read the public docstrings, the planted output, and the three guide entries. I used the planted output because the Workflow and Report wiring is a later ticket.

| Where I stopped | What held me |
| --- | --- |
| `error_costs.py:26`, “calibrated chances for one part of the data” | **A reread.** I checked the glossary for how Validation and Confirmation fit into the Split. A short explanation at first use would orient me. |
| `error_costs.py:91`, “pass its Validation calibration check” | **A reread.** I initially read this as an instruction to make the model pass. I needed to look at the signature to learn that I should supply the check result through `calibration=`. |
| `threshold-from-costs.md:18–22`, “List the costs by actual class and then by decided class” | **Stuck.** I could follow the late-order example but still had to guess the nested Run file shape and where to put `units`. A complete example with one numeric cost, one column-backed cost, and the currency would resolve this. |
| `threshold-from-costs.md:26–28`, “If the check fails or is unavailable” | **A reread.** The guide tells me why calibration matters, but a warning about an intercept of 0 or slope of 1 would send me looking for what those numbers mean. A pointer to the calibration curve entry would help. |
| `threshold-from-costs.md:33–35`, “whole Units with replacement” | **A reread.** I checked the glossary to see whether a Unit was a row or an order that could span multiple rows. A concrete example would make the distinction immediate. |
| `error_costs.py:309–316`, “the expected cost is $4 (4 to 4) per row” in the planted example | **A moment.** I could compare $4 with $16 on Validation and $20 with $52 on Confirmation. I had to infer that the parenthetical numbers were confidence limits and that “expected cost” was estimated by averaging observed outcome costs under each decision rule. |

## Wording that overstates the evidence

- `cost-curve.md:29–30`, “A flat stretch of curve means that, over those cutoffs, changes in decisions have little effect on the cost in these data.” A flat segment shows similar average costs at the plotted cutoffs. It could also mean the decisions stayed the same, costs offset one another, or the curve skipped a change between displayed points.
- `cost-curve.md:28–29`, “see the estimated savings per row from using the cutoff chosen on Validation.” I first read this as savings I could expect to realize. “Estimated difference in average cost on Validation” would keep the claim with its evidence. The separate Confirmation guidance helps.

The three longest stops were entering the cost matrix, interpreting a failed calibration check, and understanding what a Unit resample keeps together.
