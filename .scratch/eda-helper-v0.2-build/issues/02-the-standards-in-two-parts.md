# The standards in two parts, the one-way table and the colour test

Type: task
Status: open
Blocked by: v1b-65, G1, G2

## What to build

`docs/agents/standards.md` rewritten as D01 Q2 and D03 decided, and the first test it names.

- **Two parts:** a Python part and an HTML part, each saying which of its rules a test holds
  and which the reviewer judges. Everything the file says today stays, moved to its part.
- **The one-way table** (D03 Q9, Q10): one allowed way per recurring choice: records (the
  spelling G1 settles; a plain dict only where JSON is read or written); errors (`refuse` for
  anything a person can fix, `ValueError` only for a bug); numbers in text a person reads only
  through `text.number_text`; paths through `paths.py`; one table builder and one element
  builder, in `page.py`; the Dashboard's rule data in `rules.json`. Each row of research 02's
  list D03 didn't name takes the most common spelling there (JSON written one way, one
  random-generator spelling, Unit codes through `intervals.unit_codes_of`, Artifact ids
  through `artifacts.artifact_id_of`). Each row says whether a test holds it (G2) or the
  reviewer.
- **The row rule** (D01 Q4, D04 Q3): no Python loop or list over rows, only numpy and pandas
  operations, loops over columns, models and pieces allowed; the forms the test will refuse
  (ticket 09), and the reviewer's three: `.str` on every value, a loop over distinct values that
  could be rows, `.tolist()` feeding a loop.
- **The one-function table's moved rows:** `page.number_text` becomes `text.number_text`,
  `study.next_version_name` `paths.next_version_name`, `run_plan.artifact_of`
  `artifacts.artifact_of` (D04 Q2), and the "Rows for the one-function table" rule of this
  map's Notes, in plain words.
- **The colour test** (D04 Q1): a source test reads `eda_helper/*.py` and
  `tools/build_guide.py` and refuses a colour (hex, `rgb()`, a colour name) or `style=`
  anywhere but `page.COLOURS`; a script's `element.style` may set `.left` and `.top` only;
  `tools/claude_usage.py` is left out by name. It passes today (research 02 found none).

## Files

- `docs/agents/standards.md`
- `tests/repo/test_colours_and_styles.py` (new)

## Implements

D01 Q2, Q3, Q4; D03 Q9, Q10; D04 Q1, Q3 (the reviewer's part); D02's lists.

## Done when

- The colour test passes, and fails on a planted hex colour, `rgb()`, colour name and `style=`
  in a Toolbox file and in `tools/build_guide.py`.
- Every rule the file held before is in one of its two parts.
- Nothing ships changes; the Definition of done.

## Comments

## Comments

- 2026-12-05, from v1 build 65's beginner reader, folded into stage 1 by the user: where
  `standards.md` gives the memory figures' wording ("the 1 GB (2 GB at peak) the Toolbox is
  built to use", two places), write "built to stay within". Ticket 49 makes the same change
  in the files 02 doesn't own.
