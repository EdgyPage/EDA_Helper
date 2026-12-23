# Beginner reader: ticket 72, the Target gate

**What I read.** I read the diff's docstrings, `CHANGES.md` line, sentences and guide entry, plus the "Shuffle test" guide entry and the `CONTEXT.md` terms that stopped me. I also printed the gate's sentences for seven small synthetic Targets: balanced Units, noise with Units plus a sample, one value in every Unit, unequal Unit sizes, neither shuffle possible, and signal and noise without Units. The gate writes the same text into the Report. I did not run a whole Workflow notebook or read the full cheat sheet, so nothing here covers them. The diff changes no Copilot text.

Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-72/`.

## Stops

1. **`eda_helper/target_gate.py:190-196` (rendered). Stuck.**
   - Quote: "The other kind of shuffle decides alone. The search goes ahead where p is at most 0.05. Up to about 1 Target in 10 with no relation to its Predictors also passes, by chance".
   - Only one test ran, at 0.05, so I expected 1 in 20. The mirror case, where only the inside shuffle runs, does say 1 in 20. The guide gives two tries as the reason for 1 in 10, and here there was one try. I could not tell which number was wrong.
   - The ticket already lists this as open. A reader does hit it.

2. **`eda_helper/target_gate.py:166-179` (rendered). Stuck, until I read the guide.**
   - Quote: "Of 99 that swapped whole Units (a Unit is, for example, one customer's rows), 70 did at least as well as the real rows (p = 0.710, ...). Of 99 that shuffled the rows inside each Unit, 60 did at least as well".
   - The Report never says what each shuffle asks. Two p-values appear and I don't know what a pass on one and a fail on the other means. The guide says it in a few words, "between Units" and "within Units", and the Report drops them.

3. **`docs/guide/target-gate.md:82-86`. Stuck, then clear on a third read.**
   - Quote: "Swapping whole Units gives each value to a row with the same settings, so 40 of 99 swaps did at least as well".
   - I had to work out that the relation survives the swap, so the shuffled rows are not a "no relation" comparison at all. The example never says so. "Parts the values from their settings" is also an odd verb. A sentence such as "so the relation is still there after the swap" would have saved the rereads.

4. **`eda_helper/target_gate.py:167-172` (balanced design, rendered). A reread.**
   - Quote: "Of 99 that swapped whole Units ..., 4 did at least as well as the real rows (p = 0.050, ...)", with a gain of 4.693 and errors of 5.268 against 0.5755.
   - The error falls about nine times, yet p only just passes. I expected 0.01. Nothing in a pass explains it, and the inside shuffle that would make it clear is not mentioned as not drawn. The guide does say it is made only where the first shows no evidence.

5. **`eda_helper/target_gate.py:148-149`. A reread.**
   - Quote: "The sample keeps each Unit's rows together, so a Unit too large for it is left out."
   - I don't know whether any Unit was left out here, or how many. It reads as a general rule, but I need a fact about my data. The guide's sample paragraph (lines 29-32) does not mention that Units can be left out.

6. **`docs/guide/target-gate.md:50-53`, against the Report. A reread.**
   - Quote: "If your rows are in time order, read a pass with care: it can be the drift alone."
   - Without a Unit key, the Report's pass sentence says only "About 1 Target in 20 ... passes, by chance", with no word on time order. A reader with time-ordered rows and no key sees the rate the guide says does not hold.
   - "To leave the check out" also does not solve the drift problem: the search then runs with no check. I expected advice on what to do about the drift.

7. **`docs/guide/target-gate.md:107-110`. A reread.**
   - Quote: "having two tries earns the real rows no advantage ... Having two kinds of shuffle does earn one".
   - Two "twos" sit side by side, one harmless and one not, and "earn one" needs a look back to find "advantage". The reason for the difference is not given: the best model is retaken in every shuffle, but the best p is not.

8. **`docs/guide/target-gate.md:40-41`. A reread.**
   - Quote: "That with no relation, every shuffle of the Training Target is as likely as the real order. Rows of one Unit tend to resemble each other, so with a Unit key the rows are never shuffled freely".
   - The next bullets then shuffle rows inside a Unit. I had to work out that "freely" means "across Units".

9. **`docs/guide/shuffle-test.md:27` and `CONTEXT.md`, "Shuffle test". A reread. Neither is in the diff.**
   - Quotes: "where the rows have a Unit key the Toolbox shuffles whole Units" and "whole Units ... moving together".
   - I went there to understand the first shuffle and found the inside shuffle missing. It now reads as if the gate broke its own rule. `CONTEXT.md`'s "Target gate" entry also says "a shuffle test", in the singular.

10. **`eda_helper/target_gate.py:63-68` (`TargetGate` docstring). A reread.**
    - Quote: "that count and p are then for whole Units swapped, and `at_least_as_good_within` and `p_within` for as many shuffles of the rows inside each Unit, None where the first passed."
    - One sentence carries four fields and a condition. "Where none could, so are the scores" needs "None" carried over from the clause before. "Offered" is not explained: offered by what?

11. **`eda_helper/target_gate.py:161` (rendered). A moment.**
    - Quote: "it was measured again on shuffles of the Training Target, 99 of each of two kinds, from seed 0."
    - The kinds are named only in the next two sentences, so I read on and came back.

12. **`eda_helper/target_gate.py:137-139` (rendered). A moment.**
    - Quote: "a gain of 4.693 over the baseline" and, three sentences later, "The gain is the baseline's score less the better fit's, here 4.693."
    - I compared the two to check they were the same number. The first use has no unit and comes before "gain" is defined.

13. **`CHANGES.md:41`. A moment.**
    - Quote: "With a Unit key it swaps whole Units, then shuffles the rows inside each Unit, and either one can show the evidence."
    - It reads as two steps on the same data, not two separate tests, and gives no reason for having both.

## Sentences that claim more than their numbers show

- `eda_helper/target_gate.py:136`: "The better of two simple models showed predictive evidence on these rows". The size now follows, which helps. In the balanced design, though, it is said flatly at p = 0.050 with a chance-pass rate of up to 1 in 10.
- `docs/guide/target-gate.md:86`: "The settings matter within each machine". This reads as a cause. The example shows only that the settings help predict the Target within a machine.
- `docs/guide/target-gate.md:30-31`: "The test is as valid on the sample as on every row". This is flat, while lines 50 and 110 say p isn't valid for time-ordered rows.
- `docs/guide/target-gate.md:98-99`: "a wrong pass costs computing time". It may cost more: a searched noise Target also puts models in front of the reader. Line 96 says a passing Target "may still have no useful model".

The softened "Shuffles of these rows often gain 0.1 or more by chance" (line 79) now matches its 30 of 99. I read no overclaim there.

## The three costliest stops, most costly first

1. Stop 2: the Report gives two p-values without saying one asks about between Units and the other within them.
2. Stop 1: "up to about 1 Target in 10" where one shuffle "decides alone".
3. Stop 3: the 12-machines example never says the relation survives the swap.
