# The Report's shell and its honesty checks

Type: task
Status: open
Blocked by: 06, 08, 11, 21, 23, 25

## What to build

`eda_helper/report.py`, the Article every Workflow's Report is built in, from step results and
Artifacts only, computing nothing it doesn't need for interactivity:

- one long page by topic with the contents rail; one section per Target with an index;
- claims open the page, each with its primary or exploratory badge, n, Citation chips and guide
  links, each repeated in the section whose evidence it rests on; a claim whose assumptions all
  failed shown greyed with its reason;
- "How this was computed" and each Predictor's Lineage collapsed; a transformed Predictor's raw
  view beside its transformed one, and a model on a mix says which are which and why;
- each Proposal inline with its evidence, id and Decision, open ones flagged, read-only;
- always shown: rows dropped at each step and why, every Decision, every sample with size and
  seed, the Confirmation-open count, software versions, each step's run time and memory peak;
- the appendices: the test ledger (every test run, shown or not, with Warn reasons from the Run
  plan) and the collapsed Methods appendix of the guide entries it uses (ticket 25);
- calendar effects the data can't explain named plainly.

`tests/toolbox/report_checks.py`, the checks a test holds on any Report's HTML (used by tickets
44 to 47 and 54): every Citation resolves to a Data packet file; every number carries n; no
banned wording (ticket 21); bars and areas from zero; lie factor within 0.95-1.05; every method
links its guide entry; every Predictor links its Lineage.

The "Reports are honest" section of `docs/agents/standards.md`: what the reviewer judges
(plainness, overclaiming, honest captions) beside what these checks hold.

## Files

- `eda_helper/report.py`
- `tests/toolbox/report_checks.py`, `tests/toolbox/test_report.py`
- `docs/agents/standards.md` (the new "Reports are honest" section only)

## Implements

v1-18 (the Article and all its parts); v1-13 Q49 (every claim carries; every Report shows), Q51
(greyed, never dropped), Q52 (what a test holds and what the reviewer judges; the section of the
standards), Q34 comment (calendar effects named), the user's comment (every Predictor links its
Lineage; mixed models say which and why); v1-16 Q105, Q106; v1-14 Q99; v1-29 Q117 (the Methods
appendix); v1-30 Q123; the v1 map ("The Report computes nothing it doesn't need to").

## Done when

- Tests hold every check of `report_checks.py` on a Report built from synthetic step results,
  and each check fails on a planted breach (an unresolved Citation, a number with no n, a banned
  word, a bar off zero, a stretched bar, a missing guide link, a Predictor with no Lineage link).
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The Report's fixed text is
  what a user sees: the beginner reader reads it.

## Comments

- **From build 21 (wording, `6eb6189`):** the Methods appendix carries guide entries, and 17 of the 49 committed ones use banned words to explain a method. `report_checks.py` should leave the appendix out of the banned scan, and leave out slot values that are the user's data names (a column named "Average wait"). See ticket 21's Comments.
- **From build 25 (the Statistics guide):** the appendix exclusion is no longer needed. Every
  guide entry now passes `banned_phrases_in(..., is_effects=False, inside_conditional=False)`,
  held by `tests/repo/test_build_guide.py`, with one narrow allowance: three Ideas
  (why-no-significant, why-no-mean-for-skewed-data, if-the-drawn-graph-is-right) name a banned
  word in double quotes, as the word itself (`QUOTED_MENTIONS` there). A Report that copies one
  of those three into its appendix should drop those quoted mentions before its scan, the same
  way, or leave those Ideas out of the appendix. Copy entries with `guide.entries_of(names)`;
  link them as `#` + `guide.anchor_of(name)`.

- **From the build's lead:** "N Proposal(s)" plurals repeat in `run_plan.py`, `units.py` and `segments.py` (build 37). Add `wording.count_of(n, noun)` (or similar) and its recurring-task row here, since Report writers need it most; `wording.py` and that one row of `docs/agents/standards.md` join this ticket's Files for that. Ticket 25 made the guide hold the banned list itself, so the Methods appendix needs no exclusion from the Report's scan.
