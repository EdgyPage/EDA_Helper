# 36: The Run plan asks when each Predictor became known

Type: task
Status: resolved
Blocked by: 17, 31

## What to build

Added 2026-12-24 by [D23](../decisions.md#d23---the-topics-left-open-join-06).

0.5's [67](../../eda-helper-v0.5/research/67-leakage.md) showed that no rule on the values alone can tell a strong early
reading from the same reading made after the outcome. Only its time can. 0.5's D32 left acting on that for later.

- For each Target, the Run plan lists every Predictor by what is known of its time: read before the cutoff by a link
  (16), marked as fixed, or **not known**, as for every column of the Target's own dataset.
- The Run file can name, for a column, the date it was known, or that it was known before the outcome.
- It says which checks ran for each Target and which couldn't, such as the one-column score for a Target of several
  classes. A column that drew no warning isn't called safe.
- A flagged column's question asks when the value was first available, and says that a good score can't answer it.
- Nothing is left out without the user, and no threshold changes. A column shown by its dates to be later than the
  outcome is refused, as effects does today.
- Adding a one-column score for several classes is measured first, for how often it warns on early readings.

## Files

`leakage.py`, `run_plan.py`, `run_file.py`, `steps_explore_dataset.py`, the Run plan's page, tests,
`docs/guide/leakage-audit.md`, `CHANGES.md`.

## Done when

- Tests: a late column with a named date is refused; the same values named as early are kept; a column with no time is
  listed as not known, whatever its score.
- A Study that names nothing runs as before, with the list added. The beginner reader can say what a missing warning
  means.

## Comments

- 2026-12-25, maintainer, from 17's and 31's close.
  - The Run plan names the Predictors read from other datasets and says that the leakage check didn't measure them, and
    that the search for Predictors the Target may change is skipped for such a Target. This ticket measures them: read
    onto the Target's rows as `links.py` reads them, before the plan's checks, on a sample if the rows are many. Then
    the plan drops both sentences where the check ran.
  - A linked column's time is known by `links.py`'s rule, and its warning where another date is later stays as it is.
  - 32 is being built beside this one and changes only `run_file.py`'s text on who reads `links`.
  - The measuring of a score for several classes comes first, as the ticket says. Use the small made Studies of the
    tests, never the full example.
- **Tests phase.** `test_run_file.py` (`problems_in_run_file`, `read_run_file`), `test_run_plan.py` ("When each Predictor became known") and `test_steps_explore_links.py`, through `run_plan.run_plan_result` given only what the runner gives step 1, and the read step, on small made Clean datasets.
  - The Run file: `columns.known_times`, after `keep_levels`, `[]` by default. Each item is `column`, `known_at` (a date column or null), `before_outcome` (true or false) and `notes`, and says exactly one of the two.
  - The plan cites `table:run-plan-known-times` (Target, Predictor, Known, Why) in every scope and in effects, and `table:run-plan-leakage-checks` (Target, Check, Ran as "yes" or "no", Why). The checks tested are the "one-column score", the "possible child" and the "named date".
  - A named date later than the outcome refuses in explore and effects alike. A linked column is measured under the name offered. The two sentences on what wasn't measured stay in an EDA run's plan, which scores nothing.
  - The rows scaling test now also times the Run plan. Before this ticket it took 2.41 times as long at twice the rows (bound 2.5, `-m scaling --full -n 0 -rP`, one run), so the margin was already thin. Its peak has no bound yet.
- **A score for several classes, measured: not added.** One number Predictor, three equal classes cut from it plus noise, 20 seeds each at 600, 2,000 and 5,000 rows, one-column fits of each class against the rest, at the yes/no cut (AUC over 0.95). True early readings that explain 92% of the value behind the classes were warned of in 100% of runs if any class counts and 25% to 70% by the mean AUC (95% to 100% for a yes/no Target). If every class must pass, none were there, but 25% to 75% were at 96%. The same values recorded late score the same, so no cut tells them apart. The tests expect the plan to say that this score didn't run.
- **Open, not tested:** whether a too-good column named as known early still gets its leave-out Proposal; a named date missing on some rows; a name in `known_times` that is no Predictor, or is a linked one; and a date Predictor later than the outcome that explore's Run file doesn't name.
- **Implement phase.** Built as the tests ask. The Run plan reads linked Predictors onto at most 100,000 random rows of the Target's dataset for its checks, the next step's own reading shared through `run_plan.link_rows_and_cutoffs_of` and `rows_at`; the plan's rows scaling fell from 2.41x to 1.83x, now that the checks past that size read a sample.
  - Choices on what was left open. A too-good column named as known early keeps its leave-out Proposal, which now shows what was said of its time. A named date that is missing, or on the outcome's own day, on some Training rows leaves the time not known, with the count. A name in `known_times` that no Target offers, or that a link reads, is warned of. A date Predictor later than the outcome that nobody named is listed as later in explore, not refused, so a Study that names nothing runs as before; effects refuses it as before. (Before the review, `before_outcome` lifted that refusal. It no longer does.)
  - The Markov blanket now holds linked columns by their new names, so the search's blanket list reads them too.
  - Outside Files: `rules.json` (the key's order, default, readers and sentences), `workflows.py` (step 1's reads) and `dashboard.py` (the field and its check), which the key can't work without; `report_explore_opening.py`, the Report's Run plan page, for the two tables and its sentence on what was measured; `dashboard.html`, `guide.html` and `docs/workflows.md` made again; 14 hashes in `test_dashboard.py`, printed by the page's script in Node for the Run files with the new key, where page and Toolbox agree.
- **Outside Files, needed later (the tests phase's list; all done but as noted above):** `rules.json` (the new key), `workflows.py` (step 1 of explore and effects reads `columns.known_times`), `dashboard.py` (its field and check), and `report_explore_opening.py`, whose sentence that the check didn't measure linked columns is untrue of a full run.
- **Fix phase.** Outside Files: `test_steps_prepare.py`'s Run plan of a later run now gives the plan the `effects` section too, which step 1 declares that it reads and now compares dates with; its assertion is unchanged.
  - Three scaling tests failed just past 2.5x in the run of the files near the change (`test_report_pages.py`, `test_links.py`, `test_bayesian_network.py`). This ticket changes none of the modules they time. Run alone with `-n 0 --full -rP`, twice, they pass: 1.98x and 1.99x, 2.07x and 2.24x, and 2.09x and 2.27x (nodes). No bound or test was changed.
- **Review fixes.**
  - Spec 2, fixed: naming a date Predictor in `columns.known_times` no longer lifts the refusal of its own later dates. Explore and effects both refuse it, and the message no longer offers that way out. The test that kept such a column now expects the refusal. For the maintainer: whether a date set ahead of time, such as a due date, should have a way past this check.
  - Spec 1, declined: a later date Predictor that explore's Run file doesn't name stays listed, not refused, since Done when says that a Study that names nothing runs as before. For the maintainer: whether explore should refuse it, or warn of it.
  - Standards 1, 2 and 5, fixed: plain `if`s for the defaults, a plain sort key, and the names `_has_node_measured_by`, `linked_column_name_of` and `link_rows_and_cutoffs_of`.
  - Standards 3, fixed: the rows are below.
  - Standards 4, fixed: a new scaling test doubles the linked datasets, columns and Targets of a full run's plan. Over 50,000 rows, on `-m scaling --full -n 0 -rP`, time grew 1.71x, 1.25x and 1.54x (bound 2.5x), and the traced peak from 39.6 to 57.6 MB for 2 to 4 datasets, 35.1 to 44.2 MB for 8 to 16 columns and not at all for 2 to 4 Targets, each with its bound. With the rows doubled, the plan's time grew 1.63x. At most 100,000 rows of each linked column are held, whatever the dataset's length.
  - Smells: a `_KnownTime` record replaces the bare pairs, and `_counted_plan` takes the `_Leakage` record. Declined: moving the shared functions to `links.py`, which is outside Files; and bundling `holding` with `in_training`, since the EDA plan and the full plan hold these in different records.
  - Outside Files: `guide.html` made again.
- **Wording phase.** The beginner reader's report is [reports/36-beginner-reader.md](../reports/36-beginner-reader.md).
  Fixed: "these columns" in 2, naming the outcome's date in 3, the one-column score's place in the guide's list in 5, 6,
  the checks' names and the "no Predictor has a date" sentence in 8, the key in 9, the guide's half of 10, 11 and 12.
  **For the user**, since each would change what a sentence claims: stops 1, 4 and 7, the rest of 2, 3, 5 and 9, and the
  report's list of sentences that claim more than their numbers show.
  - Outside Files: `report_explore_opening.py`, text only; `guide.html` made again.
  - Left undone: `docs/guide/columns-from-linked-datasets.md` still says that the leakage check doesn't measure linked
    columns, and that nothing checks the time of the Target's own. This ticket made both untrue.

### Rows for the one-function table

| Task | The one function |
|---|---|
| The key columns and cutoffs of a dataset's rows that its links are matched by | `run_plan.link_rows_and_cutoffs_of` (0.6's 36) |
| What a column read from another dataset is called | `run_plan.linked_column_name_of` (0.6's 36) |
| A column at given row positions, missing where one is -1 | `run_plan.rows_at` (0.6's 36) |
| How many Training rows a date shows to be before the outcome | `leakage.rows_known_before` (0.6's 36) |
