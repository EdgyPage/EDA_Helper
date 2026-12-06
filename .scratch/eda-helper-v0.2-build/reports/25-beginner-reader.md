Beginner-reader report: build ticket 25, the leakage audit (worktree b25, diff against 0841809)

All paths are under the worktree b25.

What I read, and what I couldn't see:
- I read the changed text in `eda_helper/leakage.py`, `run_plan.py`, `split.py`, `report_prepare.py` and `workflows.py`, plus `docs/guide/leakage-audit.md` and `docs/workflows.md`.
- I ran prepare, then explore up to its Run plan, on the example Study, with scratch files in my scratchpad only. I added `order_id` and `billing_date` as Predictors. No `leave_out:` Proposal came out ("Every check passed."). The example data has no leak to show, so the tutorial never shows one.
- I called `leakage.one_column_findings` on synthetic columns I planted, to see the real sentences.
- No `>>>` example is added. The three new public functions are listed in the ticket's one-function table, but have no example.

## Stops, in reading order

1. `leakage.py:92-93`: "The Predictors of `target` that, alone, predict it too well to be true, and the identifiers among them that predict it".
   - I read "among them" as "among the too-good Predictors". It means among all the Predictors.
   - Cost: a reread.

2. `leakage.py:94`: "by each column's type in `types`", and `:98`: "A Target that is neither a yes/no nor a measure gives no finding."
   - I couldn't tell which type strings to pass. I passed `"number"` and got `[]` back silently. I had to find `cache.MEASURE_TYPES = ("numeric", "integer")`, `YES_NO_TYPE = "boolean"` and `IDENTIFIER_TYPE = "identifier"` in the code.
   - A Predictor with a wrong type is fitted as a category without any notice.
   - "a measure" (meaning a number Target) is not a defined word in CONTEXT.md.
   - Cost: stuck.

3. `leakage.py:96-97`: "`unit_codes` is each row's Unit as a code (-1 where the row has no Unit key, a Unit of its own), or None with no Unit key, every row a Unit".
   - Nothing says where I get these codes, or the `in_training`/`in_validation` masks, from a Clean dataset.
   - Cost: a reread, then a guess.

4. `leakage.py:146-147`: "None where no Node measures the Target."
   - As a Python reader I expected the value `None`. The function returns `[]`.
   - Cost: a moment.

5. `leakage.py:122-124` ("on any `in_training` row") and guide `:25-26`.
   - Why only Training rows? A date recorded after the outcome on Validation rows is never refused, and nothing says why.
   - Cost: a moment.

6. `leakage.py:23`: "the bins cut at its Training rows' 5% quantiles".
   - I read this as the single 5th percentile. The guide's "(20 bins)" at `:56` cleared it up.
   - Cost: a reread.

7. `leakage.py:23` ("so a curve fits as well as a straight line") and guide `:56-57` ("so a curve is found as well as a straight line").
   - I read "as well as" as "equally well".
   - Cost: a moment.

8. `leakage.py:24-25`: "A value with no Training row, and a row missing the column, predicts the Training rows' mean, the baseline; a row missing the Target or the column is left out of the fit and the scores."
   - The sentence contradicts itself about a row missing the column.
   - The code leaves such a row out (code -1, so not usable). Guide `:57-58` agrees with the code.
   - Cost: stuck until I read the code.

9. `leakage.py:26-27` and guide `:60`: "The skill is 1 less the squared misses over the baseline's", and "read for a yes/no Target on its 0 and 1".
   - I had to parse it as 1 − SSE/SST. Writing it that way, or "R² on rows the fit never saw", would be quicker for a Green Belt.
   - Cost: a reread.

10. Guide `:27-28` ("a Predictor measured by a Node the graph draws right after the Target's Node") and `leakage.py:13`.
    - The glossary says columns measure Nodes, and `leakage.py:158` writes "{column} measures the Node". The guide and the module docstring have the direction the other way round.
    - Cost: a CONTEXT.md lookup (Node, Causal graph), then a reread.

11. Guide `:28`, `leakage.py:13` and `:159`: "right after ... by an edge from it".
    - "After" is a time word, used here for a causal edge. Is a grandchild "after" too?
    - Only the ticket says direct children only. The guide doesn't say grandchildren go unchecked.
    - Cost: a moment.

12. Guide `:7`: "Source checked: no".
    - 137 of the 140 guide entries say yes, so I wondered whether to trust this one less.
    - The template says the export refuses a "no", so this blocks the export to main as it stands.
    - Cost: a moment.

13. Guide `:13`: "where that column isn't known yet in time".
    - Awkward wording.
    - Cost: a moment.

14. Guide `:21-23`: "whose values carry the Target from the Training part over to the Validation part".
    - I thought the Split keeps Units whole, so how can values cross parts? Only the Unit key is kept whole. An identifier that isn't the Unit key (a customer, when the Unit is an order) can cross. The guide doesn't say so.
    - Cost: a reread.

15. Guide `:38-40` ("A column too good to be true also warns, so `run.accept_all()` leaves it for you, and keeping it needs your reason") and the warning at `run_plan.py:1114-1117` ("To keep it, reject this Proposal with your reason ...").
    - Both say only keeping the column needs a reason. But `run.py:_check_decision` refuses any Decision on a warned Proposal that has no reason, accept included. So `run.decide("leave_out:...", "accept")` is refused.
    - "Reject this Proposal to keep it" is also a double negative.
    - Cost: stuck (I had to read run.py).

16. Guide `:45-46`: "a category Target with more than two levels isn't checked for a column too good to be true".
    - The code skips the whole Target, so the identifier check doesn't run either.
    - Cost: a moment.

