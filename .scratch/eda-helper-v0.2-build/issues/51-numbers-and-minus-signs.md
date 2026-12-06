# Numbers and minus signs as a person reads them

Type: task
Status: open
Blocked by: 13, 14, 15, 16, 17, 18, 20, 23, 24, 25, 26, 27, 28, 29, 30, 32, 33, 35, 36, 38, 39, 42, 48, 50, 53

## What to build

The user's answers of 2026-12-05 to the maintainer's question round (Q1 and Q2, "all as you
said"), from the beginner readers' reports on stages 1 to 3. It touches number formatting
everywhere, so it is blocked by every open ticket whose Files it shares and lands just before
the release check.

**Q1, number formatting.** `text.number_text` keeps four significant figures as the default,
and these rules are added, each as one function in `text.py` (the one way to write each kind):

- **p-values:** three decimals ("p = 0.350"); below 0.001, written as D47 writes it
  ("p < 0.001");
- **percents:** one decimal ("17.0%"), replacing `column_types._percent` and every inline
  `:.1f}%` or `* 100` format that a person reads;
- **durations:** whole units, or one decimal under 10 ("2 years", "1.5 years", never "2.001
  years"), replacing `graph_data._duration_text`;
- **very small values:** a value whose size is under 0.001 and isn't 0 reads "below 0.001"
  (or "above −0.001" when negative), never e-notation ("1.11e−15");
- **rounding up across 1,000:** 999.96 reads "1,000", with the comma (today "1000",
  because `.4g` rounds it after the 1,000 test);
- **one precision per value per sentence:** a sentence that shows one value twice shows it
  the same way both times (the beginner reader found "skew 0.8712 … 0.87").

**Q2, the minus sign.** Prose keeps the true minus (U+2212). Anything a reader may paste into
code or a formula (a power transform's λ, a formula, a code-like value) writes the plain
hyphen-minus, through one pastable form of `number_text` (the builder picks its shape and
writes its row in the one-function table). `effects_models.py`'s own `f"{value:,.{decimals}f}"`
and `charts_distributions.py`'s prefixed `MINUS` go through the one function.

## Files

- `eda_helper/text.py`, `eda_helper/page.py` (re-exports)
- every module that writes a p-value, a percent, a duration or a pastable number for a person:
  `column_types.py`, `graph_data.py`, `effects_models.py`, `charts_distributions.py`,
  `run_plan.py`, `steps_periods.py`, `suite_tests.py`, `suite_transforms.py`, `wording.py`,
  `report.py`, `report_effects.py`, `report_explore.py`, `segments.py`, `leads.py`,
  `period_tests.py`, `suite_models.py`, `steps_explore.py`, `streamed_fits.py`, `split.py`
  (their formatting lines only)
- `docs/agents/standards.md`'s one-function table (the new rows)
- their tests, and `tests/toolbox/test_text.py`

## Done when

- `.venv/Scripts/python -m pytest` passes, then `--full` (Report wording is checked end to end).
- The `code-review` skill has run with this ticket as its spec, its findings fixed or answered.
- The beginner reader has read a Report of each Workflow, its report linked here.
- Nothing that ships names a ticket or "the work computer".

## Comments
- From 39 (maintainer carrying it): `notes.section_ids_of` and its two patterns read the contents rail's markup; they belong beside its writer, `page.article`, so a change to the rail changes its reader too. 51 owns `page.py`: move them there if 51 touches the rail.
