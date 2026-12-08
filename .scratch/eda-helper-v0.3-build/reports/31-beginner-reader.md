# Beginner reader for ticket 31

I reviewed the Effects Report wording, its generated Report test, and the What if
Guide source. No saved ticket 31 HTML was available. I made no edits.

1. **Reread.** “On Validation, the Bayesian network’s {measure} was {score} over
   {Units}.” I expected the Report to explain what was scored and which direction
   is better. I recognized mean absolute error, but had to guess what log loss
   meant. With the Guide link absent, I could also mistake a good score for evidence
   that the drawn arrows are correct.
2. **Reread.** “Each interval resamples simulated Units with the drawn graph and
   fitted regressions held fixed.” I reread this to see that the interval reflects
   variation across simulated outcomes while keeping the fitted relationships fixed.
3. **Reread.** “Using up to 10,000 Training Units.” I expected the scenario to alter
   observed Training rows and had to reconcile this with the Report’s “simulated
   Units.” Saying how the eligible Training count sets the number of simulated
   Units would resolve this.
4. **A moment.** “Fits within the values seen on Training.” I wondered whether a
   numeric setting had to match a recorded value exactly. The next sentence’s
   reference to the range resolved it.

**Claims past the numbers.** “Using up to 10,000 Training Units” implies that the
simulation uses observed rows. The supported scenario’s causal wording is
conditional on the drawn graph being right and complete.

**Most costly stops.** Interpreting the Validation score, interpreting the interval,
and distinguishing simulated Units from observed Training Units.
