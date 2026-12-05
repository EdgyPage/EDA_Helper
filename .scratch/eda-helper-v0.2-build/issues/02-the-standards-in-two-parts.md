# The standards in two parts, the one-way table and the colour test

Type: task
Status: resolved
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

- 2026-12-05, from v1 build 65's beginner reader, folded into stage 1 by the user: where
  `standards.md` gives the memory figures' wording ("the 1 GB (2 GB at peak) the Toolbox is
  built to use", two places), write "built to stay within". Ticket 49 makes the same change
  in the files 02 doesn't own.

**Seams tested (tdd).** `tests/repo/test_colours_and_styles.py` reads one file's source
(`problems_in_source`) and the whole tree. Red first: a hex colour planted in `page.py`'s
source, against a reader that found nothing. Then green, 42 tests: the tree has no colour or
style outside `page.COLOURS` (it passes today, as research 02 found); exactly one Toolbox file
holds a colour table; each of eleven planted forms (a hex colour, a short hex in CSS, `rgb()`,
a colour name in CSS and as an attribute, `style=` quoted, unquoted and ending an f-string
piece, `setAttribute('style', ...)`, a script setting `.style.color` or `.style.width`, a
colour name in an f-string) is found in `page.py`, `charts_findings.py` and
`tools/build_guide.py`, each of which reads clean before the plant; docstrings, comments and
a script's `.style.left` and `.style.top` pass, as do `fill:none`, `var(--edge)`, an anchor
`#decisions`, `#1` and `&#8722;`.

**What the test reads, and why so.** String literals by `ast` (an f-string's literal parts
each count), with docstrings and the colour table left out; comments aren't seen. A colour
name counts only where it is given to a colour property, attribute or keyword (`stroke: red`,
`fill="navy"`, `color='teal'`), research 02's own reading, since words such as "tan", "red"
or "orange" appear in prose. `style=` counts as markup writes it (a quote, a value or the end
of an f-string piece after it), and `.style` as a script writes it (`.name`, `[` or `=` after
it): both shapes leave out `page.problems_in_page`'s own message ("A style= attribute, where a
class should be") and its regex (`\.style\.`), the two places a looser reading found. The
colour table is found by its name, `COLOURS`, so the test holds whichever file defines it;
the second test holds that it is `page.py` alone. `tools/claude_usage.py` is left out by
name: its palette is a second `COLOURS` table, which the test would refuse.

**standards.md, in two parts.** The Python part (the code and the words it writes) and the
HTML part (pages), each opening with what a test holds and what the reviewer judges. Every
rule the file held stays, checked sentence by sentence against d7d54c5's file; the changed
sentences are only these: the opening (the file now names test-held rules in each part),
"every rule of this file" (now "of this section", since other tests hold other rules), the
one-function table's three moved rows and its opening sentence, the memory wording (below),
the colour table named as `page.COLOURS`, and a script's `element.style`, which may now set
`.left` and `.top` alone (D04 Q1), where the old text allowed "a size it works out". "Reports
are honest" moved to the HTML part; the last three sections ("Every method has a Statistics
guide entry", "No new public name", "Nothing reaches the network") to the Python part. Section
names that code cites ("Simple over short", "HTML pages", "Reports are honest") are kept.

New in it: "One way per recurring choice" (eleven Python rows, three page rows), each marked
"Test (to come)" (G2's rows, for 09's `test_one_way.py`) or "Reviewer"; "No Python loop over
rows" with the forms 09's `test_row_loops.py` will refuse and the reviewer's three; "Layers"
(D01 Q2, D04 Q2), marked to come from 01; the scaling-test sentence D01 Q4 asks for; and the
rule for this build's rows of the one-function table, in plain words. The rows research 02
named and D03 didn't took its most common spelling: `json.dumps(..., ensure_ascii=False,
indent=1)` (indent=1 in 5 calls against indent=2 in 4; `ensure_ascii=False` in all 17 that
pass keywords), `write_text(..., encoding="utf-8", newline="\n")` (9 of 14), an f-string (2,033
against 56 `+` and 7 `.format()`), `np.random.default_rng(seed)` (11 of 13, the other two
`[seed, draw]` streams), `intervals.unit_codes_of`, `artifacts.artifact_id_of`.

**The Comments' wording follow-up.** "built to use" is "built to stay within" in both places
(the planning-record section and "Memory at size").

**Suites.** `../../../.venv/Scripts/python -m pytest -n 2`: SUITE

**Code review** (fixed point d7d54c5, `review-standards` and `review-spec` on sonnet).
- Standards, fixed: the Python part listed Layers as held by a test with no "(to come)",
  though `LAYERS` and its tests are 01's (now marked to come, in the list and the section);
  "the one-way rows marked Test" read as if some were held (now "marked Test (to come), once
  their test lands", in both parts); the left-out test couldn't fail for the reason it named
  (it now holds that the usage report has a colour table of its own, the reason it is left
  out).
- Standards, answered: `COLOUR_NAMES` duplicates nothing (`page.NOT_COLOURS` holds the words
  that aren't colours); the test and `page.problems_in_page` restate the rules on purpose, one
  on the code and one on each built page, as D04 Q1 kept both; the build-ticket names in
  `standards.md` are dev-only, and 09 and 47 rewrite the "to come" marks and the 0.2 rows rule
  as they land.
- Spec, fixed: an unquoted `style=x` passed (now found, and planted); the page-check claim
  named "every page" (now the pages the tests build, by name).
- Spec, answered: a bare colour name outside a colour setting passes by design (above); the
  JSON and random-generator rows were checked against the code (counts above); Layers and the
  scaling sentence are D01 Q2 and Q4, which this ticket implements, and Layers is marked to
  come; the opening's "the reviewer's until its test lands" explains the marks.

**Beginner reader:** not run. Nothing that ships changed: `docs/agents/standards.md` and the
test are dev-only.

**Left for the user.** The rows marked to come assume 01 (`text`, `paths`, `LAYERS`), 04
(`rules.json`, the element builder) and 09 (the two tests) land as their tickets say; until
each does, the file names a function or test that doesn't exist yet. The JSON row picks
`indent=1` over `indent=2` on a count of 5 to 4.

## Answer

`docs/agents/standards.md` is in two parts, Python and HTML, each opening with which of its
rules a test holds and which the reviewer judges; every rule it held stays. It gains the
one-way table (fourteen rows, G1's record spelling, G2's rows marked for 09's test), the row
rule with the reviewer's three forms, Layers, the three moved rows, the 0.2 rows rule and
"built to stay within". `tests/repo/test_colours_and_styles.py` refuses a colour or `style=`
outside `page.COLOURS` in every Toolbox file and `tools/build_guide.py`; it passes today and
finds each planted form. Details in Comments.
