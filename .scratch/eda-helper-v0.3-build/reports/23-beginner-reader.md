### Beginner reader stops

- **Stuck.** `docs/guide/successive-halving.md:20`, “allowance for fitting work.” I expected minutes and had to look up `CONTEXT.md:365` and `:420` to learn that measured work converts the time Budget into an approximate operation allowance. The minutes in the delivery example measure prediction error.
- **Reread.** `docs/guide/successive-halving.md:28–29`, “can use its score and stated cost again.” On resume, the original charge still counts against the allowance and the matching fit is reused. The guide leaves both points open.
- **Reread.** `docs/guide/successive-halving.md:39`, “checks again.” I could not tell what happened to the candidates. They all wait for a usable round. Whole Units can join at a higher cap, and a Unit over 200,000 Training rows stays out. The Training sample can also repeat when no more rows fit.
- **Reread.** `docs/guide/successive-halving.md:51`, “Each candidate’s result,” and `eda_helper/halving.py:519`, “no usable Validation loss and interval.” A candidate that never scores has a warning and no result. A later failure leaves its earlier result. The reversed interval in `tests/toolbox/test_halving.py:501` clarified one way a score can be unusable.
- **A moment.** `docs/guide/successive-halving.md:21`, “The same seed repeats the draws.” This also assumes unchanged planning inputs. The example comparing equal factors makes log sampling clear.
- **A moment.** `docs/guide/successive-halving.md:59`, “Compare scores within a round.” The rule is clear. The result description could remind readers to check round numbers before ranking candidates.

### Overclaim

`docs/guide/successive-halving.md:45–46`, “a loss of 2 minutes when its typical miss is 2 minutes,” needs a named measure such as median absolute error. Other losses have different interpretations, including classification losses without time units.

### Three biggest stops

1. Budget minutes, stated operations and prediction-error minutes.
2. Where to find a candidate that never scored.
3. What happens to candidates when a round is skipped.
