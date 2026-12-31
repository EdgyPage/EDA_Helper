# Beginner reader: ticket 06, transforms are chosen in explore

**What I read and ran:**
- I read the changed user-facing text: CHANGES, CONTEXT, README step 6 and step 11, the five guide entries, Copilot 20, and Copilot 37 beside it. I also read the changed docstrings and the refusals.
- I ran prepare on the example data, with `transform:distance_km` and `transform:items` written by hand.
- I ran explore on a small made-up dataset of 6,000 rows with zeros in `orders`.
- All runs were in a scratch folder. I changed nothing in the worktree.
- I did not read every public docstring, only the ones this ticket changed. I did not trigger a failed power fit or the "no λ" refusal; I read those in code only.

Paths are relative to `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v07-06`.

## Stops

**1. Stuck. The page says nothing is proposed, then shows a Proposal that "is proposed".**
- `eda_helper/steps_prepare.py:122`: "Prepare ... proposes no transform for one, such as its log."
- A few lines lower on the same Report page: "Proposal transform:distance_km ... no standard λ lies inside that interval, so the nearest, λ 0, the log, **is proposed**" (`eda_helper/suite_transforms.py:994-1002`).
- I expected my hand-written request to be described as mine. For `items`, the text does say "The Run file holds a Decision on a transform of items, so this is its Proposal". For `distance_km`, where the transform would help, that sentence is missing. The tutorial's reader meets exactly this case.
- The guide has the same clash: `docs/guide/box-cox.md:58` and `yeo-johnson.md:49` still quote "is proposed".

**2. Stuck. `standard_inside` is False, yet the standard power is used.**
- `eda_helper/steps_prepare.py:436-438`: "standard_inside says whether a standard power ... lies inside λ's interval, **and so is used in its place**."
- In the example's table, all five rows have `standard_inside` False, yet `lambda_used` is 0 (log) or 0.5 (square root). For `distance_km` the interval is 0.045 to 0.069 and `lambda_used` is 0.
- The caption says False means the standard power is not used. The real rule, "the nearest is used even when none lies inside", is only in the Box–Cox entry and in the `distance_km` Proposal.

**3. Stuck. The tutorial's Step 6 stop doesn't show what the tutorial says it shows.**
- `docs/main-readme.md:406`: "`Step 6 of 8`: new columns, each beside its raw one: `distance_km_log`, the log you asked for in `run.json`."
- The printed stop lists four Proposals, all about dates. `distance_km` isn't mentioned, because its Decision already exists.
- I went back to `run.json` to check whether my line had been read. Nothing printed confirms it until the Report or the Clean dataset.

**4. Reread. `lambda_used` and `used_as` for something nobody used.**
- Table row: `items | ... | lambda_used 0.5 | used_as square root | ... | would_help False | ... left as it is.`
- I read "used" as "prepare did this". It means "the λ the after columns were worked out at".
- Names such as `lambda_tried` and `tried_as` would have saved the reread.

**5. Reread. `would_help` against its own caption.**
- `eda_helper/steps_prepare.py:438`: "would_help says whether the power makes the column much less skewed."
- `items` goes from skew 0.8712 to 0.248, which looks much less skewed, yet `would_help` is False.
- The real rule is in the reason column and the guide: skew beyond ±1, λ changes something, and the Q–Q correlation rises. The caption doesn't give it.
- "Would help" also sounds like "would help a model", which the paragraph above says prepare can't know.

**6. Reread. How to add a transform by hand.**
- `docs/guide/skew-and-qq-correlation.md:30-36`: "write a Decision for it in `run.json`".
- I first tried what the rest of the Toolbox teaches, `run.decide("transform:price", 0, reason="log")`. It answered: "No Proposal of this run has the id "transform:price". No Proposal waits for a Decision now: call run.go() to carry on."
- That refusal doesn't say that a transform is asked for in the Run file, or point to the guide.
- The JSON has `made_in_bulk` and `stale`, which neither the guide nor README step 6 explains. I copied them and hoped.
- `"answer": "change"` also puzzled me, since there is no Proposal to change.

**7. Reread. λ 0 on a column with zeros.**
- `docs/guide/skew-and-qq-correlation.md:37-40`: "0 for the log ... A column with a zero or a negative takes Yeo–Johnson at that λ instead."
- `docs/guide/yeo-johnson.md` says λ 0 is log(value + 1) for values at or above zero. `box-cox.md:49` says "never log(1 + value)", and `yeo-johnson.md:43` says the Toolbox "never offers it by default".
- So pasting the example for a column with zeros gives the transform two entries warn against, with no warning at the paste.
- In my run, asking for λ 0 on `orders` (30% zeros) went through with no word printed.

