# Guards and guide fixes (fix wave 3)

Type: task
Status: resolved
Blocked by: -

## What to build

From 0.2 ticket 19's Answer (`.scratch/eda-helper-v0.2/issues/19-the-v1-whiteboard-review.md`), which the user decided on 2026-12-05:

- Q23: the memory test runs each Workflow in a fresh Python, so the 2 GB whole-process peak is
  held as well as each step's 1 GiB. The user approved the two `ALLOWED` entries for
  `subprocess` this needs, in the test only (listed in ticket 54); add them to
  `tools/offline_policy.py` with that reason.
- Q25: `.eval-local/` in the top `.gitignore`.
- Q30: Statistics guide entries for Freedman-Diaconis bins, Tukey whiskers, the hexbin and the
  Wilson interval, sourced per the user's rule (Wikipedia or another large trusted site),
  "Source checked: yes" only once read first-hand; linked from where a Report uses each.
- The glossary's Period (`d8da024`, `56cca06`): Periods are optional, found in the data, named by
  the person or left out, and need not be seasonal. `docs/guide/periods.md` and
  `period_search.py`'s docstring still say "never imposed" with a seasonal example; reword
  them to the glossary, briefly (the user: don't invest much in Periods).

## Files

- `tests/toolbox/test_memory_budget.py`, `tools/offline_policy.py`, `.gitignore`
- `eda_helper/period_search.py` (its docstring only), `docs/guide/periods.md`
- new entries in `docs/guide/`, `eda_helper/guide.html` (regenerated), the guide's tests

`eda_helper/guide.html` is generated: whichever ticket changes a guide entry rebuilds it just
before committing and commits it, so the last commit holds every entry.

## Implements

The user's whiteboard review (0.2 ticket 19), and everything `CLAUDE.md` and the v1 map's Notes
hold.

## Done when

- Each decision above holds, with a test written first (the `tdd` skill) wherever behaviour
  changes.
- `.venv/Scripts/python -m pytest -n 2` passes.
- The `code-review` skill has run with this ticket as its spec, and its findings are fixed or
  answered here.
- Anything a user sees that changed has had the beginner reader, its report linked here.

## Answer

Done, 2026-12-04, tests first with `tdd` (each red, then green).

- **Q23, the memory test in a fresh Python.** `tests/toolbox/test_memory_budget.py` builds the
  million-row Study in the test's Python, then makes each of its five runs in a fresh Python of
  its own (`in_a_fresh_python`, every warning an error, under the offline trap). Each step's
  `memory_peak_mib` is still held under 1 GiB, and now each whole run's peak resident memory under
  `PEAK_MIB`, 2 GiB, read from Linux's `/proc/self/status` (`VmHWM`, the fresh process's own;
  `ru_maxrss` would count what the forked Python inherited). Windows' standard library can't read
  a process's peak, so there those five tests are skipped, saying why; CI's Linux jobs hold them.
  The two `ALLOWED` entries are ticket 54's text, word for word, in `tools/offline_policy.py`
  under the user's approval of 2026-12-05 (red: the whole-repo policy test found them stale until
  the test used them).
