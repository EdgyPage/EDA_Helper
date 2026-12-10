# Beginner reader: ticket 38's fill indicator (b4800bd) and blank errors (f75f81f)

Run 2026-12-10 on the newest Opus. Saved by the maintainer from the reader's hand-back.

## The three costliest stops

1. The "could not estimate separate coefficients for ... generated terms ... On the Training
   rows ... never vary" warning now fires for a fill indicator on a fit's sample: it names the
   wrong kind of term and the wrong rows, and the fills table, which keeps the indicator,
   seems to contradict it (`suite_models.py:977-981`).
2. The Report's new warning says the indicator "never varies on the Training part", but in the
   case behind this ticket the Training part does vary; only the Training rows the models read
   don't (`steps_explore_model_rows.py:34-38`). The guide, CONTEXT and CHANGES each word that
   set of rows differently; CHANGES' "the Training rows a model reads" is the clear one.
3. A coefficient shown "as fitted" beside blank errors, with no guide text on how to read it:
   a reader takes it as an estimated effect of zero (`docs/guide/quantile-regression.md`).

## Other stops

- `docs/guide/filling-missing-values.md:44` ("Each Predictor with a filled Training row has a
  missing indicator, including categories") contradicts the new rule and CONTEXT's "number
  Predictor"; line 46 gives only the old reason.
- Guide lines 67-68: "couldn't tell it apart from the model's own constant term" fits an all-1
  column, not the usual all-0 one.
- Two indicators share the name `<column>_was_missing` (the fill's and the features step's
  Number missing indicator); does the new rule cover both?
- The fills table shows a left-out indicator as a blank cell; only the warning below explains it.
- "each" before a list that may hold one name.

## Clear

- `CHANGES.md`'s sentence; CONTEXT's Fill entry (apart from its number-Predictor limit).
