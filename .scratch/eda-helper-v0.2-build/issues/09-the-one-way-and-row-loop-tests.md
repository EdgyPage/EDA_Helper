# The tests that hold the one-way rows and the row-loop rule

Type: task
Status: resolved
Blocked by: 02, 03, 04, 05, 06, 07, 08, G2

## What to build

The tests for the rows a test can hold, once every file follows them.

- **The one-way test** (`tests/repo/test_one_way.py`): each row G2 gives a test, read from the
  Toolbox's source with `ast`: the record spelling; `raise` only through `refuse` or
  `ValueError`; the Toolbox folder and fixed file names only in `paths.py`; an HTML `<table`
  only in `page.py`; an Artifact id only through `artifacts.artifact_id_of`.
- **The row-loop test** (D04 Q3, `tests/repo/test_row_loops.py`): refuses anywhere in the
  Toolbox `.iterrows()`, `apply(axis=1)`, `applymap` and `DataFrame.map`, `np.vectorize`,
  `np.frompyfunc`, `Series.map` with a callable, and a comprehension directly over a Series
  or a column; `.itertuples()` only in `page.py` and the two chart modules, which step over
  summary tables.
- **`standards.md`** marks each row the tests now hold.

## Files

- `tests/repo/test_one_way.py`, `tests/repo/test_row_loops.py` (new)
- `docs/agents/standards.md` (the "held by a test" marks)

## Implements

D04 Q3 (the row-loop test); D03 Q9, Q10 as G2 answers which rows a test holds.

## Done when

- Both tests pass on the Toolbox, and each form each refuses fails on a planted example.
- A finding a sweep missed is fixed here only if it is one line; otherwise it is written in
  the Comments for the file's next ticket.
- The Definition of done.

## Comments

**Seams tested (tdd).** Each test reads every Toolbox file's code with `ast` and holds the
Toolbox at a count of breaks; each form it refuses is planted in a parametrized test that must
find it, and look-alikes that must pass are planted beside them. Red first: each file's
planted tests failed against a finder that found nothing.
- `tests/repo/test_one_way.py` (`one_way_breaks_in`), G2's rows: a record spelt any way but
  `@dataclass(frozen=True, kw_only=True)` (another decorator spelling, `dataclasses.dataclass`,
  `NamedTuple`, `TypedDict`, `namedtuple`, `make_dataclass`, `dataclass` imported under
  another name); a `raise` of anything but `ValueError`, a bare re-raise, or the one
  `raise Refused` inside `refusals.refuse`; `__file__` or a fixed name as a whole string outside
  `paths.py`; `<table` outside `page.py`; an f-string, `+` or `.format` starting `table:`,
  `graph:`, `test:` or `check:` outside `artifacts.py`. 22 planted breaks, 11 that pass, and
  each row's home allowed its choice. Docstrings are left out.
- `tests/repo/test_row_loops.py` (`row_loops_in`), D04 Q3's forms: `.iterrows()`,
  `apply(axis=1)` (by keyword, `"columns"` or second argument), `applymap`, `.map` given a
  callable (which is `DataFrame.map` and `Series.map(callable)`), `np.vectorize` and
  `np.frompyfunc` (as an attribute or imported), `.itertuples()`, and a comprehension or `for`
  loop over a Series or a column. 23 planted forms, 10 that pass, and the summary-table
  files allowed theirs.

**How the test tells a Series or a column.** A static read can't tell `table["level"]` from a
JSON dict's `data["rows"]`, and the Toolbox has over a hundred comprehensions of the second
kind. So the test reads the code's hints, which the standards make every function write: a
name hinted `pd.Series` (or `Series`, `| None`), a column of a name hinted `pd.DataFrame`
(`table["value"]`, `table[name]`), or a name set to such a column; looped over alone, through
`zip` or `enumerate`, or as `.values`, `.array`, `.to_numpy()`, `.tolist()`, `.to_list()` or
`.items()`. A loop over two columns at once counts once. A column the hints don't name (a table
read back from an Artifact, a `groupby` group, a filtered table, a Series a method returns) is
the reviewer's; `standards.md` lists it under "What no test can see".

**Rulings past the decided words** (each for the user to overrule):
- **`for` loops** over a Series or a column are refused as comprehensions are: "No Python loop
  over rows" refuses both, and none is in the Toolbox.
- **Summary tables.** `page.py` and the two chart modules may loop over a column as they may
  use `.itertuples()`, since both step over a summary table's rows. The chart modules do so
  twice (`association_heatmap_chart`'s pairs, `_calibration_marks`' bins). Ticket 08's
  comprehensions over a summary table's few rows (periods' spike points, the holm dict,
  `dict.fromkeys(every_unit["artifact_id"])`) are columns of tables the hints don't name, so
  they stay the reviewer's; `standards.md` now says a summary table whose rows are a count may
  be stepped over, as a loop over that count is.
- **Artifact ids** cover `test:` and `check:` too, besides G2's `table:` and `graph:`: they are
  Data packet and check prefixes ticket 08's own AST test already refused. A whole id written as
  one string (`"table:run-plan"`) builds nothing and passes.
- **Fixed names** are every name `paths.py` holds but `RUN_PREFIX`, the word "run", which a
  sentence or a JSON key may hold too. `tests/toolbox/test_paths.py` holds the same rule for
  its own eight names; its owner may drop that test now.
