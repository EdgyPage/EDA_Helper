# The shared rule data and one element builder

Type: task
Status: resolved
Blocked by: 01, 02

## What to build

- **`rules.json`** (D03 Q10): the Dashboard's restated rule data (the Run file's field lists,
  limits and sentences; the Causal graph rules' data; the Run plan's shape) moves into one
  JSON file beside the Toolbox, read by Python through `rules.py`, its one reader, and embedded
  in the Dashboard for its script. The rule logic stays written twice, held together by the
  existing parity tests (research 02: 1,683 of the Dashboard's 3,112 script lines restate
  Python rules). Sections are named so later tickets add theirs (Notes: who edits
  `rules.json`).
- **One element builder** (D03 Q10): the Dashboard's `make(tag, properties, children)` and
  `svgElement` move into a script piece in `page.py`, and `CITATION_SCRIPT` builds its element
  with it, so every page builds elements one way.
- **One way in these files**: every one-way row of ticket 02's table applied to `run_file.py`,
  `graph.py`, `run_plan.py` and `page.py`.

## Files

- `eda_helper/rules.json`, `eda_helper/rules.py`
- `eda_helper/dashboard.py`, `eda_helper/dashboard.html` (regenerated)
- `eda_helper/run_file.py`, `eda_helper/graph.py`, `eda_helper/run_plan.py`, `eda_helper/page.py`
- `tests/toolbox/test_rules.py` (new), `test_dashboard.py`, `test_dashboard_graph_and_plan.py`,
  `test_run_file.py`, `test_graph.py`, `test_run_plan.py`, `test_page.py`

## Implements

D03 Q10 (the rule data in one JSON file; one element builder in `page.py`); D02's page and
script findings; D12 Q1 and D16 Q6 (the file the Model library's rows and the Graph request id
rule join later).

## Done when

- Python and the Dashboard read every field list, limit and sentence from `rules.json`; no
  such value is written in `dashboard.py`'s script or restated in Python.
- The Dashboard behaves as before: its tests and the parity tests pass, and the committed page
  is what `dashboard.py` builds.
- `rules.json` holds no colour and no planning word.
- The Definition of done (the Dashboard's words are what a user sees only if they change).

## Comments

**Seams tested (tdd).** `tests/toolbox/test_rules.py` (new): the file is one JSON object of
named sections, written in the one JSON form; `rules.RULES` holds what it holds and no other
Toolbox file names the file; `sentence_of` fills `{name}` placeholders and `{{ }}` as
`str.format` does, never reading a value again as a placeholder, and an unknown sentence or a
missing value is a ValueError; each sentence's braces are only placeholders (so the page's
script fills it alike) and each passes the banned-wording check at its strictest; each
sentence is a name its Python reader writes; no colour, no planning record; `run_file.py`,
`graph.py` and `run_plan.py`'s constants are the file's, and no 30-character piece of a
sentence is written again in their string literals. `test_dashboard.py`: the page embeds
`rules.RULES` whole; its script writes no 30-character piece of any sentence; only the page
module's builder calls `createElement`. `test_page.py`: a page with a script holds
`ELEMENT_SCRIPT` once, before its own pieces; the builder writes no markup and no address;
`CITATION_SCRIPT` makes its box with `make`.

**What moved.**
- `eda_helper/rules.json` (401 lines): `run_file` (sections and keys in order, the values each
  option may take, the largest whole number, the shares' tolerance, each option's least whole
  number, the patterns of a version name, a Cleaning script's name and a date, the examples its
  sentences give, and its check's 58 sentences), `graph` (keys, version pattern, the names a
  refusal gives a file's parts, 21 sentences), `run_plan` (the Workflows that make a plan, what
  each section kind makes, the counts, 8 sentences). `rules.py` reads it; `sentence_of(section,
  name, /, **values)` fills a sentence.
- Python: `run_file.py`, `graph.py` and `run_plan.py` read every field list, limit, example and
  sentence from it. A Proposal's and a Decision's keys still come from their records' fields
  (the records are the source), embedded as `record_keys`.
- The Dashboard: `KEY_ORDERS`, `ALLOWED_VALUES` and the restated rule data are gone from
  `dashboard.py`; the page embeds `rules.RULES` whole, and its script's `sentenceOf` fills a
  sentence in one pass, as Python does. Every check sentence, the graph rules' and the file
  reader's sentences, and the plan shape's four refusals and warnings are read from it; each
  least value, example and the date pattern too.
- `make` and `svgElement` moved to `page.ELEMENT_SCRIPT`, which `page()` writes first in every
  page with a script; `svgElement` takes the namespace of the page's first `<svg>`, so no
  address is written. `CITATION_SCRIPT`'s preview box is made by `make`.
