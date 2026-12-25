# Beginner reader: build ticket 15

**What I read.** The diff against `b7f84805` in `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v06-15`. I skipped the generated `dashboard.html` and `guide.html`.

I also rendered Model selection from the tests' small synthetic Studies:
- a weak number Target at `"one"` and at `"gate"`
- a number Target whose rounds dropped OLS
- a yes/no Target with poor chances planted

I did not read a whole Workflow notebook or a published Report. I did not render a Target of several classes, so those sentences are read from source. Paths below are relative to that worktree.

## Stops

**1. Two pages disagree on whether `"gate"` leaves anything out. Stuck.**
- `eda_helper/report_explore_pruning.py:47`: "the Target gate alone, which warns and leaves nothing out"
- `docs/guide/guided-search.md:26`: "the Target gate alone, which rules nothing out"
- I expected every model to be ranked at `"gate"`. But `docs/guide/k-nearest-neighbours.md` says kNN is left out "with no rank" where its own check fails, and that only `rounds` at `off` skips that check. The code agrees (`_without_refused_neighbours` returns early only at `"off"`).
- At `"gate"` I could therefore see an unranked kNN under a sentence saying nothing is left out. One clause about kNN's own check would settle it.

**2. The miss has several names. Stuck.**
- `eda_helper/report_explore_pruning.py:188-197`, as rendered: "It is measured in mean absolute miss. ... The leaderboard ranks by the median miss instead"
- The same Report also says "mean absolute error" (scores table) and "median absolute error (the median miss)" (Target gate). I had to work out that "mean absolute miss" is the scores table's "mean absolute error". Only the median has a bridge between its two names.
- One number Target is now read by the median in the gate, the mean in the drop rule and the median in the ranking. `docs/guide/target-gate.md` never says that its measure differs from the drop rule's.
- "mean absolute miss (the mean absolute error)" would have saved me.

**3. Why only a yes/no Target gets a stricter interval. Stuck.**
- `docs/guide/guided-search.md:47-49`: "A fit of noise can land on either side of 0.5, and each fit compared is one more chance to land well above it."
- "One more chance to pass by luck" sounds just as true for a number or several classes, yet neither is corrected and nothing says why. The reason, that a noise fit usually pays for itself in average miss or log loss, is only in a code comment and the ticket.
- "0.5" isn't tied to anything here. I had to guess that it is the baseline's AUC.

**4. A gain "measured in AUC" has no yardstick. A reread.**
- Rendered: "It is measured in AUC", then `logit (full) 0.448 0.4387 0.4617 kept`
- I first read 0.448 as the model's AUC, which would be worse than a coin toss. It is the gain over the baseline's 0.5. Say that the baseline's AUC is 0.5.

**5. The interval's level isn't given. A reread.**
- `eda_helper/report_explore_pruning.py:201`: "the intervals have a higher level than the run's, to allow for all of them"
- Which level, and how many fits? A dropped model's reason names its level, but this table and a kept model don't. By the code, with only one fit compared the level equals the run's, so "higher" would then be untrue.

**6. What the poor-chances warning tells me to do. A reread.**
- `eda_helper/report_explore_pruning.py:164-167`: "the chances it predicts are no better than value's own shares, which the baseline gives every row ... don't read its chances as probabilities"
- "value's own shares" stopped me. I worked out that it means the share of yes and no in the Training rows. "The share of yes among the Training rows" would be plain.
- "Chances" and "probabilities" are the same word to me, so "don't read its chances as probabilities" took a second look.
- "Log loss" has no gloss beyond "lower is better", and there is no link to its guide entry.
- The advice itself, to use it to put rows in order, is clear and useful.

**7. The warning is easy to miss, and is sometimes absent. A reread.**
- `docs/guide/guided-search.md:55`: "Where the chosen model's log loss on Validation is no better than the baseline's, the Report says so"
- It appears only in "What explore left out", between two tables. It is about the model I would use, so I expected it beside the leaderboard.
- By the code it is never given at `"gate"` or `"off"`, because no model is compared there. The guide states no such limit, so I would take silence as good news.

**8. "The search goes ahead" still sounds like a decision. A reread.**
- `eda_helper/target_gate.py:252`: "The search goes ahead for value."
- `eda_helper/report_explore_pruning.py:140`: "the Target gate gave p = 0.010 for whole Units swapped, so the search went ahead"
- "So" says that the p allowed the search, but the search now always runs. The name "gate" adds to this. "Clear evidence" would match "weak evidence" on the other branch.