17. Guide `:62-64`: "leaves out 0: an identifier on one row each, such as an order number, predicts nothing ...".
    - The colon joins the rule to an unrelated example.
    - "Resampling whole Units" is a bootstrap, but it is never named.
    - Cost: a reread.

18. Guide `:69-71`, the effect-size example "0.27 (95% interval 0.21 to 0.33 ...)", and the Report sentence at `leakage.py:292-296`.
    - What does a skill of 0.27 mean? The template asks for business terms; this could say "cuts the squared misses of always guessing the mean by 27%".
    - For a yes/no Target, the too-good check reports an AUC but the identifier check reports a skill on the 0/1 coding: two scales for one Target. My planted run printed "skill against the baseline is 0.096" for a yes/no Target, and I couldn't read it.
    - Cost: stuck, then a guess.

19. Guide `:35-37` and `:71-72`: the examples `revenue`, `revenue_echo` and `outcome_date`.
    - None of them is in the example Study (`order_value`, `late`, `order_date`). Its `billing_date` falls on the first of the order's month, so it is never after the outcome.
    - Cost: a moment.

20. `run_plan.py:47`: "proposes leaving out, beside the Run plan's own Proposal".
    - "Beside" means "as well as".
    - Cost: a moment.

21. The Proposal id `leave_out:<Target>:<column>`.
    - `docs/guide/data-quality-rules.md:23` already uses `"leave_out"` for leaving rows out. Here the same word leaves out a Predictor.
    - Cost: a moment.

22. `run_plan.py:1114-1115`: "more often a leak than a finding".
    - In this module a `Finding` is the leak flag itself, so "finding" means the opposite here.
    - Cost: a moment.

23. The printed change `proposes {"target": ..., "leave_out": ...}`.
    - The generic "or the value to use instead" makes no sense for this Proposal.
    - Cost: a moment.

24. `report_prepare.py:701-705`, the duplicates warning.
    - A long sentence with a parenthesis in the middle.
    - "Each copy still counts once more in its own part's fits and scores" took me a second read.
    - Cost: a reread.

25. `split.py:32-34`: "a row with no Unit key (or every row, with no Unit key at all)".
    - "No Unit key" means a missing value in one place and a dataset without a Unit key in the other.
    - Cost: a reread.

26. `split.py:236-238`: `duplicate_groups`.
    - No public function makes these. `data_quality` has no `duplicate_groups`, and `steps_prepare.py:1142` doesn't pass them.
    - Cost: a guess.

27. The explore Report's Run plan section (`report_explore.py:398-401`).
    - It shows `leave_out:` Proposals, but its opening paragraph neither mentions the leakage audit nor links the guide entry.
    - `eda_helper/guide.html` has no `guide-leakage-audit` anchor; it hasn't been rebuilt.
    - A Report reader can't get from the Proposal to its method.
    - Cost: stuck, for a real user.

## Sentences that claim more than their numbers show

These four are untrue in a real run today, because the wiring isn't there (the ticket's own Comments say so):
- `run_plan.py:1120`: "Accepting leaves {column} out of {target}'s Predictors in this run." `steps_explore` does nothing with an accepted `leave_out:`.
- Guide `:37-38`: "Accepted, the column is left out of that Target's Predictors in the run". Same reason.
- `report_prepare.py:701-704`: "The Split keeps each of the N duplicate rows ... in one part with the row it repeats, so no model is scored on a copy of a row it was fitted on." `steps_prepare.py:1142` doesn't pass `duplicate_groups`.
- Guide `:47-49`: "the Split keeps each copy in one part with the row it repeats, so no model is scored on a copy of a row it was fitted on". Same reason.

The rest:
- `run_plan.py:1114-1115`: "which is more often a leak than a finding". A base-rate claim with no number behind it.
- `leakage.py:270-272`: "One column rarely predicts so well unless it holds {target} itself, or was recorded with it or after it, so a model fitted on it would be scored on the answer."
  - It hedges ("rarely"), then states a certainty ("would").
  - An identifier past 0.95 gets this sentence instead of the identifier one. My planted run printed "customer alone predicts late with an AUC of 0.951 ... unless it holds late itself", which is the wrong reason for an identifier.
- `leakage.py:297-298`, and guide `:22-23` in its own words: "An identifier names rows or Units, so a model fitted on it learns those, not something that holds for new ones."
  - Stated as certain. If the same customers come back, what the model learned does hold; `split.py`'s own docstring says the Split answers "known Units, later time" for long-lived Units.
  - When the identifier isn't the Unit key, "resampling whole Units" resamples the Unit key's Units, not the identifier's values. The interval is then narrower than it should be, so "above 0" can overstate.
- `leakage.py:159-161`: "a column recorded after {target}, and moved by it, carries {target}'s own value into the fit". Also guide `:28-29`: "so the Target moves it rather than the other way round". The drawn graph is the person's belief, but both state timing and cause as fact.
- `leakage.py:136-137`: "so it can't predict {target} fairly". This is certain, right after a hedge ("can hold the outcome itself").

## The three costliest stops

1. **Warned `leave_out:` Proposals and the reason rule** (guide `:38-40`, `run_plan.py:1114-1117`). The text says only keeping the column needs a reason. In fact accepting without a reason is refused too, so a user following the text hits a refusal.
2. **`one_column_findings`' type strings and inputs** (`leakage.py:94-98`). A wrong type string gives silently empty or different results. Nothing says how to build `types`, `unit_codes` or the part masks, and there is no example.
3. **What the identifier's "skill" number means** (guide `:69-71`, `leakage.py:292-296`). It is given with no plain-language reading, and a yes/no Target is scored on two different scales (AUC and 0/1 skill).

The module docstring's contradiction (`leakage.py:24-25`) and the Report's missing guide link (stop 27) come close behind.
