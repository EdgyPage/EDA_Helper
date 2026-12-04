# Cleaning scripts

Type: task
Status: resolved
Blocked by: 02, 06

Gap G2 (the Cleaning script's contract) must be answered before this ticket starts.

## What to build

`eda_helper/cleaning.py`: prepare runs each Cleaning script on its Raw data, as strings, after
reading and before type inference, in the order the Run file lists them, and records each in
the Lineage with its hash (ticket 06). A script that fails is refused with its name and line,
and nothing it touched is kept. The Cleaning script template (its file as G2 names it) is a
doc a person and Copilot follow, written to `docs/agents/instruction-rules.md`, with its
contract as G2 decides. If G2 has `new_study` copy the template into `<study>/cleaning/`,
that copy is ticket 32's (in `study.py`); this ticket never changes `study.py`.

## Files

- `eda_helper/cleaning.py`, the Cleaning script template file (per G2)
- `tests/toolbox/test_cleaning.py`

## Implements

v1-15 Q35 (one-off per-Study cleaning scripts from a template, run on Raw data before type
inference, recorded in the Lineage); v1-16 Q35, Q38; v1-14 Q100 (each Cleaning script's hash in
`lineage.json`); v1-23 Q44 (prepare's second step); v1-28 Q113, Q115 (Copilot file 03 and its
scoring run a script on synthetic Raw data); the standards' instruction rules.

## Done when

- Tests hold: a script's change is applied and recorded with its hash; changing the script
  changes the hash and redoes the step (ticket 07's fingerprint); a failing script is refused
  with its name; the template, filled with an example, runs.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The template and refusals are
  what a user sees: the beginner reader reads them.

## Comments

- **From the build's lead:** the text hash (Run file 05, fingerprint 07, Cleaning script hash here) is still three SHA-256 lines with no row. By R5, if this ticket is the one that meets it a second time, add one function and its row in a follow-up note for the lead (this ticket can't edit `docs/agents/standards.md`).

**Resolved: the user approved importlib, not compile and exec** (2026-12-04), and two `ALLOWED` entries for `importlib.util.spec_from_file_location` and `module_from_spec` in `clean_function_of`, committed with the loader. The first request follows, as asked:

**Was waiting on the user: running a script needs two `ALLOWED` entries** (2026-12-04). Running a
Cleaning script the person wrote is dynamic code. `tools/offline_policy.py` refuses `compile`
and `exec` in the Toolbox; `runpy` and `importlib.util` are refused the same way, and there is no
way to run a user's file without one of them. Not worked around: `cleaning.clean_function_of`
is a stub that raises NotImplementedError, and everything else is built and tested with each
script's `clean` given as a function. The two entries, checked with `findings_in` against the
loader below (they leave no finding):

```python
# Asked of the user, 2026-12-04 (build ticket 33).
Allowed("eda_helper/cleaning.py", "clean_function_of", "dynamic code", "compile",
        "compiles a Cleaning script, the person's own file in their Study's cleaning/ folder "
        "named in the Run file, so prepare can run its clean function"),
Allowed("eda_helper/cleaning.py", "clean_function_of", "dynamic code", "exec",
        "runs a Cleaning script, the person's own file in their Study's cleaning/ folder "
        "named in the Run file, in a namespace of its own, to define its clean function"),
```

Once approved, `clean_function_of`'s body is: read the file as UTF-8;
`compile(text, str(script_file), "exec")` (the filename must be `str(script_file)`, which is
how a failure's line is found), refusing a SyntaxError as "The Cleaning script orders-1.py
can't be read as Python at line N"; `exec(code, {"__name__": "cleaning_script", "__file__":
str(script_file)})`, refusing an error as it is read through `_refuse_failed_script`'s line
finder; refuse "defines no function `clean`" when the name is missing or isn't callable. Then
take the `WAITS_FOR_THE_LOADER` marks off the three tests in `tests/toolbox/test_cleaning.py`
(they are `xfail(strict=True)`, so they fail the suite as soon as they pass).

**For read.py's owner (ticket 02's file): closing `raw_chunks` mid-file.** A consumer that
stops reading early (a refusal mid-source, here; the cache and 40's steps too) closes
`raw_chunks`, which closes the open file before pandas' reader of it, so pandas prints
"Exception ignored ... ValueError: I/O operation on closed file". Shown in a scratch copy: in
`raw_chunks`, `with contextlib.closing(_chunks_of_one_csv(file_name, handle, rows)) as chunks:
for chunk in chunks:` closes the reader first and the report goes. Until then, two tests here
carry `LETS_READ_PY_REPORT_ITS_CLOSING` (a `filterwarnings` mark); take it off with the fix.
`cleaning.py` closes the reader at once (`contextlib.closing`) so the report lands where it is
caused.

**The text hash (the lead's note).** This ticket computes no hash: it calls
`lineage.script_hash_of`, as ticket 32's `study._cleaning_script_version` does, so a Cleaning
script's hash now has two callers and one function. Proposed row for `docs/agents/standards.md`
(R5; this ticket is blocked by 06 only, not two hashing tickets):
`| A Cleaning script's hash | lineage.script_hash_of (06) |`. The Run file's hash and the
fingerprint hash JSON text, not a file, so they stay their own rows' functions.

