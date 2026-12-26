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
- **2026-12-25, finish on the maintainer's answers to the reader.** Answers 1 and 3 to 9 are built, and 10 is left as asked.
  - **Answer 2 isn't built: this ticket's text forbids it.** What to build says: "A column shown by its dates to be
    later than the outcome is refused, as effects does today." Effects today refuses a date Predictor for its own later
    dates, with no way past. The review's Spec 2 read it the same way. So a due date named in `columns.known_times` is
    still refused in both Workflows, and the refusal offers no way on. For the maintainer: change that line, or keep it.
  - Because of that, the warning of answer 1 can't say "name when it became known" as its way on: naming the column
    turns the warning into a refusal. It says to remove the column, or to find out when its values became known and give
    that as the Decision's reason. If answer 2 is built later, `run_plan._later_warning_of` changes with it.
  - The warning also comes in an EDA run. Only Training rows are compared, and a test holds that a date later on other
    rows alone draws no warning.
  - Expectations changed, each made wrong by an answer: "not known" for a named date not shown to be early (4), "Every
    check passed" (8), and the Report's "no time of their own" (3).
  - Outside Files, asked for in the answers: `columns-from-linked-datasets.md` (9), `report_explore_opening.py` (3) and
    `dashboard.py`'s help (6). `guide.html` and `dashboard.html` made again.
  - **Left undone, outside Files:** `docs/main-readme.md`'s step 17 says that explore's Run plan ends "Every check
    passed.", which no plan prints now, and `tests/repo/test_readme.py`'s `QUOTED_PRINTS` looks for it in the full
    walk. Both need "The checks of each column's role found no problem." in its place. The README's "here it ends"
    was already untrue once this ticket added its two tables to the evidence.
  - Later: moving the shared functions (the rows below) to `links.py`, once 32 is done with that file.

| Where | Before | After |
|---|---|---|
| Run plan, a late date Predictor not named, explore (1) | no warning | "[the finding, with its count of Training rows and "Remove billing_date from revenue's Predictors, or check its dates in prepare."] Only Training rows were compared. The run isn't refused, and uses billing_date unless you remove it. Find out when its values became known. If they were set before the outcome, as a due date is, you can keep it: give that as your reason. columns.known_times can't settle this: the plan refuses a date named there while its own values are later." |
| Run plan, evidence (1, 4) | "1 of the 2 listed is not known." | "1 of the 2 listed is not known and 1 is later than the outcome.", and the same for "not shown to be before the outcome" |
| Report, columns read from other datasets (3) | "The columns of clean-orders-1 itself have no time of their own to check: even where it holds dates, the run can't tell when each of its other values was recorded. The run takes each one as known before the outcome, so take out of the Predictors any that is recorded only after it." | "No link checks the time of the columns of clean-orders-1 itself. The Run plan's table table:run-plan-known-times lists each one as not known, unless the Run file's columns.known_times names it or its own dates are later than the outcome's. The run uses a column whose time isn't known all the same, so take out of the Predictors any that is recorded only after the outcome." |
| Known times, a named date that shows nothing (4) | "not known" | "not shown to be before the outcome" |
| Known times, its reason (4, 8) | "It was known at order_date, but effects.outcome_time_column names no date to compare it with." | "The Run file says that it was known at order_date, but effects.outcome_time_column names no date to compare that with." |
| Refusal of a named late date (8) | "review_score was known at billing_date, which is later than" | "The Run file says that review_score was known at billing_date, which is later than" |
| Leave-out Proposal of a named column (5) | nothing | "Naming a time for revenue_echo in columns.known_times doesn't withdraw this Proposal, since the plan can't check that what you named is right. If you are sure of it, reject this and give that as your reason." |
| Leave-out Proposal, warning (8) | "revenue_echo predicts revenue almost alone, which is more often a leak than a real signal." | "revenue_echo predicts revenue almost alone. That can be a real signal, or a value recorded with revenue or after it, and the score can't tell which." |
| Known times, on the user's word (8) | "known before the outcome"; "The Run file's columns.known_times says so. No date was compared." | "said to be known before the outcome"; "This rests on your word in the Run file's columns.known_times. No date was compared to check it." |
| Every Run plan (8) | "Every check passed.", "Every check that was made passed." or "Every check the Run file allows passed." | "The checks of each column's role found no problem." |
| Run plan, evidence (8) | "table:run-plan-leakage-checks says which leakage checks ran." | "Of the leakage checks, the one-column score and the search for a possible child of the Target ran, and found nothing. table:run-plan-leakage-checks says which ran for each Target, and why the others didn't." Where one found something: "found at least one Predictor to look at, named in a refusal, a warning or a leave-out Proposal". Where none ran: "No leakage check ran, so nothing here looked for a Predictor that gives its Target away." |
| Guide, leakage audit (6) | "It looks for four things", under names of its own | "It makes four checks, named here as the Run plan's table of leakage checks names them", with the table's four names, which a test holds |
| Guide, leakage audit, unnamed columns (6) | "Every column of the Target's own dataset starts here, however low it scores." | "A column of the Target's own dataset that you don't name is listed here, however low it scores, unless its own dates are later than the outcome's. A column from another dataset is listed by its link instead." The same is said in CHANGES.md, the Dashboard's help and the Run file's docstring. |
| Guide, leakage audit, several classes (8) | "A score for those was tried on made data: it warned about true early readings as often as about late ones, so it wasn't added." | "A score for those was tried on one made example only: one number Predictor and three equal classes, in 20 samples each of 600, 2,000 and 5,000 rows. There the same values score the same whether they were read early or recorded late, so the score couldn't tell the two apart, and it wasn't added." |
| Run file docstring, `known_times` (7) | "A column whose date is later than the outcome's, which `effects.outcome_time_column` names, is refused." | "`known_at` is compared with the outcome's date, the column that `effects.outcome_time_column` names, in an explore run too. A column whose date is later is refused. Where that key is null or names no date column of the dataset, nothing is compared, and the column is listed as not shown to be before the outcome." |
| Guide, linked columns (9) | "The leakage check doesn't measure these columns, and the Run plan names them." | "Where explore fits models, the Run plan's leakage checks measure these columns as the run reads them, on at most 100,000 of the Target's rows." |
| Guide, linked columns (9) | "They have no time of their own, so nothing checks this." | "No link checks this. The Run plan lists each one as not known, unless you name it in the Run file's `columns.known_times` or its own dates are later than the outcome's. Name the date it was known, and the plan compares that date with the outcome's." |

