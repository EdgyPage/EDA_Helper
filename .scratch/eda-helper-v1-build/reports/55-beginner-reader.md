# Beginner reader: build ticket 55, the whole of what main will ship

The beginner reader (`.claude/agents/beginner-reader.md`, Opus) read a preview of main's tree,
built with `tools/export_main.py --preview` into `<scratchpad>`: the README, `CHANGES.md`, the
Toolbox's public names, docstrings and the refusals a beginner meets, the Workflow notebooks,
the Statistics guide and the Copilot files. It followed the README's Steps 1 to 21 in a folder
of its own under `<scratchpad>` (cells run as scripts; no browser, so Step 15's
`run.edit.json` was written as the Dashboard writes it), and started a periods and an effects
run to read their notebooks. Advisory only: the user decides what changes. "Fixed" or "For the
user" after a plain error is ticket 55's reply; every stop below is left for the user.

What matched: the runs' output agrees with the README almost everywhere: 15 Proposals at
prepare's Step 3, 14 taken by `accept_all`, `type:billing_date` left with its warning, three
more stops, `clean-orders-1`, explore's `Step 1 of 8` ending "Every check passed.", one stop at
Step 5 of 8 dropping `distance_km` and `fuel_cost`, three open model Proposals, and
`packet/table/leads-order_value.csv` with 22 Leads, 9 naming harbour. Every Dashboard label the
README and Copilot files name is in `dashboard.html`; the explore Report uses none of the words
Copilot file 05 bans.

## 1. Plain errors

1. **Applying the same edit twice** (README Step 16, line 550, and each Workflow notebook's
   step 2 text): "If it prints `run.edit.json changes nothing in the Run file`, the edit is
   applied already". A second `run.apply_edit("run.edit.json")` is refused instead with
   "run.json has changed since the Dashboard opened it ... redo the edit": once applied, the
   edit's `base_hash` no longer matches (`run_file.py:246`). **For the user** (the code or the
   text could be the one to change).