**Proposed recurring-task row** (R5, for 40, blocked by this ticket): prepare's steps after
`cleaning_scripts` (types, columns, the cache's export) all read the Raw data as cleaned:
`| Streaming Raw data through its Cleaning scripts | cleaning.cleaned_raw_chunks (33) |`.

**A word for the glossary (the user's call).** "chunk" (some rows of one Raw data source, as a
DataFrame) is used by G2, `read.raw_chunks` and every refusal here, but `CONTEXT.md` has no
entry. The template defines it where it is used; a glossary entry would settle it.

**Known limit.** A script that drops rows and then calls `reset_index` on a source's first
chunk renumbers rows within 0 to N-1, which the index check can't tell from rows dropped; from
the second chunk on it is refused. The template says "no `reset_index`".

**Code review** (2026-12-04, `review-standards` and `review-spec` on Sonnet; fixed point
`ff9507d`, the change uncommitted).

Standards axis, fixed:
- "Decision rules" heading clashed with the glossary's Decision: now "If/then rules";
- the template now defines Study, prepare, Dashboard, Workflow notebook, Report and missing
  marker, and uses Lineage in its Self-check;
- step 3's two ways ("Dashboard or notebook") now one (the Dashboard), with the notebook's
  apply in step 4;
- a test joined lists with `or`: now bools; `template_docstring` checks for None;
  `return_a_list` says why its hint is untrue; `peak_bytes`' parameter renamed; the mark
  renamed;
- `_changed_columns`' four-line condition split into named bools; `cleaned_chunk` uses
  `try/except/else`; long signatures one parameter a line; a comment says why the last chunk's
  columns are all of them.

Standards axis, answered and left:
- "chunk" not in the glossary: see above, the user's call;
- `cleaned_chunk` and `clean_function_of` public: module functions, not the eleven public
  names (as ticket 02 answered for `rows_per_chunk`); 40 and 49 call them;
- the name checks overlap `run_file._cleaning_scripts_problems`: the Run file check knows no
  sources and this knows no Run file (49 runs a script without one), so each keeps its own;
  "one script per source" is said in both.

Spec axis: every Done-when line met but "the template, filled with an example, runs", which
waits on the entries (its test is written, `xfail(strict)`); the fingerprint test builds
`orders-1.py:<hash>` as 32's `step_fingerprints_of` does, through `checkpoints`, not through
32's uncommitted file. Beyond the spec, kept: `cleaned_raw_chunks` (what 40's later steps
read), the output checks (strings, one name per column, the index, the same columns every
chunk), which make G2's "strings in and strings out" hold for the cache, and `gc.collect()`
per chunk (the memory test was red without it: 1.35 times the peak for 2.5 times the files).

