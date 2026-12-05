# No internal references in what ships

Type: task
Status: resolved
Blocked by: 62, 64

## What to build

The user, 2026-12-05: "Make sure there isn't internal references to work computer. Or tickets."
"The work computer" is this repo's planning word for the computer a person runs the Toolbox on,
and tickets, questions (`Q57`), `v1-29` and build tickets are its planning records. Neither
means anything to a person who receives `main`, so nothing on `main` names them.

- **A test** (`tests/repo/`) reads every file the export puts on `main` (the file list
  `tools/export_main.py` builds, through its own function, not a copy) and refuses each line
  that says "work computer", or cites a planning record: "ticket", "build ticket", "wayfinder",
  "whiteboard", "build map", a question id (`Q` and digits, as in "Q57" or "(Q3)"), or a
  `v1-<n>` id. It allows a Study or file name that only looks like an id, such as `q3-review`,
  by matching ids as the planning records write them (capital `Q`, digits, word edges, not
  inside a name). The export also refuses a tree that holds one (`check_tree`).
- **The sweep:** about 270 lines in 41 Toolbox files (mostly docstrings ending "Decided in v1
  ticket 19 (Q57-Q60)" and comments citing a ticket), `docs/guide/_template.md`,
  `requirements.txt`'s comment, `docs/main-readme.md`, `copilot/` and `CHANGES.md`:
  - a citation of a decision is deleted, or, where the reason matters to the code, replaced by
    the reason itself in plain words;
  - "the work computer" becomes the plain thing meant: "your computer", "the computer you run
    the Toolbox on", or, for the memory figures, "the 1 GB (2 GB at peak) the Toolbox plans for";
  - regenerate `eda_helper/guide.html` and `eda_helper/dashboard.html` from their sources.
- **The rules:** `docs/agents/standards.md` and `docs/agents/instruction-rules.md` gain the rule
  ("What ships names no planning record and no 'work computer'"), so the code reviewer and the
  beginner reader hold it too.
- **Unchanged:** dev-only files (`CLAUDE.md`, `.scratch/`, `docs/agents/`, `tools/`, `tests/`,
  `.claude/`) keep their planning words; git history and the tickets keep every decision's
  record.

## Files

- `tests/repo/` (the new test), `tools/export_main.py` (the refusal)
- the 41 Toolbox files that cite a ticket or the work computer; `eda_helper/guide.html` and
  `eda_helper/dashboard.html` (regenerated)
- `docs/guide/_template.md` and any guide entry that says "work computer" (`deep-learning.md`,
  `hierarchical-clustering-on-rows.md`, `uncapped-random-forest.md`, `kernel-svm.md` and others
  the test finds)
- `docs/main-readme.md`, `copilot/` (each file still under 9,000 characters), `CHANGES.md`,
  `requirements.txt`
- `docs/agents/standards.md`, `docs/agents/instruction-rules.md`

## Implements

The user's request of 2026-12-05.

## Done when

- The new test passes, and the export refuses a tree with a planning reference.
- `.venv/Scripts/python -m pytest -n 2` passes.
- The `code-review` skill has run with this ticket as its spec, its findings fixed or answered.
- The beginner reader has read the README, a Copilot file and two Reports' wording that changed,
  its report linked here.
- A Copilot evaluation round is noted as due before any export (copilot files changed).

## Comments

- 2026-12-05, from the drift review of `de14058` to `3d1580b`: `report_explore.py` (about lines
  1124 and 1171) still says "clusters" for Segments, which the glossary avoids; sweep it with the
  rest.

**Seams tested (tdd).** `export_main.shipped_sources`: the dev files main ships, read from dev's
paths (the Toolbox's files, the Copilot files, the root files, the README template); `build`
now writes main's tree by walking that one list, so the test and the build can't drift.
`export_main.planning_references`: "work computer" (also broken across a line, or hyphenated),
"ticket(s)", "build ticket", "wayfinder", "whiteboard", "build map", a question id ("Q3",
"(Q3)", "Q57-Q60", "Q120"), a `v1` id, an ADR and "gap G9" are each found on their line; a
Study's "q3-review", "studies/Q3-review", "sales-Q3.csv", the skewness "G1", "IQ3", "v10" and
"a computer at work" are left. `check_tree` refuses a tree with one and names each
`path:line "words"`; a planning word in a dev-only file is left. The new
`tests/repo/test_no_planning_references.py` reads every file `shipped_sources` lists, one test
per file. Red on today's tree first: 310 lines in 53 files.

**Beyond the ticket's list, and why.** The reader also finds "v1" alone (it names the planning
effort; the Toolbox is 0.1.0, and "In v1 no Report draws it yet" stood in four guide entries),
"ADR" ("the table (ADR 0001)" stood in four suite files) and "gap G<n>" (the build map's gaps).
Bare build-map ids ("(G3)", "R4:") can't be matched safely, since the guide's skewness is "G1"
and the Copilot files number their own rules R1, R2, so those were swept by hand and the new
standard leaves them to the reviewer.

**The sweep.** 54 files, 401 lines in and 461 out: 41 Toolbox files (docstrings and comments
alone, but for three sentences below), `eda_helper/guide.html` (rebuilt with
`tools/build_guide.py`), eight guide entries and `_template.md`, `docs/main-readme.md` (six
"work computer"s, the set-up heading among them), `CHANGES.md` and `requirements.txt`'s comment.
`dashboard.html` was rebuilt (`python -m eda_helper.dashboard`) and came out the same: no swept
comment reaches the page. No Copilot file held a planning word, so none changed (the largest is
8,842 characters). A citation was deleted; where it carried the reason, the reason stayed in
plain words ("so no finding is washed out by its mean alone", "a selection that reads the
Target is honest only behind a Split", "both formulas were checked against their sources").
A cross-reference by ticket became the module's name (`graph.implied_independences`,
`run_file.read_edit`, `column_types`' type names, explore's proposed log-OLS model). Memory
figures say "the 1 GB (2 GB at peak) the Toolbox plans for". The sweep ran in four parallel
slices of the Toolbox files plus mine, each checked with the reader and its file's tests.

**What a user reads that changed.** explore's Report, Segments (the drift review's Comment):
"groups of rows with similar Predictor values, found without the Target, which describe the data
but are never ranked" for "clusters of rows alike in their Predictors", and "either too small to
rank or grouped only by similar Predictor values" for "under the floors or clusters". The kernel
SVM's out reason: "far more memory than the Toolbox is built to use, about 1 GB and 2 GB at
peak, on any computer" for "than the work computer has". No test compared any of the three.

**The rule.** `docs/agents/standards.md` gains "What ships names no planning record and no 'work
computer'", and `docs/agents/instruction-rules.md` a wording bullet saying the same.

**Suites.** Baseline at d3cb050 with `-n 2`: 2989 passed, 2 failed, 6 skipped; the two
failures were `test_standard`'s ruff and tree-rule checks, tripped by this ticket's first
edits landing while that run was going (the last clean run at d3cb050 was 2991 passed, 6
skipped). After: 3086 passed, 6 skipped (95 tests more: one per shipped file in the new test,
and the export's new ones).

**Code review** (fixed point d3cb050, the working tree; `review-standards` and `review-spec` on
sonnet).
- Standards, fixed: `steps_explore._weekly_chart_of`'s docstring left a fragment after its cut
  ("With the rows behind each week;"), now "Returned with the rows behind each week; None with
  fewer than 2 weeks"; `steps_periods`' semicolon splice made two sentences; the Segments
  sentence that said a Segment "groups rows" reworded (and again after the beginner reader);
  `planning_references`' `chr(10)` inside an f-string written out as a plain loop.
- Standards, answered: `QUESTION_ID`'s regex is dense, but its comment gives the cases and the
  tests hold each; `shipped_sources` mostly joins three lists, and is the point (the build and
  the test share it); `build`'s two special cases in its loop (`version.txt`, the README) are
  the two files main writes rather than copies. `split.cluster_strata` and its messages keep
  "clusters": it is the Split's k-means strata, a statistical clustering the glossary allows,
  not a Segment. The guide id `segment-clusters` stays: renaming an anchor breaks links. The
  dangling "...;" list items the reviewer named were lists already like that.
- Spec, answered: the reader's extras ("v1", "ADR", "gap G<n>") are above; matching across a
  line break is stricter than "each line" and catches wrapped docstrings. "see sales/Q57" goes
  unfound by design, as a path. The beginner reader and the Copilot evaluation note were still
  to do when it read; both are below.

**Beginner reader** (README, a Copilot file, two Reports' changed wording):
[63-beginner-reader.md](../reports/63-beginner-reader.md). Fixed as it said: both Segments
sentences and the kernel SVM's out reason.

**Copilot evaluation.** No Copilot file changed, but the export's check compares the Copilot
files, public names and the Run file's shape with the old `main`, and this commit changes many
Toolbox docstrings: run a Copilot evaluation round (`tools/copilot_eval.py`,
`docs/copilot-eval.md`) before the next export, as the export will ask if it finds a change.

**Left for the user.** The README now says "your computer"; the beginner reader would name the
second machine ("the computer where you will analyse data"), a matter of taste. The guide entries
keep "the 1 GB (2 GB at peak) the Toolbox plans for". The guide entry headed "Clusters of rows
alike in their Predictors" and the Segment names "group 2 of rows alike" (a guide title and names
the Toolbox writes, outside this ticket). `copilot/00-start-here.md` hard-codes "EDA Helper
0.1.0". The kernel SVM entry's "a piece at a time" (old wording).

## Answer

Nothing the export puts on `main` names a planning record or "the work computer" now, and the
export refuses a tree that does: `check_tree` runs `export_main.planning_references` on every
file, and `tests/repo/test_no_planning_references.py` runs it on every file
`export_main.shipped_sources` lists. The sweep took out 310 lines' references in 53 files,
keeping a reason in plain words where it mattered; explore's Report says Segments, not clusters.
The rule is in the standards and the instruction rules.
