# Numbers and minus signs as a person reads them

Type: task
Status: resolved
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
- Other callers of the shared formatters: `charts_findings.py`, `charts_winner.py`,
  `comparing.py`, `intervals.py`, `missing_data.py`, `model_cards.py`, `report_periods.py`,
  `run.py`, `run_summary.py`, `steps_prepare.py`, `units.py` and `winner_checks.py`. The
  Dashboard mirrors the display rules in `dashboard.py`, then regenerates `dashboard.html`.
- `docs/agents/standards.md`'s one-function table (the new rows)
- their tests, and `tests/toolbox/test_text.py`

## Done when

- `.venv/Scripts/python -m pytest` passes, then `--full` (Report wording is checked end to end).
- The `code-review` skill has run with this ticket as its spec, its findings fixed or answered.
- The beginner reader has read a Report of each Workflow, its report linked here.
- Nothing that ships names a ticket or "the work computer".

## Comments
- Tests phase: `tests/toolbox/test_text.py` pins the public formatters and their `page`
  re-exports, including the tiny-value and rounding boundaries. On the base, prose still
  used exponents or omitted commas, and the new formats and re-exports were absent.
- From 39 (maintainer carrying it): `notes.section_ids_of` and its two patterns read the contents rail's markup; they belong beside its writer, `page.article`, so a change to the rail changes its reader too. 51 owns `page.py`: move them there if 51 touches the rail.
- Implement phase: the shared formatters also cover Report table p-values, measured shares,
  runtime ranges and copyable Model card formulas. The Data packet uses the original numeric
  values and existing percentile column names. The Prepare card and transform explanation
  both use `number_text` for skew.
- The type-reading evidence rounds down its share so the displayed value cannot cross the
  parser's minimum. The Period test advice also rounds down its maximum usable confidence.
- The Effects narrative keeps interval-width precision and adds only enough decimal
  places to keep a bound from rounding to zero. Its chart's embedded table uses p-value
  formatting. Heatmap marks and tooltips write verbal bounds without an extra sign or
  equality symbol. Periods applies decimal places to its percentile headings in the
  rendered Report while generating the stable table fields independently.
- The [beginner reader's report](../reports/51-beginner-reader.md) covers all five Workflows
  and records the examples behind the Effects and Explore wording fixes.
- The formatter, wording, interval, column type, page, Model card, Dashboard and tree
  standards tests passed together (449 checks). Ruff and the whitespace check passed.
- The refreshed page, effects, Leads, Run plan, Period tests, units, missing data, graph
  data and transform checks passed together (361 checks). Dashboard rounding probes in
  Node.js 22.3.0 matched the Python examples, including inexact decimal ties, exact
  quarter ties and a work share of 6.25%.
- The final 29 formatting, Dashboard, heading and tree-rule checks passed, along with Ruff
  and the whitespace check. Separate focused fixtures verified the Effects interval and p-value
  displays, the Explore tooltip and the formatted Target heading alongside its original
  packet field.
- The dev pre-commit suite passed 5,453 checks with one SciPy-floor skip. Its sole failure
  caught the shared Period percentile column formatter being declared in a Workflow step file,
  where every public function is a step. The formatter now lives beside the Period quantiles
  in `period_search.py`. The original Data packet headings stay the same. The focused Workflow,
  Report, registry and tree retest passed 90 checks, and Ruff passed.

### For CHANGES.md

- Reports display p-values to three decimal places, show the cutoff below 0.001 and write
  percentages to one decimal place. Prose describes tiny values without scientific notation.
  Model card formulas and copyable power values use the plain keyboard minus sign.
