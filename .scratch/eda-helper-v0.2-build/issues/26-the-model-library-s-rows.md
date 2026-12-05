# The Model library's rows and its guide page

Type: task
Status: open
Blocked by: 12, 20, 23, G12

## What to build

- **The rows in `rules.json`** (D12 Q1, reading R2): each Model library row's name, title, what
  it's for (one line), Target types, tier, family (G12), its vetted settings with default and
  range (D11 Q8 and Comments), its stated cost (ticket 12), the reason it is out (out rows
  only) and its guide entry's anchor. `suite_models.MODELS` joins each row to its fit and
  predict functions.
- **The renames** (D12 Comments): the model rows `gamma` and `negative_binomial` become
  `gamma_regression` and `negative_binomial_regression`, so `suite.add` names one thing; their
  Proposals and the Run file's allowed names follow; the change goes in this ticket's Comments
  for `CHANGES.md`.
- **The guide page** (D12 Q4, D01 Q17): a generated "Model library" page at the top of the
  Statistics guide, built by `tools/build_guide.py` from `MODELS`: one table of every row
  (name, what it's for, Target types, tier, family, stated cost in big O, settings, link to its
  entry) and the out rows with their reasons. The sources test holds it to `MODELS`. It has no
  script.

## Files

- `eda_helper/rules.json` (its models section), `eda_helper/suite_models.py`
- `tools/build_guide.py`, `tests/repo/test_build_guide.py`
- `docs/guide/gamma-regression.md`, `docs/guide/negative-binomial-regression.md` (the row names
  they run as), `eda_helper/guide.html` (regenerated)
- `tests/toolbox/test_suite_models.py`

## Implements

D12 Q1, Q4 and Comments; D11 Q8 (the vetted settings, as data); D01 Q5, Q17; R2.

## Done when

- `MODELS` holds the same 25 models as before, renamed as above, each with its family; every
  explore Report on the example is unchanged but for the two names.
- The guide page lists every row, and the sources test fails on a planted row missing from it.
- The guide page and the renamed names: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments
