# Beginner reader: ticket 64

**What I read:** the changed text in worktree `v05-64`: CHANGES.md, one docstring, the Search plan caption and one Report sentence. I also read the guide entries "The search budget", "Successive halving" and "Guided search".

**How I read it:** I printed the Search plan caption at three made-up sizes. I read the Report paragraph in its source and did not build a full Report. I did not repeat the whole-Toolbox read (cheat sheet, notebook). No refusal, guide or Copilot text changed.

## Stops

**1. `eda_helper/report_explore_leaderboards.py:65-71`, the Report, under the search's path. Stuck.**
> "The search's budget is counted differently: with up to 25,000 Training rows, the budget counts no fit for a score that a later round can read again instead of fitting the model once more."

- I expected to learn what the chart's x-axis number means for my run. I now have two ways of counting fits, and only one has a number here.
- The sentence is a general rule. It doesn't say whether my Target has up to 25,000 Training rows, so I don't know if it applies to me.
- "Can read again" sounds optional. The reason (the later round has the same rows, so the score is the same) is missing. CHANGES.md gives it.
- Suggestion: say which case this Target is in and give the reason. For example: "This Target has 9,000 Training rows, so later rounds use the same rows and the budget counts no fit for repeating a score."

**2. `eda_helper/report_explore_leaderboards.py:116-118`, unchanged, but it now clashes with stop 1. Stuck.**
> "Successive halving then tried settings for each model on a small Training sample. In each round, the best third of the candidates, rounded up, went on to be refitted on more Training rows."

- With up to 25,000 Training rows, this is untrue: later rounds have no more Training rows. The new sentence, in the same section, says the score is read again and not fitted.
- I reread both and could not tell which described my run.

**3. `docs/guide/search-budget.md:20-23` and `docs/guide/successive-halving.md:27-30`, unchanged. Stuck.**
> "Successive halving tries as many settings of the models as the budget leaves, and at least each model's default."

> "Each round keeps the preceding Training sample and may repeat it if more rows cannot fit."

- The Search plan caption sends me to "The search budget" to learn how the budget is read. That entry never mentions rounds that count no fit, or the 25,000 and 50,000 limits.
- "Successive halving" says a sample may repeat, but not that a repeat is free. The rule is explained only in CHANGES.md.
- The ticket already leaves this guide entry to the maintainer. For a reader it is a real dead end.

**4. `eda_helper/run_plan.py:1213-1215` and `:1275`, the Search plan caption. A reread.**
> "Halving tries as many settings of the models as the budget leaves after the stages, at least each model's default, and counts no fit for a round that reads an earlier round's rows again."

- "Halving ... counts no fit" reads oddly: the plan does the counting.
- I couldn't tell whether this is a general rule or a fact about my run. The caption prints it only when at least one round is free, but doesn't say so.
- It doesn't say which rounds are free. The caption is word for word the same at 25,000 Training rows with 50,000 Validation rows (all repeats free) and with 50,001 (last round still counted), apart from the total: 279 fits against 280.
- "Round" is not introduced in the caption. The other version ("fits a candidate again at each round it reaches") at least implies what a round does.
- Suggestion: "Here rounds 2 and 3 use the same rows as round 1, so the plan counts no fits for them."

**5. `CHANGES.md:51-59`. A reread.**
> "The budget no longer pays for those repeats, so what it leaves after the stages buys about 44% more candidates. With more than 50,000 Validation rows, the last round scores rows the earlier ones did not, so it is still paid for and the gain is 30%."

- Where 44% and 30% come from is not shown. I had to work it out: a third of candidates reach round 2 and a ninth reach round 3, so each used to cost 1 + 1/3 + 1/9 = 1.44 fits. It now costs 1, or 1.11 with the larger Validation part.
- "What it leaves after the stages" made me look back for what "it" was.
- The entry opens with "settings" and then switches to "candidates" without linking them.

**6. `eda_helper/halving.py:472-477`, the `round_charges` docstring. A reread.**
> "The fits a budget pays in each round for one candidate planned: the share of candidates that reach the round, or 0 where its rows are an earlier round's, whose scores are read again."

- It starts with fits for one candidate, then gives a share of candidates. I had to work out that it is an average: 1, 1/3, 1/9.
- "The first Training limit" has no number (25,000), and the Validation limit (50,000) is not mentioned as a limit.
- There is no `>>>` example. One line such as `round_charges(25_000, 50_000)` giving `(1.0, 0, 0)` would settle it. An analyst is unlikely to call this function, so the cost is low.

**7. `eda_helper/report_explore_leaderboards.py:65-68`, unchanged, just before the new sentence. A moment.**
> "a score read again from a fit already made counting once more. So it can run past the candidates tried."

- "Fits spent" includes scores that needed no fit, so the name misleads. The new sentence has to correct that name, which is part of why stop 1 is hard.

## Sentences that claim more than their numbers show

- `CHANGES.md:51`: "The guided search now tries more settings for the same budget when a Target has up to 25,000 Training rows." and "buys about 44% more candidates". Both are stated without condition. Where the budget leaves too little after the stages, each model gets only its default before and after, so there is no gain. "Up to about 44%" would be safer.
- `CHANGES.md`: "the gain is 30%". Same problem, and it drops the "about" used for 44%.
- `eda_helper/report_explore_leaderboards.py:116-118`: "went on to be refitted on more Training rows". False with up to 25,000 Training rows (stop 2).

The new text makes no causal claim and has no "significant" without a size. "Picks, scores and the search's path can differ from 0.4's" is fairly worded.

## The three costliest stops

1. **Stop 2:** the Report says candidates were refitted on more rows, then says scores were read again without a fit.
2. **Stop 1:** the new Report sentence states a rule without saying whether it applies to this Target, or why.
3. **Stop 3:** the caption sends the reader to a guide entry that doesn't explain free rounds.

Files, all under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-64/`: `CHANGES.md`, `eda_helper/halving.py`, `eda_helper/run_plan.py`, `eda_helper/report_explore_leaderboards.py`, `docs/guide/search-budget.md`, `docs/guide/successive-halving.md`. I changed nothing.