**8. Reread. Explore's Report says "no transform was offered for it" for every Predictor.**
- `eda_helper/report_explore_models.py:464`, unchanged text that this ticket makes common: "price (used as it was read): no transform was offered for it".
- The same page says `price` was tried straightened. It also lists `price_staff_product_straightened_... (used as it was read)`.
- The sentence means "prepare made no transformed column". I read it as "nothing was tried".

**9. Reread. The zero flags table doesn't say which columns, or how many zeros.**
- `eda_helper/moves.py:35`: "on gives the model a flag beside each number column **with enough zeros** in the Training part".
- The number (at least 20 zeros and 20 other values) is in the guide and in the run log, but not here. The table names no column, so I couldn't tell that `orders_is_zero` was the flag tried.
- The Dashboard help (`eda_helper/dashboard.py:509`) and the Run file text (`eda_helper/run_file.py:128`) also say only "enough zeros".

**10. Reread. The zero flags table gives no reason for its choice.**
- My run: `ols | off (frozen) | 1.307` and `ols | on | 1.307`, the same score and interval.
- The predictors table has a sentence under it saying why a list was kept. This one has none. The run log does have it: "had no smaller Validation loss than the numbers alone, so the search kept off."
- I also wondered why a flag changed nothing. The rote features had already made splines and bins of `orders`, but nothing says so.

**11. A moment. "both ways".**
- `docs/guide/skew-and-qq-correlation.md:27`: "explore tries each skewed column both ways". I had to work out that this means as it is, and straightened.

**12. A moment. The Step 6 title.**
- `eda_helper/workflows.py`, printed at the stop: "propose the new columns made from dates **and combinations**". "Combinations" isn't explained in the notebook at that point. It is also marked with a Decision (◆), though half of the title only shows something.

**13. A moment. "evidence" for a flag in the run log.**
- "Made from orders (zero flag) for the models to read" is logged even when every model then kept `off`. I read it as "a model reads this".

**14. A moment. `docs/guide/guided-search.md:91-93`.**
- "... and all Validation rows, but for the flags where a number is zero, which they try on every Training row." I first read "but for" as leaving the flags out.

**No stop:** the refusal for a misspelled column was clear and told me what to correct. "Linear models ask for normal errors, not normal Predictors" was clear at Green Belt level, and it corrected something I believed. The guide's paragraph on `orders_is_zero`, the CONTEXT entry and the CHANGES entry read easily.

## Sentences that claim more than their numbers show

1. "Explore tries each skewed column both ways and keeps the transform only where a model predicts better with it." (`eda_helper/steps_prepare.py:122`, shown in the Report and the notebook; also `skew-and-qq-correlation.md:27`)
   - Per `guided-search.md`, only seven kinds of model try it. Each tries all its skewed columns straightened together, not column by column.
   - It is kept only where a paired interval lies wholly above 0. In my run, `straightened` scored better for ols (1.277 against 1.307) and was not kept. "Predicts better" should be "is shown to predict better".
   - With `suite.search` `"off"`, that comparison doesn't run at all.
2. "explore tries them and keeps one only where a model predicts better with it." (the caption of `table:power-transforms`)
   - Same as above. "Them" is also wrong: per `box-cox.md`, explore fits its own λ and never rounds it, so it doesn't try the log or square root listed in this table.
3. "Your own data needs no such line: explore tries the log of a skewed column itself." (`docs/main-readme.md`, step 6)
   - Explore tries the best-fitting power, not the log. It does so only for some models.
4. "whether one helps is for a model's score to say, and explore finds out." (`docs/main-readme.md`, step 11)
   - "Finds out" is a certainty. Often the interval includes 0 and nothing is shown either way.
5. "The table of shapes finds no need for one" (`eda_helper/suite_transforms.py:829`)
   - The table measures shape. It can't show that a model has no need. "Finds its skew within ±1" is what it shows.
6. "Its skew is beyond ±1, and λ 0 would straighten its Q–Q plot." (the reason column)
   - Mild. For `fuel_cost`, the skew goes from 1.907 to −0.5322 and the correlation from 0.9291 to 0.9919. "Straighter" fits the numbers; "straighten" sounds complete.

I found no causal claim and no "significant" without a size in the changed text.

## The three costliest stops

1. **Stop 1:** "proposes no transform" followed by "is proposed" on the same page, in the tutorial's own example.
2. **Stop 2:** the caption says a standard power is used because it lies inside the interval, and every row shows it used while outside.
3. **Stop 3:** README step 11 says the Step 6 stop shows `distance_km_log`, and the printout never mentions it.