2. **The explore Report says no transform was offered for Predictors prepare transformed:**
   "distance_km (used as it was read): no transform was offered for it", and the same for
   `travel_minutes` and `fuel_cost`, though prepare accepted `transform:distance_km` and the
   others and its Lineage holds them. `report.py:528-535` looks for a Lineage entry at step
   `transform_proposals`; prepare records the transform at `clean_dataset_export`, on
   `distance_km_log`. False on every run. **For the user** (a Toolbox bug, past a release
   ticket's plain-error fix).
3. **Box–Cox's guide entry** (`docs/guide/box-cox.md:26`): "explore shows both columns and uses
   what the Decision kept"; the models' Predictor lists show the raw columns, "used as it was
   read". **For the user**, with 2.
4. **An invalid worked example:** `copilot/04-answering-proposals.md:80` and the refusal at
   `eda_helper/steps_prepare.py:987` both gave `{"transform": "log"}`, which
   `suite_transforms.transform_row` refuses ("log isn't a transform the Toolbox makes").
   **Fixed:** both now give `{"transform": "yeo_johnson"}`, a transform the table holds (the
   example's transform Proposals hold `{"transform": "box_cox", "lambda": 0}`).
5. **The Toolbox's printed hint for `type:billing_date` leads to a refusal:** `accept_all`
   prints "such as run.decide("type:billing_date", "accept", reason="...")" (`run.py:554`),
   and the no-reason refusal suggests `reason="why it is right anyway"` (`run.py:510`).
   Followed, the Decision is recorded, then the next `run.go()` refuses: "'billing_date' reads
   both day first and month first, and its type Decision doesn't say which". Copilot file 07
   and the README say to change it, never accept. **For the user.**
6. **The explore and effects notebooks' self-check** says "each Proposal in `proposals` has a
   Decision in `decisions`"; README Step 21 says to leave the three model Proposals open, since
   answering them reopens the Confirmation part. The effects notebook's step 4 makes a Proposal
   but isn't a ◆ step. **For the user.**
7. **README Step 11** (line 371) lists the Step 4 stop as "which values mean missing ...
   `currency` to drop ... `order_id` as the Unit key". On the example, `missing:late` came at
   Step 3; Step 4 brought `was_missing:*`, `drop:currency`, `unit_key:order_id`,
   `grouping:supplier` and `top_levels:supplier`. **For the user.**
8. **README Step 11** (lines 367-368): "A step done before isn't run again: it is read back
   from its Checkpoint". After each Decision, Steps 4 to 6 printed "all: done in 1.8 s" and ran
   again (their inputs changed); only Steps 1 to 3 were "done before, kept from its
   Checkpoint". **For the user.**
9. **Median, not mean** (`docs/guide/why-no-mean-for-skewed-data.md:27`): "the difference in
   medians and the percentile contrast sit beside the difference in means". The explore
   Report's group claims give only the largest gap between two levels' means, omega squared
   and the rank tests. **For the user.**
10. **Percentile contrast** (`docs/guide/percentile-contrast.md:17`): "effects gives it for
    each Node's numeric Predictor"; the explore Report cites the entry too. **For the user.**
11. **An explore table's caption** (`table:best-models-order_value`) says the worst Segment's
    "gap scored on the Confirmation part ... is the fairer size"; the Confirmation part's
    section then says that Segment holds no Confirmation row, so isn't scored there. **For the
    user.**

## 2. Stops

### README

- L214-222, "Write these values in place of the ones there, leave every other key as it is":
  it replaces one key inside `inputs` and `split`, not whole objects, in a Run file of about 80
  lines. A reread.
- L267, "then the run's 7 steps, none done yet": `open_run` prints the steps' function names
  (`raw_data_profile`, `type_proposals`), not the "Step 3 of 7: ..." titles; after
  `accept_all` it says "3 of this run's 7 steps are done" while Step 3 still waits on
  `billing_date`. A moment.
- L337, the reason "Billing is on the first of each month": checked it against the data (true).
  A moment.
- L344, `["Low", "Medium", "High", "Urgent"]`: the data has no "Urgent"; would a level the data
  lacks be refused? A moment.
- L377, the Split Proposal: "None of 20 draws met the balance rule ... Accept it, or loosen the
  rule", yet accepted in bulk with no warning; its strata are `["supplier"]` because accepting
  `grouping:supplier` makes it one, while explore groups by `site`; "29% of the Training part's
  rows" left out alarmed until the guide said "about a quarter". Stuck.
- L646-649, "Read 'Leads' closely ... Several Leads here name the site harbour": 22 Leads, all
  Partial, 13 not about harbour. Stuck (costliest stop 1).
- L729-734, periods: its notebook also needs `objective.targets`, and the example's Periods are
  in the staffing data while the sentence suggests orders. A moment.

### CHANGES.md

- L32, "Every claim in it says its n": Lead sentences give n on a second line. No real stop.
- `requirements.txt`'s header names "(ticket 01)", "(ticket 04)", internal references. A moment.

### Docstrings and refusals

- Only `new_run`, `open_run` and `to_csv` have a `>>>` example. A moment each.
- `Run.decide` (run.py:162), "such as "date" for a column's type": for a date column that
  answer is refused later, needing a format. A moment.
- `type:late`'s Proposal: "100.0% of its 49,151 values (230 of 50,183 rows NULL or empty
  aside)": the 802 "N/A" aren't in the aside. A reread.
- `top_levels:supplier`, "its top levels for models": what models do with "other". A moment.
- A steps_prepare.py refusal says "Analysis reads only a Clean dataset divided into its three
  parts"; "Analysis" is never defined for the user. A CONTEXT.md lookup.

### Workflow notebooks

- explore cell 9, "The plan warns that site has one level over 95% of rows": not the example's
  data. A moment.
- effects cell 1, "its adjustment set", "E-value or robustness value": named, not explained. A
  moment.
- periods and effects cell 9 reuse explore's Run plan examples ("late was offered as a
  Predictor of itself"). A moment.

### Reports

prepare:

- Date histograms, "Freedman–Diaconis, 36 bins, each 19.44 wide": the bins are days from the
  first date, unsaid; `billing_date` (24 dates) shows every third bin empty. A reread.
- `items`, "100 bins ... each 0.11 wide" for whole numbers 1 to 12: 88 empty bins. A moment.
- The Split, "once an Analysis run fits models": undefined word. A lookup.
- `table:power-transforms` caption, "read on a seeded sample of 200,000 rows, stated in the
  table, where it has more": couldn't parse it. A reread.
- Method badges "Green Belt A Method", "Black Belt An Idea": the Level and Kind, guessed. A
  moment.
- `split_left_out` and `split_stratum_weight` in the CSV: `to_csv`'s docstring names only
  `part`. A moment.

explore:

- Summary, site: "largest gap between two levels' means (harbour less central) 50.46", Welch
  p = 7.3e-22 against Kruskal–Wallis p = 0.17; the spread difference shows only in a Test
  ledger note (Brown–Forsythe p = 1.1e-151). Stuck.
- "8 claims on the chosen models' scores": eight near-identical Primary claims. A reread.
- Confirmation: gradient boosting's median error 56.2 with skill 0.298 against OLS's 64.1 with
  0.296; and two columns, `skill` and `skill_against_baseline`. A reread, then the guide.
- `large_miss_share` is 0.100 for every model (10% by definition, said only in the Leads
  entry). A reread.
- I-MR chart: "44 of order_value's 83 weeks lie outside their limits" on seasonal data. A
  moment.
- "Samples": nine identical lines. A moment.
- Lineage, "making distance_km: Left out of ... pruned models"; step names differ from
  prepare's. A moment.

### Statistics guide

- the-split.md:10, "Before any Analysis": undefined. A stop.
- The Split, "The strata are your Grouping columns crossed": the only place saying why supplier
  became a stratum. A reread.
- Box–Cox, omega squared, VIF and the Unit-resampled interval read well.

### Copilot files

- 01 R3, "ending in a letter, or in digits after letters": is "q3" allowed? A reread.
- 01 R6, "the notebook's step 2 says which path": only under "no module named". A moment.
- 02 R13, `"orders-1.py"` for `orders.csv`: the example's source is `orders.zip` (03 R8 covers
  it). A moment.