**9. "What beating it means" leaves out the rule and one Target type. A reread.**
- `eda_helper/report_explore_pruning.py:56-58`: "a model of a number Target must have a smaller mean absolute miss ... and a model of a yes/no Target needs a stricter interval"
- For a number, this reads as if any smaller mean is enough. The rule is that the whole interval lies above 0.
- The paragraph is also shown for a Target of several classes, whose rule changed too (`CHANGES.md:12`), and it says nothing about that.
- "Stricter interval" doesn't say wider, or why.

**10. "The baseline's own answer". A reread.**
- `CHANGES.md:13`: "A fit that gives the baseline's own answer never beats it."
- `docs/guide/guided-search.md:53`: "A model whose best fit gives the baseline's own answer has a gain of 0 and is dropped."
- Answer to what? I think it means that the fit predicts the same value as the baseline for every row. Say that.

**11. "Another fit of a kept model". A reread.**
- `eda_helper/report_explore_pruning.py:205`: "There, another fit of a kept model has a rank only where it beats the baseline by this measure too."
- "There" and "this measure" both point back a sentence or more. I had to recall that one model can have a plain fit and several searched fits. "Beats" should be "is shown to beat".

**12. "It can also be right". A moment.**
- `eda_helper/target_gate.py:249`: "It can also be right, so read any model the search found with more care"
- After "It can miss a weak relation", I had to work out that "right" means that nothing predicts the Target. Say so.

**13. "Rounds that only remove" now opens with one that removes nothing. A moment.**
- `docs/guide/guided-search.md:22-26`, and the same shape in the Report, `run_file.py`, `dashboard.py` and `notebooks.py`: "how much the search rules out", then `"gate"`, which only warns.

**14. After a warning, no word on what happens if no model is kept. A moment.**
- `docs/guide/target-gate.md:96-97`: "Then read the chosen model's score on Confirmation"
- In the rendered weak run the chosen model was `baseline (full)`. The guide could say that a baseline pick means no model was shown to beat it.

## Sentences that claim more than their numbers show

- `eda_helper/report_explore_pruning.py:164`: "The chosen model, logit (full), **ranks rows better than chance**". This was shown on the Validation rows that also helped choose the model. Add "on Validation".
- Same sentence: "the chances it predicts **are no better than** value's own shares". This rests on two log losses with no interval. Here they were 1.269 against 0.6939, which is much worse, so a near tie and a large loss read alike.
- `docs/guide/target-gate.md:95`: "Each model it ranks **was still shown to beat the baseline** on Validation". This follows a warning of weak evidence and doesn't say that a noise model can pass by luck. The Report's old caution, "A plain fit can beat it by chance too", was removed with the overrule, and nothing replaces it for kept models.
- `docs/guide/target-gate.md:93`: "Within a machine, the settings **help predict** the Target, so the check passes." This is stated as fact from p = 0.01. "Showed evidence of predicting" fits better. The sentence is older, but this change edited it.
- `CHANGES.md:20`: "A Target that nothing predicts **takes as long to search as any other**." No number is given. In the ticket's single run of each tree, the models step for `late` rose from 29 and 42 seconds to 85 and 102, while `order_value` hardly changed.

The new weak-evidence text itself claims no more than its numbers. It gives the scores, the gain, both p-values and what the check can miss.

## Outside the diff, but now untrue to a reader

The ticket already lists these Copilot files as left undone:
- `copilot/17-what-a-word-means.md:52-54`: "its search stops"
- `copilot/20-the-guided-search.md:61`: "It stops the search of a Target that shows no sign of being predictable". Its "Rounds" entry also still lists Targets as taken out.
- `copilot/26-what-explore-left-out.md`: R1, R2, P1 and worked pattern W1 ("The search stopped for returned"). W1 quotes a Report sentence that no longer exists.

Also, the Report says "Version 0.6 changed..." while `eda_helper/version.txt` still says 0.5.0. That version is the user's to set.

## The three costliest stops

1. **Stop 1:** `"gate"` "leaves nothing out", yet kNN can still lose its rank there.
2. **Stop 3:** only yes/no Targets get the stricter interval, and the reason given fits every Target type.
3. **Stop 2:** "mean absolute miss" is never tied to the scores table's "mean absolute error", and three steps read a number Target by two measures.
