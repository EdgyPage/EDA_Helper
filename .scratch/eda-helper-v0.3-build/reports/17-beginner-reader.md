**Beginner-reader report for ticket 17**

I read the public search entry point, warnings, guide, and test examples. Ticket 38 supplies the explore Workflow caller, so I had no Workflow output to review.

- **Stuck** · `docs/guide/guided-search.md:18–22`, “The explore Workflow runs it” and “picks up where it left off.” I expected to try the setting now. For future use, I wanted to know that completed fits survive an interruption within a stage, and that a stage-specific edit reruns work from the first affected stage.
- **Reread** · `docs/guide/guided-search.md:26–31`, “For models such as Logit.” I initially thought only regression models shared these choices. The tests use the explanatory stand-in for nearest neighbors too. Both stand-ins choose how to prepare the data, then the actual candidates are fitted.
- **Stuck** · `docs/guide/guided-search.md:35–44`, “a Validation loss and an interval” and “an improvement of 0.04.” I needed to distinguish uncertainty around one loss from uncertainty around the difference in losses on the same rows. The smaller loss wins the stage even if intervals overlap. The runner-up needs an improvement interval entirely above zero.
- **Stuck** · `docs/guide/guided-search.md:41`, “three of the best models.” I expected lowest losses overall. The code takes one candidate per model, ranks by furthest round reached, then compares loss. Validation rows can differ across rounds.
- **Reread** · `docs/guide/guided-search.md:50–51`, “can miss a combination.” This explains why the best possible model may be missed. When the budget is wired in, clarify that minutes set an allowance for fitting work and elapsed time can vary.
- **Moment** · `eda_helper/search.py:233`, “has no Validation score and interval.” I had to read the docstring to learn that the option is skipped and the stage adds no choice for that stand-in if every option fails.

**Claims that overreach**

`docs/guide/guided-search.md:18`, “The explore Workflow runs it,” describes integration scheduled for ticket 38. Line 35, “Each option has a Validation loss and an interval,” overlooks options that cannot be scored.

**Three costliest stops** · Current Workflow availability, ranking across rounds, and interpreting the two intervals.
