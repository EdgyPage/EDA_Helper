# Lineage and Artifacts

Type: task
Status: resolved
Blocked by: 01

## What to build

`eda_helper/lineage.py`: every final Predictor's Lineage, back to its Raw data columns. Add an
entry from a `records.ChangeRecord` (a cast, a cleaning, a transform, a combination, a pruning)
or a "left as it was" entry where a Proposal offered a change and the Decision declined it;
mark "accepted in bulk" entries; record a Cleaning script's hash. The check the runner uses:
refuse a step result that adds or changes a column without a change record. Read and write
`lineage.json` in the Clean dataset's folder, and read it back in later runs.

`eda_helper/artifacts.py`: the one writer of the Data packet. Each Artifact is a file under a
stable id: CSV for tables, JSON for test results, the standalone SVG of each graph beside its
CSV or JSON data. A Citation is an Artifact's id; the module resolves an id to its packet path
and says when one doesn't resolve.

## Files

- `eda_helper/lineage.py`, `eda_helper/artifacts.py`
- `tests/toolbox/test_lineage.py`, `tests/toolbox/test_artifacts.py`

## Implements

v1-16 Q104 (change records; the runner refuses a new column without one, and a test holds it),
Q105 (one writer, stable ids, CSV, JSON, SVG; a Citation is the id); v1-14 Q98 (bulk-accept
marks), Q100 (`lineage.json`: every column's steps back to its Raw data columns with reason,
Artifact, Decision id and each Cleaning script's hash); v1-13 user comment (every Predictor
links its Lineage; transformed and untransformed say which and why); v1-18 Accept B
(standalone SVG of each graph in the Data packet).

## Done when

- Tests hold: a step result adding a column without a change record is refused; a Predictor's
  Lineage runs back to Raw data columns through casts, transforms and a combination; "left as
  it was" is recorded; ids are stable across a re-run; an unresolvable Citation is reported.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The refusal is what a user
  sees: the beginner reader reads it.

## Answer

Done, 2026-12-03, with `tdd` (both test files written first and seen red against the stubs,
then each review fix's test changed before its code). 62 tests.

- **`eda_helper/lineage.py`.** `check_change_records(step, columns_before, columns_after,
  change_records)` is the runner's check: a column added, or changed in its values or type (as
  a cast is), without a change record is refused, naming the step and each column; a record
  lacking its columns, reason, Artifact or Proposal is refused too. `lineage_entry_of(record,
  step, decision)` makes an entry once its Decision accepts it, marked `accepted_in_bulk` when
  `accept_all` wrote the Decision; `left_as_it_was_entries(proposal, decision)` writes one
  entry per column a rejected Proposal offered to change, with the Decision's reason, or a
  sentence saying none was given; `add_lineage_entry` (the table's one function) appends,
  refusing an entry without its reason or columns. `lineage_of` is one column's entries back
  to its Raw data columns, read from the last entry back, so an entry added after a column was
  used isn't in its Lineage; `raw_columns_of` is where it starts. `write_lineage` and
  `read_lineage` keep `lineage.json` (every entry in order, and each Cleaning script's record
  with its hash) in the Clean dataset's folder, refusing a missing or unreadable one;
  `script_hash_of` is a Cleaning script file's SHA-256.
- **`eda_helper/artifacts.py`.** `write_artifact(artifact, packet_folder, *, graph_css=None)`
  (the table's one function) writes a table as CSV (`\n` line ends, its index only where it
  names rows), a test result as JSON (NaN is a ValueError), and a graph as a standalone SVG,
  carrying the colour tokens and its chart's CSS in a `<style>`, beside its CSV or JSON data.
  An id `prefix:name` is the file `prefix/name.<suffix>`: no colon in any packet path, so
  `page.packet_link` takes it. It returns the file a Citation opens (a graph's SVG, else the
  data file) and removes any other file an earlier run left under the same id. A malformed id,
  or a kind that doesn't fit its data, is a ValueError (a step's bug); two ids differing only in
  letter case are refused, since Windows and macOS would write them to one file.
  `citation_file_of` resolves a Citation or refuses it; `unresolved_citations` lists every one
  that doesn't resolve; `packet_files_of` gives all of an Artifact's files for a figure.

Shown by `tests/toolbox/test_lineage.py` and `tests/toolbox/test_artifacts.py`, each on
synthetic data the test makes: each Done-when line has its test (a step adding a column
without a record is refused; log_revenue's Lineage runs through two casts, a declined
transform, a combination and a transform back to price and qty; "left as it was" with and
without a reason; the same id gives the same path and bytes on a re-run and in another
packet; an unresolved Citation is refused and listed), and the standalone SVG has no external
reference by `offline_policy.external_references`. The offline policy and code audit find
nothing in either file.

## Comments

