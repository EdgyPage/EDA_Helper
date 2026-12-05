# The one way table

Type: grilling
Status: resolved
Release: 0.2
Blocked by: 02

## Question

For each recurring choice in the Toolbox's Python and JavaScript, what is the one allowed way? Start from 02's list of choices made more than one way, and settle each: paths, records (a dataclass, never a dict), errors (`refuse` for the person, `ValueError` for a bug), strings, iteration, numbers in text, building DOM, and any others 02 finds. Which ruff rules hold which row? The answer is the table for `standards.md`, split into its Python part and HTML part.

## Answer

Resolved 2026-12-05 by grilling: the user took every recommendation ("all else as you said").

- **Records and errors (Q9):** one spelling for records, `@dataclass(frozen=True)`, with a
  plain dict only where JSON is read or written. `refuse` is for anything a person can fix;
  `ValueError` only for a bug in the code.
- **Text, paths and HTML (Q10):** numbers in user-facing text go only through
  `page.number_text`; one `paths.py` module names the Toolbox folder and the fixed file names
  such as `run.json`; one table builder and one way of building page elements, in `page.py`.
  The Dashboard's restated rule data (field lists, limits, sentences) moves into one JSON file
  that both Python and JavaScript read; the rule logic stays written twice, held together by
  the existing parity test.

The rows of 02's list not named here take the most common existing spelling; ticket 04 picks
the ruff rules and tests that hold each row.
