# Beginner read of ticket 36 (worktree v06-36)

**What I read:** the changed text in `CHANGES.md`, `docs/guide/leakage-audit.md`, and the changed files in `eda_helper/`. I also built the Run plan for 12 small cases, using the tests' made data, to see the printed text. I did not run a whole Workflow or render a Report page or the Dashboard, so I read `report_explore_opening.py`'s and `dashboard.py`'s sentences from source. No file in the repo was changed.

**Can a beginner say what a missing warning means?** Yes. "A Predictor with no warning isn't shown to be safe: a check may not have run for its Target, and a value recorded after the outcome can score too low to be noticed" was clear at first read. Stops 1 and 2 work against it.

## Stops

**1. Stuck. "Every check passed" beside a Predictor listed as later than the outcome**
- Where: the plan's evidence (added to at `eda_helper/run_plan.py:3057`). Explore, `billing_date` offered but not named in `known_times`.
- Quoted: "Every check passed." The table in the same plan says: "billing_date | later than the outcome | ... on 3 Training rows: a value recorded after the outcome can hold the outcome itself ... Remove billing_date from revenue's Predictors, or check its dates in prepare."
- Expected: a refusal, or at least a warning. There was neither. The evidence counts only the "not known" ones ("2 of the 3 listed are not known"), so it never mentions the late one.
- Confused by: the table tells me to remove the column, the plan says all passed, and `accept_all()` would go ahead. I found the rule only in a private docstring (`run_plan.py`, `_known_times_of`). Naming the column turns the same fact into a refusal, which seems backwards.
- The ticket leaves the refusal itself to the maintainer. The wording gap stands either way: the evidence could count the later ones.

**2. Stuck. The Report contradicts the plan on the dataset's own columns**
- Where: `eda_helper/report_explore_opening.py:179-187`, shown when columns were read from other datasets.
- Quoted: "The columns of {dataset} itself have no time of their own to check: even where it holds dates, the run can't tell when each of its other values was recorded. The run takes each one as known before the outcome".
- Then: "The Run plan's table table:run-plan-leakage-checks says for which Targets it checked whether these columns give the Target away."
- Confused by, first: the plan now lists those columns as "not known", and `columns.known_times` can give them a date that is checked. The first passage was not changed and now reads as untrue.
- Confused by, second: "these columns" follows a paragraph on the dataset's own columns, so I took it to mean those. It seems to mean the ones read from other datasets, as the old sentence did.

**3. Stuck. "Not known", because "It was known at ..."**
- Where: `eda_helper/run_plan.py:2994` and `:3002`.
- Quoted: "not known | It was known at order_date, but effects.outcome_time_column names no date to compare it with." Also: "It was known at outcome_date, which is before outcome_date on only 0 of 500 Training rows. On the rest, a date is missing or both fall on the same day or time."
- Expected: "not known" to mean that nobody has said when.
- Confused by: here I had said when. The label really means "not shown to be before the outcome". The guide (`leakage-audit.md:45`, "nothing says when it was recorded") doesn't cover this case. The first sentence also doesn't tell me to set `outcome_time_column`.

**4. Reread. I said it was known early, and am still told to leave it out**
- Where: `eda_helper/run_plan.py:3351` and the warning beside it. `revenue_echo` was named with `order_date`, earlier on every Training row.
- Quoted: "When was the value of revenue_echo first available, before revenue was known or after? ... table:run-plan-known-times lists its time as: known before the outcome. Accepting leaves revenue_echo out".
- Confused by: it asks a question I had answered, then prints my answer. The warning still wants a reason "saying why revenue_echo is known before revenue is". I guessed that I should reject and repeat myself. No text says that naming a time doesn't withdraw the Proposal.

**5. Reread. The guide lists four checks, and the plan's table names others**
- Where: `docs/guide/leakage-audit.md:16`, "It looks for four things", against `run_plan.py:188-191`: "one-column score", "possible child of the Target", "named date or date Predictor later than the outcome", "child of the Target in a drawn Causal graph".
- Confused by: "possible child" isn't in this entry. I found it in `markov-blanket.md:32`. The identifier check has no row of its own, and I guessed it is part of the one-column score. The guide first uses "one-column score" at line 71 without saying that it is the "too good to be true" check.
- Lines 26-28 still say the date check is "in an effects run", and lines 61-63 say both Workflows refuse.

