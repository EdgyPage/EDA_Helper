I read the public API, guide entries, and planted comparison output. These methods have no Workflow notebook or Report exposure yet.

### Reading stops

- `graphical_models.py:62–66,120–122,161–167` — **Stuck.** I expected a runnable example. “IAMB,” how to obtain the `CrossProductTable` inputs, whether `target` takes a column or Node name, and how `training` positions align with `unit_codes` held me up.
- `graphical_models.py:29–32` — **Reread.** “Possible children” became `found_children`. I checked the guide to see whether those directions were inferred or established.
- `graphical_models.py:50–51,164–167` — **Reread.** “Positions in Training” left me checking whether `sample.rows` indexes the input `training` array or the full columns. I looked up “Unit” in `CONTEXT.md:251–257`.
- `graphical_models.py:129–130,154–158` — **Reread.** “Agree on 2 of 4” leaves me guessing what the four count. The link sentence leaves the strength and interval unlabeled and their Validation source implicit.
- `graphical_models.py:176–209` — **Reread.** “Complete sampled Training rows” requires knowing which missing values exclude a row. The fold refusal leaves me guessing which column failed and which rows to inspect. “Score its chosen penalty” took a guide lookup.
- `graph_data.py:162–168,397–398` — **Moment.** I expected the threshold booleans to be complements. “Present values” left me wondering whether the helper filters missing inputs.
- `docs/guide/markov-blanket.md:18,25,38–41` — **Reread.** “The search” could be blanket or Predictor search. “Binned adjustment” needed a lookup. I could interpret the example interval but had to look elsewhere for its confidence level.
- `docs/guide/gaussian-graphical-model.md:27–31` — **Reread.** “Rows used to fit each fold” sounded like the held-aside rows described immediately before.

### Apparent overclaims

- `graphical_models.py:154–158` — “The data finds a link the graph lacks” reads as confirmation even when Validation is weak or unmeasurable.
- `docs/guide/gaussian-graphical-model.md:10–11` — “The pair stays related” reads as established before the guide qualifies it as a fitted association.

### Three costliest stops

1. Constructing the public calls.
2. Interpreting comparison counts and measurements.
3. Diagnosing a refused fit.
