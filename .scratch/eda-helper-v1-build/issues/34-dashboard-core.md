# The Dashboard: Run file editing

Type: task
Status: resolved
Blocked by: 05, 08

## What to build

`eda_helper/dashboard.py` builds `eda_helper/dashboard.html` from `page.py` and its own script
and CSS pieces (R1): one offline page for every Workflow, in plain JavaScript with no library.

- Open `run.json` with a file picker (`<input type="file">`), offline; show the panels the Run
  file's Workflow uses.
- Edit everything in a Run file but code: the Objective, Targets and Predictor lists, Grouping
  columns, the `split` and `suite` sections, and the answers to Proposals (accept, change or
  reject, with a reason), each shown with its evidence summary and a link to its Artifact (the
  packet's SVG files open as images).
- Keep the fixed key order and `notes` fields; check the edited Run file with the same rules
  ticket 05's check uses, where the page can.
- Download `run.edit.json`: the whole proposed Run file plus the hash of the version it started
  from, computed as ticket 05 computes it.
- A test holds the committed `dashboard.html` equal to what `dashboard.py` builds.

## Files

- `eda_helper/dashboard.py`, `eda_helper/dashboard.html` (generated)
- `tests/toolbox/test_dashboard.py`

## Implements

v1-19 Q57 (JSON both read and write), Q58 (the edit file with the base hash), Q59 (everything
but code; answers to Proposals with evidence and Artifact links), and "one Dashboard page serves
every Workflow"; v1-14 Q99 (Proposals answered in the Dashboard or the notebook); the standards'
"HTML pages".

## Done when

- Tests hold: the page passes `page.py`'s checks; an edit it would write (driven by its script
  logic, tested as plain functions the page also runs, or by reading the built page) round-trips
  through ticket 05's reader with the right base hash; the Proposal answers it writes are valid
  Decisions.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The page's text is what a
  user sees: the beginner reader reads it.

## Answer

Done, 2026-12-04, with `tdd`: `tests/toolbox/test_dashboard.py` was written first and seen red
(no `dashboard_page`), then each part went green. 29 tests.

- **`eda_helper/dashboard.py`** builds `eda_helper/dashboard.html` through `page.page`, with
  its own CSS (tokens only), markup and three plain-JavaScript pieces: the check, the edit, the
  panels. Rebuild with `.venv/Scripts/python -m eda_helper.dashboard`; a test holds the
  committed page byte for byte to what it builds.
- **One source.** The page embeds, read from the Toolbox's own modules: `run_file`'s key orders,
  allowed values, version and Cleaning-script patterns and number limits; `artifacts.ARTIFACT_ID`;
  `study.RUN_FOLDER_PATTERN`; and, from `workflows.py`, the sections each Workflow's steps and
  Report read, which are the panels it shows. Tests hold each equal to its source.
- **Open:** `<input type="file">` reads `run.json`; a file that isn't JSON, an edit file, or an
  invalid Run file is refused with every reason, since no edit of it could be applied. The
  opening message names the sections not shown and keeps them as they were.
- **Edit everything but code:** a panel per section but `workflow` and `proposals` (ticket 05:
  only the Toolbox writes those). A test holds every key of every section, and of each nested
  object and row, to a field in order. Each field shows the Run file key it edits, as the
  check's sentences name it. Proposals show their step, columns, evidence, change, refuse and
  warn sentences, a stale notice, and a link to each Artifact; the answer (none, accept,
  change with a JSON value, reject) and a reason write a Decision dated today, kept unchanged
  where it answers the same.
- **Check:** `run_file.problems_in_run_file` ported rule for rule and sentence for sentence,
  re-run on every edit; saving waits until it finds nothing.
- **Save:** `run.edit.json` holds `base_hash` (the SHA-256 of `JSON.stringify(run_file, null,
  2)` and a newline as UTF-8, as `run_file.hash_of`) and the whole proposed Run file in the
  fixed order. SHA-256 is written out in the page (FIPS 180-4), because a browser offers
  `crypto.subtle` only to a secure context: the Browser pane serves a `file://` page as a
  `data:` snapshot, where it was missing.

**How it was shown.** pytest can't run JavaScript (that needs a process, so an `ALLOWED` entry,
asked for below). The page's own script was run in Node 22 from a scratchpad harness:
- its check gave Python's sentences, in Python's order, for 2,307 Run files mutated key by key;
  the only differences were 119 holding 2^60, a number JavaScript can't hold, and a digits-only
  decision key, which JavaScript moves first (ticket 05 refuses such ids, and so does the page);
- its SHA-256 matched `hashlib` for every length 0 to 299 and for 1 MB;
- its text and hash matched `run_file` for three Run files;
- an edit it wrote was applied by `run_file.read_edit`.

