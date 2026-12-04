# The Run file

Type: task
Status: resolved
Blocked by: 01

## What to build

`eda_helper/run_file.py`, the one reader and writer of `run.json` and `run.edit.json`.

- **Format:** JSON, indented, a fixed key order, a `notes` field wherever a comment would go,
  readable and writable by Python's standard library and plain JavaScript with nothing added.
- **Sections**, each a list wherever it is an input: the Workflow; the Objective (the question
  in one sentence, the Targets each with the Predictors offered for it, optional declared
  hypotheses, notes); the inputs by exact version (Clean datasets, Raw data sources, Split
  folders, Derived sets, Causal graphs, never "latest"); the Grouping columns and column roles;
  `split`, taking research v1-26's option table (§13) less twinning, which waits until after
  v1, with `cluster_strata` only when named; `suite`, which only adds methods by name; the
  combination Predictors (ratio, product, difference, sum); `hold_out_units`; effects' settings
  (the outcome-time column, a follow-up window, a lag for keyless Nodes, 0 days by default, the
  graph search's time limit, 10 minutes by default); periods' grain (weeks starting Monday, days
  when asked); the Cleaning scripts; `proposals` (written by the Toolbox) and `decisions`
  (keyed by Proposal id).
- **Check:** one function that says whether a Run file is valid and, if not, every reason in
  plain words. Copilot's evaluation scores a Run file edit by this check (v1-28 Q115), so it is
  public-facing text.
- **Hash** of a Run file's content, and the edit file: the whole proposed Run file plus the
  hash of the version it started from. Reading an edit returns what would change, section by
  section, for `apply_edit` (ticket 37) to show; it refuses an edit whose base hash no longer
  matches. The old Run file is kept in the run's history, never overwritten.
- **Stale Decisions:** given the new Proposals, mark a Decision stale where its Proposal's
  evidence changed enough to change the Proposal.

## Files

- `eda_helper/run_file.py`
- `tests/toolbox/test_run_file.py`

## Implements

v1-19 Q57 (JSON, key order, `notes`), Q58 (edit with base hash, refuse if changed, show the
change, keep history), Q59 (everything but code); v1-14 Q93 (the `split` option table;
twinning after v1), Q96 (`proposals` and `decisions`, stale Decisions); v1-23 Q45, Q46 (the
Objective, exact versions); v1-16 Q106 (every input a list); v1-17 Q85, Q87; v1-20 Q63;
v1-21 Q70, Q71, Q108; v1-31 Q126, Q127 (column names and roles only, never snippet rows).

## Done when

- Tests hold: a round trip keeps the key order byte for byte; the check names every invalid
  section; an edit on a changed base is refused; the change listing names each changed section;
  a Decision goes stale exactly when its Proposal's change differs.
- A test holds that every section an Answer names is in the schema and every input is a list.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The check's messages are what
  a user sees: the beginner reader reads them.

## Answer

Done, 2026-12-03, with `tdd`: each slice went red, then green: the sections, reading and
writing, the hash, the edit, stale Decisions. For the check, part of the code was written
before its tests; two of those tests failed first and found real faults. 107 tests in
`tests/toolbox/test_run_file.py`.

- **Format:** JSON. `write_run_file` checks the Run file, then writes its sections, and the
  keys of every object in them, in one fixed order. A Proposal's `change` and a Decision's
  `new_value` keep the order they came in. The text is exactly what JavaScript's
  `JSON.stringify(run_file, null, 2)` writes, plus a newline, including how numbers are
  written (`2.0` as `2`, `1e-05` as `0.00001`). The tests check this against output Node 22
  printed, so the Dashboard (34) computes the same text and the same hash. A round trip is
  byte for byte, and a test holds it.
- **Sections:** `starting_run_file(workflow)` writes a new run's Run file with every section
  at its default, for `new_run` (32). The sections are `workflow`, `objective`, `inputs`,
  `columns`, `split`, `suite`, `combinations`, `effects`, `periods`, `cleaning_scripts`,
  `proposals` and `decisions`. Every input is a list. `split` holds §13's options less
  twinning (`selection`), with `hold_out_units` inside it as §13 has it. The module docstring
  says, section by section and key by key, what each holds. Tests hold every section and its
  keys in order, every input a list, and the refusal of a single name where a list goes.
- **Check:** `problems_in_run_file(run_file)` returns every reason, in plain words. Each
  starts with the section it is about and says what to write instead; an empty list means
  the Run file is valid. `check_run_file(run_file, source)` refuses with all the reasons.
  The check covers shape and values, not readiness: a new Run file with no Target yet is
  valid. Values must be ones JavaScript reads back unchanged: finite numbers, whole numbers
  up to 2^53 - 1, and a Proposal id that is never digits alone. Column names and roles only:
  an unknown key such as snippet rows is refused.
- **Hash and edit:** `hash_of` is the SHA-256 of the written text. `read_edit(edit_path,
  run_path)` refuses an edit if its base hash no longer matches, if its Run file is invalid,
  or if it changes `workflow` or `proposals`; otherwise it returns the proposed Run file.
  `changes_between(old, new)` lists what changes, section by section.
- **History:** `write_run_file` never overwrites. An old Run file whose text differs is
  copied to `history/run-<n>.json` first.
- **Stale:** `mark_stale_decisions(run_file, new_proposals)` marks a Decision stale exactly
  when its Proposal's `change` differs from the stored one, compared as JSON.

## Comments

**For later tickets (readings this ticket took; confirm or correct):**
- 37: `read_edit` returns the proposed Run file. The listing comes from `changes_between`,
  so `apply_edit` calls both, then `write_run_file`, which keeps the old file in `history/`.
  Every write keeps history, including the runner's own writes of Proposals.
  `mark_stale_decisions` reads the stored `proposals`, so call it before writing the new
  ones. A Decision is stored as `answer` "change" plus `new_value`. The module docstring says
  `decide`'s value answer becomes that.
- 34: the Dashboard reorders keys as `SECTION_KEYS` and the `*_KEYS` tuples do. It hashes
  `JSON.stringify(ordered, null, 2) + "\n"` as UTF-8. It never edits `workflow` or
  `proposals`.
- 31, 40 and every ticket that makes Proposals: an id must not be digits alone. JavaScript
  moves such keys to the front of `decisions`, which would change the hash.
- 12: `strata` null means the Grouping columns. `buffer_days` null means 2 days (7 before a
  cut forward in time). `seed` null means the Toolbox picks and records a seed. `cycle`
  accepts only "year". The Unit key lives in `split.unit_key`, so 31 reads it there.
- 49: the check's messages are what Copilot's edits are scored by.
- **History numbering** (`run-<n>.json` inside a run's `history/`) is near
  `study.next_version_name` (32), but it numbers files inside one run, not Study items. No
  new recurring-task row is asked for. The text hash recurs here as one `hashlib` line, which
  ticket 01's R5 note already covers.
- Beyond the ticket's wording, kept as readings: `columns.period_columns` and `kinds`;
  version-name rules for each Study item; at least one Predictor per Target; a hypothesis
  names only Predictors offered for its Target.

**Code review** (2026-12-03, `review-standards` and `review-spec` on Sonnet, fixed point
`648803c`).

Spec: no part missing. Answered: the read_edit/changes_between split, the meanings of
null, and the stricter rules, in the readings above. Fixed: null meanings are now written
in the docstring.

Standards, fixed:
- "or" where "and" was meant: `_listed` now takes the joining word;
- a crash on a list item that isn't an object: the code guards with `_values_under`, and a
  test holds it;
- vague helper names: renamed to `_json_of`, `_json_round_trip`, `_json_or_nothing` and
  `_one_of_problems`;
- each key list was written twice: now one `*_KEYS` tuple per section, used by the order
  and the check;
- `_names_problems` repeated a sentence: it now calls `_items_problems`;
- the words "window", "settings" and "choice", which the glossary says to avoid: reworded;
- a hint comment after the check, and a docstring note in `mark_stale_decisions`;
- `_repeated` and `_keep_in_history` made plainer; "your reason" made neutral.

Standards, answered and left:
- "cluster" in `cluster_strata`: research fixed the key, and it groups Predictors, not
  Segments;
- `new_run` named in a refusal: it is a decided public name.

**Beginner reader** (2026-12-03, Opus, on the check's messages, the module docstring and
the refusals): twelve stops, no overclaims. Done:
- stop 1, costliest: every `split` key is now explained in plain words;
- stop 2: "keyless" is now "a Node with no Unit key", and the follow-up time is explained;
- stop 3: `split_folders` is marked as not the Split's three parts;
- stop 4: the Decision's fields are listed, with how `decide` maps onto them;
- stop 5: planning references moved to one closing line;
- stops 6 and 7: reworded;
- stop 8: the `stratified_random` message says why it draws single rows;
- stop 9: a missing section points to the run's `history/` folder;
- stop 10: the refusal says to do the step again;
- stop 12: a bad `proposals` entry points to `history/`, and the Cleaning script message says
  to rename the file too.

Left:
- stop 3's rename of `split_folders`: the ticket names "Split folders", so the user decides;
- stop 11, the "item 1" labels: kept short;
- stop 12, unknown `suite.add` names: the check can't see the suite tables until 27, 35 and
  the other suite tickets land. Checking the names against the tables is open for 37.

**Full suite:** at the commit, the only failures are in other tickets' files in progress:
`cache.py` (04), the stale `read.py` `ALLOWED` entry (02) and
`tests/repo/test_claude_usage.py`.