### For ticket 30

- `docs/agents/standards.md`: the rows below.
- The Copilot files should say:
  - `columns.known_times` takes, for each column, a date column (`known_at`) or `before_outcome: true`, never both. The
    date is compared with `effects.outcome_time_column`, in explore too. With none named, nothing is compared.
  - `before_outcome: true` is the user's word, and nothing checks it. Ask the user when the value was recorded. Never
    fill it in for them.
  - A date later than the outcome is refused when it is named, and always in effects. Explore warns of one that isn't
    named and goes on. Naming such a date Predictor doesn't lift the refusal.
  - A good score can't say when a value was known, and naming a time doesn't withdraw a leave-out Proposal.
  - "Not known" and "not shown to be before the outcome" aren't findings against a column, and no warning isn't safety.

### Rows for the one-function table

| Task | The one function |
|---|---|
| The key columns and cutoffs of a dataset's rows that its links are matched by | `run_plan.link_rows_and_cutoffs_of` (0.6's 36) |
| What a column read from another dataset is called | `run_plan.linked_column_name_of` (0.6's 36) |
| A column at given row positions, missing where one is -1 | `run_plan.rows_at` (0.6's 36) |
| How many Training rows a date shows to be before the outcome | `leakage.rows_known_before` (0.6's 36) |

- 2026-12-25, maintainer. **The due date stays as the ticket has it.** Explore warns of an unnamed late date and goes on, and the
  warning says that a date set ahead of time can be kept, with that as the reason. Effects refuses it, as 0.5 did.
  The README's step 17 and its test now quote the new line.
- 2026-12-25, maintainer. The [byte check](../../byte-check/0e6b4c31-4c397b64.md) finds 46 of 3,070 files different, all by
  design: the Run file's empty `known_times`, the plan's two new tables, and its sentences. No fit, score or estimate moved.
