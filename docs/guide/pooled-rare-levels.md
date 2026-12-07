# Rare levels pooled, and complete rows

Level: Green Belt
Kind: Method
Runs as: `suite_models.model_rows_of`, `suite_models.pooling_lineage_of`
Source checked: yes

## What it is

Two rules for the rows every always-run model reads, so all of them are fitted and scored on the
same rows.

- **Complete rows.** A row missing the Target, its Unit key, or a number Predictor of either
  list (the full one and the pruned one) that no fill names is left out of every model. A
  category's missing values are read as their own level, and a number Predictor a fill names
  takes its Training mean, median or mode (see Filling missing values). The Report counts the
  rows left out in each part of the Split.
- **Rare levels pooled.** A category's levels with fewer than 100 complete Training rows each,
  or beyond its 50 largest levels, are merged into one level, "Other", for the models only. The
  Clean dataset keeps every level, and the Lineage records which were pooled and why.

## When the Toolbox runs or proposes it

explore applies both, always, in its models step, before any model is fitted. Pooling is a rule
of the always-run models, not a Proposal, so it needs no Decision; the Lineage entry says so.

## What it assumes, and how the Toolbox checks

That the rows left out are like those kept. When many rows are missing a number Predictor no
fill names, the models describe the rows that have it; the counts show how many that is, and
explore proposes a fill once more than a tenth of the Training rows would be left out. prepare can propose a "was
missing" column for a Predictor whose missing values may matter.

A level with few rows gets a coefficient too loose to read, and a Logit can split yes from no on
it alone and never settle; pooling avoids both.

## Its effect size, and how to read it

None of its own. The counts: "the models read 58,200 of 61,000 Training rows; 2,800 were left
out for a missing value". A pooled level's rows are read together: their coefficient is for
"Other", not for any one of them.

## What it can't tell you

Anything about one pooled level alone. When a rare level matters to the business, give it more
rows, or merge it with a level it belongs beside, in prepare.

## Sources

- Wikipedia, "Listwise deletion", en.wikipedia.org/wiki/Listwise_deletion: a row left out
  whole when any one value is missing, and section "Problems with listwise deletion", fewer
  rows, and a bias where the rows left out differ from those kept.
- Wikipedia, "Separation (statistics)", en.wikipedia.org/wiki/Separation_(statistics): section
  "The phenomenon", a 2 × 2 table with an empty cell (a level all yes or all no) separates, and
  section "The problem", the estimate then runs off without end.