- 04 R8, "names the run's folder so each Artifact opens": README Step 15 never names this
  Dashboard field. A moment.

## 3. Overclaiming

explore Report:

- "Pearson's correlation test: r = 0.603, df = 39,095, p = 0, n = 39,097" (and Spearman's
  "p = 0"): a p-value is never 0.
- Partial Leads such as "at 4 ≤ items ≤ 11, every model misses by more (90th-percentile error
  312 ... against 206 ...). No column checked explains the gap ... Something here may not be
  measured.", where the same Report says the misses grow with order_value's level: larger
  orders missing by more explains the items, fuel_cost, distance_km and travel_minutes bands.
- "The Confirmation part was opened once for order_value, after every choice was made on the
  Validation part", with three model Proposals still open.
- prepare: "the transform brings the skew to -0.10 and the Q–Q correlation to 1.000"; the table
  holds 0.9996.

Statistics guide:

- why-no-significant.md:15, "a gap of a few cents in order value gives a p-value far below
  0.05" at "hundreds of thousands of rows": with this example's spread (SD about 203, about
  39,000 rows) a few cents gives p near 1.
- leads.md:10-11, "A model that misses at one site ... is rarely broken": a rate claim with
  nothing behind it.
- the-split.md:23, "worse on next year's (by about 30% in the research below)", stated flatly
  before it is called "one made-up business".
- the-split.md:83, "their better scores didn't mean better models": uncited internal research.
- anderson-darling.md:78, "With 200,000 rows any real column sits some way from every textbook
  curve, and a test would reject them all".

## 4. The three costliest stops

1. **explore's Leads and the harbour finding** (the explore Report's Summary and Leads; README
   lines 646-649): the README promises "something no column holds" at harbour; the Summary
   gives a mean gap with tests that disagree, the spread difference is in a Test ledger note,
   and 22 Partial Leads, most not about harbour, several reading as "big orders miss by more",
   all end "Something here may not be measured".
2. **When and how to answer Proposals:** the notebooks' self-check against README Step 21; the
   Toolbox's own `billing_date` hint, recorded then refused; re-applying an edit refused in
   words the README doesn't predict.
3. **The Split Proposal** (prepare, Step 6 of 7): it fails its own balance rule, says "Accept it,
   or loosen the rule", is accepted in bulk without a warning, is stratified on supplier by a
   side effect of `grouping:supplier`, leaves 29% of the Training rows out, and speaks of an
   "Analysis run".