**Beginner reader** (2026-12-04, Opus, on the template and every refusal; findings noted here,
since Files lists no report). Twenty-two stops; done:
- stop 1, costliest (step 3: no way "in the notebook"; `cleaning_scripts` is its own section,
  not under `inputs`; no prepare run yet): one way, the Dashboard, the section named, and an
  if/then rule to start a prepare run;
- stop 2 (step 4 waits on a Report `go()` doesn't write yet; refusals routed only to step 2):
  done when `go()` moves past `cleaning_scripts`; refusals routed by what they name;
- stop 3 (the unread-source refusal said to add "order" to `raw_data_sources`): now names the
  file and `inputs`, and a run reading no Raw data is refused rather than an IndexError;
- stop 4: the placeholder's message is now for the person ("This version of the Toolbox can't
  run Cleaning scripts yet. Take orders-1.py out ...");
- stops 5, 6, 10, 11 (the script's number, cross-chunk changes, the two missing rules with
  prepare's limit of three markers, `$ , %` with other symbols): each an if/then rule;
- stops 7, 8, 9, 12, 16, 17, 18, 19 (refusal wording): the value's type shown; the column
  difference named, not two lists; `reset_index` named; "a chunk where all its values are
  missing"; the failing line quoted and `run.go()` named; "returned nothing (None)"; the name's
  parts spelled out; "prepare can't tell";
- stops 14, 15, 20, 21: copy the lines between `def clean` and `return chunk`; what a script
  may import and read; the `clean` docstring; step 1 reworded.
Left: stop 22 (v1 ticket numbers in the module docstring, as every Toolbox module has them);
stop 13's "Lineage" is kept and now used; Example 3's silent misses (`12 KG`) are what
`str.extract` does, and the template says values that don't fit are left missing.

## Answer

Done, 2026-12-04, with `tdd` (each test seen red against the stub, the memory test red before
`gc.collect()`, the loader's tests red as strict xfails until it was written).

- **`eda_helper/cleaning.py`.** `cleaning_script_records(sources, cleaning_folder,
  script_names)` runs each script over every chunk of its source once and returns its
  `CleaningScriptRecord` (file name, `lineage.script_hash_of` hash, source, rows in and out,
  columns added, removed and changed), in the Run file's order. `cleaned_raw_chunks` is the same
  stream for the steps after it; a source with no script comes as read. `cleaned_chunk` runs a
  script's `clean` on a copy of one chunk and refuses, with the script's name, a failure (its
  line and that line's text, the error, and the chunk by its index) or a return that isn't a
  DataFrame of strings with one name per column and each kept row's index. A script's name is
  matched to its source without `.csv` or `.zip`; a bad name, a missing file, a source the run
  doesn't read, a name matching two sources, two scripts for one source, and other columns for
  a later chunk are refused before or as they come. `clean_function_of` loads a script with
  `importlib.util.spec_from_file_location` and `module_from_spec`, then `exec_module`, as a
  module of its own never put in `sys.modules`, under the two `ALLOWED` entries the user
  approved (importlib, not compile and exec); it refuses a script that doesn't parse (its line
  and the line's text), one that fails as it is read (its line), and one with no callable
  `clean`. Loading writes Python's usual `__pycache__/` beside the scripts in `cleaning/`.
- **`eda_helper/cleaning_template.py`**, to the instruction rules: the words it uses, the
  contract, four steps (goal, action, done when), if/then rules, the output contract, three
  examples (a source's own missing marker, test rows dropped, one column split in two), and a
  self-check; `clean` as shipped returns its chunk unchanged.
- **Shown by** `tests/toolbox/test_cleaning.py`, 30 tests on the synthetic Raw data, all
  passing: each Done-when line has its test, and "the template, filled with an example, runs"
  writes the template with each of its three examples as `clean` into `cleaning/`, runs it from
  its file on a synthetic `shipments.csv`, and checks its record; a script read from its file
  that fails is refused at its line, with the line's text.

- **From the build's lead:** `read.raw_chunks` now closes its reader at once (`contextlib.closing`), and the `LETS_READ_PY_REPORT_ITS_CLOSING` marks are gone; both proposed rows are in the recurring-task table. The two `ALLOWED` entries are put to the user; this ticket stays open until they answer.
