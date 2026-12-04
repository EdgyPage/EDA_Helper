# The Workflows and their overview

Type: task
Status: resolved
Blocked by: 01

## What to build

`eda_helper/workflows.py`, the one place the four Workflows are defined, as SQL-Composer's
`workflows.py` is (`../SQL-Composer/docs/workflows.md`): each one's start materials, end goal,
and ordered steps, each step a plain table row naming its function (the stubs ticket 01 left in
`steps_*.py` and `report_*.py`), the Run file sections it reads, and whether it is a Decision
(◆). It draws the overview, written to `docs/workflows.md` and held current by a test.

- prepare: read Raw data as strings and profile it; run the Cleaning scripts; propose types ◆;
  propose missing markers, drops, constant and identifier columns ◆; propose transforms ◆;
  propose the Split ◆; export the Clean dataset and its Report.
- explore: the Run plan ◆; read the Clean dataset and Objective; each Predictor's whole
  distribution and fits before and after transforms; each Predictor against each Target;
  collinearity and VIF pruning ◆; naive and pruned models; Segments and Leads; confirm; Report.
- effects: the Run plan ◆; read the Causal graphs and their datasets; check each graph (time
  order, Unit keys, coverage, implied independences); the graph search; each Node's adjustment
  set; one total-effect model per Node; robustness; confirm; Report on the graph.
- periods: the Run plan ◆; read a dated Clean dataset; week-by-week distribution distances;
  find Periods; test on held-out time; propose a Period column ◆; Report.

A Workflow always runs its full list; nothing here switches a step off.

## Files

- `eda_helper/workflows.py`
- `docs/workflows.md` (generated)
- `tests/toolbox/test_workflows.py`

## Implements

v1-23 Q44 (each Workflow's steps and Decisions, defined in one place with a generated
overview), Q26 (a Workflow always runs its full list); v1-31 Q130, Q131 (the Run plan is the
first step of explore, periods and effects, and the suite waits on its Decision); v1-21 Q79,
Q108 (the graph check always runs; the search on every effects run); v1-16 Q102 (steps are
plain functions); the v1 map's standing preference on Workflows.

## Done when

- Tests hold: every step names a function that exists; every Decision step is marked; the
  committed `docs/workflows.md` equals what `workflows.py` draws; the Run plan comes before any
  suite step.
- Tests written with `tdd`; the Definition of done in `CLAUDE.md`. The step names appear in the
  Report and notebook: the beginner reader reads them.

## Answer

Done, 2026-12-03, with `tdd` (23 tests red on the stub, then green).

- **`eda_helper/workflows.py`**: two frozen dataclasses, `Step` (`function`, `title`, `reads`,
  `decision`) and `Workflow` (`name`, `start_materials`, `end_goal`, `steps`, `report`,
  `report_reads`), and the four Workflows as plain tables of `Step` rows, in `WORKFLOWS` by
  name. Each row holds the stub function itself, so a missing function fails at import. The
  steps are ticket 01's, in its order. The Decisions (◆): prepare's types, columns, transforms
  and Split; the Run plan, first in explore, effects and periods; explore's VIF pruning;
  periods' Period column. `title` is the plain-words name the Report and notebook show.
  `RUN_PLAN_TITLE` and `REPORT_TITLE` are shared titles.
- **The overview**: `overview_text()` draws `docs/workflows.md`: for each Workflow, what it
  starts from, its end goal, a Mermaid flowchart (Decisions as diamonds, then the Report and
  the end goal) and a table (number, title, function, the Run file sections it reads, ◆). The
  page's top gives the one line that writes it again.
- **Shown by** `tests/toolbox/test_workflows.py` (23 tests). They hold that the four Workflows
  are keyed by name. Each Workflow's steps are exactly the functions of its `steps_*.py`, in
  file order, and its Report is its `report_*.py` function. Exactly the Decision steps above
  are marked, and only they carry ◆ in the overview. The Run plan is step 1 of explore,
  effects and periods, and prepare has none. prepare's transforms and Split never read the
  Objective, so they stay Target-blind. A `Step` holds nothing that could switch it off. The
  committed page equals `overview_text()`.

### Readings this ticket took (confirm or correct)

- **The Report is its own field.** `Workflow.report`, not a row of `steps`, because its
  function returns the page's text, not a `StepResult`. The overview draws it as the last
  step. Ticket 37's runner calls `workflow.report` after `workflow.steps`.
- **A Decision step means the run stops there.** `go()` "runs to the next open Decision"
  (v1-16 Q101), so the run waits until every Proposal of a ◆ step has a Decision, not only
  the Run plan's.
