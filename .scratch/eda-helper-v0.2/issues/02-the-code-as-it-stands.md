# The code as it stands

Type: research
Status: resolved
Release: 0.2
Blocked by: -

## Question

What do the Toolbox's seams and pages look like once v1 is built? Map, from the committed code: which module imports which (and so the layers they fall into, and every import that crosses one the wrong way); every colour written outside `page.py`'s colour table and every `style=`, in Python, HTML and JavaScript; each page's CSS and script pieces and which are copied between pages; every Python loop, list or `apply` over rows; and each recurring choice made more than one way (paths, records, errors, strings, DOM building). The findings are the facts tickets 03, 04 and 09 decide from.

## Answer

Resolved 2026-12-05, from v1 as pushed (dev `0d03d34`). The findings, with every place and
count, are on the throwaway branch `research/02-the-code-as-it-stands` (`582abcb`), in
`.scratch/eda-helper-v0.2/research/02-the-code-as-it-stands.md`. The headlines:

- **For 04 (imports and layers):** 327 imports, all at module level. One 12-module cycle (the
  steps, Reports, `workflows`, `run`, `notebooks`, `study`), closed by four `from . import
  study` lines (`run.py`, `steps_prepare.py`, `steps_effects.py`, `steps_periods.py`); without
  them there is none. Read against seven role layers, 8 imports point up a layer (`artifacts`,
  `effects_models` and `suite_tests` import `page`; `period_search` imports `run_plan`). The
  registry has no layer rule and no test looks for a cycle.
- **For 04 (colours and pages):** no colour is written outside `page.COLOURS` (42 tokens, all
  used) and no `style=` at all; built pages are already checked by `page.problems_in_page`. No
  CSS rule or script function is copied word for word; six declaration blocks repeat under
  other selectors. 1,683 of the Dashboard's 3,112 script lines restate Python rules in
  JavaScript (the Run file check, the Causal graph rules, the Run plan's shape, the Run file's
  order and hash).
- **For 09 (row loops):** of 1,871 loops and comprehensions, one on a Workflow's path calls
  Python per data row (`read.py`, `values.map(str.isspace)` on every Raw value); next,
  `column_types.py`'s `.str` methods on every value; then loops over distinct values, levels
  or Units (rows at worst), such as `steps_effects.py`'s levels x rows. The heaviest repeated
  passes are 11 resample, permutation and draw loops, each pass vectorized.
- **For 03 (one way):** errors 301 `refuse` against 34 `ValueError` and 3 `TypeError`; 120
  dataclasses in 6 decorator spellings beside 282 `dict[str, object]` hints; 80
  `page.number_text` calls against 295 f-string format specs; the Toolbox folder found 4 ways;
  HTML tables built 4 ways; codes made from values in 25 places, with 3 private Unit-code
  makers beside `intervals.unit_codes_of`; 84 private function names and 52 constants each
  defined in two or more modules.

Limit: the 575 row-loop candidates were each read; the other 1,296 loops were set aside by
what they step over, so a row loop over an innocently named list could be missed.