- One-way rows: `run_plan.py`'s records frozen (`_Dataset` built once, whole); its counts and
  shares through `count_of` and `number_text`; `+` joins became f-strings in `page.py`,
  `graph.py` and `run_file.py`; `page.figure`'s n through `number_text` (the same text for a
  whole number); `graph.write_causal_graph` writes by the text-file row (`write_text`,
  `newline="\n"`: the old exclusive `open` wrote the platform's line ends).

**The Dashboard behaves as before.** Beyond the tests and parity tests, a differential run in
Node 22 (a harness in the scratchpad) ran the committed page's script (8c3b198) and the new one
on the same 9,150 Run files (each workflow's full Run file with every key set to each of 19 bad
values, every key removed, and every Split method against each unit key and date column),
1,272 Causal graph files (every part of a good graph set to each bad value, loops, edges twice
and out of the last Node, bad JSON, bad version names), the edge refusals and 12 plan shapes:
the two outputs were byte for byte the same (1.59 MB of results, 862 distinct check sentence
shapes, 1,157 distinct graph refusals).

**Suites.** After the last code edit, `pytest -n 2 --full` (as `ELEMENT_SCRIPT` adds its bytes
to every Report): 3372 passed, 6 skipped, 1 failed. The one failure is
`test_public_names.py::test_every_python_file_of_the_toolbox_is_imported_above` on
`comparing.py`, ticket 01's stub that nothing imports yet (as at 8c3b198; not this ticket's
file). The six skips are the Games-Howell floor and the five Linux-only whole-run peaks. An
earlier plain run before the review's fixes failed on that one test only.

**Code review** (fixed point 8c3b198, `review-standards` and `review-spec` on sonnet).
- Standards, fixed: `graph.PARTS` renamed `FILE_PARTS`, so it can't be read as
  `run_file.PARTS` (the Split's parts); `test_every_sentence_is_one_its_python_reader_uses` now
  reads each reader's string constants by AST, where it had matched any quoted name anywhere;
  the parametrized sentence tests take only the sentence, with ids.
- Standards, answered: the `_sentence` wrappers in `run_file.py` and `graph.py` name their
  section once for dozens of calls; `run_plan.py`, with eight sentences, calls `sentence_of`
  directly.
  `run_file.py`'s tuple constants keep every existing reader's names. `_opened_dataset` builds
  `_Dataset` whole because the record is frozen (the row); the race in `write_causal_graph`'s
  exists-then-write is one person writing their own Study, and the row is the one way. "A
  later section is added under its own name" stays: the ticket asks that sections be named so
  later tickets add theirs.
- Spec, answered: `graph.py`'s records stay unfrozen: `tests/toolbox/test_charts_findings.py`
  (lines 950-951, outside this ticket's Files) assigns to a Node's name and a graph's edges, so
  freezing them waits for that test to build its graph with `dataclasses.replace` (left for
  the user). The script's `ROLES` labels are the panel's own words for a column's role, not
  rule data. The share's "98%" (once "98.0%") and the counts are the `number_text` and
  `count_of` rows applied, so the beginner reader ran. `ELEMENT_SCRIPT` adds its bytes to
  every Report, so the run below is `--full`.

**Beginner reader** (the Run plan's counts changed; the sentences moved):
[04-beginner-reader.md](../reports/04-beginner-reader.md). It found the counts read cleanly.
Its eleven stops are left for the user: two touch this ticket's change (each_of_its_values
reading "each of its 1 values" for one level, as before; a 95.04% share reading "95%" beside
"under 5%"), the rest are sentences moved unchanged (most costly: graph's "recorded before
those columns", and prepare's "categorical" beside the Run file's "category").

**Left for the user.** Freezing `graph.py`'s records once `test_charts_findings.py` stops
assigning to them. The beginner reader's stops. `test_public_names.py::test_every_python_file_
of_the_toolbox_is_imported_above` fails on `comparing.py`, ticket 01's stub that nothing
imports yet, as it did at 8c3b198; it is not this ticket's file.

**For CHANGES.md.** The Run plan's counts read as counts: "(1 row)", "1,234 levels", a share as
"98%".

## Answer

The Dashboard's rule data lives once, in `eda_helper/rules.json`: field lists, allowed values,
limits, examples, patterns and every sentence of the Run file check, the Causal graph rules and
the Run plan's shape. `rules.py` is its one reader; `run_file.py`, `graph.py` and `run_plan.py`
read it, and the Dashboard embeds it whole and fills its sentences as Python does, so no such
value is written twice. The page behaves as before (byte-identical on 9,150 Run files and
1,272 graph files). `make` and `svgElement` are `page.ELEMENT_SCRIPT`, written into every page
with a script and used by `CITATION_SCRIPT`. The one-way rows are applied to the four files,
except freezing `graph.py`'s records, which another ticket's test still mutates.
