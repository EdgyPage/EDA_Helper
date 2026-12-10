Beginner reader report for build ticket 11 (worktree: its worktree, `git diff bffb8b9`)

What a user sees from this diff:
- the Model library's `cox` row and the new baseline `purpose`, shown as the Dashboard's model checkbox help (`${row.purpose} Its tier, ...`);
- the new sizes' `meaning` texts and the `big_o` texts, shown in the Report's Run summary under "The sizes the stated costs name";
- the guide entries those rows point to.

I could not run a Workflow to see a Report. With the `cox` row in place, `import eda_helper.suite_models` fails with `KeyError: 'cox'` (`code = MODEL_CODE[data["name"]]`), so every Workflow and the Dashboard's data fail too until ticket 26 lands. The ticket already notes this. As things stand, a user's first contact with this change would be that traceback.

## Stops

1. `eda_helper/rules.json` (cox row): `"purpose": "How each Predictor raises or lowers a time-to-event Target's hazard, scored by Harrell's C."`, guide entry `cox`.
   - Expected: `docs/guide/cox.md` to describe this model.
   - What I found: cox.md line 5 says `Runs as: survival.cox_of, survival.hazard_ratio_of, ...` and never names `suite_models: cox`. Lines 18-19 say explore "fits a Cox model with one term ... against each number Predictor", and line 43 says "With one term, it says nothing of how Predictors work together". The row reads as a model over a list of Predictors (`cox_fits`: "on each list of Predictors"). Nothing in cox.md mentions Harrell's C; I only found it by searching, in `docs/guide/concordance.md`.
   - Cost: stuck. I could not tell whether the library's cox is the one-term model in the guide or a model with several Predictors.

2. `eda_helper/rules.json` (baseline row): `"The simplest guess, the Training median, each class's share or Kaplan-Meier overall, which every model should beat."`
   - "Kaplan-Meier overall" is a noun phrase with no curve and no prediction attached. I had to work out what the baseline predicts for a time-to-event Target.
   - `docs/guide/baseline-model.md` (its guide entry) covers only number, yes/no and class Targets (lines 10-13). The answer is in concordance.md line 22: "Kaplan-Meier over every row as the baseline". That is a different wording in a different entry.
   - Cost: reread, then a lookup.

3. `rules.json` size `survival_horizons`: `"the days at which a survival curve's share without the event is read"`, default 3.
   - I read it as "3 days". It is a count of horizons (concordance.md: "at 30, 90 and 365 days").
   - It also uses "survival", which CONTEXT.md's Time to event entry lists under `_Avoid_: survival time` (and the row's family is `"survival"`).
   - Cost: reread.

4. `rules.json` size `percentile_method_values`: `"the fewest values capability's percentile method reads its own tail percentiles from; below it, the best family's"`.
   - I had to parse "below it, the best family's" as "below this many values it uses the best-fitting distribution family's tail percentiles". "Family" here means a distribution family, not the Model library's model family.
   - Cost: stuck for a while.

5. `rules.json` size `capability_week_resampling_calls`: `"times the step runs capability: once for each name it reads"`.
   - "Each name" of what: a column, or a spec limit? Nothing nearby says.
   - Cost: reread, then a guess.

6. `rules.json` sizes `nearest_site_calls` / `location_clusters_calls`: `"once for each place"`.
   - "Place" is not a CONTEXT.md word. I guessed it means a latitude/longitude column pair.
   - Cost: a moment.

7. `rules.json` size `top_terms_calls`: `"once for each text column and yes/no Target"`.
   - Each pair of the two, or each of either? I guessed pairs.
   - Cost: a moment.

8. `rules.json` size `horizon_weeks`: `"weeks a forecast carries forward, and each of its Validation and Confirmation parts"`.
   - I had to reread to see that it means the Validation and Confirmation parts are each this many weeks long.
   - Cost: reread.

9. `rules.json` sizes `spread_periods` / `mcb_calls`: `"periods the comparison with the best level reads each level's spread across"`.
   - "The comparison with the best level" is MCB, which a Green Belt doesn't know. The guide entry `comparison-with-the-best.md` exists, but nothing links the phrase to it in the Report's size list.
   - Cost: a moment, then a lookup.

10. `rules.json` sizes `k_km`, `m_t`, `m_tc`: these short names appear in the Report as `k_km`: "levels drawn as their own Kaplan-Meier curve".
    - The meaning carries them, but `m_t` against `m_tc` (Training against Confirmation sample) took a second look.
    - Cost: a moment.

11. `rules.json` cox `big_o`: `"O(cox_iterations·n_tr·q²) + O(n_tr·log n_tr) + O(survival_horizons·n_v·q)"`.
    - Readable once stop 3 was resolved. Until then, the third term read as "3 days × rows".
    - Cost: a moment.

`weight_cells` and `week_chunk_rows` appear in no `big_o` text, so the Report never lists them. No stop for a user there.

## Sentences that claim more than their numbers show

- `rules.json` cox row purpose: "How each Predictor raises or lowers a time-to-event Target's hazard". "Raises or lowers" reads as causal. The guide's own entry says "goes with" (cox.md line 10) and "Why the rates differ: the Predictor may stand for something else" (line 42).
- `rules.json` baseline purpose: "...which every model should beat." This is not new to this diff, but it now covers time-to-event as well. It states as a rule what is really a check: concordance.md and baseline-model.md say "by more than the interval's width".

## The three costliest stops

1. The cox row against `docs/guide/cox.md`: a multi-Predictor library model scored by Harrell's C, against a guide entry about one-term fits that never mentions Harrell's C or `suite_models: cox` (stuck).
2. The baseline's "Kaplan-Meier overall", with `docs/guide/baseline-model.md` silent on time-to-event Targets (reread plus lookup).
3. `percentile_method_values`' meaning ("below it, the best family's"), closely followed by `survival_horizons` reading as a number of days (stuck / reread).
