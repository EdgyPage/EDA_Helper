# Using a run's models afterwards

Type: grilling
Status: resolved
Release: 0.2
Blocked by: 06, 10

## Question

How exactly does a person use a run's models after it? The shape is settled in [The 0.2
themes](01-the-0.2-themes.md) (Q23, Q24): a Model card per fitted model, an exact refit, a
pickle saved by the run with a hash check, and predictions on new Raw data that replay the
Cleaning script, types, transforms and pooled levels. Settle: the Model card's form (a table, a
written formula, and a machine-readable copy for the closed-form models); which call refits and
which loads the pickle, and against which public names (with ticket 18); where the pickle lives
in the Study, its hash in the run's record, and the refusal when it won't load; how new rows are
read (the same chunked reading as Raw data) and what the prediction table holds; and how a
narrowed run's models (ticket 10) and a model's settings (ticket 11) show on its card.

## Answer

Resolved 2026-12-05 by grilling (round 3, `.scratch/eda-helper-v0.2/round-3.md`): the user took every recommendation ("all else good"). Q17's offline-policy entry: the user's OK, in their words, "q17: I ok it": one `ALLOWED` entry in `tools/offline_policy.py` for the one function that loads a hash-matched model pickle inside the Study's own runs, added by the build with that reason.

### Q16 - Load or refit: one call

One Run method, `run.model(target, model, predictors="full")` (ticket 18 confirms the name).
It loads the run's pickle when its hash matches and the library versions load it. If the
versions don't load it, it refits exactly from the run's Run file, Clean dataset version and
seed, and prints which it did. Either way it returns one object with `.predict(path)` and
`.card`. There is no second call to refit.

### Q17 - Where the pickle lives, its hash, and the policy entry

- **Where:** `<run>/models/<target>/<model>-<predictors>.pkl`, outside the Data packet. A kNN
  or baseline model holds Training values, so no pickle travels with a Report.
- **Its hash:** each file's SHA-256 is kept in `<run>/models/models.json` and on its Model card.
- **Loading:** one function loads only a file inside the Study's own runs whose hash matches.
- **The two refusals:** a changed file (wrong hash) is refused, saying the file changed since
  the run, and is never refit silently. A file the installed library can't read falls back to
  the refit.
- **The policy entry:** add the `offline_policy` entry for that one function, with this reason.
  The user gave their OK (2026-12-05).

### Q18 - Reading new rows and the prediction table

`predict(path)` reads a Raw data file or folder through `read.raw_chunks` and the Study's
Cleaning scripts. It replays the types, transforms (with their fitted λ) and pooled levels,
chunk by chunk, and writes `<run>/predictions/<model>-<date>.csv` as it goes, never holding the
whole file. Its columns:
- the row number, and the Unit key where there is one;
- the prediction, or each class's chance;
- `interval_low` and `interval_high` where the model gives an interval;
- `uncertain_because`: "level 'X' of site not seen in Training", "price 9,400 above the
  Training range", "order_date missing". The column is empty when nothing applies.

It returns the file's path and prints a count of rows by reason.

### Q19 - The Model card's form

Each model gets a Model card Artifact, `model-card:<target>-<model>-<predictors>`, in two
forms:
- **in the Report:** a section showing the card's contents in plain words;
- **in the Data packet:** a JSON copy.

The card holds:
- the Predictors in order, each linked to its Lineage, with every transform's λ and every
  pooled level;
- for the closed-form models (OLS, Logit, Poisson, quantile regression, Gamma, negative
  binomial, log-OLS): the formula written out ("delivery_days = 2.31 + 0.42 × distance_km +
  ..."), the link function, and every coefficient with its interval, so it can be rebuilt by
  hand;
- for the shallow tree: its rules;
- for every other model: its settings (with defaults), seed, sample, library versions and
  permutation importances on a stated Validation sample of 20,000 rows.

A narrowed run's card says "chosen by `suite.only`". The JSON copy holds no data rows.