The test holds what Node printed as goldens: both hashes, a Decision, and a broken Run file's
16 problems. The page passes `page.problems_in_page` and `offline_policy.external_references`,
and its words pass `wording.banned_phrases_in` read as effects text. Driven in the Browser pane
on a Run file with a hostile evidence string:
- the panels follow explore's sections, and the hostile text stays text;
- Accept is disabled for a refusing Proposal;
- a warning with no reason, and a value that isn't JSON, are each listed, and the save waits;
- Artifact links fill in once the run's folder is named.

## Comments

**Readings this ticket took (confirm or correct):**
- **Artifact links.** A browser doesn't tell a page where a picked file came from, so the
  Open panel has a "run's folder" box (checked against `study.RUN_FOLDER_PATTERN`). Links are
  `<folder>/packet/<prefix>/<name><suffix>`, relative to the Study folder the Dashboard sits
  in. The page can't look inside the packet, so it guesses the suffix by the id's prefix
  (`graph` .svg, `table` .csv, `test` .json; any other prefix links the folder). **For 06, 38
  and every ticket that names Artifacts:** keep graphs under `graph:`, tables under `table:`
  and test results under `test:`, or say so here. `artifacts.py`'s docstring still says a
  standalone SVG shows as text; `0a83d71` added the namespace, so that line is stale (06's
  file, left alone).
- **Two rules beyond ticket 05's check**, from v1-31 Q129 and `records.Proposal`: a Proposal
  with a `refuse` sentence can't be accepted (the radio is disabled), and one with a `warn`
  sentence needs a reason. The page holds both; `run_file` doesn't, so the notebook would
  accept such an edit. **For 37 or the user:** move both into `run_file`'s check, or
  confirm the page alone holds them.
- `PACKET_FOLDER = "packet"` is written here: `study.py` (32) names the folder only in its
  docstring. **For 37:** a constant there would let the page read it.

**Asked for, needing the user's OK:** an `ALLOWED` entry in `tools/offline_policy.py` that
lets `tests/toolbox/test_dashboard.py` start `node` (kind "process", name `subprocess.run`),
skipped where Node is missing, so pytest runs the page's own script instead of holding Node's
goldens. Without it, a change to the script is caught only by rerunning the harness.

**Code review** (2026-12-04, `review-standards` and `review-spec` on Sonnet, fixed point
`8a9d5b6`, the change uncommitted).

Standards, fixed:
- `kept` renamed `objectBefore` and `namesBefore`, and `decisionKept` renamed
  `decisionToWrite`;
- the `??` default is now an entry in `ANSWER_WORDS`;
- the legend repeated five times is now one `legendOf`;
- `isWhole` renamed `matchesWhole`;
- "choice", a word the glossary says to avoid, is gone: the field kind is `one_of`, the data
  `allowed_values`, the function `oneOfField`, and SHA-256's Ch and Maj say so.

Standards, answered and left:
- the two optional-value fields share a shape but toggle opposite ways (ticked is the object;
  ticked is null), so a shared function would need a flag: plainer apart;
- the five simple fields each bind one listener in two lines: plainer than a binder;
- `kind` as a string: plain data from Python, as "No abstraction to study first" asks;
- `listed` and `isThreeNumbers` keep the Python check's names, so the port reads line for line;
- the module-level `current` is the page's one open Run file: the script's whole state;
- "Hold out whole Units" and "Blocks held out together" are the Run file's own keys
  (`hold_out_units`, `held_out_run`).

Spec, answered:
- the Artifact links, the two extra rules and the packet folder: see the readings above;
- no panel for `workflow` or `proposals`, from ticket 05's note to 34;
- the stale notice and an unchanged Decision keeping its date follow 05's stale rule;
- `new_study` does copy the page (`study.py`);
- a digits-only id and a whole number past 2^53 are each refused by the page's check, so
  neither can be saved;
- goldens are weaker than running the script: see the `ALLOWED` request above;
- for a kind/prefix mismatch, see the Artifact links reading.

**Beginner reader** (2026-12-04, Opus, on the page's text). Done:
- stop 1, costliest (no Split panel for explore): the opening message names each section not
  shown, and says the Split is made by the prepare run that made the Clean dataset;
- stop 2: "It would change" is now "What it would change, as the Toolbox writes it";
- stop 3: each Proposal's evidence line says its links open once the run's folder is named;
- stop 4: "No Decision yet" now says the run waits for one, and the intro says so too;
- stop 5: the Strata box says to untick it to name other columns;
- stop 6: an example `run.apply_edit("Downloads/run.edit.json")`;
- overclaims: the folder message says a table or test result may download, not open;
  "The first cell" is now "from the run's Workflow notebook" (48 writes it); a reason is "your
  reason".

Left:
- stop 2's plain sentence for each kind of change: the Proposal's evidence is the Toolbox's
  (40 onward);
- the Split's beyond-Green-Belt terms: explained in their help, and the Split's guide entry is
  12's;
- "Only these can be primary findings": the glossary's rule, which the Report (38) holds.

**Full suite:** at the commit, the only failures are in other tickets' files in progress:
`segments.py` (28) and `tests/repo/test_build_guide.py` (25).