- **effects' graph search is not a Decision.** The ticket marks none. Its result is a
  Proposal of the next Causal graph version, which a later run reads (v1-21 Q108), so this
  run doesn't wait on it.
- **The Run file sections each step reads** are this ticket's reading of the Answers, using
  ticket 05's section names. Steps 40 to 47 may find a step needs another. Those four
  tickets run at the same time and would all edit this one file, so any such change should
  go through one of them, or be collected and made once.

## Comments

**Code review** (2026-12-03, `code-review`, fixed point `526a023`, the change uncommitted;
`review-standards` and `review-spec` on Sonnet).

Fixed:
- `_section_lines` collided with "Run file section": now `_workflow_overview_lines`.
- The test helper returning a bool: now `is_decision_row`.
- G6's "was missing" columns weren't named in any title: now named in prepare's step 4.
- The page named Run file sections with no key: it now points at `eda_helper/run_file.py`.

Answered and left:
- "end goal" and "goal" (the glossary avoids "goal" for the Objective): the glossary's own
  Workflow entry says "one end goal", and the ticket uses the same words.
- v1 Q numbers in a shipped docstring: `records.py` and the other Toolbox files cite them
  the same way.
- The drawing code ships in the Toolbox: v1-16 Q107 has `workflows.py` draw the overview.
- `report_number` worked out in two helpers: one line each, so a helper would hide more than
  it shares.
- New module-level names (`Step`, `WORKFLOWS`, the titles): these aren't public names. The
  eleven are `__all__` and the six methods, and none were added.
- The test that pins `Step`'s fields: it is the one hold on "nothing switches a step off"
  (Q26). Adding a field is then a reviewed change to that test.
- The test tying step order to the stub file's order: the stubs say they follow this
  ticket's order, so the test holds both together.
- `report_reads` was not asked for: the Report is a step and reads sections too.
- No test holds each `reads` entry to the Run file's sections. Ticket 05's `run_file.py` is
  not committed yet, so such a test would fail on a tree without it. **For ticket 37:** add
  that test (each `reads` and `report_reads` entry in `run_file.SECTIONS`) when building
  `StepInputs.run_file` from them.
- `confirmation` reads no `split`, and the Run plan no `periods`: the Split is decided in
  prepare and travels with the Clean dataset, and Period columns sit under `columns`.
- VIF and adjustment set aren't linked to guide entries on the page: it is a dev page. The
  Report that shows these titles links the entries (38, 45, 47).

**Beginner reader** (2026-12-03, Opus, on the step titles, start materials and end goals in
`docs/workflows.md`). Ten stops, ranked costliest first. Changed:
- Stop 1, explore 7 (what Segment and Lead mean, and worse than what): the title now says
  "groups of Units the models predict worse than the rest", and that a Lead is a Segment
  where every model does, pointing to something the data doesn't measure.
- Stop 2, the Run plan (long, vague, and when it is decided): the title now says "for your
  Decision before any of it runs" and "a check of each column's use".
- Stop 3, the graph search (proposed, but with no ◆): the title adds "for a later run".
- Stop 4, "total-effect": the title adds "directly and through the Nodes after it".
- Stop 5, "missing markers": the title now says "which values mean missing".
- Stop 6, "independences it implies": the title now says "the pairs it says are unrelated
  once others are held fixed".
- Stop 7, "Confirm the effects" promised a result: now "Re-check the effects".
- Stop 8, "chosen" by whom: now "chosen on the Validation part".
- Stop 9, "along the timeline, recurring": now "one-off spans along the timeline, spans that
  recur from year to year, and day-of-week patterns".
- Stop 10, "the models" in explore's end goal: now "the models of each Target".

Left: prepare step 4 still holds several jobs in one title. Splitting it would add a step,
which ticket 01 fixed. Stop 2's question of why the Run plan comes before the Clean dataset
is read: the Run plan is first by v1-31 Q130 and reads the Clean dataset's profile itself.

- **From build 48 (notebooks, `9235781`):**
  effects' step titles "Fit one model per Node for how it affects the
  Target in total" and "Check each graph against the data" read as causal and confirming
  claims in the notebook, outside "If the drawn graph is right"; prepare's "without
  looking at any Target" puzzles a reader whose prepare Run file names none.

- **Done in the fix wave (`170bc68`):** effects' two step titles reworded ("Compare each graph with the data", "If the drawn graph is right, estimate how much each Node changes the Target"), prepare's transform title says it judges each column's skew, never a Target.
