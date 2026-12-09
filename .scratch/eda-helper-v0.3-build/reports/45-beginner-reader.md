Beginner reader's report on ticket 45 (the paired difference between two runs). Worktree: <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b345, diff against 4ec5218.

What I read: the changed module docstring and the new public docstrings in eda_helper/comparing.py; the new guide entry docs/guide/comparing-runs-paired.md; and the Report HTML. `paired_difference_html` has no caller yet, so I could not run a Workflow to get a Report. Instead I called `paired_difference_html` directly on synthetic data (a number Target with two compared models, and a yes/no Target) and read what it printed. The new public names have no `>>>` examples (comparing.py has none at all), so there were no examples to read.

## Stops

1. Report sentence: comparing.py:428, `f"{opening} misses {less_or_more} at the median{than_earlier}{interval}."`. What it printed: "the newer run's gradient boosting misses by 0.1133 less at the median (0.06769 to 0.159)."
   - I expected a unit, as in the guide's own example "0.4 days less" (guide line 44). The Report has none, so I had to go back to the Target name (days_to_ship) to guess the unit.
   - The numbers also come at mixed precision: 0.1133, 0.06769, 0.159.
   - Cost: a reread.

2. comparing.py:441, `return f"by {number_text(-difference)} less", _interval_text(-high, -low)`. For a "less" sentence the interval is flipped. When the interval crosses zero, the sentence becomes "misses by 0.03 less (−0.02 to 0.08)", and I would have to work out that −0.02 "less" means 0.02 more.
   - This is the one sentence where a Green Belt asks "does the interval include zero?", and the wording makes that question hardest to answer.
   - Cost: stuck until I read the code.

3. comparing.py:429, `f"{measure.replace('_', ' ')}, newer less earlier: "`. What it printed: "p90 error, newer less earlier: −0.3164 (−0.3981 to −0.208). bias, newer less earlier: −0.009506 (...). skill, newer less earlier: 0.06192 (...)."
   - Each measure has its own direction for "better". For p90 error, negative is better. For skill, positive is better. For bias, what matters is the distance from 0, not the sign.
   - The Report gives no hint of this. The names are raw identifiers (a "skill" difference of 0.06 means nothing to me), and the guide entry never names bias or skill.
   - I had to go to the `segments.error_measures_of` docstring to decode them.
   - Cost: stuck.

4. Report, yes/no Target: comparing.py:424, `sentences = [f"{opening}{than_earlier}:"]`. What it printed: "On these 2,001 Validation rows, the newer run's lr: auc, newer less earlier: 0 (0 to 0). calibration, newer less earlier: −0.01997 (...)."
   - The sentence just stops at a colon, and then a run of lower-case measure names follows.
   - The guide talks only about misses and the median (lines 15 and 44), so I didn't know what a calibration difference of −0.02 says, or which direction is better.
   - Cost: a reread, then stuck on what calibration means.

5. Report heading paragraph, "its 95.0% interval from the same resamples of whole Units for both runs". "95.0%" with a trailing .0 and "resamples of whole Units" both made me pause.
   - "Unit" is in CONTEXT.md, so I looked it up: one stop.
   - Cost: a moment.

6. comparing.py:21 and 318: "the runner has both runs' saved models predict…" and "What the runner hands over…". "Runner" isn't in CONTEXT.md. I guessed it means the code that runs `run.go()`.
   - Cost: a moment, plus a CONTEXT lookup that found nothing.

7. comparing.py:332, `None where the Splits differ, a row in another part or another count of rows, so the runs can't be compared row by row`. I had to reread the appositive to see that it lists the two ways the Splits can differ.
   - Cost: a reread.

8. comparing.py:345, `each pair once. \`earlier\` and \`newer\` hold each run's models' Predictor lists by name`. I had to work out the shape: dict[name -> tuple of Predictors], with best pair first.
   - It also left me asking: two models with the same name and the same Predictors but different settings are treated as "the same model". Is that intended?
   - Cost: a reread.

9. `paired_differences_of` docstring: "as many as the level asks". How many resamples? I found the answer only in `intervals.resamples_of`.
   - Cost: a moment.

10. comparing.py:72, `NOT_PAIRED_MEASURES = ("large_miss_share",)`. The Report and the guide never say this measure is left out, so a reader who compares this list with the side-by-side scores will see a measure missing and not know why.
    - Cost: a moment, once I noticed it.

11. Guide line 6, "Source checked: no". As a first-time reader I don't know if this means the entry is unverified and I shouldn't trust it.
    - Cost: a moment.

12. Guide line 15, "such as the median miss or the 90th-percentile miss". The Report calls these "median" and "p90 error", and also prints bias and skill, which the guide never mentions.
    - Cost: a reread to match the guide's words to the Report's.

13. The `compared_with_html` docstring (comparing.py:99-105) still lists only the Run files' differences, the scores and the step times. It doesn't mention the new "can't be compared row by row" sentence that the section now shows.
    - Cost: a moment.

## Sentences that claim more than their numbers show

- Guide line 47: "The interval is narrower than comparing the two runs' own intervals." Stated as always true. It only holds when the two runs' misses are positively correlated, which the next line assumes ("a row that is hard to predict is hard for both").
- Guide line 49: "What is left is the change the newer run made." This reads as a cause and as if nothing else is left. What is left also includes resampling noise, and with a different best model it is a comparison of two different models, not "the change the newer run made".
- comparing.py:75 (Report) and the guide: "each run's own score may be slightly flattering". The word "slightly" puts a size on it with no number behind it.
- Module docstring (comparing.py:24-26): "so the misses the two runs share cancel and the interval is narrower than setting two intervals side by side". The same unconditional "narrower".
- Report: "misses by 0.1133 less at the median" is printed even when the interval crosses zero. The sentence states a direction that the interval doesn't support (see stop 2).

## The three costliest stops

1. Stop 3: the other measures' differences ("p90 error / bias / skill / auc / calibration, newer less earlier") have no direction for "better", no plain-language names and no guide coverage.
2. Stop 2: the flipped interval in a "less" sentence. When it crosses zero, the reader can't tell whether there is any difference at all.
3. Stop 4: the yes/no Target's item, which opens with a dangling "the newer run's lr:" and gives measures the guide doesn't cover.