**6. Reread. "whatever you say of it"**
- Where: `docs/guide/leakage-audit.md:61-63`.
- Quoted: "Both also refuse a date Predictor that you name there when its own dates are later than the outcome's, whatever you say of it."
- Confused by: "there" points at `columns.known_times`, which is introduced only at line 65. I read the sentence three times. It also doesn't say what happens to one that I don't name (stop 1).

**7. Reread. "Every column of the Target's own dataset starts here"**
- Where: `docs/guide/leakage-audit.md:45`. The same claim is in `CHANGES.md:81-87` ("is listed as not known until you name it"), in `run_file.py:60-63` ("One named nowhere here is listed as not known") and in the Dashboard's help (`dashboard.py:335`).
- Confused by: an unnamed `billing_date` was listed as "later than the outcome". The `run_file.py` sentence is also untrue of a linked column, which is listed by its link.

**8. Reread. The check's name, "named date or date Predictor later than the outcome", Ran: "yes"**
- Where: `eda_helper/run_plan.py:190`.
- Confused by: it reads as a finding. "Later than the outcome: yes" looked like bad news. The other names are findings too ("possible child of the Target: yes").
- In the linked case it says "No Predictor has a date in the Target's dataset to compare with shipped" with Ran "no", though `oven_temp` had just been read by its date.

**9. Reread. The `known_times` docstring doesn't name the other key it needs**
- Where: `eda_helper/run_file.py:60-63`: "A column whose date is later than the outcome's is refused."
- Confused by: it doesn't say that the outcome's date is `effects.outcome_time_column`, or that nothing is compared without it. The guide and the Dashboard do say so. In explore I would not look in a section named `effects`.

**10. A moment. "read before the cutoff by a link"**
- Where: `eda_helper/run_plan.py:196` and `leakage-audit.md:39`.
- "Cutoff" and "link" are explained in neither place. I opened `CONTEXT.md` for both (one lookup). The Why beside it is clear: "only where its baked_at ... is before the row's outcome time".

**11. A moment. "so nothing reads what it says"**
- Where: `eda_helper/run_plan.py:2873`: "columns.known_times names staf, which isn't a Predictor of any Target, so nothing reads what it says."
- "It" could be the column or the entry. The fix that follows is clear.

**12. A moment. "It can't read the type of billing_date"**
- Where: `eda_helper/run_plan.py:3163`, beside Ran: "yes".
- I guessed that dates are skipped by this search. "didn't check billing_date, a date" would say so. Line 3148, "The search doesn't read a Target of this type", doesn't name the type either.

**Clear at first read:** the refusal of a named late date (column, date, outcome, row count and both ways out), the refusal of a `known_at` that isn't a date, the guide's `discount` / `quoted_on` example, and the caption of the known-times table.

## Sentences that claim more than their numbers show

- "Every check passed." (plan evidence), printed where a Predictor is listed as later than the outcome, and where only some checks ran: a Target of classes had no one-column score. An EDA run says "Every check that was made passed" only where linked columns exist.
- "A score for those was tried on made data: it warned about true early readings as often as about late ones, so it wasn't added." (`leakage-audit.md:72-73`). It gives no rate or size, and doesn't say the data was one small made example. The ticket holds the numbers.
- "known before the outcome" (`run_plan.py`, `KNOWN_BEFORE`), the same label for a date checked on every Training row and for my own unchecked word. Only the Why column tells them apart ("No date was compared"). The leave-out Proposal repeats the label without the Why.
- "It was known at order_date" (`run_plan.py:2994, 3000, 3002`) and "review_score was known at billing_date" (`leakage.py:170`). These state as fact what the Run file says.
- "revenue_echo predicts revenue almost alone, which is more often a leak than a real signal." (the Proposal's warning, not changed by this ticket). A frequency with no number or source, now beside a sentence saying that a score can't tell.

## The three costliest stops

1. **Stop 1:** "Every check passed" beside "later than the outcome ... Remove billing_date", with no warning.
2. **Stop 2:** the Report says that own columns have no time to check and are taken as known before the outcome, which the plan contradicts. "These columns" points at the wrong ones.
3. **Stop 3:** "not known" explained by "It was known at ...".