**For the user: the SVG namespace (`xmlns`).** A standalone `.svg` file needs
`xmlns="http://www.w3.org/2000/svg"` on its root, or a browser shows it as XML text and an
`<img>` (ticket 34's "the packet's SVG files open as images") draws nothing. Checked against
both readers: `tools/offline_policy.py` reports it as a `URL` finding (name `http://`) in any
Toolbox string, and the offline hook would refuse the edit; `tools/code_audit.py` has no
objection. No workaround was taken (splitting the string is followed by the policy anyway),
so `standalone_svg_of` writes the file without it for now, and the module says so. To add it,
approve this `ALLOWED` entry, and the namespace becomes one line in `standalone_svg_of`:
`Allowed("eda_helper/artifacts.py", "standalone_svg_of", "URL", "http://", "the SVG
namespace, an XML name a standalone SVG file must carry to be drawn; nothing fetches it")`.
`test_a_standalone_svg_loads_nothing_from_outside_itself` would then allow exactly that one
string.

**Readings this ticket took (confirm or correct).**
- `ChangeRecord.raw_columns` (and an entry's) is read as the columns the step made it from,
  so log_revenue names revenue; the Lineage then runs back through each, and a column no
  earlier entry made from other columns is a Raw data column. Naming the Raw data columns
  directly also works, but skips the steps between.
- `LineageEntry.step` is the Workflow step's name (`transform_proposals`), as `Proposal.step`
  is: the runner knows it, and it says what kind of change it was. "left as it was" is the
  `left_as_it_was` flag on an entry whose step is the declining Proposal's.
- A left-as-it-was entry's evidence is the Proposal's first Artifact.

**For later tickets.**
- **37 (the runner):** `check_change_records` compares whole columns (`Series.equals`); pass
  memmapped columns, not copies, and only the columns the step could touch. A pruning that
  removes a column isn't refused without a record (the ticket says "adds or changes"); if
  pruning is to be held too, the check grows a removed list. `write_artifact` refuses case
  twins and raises ValueError on a malformed id; ids made from column names must keep to
  `prefix:name` with letters, digits, `-`, `_` and `.`.
- **23, 24 and 37:** pass the chart's CSS pieces as `graph_css`, or the standalone SVG draws
  without its class rules.
- **33:** builds each `CleaningScriptRecord`, with `script_hash_of`, and a change record per
  column a script adds or changes, if those are to have Lineage entries (G2 doesn't say).
- **Recurring task:** a text hash is now done in four places (`run_file.hash_of`,
  `checkpoints.fingerprint_of`, `lineage.script_hash_of`, and 33's caller); by R5 the next
  ticket blocked by two of them adds the row.

**Code review** (2026-12-03, `code-review`, fixed point `526a023`, the change uncommitted;
`review-standards` and `review-spec` on Sonnet).

Standards axis: no hard violation. Fixed: the case-twin refusal said "columns" for every
Artifact (now an example of two columns, Revenue and revenue); `packet_files_of` and
`_file_stem_of` repeated the id match (now one, returning None); `written.insert(0, ...)` hid
which file is cited (now `cited_file`, with a comment). Answered: the text hash (above);
`unresolved_citations` delegates but has its own job; ids and kinds stay plain strings, as
"Type hints" asks.

Spec axis. Fixed: the missing `xmlns` is now said in the module (a comment for developers,
one line for users) and above, with the entry to approve. Answered: pruning (above, for 37);
casts are covered (two casts keep their names in `the_example_lineage`, and
`raw_columns_of("price") == ["price"]`); Cleaning script records are 33's; the case-twin
refusal, `unresolved_citations`, `packet_files_of` and removing stale files are kept, since
stable ids need the first and last and 37 and 38 call the others; the RAM cost is 37's (above).

**Beginner reader** (2026-12-03, Opus, on every refusal and docstring of both files). Eleven
stops; done:
- stop 1, costliest (a refused step can't build the record asked for): both change-record
  refusals now name `records.ChangeRecord`, `change_records`, each field, and that
  `proposal_id` is the step's own Proposal for the change;
- stop 4 ("Raw data columns" against "the columns it was made from"): one wording, "the
  columns it is made from", everywhere;
- stop 5: `lineage_of` gives the log_price example; stop 6: "by running the prepare
  Workflow", and an unreadable file "may have been damaged or edited";
- stop 7: the `xmlns` note for users is one line ("see a graph in its Report"), the
  developer's moved to a comment; stop 8: the id sentence rewritten; stop 9: the case-twin
  refusal says to rename a column in the data; stop 10: "an empty list", not None.
Left: stop 2 (v1 ticket numbers in module docstrings, as every Toolbox module has them);
stop 3 (`accept_all` is a public method, documented on `Run`); stop 11 ("claim" is the
glossary's word in Citation's definition and records' `Claim`).

- **From build 44 (prepare Report, `6dc2183`):**
  move the run's Lineage into one public function the runner and the Report
  both call. `report_prepare._run_lineage_of` follows `run._run_lineage_of` by hand; a test
  holds the two equal on the example.

- **From build 42 (periods steps, `95910ab`):**
  an Artifact id whose name holds a `.` loses everything after
  the last dot in its file name (`Path.with_suffix`), so `table:a.b` and `table:a.c` write one
  file; refuse a dot in a name, or name files without `with_suffix`.

- **From build 46 (periods Report, `09b0f43`):**
  run Lineage is built in three places
  (`run._run_lineage_of`, `report_prepare`, `report_periods`): lift one shared function.

- **Done in cleanup sweep 2 (`95f09aa`):** `lineage.run_lineage_of` (the runner and prepare's and periods' Reports), `lineage_json_of` and `decision_in`; an Artifact id with a dot writes its own file (`d922640`).