- **Records**: the `NamedTuple`, `TypedDict` and `namedtuple` bans are the other ways to write
  a record; none is in the Toolbox.
- **`.map` with a callable** is a lambda, an attribute (a method such as `str.strip`; a dict
  reached through an attribute must be given a name first, as `standards.md` says), a
  `partial`, a function the file defines or imports (any imported name but an UPPERCASE one),
  or one of Python's own (a fixed list: the offline hook refuses `getattr` on `builtins`).

**Left for their files' next tickets.** The leading session let this ticket change only its
own files, so no Toolbox line changed, not even a one-line fix. Each break below is in the
test's `LEFT_FOR_THEIR_TICKETS`, which allows it at its count only: fixing one fails the test
until its entry is removed, so the list only shrinks.
- **For ticket 10 (or 14):** `report.py:910`, the Test ledger's hand-built `<table`
  (`_ledger_html`), as ticket 07's Comments said. If ticket 10 moves it onto
  `page.data_table`, the merge of 09 and 10 fails `test_one_way` on that entry: remove
  `("report.py", "an HTML table")`.
- **For ticket 14:** `run.py:909`, the Study overview's `<table` (`_overview_body`).
- **For ticket 13:**
  - `suite_tests.py:1234`, `_artifact_id` builds `f"test:{target}-{predictor}-{test}"` by hand.
    It reads names already made unique by `file_names_of`, so `artifact_id_of` (which runs
    `id_name_of` again) must give the same ids: check against the suite's expected ids.
  - `suite_tests.py:1429`, `_games_howell_entries` steps over `follow_ups.itertuples()`, the
    pairs of levels. A whole-table form: `follow_ups.to_dict("records")`, as ticket 08 did for
    `steps_periods`, or columns read once as arrays.
- **For the user (no later ticket owns `example.py`):** `_raw_orders`' three comprehensions
  over a column (`f"{value:.1f}"`, `f"{value:.2f}"`, `f"${value:,.2f}"`), which ticket 07 left
  because no whole-column formatter writes them. They are row loops: the memory test calls
  `_raw_orders` at about a million rows. `np.strings.mod("%.1f", values)` writes the first two
  whole, byte for byte; the third's thousands separator has no numpy formatter, so it needs
  `np.strings` joins of the whole and cents parts, or the example's text kept as it is and the
  entry kept.

**Standards.** The "Test (to come)" marks are "Test" (the record, error, path, Artifact id and
HTML table rows); the error, path and Artifact id rows say what the test reads; "No Python
loop over rows" lists the test's forms as it reads them, the summary-table files and the
reviewer's new finding (a column the hints don't name); "Layers" is marked held, by ticket 01's
`test_toolbox_registry.py`; the opening's "(to come)" sentence went, as no row is still to
come. Nothing a user sees changed, so no beginner reader.

**Code review** (fixed point `ceae489`, `review-standards` and `review-spec` on sonnet).
- Standards, fixed: `(ast.FunctionDef, ast.AsyncFunctionDef)` named once as `FUNCTIONS` in
  `test_row_loops.py`; `stepped_over` renamed `stepped_over_of`.
- Standards, answered: `toolbox_trees` (three lines) and the left-for-their-tickets counter are
  written in both files, as two other repo tests read the Toolbox each its own way; a shared
  helper module or a `conftest.py` fixture is a file this ticket doesn't own.
- Spec, fixed: the Comments above (each left break, its owner and its fix); `.map` given an
  imported function is refused, and a name hinted plain `Series` or `DataFrame` is read, each
  with a planted example; `standards.md` names a Series a method returns among the reviewer's.
- Spec, answered: the `for` loops, the summary-table files, `test:` and `check:`,
  `RUN_PREFIX` and the record bans, as ruled above; an id built with its prefix in the middle
  (`f"{p}graph:a"`) and a fixed name inside a longer string (`f"{a}/run.json"`) pass, as G2's
  "starting" and `test_paths.py`'s whole-string rule say; `list(map(str, series))` (Python's
  own `map`) isn't one of D04 Q3's forms, so it stays the reviewer's.

**Suites.** `pytest -n 4` (the fast suite) after the last code edit: 3463 passed, 1 skipped
(SciPy's Games-Howell, from 1.16), exit 0, `tests/repo` included. `--full` wasn't
run: the ticket changes no Toolbox code, memory, run time or Report.

## Answer

Two `ast` tests now hold what a test can of the standards' one-way rows and row loops, and
`standards.md` marks them "Test":

- `tests/repo/test_one_way.py` holds G2's rows: the record spelling, `raise` only through
  `refuse` or `ValueError`, the Toolbox folder and fixed names only in `paths.py`, `<table`
  only in `page.py`, and no Artifact id built by hand (`table:`, `graph:`, `test:`,
  `check:`).
- `tests/repo/test_row_loops.py` refuses D04 Q3's forms everywhere in the Toolbox, a loop over
  a Series or a column read from the code's hints, with `.itertuples()` and a column loop
  allowed in `page.py` and the two chart modules.

Each form fails on a planted example. Five breaks in other tickets' files are held at their
counts, for tickets 10 or 14, 14 and 13 and the user, as the Comments say.