- **Q25.** `.eval-local/` is in the top `.gitignore` (`git check-ignore` confirms).
- **Q30.** Four entries, each a Method, its sources fetched and read this session, so "Source
  checked: yes": `freedman-diaconis-bins` (`cache.histogram_of`; Wikipedia's "Freedman–Diaconis
  rule" and "Histogram", NIST 1.3.3.14), `tukey-whiskers` (`charts_distributions.box_plot_chart`;
  Wikipedia's "Box plot", NIST 1.3.3.7), `hexbin` (`charts_distributions.hexbin_chart`;
  Matplotlib's `hexbin` reference and gallery: Wikipedia has no hexbin page) and
  `wilson-interval` (`charts_findings.calibration_chart`; Wikipedia's "Binomial proportion
  confidence interval", SciPy's `proportion_ci`). `test_build_guide.py` holds each one's kind,
  function and source check. Linking: only prepare's histograms use one of the four, and
  `report_prepare.py` is outside this ticket's Files (hand-on in Comments); no Report draws the
  box plot, the hexbin or the calibration chart in v1, and each entry says so.
- **Periods.** `periods.md`'s "What it is" follows the glossary: optional, found in the data,
  named by you as a column given to a run as a Predictor, or left out; need not follow a season
  or recur; no run needs Periods (held by a test against `CONTEXT.md`). `period_search.py`'s
  docstring says the same.
- `eda_helper/guide.html` rebuilt (130 entries).

**Each Workflow on the million-row Study, in a fresh Python** (`-n 2`, beside the rest of the
suite and four other builds' tests; resamples 20). The whole-run peak is the fresh Python's peak
working set on this Windows computer, read from outside by polling it each second (Linux's
`VmHWM`, which the test reads, is the same measure); the step peak is the runner's largest
`memory_peak_mib`.

| Run | Time (steps) | Whole-run peak | Largest step peak |
|---|---|---|---|
| prepare, orders | 231 s | 603 MiB | 263 MiB, export |
| prepare, staffing | 86 s | 530 MiB | 207 MiB, export |
| explore, two Targets | 705 s | 801 MiB | 497 MiB, predictors against Targets |
| periods | 67 s | 483 MiB | 217 MiB, weekly distances |
| effects | 55 s | 918 MiB | 525 MiB, graphs and Units |

All five are under 2 GiB with room (the most, effects, at 45%). The staffing now holds a row per
order (ticket 57's example, in the working tree), about a million rows, so its prepare and
effects run larger than ticket 54 measured.

**The full suite** (`-n 2`, 38 minutes): 2,885 passed, 6 skipped (the five whole-run peaks on
Windows, and Games-Howell's floor), 6 failed and 50 errors, every one in another build's files
still being changed in the shared working tree (`test_report_prepare.py`, `test_report_explore.py`,
`test_cleaning.py`, `test_workflows.py`'s overview, `test_workflow_notebooks.py`,
`test_readme.py`, `test_steps_prepare.py`'s runner set-ups); none in this ticket's.

## Comments

- **The beginner reader** (Opus) read the four new entries, the reworded `periods.md` and
  `period_search.py`'s docstring: [its report](../reports/60-beginner-reader.md), each stop
  fixed or answered there. Its five costliest (how to name a Period yourself; a histogram example
  whose numbers didn't add up; the box plot's "marked by itself" against "only the furthest";
  the Wilson derivation's wording; "only where the data puts one") are fixed.

- **The code review** (`code-review`, fixed point `c197872`, `review-standards` and
  `review-spec` on Sonnet).
  - *Standards.*
    - Answered: the `ALLOWED` comment's date, 2026-12-05, is the date 0.2 ticket 19 records the
      user's decision ("Resolved 2026-12-05"), as this ticket's own text does. The two entries'
      text is ticket 54's, word for word.
    - Fixed: `periods.md`'s run-on sentence of three cases is now a list of three.
    - Answered: `FreshRun.text` and `.step_times` repeat `test_end_to_end.Ran`'s two reads,
      since `Ran` holds a live `Run` the test's Python never opens; each test file reads alone,
      as ticket 54 answered. `ONE_RUN` is named as `test_threads.py` names its scripts
      (`SEEN_WHEN_NUMPY_LOADS`); `whole_peak_mib`'s None is the Windows skip, not generality;
      `in_a_fresh_python` stays this file's own, since a shared launcher would need its own
      `ALLOWED` entry.
  - *Spec.*
    - Answered (hand-on below): Q30's "linked from where a Report uses each". Only prepare's
      histograms use one of the four (`cache.histogram_of`, Freedman–Diaconis); the box plot,
      the hexbin and the calibration chart are drawn by no Report in v1 (each used only inside
      `charts_*.py`), so there is nothing to link them from, and each entry says so.
      `report_prepare.py` is outside this ticket's Files, and another build has it open.
    - Answered: the whole-run peak is skipped on Windows, saying why: Windows' standard library
      can't read a process's peak (`ctypes` would need an `ALLOWED` entry the user hasn't
      given), and Linux, the work computer's and CI's, reads it from `/proc/self/status`. The
      Windows peaks in the Answer were read from outside, by polling each fresh Python's peak
      working set.
    - Answered: `PEAK_MIB` is 2 GiB, as `IN_USE_MIB` is 1 GiB (ticket 54's convention for "1 GB").
    - Answered: the Wilson interval is Black Belt, since a Green Belt learns the Wald interval;
      the other three are graphs a Green Belt reads. The `columns.period_columns` line in
      `periods.md` answers the beginner reader's costliest stop.

- **Hand-ons.**
  - *To whichever ticket next edits `eda_helper/report_prepare.py`* (no fix-wave-3 ticket owns
    it): link the Freedman–Diaconis entry from prepare's histograms. In `_histogram_figure`,
    after the figure, a method line such as `<p><span class="method">The Statistics guide
    explains its bins: {report.guide_link("freedman-diaconis-bins", links)}</span>.</p>`, with a
    test in `tests/toolbox/test_report_prepare.py` that a prepare Report with a histogram links
    `#guide-freedman-diaconis-bins` and its Methods appendix holds the entry.
  - *To whichever ticket first draws a box plot, a hexbin or the calibration chart in a Report:*
    link `tukey-whiskers`, `hexbin` or `wilson-interval` there, and drop the entry's "In v1 no
    Report draws it yet".
  - *To ticket 59* (`steps_periods.py`): its module docstring's line 9 still says "Periods are
    found, not imposed"; the glossary's Period now says found in the data, named by the person,
    or left out.
